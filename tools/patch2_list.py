import struct,io
P=r"C:\dev\tmp\nps\extract102_dec\data\patch2.cpk"
b=open(P,"rb").read()
TOC=0x810
size,rows_rel,str_rel,_dr,_tn,ncols,rowlen,nrows=struct.unpack_from(">IIIIIHHI",b,TOC+4)
hbase=TOC+8; rows_off=hbase+rows_rel; str_off=hbase+str_rel
def s(off):
    e=b.find(b"\0",str_off+off); return b[str_off+off:e].decode("utf-8","replace")
paths=[]
for r in range(nrows):
    o=rows_off+r*rowlen
    d_off,n_off,fsz,esz,foff,ident=struct.unpack_from(">IIIIQI",b,o)
    dn=s(d_off); fn=s(n_off)
    if dn and not dn.endswith("/"): dn=dn+"/"
    paths.append(dn+fn)
io.open(r"C:\dev\tmp\nps\patch2_extract_list.txt","w",encoding="utf-8",newline="\n").write("\n".join(paths)+"\n")
print("wrote",len(paths)); print(paths[:2],paths[-2:])
