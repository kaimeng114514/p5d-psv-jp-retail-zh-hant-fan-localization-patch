import struct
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
for f in (0x324120,0x324148,0x32428c,0x324120+6):
    print(hex(f),"va",hex(f2v(f)))
# 搜索指向 0x324120(f2v) 的指针
va=f2v(0x324120)
pat=struct.pack("<I",va)
i=0; hits=[]
while True:
    i=b.find(pat,i)
    if i<0: break
    hits.append(f2v(i)); i+=1
print("ptr hits:",[hex(x) for x in hits if x])
