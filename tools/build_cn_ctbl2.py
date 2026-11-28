#!/usr/bin/env python3
"""build_cn_ctbl2.py: recognise the Chinese data font's glyph slots and rebuild font.ctbl.

We render every character our translated eboot text needs with several system CJK fonts, compare
the normalised binary glyph against the Chinese font's glyphs with IoU and assign the best slot.
Outputs:
  cn_slot_map.json      char -> slot
  verify_pairs.png      visual check sheet: system glyph | chosen CN glyph
"""
import io
import json
import os
import re
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont

T = r"C:\dev\tmp"
FONT_CN = T + r"\cmp_asia\app_system\font\c_font_p5.fnt"

FONTS = [
    (r"C:\Windows\Fonts\msjhbd.ttc", 0),
    (r"C:\Windows\Fonts\msjh.ttc", 0),
    (r"C:\Windows\Fonts\simhei.ttf", 0),
    (r"C:\Windows\Fonts\msgothic.ttc", 0),
    (r"C:\Windows\Fonts\YuGothB.ttc", 0),
]
# sanity anchor: 音 is slot 1318 in the Chinese font
ANCHOR = ("音", 1318)


def load_fnt(path):
    b = open(path, "rb").read()
    width, height = struct.unpack_from("<HH", b, 8)
    _, up, dp = struct.unpack_from("<III", b, 12)
    hs, ds, cb, unk, bpg, uu, gc, gps, us = struct.unpack_from("<IIIIHHIII", b, dp)
    dpp = dp + hs
    dct = [struct.unpack_from("<3H", b, dpp + i * 6) for i in range(ds // 6)]
    cd = dpp + ds + gps
    data = b[cd:cd + cb]
    out = bytearray()
    temp = 0
    for byte in data:
        v = byte
        for _ in range(8):
            temp = dct[temp][(v % 2) + 1]
            v >>= 1
            if dct[temp][1] == 0:
                out.append(dct[temp][2])
                temp = 0
    n = len(out) // bpg
    pix = np.zeros((n, height, width), dtype=np.uint8)
    for i in range(n):
        pix[i] = np.frombuffer(out[i * bpg + 6:i * bpg + 6 + width * height],
                               dtype=np.uint8).reshape(height, width)
    return pix


def norm_bin(arr, size=32, th=0.35):
    m = arr > 32
    ys, xs = np.where(m)
    if len(xs) == 0:
        return np.zeros((size, size), bool)
    a = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
    ah, aw = a.shape
    scale = min(size / aw, size / ah)
    nw, nh = max(1, int(round(aw * scale))), max(1, int(round(ah * scale)))
    im = Image.fromarray(a.astype(np.uint8)).resize((nw, nh), Image.BILINEAR)
    arr2 = np.asarray(im).astype(np.float32) / 255.0
    can = np.zeros((size, size), np.float32)
    y0, x0 = (size - nh) // 2, (size - nw) // 2
    can[y0:y0 + nh, x0:x0 + nw] = arr2
    return can > th


def render_bin(font, ch, size=40):
    t = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(t).text((size // 2, size // 2), ch, font=font, fill=255)
    return norm_bin(np.asarray(t))


def iou_matrix(cn_bins, tb):
    inter = (cn_bins & tb).reshape(len(cn_bins), -1).sum(axis=1)
    union = (cn_bins | tb).reshape(len(cn_bins), -1).sum(axis=1)
    return inter / np.maximum(union, 1)


def parse_translation_chars():
    src = io.open(T + r"\patch_jp_messages.py", encoding="utf-8").read()
    chars = set()
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"', src):
        s = m.group(2).replace("\\n", "\n")
        for ch in s:
            if ord(ch) > 0x7F:
                chars.add(ch)
    return chars


def main():
    cn = load_fnt(FONT_CN)
    print("CN font", cn.shape)
    cn_bins = np.stack([norm_bin(cn[i]) for i in range(cn.shape[0])])
    fill = cn_bins.reshape(len(cn_bins), -1).mean(axis=1)
    valid = ~((fill > 0.9) | (fill < 0.02))
    print("valid slots", int(valid.sum()))

    fonts = []
    for path, idx in FONTS:
        try:
            f = ImageFont.truetype(path, 40, index=idx)
        except Exception as e:
            print("font fail", path, e)
            continue
        tb = render_bin(f, ANCHOR[0])
        iou = iou_matrix(cn_bins, tb)
        iou[~valid] = 0
        top = int(iou.argmax())
        ok = top == ANCHOR[1]
        print(f"{os.path.basename(path)}: anchor {ANCHOR[0]} -> {top} ({iou[top]:.3f}) {'OK' if ok else 'DISABLED'}")
        if ok:
            fonts.append((os.path.basename(path), f))

    chars = sorted(parse_translation_chars())
    print("chars", len(chars))
    mapping = {}
    details = {}
    for ch in chars:
        best = (0.0, -1, "")
        for name, f in fonts:
            tb = render_bin(f, ch)
            iou = iou_matrix(cn_bins, tb)
            iou[~valid] = 0
            j = int(iou.argmax())
            if iou[j] > best[0]:
                best = (float(iou[j]), j, name)
        mapping[ch] = best[1]
        details[ch] = best
        print(f"{ch} U+{ord(ch):04X} slot {best[1]} iou {best[0]:.3f} via {best[2]}")

    json.dump({ch: {"slot": int(s), "iou": round(v, 4), "font": n}
               for ch, (v, s, n) in details.items()},
              open(T + r"\cn_slot_map.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # verification sheet: system render vs chosen CN glyph, 2 columns
    cell = 36
    rows = len(chars)
    img = Image.new("RGB", (cell * 2 + 60, cell * rows), (25, 25, 25))
    d = ImageDraw.Draw(img)
    f_sys = ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc", 28, index=0)
    f_lab = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 9)
    for r, ch in enumerate(chars):
        d.text((2, r * cell + 2), ch, font=f_sys, fill=(255, 255, 255))
        slot = mapping[ch]
        g = Image.fromarray(cn[slot]).convert("RGB")
        img.paste(g, (cell + 2, r * cell + 2))
        d.text((cell * 2 + 4, r * cell + 2), f"{ord(ch):04X} {slot}", font=f_lab, fill=(255, 120, 120))
    img.save(T + r"\verify_pairs.png")
    print("wrote verify_pairs.png")


if __name__ == "__main__":
    main()
