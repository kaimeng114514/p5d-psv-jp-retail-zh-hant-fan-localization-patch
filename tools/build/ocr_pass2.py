#!/usr/bin/env python3
"""Second OCR pass over slots that failed in the first pass, with alternative preprocessing.
Merges results into slot_ocr.tsv (writes slot_ocr2.tsv).
"""
import io, sys
sys.path.insert(0, r"C:\dev\tmp")
import numpy as np
from PIL import Image, ImageFilter, ImageOps

T = r"C:\dev\tmp"
src = io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read()
ns = {}
exec(src.split("def main(")[0], ns)
cn = ns["load_fnt"](ns["FONT_CN"])
from rapidocr_onnxruntime import RapidOCR
ocr = RapidOCR()

rows = [l.split("\t") for l in io.open(T + r"\slot_ocr.tsv", encoding="utf-8").read().splitlines()]
results = {int(s): (t, float(c)) for s, t, c in rows}
todo = [s for s, (t, c) in results.items() if not t or len(t) != 1]


def render(slot, scale=8, pad=60, mode="gray"):
    g = 255 - cn[slot].astype(np.float32)
    if mode == "bin":
        g = np.where(g > 100, 255, 0)
    img = Image.fromarray(g.astype(np.uint8)).resize((32 * scale, 32 * scale), Image.LANCZOS)
    if mode == "blur":
        img = img.filter(ImageFilter.GaussianBlur(1.0))
    canvas = Image.new("L", (32 * scale + pad * 2, 32 * scale + pad * 2), 255)
    canvas.paste(img, (pad, pad))
    return np.asarray(canvas.convert("RGB"))


def try_slot(slot):
    best = ("", 0.0)
    for scale, pad, mode in ((8, 60, "gray"), (6, 40, "bin"), (10, 80, "blur"), (7, 50, "gray")):
        try:
            res, _ = ocr(render(slot, scale, pad, mode), use_det=False, use_cls=False, use_rec=True)
        except Exception:
            continue
        if not res:
            continue
        t, c = res[0][0], float(res[0][1])
        if len(t) == 1 and c > best[1]:
            best = (t, c)
    return best


def main():
    print("todo", len(todo))
    for k, s in enumerate(todo):
        t, c = try_slot(s)
        if t and c >= 0.2:
            results[s] = (t, c)
        if (k + 1) % 200 == 0:
            print(k + 1, "/", len(todo), flush=True)
    io.open(T + r"\slot_ocr2.tsv", "w", encoding="utf-8", newline="\n").write(
        "\n".join(f"{s}\t{results[s][0]}\t{results[s][1]:.3f}" for s in sorted(results)) + "\n")
    filled = sum(1 for s in todo if results[s][0] and len(results[s][0]) == 1)
    print("wrote slot_ocr2.tsv; recovered", filled, "of", len(todo))


if __name__ == "__main__":
    main()
