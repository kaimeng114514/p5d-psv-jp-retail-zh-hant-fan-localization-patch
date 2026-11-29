import io,json,sys
T=r"C:\dev\tmp"
sys.path.insert(0,T)
# 1) 构建 eboot_full2：TRANS + TRANS_UTF8 + msgtable + batch1 UTF-8
import patch_jp_messages2 as P
elf=bytearray(open(T+r"\nps\fagdec103\eboot103.elf","rb").read())
# msgtable
lines=io.open(T+r"\eboot_sjis_trans.tsv",encoding="utf-8").read().splitlines()
n=0
for line in lines:
    parts=line.split("\t")
    if len(parts)<3: continue
    off=int(parts[0],16); cn=parts[2].replace("|","\n")
    ts=off+6; z=elf.find(b"\0",ts); span=z-ts
    cb=cn.encode("cp932")
    if len(cb)<=span:
        elf[ts:ts+span]=cb+b"\0"*(span-len(cb)); n+=1
print("msgtable",n)
# TRANS sjis
hit=0
for jp,cn in P.TRANS:
    jpb=jp.encode("cp932"); cnb=cn.encode("cp932")
    pos=elf.find(jpb); span=len(jpb)
    if pos<0:
        prefix=jpb[:10]; pos=elf.find(prefix)
        if pos>=0:
            z=elf.find(b"\0",pos); span=z-pos if z>pos else 0
    if pos<0 or span<=0 or len(cnb)>span: continue
    elf[pos:pos+span]=cnb+b"\0"*(span-len(cnb)); hit+=1
print("TRANS",hit)
# TRANS_UTF8
h2=0
for jp,cn in P.TRANS_UTF8:
    jpb=jp.encode("utf-8"); cnb=cn.encode("utf-8")
    pos=elf.find(jpb)
    if pos>=0 and len(cnb)<=len(jpb):
        elf[pos:pos+len(jpb)]=cnb+b"\0"*(len(jpb)-len(cnb)); h2+=1
print("TRANS_UTF8",h2)
# batch1
rows=[l.split("\t") for l in io.open(T+r"\utf8_batch1.tsv",encoding="utf-8").read().splitlines()]
h3=0
for r in rows:
    if len(r)<3: continue
    off=int(r[0],16); cn=r[2]
    orig=open(T+r"\nps\fagdec103\eboot103.elf","rb").read()
    # 原文长度：从该偏移开始的 UTF-8 串，直到 \0
    z=orig.find(b"\0",off)
    span=z-off
    cb=cn.encode("utf-8")
    if len(cb)<=span:
        elf[off:off+span]=cb+b"\0"*(span-len(cb)); h3+=1
    else:
        print("batch1 too long",hex(off),cn)
print("batch1",h3)
open(T+r"\nps\fagdec103\eboot_full2.elf","wb").write(bytes(elf))
base=open(T+r"\nps\fagdec103\eboot.bin","rb").read()
out=P.build_self(base,bytes(elf))
open(T+r"\nps\fagdec103\eboot_full2.bin","wb").write(out)
print("wrote eboot_full2",len(out))
