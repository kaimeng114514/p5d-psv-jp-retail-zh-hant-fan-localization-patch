#!/usr/bin/env python3
"""build_modsupport_eboot.py - build the JP (PCSG01030) eboot with:
  * Chinese text patches (SJIS messages + UTF-8 config labels)
  * ModSupport patch: mounts a third CPK "mod.cpk" from data/ next to data.cpk/vita.cpk
The mod support patch mirrors zarroboogs' pXd-patches (PCSE01275) approach, ported to the JP build:
the hardcoded cpk name table (vita.cpk, data.cpk) is relocated to a free area and extended with
"mod.cpk" as the highest-priority entry; the mount loop bound is raised from 2 to 3.
"""
import io
import struct
import sys

sys.path.insert(0, r"C:\dev\tmp")
import patch_jp_messages as P

T = r"C:\dev\tmp"
ELF_IN = T + r"\p5d_jp\fagdec_jp\eboot.fagdec.elf"
SELF_BASE = T + r"\p5d_jp\fagdec_jp\eboot.bin"
OUT_SELF = T + r"\p5d_jp\fagdec_jp\eboot_modsupport.bin"
OUT_ELF = T + r"\p5d_jp\fagdec_jp\eboot_modsupport.elf"

SEG0_OFF, SEG0_VA, SEG0_SZ = 0xE0, 0x81000000, 0x31B518
SEG1_OFF, SEG1_VA, SEG1_SZ = 0x31B600, 0x8131C000, 0x214374

TABLE_VA = 0x814F7354           # free zero area in segment 1 (verified: no references inside)
LOOP_MOVW_FILE = SEG0_OFF + (0x8117F1D6 - SEG0_VA)   # 0x17f2b6
LOOP_CMP_FILE = SEG0_OFF + (0x8117F284 - SEG0_VA)    # 0x17f364
TABLE_FILE = SEG1_OFF + (TABLE_VA - SEG1_VA)         # 0x4f6954


def movw(reg, imm):
    imm &= 0xFFFF
    return struct.pack("<HH", 0xF240 | (((imm >> 11) & 1) << 10) | ((imm >> 12) & 0xF),
                       0 | (((imm >> 8) & 7) << 12) | (reg << 8) | (imm & 0xFF))


def movt(reg, imm):
    imm &= 0xFFFF
    return struct.pack("<HH", 0xF2C0 | (((imm >> 11) & 1) << 10) | ((imm >> 12) & 0xF),
                       (((imm >> 8) & 7) << 12) | (reg << 8) | (imm & 0xFF))


def patch_text(elf):
    patched = patched_u = 0
    for jp, cn in P.TRANS:
        jpb = jp.encode("cp932")
        cnb = cn.encode("cp932")
        if len(cnb) > len(jpb):
            raise SystemExit(f"translation too long ({len(cnb)}>{len(jpb)}): {cn!r}")
        pos = elf.find(jpb)
        span = len(jpb)
        if pos < 0:
            prefix = "クロスセーブでは、".encode("cp932") if "クロスセーブ" in jp else None
            if prefix:
                p2 = elf.find(prefix)
                if p2 >= 0:
                    z = elf.find(b"\0", p2)
                    if z > p2:
                        pos = p2
                        span = z - p2
            if pos < 0:
                raise SystemExit(f"message not found in ELF: {jp!r}")
        if len(cnb) > span:
            raise SystemExit(f"translation too long for the entry ({len(cnb)}>{span}): {cn!r}")
        elf[pos:pos + span] = cnb + b"\0" * (span - len(cnb))
        patched += 1
    for jp, cn in P.TRANS_UTF8:
        jpb = jp.encode("utf-8")
        cnb = cn.encode("utf-8")
        if len(cnb) > len(jpb):
            raise SystemExit(f"utf8 translation too long ({len(cnb)}>{len(jpb)}): {cn!r}")
        pos = elf.find(jpb)
        if pos < 0:
            print(f"  (utf8 string not found, skipped: {jp!r})")
            continue
        elf[pos:pos + len(jpb)] = cnb + b"\0" * (len(jpb) - len(cnb))
        patched_u += 1
    print(f"text patch: {patched} sjis + {patched_u} utf-8")


def patch_modsupport(elf, order="first"):
    # order: "first" -> mod.cpk mounted first (like the US patch); "last" -> mounted last
    if order == "first":
        names = (b"mod.cpk", b"vita.cpk", b"data.cpk")
    elif order == "last":
        names = (b"vita.cpk", b"data.cpk", b"mod.cpk")
    elif order == "hedge":
        names = (b"mod.cpk", b"vita.cpk", b"data.cpk", b"mod2.cpk")
    elif order == "idhedge":
        # 文件名模式 + ID 模式 mod 各放前后两端：兼容两种挂载优先级方向
        names = (b"mod.cpk", b"mod_id.cpk", b"vita.cpk", b"data.cpk",
                 b"mod2.cpk", b"mod2_id.cpk")
    else:
        raise SystemExit("unknown order " + order)
    # sanity check the original instructions
    assert bytes(elf[LOOP_MOVW_FILE:LOOP_MOVW_FILE + 8]) == bytes.fromhex("4ff2f470c8f23910"), \
        elf[LOOP_MOVW_FILE:LOOP_MOVW_FILE + 8].hex()
    assert bytes(elf[LOOP_CMP_FILE:LOOP_CMP_FILE + 2]) == bytes.fromhex("022f"), \
        elf[LOOP_CMP_FILE:LOOP_CMP_FILE + 2].hex()

    # 3-entry name table: mod.cpk first (highest priority, same as the US patch layout)
    table = bytearray()
    for name in names:
        entry = bytearray(0x104)
        struct.pack_into("<i", entry, 0, -1)
        entry[4:4 + len(name)] = name
        table += entry
    elf[TABLE_FILE:TABLE_FILE + len(table)] = table

    # repoint the loop at the new table
    elf[LOOP_MOVW_FILE:LOOP_MOVW_FILE + 4] = movw(0, TABLE_VA)
    elf[LOOP_MOVW_FILE + 4:LOOP_MOVW_FILE + 8] = movt(0, TABLE_VA >> 16)
    # mount N cpks instead of 2
    elf[LOOP_CMP_FILE:LOOP_CMP_FILE + 2] = bytes([len(names), 0x2F])
    print(f"mod support patch: table @ {TABLE_VA:#x}, loop count 2 -> {len(names)}, order={order}")


def main():
    order = sys.argv[1] if len(sys.argv) > 1 else "first"
    global OUT_SELF, OUT_ELF
    if order != "first":
        OUT_SELF = OUT_SELF.replace(".bin", "_" + order + ".bin")
        OUT_ELF = OUT_ELF.replace(".elf", "_" + order + ".elf")
    elf = bytearray(open(ELF_IN, "rb").read())
    print(f"ELF {len(elf):,} order={order}")
    patch_text(elf)
    patch_modsupport(elf, order)
    open(OUT_ELF, "wb").write(bytes(elf))
    out = P.build_self(open(SELF_BASE, "rb").read(), bytes(elf))
    open(OUT_SELF, "wb").write(out)
    print(f"wrote {OUT_SELF} ({len(out):,} bytes)")


if __name__ == "__main__":
    main()
