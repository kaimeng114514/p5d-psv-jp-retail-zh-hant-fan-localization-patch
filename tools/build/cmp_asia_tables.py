import struct
T=r"C:\dev\nativ_lib\decrypted\PCSH10109\elf\eboot.bin.elf"
asia=open(T,"rb").read()
jp=open(r"C:\dev\tmp\nps\fagdec103\eboot103.elf","rb").read()
for off in (0x2f2870,0x2f2894,0x2f5e10,0x2f6044):
    print("### off",hex(off))
    print(" JP :",repr(jp[off:off+48]))
    print(" ASIA:",asia[off:off+48].hex())
    vals=struct.unpack_from("<24H",asia,off)
    print(" asia u16:",[hex(v) for v in vals[:16]])
    # 尝试当 unicode 看
    try: print(" as unicode:",repr("".join(chr(v) if 0x20<=v<0xFFFD else "·" for v in vals[:14])))
    except Exception as e: print(" err",e)
