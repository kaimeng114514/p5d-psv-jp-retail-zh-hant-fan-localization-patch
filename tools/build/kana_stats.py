import io,re
T=r"C:\dev\tmp"
rows=[l.split("\t") for l in io.open(T+r"\items_translated.tsv",encoding="utf-8").read().splitlines()]
kana=re.compile(r"[\u3040-\u30ff]+")
from collections import Counter
cnt=Counter()
for r in rows:
    for m in kana.findall(r[2]):
        cnt[m]+=1
print("strings:",len(rows))
print("kana tokens:",len(cnt))
for tok,n in cnt.most_common(60): print(n,tok)
