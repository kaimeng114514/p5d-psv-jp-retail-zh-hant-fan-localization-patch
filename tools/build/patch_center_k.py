import struct
import sys
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

sys.path.insert(0, r"C:\dev\tmp")
import patch_jp_messages2 as P

T = r"C:\dev\tmp"
ELF = T + r"\nps\fagdec103\eboot_final7.elf"
BASE = T + r"\nps\fagdec103\eboot.bin"
OUT = T + r"\nps\fagdec103\eboot_final7.bin"

# twins "commu rank unlocked" notification: centering coefficient Wp*k, k: 0.5 -> 0.75
SITE = 0x81103DE4
OLD = bytes.fromhex("b6ee000a")   # vmov.f32 s0, #0.5
NEW = bytes.fromhex("b6ee080a")   # vmov.f32 s0, #0.75


def load_segs(data):
    e_phoff, = struct.unpack_from("<I", data, 28)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 42)
    segs = []
    for i in range(e_phnum):
        p_type, p_off, p_va, p_pa, p_fsz, p_msz, p_fl, p_al = struct.unpack_from("<8I", data, e_phoff + i * 32)
        if p_type == 1:
            segs.append((p_off, p_va, p_fsz))
    return segs


def v2f(segs, va):
    for off, sva, fsz in segs:
        if sva <= va < sva + fsz:
            return off + (va - sva)
    raise SystemExit("VA not mapped")


data = bytearray(open(ELF, "rb").read())
segs = load_segs(data)
off = v2f(segs, SITE)
cur = bytes(data[off:off + 4])
print("site", hex(SITE), "current", cur.hex())
if cur == OLD:
    data[off:off + 4] = NEW
    print("patched ->", NEW.hex())
elif cur == NEW:
    print("already patched")
else:
    raise SystemExit("unexpected instruction at site")

# sanity: disassemble
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
for ins in md.disasm(bytes(data[off:off + 4]), SITE):
    print("  now:", ins.mnemonic, ins.op_str)

open(ELF, "wb").write(bytes(data))
out = P.build_self(open(BASE, "rb").read(), bytes(data))
open(OUT, "wb").write(out)
print("wrote", OUT, len(out))
