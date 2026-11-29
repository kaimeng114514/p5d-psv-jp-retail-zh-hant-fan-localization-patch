import io
T=r"C:\dev\tmp"
rows=[l.split("\t") for l in io.open(T+r"\utf8_cands.tsv",encoding="utf-8").read().splitlines()]
sel=[]
for r in rows:
    o=int(r[0],16); t=r[2]
    if 0x2ee000<=o<0x306000: continue
    if any(k in t for k in ("です","ます","ください","ましょう","ません","ました","ください。")):
        sel.append((o,t))
print("outside-range sentence-like:",len(sel))
for o,t in sel[:60]: print(hex(o),t)
