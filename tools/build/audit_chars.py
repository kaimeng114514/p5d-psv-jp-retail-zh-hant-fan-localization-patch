import io,json,sys,struct
T=r"C:\dev\tmp"
sys.path.insert(0,T)
import patch_jp_messages2 as P
chars=set()
rows=[l.split("\t") for l in io.open(T+r"\utf8_batch1.tsv",encoding="utf-8").read().splitlines()]
for r in rows:
    if len(r)>=3: chars.update(r[2])
lines=io.open(T+r"\eboot_sjis_trans.tsv",encoding="utf-8").read().splitlines()
for l in lines:
    p=l.split("\t")
    if len(p)>=3: chars.update(p[2].replace("|",""))
for jp,cn in P.TRANS: chars.update(cn)
for jp,cn in P.TRANS_UTF8: chars.update(cn)
chars.discard("\n")
# JP ctbl set
b=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
C=list(struct.unpack_from("<3886H",b,0x1950))
known=set(C)
print("total translation chars:",len(chars))
not_in_ctbl=[c for c in chars if ord(c) not in known]
print("not in JP ctbl:",len(not_in_ctbl),"".join(not_in_ctbl))
dyn=json.load(io.open(T+r"\dyn_char_slots.json",encoding="utf-8"))
missing=[c for c in chars if c not in dyn]
print("missing mapping:",len(missing),"".join(missing))
