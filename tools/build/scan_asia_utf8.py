import re
T=r"C:\dev\nativ_lib\decrypted\PCSH10109\elf\eboot.bin.elf"
b=open(T,"rb").read()
pat=re.compile(rb"(?:[\xe4-\xe9][\x80-\xbf]{2}){2,}")
hits=[]
for m in pat.finditer(b):
    raw=m.group()
    try: t=raw.decode("utf-8")
    except Exception: continue
    if len(t)>=2 and all(0x3000<=ord(c)<=0xFFFF for c in t):
        hits.append((m.start(),t))
print("utf8 CJK runs:",len(hits))
for o,t in hits[:40]: print(hex(o),repr(t))
