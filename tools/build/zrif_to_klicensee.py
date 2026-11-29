import base64,re,zlib,struct,sys,os
sys.path.insert(0,r"C:\dev\nativ_src\decrypt")
from vitadecrypt import rif as vrif
# 从 pkg2zip_zrif.c 提取字典
src=open(r"C:\dev\tmp\pkg2zip_src\pkg2zip_zrif.c",encoding="utf-8",errors="replace").read()
m=re.search(r"static const uint8_t zrif_dict\[\]\s*=\s*\{(.*?)\};", src, re.S)
nums=[int(x) for x in re.findall(r"\d+", m.group(1))]
zdict=bytes(nums)
print("zdict len",len(zdict))
def zrif_to_rif(z):
    raw=base64.b64decode(z)
    assert raw[0]&0x0f==8, "not deflate"
    infl=raw[6:]  # 2 byte zlib header + 4 byte dict id (FDICT set)
    o=zlib.decompressobj(-15,zdict=zdict)
    out=o.decompress(infl)
    try: out+=o.flush()
    except Exception: pass
    return out
z="KO5ifR1dQ+d7BYCshdhiCHQJyP4A16Bgfz9HUxeopfj8p2obfTv3/lrTW9l3395+NzVwNMYHNwAAArEVxAAA"
rif=zrif_to_rif(z)
print("rif len",len(rif),rif[:32].hex())
info=vrif.parse_rif(rif)
print("content_id",info.content_id if hasattr(info,'content_id') else '?')
print("attrs",[a for a in dir(info) if not a.startswith('_')])
key=getattr(info,'key',None)
print("key",key.hex() if key else None)
open(r"C:\dev\tmp\nps\klicensee.bin","wb").write(key)
