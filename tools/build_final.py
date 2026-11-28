#!/usr/bin/env python3
"""build_final.py: build the patched font.ctbl (Chinese slot -> Unicode) for the translated eboot
text, plus a render-check sheet of every translated string rendered with the Chinese font.
"""
import io
import json
import re
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont

T = r"C:\dev\tmp"
FONT_CN = T + r"\cmp_asia\app_system\font\c_font_p5.fnt"
CTBL = T + r"\ctbl\jp.ctbl"
OUT_CTBL = T + r"\font_cn_final.ctbl"

# JIS shinjitai / variants that must map onto the slot holding the traditional glyph,
# or vice versa.  Keys: character as written in our translations.
FIXUPS = {
    "全": 788, "刷": 3650, "回": 1460, "増": 1491, "変": 1450, "学": 893, "播": 1463,
    "景": 1939, "服": 864, "期": 878, "模": 1446, "機": 837, "歌": 1799, "正": 1175,
    "為": 1469, "現": 834, "窗": 3624, "端": 1569, "終": 761, "網": 955, "編": 2555,
    "觀": 1486, "認": 1441, "語": 1510, "課": 2362, "調": 1338, "請": 1497, "路": 1541,
    "踏": 2404, "進": 1475, "鈕": 1561, "開": 1443,
    "壊": 1402, "状": 1608, "没": 1657, "應": 2087, "遲": 1552,
}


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


def parse_pairs():
    src = io.open(T + r"\patch_jp_messages.py", encoding="utf-8").read()
    pairs = []
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"', src):
        pairs.append((m.group(1).replace("\\n", "\n"), m.group(2).replace("\\n", "\n")))
    return pairs


def main():
    cn = load_fnt(FONT_CN)
    base = json.load(open(T + r"\cn_slot_map5.json", encoding="utf-8"))
    mp = {ch: d["slot"] for ch, d in base.items()}
    mp.update(FIXUPS)

    pairs = parse_pairs()
    used = set()
    for _jp, t in pairs:
        for ch in t:
            if ord(ch) > 0x7F:
                used.add(ch)
    missing = sorted(ch for ch in used if ch not in mp)
    print("used", len(used), "missing", "".join(missing) or "-")

    # 读原始 C 表
    ct = bytearray(open(CTBL, "rb").read())
    f6 = struct.unpack_from("<6I", ct, 8)
    c_off, c_end = f6[2], f6[3]
    C = list(struct.unpack_from("<%dH" % ((c_end - c_off) // 2), ct, c_off))

    # 对用到的字，先从原表里清掉旧槽位（避免引擎反查命中日文字库槽位）
    for u in sorted(ord(ch) for ch in used):
        for i, v in enumerate(C):
            if v == u:
                C[i] = 0
    # 写入新槽位
    for ch in sorted(used):
        slot = mp.get(ch)
        if slot is None:
            continue
        C[slot] = ord(ch)
    struct.pack_into("<%dH" % len(C), ct, c_off, *C)
    open(OUT_CTBL, "wb").write(ct)
    print("wrote", OUT_CTBL, len(ct))

    # 渲染每个译文串（目标系统字体 vs 游戏字库）
    f_sys = ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc", 26, index=0)
    cell = 32
    per = 5
    for ci in range(0, len(pairs), per):
        chunk = pairs[ci:ci + per]
        W = max(len(t) for _j, t in chunk) * cell + 40
        img = Image.new("RGB", (W, cell * 2 * len(chunk) + 6), (20, 20, 20))
        d = ImageDraw.Draw(img)
        for r, (_jp, t) in enumerate(chunk):
            d.text((2, r * cell * 2 + 2), t, font=f_sys, fill=(255, 255, 255))
            x = 2
            for ch in t:
                slot = mp.get(ch)
                if ord(ch) > 0x7F and slot is not None:
                    g = Image.fromarray(cn[slot]).convert("RGB").resize((cell - 4, cell - 4))
                    img.paste(g, (x, r * cell * 2 + cell))
                else:
                    d.text((x, r * cell * 2 + cell - 2), ch, font=f_sys, fill=(255, 255, 120))
                x += cell
        img.save(T + f"\\final_check{ci // per}.png")
    print("sheets", (len(pairs) + per - 1) // per)


if __name__ == "__main__":
    main()
