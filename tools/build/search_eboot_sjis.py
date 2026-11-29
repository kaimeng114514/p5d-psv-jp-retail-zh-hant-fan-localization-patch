import re
P=r"C:\dev\tmp\nps\fagdec103\eboot103.elf"
b=open(P,"rb").read()
tests=["チュートリアルを開始","よろしいですか","冠しい","チュートリアルを開始します。"]
for s in tests:
    e=s.encode("cp932")
    i=b.find(e)
    print("cp932",repr(s),"found",hex(i) if i>=0 else -1)
    for enc in ("utf-8",):
        i2=b.find(s.encode(enc))
        print("  ",enc,"found",hex(i2) if i2>=0 else -1)
# 扫描所有 cp932 串
out=[]
i=0
pat=re.compile(rb"(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc])+")
for m in pat.finditer(b):
    try: t=m.group().decode("cp932")
    except Exception: continue
    if len(t)>=4 and re.search(r"[ぁ-んァ-ン一-龯]", t):
        out.append((m.start(),t))
print("cp932 jp strings:",len(out))
seen=set()
for off,t in out:
    if t in seen: continue
    seen.add(t)
    if any(k in t for k in ("チュートリアル","よろしい","開始","はい","いいえ")):
        print(hex(off),repr(t))
