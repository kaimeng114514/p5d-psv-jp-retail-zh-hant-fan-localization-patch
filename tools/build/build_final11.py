#!/usr/bin/env python3
"""Final v12: prefer the official Traditional-Chinese font.

Stage 1: characters found in the OCR-verified CN-font map -> direct display code (official CN
         glyph, no font change at all).
Stage 2: remaining characters -> copy a glyph into a blank unused CN-font slot:
           * JIS characters: the Japanese font glyph of the same character (identity guaranteed)
           * non-JIS Traditional forms: the Chinese-font slot that best matches a rendered
             reference (verified by feature distance; rare fallback).
Stage 3: leftover strings keep their display-fixed Japanese original.
"""
import io, json, os, shutil, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_ORIG = T + r"\nps\fagdec103\eboot103.elf"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
JP_FONT = T + r"\cmp_jp\app_system\font\font_p5.fnt"
OUT_ELF = T + r"\nps\fagdec103\eboot_final7.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_final7.bin"
OUT_FONT = T + r"\modcpk_build\font_p5_final7.fnt"

sys.path.insert(0, T)
import patch_jp_messages2 as P
import importlib.util
spec = importlib.util.spec_from_file_location("bh", T + r"\build_hybrid2.py")
bh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bh)
CONV = dict(bh.CONV)
CONV.update({"竜": "龍", "悪": "惡", "説": "說", "実": "實", "読": "讀", "売": "賣", "帰": "歸",
             "雑": "雜", "発": "發", "変": "變", "戦": "戰", "戯": "戲", "囲": "圍", "図": "圖"})
VARIANT = {"真": "眞", "說": "說", "溫": "溫", "為": "為", "毎": "毎", "者": "者"}
REV_CONV = {}
for k, v in CONV.items():
    if v not in REV_CONV:
        REV_CONV[v] = k


def main():
    ns = {}
    exec(io.open(T + r"\build_cn_ctbl2.py", encoding="utf-8").read().split("def main(")[0], ns)
    load_fnt = ns["load_fnt"]
    fns = {}
    exec(io.open(T + r"\build_combined_font.py", encoding="utf-8").read().split("def main(")[0], fns)
    parse_font = fns["parse_font"]; decode_stream = fns["decode_stream"]
    make_encoder = fns["make_encoder"]; encode_records = fns["encode_records"]

    ct = open(JP_CTBL, "rb").read()
    C_off, C_end = struct.unpack_from("<II", ct, 0x10)
    C = list(struct.unpack_from("<%dH" % ((C_end - C_off) // 2), ct, C_off))
    uni2idx = {}
    for i, u in enumerate(C):
        if u and u not in uni2idx:
            uni2idx[u] = i

    cn = load_fnt(CN_FONT); jp = load_fnt(JP_FONT)
    cnm = cn > 128; jpm = jp > 128
    fill = cnm.reshape(len(cnm), -1).mean(axis=1)

    def feat(m):
        m = m.astype(np.float32)
        blocks = m.reshape(8, 4, 8, 4).mean(axis=(1, 3))
        return np.concatenate([blocks.ravel(), m.mean(axis=1).reshape(8, 4).mean(axis=1),
                               m.mean(axis=0).reshape(8, 4).mean(axis=1)])

    fc = np.stack([feat(cnm[i]) for i in range(len(cnm))])
    fj = np.stack([feat(jpm[i]) for i in range(len(jpm))])

    # OCR-verified map (official CN glyph slots)
    ocr_map = json.load(io.open(T + r"\ocr_slot_map6.json", encoding="utf-8"))
    inv = {}
    used = set()
    for ch, (s, conf) in ocr_map.items():
        s = int(s)
        if s < len(C) and C[s] and uni2idx.get(C[s]) == s:
            inv[ch] = chr(C[s])
            used.add(s)

    # translation entries
    entries = bh.collect_entries()
    texts = []
    for e in entries:
        t = e[2]
        # '|' in the translation tables marks an explicit line break
        t = t.replace("|", "\n")
        for k, v in VARIANT.items():
            if len(k) > 1:
                t = t.replace(k, v)
        texts.append(t)
    needed = set()
    for t in texts:
        for ch0 in t:
            ch = CONV.get(ch0, ch0)
            ch = VARIANT.get(ch, ch)
            if bh.is_cjk(ch):
                needed.add(ch)
    print("needed:", len(needed), "ocr-mapped:", len([c for c in needed if c in inv]))

    # spare slots: blank glyphs, unused, CJK codepoint, reachable
    spare_pool = [s for s in range(len(C))
                  if s < len(cnm) and C[s] and uni2idx.get(C[s]) == s and s not in used
                  and fill[s] < 0.02 and 0x3400 <= C[s] <= 0x9FFF]
    print("spare pool:", len(spare_pool))
    it = iter(spare_pool)
    cn_raw = decode_stream(cnb := open(CN_FONT, "rb").read(), parse_font(cnb))
    bpg = parse_font(cnb)["bpg"]
    recs = [bytearray(cn_raw[i * bpg:(i + 1) * bpg]) for i in range(len(cn_raw) // bpg)]
    assigned = {}
    unresolved = []

    # --- external glyphs: characters that the official CN font does not contain (or contains
    # --- with a very different style) are rendered from a Windows Traditional Chinese font and
    # --- written into a spare slot ourselves.  This fixes costume names like 獵/繃/緞/衩.
    try:
        EXTERNAL_CHARS = json.load(io.open(T + r"\ext_glyphs.json", encoding="utf-8"))
    except Exception:
        EXTERNAL_CHARS = ["獵", "繃", "緞", "衩"]
    ext_font = ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc", 34, index=0)

    def render_external(ch):
        img = Image.new("L", (40, 40), 0)
        ImageDraw.Draw(img).text((2, -2), ch, font=ext_font, fill=255)
        arr = np.asarray(img) > 128
        ys, xs = np.where(arr)
        if len(xs) == 0:
            return np.zeros((32, 32), np.uint8)
        box = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        h, w = box.shape
        # match official CN font metrics: ink ~26x26 inside 32px cell, ymin~1 => centre y~14
        sc = min(26.0 / w, 26.0 / h)
        nw, nh = max(1, int(round(w * sc))), max(1, int(round(h * sc)))
        out = Image.new("L", (32, 32), 0)
        out.paste(Image.fromarray((box * 255).astype(np.uint8)).resize((nw, nh)),
                  (16 - nw // 2, 14 - nh // 2))
        return (np.asarray(out) > 128).astype(np.uint8) * 255

    # header of a real full-width CJK glyph; blank spare slots carry a zero-width header
    # which makes the renderer drop the glyph, so copy a real header for drawn glyphs
    EXT_HDR = bytes(recs[1066][:6]) if len(recs) > 1066 else bytes.fromhex("03011a190002")

    for ch in EXTERNAL_CHARS:
        try:
            p = next(it)
        except StopIteration:
            break
        bitmap = render_external(ch)
        recs[p] = bytearray(EXT_HDR) + bytearray(bitmap.tobytes())
        inv[ch] = chr(C[p])
        used.add(p)

    for ch0 in sorted(needed):
        ch = ch0
        if ch in inv:
            continue
        try:
            p = next(it)
        except StopIteration:
            unresolved.append(ch); continue
        jidx = uni2idx.get(ord(ch))
        if jidx is not None and jidx < len(jpm):
            recs[p] = bytearray(recs[jidx]) if False else recs[p]
            # donor must come from JP font records, re-encode separately
            assigned[ch] = (p, ("jp", jidx)); inv[ch] = chr(C[p]); used.add(p)
        else:
            if jidx is None:
                rv = REV_CONV.get(ch)
                rj = uni2idx.get(ord(rv)) if rv else None
                if rj is not None and rj < len(jpm):
                    recs[p] = recs[p]
                    assigned[ch] = (p, ("jp", rj)); inv[ch] = chr(C[p]); used.add(p)
                    continue
            d = np.abs(fc - fj[jidx]).sum(axis=1) if jidx is not None else None
            if jidx is None:
                # non-JIS: render-based best CN slot via features (best effort)
                lab = ImageFont.truetype(r"C:\Windows\Fonts\msjhbd.ttc", 40, index=0)
                img = Image.new("L", (32, 32), 0)
                ImageDraw.Draw(img).text((0, -2), ch, font=lab, fill=255)
                fm = feat(np.asarray(img) > 128)
                d = np.abs(fc - fm).sum(axis=1)
            k = int(d.argmin())
            assigned[ch] = (p, ("cn", k)); inv[ch] = chr(C[p]); used.add(p)
    print("stage2:", len(assigned), "unresolved:", "".join(unresolved))
    json.dump({"inv": inv, "assigned": {k: list(v) for k, v in assigned.items()}},
              io.open(T + r"\final7_map.json", "w", encoding="utf-8"), ensure_ascii=False)

    PUNCT = set("。、，．！？…‥「」『』（）【】〈〉《》：；～ー♪")
    FORCE_MAP = set("・")

    def encode(text):
        out = []; miss = []
        for ch0 in text:
            ch = CONV.get(ch0, ch0)
            ch = VARIANT.get(ch, ch)
            if ch in PUNCT:
                out.append(ch)
                continue
            if ch in FORCE_MAP and ch in inv:
                out.append(inv[ch])
                continue
            if bh.is_cjk(ch):
                if ch in inv:
                    out.append(inv[ch])
                else:
                    out.append(ch); miss.append(ch)
            else:
                out.append(ch)
        return "".join(out), "".join(sorted(set(miss)))

    orig = open(ELF_ORIG, "rb").read()
    elf = bytearray(orig)
    applied = skipped = 0
    skipped_chars = set()
    for (off, kind, text, jp), convtext in zip(entries, texts):
        enc, miss = encode(convtext)
        if miss:
            skipped += 1; skipped_chars.update(miss); continue
        if kind == "cp932":
            cb = enc.encode("cp932", errors="replace"); pos = off + 6; span = orig.find(b"\0", pos) - pos
        elif kind == "utf8":
            cb = enc.encode("utf-8"); pos = off; span = orig.find(b"\0", pos) - pos
        elif kind == "utf8_direct":
            cb = text.encode("utf-8"); pos = off; span = orig.find(b"\0", pos) - pos
        elif kind in ("utf8_search", "cp932_search"):
            need = jp.encode("utf-8") if kind == "utf8_search" else jp.encode("cp932")
            cb = enc.encode("utf-8") if kind == "utf8_search" else enc.encode("cp932", errors="replace")
            span = len(need)
            starts = []
            i = 0
            while True:
                i = orig.find(need, i)
                if i < 0:
                    break
                starts.append(i); i += 1
            if not starts:
                skipped += 1
                continue
            if len(cb) <= span:
                for pos in starts:
                    elf[pos:pos + span] = cb + b"\0" * (span - len(cb))
                applied += 1
            else:
                skipped += 1
            continue
        else:
            continue
        if len(cb) <= span:
            elf[pos:pos + span] = cb + b"\0" * (span - len(cb)); applied += 1
        else:
            skipped += 1
    # 手动条目：译文比原串长，但原槽位后面还有空余字节（下一个字符串起点之前的 NUL 填充）
    for moff, mtext in ((0x2F3254, "長鼻子服裝"),):
        menc, mmiss = encode(mtext)
        if mmiss:
            continue
        mcb = menc.encode("utf-8")
        if len(mcb) > 0 and orig[moff + len(mcb)] == 0:
            elf[moff:moff + len(mcb)] = mcb
            elf[moff + len(mcb)] = 0
            applied += 1
    print("applied", applied, "skipped", skipped, "skipped chars:", "".join(sorted(skipped_chars)))
    open(OUT_ELF, "wb").write(bytes(elf))
    out = P.build_self(open(T + r"\nps\fagdec103\eboot.bin", "rb").read(), bytes(elf))
    open(OUT_SELF, "wb").write(out)
    print("wrote", OUT_SELF, len(out))

    # font: CN font records + donor copies
    jp_raw = decode_stream(open(JP_FONT, "rb").read(), parse_font(open(JP_FONT, "rb").read()))
    jp_bpg = parse_font(open(JP_FONT, "rb").read())["bpg"]
    jp_recs = [bytearray(jp_raw[i * jp_bpg:(i + 1) * jp_bpg]) for i in range(len(jp_raw) // jp_bpg)]
    for ch, (p, (kindx, src)) in assigned.items():
        if kindx == "jp":
            recs[p] = bytearray(jp_recs[src])
        else:
            recs[p] = bytearray(recs[src])

    # ---- punctuation vertical/left placement: shift official CN punctuation glyphs to the
    # ---- bottom-left position used by the Japanese font (official CN font has them centred).
    import numpy as _np
    info_cn = parse_font(cnb)
    W = 32; H = 32; BSIZE = W * H

    def bbox_center(rec):
        bm = _np.frombuffer(rec[6:6 + BSIZE], dtype=_np.uint8).reshape(H, W)
        m = bm > 128
        ys, xs = _np.where(m)
        if len(xs) == 0:
            return None
        return ((xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0)

    def shift_rec(rec, dx, dy):
        bm = _np.frombuffer(rec[6:6 + BSIZE], dtype=_np.uint8).reshape(H, W).copy()
        out = _np.zeros_like(bm)
        ys0 = max(0, dy); ys1 = min(H, H + dy)
        xs0 = max(0, dx); xs1 = min(W, W + dx)
        out[ys0:ys1, xs0:xs1] = bm[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
        nr = bytearray(rec)
        nr[6:6 + BSIZE] = out.tobytes()
        return nr

    # Shift the CJK punctuation glyphs at the slots the ENGINE actually maps them to
    # (slot = index of the character in font.ctbl).  The official CN font draws 。，、． in the
    # upper half of the cell; the Japanese font draws them at the bottom-left.  We align each
    # glyph to the Japanese-font position of the same character.
    moved = 0
    for ch in ("。", "，", "、", "．"):
        j = uni2idx.get(ord(ch))
        if j is None or j >= len(recs) or j >= len(jp_recs):
            continue
        ctr_cn = bbox_center(recs[j])
        ctr_jp = bbox_center(jp_recs[j])
        if ctr_cn is None or ctr_jp is None:
            continue
        dx = int(round(ctr_jp[0] - ctr_cn[0]))
        dy = int(round(ctr_jp[1] - ctr_cn[1]))
        if dy or dx:
            recs[j] = shift_rec(recs[j], dx, dy)
            moved += 1
            print("punct shifted", ch, "slot", j, "delta", (dx, dy))
    print("punctuation glyphs shifted:", moved)

    codes = make_encoder(parse_font(cnb)["dct"])
    bits, positions, total = encode_records(recs, codes)
    info = parse_font(cnb)
    outb = bytearray(); outb += cnb[:0x304]
    outb += struct.pack("<4I", info["hs"], info["ds"], len(bits), total)
    outb += struct.pack("<HH", info["bpg"], info["uu"])
    outb += struct.pack("<III", info["gc"], info["gps"], info["us"])
    outb += cnb[info["dpp"]:info["dpp"] + info["ds"]]
    outb += struct.pack("<%dI" % len(positions), *positions)
    outb += bits
    open(OUT_FONT, "wb").write(bytes(outb))
    print("wrote font", len(outb), "donor copies", len(assigned))
    build_patch2()


def build_patch2():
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
    stage = T + r"\modcpk_build\patch2_final7"
    shutil.rmtree(stage, ignore_errors=True)
    shutil.copytree(T + r"\modcpk_build\patch2_stage", stage)
    mod = T + r"\modcpk_build\mod"
    for dp, dn, fn in os.walk(mod):
        for f in fn:
            srcp = os.path.join(dp, f)
            rel = os.path.relpath(srcp, mod).replace("\\", "/")
            dst = os.path.join(stage, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(srcp, dst)
    shutil.copyfile(OUT_FONT, os.path.join(stage, "app_system", "font", "font_p5.fnt"))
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
    csv = T + r"\modcpk_build\patch2_final7.csv"
    io.open(csv, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")
    out = T + r"\modcpk_build\patch2_final7.cpk"
    r = subprocess.run([cpkmakec, csv, out, f"-dir={stage}", "-align=2048", "-mode=FILENAME"],
                       cwd=os.path.dirname(cpkmakec), capture_output=True)
    print("patch2_final7 entries", len(rels), "exit", r.returncode, "MB", round(os.path.getsize(out) / 2 ** 20, 2))


if __name__ == "__main__":
    main()
