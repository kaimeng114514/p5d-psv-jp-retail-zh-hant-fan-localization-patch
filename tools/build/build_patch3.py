import os,io,shutil,subprocess,sys
T=r"C:\dev\tmp"
cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
def build(stage, out, label):
    rels=[]
    for dp,dn,fn in os.walk(stage):
        for f in fn:
            rels.append(os.path.relpath(os.path.join(dp,f),stage).replace("\\","/"))
    rels.sort()
    csv=out+"_csv.txt"
    lines=[f"{r},{r},{i},Compress" for i,r in enumerate(rels)]
    io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(lines)+"\n")
    r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
    print(label,"exit",r.returncode,"files",len(rels),"size",os.path.getsize(out)/2**20 if os.path.isfile(out) else None)
# A: 纯官方内容
build(T+r"\modcpk_build\patch3_stage", T+r"\modcpk_build\patch3_plain.cpk","patch3_plain")
# B: 官方内容 + 中文
stage=T+r"\modcpk_build\patch3_merged"
shutil.rmtree(stage,ignore_errors=True)
shutil.copytree(T+r"\modcpk_build\patch3_stage",stage)
mod=T+r"\modcpk_build\mod"
n=0
for dp,dn,fn in os.walk(mod):
    for f in fn:
        src=os.path.join(dp,f); rel=os.path.relpath(src,mod); dst=os.path.join(stage,rel)
        os.makedirs(os.path.dirname(dst),exist_ok=True); shutil.copyfile(src,dst); n+=1
print("overlaid",n)
build(stage, T+r"\modcpk_build\patch3_merged.cpk","patch3_merged")
