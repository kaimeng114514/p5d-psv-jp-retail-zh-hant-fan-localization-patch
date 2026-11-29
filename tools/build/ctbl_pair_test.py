import struct
T=r"C:\dev\tmp"
b=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
C1=list(struct.unpack_from("<3886H",b,0x1950))
C2=list(struct.unpack_from("<3886H",b,0x37ac))
def dec(x):
    try: return bytes([x>>8,x&0xFF]).decode("cp932")
    except Exception: return None
match=0; samples=[]
for i in range(0,3886):
    u=C1[i]; g=C2[i]
    if u>=0xD800: continue
    ch=chr(u)
    s=dec(g)
    if s==ch: match+=1
    if i<20: samples.append((hex(u),ch,hex(g),s))
print("match count",match)
for x in samples: print(x)
# 检查 C2 是否 sjis 编码后与 C1 不同的例子
for i in range(200,215):
    print(hex(C1[i]),repr(chr(C1[i])) if C1[i]<0xD800 else "?",hex(C2[i]),dec(C2[i]))
