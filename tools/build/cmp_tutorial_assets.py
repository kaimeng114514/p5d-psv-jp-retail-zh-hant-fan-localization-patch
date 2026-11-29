import os,io,subprocess,hashlib
T=r"C:\dev\tmp"
paths=["mainmenu/tutorial/P5/tutorial01.spr6","mainmenu/tutorial/P5/ms_win_base.plg","mainmenu/tutorial/P5/pict.spr6","mainmenu/tutorial/P3/ms_win.spr6","mainmenu/tutorial/P5/tutorial_02.tga","mainmenu/tutorial/tutorial_p5.bin"]
outj=T+r"\nps\cmp_tut_jp"; outa=T+r"\nps\cmp_tut_asia"
for out,cpk in ((outj,T+r"\p5d_jp\jp_data.cpk"),(outa,T+r"\p5d_jp\asia_data_vita.cpk")):
    os.makedirs(out,exist_ok=True)
    lst=out+r"\list.txt"; io.open(lst,"w",encoding="utf-8",newline="\n").write("\n".join(paths)+"\n")
    subprocess.run([T+r"\cpk_extract.exe","extract",cpk,out,lst],capture_output=True)
for p in paths:
    fj=os.path.join(outj,*p.split("/")); fa=os.path.join(outa,*p.split("/"))
    hj=hashlib.sha256(open(fj,"rb").read()).hexdigest()[:16] if os.path.isfile(fj) else None
    ha=hashlib.sha256(open(fa,"rb").read()).hexdigest()[:16] if os.path.isfile(fa) else None
    print(p,"JP",hj,"ASIA",ha,"SAME" if hj==ha else "DIFF")
