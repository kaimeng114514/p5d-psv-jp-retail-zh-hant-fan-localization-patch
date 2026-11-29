import re
P=r"C:\dev\tmp\nps\fagdec103\eboot103.elf"
b=open(P,"rb").read()
# 提取 UTF-8 日文串
pat=re.compile(rb"(?:[\x20-\x7e]|[\xe0-\xef][\x80-\xbf]{2}|[\xe3\xe2][\x80-\xbf]{2}){4,}")
seen={}
for m in pat.finditer(b):
    s=m.group()
    try: t=s.decode("utf-8")
    except Exception: continue
    if not re.search(r"[ぁ-んァ-ン一-龯]", t): continue
    if len(t)<3: continue
    if t not in seen: seen[t]=(m.start(),len(t.encode()))
print("unique JP strings:",len(seen))
out=[]
for t,(off,n) in sorted(seen.items(), key=lambda x:x[1][0]):
    out.append(f"{off:#x}\t{n}\t{t}")
open(r"C:\dev\tmp\elf_jp_strings.txt","w",encoding="utf-8",newline="\n").write("\n".join(out)+"\n")
print("wrote elf_jp_strings.txt")
for line in out[:40]: print(line)
