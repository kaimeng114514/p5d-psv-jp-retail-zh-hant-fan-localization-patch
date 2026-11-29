import io,json,struct
T=r"C:\dev\tmp"
src=io.open(T+r"\build_combined_font.py",encoding="utf-8").read(); ns={}
exec(src.split("def main(")[0],ns)
def glyphs(path):
    b=open(path,"rb").read(); info=ns["parse_font"](b); raw=ns["decode_stream"](b,info); bpg=info["bpg"]
    return info,raw,b,[bytes(raw[i*bpg:(i+1)*bpg]) for i in range(len(raw)//bpg)]
cn_info,cn_raw,cn_bytes,cn=glyphs(T+r"\modcpk_build\mod\app_system\font\font_p5.fnt")
b=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
C=list(struct.unpack_from("<3886H",b,0x1950))
uni2idx={}
for i,u in enumerate(C):
    if u and u not in uni2idx: uni2idx[u]=i
dyn=json.load(io.open(T+r"\dyn_char_slots.json",encoding="utf-8"))
def skip(ch):
    u=ord(ch)
    if u<0x3000: return True
    if 0x3040<=u<=0x30FF: return True
    if 0xFF00<=u<=0xFFEF: return True
    return False
recs=[bytearray(g) for g in cn]
placed=0; miss=0
for ch,slot in dyn.items():
    if skip(ch): continue
    u=ord(ch)
    if u>0xFFFF: continue
    idx=uni2idx.get(u)
    if idx is None or not (0<=slot<len(cn)): miss+=1; continue
    recs[idx]=bytearray(cn[slot]); placed+=1
print("font3b placed",placed,"miss",miss)
codes=ns["make_encoder"](cn_info["dct"])
bits,positions,total=ns["encode_records"](recs,codes)
out=bytearray(); raw=cn_bytes
out+=raw[:0x304]
hs,ds,gps=cn_info["hs"],cn_info["ds"],cn_info["gps"]; gc,bpg,us=cn_info["gc"],cn_info["bpg"],cn_info["us"]
out+=struct.pack("<4I",hs,ds,len(bits),total)
out+=struct.pack("<HH",bpg,cn_info["uu"])
out+=struct.pack("<III",gc,gps,us)
out+=raw[cn_info["dpp"]:cn_info["dpp"]+ds]
out+=struct.pack("<%dI"%len(positions),*positions)
out+=bits
open(T+r"\modcpk_build\font_p5_font3b.fnt","wb").write(bytes(out))
info2=ns["parse_font"](bytes(out)); raw2=ns["decode_stream"](bytes(out),info2)
recs2=[bytes(raw2[i*bpg:(i+1)*bpg]) for i in range(len(recs))]
print("roundtrip",all(bytes(recs[i])==recs2[i] for i in range(len(recs))),"size",len(out))
