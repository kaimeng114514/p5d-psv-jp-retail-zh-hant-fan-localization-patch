import struct,io,sys
T=r"C:\dev\tmp"
sys.path.insert(0,T)
src=io.open(T+r"\build_combined_font.py",encoding="utf-8").read(); ns={}
exec(src.split("def main(")[0],ns)
def glyphs(p):
    b=open(p,"rb").read(); info=ns["parse_font"](b); raw=ns["decode_stream"](b,info); bpg=info["bpg"]
    return [bytes(raw[i*bpg+6:(i+1)*bpg]) for i in range(len(raw)//bpg)]
f2=glyphs(T+r"\modcpk_build\font_p5_combined2.fnt")
jp=glyphs(T+r"\nps\jp_font_ex\app_system\font\font_p5.fnt")
cn=glyphs(T+r"\modcpk_build\mod\app_system\font\font_p5.fnt")
jpct=open(T+r"\nps\jp_ctbl_ex\app_system\font\font.ctbl","rb").read()
C_off,C_end=struct.unpack_from("<II",jpct,0x10)
C=list(struct.unpack_from("<%dH"%((C_end-C_off)//2),jpct,C_off))
diff=[i for i in range(len(jp)) if jp[i]!=cn[i]]
print("pixel diffs cn vs jp:",len(diff))
print("first diffs:",diff[:10])
def slots_eq(font,g):
    return [i for i,x in enumerate(font) if x==g][:8]
for shown in ("舌","槍","明","説"):
    s=[i for i,u in enumerate(C) if u==ord(shown)][0]
    print(shown,"jp slot",s,"f2[slot]==jp[slot]",f2[s]==jp[s],"f2[slot]==cn[slot]",f2[s]==cn[s])
    print("   slots in f2 equal to jp glyph:",slots_eq(f2,jp[s]))
    print("   slots in jp equal to same:",slots_eq(jp,jp[s])[:3])
