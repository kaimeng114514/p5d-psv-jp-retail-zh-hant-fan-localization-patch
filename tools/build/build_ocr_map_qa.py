#!/usr/bin/env python3
"""Build a CN-font glyph map ONLY from OCR-identified slots, then render QA sheets so the
mapping can be visually verified (label char vs the actual glyph in the Traditional Chinese font).
No font modification.
"""
import io, struct, sys, json, os
sys.path.insert(0, r"C:\dev\tmp")
import numpy as np
from PIL import Image, ImageDraw, ImageFont

T = r"C:\dev\tmp"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"

ns = {}
exec(io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read().split("def main(")[0], ns)
load_fnt = ns["load_fnt"]

ct = open(JP_CTBL, "rb").read()
C_off, C_end = struct.unpack_from("<II", ct, 0x10)
C = list(struct.unpack_from("<%dH" % ((C_end - C_off) // 2), ct, C_off))
uni2idx = {}
for i, u in enumerate(C):
    if u and u not in uni2idx:
        uni2idx[u] = i

cn = load_fnt(CN_FONT)

# collect OCR single-char entries per slot (best confidence)
slot_ocr = {}
for f in ("slot_ocr3.tsv", "slot_ocr2.tsv", "slot_ocr.tsv"):
    path = T + "\\" + f
    if not os.path.isfile(path):
        continue
    for line in io.open(path, encoding="utf-8").read().splitlines():
        s, t, c = line.split("\t")
        s = int(s)
        if len(t) != 1:
            continue
        if s not in slot_ocr or float(c) > slot_ocr[s][1]:
            slot_ocr[s] = (t, float(c))

# char -> best slot (unique, reachable)
best = {}
for s, (ch, conf) in slot_ocr.items():
    if s >= len(C) or not C[s] or uni2idx.get(C[s]) != s:
        continue
    if ch not in best or conf > best[ch][1]:
        best[ch] = (s, conf)
print("OCR-mapped chars:", len(best))
json.dump({ch: [s, c] for ch, (s, c) in best.items()},
          io.open(T + r"\ocr_slot_map.json", "w", encoding="utf-8"), ensure_ascii=False)

# QA sheets: label char (system font) + CN glyph
lab_font = ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc", 22, index=0)
items = sorted(best.items(), key=lambda kv: kv[1][0])
per = 132
cols = 12
for sheet in range((len(items) + per - 1) // per):
    chunk = items[sheet * per:(sheet + 1) * per]
    cellw, cellh = 76, 74
    rows = (len(chunk) + cols - 1) // cols
    canvas = Image.new("L", (cols * cellw + 8, rows * cellh + 8), 255)
    d = ImageDraw.Draw(canvas)
    for i, (ch, (s, conf)) in enumerate(chunk):
        x = 4 + (i % cols) * cellw
        y = 4 + (i // cols) * cellh
        g = np.asarray(Image.fromarray(cn[s]).resize((48, 48)))
        canvas.paste(Image.fromarray(g), (x + 12, y))
        d.text((x + 4, y + 50), ch, font=lab_font, fill=0)
        d.text((x + 30, y + 52), str(s), font=lab_font, fill=0)
    canvas.save(T + rf"\qa_map_{sheet}.png")
    print("saved", rf"qa_map_{sheet}.png", len(chunk))
