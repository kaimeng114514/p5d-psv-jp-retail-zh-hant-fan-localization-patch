import struct
from capstone import *
T=r"C:\dev\tmp"
b=open(T+r"\nps\fagdec103\eboot103.elf","rb").read()
e_phoff,=struct.unpack_from("<I",b,28); e_phentsize,e_phnum=struct.unpack_from("<HH",b,42)
segs=[]
for i in range(e_phnum):
    t,off,va,pa,fsz,msz,fl,al=struct.unpack_from("<8I",b,e_phoff+i*32)
    if t==1: segs.append((off,va,fsz))
def f2v(f):
    for off,va,fsz in segs:
        if off<=f<off+fsz: return va+(f-off)
def v2f(v):
    for off,va,fsz in segs:
        if va<=v<va+fsz: return off+(v-va)
base=0x813251c0
f=v2f(base)
print("region dump (va, +4, +8):")
for k in range(-6,14):
    off=f+4*k
    v0,v1=struct.unpack_from("<II",b,off)
    print(hex(base+4*k), hex(v0), hex(v1))
# 找对 0x813251c0 的 movw/movt 引用
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB); md.detail=True
regs={}; refs=[]
for off,va,fsz in segs:
    for ins in md.disasm(b[off:off+fsz], va):
        try: ops=ins.operands
        except Exception: continue
        if ins.mnemonic=="movw" and len(ops)==2:
            regs[ops[0].reg]=ops[1].imm&0xffff
        elif ins.mnemonic=="movt" and len(ops)==2:
            r=ops[0].reg; hi=ops[1].imm&0xffff; lo=regs.get(r,0)
            val=(hi<<16)|lo
            if 0x81325000<=val<=0x81325400: refs.append((ins.address,val))
        if ins.mnemonic in ("bl","blx","b","bx"): regs.clear()
print("refs:",[(hex(a),hex(v)) for a,v in refs[:10]])
