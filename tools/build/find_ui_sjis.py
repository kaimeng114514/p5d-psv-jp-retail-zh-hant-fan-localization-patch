import re,io
P=r"C:\dev\tmp\nps\fagdec103\eboot103.elf"
b=open(P,"rb").read()
# SJIS strings
sj=[]
pat=re.compile(rb"(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc])+")
for m in pat.finditer(b):
    try: t=m.group().decode("cp932")
    except Exception: continue
    if len(t)>=2 and re.search(r"[ぁ-んァ-ン一-龯]", t):
        sj.append((m.start(),len(m.group()),t))
print("SJIS count",len(sj))
# 目标：教程/确认类
want=[x for x in sj if any(k in x[2] for k in ("チュートリアル","よろしい","はい","いいえ","開始します","終わります","確認してください","モードを開始"))]
print("targets:",len(want))
for off,n,t in want[:40]: print(hex(off),n,repr(t))
io.open(r"C:\dev\tmp\eboot_sjis_all.tsv","w",encoding="utf-8",newline="\n").write("\n".join(f"{o}\t{n}\t{t}" for o,n,t in sj))
# UTF8 部分
lines=io.open(r"C:\dev\tmp\elf_jp_strings.txt",encoding="utf-8").read().splitlines()
for line in lines:
    parts=line.split("\t")
    if len(parts)==3 and any(k in parts[2] for k in ("よろしい","はい","いいえ")):
        print("UTF8",parts[0],parts[1],repr(parts[2]))
