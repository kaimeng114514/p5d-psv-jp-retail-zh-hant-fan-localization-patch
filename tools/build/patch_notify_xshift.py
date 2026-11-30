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

CAVE_VA = 0x812E7886          # 543-byte zero hole inside the RX segment
DRAW_API = 0x8101EA42         # text draw entry (prologue push.w replaced by b.w cave)
RESUME = DRAW_API + 4

CAVE_ASM = f"""
push.w {{r4, r5, r6, r7, r8, lr}}
push {{r0, r1, r2, r3}}
mov ip, lr
bic ip, ip, #1
movw r2, #0
movt r2, #0x8110
cmp ip, r2
blt out
movw r2, #0
movt r2, #0x8111
cmp ip, r2
bge out
vcvt.s32.f32 s6, s0
vcvt.s32.f32 s7, s1
vmov r0, s6
vmov r1, s7
cmp r0, #400
blt check_b
cmp r0, #560
bgt check_b
cmp r1, #220
blt check_b
cmp r1, #320
bgt check_b
movw r2, #0
movt r2, #0x4325
vmov s5, r2
vsub.f32 s0, s0, s5
b out
check_b:
cmp r1, #400
blt out
cmp r1, #560
bgt out
cmp r0, #220
blt out
cmp r0, #320
bgt out
movw r2, #0
movt r2, #0x4325
vmov s5, r2
vsub.f32 s1, s1, s5
out:
pop {{r0, r1, r2, r3}}
b.w #{RESUME}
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

ks = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
cave, cnt = ks.asm(CAVE_ASM, CAVE_VA)
cave = bytes(cave)
print("cave insns", cnt, "bytes", len(cave))

# cave area must be zero padding
cave_off = v2f(segs, CAVE_VA)
assert all(b == 0 for b in data[cave_off:cave_off + len(cave)]), "cave area not empty"
data[cave_off:cave_off + len(cave)] = cave

# hook the API prologue: push.w {r4-r8,lr} (4 bytes) -> b.w cave
hook, _ = ks.asm(f"b.w #{CAVE_VA}", DRAW_API)
hook = bytes(hook)
hoff = v2f(segs, DRAW_API)
old = bytes(data[hoff:hoff + 4])
print("prologue", old.hex(), "-> hook", hook.hex())
assert old == bytes.fromhex("2de9f041")
assert len(hook) == 4
data[hoff:hoff + 4] = hook

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
print("-- cave --")
for ins in md.disasm(cave, CAVE_VA):
    print(f"  {ins.address:08x} {ins.mnemonic:<9} {ins.op_str}")

open(ELF, "wb").write(bytes(data))
out = P.build_self(open(BASE, "rb").read(), bytes(data))
open(OUT, "wb").write(out)
print("wrote", OUT, len(out))
