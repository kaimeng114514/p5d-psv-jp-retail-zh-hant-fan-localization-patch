import os,io,struct,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
def toc_flags(path, toc=0x810):
    b=open(path,"rb").read()
    size,rows_rel,str_rel,_dr,_tn,ncols,rowlen,nrows=struct.unpack_from(">IIIIIHHI",b,toc+4)
    hbase=toc+8; rows_off=hbase+rows_rel; str_off=hbase+str_rel
    def s(off):
        e=b.find(b"\0",str_off+off); return b[str_off+off:e].decode("utf-8","replace")
    m={}
    for r in range(nrows):
        o=rows_off+r*rowlen
        d_off,n_off,fsz,esz,foff,ident=struct.unpack_from(">IIIIQI",b,o)
        dn=s(d_off); fn=s(n_off)
        if dn and not dn.endswith("/"): dn=dn+"/"
        m[dn+fn]=(fsz,esz)
    return m
data=toc_flags(T+r"\p5d_jp\jp_data.cpk"); p2=toc_flags(T+r"\nps\extract103_dec\data\patch2.cpk")
stage=T+r"\modcpk_build\patch2_font3b"
shutil.rmtree(stage,ignore_errors=True)
shutil.copytree(T+r"\modcpk_build\patch2_stage",stage)
mod=T+r"\modcpk_build\mod"
for dp,dn,fn in os.walk(mod):
    for f in fn:
        src=os.path.join(dp,f); rel=os.path.relpath(src,mod).replace("\\","/")
        dst=os.path.join(stage,*rel.split("/")); os.makedirs(os.path.dirname(dst),exist_ok=True)
        shutil.copyfile(src,dst)
shutil.copyfile(T+r"\modcpk_build\font_p5_font3b.fnt", os.path.join(stage,"app_system","font","font_p5.fnt"))
shutil.copyfile(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl", os.path.join(stage,"app_system","font","font.ctbl"))
rels=[]
for dp,dn,fn in os.walk(stage):
    for f in fn: rels.append(os.path.relpath(os.path.join(dp,f),stage).replace("\\","/"))
rels.sort()
lines=[]
for i,r in enumerate(rels):
    mode="Compress"
    if r in data:
        fsz,esz=data[r]
        if fsz==esz: mode="Uncompress"
    elif r in p2:
        fsz,esz=p2[r]
        if fsz==esz: mode="Uncompress"
    elif r.lower().endswith((".fnt",".ctbl")): mode="Uncompress"
    lines.append(f"{r},{r},{i},{mode}")
csv=T+r"\modcpk_build\patch2_font3b.csv"
io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(lines)+"\n")
out=T+r"\modcpk_build\patch2_font3b.cpk"
r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
print("entries",len(rels),"exit",r.returncode,"MB",round(os.path.getsize(out)/2**20,2))
