#!/usr/bin/env python3
"""OCR every glyph of the Chinese font to build a slot -> character table.
Outputs T:\\slot_ocr.tsv (slot, text, score).
"""
import io, sys, time
sys.path.insert(0, r"C:\dev\tmp")
import numpy as np
from PIL import Image, ImageFilter

T = r"C:\dev\tmp"
src = io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read()
ns = {}
exec(src.split("def main(")[0], ns)
cn = ns["load_fnt"](ns["FONT_CN"])   # (3886,32,32) 255 = ink
from rapidocr_onnxruntime import RapidOCR
ocr = RapidOCR()


def render(slot, scale=5, pad=30, blur=0.5):
    g = (255 - cn[slot].astype(np.float32))
    img = Image.fromarray(g.astype(np.uint8)).resize((32 * scale, 32 * scale), Image.LANCZOS)
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    canvas = Image.new("L", (32 * scale + pad * 2, 32 * scale + pad * 2), 255)
    canvas.paste(img, (pad, pad))
    return np.asarray(canvas.convert("RGB"))


def main():
    n = cn.shape[0]
    out = []
    t0 = time.time()
    for s in range(n):
        txt = ""
        sc = 0.0
        try:
            res, _ = ocr(render(s), use_det=False, use_cls=False, use_rec=True)
            if res:
                txt = res[0][0]
                sc = float(res[0][1])
        except Exception:
            pass
        out.append((s, txt, sc))
        if (s + 1) % 200 == 0:
            print(s + 1, "/", n, f"{time.time()-t0:.0f}s", flush=True)
    io.open(T + r"\slot_ocr.tsv", "w", encoding="utf-8", newline="\n").write(
        "\n".join(f"{s}\t{txt}\t{sc:.3f}" for s, txt, sc in out) + "\n")
    print("wrote slot_ocr.tsv", len(out))


if __name__ == "__main__":
    main()
