#!/usr/bin/env python3
"""High-readability atlas sheets for manual transcription (8x8 per sheet)."""
import io, os, sys
sys.path.insert(0, r"C:\dev\tmp")
import numpy as np
from PIL import Image, ImageDraw, ImageFont

T = r"C:\dev\tmp"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
ns = {}
exec(io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read().split("def main(")[0], ns)
cn = ns["load_fnt"](CN_FONT)

unid = [int(x) for x in io.open(T + r"\unidentified_slots.txt").read().split()]
lab = ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc", 18, index=0)
cols = 8
per = 64
cellw, cellh = 96, 104
for sheet in range((len(unid) + per - 1) // per):
    chunk = unid[sheet * per:(sheet + 1) * per]
    rows = (len(chunk) + cols - 1) // cols
    canvas = Image.new("L", (cols * cellw + 8, rows * cellh + 8), 255)
    d = ImageDraw.Draw(canvas)
    for i, s in enumerate(chunk):
        x = 4 + (i % cols) * cellw
        y = 4 + (i // cols) * cellh
        d.rectangle([x, y, x + cellw - 4, y + cellh - 4], outline=200)
        g = np.asarray(Image.fromarray(cn[s]).resize((64, 64)))
        canvas.paste(Image.fromarray(g), (x + 14, y + 4))
        d.text((x + 6, y + 72), str(s), font=lab, fill=0)
    canvas.save(T + rf"\atlas_hi_{sheet}.png")
    print("saved", sheet, len(chunk))
