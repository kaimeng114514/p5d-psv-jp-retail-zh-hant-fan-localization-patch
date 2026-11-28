#!/usr/bin/env python3
"""build_cpk_final.py: take the working Chinese data.cpk (cn3) and replace its font.ctbl
with the rebuilt Chinese mapping table.
"""
import io
import os
import struct
import sys

T = r"C:\dev\tmp"
SRC = T + r"\p5d_jp\jp_data_cn3.cpk"
CTBL = T + r"\font_cn_final.ctbl"
OUT = T + r"\p5d_jp\jp_data_cn5.cpk"
REPLACE = "app_system/font/font.ctbl"


def main():
    b = bytearray(open(SRC, "rb").read())
    TOC = 0x810
    size, rows_rel, str_rel, _dr, _tn, ncols, rowlen, nrows = struct.unpack_from(">IIIIIHHI", b, TOC + 4)
    hbase = TOC + 8
    rows_off = hbase + rows_rel
    str_off = hbase + str_rel

    def s_at(off):
        e = b.find(b"\0", str_off + off)
        return bytes(b[str_off + off:e])

    target = None
    for r in range(nrows):
        o = rows_off + r * rowlen
        d_off, n_off, fs, es, foff, ident = struct.unpack_from(">IIIIQI", b, o)
        d = s_at(d_off)
        n = s_at(n_off)
        p = (d + n if not d or d.endswith(b"/") else d + b"/" + n).decode("utf-8", "replace")
        if p == REPLACE:
            target = (o, d_off, n_off, fs, es, foff, ident)
            break
    if target is None:
        raise SystemExit("font.ctbl row not found")

    data = open(CTBL, "rb").read()
    pos = (len(b) + 0x7FF) & ~0x7FF
    out = bytearray(b)
    out += b"\0" * (pos - len(out))
    o, d_off, n_off, _fs, _es, _foff, ident = target
    struct.pack_into(">IIIIQI", out, o, d_off, n_off, len(data), len(data), pos - 0x800, ident)
    out += data
    open(OUT, "wb").write(out)
    print(f"wrote {OUT} ({len(out)} bytes), ctbl {len(data)} bytes at {pos:#x}")


if __name__ == "__main__":
    main()
