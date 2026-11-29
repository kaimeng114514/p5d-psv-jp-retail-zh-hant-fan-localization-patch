import struct,json
from capstone import *
P=r"C:\dev\tmp\nps\fagdec103\eboot103.elf"
b=open(P,"rb").read()
e_phoff,=struct.unpack_from("<I",b,28); e_phentsize,e_phnum=struct.unpack_from("<HH",b,42)
segs=[]
for i in range(e_phnum):
    t,off,va,pa,fsz,msz,fl,al=struct.unpack_from("<8I",b,e_phoff+i*32)
    if t==1 and va!=0: segs.append((off,va,fsz))
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB); md.detail=True
targets={}
for off,va,fsz in segs:
    for p in range(off, off+fsz-3, 2):
        hw1=struct.unpack_from("<H",b,p)[0]
        if not (0xF000<=hw1<=0xF7FF): continue
        hw2=struct.unpack_from("<H",b,p+2)[0]
        if (hw2&0xD000)!=0xD000: continue
        addr=va+(p-off)
        ins=None
        for i in md.disasm(b[p:p+4], addr): ins=i; break
        if ins is None or ins.mnemonic!="bl": continue
        try: t=ins.operands[0].imm & 0xFFFFFFFF
        except Exception: continue
        targets.setdefault(t,[]).append(addr)
json.dump({hex(k):v for k,v in targets.items()}, open(r"C:\dev\tmp\bl_targets103.json","w"), indent=0)
print("BL instrs:",sum(len(v) for v in targets.values()),"distinct targets:",len(targets))
for want in (0x81030e1c,0x8118058e,0x810912f8,0x81021ada,0x81182b16,0x81030f0c):
    cs=targets.get(want,[])
    print(hex(want),"callers:",[hex(x) for x in cs[:8]],"count",len(cs))
