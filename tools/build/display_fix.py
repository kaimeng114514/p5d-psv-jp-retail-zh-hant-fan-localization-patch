#!/usr/bin/env python3
"""Display-fix pass: rewrite remaining UNTRANSLATED dynamic (UTF-8) strings so that every
character renders with the correct glyph under the Japanese ctbl mapping.

How: the engine maps a Unicode char -> JP ctbl index -> the glyph stored in the CN font at that
index.  For a character c whose glyph at jp_index(c) is wrong, we find a slot s whose CN glyph
looks like c (OCR table), then substitute c by q = JP_CTBL_C[s] (the character whose JP index is
s).  The engine then draws the correct-looking glyph.

Rewrites are only applied where the new UTF-8 encoding fits the original byte span.
"""
import io, json, os, struct, sys

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_IN = T + r"\nps\fagdec103\eboot103.elf"


def main():
    jpct = open(JP_CTBL, "rb").read()
    C_off, C_end = struct.unpack_from("<II", jpct, 0x10)
    C = list(struct.unpack_from("<%dH" % ((C_end - C_off) // 2), jpct, C_off))
    uni2idx = {}
    for i, u in enumerate(C):
        if u and u not in uni2idx:
            uni2idx[u] = i

    # OCR slot -> char
    ocr_path = T + r"\slot_ocr2.tsv"
    if not os.path.isfile(ocr_path):
        ocr_path = T + r"\slot_ocr.tsv"
    slot_char = {}
    dup = {}
    for line in io.open(ocr_path, encoding="utf-8").read().splitlines():
        s, t, c = line.split("\t")
        if len(t) == 1:
            slot_char[int(s)] = t
    # char -> best code char q (display char c can be produced by input q)
    cand = {}
    for s, t in slot_char.items():
        q = C[s] if s < len(C) else 0
        if not q or q > 0xFFFF:
            continue
        qc = chr(q)
        try:
            qb = qc.encode("utf-8")
        except Exception:
            continue
        if len(qb) > 3:
            continue
        # the engine maps unicode -> FIRST index in the JP ctbl array
        if uni2idx.get(q) != s:
            continue
        cand.setdefault(t, []).append((s, qc))
    print("display-code candidates for", len(cand), "chars")

    # Targeted untranslated strings: UI ranges (from utf8_cands)
    items = []
    for line in io.open(T + r"\utf8_cands.tsv", encoding="utf-8").read().splitlines():
        p = line.split("\t")
        if len(p) < 3:
            continue
        off = int(p[0], 16)
        if not (0x2EE000 <= off < 0x306000):
            continue
        items.append((off, p[2]))
    # exclude already translated offsets
    done = set()
    for f in ("utf8_batch1.tsv", "utf8_batch2.tsv", "utf8_batch3.tsv"):
        for line in io.open(T + "\\" + f, encoding="utf-8").read().splitlines():
            p = line.split("\t")
            if len(p) >= 3:
                done.add(int(p[0], 16))
    items = [(o, t) for o, t in items if o not in done]
    print("untranslated strings to display-fix:", len(items))

    elf = open(ELF_IN, "rb").read()
    out = bytearray(elf)
    changed = 0
    skipped = 0
    report = []
    for off, text in items:
        z = elf.find(b"\0", off)
        span = z - off
        cur = elf[off:z]
        try:
            s = cur.decode("utf-8")
        except Exception:
            continue
        if s != text:
            # trust the actual bytes
            text = s
        new = []
        ok = True
        used_sub = 0
        for ch in text:
            u = ord(ch)
            idx = uni2idx.get(u)
            # already displays correctly?
            if idx is not None and slot_char.get(idx) == ch:
                new.append(ch)
                continue
            if ch in cand:
                new.append(cand[ch][0][1])
                used_sub += 1
                continue
            new.append(ch)
        ns = "".join(new)
        nb = ns.encode("utf-8")
        if len(nb) <= span and used_sub and ns != text:
            out[off:off + span] = nb + b"\0" * (span - len(nb))
            changed += 1
            report.append((off, text, ns, used_sub))
        else:
            skipped += 1
    print("changed", changed, "skipped", skipped)
    open(T + r"\nps\fagdec103\eboot_dfix.elf", "wb").write(bytes(out))
    io.open(T + r"\display_fix_report.tsv", "w", encoding="utf-8", newline="\n").write(
        "\n".join(f"{o:#x}\t{t}\t{n}\t{u}" for o, t, n, u in report) + "\n")
    print("wrote eboot_dfix.elf + display_fix_report.tsv")


if __name__ == "__main__":
    main()
