import os,io,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
stage=T+r"\modcpk_build\patch2_jpfontonly"
shutil.rmtree(stage,ignore_errors=True)
shutil.copytree(T+r"\modcpk_build\patch2_stage",stage)
dst=os.path.join(stage,"app_system","font","font_p5.fnt"); os.makedirs(os.path.dirname(dst),exist_ok=True)
shutil.copyfile(T+r"\nps\jp_font_ex\app_system\font\font_p5.fnt",dst)
rels=[]
for dp,dn,fn in os.walk(stage):
    for f in fn: rels.append(os.path.relpath(os.path.join(dp,f),stage).replace("\\","/"))
rels.sort()
csv=T+r"\modcpk_build\patch2_jpfontonly.csv"
io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
out=T+r"\modcpk_build\patch2_jpfontonly.cpk"
r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
print("exit",r.returncode,"files",len(rels),"MB",round(os.path.getsize(out)/2**20,2) if os.path.isfile(out) else None)
