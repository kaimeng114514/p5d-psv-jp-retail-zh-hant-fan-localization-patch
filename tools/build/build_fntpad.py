import os,io,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
jpsz=os.path.getsize(T+r"\nps\jp_font_ex\app_system\font\font_p5.fnt")
cn=open(T+r"\modcpk_build\mod\app_system\font\font_p5.fnt","rb").read()
print("JP size",jpsz,"CN size",len(cn))
padded=cn + b"\0"*(jpsz-len(cn))
open(T+r"\modcpk_build\font_p5_padded.fnt","wb").write(padded)
stage=T+r"\modcpk_build\patch3_fntpad"
shutil.rmtree(stage,ignore_errors=True)
shutil.copytree(T+r"\modcpk_build\patch3_stage",stage)
dst=os.path.join(stage,"app_system","font","font_p5.fnt"); os.makedirs(os.path.dirname(dst),exist_ok=True)
open(dst,"wb").write(padded)
rels=["GFDPSP2.GSC","app_system/font/font_p5.fnt"]
csv=T+r"\modcpk_build\patch3_fntpad.csv"
io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
out=T+r"\modcpk_build\patch3_fntpad.cpk"
r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
print("exit",r.returncode,"MB",round(os.path.getsize(out)/2**20,2) if os.path.isfile(out) else None)
