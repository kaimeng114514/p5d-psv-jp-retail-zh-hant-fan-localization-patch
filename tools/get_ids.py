import struct
T=r"C:\dev\tmp"
CPK=T+r"\p5d_jp\jp_data.cpk"
b=open(CPK,"rb").read()
TOC=0x810
size,rows_rel,str_rel,_dr,_tn,ncols,rowlen,nrows=struct.unpack_from(">IIIIIHHI",b,TOC+4)
hbase=TOC+8; rows_off=hbase+rows_rel; str_off=hbase+str_rel
def s(off):
    e=b.find(b"\0",str_off+off); return bytes(b[str_off+off:e])
ids={}
for r in range(nrows):
    o=rows_off+r*rowlen
    d_off,n_off,fs,es,foff,ident=struct.unpack_from(">IIIIQI",b,o)
    d=s(d_off); n=s(n_off)
    p=(d+n if not d or d.endswith(b"/") else d+b"/"+n).decode("utf-8","replace")
    ids[p]=ident
print("entries",len(ids))
# 检查我们的 305 文件的 ID
import io,os
paths=[]
for line in io.open(T+r"\map_cn.txt",encoding="utf-8"):
    line=line.rstrip("\n")
    if line: paths.append(line.split("\t")[0])
paths.append("app_system/font/font.ctbl")
missing=[p for p in paths if p not in ids]
print("missing",len(missing),missing[:5])
sel=[(p,ids.get(p)) for p in paths]
print("ID 范围:",min(x[1] for x in sel if x[1] is not None),max(x[1] for x in sel if x[1] is not None))
print("前10:",sel[:10])
print("唯一ID数:",len(set(x[1] for x in sel)))
import json
json.dump({p:i for p,i in sel}, open(T+r"\modcpk_ids.json","w",encoding="utf-8"), ensure_ascii=False)
