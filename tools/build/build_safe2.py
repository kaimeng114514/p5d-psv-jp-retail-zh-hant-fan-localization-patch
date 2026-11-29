#!/usr/bin/env python3
"""Rebuild the char->display-code map by verifying ALL candidate slots per character with
render IoU (instead of trusting the highest OCR score), then rebuild the safe package
(original Chinese font, no font modifications)."""
import io, json, os, struct, subprocess, shutil, sys
import numpy as np
from PIL import ImageFont

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_ORIG = T + r"\nps\fagdec103\eboot103.elf"
ELF_DFIX = T + r"\nps\fagdec103\eboot_dfix.elf"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
OUT_ELF = T + r"\nps\fagdec103\eboot_safe2.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_safe2.bin"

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
    fonts = [ImageFont.truetype(p, 40, index=0) for p in
             [r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\msgothic.ttc", r"C:\Windows\Fonts\YuGothB.ttc"] if os.path.isfile(p)]
    # candidates: char -> [slots]
    cands = {}
    for path in (T + r"\slot_ocr3.tsv", T + r"\slot_ocr2.tsv", T + r"\slot_ocr.tsv"):
        if not os.path.isfile(path):
            continue
        for line in io.open(path, encoding="utf-8").read().splitlines():
            s, t, c = line.split("\t")
            if len(t) != 1:
                continue
            s = int(s)
            if s in cands.get(t, []):
                continue
            q = C[s] if s < len(C) else 0
            if not q or uni2idx.get(q) != s:
                continue
            cands.setdefault(t, []).append(s)
    print("candidate map chars:", len(cands))

    # collect needed chars (after conversion)
    needed = set()
    for e in bh.collect_entries():
        for ch in e[2]:
            c2 = CONV.get(ch, ch)
            if bh.is_cjk(c2):
                needed.add(c2)
    print("needed cjk chars:", len(needed))

    inv = {}
    report = []
    for ch in sorted(needed):
        best = (0.0, None)
        for s in cands.get(ch, []):
            tb = cn_bins[s]
            v = 0.0
            for f in fonts:
                r = render_bin(f, ch)
                v = max(v, float(iou_matrix(np.stack([tb]), r)[0]))
            if v > best[0]:
                best = (v, s)
        if best[1] is not None and best[0] >= 0.40:
            inv[ch] = chr(C[best[1]])
            report.append((ch, best[1], round(best[0], 3)))
    print("verified mapping:", len(inv), "/", len(needed))
    missing = [c for c in needed if c not in inv]
    print("unresolved:", "".join(missing))
    json.dump(report, io.open(T + r"\display_verified.tsv", "w", encoding="utf-8"), ensure_ascii=False, indent=0)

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

    entries = bh.collect_entries()
    elf = bytearray(open(ELF_DFIX, "rb").read())
    applied = skipped = 0
    for off, kind, text, jp in entries:
        enc, miss = encode(text)
        if miss:
            skipped += 1
            continue
        if kind == "cp932":
            cb = enc.encode("cp932", errors="replace"); pos = off + 6
            span = orig_span(pos, b"\0")
        elif kind == "utf8":
            cb = enc.encode("utf-8"); pos = off
            span = orig_span(pos, b"\0")
        elif kind == "utf8_direct":
            cb = text.encode("utf-8"); pos = off
            span = orig_span(pos, b"\0")
        elif kind == "utf8_search":
            need = jp.encode("utf-8"); pos = open(ELF_ORIG, "rb").read().find(need)
            if pos < 0:
                skipped += 1; continue
            span = len(need); cb = enc.encode("utf-8")
        elif kind == "cp932_search":
            need = jp.encode("cp932"); pos = open(ELF_ORIG, "rb").read().find(need)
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


_ORIG = None


def orig_span(pos, marker):
    global _ORIG
    if _ORIG is None:
        _ORIG = open(ELF_ORIG, "rb").read()
    return _ORIG.find(marker, pos) - pos


if __name__ == "__main__":
    main()
