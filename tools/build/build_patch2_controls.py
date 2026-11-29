import os,io,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
def build(name, extra=None, dummy_kb=0):
    stage=T+rf"\modcpk_build\{name}"
    shutil.rmtree(stage,ignore_errors=True)
    shutil.copytree(T+r"\modcpk_build\patch2_stage",stage)
    if extra:
        for rel,src in extra: 
            dst=os.path.join(stage,*rel.split("/")); os.makedirs(os.path.dirname(dst),exist_ok=True)
            shutil.copyfile(src,dst)
    if dummy_kb:
        os.makedirs(os.path.join(stage,"zz_dummy"),exist_ok=True)
        open(os.path.join(stage,"zz_dummy","d.bin"),"wb").write(os.urandom(dummy_kb*1024))
    rels=[]
    for dp,dn,fn in os.walk(stage):
        for f in fn: rels.append(os.path.relpath(os.path.join(dp,f),stage).replace("\\","/"))
    rels.sort()
    csv=T+rf"\modcpk_build\{name}.csv"
    io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
    out=T+rf"\modcpk_build\{name}.cpk"
    r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
    print(name,"exit",r.returncode,"files",len(rels),"MB",round(os.path.getsize(out)/2**20,2) if os.path.isfile(out) else None)
build("patch2_official")
build("patch2_dummy", dummy_kb=1100)
