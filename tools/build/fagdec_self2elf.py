import struct,zlib,hashlib,sys
P=r"C:\dev\tmp\nps\fagdec103\eboot.bin"
b=open(P,"rb").read()
hdr=struct.unpack_from("<IIHH I 14Q",b,0)
_,_,_,_,_=hdr[:5]
hlen,elfsize,selfsize,unk,selfoff,appoff,elfoff,phoff,shoff,secoff,scev,ctrloff,ctrlsz,pad=hdr[5:]
ehdr=b[elfoff:elfoff+52]
e_phoff,=struct.unpack_from("<I",ehdr,0x1c)
e_phentsize,e_phnum=struct.unpack_from("<HH",ehdr,0x2a)
print("ehdr ok",ehdr[:4],"phoff",e_phoff,"phnum",e_phnum)
out=bytearray(elfsize); out[0:52]=ehdr
ph=b[phoff:phoff+e_phentsize*e_phnum]; out[e_phoff:e_phoff+len(ph)]=ph
for i in range(e_phnum):
    p_off,=struct.unpack_from("<I",ph,i*e_phentsize+4)
    p_fsz,=struct.unpack_from("<I",ph,i*e_phentsize+16)
    s_off,s_len,comp,enc=struct.unpack_from("<4Q",b,secoff+i*32)
    data=b[s_off:s_off+s_len]
    if comp==2: data=zlib.decompress(data)
    if p_fsz:
        if len(data)!=p_fsz: print(f" seg{i} size mismatch {len(data)} vs {p_fsz}")
        out[p_off:p_off+p_fsz]=data
digest=None; co=ctrloff
while co<ctrloff+ctrlsz:
    t,sz,nxt=struct.unpack_from("<IIQ",b,co)
    if t==4: digest=b[co+16+0x14:co+16+0x34]
    if not nxt or sz==0: break
    co+=sz
ok=digest==hashlib.sha256(out).digest()
print("ELF size",len(out),"digest verified:",ok)
outp=r"C:\dev\tmp\nps\fagdec103\eboot103.elf"
open(outp,"wb").write(bytes(out))
print("wrote",outp)
# 与 vitadecrypt 解出的 ELF 对比
B=open(r"C:\dev\tmp\nps\extract103_dec\eboot.elf","rb").read()
diff=sum(1 for i in range(min(len(B),len(out))) if B[i]!=out[i])
print("diff bytes vs vitadecrypt ELF:",diff,"sizes",len(B),len(out))
