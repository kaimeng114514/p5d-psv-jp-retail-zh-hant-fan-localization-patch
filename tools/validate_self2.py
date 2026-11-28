import struct,zlib,hashlib,sys
sys.path.insert(0,r"C:\dev\tmp")
import patch_jp_messages as P
T=r"C:\dev\tmp"
SELF=T+r"\p5d_jp\fagdec_jp\eboot_patched_final.bin"
ELF=T+r"\p5d_jp\fagdec_jp\eboot.fagdec.elf"
ORIG=T+r"\p5d_jp\fagdec_jp\eboot.bin"
elf=bytearray(open(T+r"\p5d_jp\fagdec_jp\eboot_patched.elf","rb").read())
patched=bytes(elf)
b=open(SELF,"rb").read(); o=open(ORIG,"rb").read()
def hdr(bb):
    vals=struct.unpack_from("<14Q",bb,16)
    return dict(header_len=vals[0],elf_filesize=vals[1],self_filesize=vals[2],section_info_offset=vals[9],controlinfo_offset=vals[11],controlinfo_size=vals[12])
h=hdr(b); ho=hdr(o)
e_phoff=struct.unpack_from("<I",patched,28)[0]; e_phentsize,e_phnum=struct.unpack_from("<HH",patched,42)
fh=[struct.unpack_from("<8I",patched,e_phoff+i*32) for i in range(e_phnum)]
ok=True
print("=== 段校验（对比补丁后的 ELF）===")
for i in range(e_phnum):
    so,sl,comp,enc=struct.unpack_from("<4Q",b,h["section_info_offset"]+i*32)
    data=zlib.decompress(b[so:so+sl]) if comp==2 else b[so:so+sl]
    p_type,p_off,p_va,p_pa,p_fsz,p_msz,p_fl,p_al=fh[i]
    same=data==patched[p_off:p_off+p_fsz]
    print(f"seg{i}: off {so:#x} len {sl:,} comp {comp} enc {enc} rawlen {len(data):,} 匹配:{same}")
    ok &= same
print("=== ELF 头/PHDR 表 ===")
hd_same = b[h["header_len"]:h["header_len"]+52]==patched[:52]
ph_same = b[h["header_len"]+e_phoff:h["header_len"]+e_phoff+e_phnum*32]==patched[e_phoff:e_phoff+e_phnum*32]
print("ELF头一致:",hd_same," PHDR一致:",ph_same); ok &= hd_same and ph_same
print("=== digest + NPDRM ===")
want=hashlib.sha256(patched).digest()
co=h["controlinfo_offset"]; end=co+h["controlinfo_size"]
while co+16<=end:
    ctype,csize=struct.unpack_from("<II",b,co); nxt=struct.unpack_from("<Q",b,co+8)[0]
    if ctype==4:
        got=b[co+16+0x14:co+16+0x34]; print("type4 digest 匹配:",got==want); ok &= got==want
    elif ctype==5:
        z=b[co+16:co+16+0x80]==b"\0"*0x80; print("type5 NPDRM 清零:",z); ok&=z
    if not nxt or not csize: break
    co+=csize
print("self_filesize:",h["self_filesize"],"实际:",len(b),"一致:",h["self_filesize"]==len(b)); ok&=h["self_filesize"]==len(b)
print("=== 结果:", "PASS" if ok else "FAIL","===")
