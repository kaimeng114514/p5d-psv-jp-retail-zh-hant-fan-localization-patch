import base64,re,zlib,struct,sys,os,hashlib
sys.path.insert(0,r"C:\dev\nativ_src\decrypt")
from vitadecrypt import rif as vrif, sce_self
src=open(r"C:\dev\tmp\pkg2zip_src\pkg2zip_zrif.c",encoding="utf-8",errors="replace").read()
m=re.search(r"static const uint8_t zrif_dict\[\]\s*=\s*\{(.*?)\};", src, re.S)
zdict=bytes(int(x) for x in re.findall(r"\d+", m.group(1)))
def zrif_to_rif(z):
    raw=base64.b64decode(z); infl=raw[6:]
    o=zlib.decompressobj(-15,zdict=zdict); out=o.decompress(infl)
    return out
z="KO5ifR1dQ+d7BYCshdhiCHQJyP4A16Bgfz9HUxeopfj8p2obfTv3/lrTW9l3395+NzVwNMYHNwAAArEVxAAA"
info=vrif.parse_rif(zrif_to_rif(z))
kl=info.klicensee
print("klicensee",kl.hex(),"title",info.title_id,"content",info.content_id)
for tag,p in (("1.02",r"C:\dev\tmp\nps\extract102_dec\eboot.bin"),("1.03",r"C:\dev\tmp\nps\extract103_dec\eboot.bin")):
    data=open(p,"rb").read()
    print("==",tag,"size",len(data),"magic",data[:4])
    try:
        elf=sce_self.decrypt_self(data,kl)
        print("  ELF size",len(elf),"magic",elf[:4],"entry",hex(struct.unpack_from("<I",elf,0x18)[0]))
        out=p.replace("eboot.bin","eboot.elf")
        open(out,"wb").write(elf)
        print("  wrote",out)
    except Exception as e:
        print("  decrypt FAIL:",e)
