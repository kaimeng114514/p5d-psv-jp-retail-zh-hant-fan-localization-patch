import io,json,sys,struct
sys.path.insert(0,r"C:\dev\tmp")
import numpy as np
from PIL import Image, ImageDraw, ImageFont
T=r"C:\dev\tmp"
src=io.open(T+r"\build_cn_ctbl2.py",encoding="utf-8").read(); ns={}
exec(src.split("def main(")[0],ns)
cn=ns["load_fnt"](T+r"\modcpk_build\font_p5_final4.fnt")
norm=ns["norm_bin"]; render=ns["render_bin"]
f=ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc",40,index=0)
m=json.load(io.open(T+r"\final4_map.json",encoding="utf-8"))
inv=m["inv"]; spare=m["spare"]
ct=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
C=list(struct.unpack_from("<3886H",ct,0x1950))
u2={}
for i,u in enumerate(C):
    if u and u not in u2: u2[u]=i
items=[]
for ch,info in spare.items():
    items.append((ch,info))
items.sort(key=lambda kv: kv[1][2])
cols=20; cw=64; chh=86
rows=(len(items)+cols-1)//cols
canvas=Image.new("L",(cols*cw*2+16,rows*chh+10),255)
d=ImageDraw.Draw(canvas)
for i,(ch,info) in enumerate(items):
    x=4+(i%cols)*cw*2; y=6+(i//cols)*chh
    # intended
    ti=render(f,ch)
    im1=Image.fromarray((ti*255).astype(np.uint8)).resize((28,28))
    canvas.paste(im1,(x,y))
    # displayed
    slot=u2[ord(inv[ch])]
    g=255-cn[slot].astype(np.float32)
    im2=Image.fromarray(g.astype(np.uint8)).resize((28,28))
    canvas.paste(im2,(x+30,y))
    d.text((x,y+30),f"{ch}",fill=0)
    d.text((x,y+44),f"{info[2]:.2f} s{slot}",fill=0)
canvas.save(T+r"\qa_spare.png")
print("saved qa_spare.png",canvas.size,"items",len(items))
