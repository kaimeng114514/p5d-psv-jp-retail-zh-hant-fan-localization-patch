import struct,zlib,hashlib
SELF=r"C:\dev\tmp\nps\fagdec103\eboot_cn.bin"
ELF=r"C:\dev\tmp\nps\fagdec103\eboot_cn.elf"
b=open(SELF,"rb").read(); e=open(ELF,"rb").read()
hdr=struct.unpack_from("<IIHH I 14Q",b,0)
hlen,elfsize,selfsize,unk,selfoff,appoff,elfoff,phoff,shoff,secoff,scev,ctrloff,ctrlsz,pad=hdr[5:]
e_phoff,=struct.unpack_from("<I",e,28); e_phnum,=struct.unpack_from("<H",e,44)
ok=True
for i in range(e_phnum):
    p_off,=struct.unpack_from("<I",e,e_phoff+i*32+4)
    p_fsz,=struct.unpack_from("<I",e,e_phoff+i*32+16)
    o,ln,comp,enc=struct.unpack_from("<4Q",b,secoff+i*32)
    data=b[o:o+ln]
    if comp==2: data=zlib.decompress(data)
    ok&= (data==e[p_off:p_off+p_fsz]) and enc==2
digest=None; co=ctrloff
while co<ctrloff+ctrlsz:
    t,sz,nxt=struct.unpack_from("<IIQ",b,co)
    if t==4: digest=b[co+16+0x14:co+16+0x34]
    if not nxt or sz==0: break
    co+=sz
print("SELF size",len(b),"segments ok",ok,"digest ok",digest==hashlib.sha256(e).digest())
