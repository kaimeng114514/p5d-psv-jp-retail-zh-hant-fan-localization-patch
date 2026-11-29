import sys
sys.path.insert(0,r"C:\dev\tmp")
import patch_jp_messages as P
T=r"C:\dev\tmp"
elf=bytearray(open(T+r"\nps\fagdec103\eboot103.elf","rb").read())
# 文本补丁
for jp,cn in P.TRANS:
    jpb=jp.encode("cp932"); cnb=cn.encode("cp932")
    pos=elf.find(jpb); span=len(jpb)
    if pos<0:
        prefix=jpb[:10]; pos=elf.find(prefix)
        if pos>=0:
            z=elf.find(b"\0",pos)
            if z>pos: span=z-pos
            else: pos=-1
    if pos<0 or len(cnb)>span: continue
    elf[pos:pos+span]=cnb+b"\0"*(span-len(cnb))
for jp,cn in P.TRANS_UTF8:
    jpb=jp.encode("utf-8"); cnb=cn.encode("utf-8")
    pos=elf.find(jpb)
    if pos>=0 and len(cnb)<=len(jpb):
        elf[pos:pos+len(jpb)]=cnb+b"\0"*(len(jpb)-len(cnb))
# 字库路径改为 font_p3.fnt（data.cpk 里存在）
n=elf.count(b"font_p5.fnt")
elf=elf.replace(b"font_p5.fnt",b"font_p3.fnt")
print("renamed font_p5->font_p3:",n)
base=open(T+r"\nps\fagdec103\eboot.bin","rb").read()
out=T+r"\nps\fagdec103\eboot_fontp3.bin"
open(out,"wb").write(P.build_self(base,bytes(elf)))
print("wrote",out)
