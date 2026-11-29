import io
T=r"C:\dev\tmp"
# 1) 修改 batch2 名称译文为官方风格
p=T+r"\utf8_batch2.tsv"
rows=[l.split("\t") for l in io.open(p,encoding="utf-8").read().splitlines()]
fix={
 "摩加納":"摩爾加納",
 "摩加納房間":"摩爾加納房間",
 "正義＆加洛林":"正義＆卡洛琳",
}
out=[]
for r in rows:
    if len(r)>=3 and r[2] in fix: r[2]=fix[r[2]]
    out.append("\t".join(r))
io.open(p,"w",encoding="utf-8",newline="\n").write("\n".join(out)+"\n")
print("patched batch2 names")
# 2) 让 build_additive2 输出映射
p2=T+r"\build_additive2.py"
s=io.open(p2,encoding="utf-8").read()
if "additive_map.json" not in s:
    s=s.replace('    print("applied", applied, "skipped", skipped)','''    import json as _json
    _json.dump({"inv": inv, "assigned": {k: list(v) for k, v in assigned.items()}},
               io.open(T + r"\\\\additive_map.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("applied", applied, "skipped", skipped)''')
    io.open(p2,"w",encoding="utf-8",newline="\n").write(s)
print("patched build_additive2")
