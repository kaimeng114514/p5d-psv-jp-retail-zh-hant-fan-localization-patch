import sys,struct
sys.path.insert(0,r"C:\dev\tmp")
import patch_jp_messages as P
T=r"C:\dev\tmp"
elf=bytearray(open(T+r"\nps\fagdec103\eboot103.elf","rb").read())
# 只做文本补丁（不改字库路径）
hit=miss=0
for jp,cn in P.TRANS:
    jpb=jp.encode("cp932"); cnb=cn.encode("cp932")
    pos=elf.find(jpb); span=len(jpb)
    if pos<0:
        prefix=jpb[:10]; pos=elf.find(prefix)
        if pos>=0:
            z=elf.find(b"\0",pos)
            if z>pos: span=z-pos
            else: pos=-1
    if pos<0: miss+=1; continue
    if len(cnb)>span: print("TOO LONG",cn); continue
    elf[pos:pos+span]=cnb+b"\0"*(span-len(cnb)); hit+=1
print("SJIS",hit,"miss",miss)
hu=mu=0
for jp,cn in P.TRANS_UTF8:
    jpb=jp.encode("utf-8"); cnb=cn.encode("utf-8")
    pos=elf.find(jpb)
    if pos<0: mu+=1; continue
    elf[pos:pos+len(jpb)]=cnb+b"\0"*(len(jpb)-len(cnb)); hu+=1
print("UTF8",hu,"miss",mu)
out=T+r"\nps\fagdec103\eboot_textonly.bin"
base=open(T+r"\nps\fagdec103\eboot.bin","rb").read()
open(out,"wb").write(P.build_self(base,bytes(elf)))
print("wrote",out)
