import struct
from capstone import *
P=r"C:\dev\tmp\nps\fagdec103\eboot103.elf"
b=open(P,"rb").read()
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
# 1) 找 C++ 函数指针表里的 font-init 函数（0x81030e1c）
needle=struct.pack("<I",0x81030e1c)
i=0; hits=[]
while True:
    i=b.find(needle,i)
    if i<0: break
    va=f2v(i)
    hits.append((i,va)); i+=1
print("pointer 0x81030e1c occurrences:",[(hex(a),hex(v) if v else None) for a,v in hits[:10]])
# 附近上下文（如果像函数指针数组，打印前后几个指针）
for off,va in hits[:5]:
    base=off-16; start=base
    vals=[struct.unpack_from("<I",b,start+4*k)[0] for k in range(9)]
    print("  ctx:",[hex(x) for x in vals])
# 2) 计算挂载字符串 VA 并查找 movw/movt 引用
strings={"vita.cpk":0x39fae0,"data.cpk":0x39fbe4,"patch2.cpk":0x39f9dc,"patch3.cpk":0x39f8d8}
sv={}
for k,f in strings.items():
    va=f2v(f)
    # 字符串前可能有长度/其他数据；真实 VA 以内容为准
    end=b.find(b"\0",f)
    content=b[f:end]
    sv[k]=(va,content)
    print(k,"file",hex(f),"va",hex(va) if va else None,"content",content[:20])
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB); md.detail=True
regs={}
mshow={k:(struct.unpack_from("<I",b,off)[0] if True else 0) for k in []}
# 扫描 movw/movt
targets={k:v[0] for k,v in sv.items() if v[0]}
hits2=[]
for off,va,fsz in segs:
    for ins in md.disasm(b[off:off+fsz], va):
        try: ops=ins.operands
        except Exception: continue
        if ins.mnemonic=="movw" and len(ops)==2:
            try: regs[(off,ops[0].reg)]=ops[1].imm&0xffff
            except Exception: pass
        elif ins.mnemonic=="movt" and len(ops)==2:
            try:
                r=ops[0].reg; hi=ops[1].imm&0xffff; lo=regs.get((off,r),0)
                val=(hi<<16)|lo
                for k,t in targets.items():
                    if val==t: hits2.append((ins.address,k))
            except Exception: pass
        if ins.mnemonic in ("bl","blx","b","bx"): regs.clear()
print("mount string refs:",[(hex(a),k) for a,k in hits2[:20]])
