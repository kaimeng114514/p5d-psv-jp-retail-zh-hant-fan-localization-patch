import struct
T=r"C:\dev\tmp"
for name,p in (("JP",T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"),("CN",T+r"\modcpk_build\mod\app_system\font\font.ctbl")):
    b=open(p,"rb").read()
    magic=b[:4]; f4,f8,f12,f16,f20,f24,f28=struct.unpack_from("<7I",b,4)
    print(name,"size",len(b),"magic",magic,"fields",f4,f8,hex(f12),hex(f16),hex(f20),f24,f28)
    C1=list(struct.unpack_from("<3886H",b,f16))
    C2=list(struct.unpack_from("<3886H",b,f20))
    print(" C1 sample",[hex(x) for x in C1[:8]],"C2 sample",C2[:8])
    def sjis(x):
        try: return bytes([x>>8,x&0xff]).decode("cp932")
        except Exception: return None
    print(" C1 as sjis:",[sjis(x) for x in C1[:12]])
    print(" C1 max",hex(max(C1)),"C2 max",max(C2))
    # 音 的 sjis 码
    s="音".encode("cp932"); code=(s[0]<<8)|s[1]
    print(" 音 sjis",hex(code),"idx in C1",[i for i,v in enumerate(C1) if v==code][:3])
    print(" C2 values as glyph idx sample",C2[:10])
