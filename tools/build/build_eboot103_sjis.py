#!/usr/bin/env python3
"""Build the 1.03 JP eboot with the full Chinese text patch:
  - historic SJIS TRANS + UTF-8 TRANS_UTF8 (labels)
  - the cp932 UI message table translations (eboot_sjis_trans.tsv)
Rebuilds a bootable SELF with the FAGDec plaintext template (build_self of patch_jp_messages2).
"""
import io, sys

T = r"C:\dev\tmp"
sys.path.insert(0, T)
import patch_jp_messages2 as P

ELF_IN = T + r"\nps\fagdec103\eboot103.elf"
SELF_BASE = T + r"\nps\fagdec103\eboot.bin"
ELF_OUT = T + r"\nps\fagdec103\eboot_full.elf"
SELF_OUT = T + r"\nps\fagdec103\eboot_full.bin"


def apply_trans(elf):
    hit = miss = 0
    for jp, cn in P.TRANS:
        jpb = jp.encode("cp932"); cnb = cn.encode("cp932")
        pos = elf.find(jpb); span = len(jpb)
        if pos < 0:
            prefix = jpb[:10]; pos = elf.find(prefix)
            if pos >= 0:
                z = elf.find(b"\0", pos)
                span = (z - pos) if z > pos else 0
        if pos < 0 or span <= 0:
            miss += 1; continue
        if len(cnb) > span:
            print("skip too long", cn); miss += 1; continue
        elf[pos:pos + span] = cnb + b"\0" * (span - len(cnb)); hit += 1
    for jp, cn in P.TRANS_UTF8:
        jpb = jp.encode("utf-8"); cnb = cn.encode("utf-8")
        pos = elf.find(jpb)
        if pos >= 0 and len(cnb) <= len(jpb):
            elf[pos:pos + len(jpb)] = cnb + b"\0" * (len(jpb) - len(cnb))
    return hit, miss


def apply_msgtable(elf):
    lines = io.open(T + r"\eboot_sjis_trans.tsv", encoding="utf-8").read().splitlines()
    n = 0
    for line in lines:
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        off = int(parts[0], 16)
        cn = parts[2].replace("|", "\n")
        # locate entry: prefix \xf2\x05\xff\xff then 2 byte prefix char then text
        assert elf[off:off + 4] == b"\xf2\x05\xff\xff", hex(off)
        ts = off + 6
        z = elf.find(b"\0", ts)
        span = z - ts
        cb = cn.encode("cp932")
        if len(cb) > span:
            print("msgtable too long", hex(off), cn)
            continue
        elf[ts:ts + span] = cb + b"\0" * (span - len(cb))
        n += 1
    return n


def main():
    elf = bytearray(open(ELF_IN, "rb").read())
    n = apply_msgtable(elf)
    print("msgtable entries patched", n)
    hit, miss = apply_trans(elf)
    print("TRANS/TRANS_UTF8 hits", hit, "miss", miss)
    open(ELF_OUT, "wb").write(bytes(elf))
    base = open(SELF_BASE, "rb").read()
    out = P.build_self(base, bytes(elf))
    open(SELF_OUT, "wb").write(out)
    print("wrote", ELF_OUT, len(elf), "and", SELF_OUT, len(out))


if __name__ == "__main__":
    main()
