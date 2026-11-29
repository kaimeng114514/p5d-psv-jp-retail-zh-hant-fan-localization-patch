#!/usr/bin/env python3
"""SAFE build: no font modifications at all.

- patch2 uses the ORIGINAL Chinese font + ORIGINAL font.ctbl => all Chinese *data* text
  (story, menus, help, official item names) displays exactly like the official Asia version.
- dynamic eboot strings are re-encoded with display codes only when EVERY CJK character of the
  translation has a verified display slot; otherwise that string is left as the display-fixed
  Japanese original (readable, no corruption).
"""
import io, json, os, shutil, struct, subprocess, sys

T = r"\dev\tmp".replace("\\dev", "C:\\dev")
T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_ORIG = T + r"\nps\fagdec103\eboot103.elf"
ELF_DFIX = T + r"\nps\fagdec103\eboot_dfix.elf"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
OUT_ELF = T + r"\nps\fagdec103\eboot_safe.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_safe.bin"

sys.path.insert(0, T)
import patch_jp_messages2 as P
import importlib.util
spec = importlib.util.spec_from_file_location("bh", T + r"\build_hybrid2.py")
bh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bh)
CONV = bh.CONV


def main():
    C, uni2idx = bh.load_ctbl()
    inv_ocr, slot_ocr = bh.build_inv(C, uni2idx)
    print("ocr display codes:", len(inv_ocr))

    # verify each candidate slot by render IoU
    src = io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read()
    ns = {}
    exec(src.split("def main(")[0], ns)
    load_fnt = ns["load_fnt"]; norm_bin = ns["norm_bin"]; render_bin = ns["render_bin"]; iou_matrix = ns["iou_matrix"]
    cn = load_fnt(CN_FONT)
    cn_bins = np_stack = None
    import numpy as np
    cn_bins = np.stack([norm_bin(cn[i]) for i in range(cn.shape[0])])
    fill = cn_bins.reshape(len(cn_bins), -1).mean(axis=1)
    valid = ~((fill > 0.9) | (fill < 0.02))
    from PIL import ImageFont
    fonts = []
    for p in [r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\msgothic.ttc", r"C:\Windows\Fonts\YuGothB.ttc"]:
        if os.path.isfile(p):
            fonts.append(ImageFont.truetype(p, 40, index=0))

    def verify(ch, q):
        s = uni2idx.get(ord(q))
        if s is None:
            return 0.0
        best = 0.0
        for f in fonts:
            tb = render_bin(f, ch)
            best = max(best, float(iou_matrix(np.stack([cn_bins[s]]), tb)[0]))
        return best

    # build char -> q with verification
    inv = {}
    for ch, q in inv_ocr.items():
        v = verify(ch, q)
        if v >= 0.42:
            inv[ch] = q
    print("verified display codes:", len(inv))

    def encode(text):
        out = []
        miss = []
        for ch in text:
            c2 = CONV.get(ch, ch)
            if bh.is_cjk(c2):
                if c2 in inv:
                    out.append(inv[c2])
                else:
                    out.append(c2)
                    miss.append(c2)
            else:
                out.append(c2)
        return "".join(out), "".join(sorted(set(miss)))

    entries = bh.collect_entries()
    elf = bytearray(open(ELF_DFIX, "rb").read())
    orig = open(ELF_ORIG, "rb").read()
    applied = skipped = 0
    skip_list = []
    for off, kind, text, jp in entries:
        enc, miss = encode(text)
        if miss:
            skipped += 1
            skip_list.append((kind, off, "".join(miss)))
            continue
        if kind == "cp932":
            cb = enc.encode("cp932", errors="replace")
            pos = off + 6
            span = orig.find(b"\0", pos) - pos
        elif kind == "utf8":
            cb = enc.encode("utf-8")
            pos = off
            span = orig.find(b"\0", pos) - pos
        elif kind == "utf8_direct":
            cb = text.encode("utf-8")
            pos = off
            span = orig.find(b"\0", pos) - pos
        elif kind == "utf8_search":
            need = jp.encode("utf-8")
            pos = orig.find(need)
            if pos < 0:
                skipped += 1
                continue
            span = len(need)
            cb = enc.encode("utf-8")
        elif kind == "cp932_search":
            need = jp.encode("cp932")
            pos = orig.find(need)
            if pos < 0:
                skipped += 1
                continue
            span = len(need)
            cb = enc.encode("cp932", errors="replace")
        else:
            continue
        if len(cb) <= span:
            elf[pos:pos + span] = cb + b"\0" * (span - len(cb))
            applied += 1
        else:
            skipped += 1
    print("applied", applied, "skipped", skipped)
    for k, o, miss in skip_list[:20]:
        print(" skip", k, hex(o) if o else "-", miss)
    open(OUT_ELF, "wb").write(bytes(elf))
    out = P.build_self(open(T + r"\nps\fagdec103\eboot.bin", "rb").read(), bytes(elf))
    open(OUT_SELF, "wb").write(out)
    print("wrote", OUT_SELF, len(out))
    build_patch2_orig_font()


def build_patch2_orig_font():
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
    stage = T + r"\modcpk_build\patch2_safe"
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
    shutil.copyfile(CN_FONT, os.path.join(stage, "app_system", "font", "font_p5.fnt"))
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
    csv = T + r"\modcpk_build\patch2_safe.csv"
    io.open(csv, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")
    out = T + r"\modcpk_build\patch2_safe.cpk"
    r = subprocess.run([cpkmakec, csv, out, f"-dir={stage}", "-align=2048", "-mode=FILENAME"],
                       cwd=os.path.dirname(cpkmakec), capture_output=True)
    print("patch2_safe entries", len(rels), "exit", r.returncode, "MB", round(os.path.getsize(out) / 2 ** 20, 2))


if __name__ == "__main__":
    main()
