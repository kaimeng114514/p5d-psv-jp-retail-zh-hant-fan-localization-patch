#!/usr/bin/env python3
"""make_manual_credits_page.py — 生成 P5D 说明书风格的贡献人员页（960x544 PNG）

用法:
    python make_manual_credits_page.py [输出路径]

依赖: Pillow；字体使用 Windows 的 msjhbd.ttc（繁体字形）。
"""
import sys
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "001.png"
W, H = 960, 544
RED = (230, 0, 18)
DARK = (13, 13, 13)
WHITE = (255, 255, 255)
YELLOW = (255, 214, 0)
GREY = (170, 170, 170)

img = Image.new("RGB", (W, H), DARK)
d = ImageDraw.Draw(img)

d.polygon([(0, 0), (W, 0), (W, 96), (0, 140)], fill=RED)
d.polygon([(0, H - 46), (W, H - 74), (W, H), (0, H)], fill=RED)

FONT = r"C:\Windows\Fonts\msjhbd.ttc"
f_title = ImageFont.truetype(FONT, 40)
f_sub = ImageFont.truetype(FONT, 17)
f_head = ImageFont.truetype(FONT, 26)
f_body = ImageFont.truetype(FONT, 20)
f_tag = ImageFont.truetype(FONT, 20)
f_small = ImageFont.truetype(FONT, 18)


def center_text(y, text, font, fill):
    w = d.textlength(text, font=font)
    d.text(((W - w) / 2, y), text, font=font, fill=fill)


center_text(20, "日版繁中漢化補丁貢獻人員名單", f_title, WHITE)
center_text(78, "PERSONA 5 DANCING IN STARLIGHT — TRADITIONAL CHINESE FAN PATCH", f_sub, (255, 220, 220))

cy = 168
for head, name in (("友情贊助", "fumi"), ("校對／測試", "凱夢"), ("程式", "deepseek")):
    d.rectangle([120, cy + 5, 128, cy + 33], fill=YELLOW)
    d.text((150, cy), head, font=f_head, fill=WHITE)
    d.text((330, cy + 1), "：", font=f_head, fill=GREY)
    d.text((368, cy), name, font=f_head, fill=RED)
    cy += 50

d.line([(120, cy + 6), (840, cy + 6)], fill=(80, 80, 80), width=2)

cy += 26
d.text((120, cy), "注 意 事 項", font=f_tag, fill=YELLOW)
cy += 34
for n in ("1.  本補丁僅供學習與交流，請於下載後 24 小時內刪除。",
          "2.  本補丁免費公開，禁止任何形式的倒賣漢化資源。",
          "3.  請支持正版遊戲，使用前請先備份存檔。"):
    d.text((120, cy), n, font=f_body, fill=WHITE)
    cy += 30

tag = "P5D 日版 繁中漢化補丁"
w = d.textlength(tag, font=f_small)
d.text((W - w - 24, H - 33), tag, font=f_small, fill=WHITE)
d.text((24, H - 33), "NOTICE", font=f_small, fill=(255, 235, 235))

img.save(OUT)
print("saved", OUT)
