import os,io,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
stage=T+r"\modcpk_build\patch3_noovl"
shutil.rmtree(stage,ignore_errors=True)
shutil.copytree(T+r"\modcpk_build\patch3_stage",stage)
mod=T+r"\modcpk_build\mod"
overlap={"data/msg.bin","mainmenu/commu/commu_ui_ef_221.bin","mainmenu/init_P3.bin","staff/staff_P5D.bin"}
n=0; sk=[]
for dp,dn,fn in os.walk(mod):
    for f in fn:
        src=os.path.join(dp,f); rel=os.path.relpath(src,mod).replace("\\","/")
        if rel in overlap: sk.append(rel); continue
        dst=os.path.join(stage,*rel.split("/")); os.makedirs(os.path.dirname(dst),exist_ok=True)
        shutil.copyfile(src,dst); n+=1
print("copied",n,"skipped",sk)
rels=[]
for dp,dn,fn in os.walk(stage):
    for f in fn: rels.append(os.path.relpath(os.path.join(dp,f),stage).replace("\\","/"))
rels.sort()
csv=T+r"\modcpk_build\patch3_noovl.csv"
io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
out=T+r"\modcpk_build\patch3_noovl.cpk"
r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
print("exit",r.returncode,"files",len(rels),"MB",os.path.getsize(out)/2**20 if os.path.isfile(out) else None)
