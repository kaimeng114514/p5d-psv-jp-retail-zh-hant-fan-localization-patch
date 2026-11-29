import struct
T=r"C:\dev\tmp"
b=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
T1=list(struct.unpack_from("<3886H",b,0x1950))
T2=list(struct.unpack_from("<3886H",b,0x37ac))
def find(u):
    try: return T1.index(u)
    except ValueError: return None
anchors={"し":0x9474,"ま":0x8ACD,"す":0x8AD7,"亜":0x889F}
for ch,code in anchors.items():
    i=find(ord(ch))
    print(ch,"unicode %#x"%ord(ch),"idx",i,"T1[idx]=%#x"%T1[i] if i is not None else None,"T2[idx]=%#x"%T2[i] if i is not None else None,"expected code %#x"%code)
# 也检查 音
for ch in ("音","説","明","要"):
    i=find(ord(ch)); print(ch,"idx",i,"T2",hex(T2[i]) if i is not None else None)
