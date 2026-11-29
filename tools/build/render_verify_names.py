import io,struct,sys
sys.path.insert(0,r"C:\dev\tmp")
import numpy as np
from PIL import Image, ImageDraw
T=r"C:\dev\tmp"
src=io.open(T+r"\build_cn_ctbl2.py",encoding="utf-8").read(); ns={}
exec(src.split("def main(")[0],ns)
cn=ns["load_fnt"](T+r"\modcpk_build\font_p5_final4.fnt")
ct=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
C_off,C_end=struct.unpack_from("<II",ct,0x10)
C=list(struct.unpack_from("<%dH"%((C_end-C_off)//2),ct,C_off))
uni2idx={}
for i,u in enumerate(C):
    if u and u not in uni2idx: uni2idx[u]=i
elf=open(T+r"\nps\fagdec103\eboot_final4.elf","rb").read()
orig=open(T+r"\nps\fagdec103\eboot103.elf","rb").read()
def strip_at(off,label,rows):
    z=elf.find(b"\0",off); qs=elf[off:z].decode("utf-8","replace")
    imgs=[]
    for q in qs:
        s=uni2idx.get(ord(q))
        if s is None:
            img=Image.new("L",(48,48),200)
        else:
            g=255-cn[s].astype(np.float32)
            img=Image.fromarray(g.astype(np.uint8)).resize((48,48))
        imgs.append(img)
    W=len(imgs)*52+8
    canvas=Image.new("L",(W,rows*60+20),255)
    d=ImageDraw.Draw(canvas)
    for i,im in enumerate(imgs): canvas.paste(im,(4+i*52,8))
    d.text((4,rows*60+2),label,fill=0)
    return canvas, qs
canvases=[]
def find_off(text):
    return orig.find(text.encode("utf-8"))
targets=[("坂本 竜司",find_off("坂本 竜司")),("モルガナ",find_off("モルガナ")),("新島 真",find_off("新島 真")),("明智 吾郎",find_off("明智 吾郎")),("ジュスティーヌ",find_off("ジュスティーヌ")),("カロリーヌ",find_off("カロリーヌ")),("ジュスティーヌ＆カロリーヌ",find_off("ジュスティーヌ＆カロリーヌ"))]
for label,off in targets:
    if off<0: continue
    cv,qs=strip_at(off,label,len(canvases))
    canvases.append(cv)
H=sum(c.height for c in canvases)
W=max(c.width for c in canvases)
out=Image.new("L",(W,H),255)
y=0
for c in canvases: out.paste(c,(0,y)); y+=c.height
out.save(T+r"\verify_names_final4.png")
print("saved verify_names_final4.png", out.size)
