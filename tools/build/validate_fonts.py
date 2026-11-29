import sys,struct
sys.argv=['x']
src=open(r"C:\dev\tmp\build_cn_ctbl2.py",encoding="utf-8").read()
ns={}
exec(src.split("def main(")[0],ns)
load_fnt=ns["load_fnt"]
T=r"C:\dev\tmp"
paths={
 "JP":T+r"\nps\jp_font_ex\app_system\font\font_p5.fnt",
 "CN":T+r"\modcpk_build\mod\app_system\font\font_p5.fnt",
}
import numpy as np
for k,p in paths.items():
    try:
        pix=load_fnt(p)
        print(k,"decoded glyphs:",pix.shape,"nonzero glyphs:",int((pix.any(axis=(1,2))).sum()))
    except Exception as e:
        print(k,"DECODE FAIL",e)
# 头部字段与尾部
for k,p in paths.items():
    b=open(p,"rb").read()
    w,h=struct.unpack_from("<HH",b,8)
    u0,u1,dp=struct.unpack_from("<III",b,12)
    hs,ds,cb,unk,bpg,uu,gc,gps,us=struct.unpack_from("<IIIIHHIII",b,dp)
    tot=dp+hs+ds+gps+cb
    print(k,"size",len(b),"u0",hex(u0),"dp",hex(dp),"hs",hex(hs),"ds",hex(ds),"cb",hex(cb),"bpg",bpg,"uu",uu,"gc",gc,"gps",gps,"us",us,"computed",tot,"tail",len(b)-tot)
    print("   tail hex:",b[tot:tot+32].hex())
