#!/usr/bin/env python3
"""1.03 JP eboot + Chinese text patches + RE-INIT fonts after patch CPKs are mounted.
Patch: wrapper 0x8115E1E8 that calls the cpk mount function (0x8118058E) is redirected to a
code cave that calls mount, then calls font-init (0x81030E1C) a second time (after mounts),
so font.ctbl/fonts provided by patch2 can be picked up.
"""
import struct, sys, zlib
sys.path.insert(0, r"C:\dev\tmp")
import patch_jp_messages as P

T = r"C:\dev\tmp"
SRC_ELF = T + r"\nps\fagdec103\eboot103.elf"
SRC_SELF = T + r"\nps\fagdec103\eboot.bin"
OUT_ELF = T + r"\nps\fagdec103\eboot_retryfont.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_retryfont.bin"

MOUNT_FN = 0x8118058E
FONT_FN = 0x81030E1C
PATCH_SITE = 0x8115E1F2          # bl MOUNT_FN inside wrapper
CAVE = 0x812E7886                # zero padding in seg0


def v2f(v):
    if 0x81000000 <= v < 0x8131c000:
        return 0xe0 + (v - 0x81000000)
    raise ValueError(hex(v))


def enc_bl(addr, target):
    off = target - (addr + 4)
    S = (off >> 24) & 1
    I1 = (off >> 23) & 1
    I2 = (off >> 22) & 1
    imm10 = (off >> 12) & 0x3FF
    imm11 = (off >> 1) & 0x7FF
    J1 = (1 - (I1 ^ S)) & 1
    J2 = (1 - (I2 ^ S)) & 1
    return struct.pack("<HH", 0xF000 | (S << 10) | imm10, 0xD000 | (J1 << 13) | (J2 << 11) | imm11)


def main():
    elf = bytearray(open(SRC_ELF, "rb").read())

    # 1) Chinese text patches (same as text-only build)
    hit = miss = 0
    for jp, cn in P.TRANS:
        jpb = jp.encode("cp932"); cnb = cn.encode("cp932")
        pos = elf.find(jpb); span = len(jpb)
        if pos < 0:
            prefix = jpb[:10]; pos = elf.find(prefix)
            if pos >= 0:
                z = elf.find(b"\0", pos)
                if z > pos: span = z - pos
                else: pos = -1
        if pos < 0:
            miss += 1; continue
        if len(cnb) > span: continue
        elf[pos:pos + span] = cnb + b"\0" * (span - len(cnb)); hit += 1
    for jp, cn in P.TRANS_UTF8:
        jpb = jp.encode("utf-8"); cnb = cn.encode("utf-8")
        pos = elf.find(jpb)
        if pos >= 0 and len(cnb) <= len(jpb):
            elf[pos:pos + len(jpb)] = cnb + b"\0" * (len(jpb) - len(cnb))
    print("text patches: SJIS", hit, "miss", miss)

    # 2) code cave: mount, then font init again, return
    cave = bytearray()
    cave += struct.pack("<H", 0xB510)                     # push {r4, lr}
    cave += enc_bl(CAVE + len(cave), MOUNT_FN)            # bl mount
    cave += enc_bl(CAVE + len(cave), FONT_FN)             # bl font-init
    cave += struct.pack("<H", 0xBD10)                     # pop {r4, pc}
    cf = v2f(CAVE)
    elf[cf:cf + len(cave)] = cave
    print("cave written:", cave.hex())

    # 3) redirect wrapper's mount call to the cave
    pf = v2f(PATCH_SITE)
    old = bytes(elf[pf:pf + 4])
    elf[pf:pf + 4] = enc_bl(PATCH_SITE, CAVE)
    print("patched", hex(PATCH_SITE), old.hex(), "->", elf[pf:pf + 4].hex())

    open(OUT_ELF, "wb").write(bytes(elf))
    base = open(SRC_SELF, "rb").read()
    out = P.build_self(base, bytes(elf))
    open(OUT_SELF, "wb").write(out)
    print("wrote", OUT_ELF, len(elf), "and", OUT_SELF, len(out))


if __name__ == "__main__":
    main()
