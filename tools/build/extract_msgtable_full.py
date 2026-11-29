import re,io
P=r"C:\dev\tmp\nps\fagdec103\eboot103.elf"
b=open(P,"rb").read()
pat=b"\xf2\x05\xff\xff"
entries=[]
i=0
while True:
    i=b.find(pat,i)
    if i<0: break
    ts=i+6
    k=b.find(b"\0",ts)
    raw=b[ts:k]
    try: t=raw.decode("cp932")
    except Exception: t=None
    if t and re.search(r"[ぁ-んァ-ン一-龯]",t):
        entries.append((i,ts,k,raw,t))
    i+=1
print("entries:",len(entries))
uniq=[]; seen=set()
for off,ts,end,raw,t in entries:
    if t in seen: continue
    seen.add(t); uniq.append((off,ts,end,raw,t))
print("unique:",len(uniq))
lines=[]
for off,ts,end,raw,t in uniq:
    tt=t.replace("\n","\\n")
    lines.append(str(off)+"\t"+str(ts)+"\t"+str(end)+"\t"+str(len(raw))+"\t"+tt)
io.open(r"C:\dev\tmp\eboot_msgtable_full.tsv","w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
for off,ts,end,raw,t in uniq:
    print(hex(off),"len",len(raw),repr(t))
