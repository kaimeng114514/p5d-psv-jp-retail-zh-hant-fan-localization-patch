#!/usr/bin/env python3
"""FINAL display-code approach (no font modification):
   - patch2 keeps the ORIGINAL Chinese font + ORIGINAL JP font.ctbl, so Chinese *data* text
     (story/menus coming from data files) stays exactly as the official Asia version.
   - every dynamic string we translate (UTF-8 and CP932 tables in eboot) is re-encoded with
     "display codes": for a desired character c, find a CN font slot s whose glyph is c, then
     use q = JP_CTBL_C[s]; the engine maps q -> JP index s -> and draws the glyph stored at s
     of the loaded (original) Chinese font = c.
Outputs eboot_dc.elf + patch2 with original font.
"""
import io, json, os, struct, sys

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_ORIG = T + r"\nps\fagdec103\eboot103.elf"
ELF_DFIX = T + r"\nps\fagdec103\eboot_dfix.elf"

sys.path.insert(0, T)
import patch_jp_messages2 as P


def load_ctbl():
    b = open(JP_CTBL, "rb").read()
    C_off, C_end = struct.unpack_from("<II", b, 0x10)
    C = list(struct.unpack_from("<%dH" % ((C_end - C_off) // 2), b, C_off))
    uni2idx = {}
    for i, u in enumerate(C):
        if u and u not in uni2idx:
            uni2idx[u] = i
    return C, uni2idx


def build_inv(C, uni2idx):
    slot_char = {}
    path = T + r"\slot_ocr2.tsv"
    if not os.path.isfile(path):
        path = T + r"\slot_ocr.tsv"
    rows = [l.split("\t") for l in io.open(path, encoding="utf-8").read().splitlines()]
    best = {}
    for s, t, c in rows:
        s = int(s)
        if len(t) != 1:
            continue
        q = C[s] if s < len(C) else 0
        if not q or uni2idx.get(q) != s:
            continue
        qc = chr(q)
        sc = float(c)
        if t not in best or sc > best[t][1]:
            best[t] = (qc, sc)
    return {k: v[0] for k, v in best.items()}


def encode(display_text, inv):
    """encode a display string into input characters"""
    out = []
    miss = []
    for ch in display_text:
        if ch in inv:
            out.append(inv[ch])
        else:
            out.append(ch)
            miss.append(ch)
    return "".join(out), miss


def main():
    C, uni2idx = load_ctbl()
    inv = build_inv(C, uni2idx)
    print("display-code entries:", len(inv))

    # ---- collect all translations ----
    entries = []  # (offset, kind, display_text)
    # cp932 message table (text starts at off+6)
    for line in io.open(T + r"\eboot_sjis_trans.tsv", encoding="utf-8").read().splitlines():
        p = line.split("\t")
        if len(p) < 3:
            continue
        entries.append((int(p[0], 16), "cp932", p[2].replace("|", "\n")))
    # TRANS (cp932 strings found by search)
    for jp, cn in P.TRANS:
        entries.append((None, "cp932_search", cn))
    # UTF-8 labels
    for jp, cn in P.TRANS_UTF8:
        entries.append((None, "utf8_search", cn))
    # batches
    for f in ("utf8_batch1.tsv", "utf8_batch2.tsv", "utf8_batch3.tsv"):
        for line in io.open(T + "\\" + f, encoding="utf-8").read().splitlines():
            p = line.split("\t")
            if len(p) >= 3:
                entries.append((int(p[0], 16), "utf8", p[2]))
    # batch4 item names (already encoded with display codes!) — read the encoded column
    for line in io.open(T + r"\items_translated.tsv", encoding="utf-8").read().splitlines():
        p = line.split("\t")
        if len(p) >= 4:
            entries.append((int(p[0], 16), "utf8_preencoded", p[3]))

    # ---- apply to elf ----
    elf = bytearray(open(ELF_DFIX, "rb").read())
    orig = open(ELF_ORIG, "rb").read()
    stats = {"ok": 0, "skip": 0}
    miss_all = set()
    for off, kind, text in entries:
        enc, miss = encode(text, inv)
        miss_all.update(miss)
        if kind == "cp932":
            cb = enc.encode("cp932", errors="replace")
            span = orig.find(b"\0", off + 6) - (off + 6)
            pos = off + 6
        elif kind == "utf8":
            cb = enc.encode("utf-8")
            z = orig.find(b"\0", off)
            span = z - off
            pos = off
        elif kind == "utf8_preencoded":
            cb = text.encode("utf-8")
            z = orig.find(b"\0", off)
            span = z - off
            pos = off
        elif kind == "utf8_search":
            jp = [a for a, b in P.TRANS_UTF8 if b == text][0]
            need = jp.encode("utf-8")
            pos = orig.find(need)
            if pos < 0:
                stats["skip"] += 1
                continue
            span = len(need)
            cb = enc.encode("utf-8")
        elif kind == "cp932_search":
            jp = [a for a, b in P.TRANS if b == text][0]
            need = jp.encode("cp932")
            pos = orig.find(need)
            if pos < 0:
                stats["skip"] += 1
                continue
            span = len(need)
            cb = enc.encode("cp932", errors="replace")
        else:
            continue
        if len(cb) <= span:
            elf[pos:pos + span] = cb + b"\0" * (span - len(cb))
            stats["ok"] += 1
        else:
            stats["skip"] += 1
    print("applied:", stats, "chars without display code:", "".join(sorted(miss_all)))
    open(T + r"\nps\fagdec103\eboot_dc.elf", "wb").write(bytes(elf))

    # ---- build SELF ----
    out = P.build_self(open(T + r"\nps\fagdec103\eboot.bin", "rb").read(), bytes(elf))
    open(T + r"\nps\fagdec103\eboot_dc.bin", "wb").write(out)
    print("wrote eboot_dc.bin", len(out))

    # ---- patch2 with ORIGINAL CN font ----
    build_patch2_original_font()


def build_patch2_original_font():
    import shutil, subprocess
    cpkmakec = T + r"\cpkmakec\cpkmakec.exe"

    def toc_flags(path, toc=0x810):
        b = open(path, "rb").read()
        size, rows_rel, str_rel, _dr, _tn, ncols, rowlen, nrows = struct.unpack_from(">IIIIIHHI", b, toc + 4)
        hbase = toc + 8; rows_off = hbase + rows_rel; str_off = hbase + str_rel

        def s(off):
            e = b.find(b"\0", str_off + off)
            return b[str_off + off:e].decode("utf-8", "replace")
        m = {}
        for r in range(nrows):
            o = rows_off + r * rowlen
            d_off, n_off, fsz, esz, foff, ident = struct.unpack_from(">IIIIQI", b, o)
            dn = s(d_off); fn = s(n_off)
            if dn and not dn.endswith("/"):
                dn += "/"
            m[dn + fn] = (fsz, esz)
        return m

    data = toc_flags(T + r"\p5d_jp\jp_data.cpk")
    p2 = toc_flags(T + r"\nps\extract103_dec\data\patch2.cpk")
    stage = T + r"\modcpk_build\patch2_dc"
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(T + r"\modcpk_build\patch2_stage", stage)
    mod = T + r"\modcpk_build\mod"
    for dp, dn, fn in os.walk(mod):
        for f in fn:
            src = os.path.join(dp, f)
            rel = os.path.relpath(src, mod).replace("\\", "/")
            dst = os.path.join(stage, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
    # original CN font + original ctbl are already what mod contains, but ensure:
    shutil.copyfile(T + r"\modcpk_build\mod\app_system\font\font_p5.fnt",
                    os.path.join(stage, "app_system", "font", "font_p5.fnt"))
    shutil.copyfile(JP_CTBL, os.path.join(stage, "app_system", "font", "font.ctbl"))
    rels = []
    for dp, dn, fn in os.walk(stage):
        for f in fn:
            rels.append(os.path.relpath(os.path.join(dp, f), stage).replace("\\", "/"))
    rels.sort()
    lines = []
    for i, r in enumerate(rels):
        mode = "Compress"
        if r in data:
            fsz, esz = data[r]
            if fsz == esz:
                mode = "Uncompress"
        elif r in p2:
            fsz, esz = p2[r]
            if fsz == esz:
                mode = "Uncompress"
        elif r.lower().endswith((".fnt", ".ctbl")):
            mode = "Uncompress"
        lines.append(f"{r},{r},{i},{mode}")
    csv = T + r"\modcpk_build\patch2_dc.csv"
    io.open(csv, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")
    out = T + r"\modcpk_build\patch2_dc.cpk"
    r = subprocess.run([cpkmakec, csv, out, f"-dir={stage}", "-align=2048", "-mode=FILENAME"],
                       cwd=os.path.dirname(cpkmakec), capture_output=True)
    print("patch2_dc entries", len(rels), "exit", r.returncode, "MB", round(os.path.getsize(out) / 2 ** 20, 2))


if __name__ == "__main__":
    main()
