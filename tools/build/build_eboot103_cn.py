#!/usr/bin/env python3
"""Build a patched 1.03 JP eboot (ELF -> plain SELF) that:
  1) renames the P5 font path  app_system/font/font_p5.fnt -> font_cn.fnt
     so the Chinese font can be shipped under a non-conflicting name via patch CPK;
  2) applies the Traditional Chinese text patches (SJIS messages + UTF-8 labels).
Usage: python build_eboot103_cn.py
"""
import struct, sys, zlib
sys.path.insert(0, r"C:\dev\tmp")
import patch_jp_messages as P

T = r"C:\dev\tmp"
SRC_ELF = T + r"\nps\fagdec103\eboot103.elf"
SRC_SELF = T + r"\nps\fagdec103\eboot.bin"   # FAGDec-decrypted plain SELF (console) as header template
OUT_ELF = T + r"\nps\fagdec103\eboot_cn.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_cn.bin"


def patch_elf(elf):
    # 1) font path rename (same length: font_p5.fnt -> font_cn.fnt)
    n = elf.count(b"font_p5.fnt")
    elf = elf.replace(b"font_p5.fnt", b"font_cn.fnt")
    print(f"font path renamed: {n} occurrence(s)")

    # 2) SJIS system messages
    hit = miss = 0
    for jp, cn in P.TRANS:
        jpb = jp.encode("cp932")
        cnb = cn.encode("cp932")
        pos = elf.find(jpb)
        span = len(jpb)
        if pos < 0:
            # handle embedded control bytes / changed entries: locate by stable prefix
            prefix = jpb[:10]
            pos = elf.find(prefix)
            if pos >= 0:
                z = elf.find(b"\0", pos)
                if z > pos:
                    span = z - pos
                else:
                    pos = -1
        if pos < 0:
            miss += 1
            print("  MISS SJIS:", jp[:24])
            continue
        if len(cnb) > span:
            print("  TOO LONG:", cn)
            continue
        elf[pos:pos + span] = cnb + b"\0" * (span - len(cnb))
        hit += 1
    print(f"SJIS patched {hit}, missed {miss}")

    # 3) UTF-8 labels
    hit_u = miss_u = 0
    for jp, cn in P.TRANS_UTF8:
        jpb = jp.encode("utf-8")
        cnb = cn.encode("utf-8")
        pos = elf.find(jpb)
        if pos < 0:
            miss_u += 1
            print("  MISS UTF8:", jp[:24])
            continue
        elf[pos:pos + len(jpb)] = cnb + b"\0" * (len(jpb) - len(cnb))
        hit_u += 1
    print(f"UTF8 patched {hit_u}, missed {miss_u}")
    return elf


def build_self(base, elf):
    """Same as patch_jp_messages.build_self but forces plaintext segments (comp=2, enc=2)."""
    (magic, version, sdk_type, header_type, metadata) = struct.unpack_from("<IIHHI", base, 0)
    assert magic == 0x454353
    (header_len, elf_filesize, self_filesize, unknown, self_offset, appinfo_offset, elf_offset,
     phdr_offset, shdr_offset, section_info_offset, sceversion_offset, controlinfo_offset,
     controlinfo_size, padding) = struct.unpack_from("<14Q", base, 16)

    e_phoff, = struct.unpack_from("<I", elf, 28)
    e_phentsize, e_phnum = struct.unpack_from("<HH", elf, 42)
    assert e_phentsize == 32 and e_phnum > 0

    ph = []
    for i in range(e_phnum):
        p_type, p_off, p_va, p_pa, p_fsz, p_msz, p_fl, p_al = struct.unpack_from("<8I", elf, e_phoff + i * 32)
        ph.append((p_type, p_off, p_fsz))

    old = []
    for i in range(e_phnum):
        old.append(struct.unpack_from("<4Q", base, section_info_offset + i * 32))

    comp = [zlib.compress(elf[off:off + fsz], 9) if fsz else b"" for _t, off, fsz in ph]

    order = sorted(range(e_phnum), key=lambda i: old[i][0])
    new_off = [0] * e_phnum
    cur = header_len
    for i in order:
        off = max(old[i][0], cur)
        off = (off + 0xF) & ~0xF
        new_off[i] = off
        cur = off + len(comp[i])

    total = header_len + e_phoff + e_phnum * e_phentsize
    for i in range(e_phnum):
        total = max(total, new_off[i] + len(comp[i]))
    out = bytearray(total)
    out[0:header_len] = base[0:header_len]
    struct.pack_into("<Q", out, 32, total)  # self_filesize
    struct.pack_into("<Q", out, 24, total)  # elf_filesize (informational)
    for i in range(e_phnum):
        struct.pack_into("<4Q", out, section_info_offset + i * 32,
                         new_off[i], len(comp[i]), 2, 2)   # comp=2 (zlib), enc=2 (plain)
    out[header_len:header_len + 52] = elf[:52]
    dst = header_len + e_phoff
    out[dst:dst + e_phnum * e_phentsize] = base[phdr_offset:phdr_offset + e_phnum * e_phentsize]
    for i in range(e_phnum):
        if comp[i]:
            out[new_off[i]:new_off[i] + len(comp[i])] = comp[i]

    digest = P.sha256(elf).digest()
    co, end = controlinfo_offset, controlinfo_offset + controlinfo_size
    while co + 16 <= end:
        ctype, csize, nxt = struct.unpack_from("<IIQ", out, co)
        if ctype == 4 and co + 16 + 0x34 <= total:
            out[co + 16 + 0x14:co + 16 + 0x34] = digest
        elif ctype == 5 and co + 16 + 0x80 <= total:
            out[co + 16:co + 16 + 0x80] = b"\0" * 0x80
        if not nxt or csize == 0:
            break
        co += csize
    return bytes(out)


def main():
    elf = bytearray(open(SRC_ELF, "rb").read())
    base = open(SRC_SELF, "rb").read()
    elf = patch_elf(elf)
    open(OUT_ELF, "wb").write(bytes(elf))
    self_data = build_self(base, bytes(elf))
    open(OUT_SELF, "wb").write(self_data)
    print("wrote", OUT_ELF, len(elf), "and", OUT_SELF, len(self_data))


if __name__ == "__main__":
    main()
