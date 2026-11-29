import io,json,os,sys
sys.path.insert(0,r"C:\dev\tmp")
import numpy as np
from PIL import ImageFont
T=r"C:\dev\tmp"
src=io.open(T+r"\build_cn_ctbl2.py",encoding="utf-8").read()
ns={}
exec(src.split("def main(")[0],ns)
load_fnt=ns["load_fnt"]; norm_bin=ns["norm_bin"]; render_bin=ns["render_bin"]; iou_matrix=ns["iou_matrix"]
FONTS=[p for p in [r"C:\Windows\Fonts\msjhbd.ttc",r"C:\Windows\Fonts\msjh.ttc",r"C:\Windows\Fonts\simhei.ttf",r"C:\Windows\Fonts\msgothic.ttc",r"C:\Windows\Fonts\YuGothB.ttc"] if os.path.isfile(p)]
ANCHOR=("音",1318)
cn=load_fnt(ns["FONT_CN"])
cn_bins=np.stack([norm_bin(cn[i]) for i in range(cn.shape[0])])
fill=cn_bins.reshape(len(cn_bins),-1).mean(axis=1)
valid=~((fill>0.9)|(fill<0.02))
fonts=[]
for path in FONTS:
    f=ImageFont.truetype(path,40,index=0)
    tb=render_bin(f,ANCHOR[0]); iou=iou_matrix(cn_bins,tb); iou[~valid]=0
    top=int(iou.argmax())
    print(os.path.basename(path),"anchor->",top,f"{iou[top]:.3f}","OK" if top==ANCHOR[1] else "skip")
    if top==ANCHOR[1]: fonts.append((os.path.basename(path),f))
# 动态文本字符集
import patch_jp_messages2 as P2
chars=set()
lines=io.open(T+r"\eboot_sjis_trans.tsv",encoding="utf-8").read().splitlines()
for line in lines:
    parts=line.split("\t")
    if len(parts)>=3: chars.update(parts[2])
for jp,cn2 in P2.TRANS_UTF8: chars.update(cn2)
chars={c for c in chars if c not in "\n"}
print("dynamic chars:",len(chars))
mapping={}
low=[]
for ch in sorted(chars):
    best=(0.0,-1,"")
    for name,f in fonts:
        tb=render_bin(f,ch); iou=iou_matrix(cn_bins,tb); iou[~valid]=0
        j=int(iou.argmax())
        if iou[j]>best[0]: best=(float(iou[j]),j,name)
    mapping[ch]=best[1]
    if best[0]<0.75: low.append((ch,best[1],round(best[0],3),best[2]))
print("low confidence:",len(low))
for x in low: print("  LOW",x)
json.dump(mapping,io.open(T+r"\dyn_char_slots.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("wrote dyn_char_slots.json",len(mapping))
