import json
d=json.load(open(r"C:\dev\tmp\bl_targets103.json"))
def callers(t): return d.get(hex(t),[])
for t in (0x8115e03c,0x81182aac,0x8115e03e,0x8118058e):
    print(hex(t),"<-",[hex(x) for x in callers(t)][:10])
