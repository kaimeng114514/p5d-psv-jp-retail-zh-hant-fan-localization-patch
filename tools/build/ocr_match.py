import io,sys
T=r"C:\dev\tmp"
sys.path.insert(0,T)
import numpy as np
from PIL import Image
src=io.open(T+r"\build_combined_font.py",encoding="utf-8").read(); ns={}
exec(src.split("def main(")[0],ns)
def glyphs(p):
    b=open(p,"rb").read(); info=ns["parse_font"](b); raw=ns["decode_stream"](b,info); bpg=info["bpg"]
    return [np.frombuffer(raw[i*bpg+6:(i+1)*bpg],dtype=np.uint8).reshape(32,32) for i in range(len(raw)//bpg)]
f2=np.stack([g>127 for g in glyphs(T+r"\modcpk_build\font_p5_combined2.fnt")])
# ctbl 反查
import struct
jpct=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
C_off,C_end=struct.unpack_from("<II",jpct,0x10)
C=list(struct.unpack_from("<%dH"%((C_end-C_off)//2),jpct,C_off))
img=Image.open(r"C:\dev\tmp\shots4\bj-2026-11-29-140124.jpg").convert("L")
a=np.asarray(img).astype(np.float32)
def norm(arr,size=32,th=0.35):
    m=arr>32
    ys,xs=np.where(m)
    if len(xs)==0: return np.zeros((size,size),bool)
    s=arr[ys.min():ys.max()+1, xs.min():xs.max()+1]
    ah,aw=s.shape; sc=min(size/aw,size/ah)
    nw,nh=max(1,int(round(aw*sc))),max(1,int(round(ah*sc)))
    im=np.asarray(Image.fromarray(s.astype(np.uint8)).resize((nw,nh),Image.BILINEAR)).astype(np.float32)/255.0
    can=np.zeros((size,size),np.float32); y0,x0=(size-nh)//2,(size-nw)//2
    can[y0:y0+nh,x0:x0+nw]=im
    return can>th
def iou(tb):
    inter=(f2&tb).reshape(len(f2),-1).sum(axis=1); union=(f2|tb).reshape(len(f2),-1).sum(axis=1)
    return inter/np.maximum(union,1)
def seg_line(y0,y1,x0=340,x1=660):
    sub=a[y0:y1,x0:x1]
    mask=sub>150
    cols=np.where(mask.sum(axis=0)>0)[0]
    groups=[]; start=None; prev=None
    if len(cols)==0: return []
    for c in cols:
        if start is None: start=c
        elif c-prev>1: groups.append((start,prev)); start=c
        prev=c
    groups.append((start,prev))
    out=[]
    for g0,g1 in groups:
        crop=a[y0:y1, x0+g0:x0+g1+1]
        out.append(norm(crop))
    return out
for (y0,y1,label) in ((248,272,"line1"),(272,296,"line2")):
    gs=seg_line(y0,y1)
    print(label,"glyphs:",len(gs))
    for i,tb in enumerate(gs):
        sc=iou(tb); idx=int(sc.argmax())
        top=sorted(range(len(sc)), key=lambda k:-sc[k])[:3]
        print(f"  g{i}: top",[(k, hex(C[k]), round(float(sc[k]),2)) for k in top])
