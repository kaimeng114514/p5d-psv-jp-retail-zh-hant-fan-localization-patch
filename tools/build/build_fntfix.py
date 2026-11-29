import os,io,shutil,subprocess,struct
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
cn=bytearray(open(T+r"\modcpk_build\mod\app_system\font\font_p5.fnt","rb").read())
print("before header:",cn[:0x18].hex())
struct.pack_into("<I",cn,0x0C,0)
print("after  header:",cn[:0x18].hex())
fixed=T+r"\modcpk_build\font_p5_fixed.fnt"
open(fixed,"wb").write(bytes(cn))
# 组包：官方 shader + 修正头的中文字库
stage=T+r"\modcpk_build\patch3_fntfix"
shutil.rmtree(stage,ignore_errors=True)
shutil.copytree(T+r"\modcpk_build\patch3_stage",stage)
dst=os.path.join(stage,"app_system","font","font_p5.fnt")
os.makedirs(os.path.dirname(dst),exist_ok=True)
shutil.copyfile(fixed,dst)
rels=["GFDPSP2.GSC","app_system/font/font_p5.fnt"]
csv=T+r"\modcpk_build\patch3_fntfix.csv"
io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
out=T+r"\modcpk_build\patch3_fntfix.cpk"
r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
print("exit",r.returncode,"MB",round(os.path.getsize(out)/2**20,2) if os.path.isfile(out) else None)
