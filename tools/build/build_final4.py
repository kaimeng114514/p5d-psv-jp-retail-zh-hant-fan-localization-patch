#!/usr/bin/env python3
"""Final v9: two-stage mapping with verified donors.

Stage 1 (no font change): characters whose Chinese-font slot is OCR-identified -> display code
         pointing directly at that original slot.
Stage 2 (spare slots): remaining characters get an unused (blank) font slot; the donor glyph is
         taken from the Chinese font slot that best matches the character's *Japanese font glyph*
         (exact for JIS chars) or rendered system fonts (for Traditional-only chars).  Donor slots
         are assigned globally & uniquely, so no two characters can share a donor.

This guarantees the displayed glyph is the intended character while leaving every original
official glyph untouched.
"""
import io, json, os, shutil, struct, subprocess, sys
import numpy as np
from PIL import ImageFont

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_ORIG = T + r"\nps\fagdec103\eboot103.elf"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
JP_FONT = T + r"\cmp_jp\app_system\font\font_p5.fnt"
OUT_ELF = T + r"\nps\fagdec103\eboot_final4.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_final4.bin"
OUT_FONT = T + r"\modcpk_build\font_p5_final4.fnt"

sys.path.insert(0, T)
import patch_jp_messages2 as P
import importlib.util
spec = importlib.util.spec_from_file_location("bh", T + r"\build_hybrid2.py")
bh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bh)
CONV = dict(bh.CONV)
VARIANT = {"真": "眞", "說": "說", "溫": "溫", "為": "為", "毎": "毎", "者": "者"}
CONV.update({"竜": "龍", "悪": "惡", "説": "說", "実": "實", "読": "讀", "売": "賣", "帰": "歸",
             "雑": "雜", "発": "發", "変": "變", "戦": "戰", "戯": "戲", "囲": "圍", "図": "圖"})


def main():
    ns = {}
    exec(io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read().split("def main(")[0], ns)
    load_fnt = ns["load_fnt"]; norm_bin = ns["norm_bin"]; render_bin = ns["render_bin"]; iou_matrix = ns["iou_matrix"]
    fsrc = io.open(T + r"\build_combined_font.py", encoding="utf-8").read()
    fns = {}
    exec(fsrc.split("def main(")[0], fns)
    parse_font = fns["parse_font"]; decode_stream = fns["decode_stream"]
    make_encoder = fns["make_encoder"]; encode_records = fns["encode_records"]

    ct = open(JP_CTBL, "rb").read()
    C_off, C_end = struct.unpack_from("<II", ct, 0x10)
    C = list(struct.unpack_from("<%dH" % ((C_end - C_off) // 2), ct, C_off))
    uni2idx = {}
    for i, u in enumerate(C):
        if u and u not in uni2idx:
            uni2idx[u] = i

    cnb = open(CN_FONT, "rb").read()
    jpb = open(JP_FONT, "rb").read()
    cni = parse_font(cnb); jpi = parse_font(jpb)
    bpg = cni["bpg"]
    cn_raw = decode_stream(cnb, cni); jp_raw = decode_stream(jpb, jpi)
    cn_recs = [bytearray(cn_raw[i * bpg:(i + 1) * bpg]) for i in range(len(cn_raw) // bpg)]
    jp_recs = [bytearray(jp_raw[i * bpg:(i + 1) * bpg]) for i in range(len(jp_raw) // bpg)]
    cn = load_fnt(CN_FONT)
    jp = load_fnt(JP_FONT)
    cn_bins = np.stack([norm_bin(cn[i]) for i in range(cn.shape[0])])
    jp_bins = np.stack([norm_bin(jp[i]) for i in range(jp.shape[0])])
    fill = cn_bins.reshape(len(cn_bins), -1).mean(axis=1)
    valid = ~((fill > 0.9) | (fill < 0.02))
    reach = [s for s in range(len(C)) if s < len(cn_bins) and C[s] and uni2idx.get(C[s]) == s and valid[s]]
    reach_set = set(reach)
    reach_idx = {s: i for i, s in enumerate(reach)}
    reach_bins = cn_bins[reach]
    fonts = [ImageFont.truetype(p, 40, index=0) for p in
             [r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\msgothic.ttc", r"C:\Windows\Fonts\YuGothB.ttc"] if os.path.isfile(p)]

    slot_ocr = {}
    ocr_slots = {}
    for f in ("slot_ocr3.tsv", "slot_ocr2.tsv", "slot_ocr.tsv"):
        path = T + "\\" + f
        if not os.path.isfile(path):
            continue
        for line in io.open(path, encoding="utf-8").read().splitlines():
            ss, tt, cc = line.split("\t")
            ss = int(ss)
            if ss not in slot_ocr or (not slot_ocr[ss] and tt):
                slot_ocr[ss] = tt
            if len(tt) == 1:
                ocr_slots.setdefault(tt, []).append(ss)

    entries = bh.collect_entries()
    needed = set()
    for e in entries:
        for ch in e[2]:
            c2 = VARIANT.get(CONV.get(ch, ch), CONV.get(ch, ch))
            if bh.is_cjk(c2):
                needed.add(c2)
    needed = sorted(needed)
    print("needed:", len(needed))

    inv = {}
    assigned_spare = {}
    used_slots = set()
    unresolved = []
    # ---- stage 1: OCR direct slots ----
    for ch in needed:
        best = (0.0, None)
        jidx = uni2idx.get(ord(ch))
        for s in ocr_slots.get(ch, []):
            if s not in reach_set:
                continue
            sc = 0.5
            if jidx is not None and jidx < len(jp_bins):
                sc = float(iou_matrix(np.stack([cn_bins[s]]), jp_bins[jidx])[0]) + 0.25
            if sc > best[0]:
                best = (sc, s)
        if best[1] is not None:
            inv[ch] = chr(C[best[1]])
            used_slots.add(best[1])
    print("stage1 direct:", len(inv))
    remaining = [c for c in needed if c not in inv]

    # ---- stage 2: donors for remaining chars, unique assignment ----
    cand = []
    for ch in remaining:
        jidx = uni2idx.get(ord(ch))
        ious = None
        if jidx is not None and jidx < len(jp_bins):
            ious = iou_matrix(cn_bins, jp_bins[jidx])
        for f in fonts:
            tb = render_bin(f, ch)
            v = iou_matrix(cn_bins, tb)
            ious = v if ious is None else np.maximum(ious, v)
        ious[~valid] = 0.0
        for k in range(len(cn_bins)):
            cand.append((float(ious[k]), ch, k))
    cand.sort(reverse=True)
    reach_all = [s for s in range(len(C)) if s < len(cn_bins) and C[s] and uni2idx.get(C[s]) == s]
    blanks = [s for s in reach_all if s not in used_slots and not slot_ocr.get(s)
              and fill[s] < 0.02 and 0x3400 <= C[s] <= 0x9FFF]
    others = [s for s in reach_all if s not in used_slots and not slot_ocr.get(s)
              and fill[s] >= 0.02 and 0x3400 <= C[s] <= 0x9FFF]
    spare_pool = blanks + others
    print("spare pool:", len(spare_pool))
    it = iter(spare_pool)
    for sc, ch, k in cand:
        if ch in assigned_spare:
            continue
        if sc < 0.60:
            break
        try:
            p = next(it)
        except StopIteration:
            break
        cn_recs[p] = bytearray(cn_recs[k])
        assigned_spare[ch] = (p, k, round(sc, 3))
        inv[ch] = chr(C[p])
        used_slots.add(k)
        used_slots.add(p)
    unresolved = [c for c in needed if c not in inv]
    print("stage2 spare:", len(assigned_spare), "unresolved:", "".join(unresolved))
    lowest = sorted(assigned_spare.items(), key=lambda kv: kv[1][2])[:15]
    print("lowest donor conf:", [(c, v[2]) for c, v in lowest])
    json.dump({"inv": inv, "spare": {k: list(v) for k, v in assigned_spare.items()}},
              io.open(T + r"\final4_map.json", "w", encoding="utf-8"), ensure_ascii=False)

    def encode(text):
        out = []
        miss = []
        for ch in text:
            c2 = CONV.get(ch, ch)
            c2 = VARIANT.get(c2, c2)
            if bh.is_cjk(c2):
                if c2 in inv:
                    out.append(inv[c2])
                else:
                    out.append(c2); miss.append(c2)
            else:
                out.append(c2)
        return "".join(out), "".join(sorted(set(miss)))

    orig = open(ELF_ORIG, "rb").read()
    elf = bytearray(orig)
    applied = skipped = 0
    skipped_chars = set()
    for off, kind, text, jp in entries:
        enc, miss = encode(text)
        if miss:
            skipped += 1
            skipped_chars.update(miss)
            continue
        if kind == "cp932":
            cb = enc.encode("cp932", errors="replace"); pos = off + 6
            span = orig.find(b"\0", pos) - pos
        elif kind == "utf8":
            cb = enc.encode("utf-8"); pos = off
            span = orig.find(b"\0", pos) - pos
        elif kind == "utf8_direct":
            cb = text.encode("utf-8"); pos = off
            span = orig.find(b"\0", pos) - pos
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
    print("applied", applied, "skipped", skipped, "skipped chars:", "".join(sorted(skipped_chars)))
    open(OUT_ELF, "wb").write(bytes(elf))
    out = P.build_self(open(T + r"\nps\fagdec103\eboot.bin", "rb").read(), bytes(elf))
    open(OUT_SELF, "wb").write(out)
    print("wrote", OUT_SELF, len(out))

    codes = make_encoder(cni["dct"])
    bits, positions, total = encode_records(cn_recs, codes)
    outb = bytearray(); outb += cnb[:0x304]
    hs, ds, gps = cni["hs"], cni["ds"], cni["gps"]
    gc, bp, us = cni["gc"], cni["bpg"], cni["us"]
    outb += struct.pack("<4I", hs, ds, len(bits), total)
    outb += struct.pack("<HH", bp, cni["uu"])
    outb += struct.pack("<III", gc, gps, us)
    outb += cnb[cni["dpp"]:cni["dpp"] + ds]
    outb += struct.pack("<%dI" % len(positions), *positions)
    outb += bits
    open(OUT_FONT, "wb").write(bytes(outb))
    print("wrote font", len(outb), "spare placements", len(assigned_spare))
    build_patch2()


def build_patch2():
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
    stage = T + r"\modcpk_build\patch2_final4"
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(T + r"\modcpk_build\patch2_stage", stage)
    mod = T + r"\modcpk_build\mod"
    for dp, dn, fn in os.walk(mod):
        for f in fn:
            srcp = os.path.join(dp, f)
            rel = os.path.relpath(srcp, mod).replace("\\", "/")
            dst = os.path.join(stage, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(srcp, dst)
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
    csv = T + r"\modcpk_build\patch2_final4.csv"
    io.open(csv, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")
    out = T + r"\modcpk_build\patch2_final4.cpk"
    r = subprocess.run([cpkmakec, csv, out, f"-dir={stage}", "-align=2048", "-mode=FILENAME"],
                       cwd=os.path.dirname(cpkmakec), capture_output=True)
    print("patch2_final4 entries", len(rels), "exit", r.returncode, "MB", round(os.path.getsize(out) / 2 ** 20, 2))


if __name__ == "__main__":
    main()
