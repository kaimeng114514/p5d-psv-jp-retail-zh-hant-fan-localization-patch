import struct,io,sys
T=r"C:\dev\tmp"
b=open(T+r"\modcpk_build\patch2_sjis.cpk","rb").read()
print("size",len(b))
print("@0x5800:",b[0x5800:0x5810])
print("@0x800:",b[0x800:0x810])
print("@0x0:",b[0:0x20].hex())
# 查找 FNT0 出现
i=b.find(b"FNT0"); print("FNT0 at",hex(i) if i>=0 else -1)
j=b.find(b"FCT0"); print("FCT0 at",hex(j) if j>=0 else -1)
# 尝试把 FNT0 起的数据解码
sys.path.insert(0,T)
src=io.open(T+r"\build_combined_font.py",encoding="utf-8").read(); ns={}
exec(src.split("def main(")[0],ns)
for start in (i,):
    data=b[start:start+1400000]
    try:
        info=ns["parse_font"](data); raw=ns["decode_stream"](data,info); bpg=info["bpg"]
        print("decoded glyphs",len(raw)//bpg)
        jp=open(T+r"\nps\jp_font_ex\app_system\font\font_p5.fnt","rb").read()
        ji=ns["parse_font"](jp); jraw=ns["decode_stream"](jp,ji)
        for ch,slot in (("説",2325),("明",3419),("開",1048)):
            g=raw[slot*bpg:(slot+1)*bpg]
            print(ch,"slot",slot,"cpk==jp",g==jraw[slot*bpg:(slot+1)*bpg])
    except Exception as e:
        print("decode fail",e)
