import io,re
T=r"C:\dev\tmp"
lines=io.open(T+r"\elf_jp_strings.txt",encoding="utf-8").read().splitlines()
seen={}
for line in lines:
    parts=line.split("\t")
    if len(parts)!=3: continue
    off=int(parts[0],16); n=int(parts[1]); t=parts[2]
    if t in seen: continue
    # filters
    if any(x in t for x in ("%","\\","/","http",":","：","_","=","Debug","debug","TEST","test","ダミー","仮","エラー","error")): continue
    if re.search(r"[A-Za-z]{3,}", t): continue
    if len(t)<3 or n>240: continue
    seen[t]=(off,n)
print("candidates:",len(seen))
lines_out=[]
for t,(off,n) in sorted(seen.items(), key=lambda kv: kv[1][0]):
    lines_out.append(f"{off:#x}\t{n}\t{t}")
io.open(T+r"\utf8_cands.tsv","w",encoding="utf-8",newline="\n").write("\n".join(lines_out)+"\n")
for l in lines_out[:60]: print(l)
