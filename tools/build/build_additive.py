#!/usr/bin/env python3
"""Additive-only build: official baseline (unmodified eboot/font/ctbl + official CN data)
plus Chinese replacements for eboot dynamic strings, done purely by re-encoding each string
with "display codes" (no font edits at all).

For a display character c we need a slot s whose ORIGINAL CN font glyph is c and whose
JP-ctbl entry C[s] is the *first* occurrence of its codepoint (so the engine maps C[s] -> s).
Coverage is maximised by searching all 3886 slots by render IoU.  Strings whose characters
cannot all be encoded are left untouched (still readable Japanese original).
"""
import io, json, os, struct, subprocess, sys
import numpy as np
from PIL import ImageFont

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_ORIG = T + r"\nps\fagdec103\eboot103.elf"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
OUT_ELF = T + r"\nps\fagdec103\eboot_additive.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_additive.bin"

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

    # reachable slots: first occurrence only
    reach = [s for s in range(len(C)) if C[s] and uni2idx.get(C[s]) == s and valid[s]]
    print("reachable slots:", len(reach))
    reach_bins = cn_bins[reach]
    fonts = [ImageFont.truetype(p, 40, index=0) for p in
             [r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\simhei.ttf",
              r"C:\Windows\Fonts\msgothic.ttc", r"C:\Windows\Fonts\YuGothB.ttc"] if os.path.isfile(p)]

    # needed chars
    entries = bh.collect_entries()
    needed = set()
    for e in entries:
        for ch in e[2]:
            c2 = CONV.get(ch, ch)
            if bh.is_cjk(c2):
                needed.add(c2)
    print("needed cjk chars:", len(needed))

    inv = {}
    report = []
    for ch in sorted(needed):
        ious = None
        for f in fonts:
            tb = render_bin(f, ch)
            v = iou_matrix(reach_bins, tb)
            ious = v if ious is None else np.maximum(ious, v)
        k = int(ious.argmax())
        score = float(ious[k])
        if score >= 0.50:
            s = reach[k]
            inv[ch] = chr(C[s])
            report.append((ch, s, round(score, 3)))
    print("encodable chars:", len(inv), "/", len(needed))
    unresolved = [c for c in needed if c not in inv]
    print("unresolved:", "".join(unresolved))
    io.open(T + r"\additive_report.tsv", "w", encoding="utf-8", newline="\n").write(
        "\n".join(f"{c}\t{s}\t{sc}" for c, s, sc in report) + "\n")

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
    applied = skipped = 0
    skipped_list = []
    for off, kind, text, jp in entries:
        enc, miss = encode(text)
        if miss:
            skipped += 1
            skipped_list.append((hex(off) if off else kind, miss))
            continue
        if kind == "cp932":
            cb = enc.encode("cp932", errors="replace")
            pos = off + 6
            span = ELF_ORIG_LEN(pos)
        elif kind == "utf8":
            cb = enc.encode("utf-8")
            pos = off
            span = ELF_ORIG_LEN(pos)
        elif kind == "utf8_direct":
            cb = text.encode("utf-8")
            pos = off
            span = ELF_ORIG_LEN(pos)
        elif kind == "utf8_search":
            need = jp.encode("utf-8")
            pos = elf_orig.find(need)
            if pos < 0:
                skipped += 1
                continue
            span = len(need); cb = enc.encode("utf-8")
        elif kind == "cp932_search":
            need = jp.encode("cp932")
            pos = elf_orig.find(need)
            if pos < 0:
                skipped += 1
                continue
            span = len(need); cb = enc.encode("cp932", errors="replace")
        else:
            continue
        if len(cb) <= span:
            elf[pos:pos + span] = cb + b"\0" * (span - len(cb))
            applied += 1
        else:
            skipped += 1
    print("applied:", applied, "skipped:", skipped)
    for x in skipped_list[:25]:
        print("  skip", x)
    open(OUT_ELF, "wb").write(bytes(elf))
    out = P.build_self(open(T + r"\nps\fagdec103\eboot.bin", "rb").read(), bytes(elf))
    open(OUT_SELF, "wb").write(out)
    print("wrote", OUT_SELF, len(out))


elf_orig = None


def ELF_ORIG_LEN(pos):
    global elf_orig
    if elf_orig is None:
        elf_orig = open(ELF_ORIG, "rb").read()
    return elf_orig.find(b"\0", pos) - pos


if __name__ == "__main__":
    main()
