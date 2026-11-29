import os,io,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
stage=T+r"\modcpk_build\patch2_nop3"
shutil.rmtree(stage,ignore_errors=True)
# 1) 官方 patch2 解密内容
shutil.copytree(T+r"\modcpk_build\patch2_stage",stage)
# 2) 叠加中文（排除 P3 相关）
mod=T+r"\modcpk_build\mod"
n=0; skp3=0
for dp,dn,fn in os.walk(mod):
    for f in fn:
        src=os.path.join(dp,f); rel=os.path.relpath(src,mod).replace("\\","/")
        if "p3" in rel.lower(): skp3+=1; continue
        dst=os.path.join(stage,*rel.split("/")); os.makedirs(os.path.dirname(dst),exist_ok=True)
        shutil.copyfile(src,dst); n+=1
print("overlaid",n,"skipped P3",skp3)
rels=[]
for dp,dn,fn in os.walk(stage):
    for f in fn: rels.append(os.path.relpath(os.path.join(dp,f),stage).replace("\\","/"))
rels.sort()
csv=T+r"\modcpk_build\patch2_nop3.csv"
io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
out=T+r"\modcpk_build\patch2_nop3.cpk"
r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
sz=os.path.getsize(out)/2**20 if os.path.isfile(out) else 0
print("exit",r.returncode,"files",len(rels),"cpk MB",round(sz,2))
print("official patch2 MB:",round(os.path.getsize(T+r"\nps\extract102_dec\data\patch2.cpk")/2**20,2),"-> 2x =",round(2*os.path.getsize(T+r"\nps\extract102_dec\data\patch2.cpk")/2**20,2))
