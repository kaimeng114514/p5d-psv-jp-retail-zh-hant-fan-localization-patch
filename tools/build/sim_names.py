import io,struct,sys
sys.path.insert(0,r"C:\dev\tmp")
import numpy as np
from PIL import Image
T=r"C:\dev\tmp"
src=io.open(T+r"\build_cn_ctbl2.py",encoding="utf-8").read(); ns={}
exec(src.split("def main(")[0],ns)
cn=ns["load_fnt"](T+r"\modcpk_build\font_p5_plus.fnt")
from rapidocr_onnxruntime import RapidOCR
ocr=RapidOCR()
C=list(struct.unpack_from("<3886H",open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read(),0x1950))
uni2idx={}
for i,u in enumerate(C):
    if u and u not in uni2idx: uni2idx[u]=i
def recog(slot):
    g=255-cn[slot].astype(np.float32)
    img=np.asarray(Image.fromarray(g.astype(np.uint8)).resize((160,160),Image.LANCZOS))
    canvas=Image.new("L",(240,240),255); canvas.paste(Image.fromarray(img),(40,40))
    res,_=ocr(np.asarray(canvas.convert("RGB")),use_det=False,use_cls=False,use_rec=True)
    return res[0][0] if res else "?"
plus=open(T+r"\nps\fagdec103\eboot_plus.elf","rb").read()
for off_hex,label in (("0x2f5fec","モルガナ"),("0x2f9104","ジュスティーヌ＆カロリーヌ")):
    off=int(off_hex,16); z=plus.find(b"\0",off); qs=plus[off:z].decode("utf-8")
    out=[]
    for q in qs:
        if q in "＆": out.append(q); continue
        s=uni2idx.get(ord(q))
        out.append(recog(s) if s is not None else "?")
    print(label,"->",repr(qs),"displays:", "".join(out))
