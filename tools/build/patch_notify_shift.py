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

CAVE_VA = 0x812E7740
HOOK_SITE = 0x81103EEE          # vsub.f32 s16, s16, s0  (generic commu notification centering)
K_SITE = 0x81103DE4             # twins branch coefficient, revert our 0.75 experiment
K_OLD = bytes.fromhex("b6ee080a")   # vmov.f32 s0, #0.75
K_RESTORE = bytes.fromhex("b6ee000a")  # vmov.f32 s0, #0.5

CAVE_ASM = """
vpush {s5}
vsub.f32 s16, s16, s0
movw r12, #0
movt r12, #0x4325
vmov s5, r12
vsub.f32 s16, s16, s5
vpop {s5}
bx lr
"""


def load_segs(data):
    e_phoff, = struct.unpack_from("<I", data, 28)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 42)
    segs = []
    for i in range(e_phnum):
        p_type, p_off, p_va, p_pa, p_fsz, p_msz, p_fl, p_al = struct.unpack_from(
            "<8I", data, e_phoff + i * 32)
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

# 1) revert the 0.75 experiment in the twins branch
koff = v2f(segs, K_SITE)
cur = bytes(data[koff:koff + 4])
print("k site", cur.hex())
if cur == K_OLD:
    data[koff:koff + 4] = K_RESTORE
    print("  reverted 0.75 -> 0.5")
elif cur == K_RESTORE:
    print("  already 0.5")
else:
    raise SystemExit("unexpected k instruction")

# 2) install the -165px shift cave and hook the generic branch centering
ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
cave, cnt = ks.asm(CAVE_ASM, CAVE_VA)
cave = bytes(cave)
print("cave bytes", len(cave))
cave_off = v2f(segs, CAVE_VA)
assert all(b == 0 for b in data[cave_off:cave_off + len(cave)]), "cave area not empty"
data[cave_off:cave_off + len(cave)] = cave

hook, _ = ks.asm(f"bl #{CAVE_VA}", HOOK_SITE)
hook = bytes(hook)
hoff = v2f(segs, HOOK_SITE)
print("hook site old", bytes(data[hoff:hoff + 4]).hex(), "new", hook.hex())
data[hoff:hoff + 4] = hook

# sanity disassembly
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
print("-- cave --")
for ins in md.disasm(cave, CAVE_VA):
    print(f"  {ins.address:08x} {ins.mnemonic:<9} {ins.op_str}")

open(ELF, "wb").write(bytes(data))
out = P.build_self(open(BASE, "rb").read(), bytes(data))
open(OUT, "wb").write(out)
print("wrote", OUT, len(out))
