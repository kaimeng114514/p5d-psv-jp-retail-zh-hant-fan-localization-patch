import io,struct,sys,json,os
sys.path.insert(0,r"C:\dev\tmp")
import numpy as np
from PIL import Image, ImageDraw, ImageFont
T=r"C:\dev\tmp"
CN_FONT=T+r"\modcpk_build\mod\app_system\font\font_p5.fnt"
ns={}
exec(io.open(T+r"\build_cn_ctbl2.py",encoding="utf-8").read().split("def main(")[0],ns)
load_fnt=ns["load_fnt"]
import importlib.util
spec=importlib.util.spec_from_file_location("bh",T+r"\build_hybrid2.py")
bh=importlib.util.module_from_spec(spec); spec.loader.exec_module(bh)
CONV=dict(bh.CONV)
CONV.update({"竜":"龍","悪":"惡","説":"說","実":"實","読":"讀","売":"賣","帰":"歸","雑":"雜","発":"發","変":"變","戦":"戰","戯":"戲","囲":"圍","図":"圖"})
VARIANT={"真":"眞","說":"說","溫":"溫","為":"為","毎":"毎","者":"者"}
cn=load_fnt(CN_FONT)
best=json.load(io.open(T+r"\ocr_slot_map.json",encoding="utf-8"))
entries=bh.collect_entries()
needed=set()
for e in entries:
    for ch in e[2]:
        d=VARIANT.get(CONV.get(ch,ch),CONV.get(ch,ch))
        if bh.is_cjk(d): needed.add(d)
print("needed",len(needed),"ocr-mapped",len([c for c in needed if c in best]))
items=[(c,best[c]) for c in sorted(needed) if c in best]
lab_font=ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc",22,index=0)
per=132; cols=12
for sheet in range((len(items)+per-1)//per):
    chunk=items[sheet*per:(sheet+1)*per]
    rows=(len(chunk)+cols-1)//cols
    canvas=Image.new("L",(cols*82+8,rows*78+8),255); d=ImageDraw.Draw(canvas)
    for i,(ch,(s,conf)) in enumerate(chunk):
        x=4+(i%cols)*82; y=4+(i//cols)*78
        g=np.asarray(Image.fromarray(cn[int(s)]).resize((48,48)))
        canvas.paste(Image.fromarray(g),(x+16,y))
        d.text((x+4,y+50),ch,font=lab_font,fill=0)
        d.text((x+34,y+52),str(int(s)),font=lab_font,fill=0)
    canvas.save(T+rf"\qa_need_{sheet}.png")
    print("saved",sheet,len(chunk))
