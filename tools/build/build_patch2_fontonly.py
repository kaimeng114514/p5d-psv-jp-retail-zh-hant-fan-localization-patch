import os,io,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
stage=T+r"\modcpk_build\patch2_fontonly"
shutil.rmtree(stage,ignore_errors=True)
shutil.copytree(T+r"\modcpk_build\patch2_stage",stage)
mod=T+r"\modcpk_build\mod"
for rel in ["app_system/font/font_p5.fnt","app_system/font/font.ctbl"]:
    src=os.path.join(mod,*rel.split("/"))
    dst=os.path.join(stage,*rel.split("/")); os.makedirs(os.path.dirname(dst),exist_ok=True)
    shutil.copyfile(src,dst)
rels=[]
for dp,dn,fn in os.walk(stage):
    for f in fn: rels.append(os.path.relpath(os.path.join(dp,f),stage).replace("\\","/"))
rels.sort()
csv=T+r"\modcpk_build\patch2_fontonly.csv"
io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
out=T+r"\modcpk_build\patch2_fontonly.cpk"
r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
print("exit",r.returncode,"files",len(rels),"MB",round(os.path.getsize(out)/2**20,2) if os.path.isfile(out) else None)
