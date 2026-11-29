#!/usr/bin/env python3
"""Build the 'official Chinese engine' experiment package:
   eboot.bin  = SELF built from the Asian (PCSH10109) C-version eboot ELF
   patch2.cpk = the 419 Asian-only c_* files + the 163 size-differing Asian files,
                stored at their ORIGINAL Asian paths, with the same per-file
                compression flags as the official Asian data.cpk.
The JP cartridge data.cpk supplies all remaining (identical) assets.
"""
import io, os, struct, subprocess, sys, shutil

T = r"C:\dev\tmp"
ASIA_CPK = T + r"\p5d_jp\asia_data_vita.cpk"
ASIA_ELF = r"C:\dev\nativ_lib\decrypted\PCSH10109\elf\eboot.bin.elf"
SELF_TEMPLATE = T + r"\nps\fagdec103\eboot.bin"
SELF_AUTH = T + r"\nps\fagdec103\self_auth.bin"
OUT_ELF = T + r"\nps\fagdec103\eboot_asia_c.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_asia_c.bin"
STAGE = T + r"\modcpk_build\patch2_asia"
OUT_CPK = T + r"\modcpk_build\patch2_asia.cpk"

sys.path.insert(0, T)
import patch_jp_messages2 as P


def toc(cpk):
    b = open(cpk, "rb").read()
    TOC = 0x810
    size, rows_rel, str_rel, _dr, _tn, ncols, rowlen, nrows = struct.unpack_from(">IIIIIHHI", b, TOC + 4)
    hbase = TOC + 8
    rows_off = hbase + rows_rel
    str_off = hbase + str_rel

    def s(off):
        e = b.find(b"\0", str_off + off)
        return b[str_off + off:e].decode("utf-8", "replace")
    m = {}
    for r in range(nrows):
        o = rows_off + r * rowlen
        d_off, n_off, fsz, esz, foff, ident = struct.unpack_from(">IIIIQI", b, o)
        dn = s(d_off)
        fn = s(n_off)
        if dn and not dn.endswith("/"):
            dn += "/"
        m[dn + fn] = (fsz, esz)
    return m


def main():
    lines = io.open(T + r"\cpk_diff.txt", encoding="utf-8").read().splitlines()
    sec = None
    groups = {}
    for l in lines:
        if l in ("only_asia", "only_jp", "sizediff"):
            sec = l
            groups[sec] = []
        elif l.strip() and sec:
            groups[sec].append(l.strip())
    want = groups["only_asia"] + groups["sizediff"]
    print("files to serve:", len(want))
    asia = toc(ASIA_CPK)
    shutil.rmtree(STAGE, ignore_errors=True)
    os.makedirs(STAGE, exist_ok=True)
    lst = T + r"\asia_c_files.txt"
    io.open(lst, "w", encoding="utf-8", newline="\n").write("\n".join(want) + "\n")
    extra_dir = T + r"\nps\asia_extra2"
    shutil.rmtree(extra_dir, ignore_errors=True)
    os.makedirs(extra_dir, exist_ok=True)
    r = subprocess.run([T + r"\cpk_extract.exe", "extract", ASIA_CPK, extra_dir, lst], capture_output=True)
    print("extract:", r.stdout.decode("utf-8", "replace").strip(), r.stderr.decode("utf-8", "replace").strip()[:200])
    # copy into stage
    n = 0
    for rel in want:
        src = os.path.join(extra_dir, *rel.split("/"))
        if not os.path.isfile(src):
            print("MISSING", rel)
            continue
        dst = os.path.join(STAGE, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        n += 1
    print("staged files:", n)

    # build patch2 asia cpk
    cpkmakec = T + r"\cpkmakec\cpkmakec.exe"

    def toc_flags(path, toc_off=0x810):
        b = open(path, "rb").read()
        size, rows_rel, str_rel, _dr, _tn, ncols, rowlen, nrows = struct.unpack_from(">IIIIIHHI", b, toc_off + 4)
        hbase = toc_off + 8
        rows_off = hbase + rows_rel
        str_off = hbase + str_rel

        def s(off):
            e = b.find(b"\0", str_off + off)
            return b[str_off + off:e].decode("utf-8", "replace")
        m = {}
        for r2 in range(nrows):
            o = rows_off + r2 * rowlen
            d_off, n_off, fsz, esz, foff, ident = struct.unpack_from(">IIIIQI", b, o)
            dn = s(d_off)
            fn = s(n_off)
            if dn and not dn.endswith("/"):
                dn += "/"
            m[dn + fn] = (fsz, esz)
        return m
    asia_flags = toc_flags(ASIA_CPK)
    rels = []
    for dp, dn, fn in os.walk(STAGE):
        for f in fn:
            rels.append(os.path.relpath(os.path.join(dp, f), STAGE).replace("\\", "/"))
    rels.sort()
    rows = []
    for i, relpath in enumerate(rels):
        mode = "Compress"
        if relpath in asia_flags:
            fsz, esz = asia_flags[relpath]
            if fsz == esz:
                mode = "Uncompress"
        if relpath.lower().endswith((".fnt", ".ctbl")):
            mode = "Uncompress"
        rows.append(f"{relpath},{relpath},{i},{mode}")
    csv = T + r"\modcpk_build\patch2_asia.csv"
    io.open(csv, "w", encoding="ascii", newline="\n").write("\n".join(rows) + "\n")
    r = subprocess.run([cpkmakec, csv, OUT_CPK, f"-dir={STAGE}", "-align=2048", "-mode=FILENAME"],
                       cwd=os.path.dirname(cpkmakec), capture_output=True)
    print("patch2_asia.cpk:", round(os.path.getsize(OUT_CPK) / 2 ** 20, 2), "MB rc", r.returncode)

    # build SELF from asia elf
    elf = open(ASIA_ELF, "rb").read()
    open(OUT_ELF, "wb").write(elf)  # keep the raw elf too
    base = open(SELF_TEMPLATE, "rb").read()
    out = P.build_self(base, elf)
    open(OUT_SELF, "wb").write(out)
    print("asia SELF:", len(out), "bytes")


if __name__ == "__main__":
    main()
