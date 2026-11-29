import io,json,os,struct,sys
sys.path.insert(0,T) if False else None
T=r"C:\dev\tmp"
src=io.open(T+r"\build_combined_font.py",encoding="utf-8").read(); ns={}
exec(src.split("def main(")[0],ns)
def glyphs(path):
    b=open(path,"rb").read(); info=ns["parse_font"](b); raw=ns["decode_stream"](b,info); bpg=info["bpg"]
    return info,[bytes(raw[i*bpg:(i+1)*bpg]) for i in range(len(raw)//bpg)]
cn_info,cn=glyphs(T+r"\modcpk_build\mod\app_system\font\font_p5.fnt")
jp_info,jp=glyphs(T+r"\nps\jp_font_ex\app_system\font\font_p5.fnt")
# JP ctbl: unicode -> first index
b=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
C=list(struct.unpack_from("<3886H",b,0x1950))
uni2idx={}
for i,u in enumerate(C):
    if u and u not in uni2idx: uni2idx[u]=i
# 动态字符 -> CN 槽位
dyn=json.load(io.open(T+r"\dyn_char_slots.json",encoding="utf-8"))
old=json.load(io.open(T+r"\repo_zh_patch\data\cn_char_slots.json",encoding="utf-8"))
for ch,s in old.items(): dyn.setdefault(ch,s)
recs=[bytearray(g) for g in cn]
placed=0; missing=[]
for ch,cn_slot in dyn.items():
    u=ord(ch)
    if u>0xFFFF: continue
    idx=uni2idx.get(u)
    if idx is None or not (0<=cn_slot<len(cn)): missing.append(ch); continue
    recs[idx]=bytearray(cn[cn_slot]); placed+=1
print("placed",placed,"missing",len(missing),missing[:10])
codes=ns["make_encoder"](cn_info["dct"])
bitstream,positions,total=ns["encode_records"](recs,codes)
out=bytearray(); out+=open(T+r"\modcpk_build\mod\app_system\font\font_p5.fnt","rb").read()[:0x304]
hs,ds,gps=cn_info["hs"],cn_info["ds"],cn_info["gps"]; gc,bpg,us=cn_info["gc"],cn_info["bpg"],cn_info["us"]
out+=struct.pack("<4I",hs,ds,len(bitstream),total)
out+=struct.pack("<HH",bpg,cn_info["uu"])
out+=struct.pack("<III",gc,gps,us)
raw_cn=open(T+r"\modcpk_build\mod\app_system\font\font_p5.fnt","rb").read()
out+=raw_cn[cn_info["dpp"]:cn_info["dpp"]+ds]
out+=struct.pack("<%dI"%len(positions),*positions)
out+=bitstream
open(T+r"\modcpk_build\font_p5_font3.fnt","wb").write(bytes(out))
print("wrote font3",len(out))
# roundtrip
info2=ns["parse_font"](bytes(out)); raw2=ns["decode_stream"](bytes(out),info2)
recs2=[bytes(raw2[i*bpg:(i+1)*bpg]) for i in range(len(recs))]
print("roundtrip",all(bytes(recs[i])==recs2[i] for i in range(len(recs))))
