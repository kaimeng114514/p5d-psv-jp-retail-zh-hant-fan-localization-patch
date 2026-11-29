#!/usr/bin/env python3
"""Build a combined FNT0 font for the Chinese patch:
  - base: Asia Chinese font glyphs (so CN text slot codes render correctly)
  - additionally copy each translated label character's glyph into the *JP* font slot
    (mapped via the original JP ctbl), so UTF-8 dynamic text (which the game maps with the
    JP ctbl from data.cpk) also renders correctly.
Font internal compression: Huffman with the CN font's dictionary (same format as original).
Usage: python build_combined_font.py
"""
import struct, sys

T = r"C:\dev\tmp"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
OUT = T + r"\modcpk_build\font_p5_combined.fnt"

HDR_END = 0x304


def parse_font(b):
    hs, ds, cb, unk = struct.unpack_from("<4I", b, HDR_END)
    bpg, uu = struct.unpack_from("<HH", b, HDR_END + 0x10)
    gc, gps, us = struct.unpack_from("<III", b, HDR_END + 0x14)
    dpp = HDR_END + hs
    dct = [struct.unpack_from("<3H", b, dpp + i * 6) for i in range(ds // 6)]
    block_off = dpp + ds + gps
    return dict(hs=hs, ds=ds, cb=cb, unk=unk, bpg=bpg, uu=uu, gc=gc, gps=gps, us=us,
                dpp=dpp, dct=dct, block_off=block_off)


def decode_stream(b, info):
    out = bytearray()
    dct = info["dct"]
    temp = 0
    for byte in b[info["block_off"]:info["block_off"] + info["cb"]]:
        v = byte
        for _ in range(8):
            temp = dct[temp][(v % 2) + 1]
            v >>= 1
            if dct[temp][1] == 0:
                out.append(dct[temp][2])
                temp = 0
    return bytes(out)


def make_encoder(dct):
    codes = {}
    root = 0
    stack = [(root, 0, 0)]
    while stack:
        node, path, depth = stack.pop()
        for bit in (0, 1):
            child = dct[node][bit + 1]
            if child == 0:
                continue
            if dct[child][1] == 0:
                codes[dct[child][2]] = (path << 1) | bit, depth + 1
            else:
                stack.append((child, (path << 1) | bit, depth + 1))
    return codes


def encode_records(records, codes):
    bits = bytearray()
    bitpos = 0
    positions = []
    for rec in records:
        positions.append(bitpos)
        for byte in rec:
            code, ln = codes[byte]
            for k in range(ln):
                b = (code >> (ln - 1 - k)) & 1
                if bitpos % 8 == 0:
                    bits.append(0)
                if b:
                    bits[-1] |= 1 << (bitpos % 8)
                bitpos += 1
    positions.append(bitpos)
    return bytes(bits), positions, bitpos


def main():
    cn = open(CN_FONT, "rb").read()
    info = parse_font(cn)
    raw = decode_stream(cn, info)
    bpg = info["bpg"]
    n = len(raw) // bpg
    recs = [bytearray(raw[i * bpg:(i + 1) * bpg]) for i in range(n)]
    print("decoded CN glyphs:", n)

    # JP ctbl unicode -> slot
    jpct = open(JP_CTBL, "rb").read()
    C_off, C_end = struct.unpack_from("<II", jpct, 0x10)
    jpC = list(struct.unpack_from("<%dH" % ((C_end - C_off) // 2), jpct, C_off))
    uni2jp = {}
    for i, u in enumerate(jpC):
        if u and u not in uni2jp:
            uni2jp[u] = i

    # cn char -> slot map
    import json
    slots = json.load(open(T + r"\repo_zh_patch\data\cn_char_slots.json", encoding="utf-8"))
    patched = 0
    for ch, cn_slot in slots.items():
        if not (0 <= cn_slot < n):
            continue
        u = ord(ch)
        jp_slot = uni2jp.get(u)
        if jp_slot is None:
            continue
        recs[jp_slot] = bytearray(recs[cn_slot])
        patched += 1
    print("label glyphs copied to JP slots:", patched)

    codes = make_encoder(info["dct"])
    print("huffman codes:", len(codes))
    bitstream, positions, total_bits = encode_records(recs, codes)
    print("bitstream bytes:", len(bitstream), "total bits:", total_bits)

    # assemble font
    out = bytearray()
    out += cn[:HDR_END]                       # header + unknown block (0x18..0x304)
    hs = info["hs"]; ds = info["ds"]; gps = info["gps"]
    gc = info["gc"]; bpg = info["bpg"]; us = info["us"]
    cb = len(bitstream)
    hdr = struct.pack("<4I", hs, ds, cb, total_bits)
    hdr += struct.pack("<HH", bpg, info["uu"])
    hdr += struct.pack("<III", gc, gps, us)
    out += hdr
    out += cn[info["dpp"]:info["dpp"] + ds]   # dictionary
    out += struct.pack("<%dI" % len(positions), *positions)
    out += bitstream
    open(OUT, "wb").write(bytes(out))
    print("wrote", OUT, len(out))

    # round-trip verify
    info2 = parse_font(bytes(out))
    raw2 = decode_stream(bytes(out), info2)
    recs2 = [bytes(raw2[i * bpg:(i + 1) * bpg]) for i in range(n)]
    ok = all(bytes(recs[i]) == recs2[i] for i in range(n))
    print("round-trip ok:", ok)


if __name__ == "__main__":
    main()
