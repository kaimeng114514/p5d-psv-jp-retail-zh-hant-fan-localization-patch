import struct
T=r"C:\dev\tmp"
jp=open(T+r"\nps\jp_font_ex\app_system\font\font_p5.fnt","rb").read()
cn=open(T+r"\modcpk_build\mod\app_system\font\font_p5.fnt","rb").read()
print("JP header u32:", [hex(x) for x in struct.unpack_from("<6I",jp,0)])
print("CN header u32:", [hex(x) for x in struct.unpack_from("<6I",cn,0)])
print("JP @0x18:",jp[0x18:0x40].hex())
print("CN @0x18:",cn[0x18:0x40].hex())
print("JP @0x2f0:",jp[0x2f0:0x330].hex())
print("CN @0x2f0:",cn[0x2f0:0x330].hex())
# 比较 0x18..0x304 区间是否完全相同
print("0x18..0x304 identical:",jp[0x18:0x304]==cn[0x18:0x304])
print("0x304..0x330 fields JP:",[hex(x) for x in struct.unpack_from("<8I",jp,0x304)])
print("0x304..0x330 fields CN:",[hex(x) for x in struct.unpack_from("<8I",cn,0x304)])
