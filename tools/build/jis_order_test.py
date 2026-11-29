import struct
T=r"C:\dev\tmp"
def load(p):
    b=open(p,"rb").read()
    C_off,C_end=struct.unpack_from("<II",b,0x10)
    return list(struct.unpack_from("<%dH"%((C_end-C_off)//2),b,C_off))
jp=load(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl")
cn=load(T+r"\modcpk_build\mod\app_system\font\font.ctbl")
# 按 cp932 编码排序（可编码的字符）
def enc(u):
    try: return chr(u).encode("cp932")
    except Exception: return None
chars=[]
for i,u in enumerate(cn):
    e=enc(u)
    if e and len(e)==2: chars.append((e,i,u))
chars.sort()
print("JIS-sorted count:",len(chars))
def pos_of_char(ch):
    e=ch.encode("cp932")
    idx=[k for k,(ee,i,u) in enumerate(chars) if ee==e]
    return idx[0] if idx else None
for ch in ("説","明","要","舌","槍","開","始","確","認","音"):
    p=pos_of_char(ch)
    print(ch,"sorted pos",p, "cn slot", [i for i,u in enumerate(cn) if u==ord(ch)][:2])
