import io
T=r"C:\dev\tmp"
p=T+r"\utf8_batch2.tsv"
s=io.open(p,encoding="utf-8").read().replace("正義＆卡洛琳","正義＆卡羅琳")
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched to 卡羅琳")
