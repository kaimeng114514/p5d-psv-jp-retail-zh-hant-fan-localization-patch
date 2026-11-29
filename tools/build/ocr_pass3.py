#!/usr/bin/env python3
"""OCR pass 3 for the slots that still lack a single-character result, using many
preprocessing variants. Writes slot_ocr3.tsv (merged)."""
import io, os, sys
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

base = T + r"\slot_ocr2.tsv"
if not os.path.isfile(base):
    base = T + r"\slot_ocr.tsv"
rows = [l.split("\t") for l in io.open(base, encoding="utf-8").read().splitlines()]
res = {int(s): [t, float(c)] for s, t, c in rows}
todo = [s for s, (t, c) in res.items() if not t or len(t) != 1]
print("todo:", len(todo))


def variants(slot):
    g0 = 255 - cn[slot].astype(np.float32)
    for scale, pad, blur, th in [
        (4, 24, 0.0, None), (6, 36, 1.2, None), (8, 48, 0.0, 90),
        (10, 60, 1.6, None), (5, 30, 0.0, 140), (7, 42, 0.8, 110),
    ]:
        g = g0
        if th is not None:
            g = np.where(g > th, 255.0, 0.0)
        img = Image.fromarray(g.astype(np.uint8)).resize((32 * scale, 32 * scale), Image.LANCZOS)
        if blur:
            img = img.filter(ImageFilter.GaussianBlur(blur))
        canvas = Image.new("L", (32 * scale + pad * 2, 32 * scale + pad * 2), 255)
        canvas.paste(img, (pad, pad))
        yield np.asarray(canvas.convert("RGB"))


def main():
    got = 0
    for k, s in enumerate(todo):
        best = ("", 0.0)
        for arr in variants(s):
            try:
                out, _ = ocr(arr, use_det=False, use_cls=False, use_rec=True)
            except Exception:
                continue
            if not out:
                continue
            t, c = out[0][0], float(out[0][1])
            if len(t) == 1 and c > best[1]:
                best = (t, c)
        if best[0]:
            res[s] = [best[0], best[1]]
            got += 1
        if (k + 1) % 100 == 0:
            print(k + 1, "/", len(todo), "got", got, flush=True)
    io.open(T + r"\slot_ocr3.tsv", "w", encoding="utf-8", newline="\n").write(
        "\n".join(f"{s}\t{res[s][0]}\t{res[s][1]:.3f}" for s in sorted(res)) + "\n")
    print("wrote slot_ocr3.tsv, recovered", got, "of", len(todo))


if __name__ == "__main__":
    main()
