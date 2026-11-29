import os,io,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
base=T+r"\modcpk_build\patch3_stage"  # 含 GFDPSP2.GSC
def build(target_kb, name):
    stage=T+rf"\modcpk_build\{name}"
    shutil.rmtree(stage,ignore_errors=True)
    shutil.copytree(base,stage)
    filler=os.urandom(target_kb*1024)
    os.makedirs(os.path.join(stage,"zz_filler"),exist_ok=True)
    open(os.path.join(stage,"zz_filler","filler.bin"),"wb").write(filler)
    rels=["GFDPSP2.GSC","zz_filler/filler.bin"]
    csv=T+rf"\modcpk_build\{name}.csv"
    io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
    out=T+rf"\modcpk_build\{name}.cpk"
    r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
    print(name,"exit",r.returncode,"cpk MB",round(os.path.getsize(out)/2**20,2) if os.path.isfile(out) else None)
build(100,"patch3_sz090")
build(400,"patch3_sz120")
build(700,"patch3_sz150")
