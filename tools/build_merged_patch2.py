import os,io,shutil,subprocess,sys
T=r"C:\dev\tmp"
stage=T+r"\modcpk_build\patch2_merged"
p2=T+r"\modcpk_build\patch2_stage"
mod=T+r"\modcpk_build\mod"
csv=T+r"\modcpk_build\patch2_merged.csv"
out=T+r"\modcpk_build\patch2_merged.cpk"
cpkmakec=T+r"\cpkmakec\cpkmakec.exe"

if os.path.isdir(stage): shutil.rmtree(stage)
shutil.copytree(p2,stage)
# 覆盖中文文件
n=0
for dp,dn,fn in os.walk(mod):
    for f in fn:
        src=os.path.join(dp,f)
        rel=os.path.relpath(src,mod)
        dst=os.path.join(stage,rel)
        os.makedirs(os.path.dirname(dst),exist_ok=True)
        shutil.copyfile(src,dst)
        n+=1
print("overlaid",n)

rels=[]
for dp,dn,fn in os.walk(stage):
    for f in fn:
        p=os.path.join(dp,f)
        rels.append(os.path.relpath(p,stage).replace("\\","/"))
rels.sort()
lines=[f"{r},{r},{i},Compress" for i,r in enumerate(rels)]
io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(lines)+"\n")
total=sum(os.path.getsize(os.path.join(stage,*r.split("/"))) for r in rels)
print(f"{len(rels)} files, {total/2**20:.1f} MB uncompressed")
r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
sys.stdout.write(r.stdout.decode("shift_jis","replace")[-500:])
sys.stderr.write(r.stderr.decode("shift_jis","replace")[-500:])
print("exit",r.returncode)
if os.path.isfile(out): print("merged patch2 =",os.path.getsize(out)/2**20,"MB")
