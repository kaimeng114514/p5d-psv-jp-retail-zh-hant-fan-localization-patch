#!/usr/bin/env python3
"""Additive v2: official baseline + Chinese dynamic strings.

Stage 1: characters with an OCR-identified reachable slot are encoded directly (no font edit).
Stage 2: remaining characters get a *spare* font slot (preferably one whose current glyph OCR
was empty = unused) holding their original Chinese glyph; strings then use that new display code.
This keeps all official data glyphs intact except a small number of unused spare slots.
"""
import io, json, os, struct, sys
import numpy as np
from PIL import ImageFont

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_ORIG = T + r"\nps\fagdec103\eboot103.elf"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
OUT_ELF = T + r"\nps\fagdec103\eboot_plus.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_plus.bin"
OUT_FONT = T + r"\modcpk_build\font_p5_plus.fnt"

sys.path.insert(0, T)
import patch_jp_messages2 as P
import importlib.util
spec = importlib.util.spec_from_file_location("bh", T + r"\build_hybrid2.py")
bh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bh)
CONV = bh.CONV


def main():
    C, uni2idx = bh.load_ctbl()
    src = io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read()
    ns = {}
    exec(src.split("def main(")[0], ns)
    load_fnt = ns["load_fnt"]; norm_bin = ns["norm_bin"]; render_bin = ns["render_bin"]; iou_matrix = ns["iou_matrix"]
    cn = load_fnt(CN_FONT)
    cn_bins = np.stack([norm_bin(cn[i]) for i in range(cn.shape[0])])
    fill = cn_bins.reshape(len(cn_bins), -1).mean(axis=1)
    valid = ~((fill > 0.9) | (fill < 0.02))
    reach = [s for s in range(len(C)) if C[s] and uni2idx.get(C[s]) == s and valid[s]]
    reach_set = {s: i for i, s in enumerate(reach)}
    reach_bins = cn_bins[reach]
    fonts = [ImageFont.truetype(p, 40, index=0) for p in
             [r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\msgothic.ttc", r"C:\Windows\Fonts\YuGothB.ttc"] if os.path.isfile(p)]

    def iou_for(ch):
        ious = None
        for f in fonts:
            tb = render_bin(f, ch)
            v = iou_matrix(reach_bins, tb)
            ious = v if ious is None else np.maximum(ious, v)
        return ious

    # OCR candidates
    ocr_slots = {}
    slot_ocr = {}
    for f in ("slot_ocr3.tsv", "slot_ocr2.tsv", "slot_ocr.tsv"):
        path = T + "\\" + f
        if not os.path.isfile(path):
            continue
        for line in io.open(path, encoding="utf-8").read().splitlines():
            ss, tt, cc = line.split("\t")
            ss = int(ss)
            slot_ocr[ss] = tt
            if len(tt) == 1:
                ocr_slots.setdefault(tt, []).append(ss)

    entries = bh.collect_entries()
    needed = set()
    for e in entries:
        for ch in e[2]:
            c2 = CONV.get(ch, ch)
            if bh.is_cjk(c2):
                needed.add(c2)
    print("needed:", len(needed))

    inv = {}
    assigned = {}
    used_slots = set()
    stage1 = stage2 = 0
    for ch in sorted(needed):
        ious = iou_for(ch)
        best = (0.0, None)
        for s in ocr_slots.get(ch, []):
            if s in reach_set:
                sc = float(ious[reach_set[s]])
                if sc > best[0]:
                    best = (sc, s)
        if best[1] is not None and best[0] >= 0.40:
            inv[ch] = chr(C[best[1]])
            used_slots.add(best[1])
            stage1 += 1
    print("stage1 (direct) codes:", stage1)

    # free spare slots: reachable, OCR-empty, unused
    free = [s for s in reach if s not in used_slots and (s not in slot_ocr or not slot_ocr[s])]
    print("spare slots:", len(free))
    free_iter = iter(free)
    for ch in sorted(needed):
        if ch in inv:
            continue
        # glyph source: best slot over ALL valid glyphs
        ious = None
        for f in fonts:
            tb = render_bin(f, ch)
            v = iou_matrix(cn_bins, tb)
            v[~valid] = 0
            ious = v if ious is None else np.maximum(ious, v)
        g = int(ious.argmax())
        if float(ious[g]) < 0.55:
            continue
        try:
            p = next(free_iter)
        except StopIteration:
            break
        inv[ch] = chr(C[p])
        assigned[ch] = (p, g)
        stage2 += 1
    print("stage2 (spare slots) codes:", stage2, "unresolved:", "".join(sorted(c for c in needed if c not in inv)))

    def encode(text):
        out = []
        miss = []
        for ch in text:
            c2 = CONV.get(ch, ch)
            if bh.is_cjk(c2):
                if c2 in inv:
                    out.append(inv[c2])
                else:
                    out.append(c2); miss.append(c2)
            else:
                out.append(c2)
        return "".join(out), "".join(sorted(set(miss)))

    elf = bytearray(open(ELF_ORIG, "rb").read())
    orig = open(ELF_ORIG, "rb").read()
    applied = skipped = 0
    for off, kind, text, jp in entries:
        enc, miss = encode(text)
        if miss:
            skipped += 1
            continue
        if kind == "cp932":
            cb = enc.encode("cp932", errors="replace"); pos = off + 6; span = orig.find(b"\0", pos) - pos
        elif kind == "utf8":
            cb = enc.encode("utf-8"); pos = off; span = orig.find(b"\0", pos) - pos
        elif kind == "utf8_direct":
            cb = text.encode("utf-8"); pos = off; span = orig.find(b"\0", pos) - pos
        elif kind == "utf8_search":
            need = jp.encode("utf-8"); pos = orig.find(need)
            if pos < 0:
                skipped += 1; continue
            span = len(need); cb = enc.encode("utf-8")
        elif kind == "cp932_search":
            need = jp.encode("cp932"); pos = orig.find(need)
            if pos < 0:
                skipped += 1; continue
            span = len(need); cb = enc.encode("cp932", errors="replace")
        else:
            continue
        if len(cb) <= span:
            elf[pos:pos + span] = cb + b"\0" * (span - len(cb))
            applied += 1
        else:
            skipped += 1
    print("applied", applied, "skipped", skipped)
    open(OUT_ELF, "wb").write(bytes(elf))
    out = P.build_self(open(T + r"\nps\fagdec103\eboot.bin", "rb").read(), bytes(elf))
    open(OUT_SELF, "wb").write(out)
    print("wrote", OUT_SELF, len(out))

    # font: original + spare-slot glyph copies
    fsrc = io.open(T + r"\build_combined_font.py", encoding="utf-8").read()
    fns = {}
    exec(fsrc.split("def main(")[0], fns)
    parse_font = fns["parse_font"]; decode_stream = fns["decode_stream"]
    make_encoder = fns["make_encoder"]; encode_records = fns["encode_records"]
    b = open(CN_FONT, "rb").read()
    info = parse_font(b)
    raw = decode_stream(b, info)
    bpg = info["bpg"]
    recs = [bytearray(raw[i * bpg:(i + 1) * bpg]) for i in range(len(raw) // bpg)]
    for ch, (p, g) in assigned.items():
        recs[p] = bytearray(recs[g])
    codes = make_encoder(info["dct"])
    bits, positions, total = encode_records(recs, codes)
    outb = bytearray(); outb += b[:0x304]
    hs, ds, gps = info["hs"], info["ds"], info["gps"]
    gc, bp, us = info["gc"], info["bpg"], info["us"]
    outb += struct.pack("<4I", hs, ds, len(bits), total)
    outb += struct.pack("<HH", bp, info["uu"])
    outb += struct.pack("<III", gc, gps, us)
    outb += b[info["dpp"]:info["dpp"] + ds]
    outb += struct.pack("<%dI" % len(positions), *positions)
    outb += bits
    open(OUT_FONT, "wb").write(bytes(outb))
    print("wrote font", len(outb), "spare placements", len(assigned))

    build_patch2()


def build_patch2():
    import shutil, subprocess
    cpkmakec = T + r"\cpkmakec\cpkmakec.exe"

    def toc_flags(path, toc=0x810):
        b = open(path, "rb").read()
        size, rows_rel, str_rel, _dr, _tn, ncols, rowlen, nrows = struct.unpack_from(">IIIIIHHI", b, toc + 4)
        hbase = toc + 8; rows_off = hbase + rows_rel; str_off = hbase + str_rel

        def s(off):
            e = b.find(b"\0", str_off + off)
            return b[str_off + off:e].decode("utf-8", "replace")
        m = {}
        for r in range(nrows):
            o = rows_off + r * rowlen
            d_off, n_off, fsz, esz, foff, ident = struct.unpack_from(">IIIIQI", b, o)
            dn = s(d_off); fn = s(n_off)
            if dn and not dn.endswith("/"):
                dn += "/"
            m[dn + fn] = (fsz, esz)
        return m

    data = toc_flags(T + r"\p5d_jp\jp_data.cpk")
    p2 = toc_flags(T + r"\nps\extract103_dec\data\patch2.cpk")
    stage = T + r"\modcpk_build\patch2_plus"
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(T + r"\modcpk_build\patch2_stage", stage)
    mod = T + r"\modcpk_build\mod"
    for dp, dn, fn in os.walk(mod):
        for f in fn:
            src = os.path.join(dp, f)
            rel = os.path.relpath(src, mod).replace("\\", "/")
            dst = os.path.join(stage, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
    shutil.copyfile(OUT_FONT, os.path.join(stage, "app_system", "font", "font_p5.fnt"))
    shutil.copyfile(JP_CTBL, os.path.join(stage, "app_system", "font", "font.ctbl"))
    rels = []
    for dp, dn, fn in os.walk(stage):
        for f in fn:
            rels.append(os.path.relpath(os.path.join(dp, f), stage).replace("\\", "/"))
    rels.sort()
    lines = []
    for i, r in enumerate(rels):
        mode = "Compress"
        if r in data:
            fsz, esz = data[r]
            if fsz == esz:
                mode = "Uncompress"
        elif r in p2:
            fsz, esz = p2[r]
            if fsz == esz:
                mode = "Uncompress"
        elif r.lower().endswith((".fnt", ".ctbl")):
            mode = "Uncompress"
        lines.append(f"{r},{r},{i},{mode}")
    csv = T + r"\modcpk_build\patch2_plus.csv"
    io.open(csv, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")
    out = T + r"\modcpk_build\patch2_plus.cpk"
    r = subprocess.run([cpkmakec, csv, out, f"-dir={stage}", "-align=2048", "-mode=FILENAME"],
                       cwd=os.path.dirname(cpkmakec), capture_output=True)
    print("patch2_plus entries", len(rels), "exit", r.returncode, "MB", round(os.path.getsize(out) / 2 ** 20, 2))


if __name__ == "__main__":
    main()
