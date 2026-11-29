#!/usr/bin/env python3
"""Combined FNT0 font builder v2:
  base = Chinese font glyphs (so CN slot-coded data text is correct)
  for dynamic text characters (JIS/JP ctbl mappable):
    - copy the *JP font* glyph into the JP ctbl slot -> dynamic (SJIS/UTF-8) text renders correctly
    - for translated label characters also ensure CN glyph available via CN slots (base already has it)
Uses the CN font dictionary for Huffman coding (encoder implemented in build_combined_font.py).
"""
import io, json, struct, sys

T = r"C:\dev\tmp"
sys.path.insert(0, T)

CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
JP_FONT = T + r"\nps\jp_font_ex\app_system\font\font_p5.fnt"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
OUT = T + r"\modcpk_build\font_p5_combined2.fnt"
HDR_END = 0x304

# reuse codec from build_combined_font.py
src = io.open(T + r"\build_combined_font.py", encoding="utf-8").read()
ns = {}
exec(src.split("def main(")[0], ns)
parse_font = ns["parse_font"]
decode_stream = ns["decode_stream"]
make_encoder = ns["make_encoder"]
encode_records = ns["encode_records"]


def load_glyphs(path):
    b = open(path, "rb").read()
    info = parse_font(b)
    raw = decode_stream(b, info)
    bpg = info["bpg"]
    n = len(raw) // bpg
    return info, b, [bytearray(raw[i * bpg:(i + 1) * bpg]) for i in range(n)]


def main():
    cn_info, cn_bytes, cn_recs = load_glyphs(CN_FONT)
    jp_info, _, jp_recs = load_glyphs(JP_FONT)
    print("CN glyphs", len(cn_recs), "JP glyphs", len(jp_recs))

    # jp ctbl unicode->slot
    jpct = open(JP_CTBL, "rb").read()
    C_off, C_end = struct.unpack_from("<II", jpct, 0x10)
    jpC = list(struct.unpack_from("<%dH" % ((C_end - C_off) // 2), jpct, C_off))
    uni2jp = {}
    for i, u in enumerate(jpC):
        if u and u not in uni2jp:
            uni2jp[u] = i
    print("jp ctbl chars:", len(uni2jp))

    recs = [bytearray(r) for r in cn_recs]

    # 1) SJIS translations: all chars are cp932 encodable -> JIS -> JP font has glyph
    trans = io.open(T + r"\eboot_sjis_trans.tsv", encoding="utf-8").read().splitlines()
    dyn_chars = set()
    for line in trans:
        parts = line.split("\t")
        if len(parts) >= 3:
            dyn_chars.update(parts[2])
    # 2) UTF-8 labels from patch_jp_messages
    import patch_jp_messages2 as P
    for jp, cn in P.TRANS_UTF8:
        dyn_chars.update(cn)
    dyn_chars.discard("\n")
    copied_jp = 0
    missing = []
    for ch in sorted(dyn_chars):
        u = ord(ch)
        js = uni2jp.get(u)
        if js is None:
            missing.append(ch)
            continue
        if js < len(recs) and js < len(jp_recs):
            recs[js] = bytearray(jp_recs[js])
            copied_jp += 1
    print("dynamic chars:", len(dyn_chars), "copied JP glyphs:", copied_jp, "unmapped:", "".join(missing))

    # 3) also keep CN-slot glyphs for CN data text: base already CN
    codes = make_encoder(cn_info["dct"])
    bitstream, positions, total_bits = encode_records(recs, codes)
    out = bytearray()
    out += cn_bytes[:HDR_END]
    hs, ds, gps = cn_info["hs"], cn_info["ds"], cn_info["gps"]
    gc, bpg, us = cn_info["gc"], cn_info["bpg"], cn_info["us"]
    cb = len(bitstream)
    out += struct.pack("<4I", hs, ds, cb, total_bits)
    out += struct.pack("<HH", bpg, cn_info["uu"])
    out += struct.pack("<III", gc, gps, us)
    out += cn_bytes[cn_info["dpp"]:cn_info["dpp"] + ds]
    out += struct.pack("<%dI" % len(positions), *positions)
    out += bitstream
    open(OUT, "wb").write(bytes(out))
    print("wrote", OUT, len(out))

    # round-trip verify
    info2 = parse_font(bytes(out))
    raw2 = decode_stream(bytes(out), info2)
    recs2 = [bytes(raw2[i * bpg:(i + 1) * bpg]) for i in range(len(recs))]
    ok = all(bytes(recs[i]) == recs2[i] for i in range(len(recs)))
    print("round-trip ok:", ok)


if __name__ == "__main__":
    main()
