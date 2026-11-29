#!/usr/bin/env python3
"""Rebuild font.ctbl so that every character used by dynamic (eboot) text is placed at the
Chinese font's real glyph slot (recognised by shape matching).

ctbl layout (FCT0):
  +0x00 magic, +0x04 65536, +0x08 32, +0x0C 780(0x30C), +0x10 6480(0x1950), +0x14 14252(0x37AC)
  +0x18 3886, +0x1C 3886
  [0x1950] 3886 x u16  -> "unicode list" (index = glyph slot)
  [0x37AC] 3886 x u16  -> parallel table (unknown)
The engine maps a character to the *index* of its Unicode in the 0x1950 array; the glyph in
the font at that index is what gets drawn.  The Chinese font does NOT share the Japanese
glyph order, so every dynamic character must be explicitly placed at its real CN slot.
"""
import io, json, struct, sys

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
OUT = T + r"\modcpk_build\mod\app_system\font\font.ctbl"
N = 3886
OFF1 = 0x1950
OFF2 = 0x37AC


def main():
    raw = bytearray(open(JP_CTBL, "rb").read())
    assert raw[:4] == b"FCT0"
    C = list(struct.unpack_from("<%dH" % N, raw, OFF1))

    mapping = json.load(io.open(T + r"\dyn_char_slots.json", encoding="utf-8"))
    # merge in the older, manually verified label mapping
    old = json.load(io.open(T + r"\repo_zh_patch\data\cn_char_slots.json", encoding="utf-8"))
    for ch, slot in old.items():
        mapping.setdefault(ch, slot)

    placed = 0
    for ch, slot in mapping.items():
        if not (0 <= slot < N):
            continue
        u = ord(ch)
        if u > 0xFFFF:
            continue
        C[slot] = u
        placed += 1
    # remove duplicate occurrences of the characters we placed (engine takes the first hit)
    wanted = {}
    for ch, slot in mapping.items():
        if 0 <= slot < N and ord(ch) <= 0xFFFF:
            wanted[ord(ch)] = slot
    dropped = 0
    for i, u in enumerate(C):
        if u in wanted and wanted[u] != i:
            C[i] = 0xFFE5 if i != wanted[u] else u
            if C[i] == 0xFFE5:
                dropped += 1
    struct.pack_into("<%dH" % N, raw, OFF1, *C)
    open(OUT, "wb").write(bytes(raw))
    print("placed", placed, "chars; dropped duplicates", dropped, "->", OUT)


if __name__ == "__main__":
    main()
