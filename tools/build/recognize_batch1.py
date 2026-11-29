import io,json,os,sys,struct
sys.path.insert(0,r"C:\dev\tmp")
import numpy as np
from PIL import ImageFont
T=r"C:\dev\tmp"
src=io.open(T+r"\build_cn_ctbl2.py",encoding="utf-8").read()
ns={}
exec(src.split("def main(")[0],ns)
load_fnt=ns["load_fnt"]; norm_bin=ns["norm_bin"]; render_bin=ns["render_bin"]; iou_matrix=ns["iou_matrix"]
FONTS=[p for p in [r"C:\Windows\Fonts\msjhbd.ttc",r"C:\Windows\Fonts\simhei.ttf",r"C:\Windows\Fonts\msgothic.ttc",r"C:\Windows\Fonts\YuGothB.ttc"] if os.path.isfile(p)]
cn=load_fnt(ns["FONT_CN"]); cn_bins=np.stack([norm_bin(cn[i]) for i in range(cn.shape[0])])
fill=cn_bins.reshape(len(cn_bins),-1).mean(axis=1); valid=~((fill>0.9)|(fill<0.02))
fonts=[]
for path in FONTS:
    f=ImageFont.truetype(path,40,index=0)
    tb=render_bin(f,"音"); iou=iou_matrix(cn_bins,tb); iou[~valid]=0
    if int(iou.argmax())==1318: fonts.append((os.path.basename(path),f))
print("fonts:",[x[0] for x in fonts])
# 现有映射
cur=json.load(io.open(T+r"\dyn_char_slots.json",encoding="utf-8"))
old=json.load(io.open(T+r"\repo_zh_patch\data\cn_char_slots.json",encoding="utf-8"))
for ch,s in old.items(): cur.setdefault(ch,s)
# 新字符
rows=[l.split("\t") for l in io.open(T+r"\utf8_batch1.tsv",encoding="utf-8").read().splitlines()]
newchars=set()
for r in rows:
    if len(r)>=3: newchars.update(r[2])
newchars={c for c in newchars if c not in cur}
print("new chars:",len(newchars),"".join(sorted(newchars)))
low=[]
for ch in sorted(newchars):
    best=(0.0,-1,"")
    for name,f in fonts:
        tb=render_bin(f,ch); iou=iou_matrix(cn_bins,tb); iou[~valid]=0
        j=int(iou.argmax())
        if iou[j]>best[0]: best=(float(iou[j]),j,name)
    cur[ch]=best[1]
    if best[0]<0.75: low.append((ch,best[1],round(best[0],3),best[2]))
print("low conf:",len(low))
for x in low: print("  LOW",x)
json.dump(cur,io.open(T+r"\dyn_char_slots.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("mapping size",len(cur))
