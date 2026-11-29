import io
T=r"C:\dev\tmp"
slot={}
for line in io.open(T+r"\slot_ocr2.tsv",encoding="utf-8").read().splitlines():
    s,t,c=line.split("\t")
    if len(t)==1: slot[int(s)]=t
def decode_persona(b):
    out=[]; i=0
    while i<len(b):
        x=b[i]
        if x<0x80:
            out.append(("1",x)); i+=1
        elif i+1<len(b):
            idx=(x-0x81)*0x80 + (b[i+1]-0x80+0x20)
            out.append(("2",idx)); i+=2
        else: i+=1
    return out
for name in (r"nps\msgs_cn\data\C\msg_tutorial.bin", r"nps\msgs_jp\data\msg_tutorial.bin"):
    b=open(T+"\\"+name,"rb").read()
    dec=decode_persona(b)
    chars="".join(slot.get(v,"·") if k=="2" else (chr(v) if 32<=v<127 else "·") for k,v in dec)
    print("###",name,len(b))
    print(repr(chars[:300]))
