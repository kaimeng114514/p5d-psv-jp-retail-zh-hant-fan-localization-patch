import os,io,shutil,subprocess
T=r"C:\dev\tmp"; cpkmakec=T+r"\cpkmakec\cpkmakec.exe"
base=T+r"\modcpk_build\patch3_stage"          # GFDPSP2.GSC
mod=T+r"\modcpk_build\mod"
def build(name, files):
    stage=T+rf"\modcpk_build\{name}"
    shutil.rmtree(stage,ignore_errors=True)
    shutil.copytree(base,stage)
    for rel in files:
        src=os.path.join(mod,*rel.split("/"))
        if not os.path.isfile(src):
            print("missing",rel); continue
        dst=os.path.join(stage,*rel.split("/")); os.makedirs(os.path.dirname(dst),exist_ok=True)
        shutil.copyfile(src,dst)
    rels=[]
    for dp,dn,fn in os.walk(stage):
        for f in fn: rels.append(os.path.relpath(os.path.join(dp,f),stage).replace("\\","/"))
    rels.sort()
    csv=T+rf"\modcpk_build\{name}.csv"
    io.open(csv,"w",encoding="ascii",newline="\n").write("\n".join(f"{r},{r},{i},Compress" for i,r in enumerate(rels))+"\n")
    out=T+rf"\modcpk_build\{name}.cpk"
    r=subprocess.run([cpkmakec,csv,out,f"-dir={stage}","-align=2048","-mode=FILENAME"],cwd=os.path.dirname(cpkmakec),capture_output=True)
    print(name,"exit",r.returncode,"files",len(rels),"MB",round(os.path.getsize(out)/2**20,2) if os.path.isfile(out) else None)
build("patch3_fonts",["app_system/font/font_p5.fnt","app_system/font/font.ctbl"])
build("patch3_fnt",["app_system/font/font_p5.fnt"])
build("patch3_ctbl",["app_system/font/font.ctbl"])
