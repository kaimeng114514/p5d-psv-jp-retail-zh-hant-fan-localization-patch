#!/usr/bin/env python3
"""Build the final glyph mapping (char -> CN font slot) using the OCR table, then rebuild
font3d (CN glyph at the JP index of each translated char; JP glyph as fallback) and patch2.
Also writes dyn_char_slots_ocr.json for inspection.
"""
import io, json, sys, struct
sys.path.insert(0, r"C:\dev\tmp")
import numpy as np
from PIL import ImageFont

T = r"C:\dev\tmp"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
JP_FONT = T + r"\nps\jp_font_ex\app_system\font\font_p5.fnt"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"

src = io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read()
ns = {}
exec(src.split("def main(")[0], ns)
load_fnt = ns["load_fnt"]; norm_bin = ns["norm_bin"]; render_bin = ns["render_bin"]; iou_matrix = ns["iou_matrix"]

import patch_jp_messages2 as P


def all_translation_chars():
    chars = set()
    for tsv in (r"\utf8_batch1.tsv", r"\utf8_batch2.tsv", r"\utf8_batch3.tsv", r"\eboot_sjis_trans.tsv"):
        for line in io.open(T + tsv, encoding="utf-8").read().splitlines():
            p = line.split("\t")
            if len(p) >= 3:
                chars.update(p[2].replace("|", ""))
    for jp, cn in P.TRANS:
        chars.update(cn)
    for jp, cn in P.TRANS_UTF8:
        chars.update(cn)
    chars.discard("\n")
    return chars


def main():
    cn = load_fnt(CN_FONT)
    cn_bins = np.stack([norm_bin(cn[i]) for i in range(cn.shape[0])])
    fill = cn_bins.reshape(len(cn_bins), -1).mean(axis=1)
    valid = ~((fill > 0.9) | (fill < 0.02))
    FONTS = [p for p in [r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\simhei.ttf",
                         r"C:\Windows\Fonts\msgothic.ttc", r"C:\Windows\Fonts\YuGothB.ttc"] if p and __import__("os").path.isfile(p)]
    fonts = [ImageFont.truetype(p, 40, index=0) for p in FONTS]

    # OCR table
    ocr_path = T + r"\slot_ocr2.tsv"
    import os
    if not os.path.isfile(ocr_path):
        ocr_path = T + r"\slot_ocr.tsv"
    inv = {}
    for line in io.open(ocr_path, encoding="utf-8").read().splitlines():
        s, t, c = line.split("\t")
        if len(t) == 1 and t not in inv:
            inv[t] = (int(s), float(c))
        elif len(t) == 1 and float(c) > inv[t][1]:
            inv[t] = (int(s), float(c))
    print("ocr table chars:", len(inv))

    # JP ctbl: unicode -> index
    b = open(JP_CTBL, "rb").read()
    C_off, C_end = struct.unpack_from("<II", b, 0x10)
    C = list(struct.unpack_from("<%dH" % ((C_end - C_off) // 2), b, C_off))
    uni2idx = {}
    for i, u in enumerate(C):
        if u and u not in uni2idx:
            uni2idx[u] = i

    def render_iou(ch, slot):
        best = 0.0
        tb = cn_bins[slot]
        for f in fonts:
            r = render_bin(f, ch)
            best = max(best, float(iou_matrix(np.stack([tb]), r)[0]))
        return best

    mapping = {}
    fallback = []
    report = []
    for ch in sorted(all_translation_chars()):
        u = ord(ch)
        if u < 0x3000 or 0x3040 <= u <= 0x30FF or 0xFF00 <= u <= 0xFFEF or u > 0xFFFF:
            continue
        if ch in inv:
            slot, score = inv[ch]
            iou = render_iou(ch, slot)
            report.append((ch, slot, round(score, 2), round(iou, 2), "ocr"))
            if iou >= 0.40:
                mapping[ch] = slot
                continue
        # fallback: render-based best slot
        best = (0.0, -1)
        for f in fonts:
            tb = render_bin(f, ch)
            iou_arr = iou_matrix(cn_bins, tb)
            iou_arr[~valid] = 0
            j = int(iou_arr.argmax())
            if iou_arr[j] > best[0]:
                best = (float(iou_arr[j]), j)
        if best[0] >= 0.55:
            mapping[ch] = best[1]
            report.append((ch, best[1], None, round(best[0], 2), "render"))
        else:
            fallback.append(ch)
            report.append((ch, None, None, round(best[0], 2), "jpfallback"))

    print("mapped:", len(mapping), "jp-fallback:", len(fallback), "".join(fallback))
    json.dump(mapping, io.open(T + r"\dyn_char_slots_ocr.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    io.open(T + r"\slot_report.tsv", "w", encoding="utf-8", newline="\n").write(
        "\n".join(f"{ch}\t{slot}\t{score}\t{iou}\t{how}" for ch, slot, score, iou, how in report) + "\n")
    print("wrote dyn_char_slots_ocr.json and slot_report.tsv")


if __name__ == "__main__":
    main()
