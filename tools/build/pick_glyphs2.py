#!/usr/bin/env python3
"""For selected characters, render a comparison sheet:
   [system-rendered char] + CN glyph at current mapping slot + top-5 IoU candidate slots.
   Used to visually pick the correct CN slot when recognition is wrong.
"""
import io, json, os, sys
sys.path.insert(0, r"C:\dev\tmp")
import numpy as np
from PIL import Image, ImageDraw, ImageFont

T = r"C:\dev\tmp"
src = io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read()
ns = {}
exec(src.split("def main(")[0], ns)
load_fnt = ns["load_fnt"]; norm_bin = ns["norm_bin"]; render_bin = ns["render_bin"]; iou_matrix = ns["iou_matrix"]

FONTS = [p for p in [r"C:\Windows\Fonts\msjhbd.ttc", r"C:\Windows\Fonts\simhei.ttf",
                     r"C:\Windows\Fonts\msgothic.ttc", r"C:\Windows\Fonts\YuGothB.ttc"] if os.path.isfile(p)]
cn = load_fnt(ns["FONT_CN"])
cn_bins = np.stack([norm_bin(cn[i]) for i in range(cn.shape[0])])
fill = cn_bins.reshape(len(cn_bins), -1).mean(axis=1)
valid = ~((fill > 0.9) | (fill < 0.02))
fonts = [ImageFont.truetype(p, 40, index=0) for p in FONTS]
dyn = json.load(io.open(T + r"\dyn_char_slots.json", encoding="utf-8"))

chars = sys.argv[1:] if len(sys.argv) > 1 else ["重", "始", "説", "明", "要", "確", "認", "看", "観", "觀"]
scale = 4
cell = 32 * scale
img = Image.new("RGB", (cell * 8 + 200, (cell + 12) * len(chars)), (20, 20, 20))
d = ImageDraw.Draw(img)
f_lab = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 10)
for r, ch in enumerate(chars):
    y = r * (cell + 12)
    timg = Image.new("L", (64, 64), 0)
    ImageDraw.Draw(timg).text((8, 8), ch, font=fonts[0], fill=255)
    img.paste(timg.convert("RGB").resize((cell, cell)), (0, y))
    d.text((0, y + cell - 4), ch, font=f_lab, fill=(120, 255, 120))
    ious = None
    for f in fonts:
        tb = render_bin(f, ch)
        iou = iou_matrix(cn_bins, tb)
        iou[~valid] = 0
        ious = iou if ious is None else np.maximum(ious, iou)
    top = [int(x) for x in np.argsort(ious)[::-1][:5]]
    cand = []
    if ch in dyn:
        cand.append(dyn[ch])
    for s in top:
        if s not in cand:
            cand.append(s)
    for k, s in enumerate(cand[:7]):
        x = 30 + k * (cell + 20)
        g = Image.fromarray(cn[s], mode="L").convert("RGB").resize((cell, cell))
        img.paste(g, (x, y))
        d.text((x, y + cell - 4), f"{s} {ious[s]:.2f}", font=f_lab, fill=(255, 120, 120))
img.save(T + r"\pick_glyphs.png")
print("saved pick_glyphs.png rows:", chars)
print("current:", [(c, dyn.get(c)) for c in chars])
