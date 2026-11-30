#!/usr/bin/env python3
"""Hybrid final v2: zero-collision design.

For characters that have no OCR-display-code, we allocate a *free* font slot p
(unique: uni2idx[C[p]] == p, not already used by any display code, preferably a slot whose
glyph OCR was empty i.e. likely unused by the game data), copy the character's Chinese glyph
into that slot, and use q = C[p] as its display code.  Then every translated string is fully
display-coded and the original Chinese font/data stay consistent except for those spare slots.
"""
import io, json, os, shutil, struct, subprocess, sys

T = r"C:\dev\tmp"
JP_CTBL = T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl"
ELF_ORIG = T + r"\nps\fagdec103\eboot103.elf"
ELF_DFIX = T + r"\nps\fagdec103\eboot_dfix.elf"
CN_FONT = T + r"\modcpk_build\mod\app_system\font\font_p5.fnt"
OUT_ELF = T + r"\nps\fagdec103\eboot_hybrid2.elf"
OUT_SELF = T + r"\nps\fagdec103\eboot_hybrid2.bin"
OUT_FONT = T + r"\modcpk_build\font_p5_hybrid2.fnt"

sys.path.insert(0, T)
import patch_jp_messages2 as P

CONV = {
    "会": "會", "伝": "傳", "価": "價", "写": "寫", "処": "處", "単": "單", "囲": "圍",
    "増": "增", "壊": "壞", "変": "變", "専": "專", "尽": "盡", "巻": "卷", "帯": "帶",
    "応": "應", "戦": "戰", "戯": "戲", "択": "擇", "撃": "擊", "数": "數", "来": "來",
    "楽": "樂", "満": "滿", "状": "狀", "独": "獨", "発": "發", "窓": "窗", "緑": "綠",
    "観": "觀", "転": "轉", "遅": "遲", "録": "錄", "関": "關", "闘": "鬥", "隠": "隱",
    "黒": "黑", "髪": "髮", "歯": "齒", "学": "學", "気": "氣", "図": "圖", "実": "實",
    "経": "經", "験": "驗", "対": "對", "当": "當", "体": "體", "辺": "邊", "広": "廣",
    "収": "收", "欧": "歐", "歩": "步", "温": "溫", "沢": "澤", "浜": "濱", "瀬": "瀨",
    "焼": "燒", "狭": "狹", "恒": "恆", "隣": "鄰", "児": "兒", "参": "參", "誉": "譽",
    "駅": "驛", "駆": "驅", "掲": "揭", "渇": "渴", "姫": "姬", "縁": "緣", "継": "繼",
    "総": "總", "聴": "聽", "脳": "腦", "臓": "臟", "蛍": "螢", "蝋": "蠟", "証": "證",
    "読": "讀", "豊": "豐", "軽": "輕", "鉄": "鐵", "銭": "錢", "霊": "靈", "静": "靜",
    "顔": "顏", "黄": "黃", "黙": "默", "亜": "亞", "悪": "惡", "圧": "壓", "栄": "榮",
    "円": "圓", "塩": "鹽", "奥": "奧", "殴": "毆", "桜": "櫻", "画": "畫", "絵": "繪",
    "拡": "擴", "殻": "殼", "覚": "覺", "陥": "陷", "勧": "勸", "寛": "寬", "歓": "歡",
    "亀": "龜", "偽": "偽", "却": "卻", "挙": "舉", "虚": "虛", "峡": "峽", "挟": "挾",
    "郷": "鄉", "暁": "曉", "区": "區", "勲": "勳", "薫": "薰", "径": "徑", "茎": "莖",
    "恵": "惠", "渓": "溪", "欠": "缺", "県": "縣", "険": "險", "圏": "圈", "検": "檢",
    "献": "獻", "権": "權", "顕": "顯", "厳": "嚴", "効": "效", "鉱": "礦", "号": "號",
    "国": "國", "済": "濟", "砕": "碎", "剤": "劑", "冊": "冊", "殺": "殺", "雑": "雜",
    "桟": "棧", "蚕": "蠶", "賛": "贊", "残": "殘", "糸": "絲", "視": "視", "辞": "辭",
    "湿": "濕", "舎": "舍", "釈": "釋", "寿": "壽", "従": "從", "渋": "澀", "獣": "獸",
    "縦": "縱", "粛": "肅", "傷": "傷", "称": "稱", "奨": "獎", "将": "將", "焼": "燒",
    "渉": "涉", "庄": "莊", "症": "症", "障": "障", "証": "證", "詔": "詔", "詳": "詳",
    "償": "償", "礁": "礁", "衝": "衝", "鐘": "鐘", "頬": "頰", "髭": "髭", "髯": "髯",
}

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
    path = T + r"\slot_ocr3.tsv"
    if not os.path.isfile(path):
        path = T + r"\slot_ocr2.tsv"
    rows = [l.split("\t") for l in io.open(path, encoding="utf-8").read().splitlines()]
    inv = {}
    score = {}
    for s, t, c in rows:
        s = int(s)
        if len(t) != 1:
            continue
        q = C[s] if s < len(C) else 0
        if not q or uni2idx.get(q) != s:
            continue
        qc = chr(q)
        sc = float(c)
        if t not in inv or sc > score[t]:
            inv[t] = qc
            score[t] = sc
    return inv, {int(s): (t, float(c)) for s, t, c in rows}


def is_cjk(ch):
    u = ord(ch)
    if u < 0x3000:
        return False
    if 0x3040 <= u <= 0x30FF or 0xFF00 <= u <= 0xFFEF:
        return False
    return u <= 0xFFFF


def collect_entries():
    entries = []
    for line in io.open(T + r"\eboot_sjis_trans.tsv", encoding="utf-8").read().splitlines():
        p = line.split("\t")
        if len(p) >= 3:
            entries.append((int(p[0], 16), "cp932", p[2].replace("|", "\n"), None))
    for jp, cn in P.TRANS:
        entries.append((None, "cp932_search", cn, jp))
    for jp, cn in P.TRANS_UTF8:
        entries.append((None, "utf8_search", cn, jp))
    for f in ("utf8_batch1.tsv", "utf8_batch2.tsv", "utf8_batch3.tsv"):
        for line in io.open(T + "\\" + f, encoding="utf-8").read().splitlines():
            p = line.split("\t")
            if len(p) >= 3:
                entries.append((int(p[0], 16), "utf8", p[2], None))
    for line in io.open(T + r"\items_translated.tsv", encoding="utf-8").read().splitlines():
        p = line.split("\t")
        if len(p) >= 3:
            # use the intended Chinese text (col 3); let the builder encode it with the CURRENT
            # font map.  col 4 was a stale pre-encoded string produced by an older/incorrect map,
            # which is why costume names showed wrong glyphs in game.
            entries.append((int(p[0], 16), "utf8", p[2], None))
    return entries


def main():
    C, uni2idx = load_ctbl()
    inv, slot_ocr = build_inv(C, uni2idx)
    print("initial display codes:", len(inv))

    # candidate free slots: unique slots whose glyph OCR was empty, then others
    used = set()
    # map q char -> slot for existing inv
    q2slot = {q: uni2idx[ord(q)] for q in inv.values() if ord(q) in uni2idx}
    used.update(q2slot.values())
    empty_slots = [s for s in range(len(C)) if s < 3886 and (s not in slot_ocr or not slot_ocr[s][0])]
    other_slots = [s for s in range(len(C)) if s not in empty_slots]
    free = []
    for pool in (empty_slots, other_slots):
        for s in pool:
            q = C[s]
            if not q or uni2idx.get(q) != s or s in used:
                continue
            free.append(s)
    print("free candidate slots:", len(free))

    # render-based glyph source for characters without display code
    render_map = {}
    for f in (r"\dyn_char_slots.render.json", r"\dyn_char_slots_ocr.json"):
        p = T + f
        if os.path.isfile(p):
            render_map.update(json.load(io.open(p, encoding="utf-8")))
    # also use slot_report (OCR-based mapping) for CJK
    slot_report = {}
    p = T + r"\slot_report.tsv"
    if os.path.isfile(p):
        for line in io.open(p, encoding="utf-8").read().splitlines():
            f2 = line.split("\t")
            if len(f2) >= 5 and f2[1] not in ("None", ""):
                slot_report[f2[0]] = int(f2[1])

    # collect characters used in translations
    chars = set()
    for e in collect_entries():
        text = e[2]
        for ch in text:
            if is_cjk(ch):
                c2 = CONV.get(ch, ch)
                chars.add(c2)
                chars.add(ch)
    missing = [c for c in chars if c not in inv]
    print("cjk chars w/o display code:", len(missing))
    assigned = {}
    free_iter = iter(free)
    for ch in missing:
        g = slot_report.get(ch) or render_map.get(ch)
        if g is None or not (0 <= g < 3886):
            continue
        try:
            s = next(free_iter)
        except StopIteration:
            break
        inv[ch] = chr(C[s])
        assigned[ch] = (s, g)
        used.add(s)
    print("assigned new display codes:", len(assigned), "unassigned:", "".join(c for c in missing if c not in assigned))

    # encode entries
    elf = bytearray(open(ELF_DFIX, "rb").read())
    orig = open(ELF_ORIG, "rb").read()
    ok = skip = 0
    for off, kind, text, jp in collect_entries():
        out = []
        miss = []
        for ch in text:
            c2 = CONV.get(ch, ch)
            if c2 in inv:
                out.append(inv[c2])
            else:
                out.append(c2)
                if is_cjk(c2):
                    miss.append(c2)
        enc = "".join(out)
        if miss:
            print("MISS", kind, hex(off) if off else "-", "".join(sorted(set(miss))))
        if kind == "cp932":
            cb = enc.encode("cp932", errors="replace")
            pos = off + 6
            span = orig.find(b"\0", pos) - pos
        elif kind == "utf8":
            cb = enc.encode("utf-8")
            pos = off
            span = orig.find(b"\0", pos) - pos
        elif kind == "utf8_direct":
            cb = text.encode("utf-8")
            pos = off
            span = orig.find(b"\0", pos) - pos
        elif kind == "utf8_search":
            need = jp.encode("utf-8")
            pos = orig.find(need)
            if pos < 0:
                skip += 1
                continue
            span = len(need)
            cb = enc.encode("utf-8")
        elif kind == "cp932_search":
            need = jp.encode("cp932")
            pos = orig.find(need)
            if pos < 0:
                skip += 1
                continue
            span = len(need)
            cb = enc.encode("cp932", errors="replace")
        else:
            continue
        if len(cb) <= span:
            elf[pos:pos + span] = cb + b"\0" * (span - len(cb))
            ok += 1
        else:
            skip += 1
    print("applied ok", ok, "skip", skip)
    open(OUT_ELF, "wb").write(bytes(elf))
    out = P.build_self(open(T + r"\nps\fagdec103\eboot.bin", "rb").read(), bytes(elf))
    open(OUT_SELF, "wb").write(out)
    print("wrote", OUT_SELF, len(out))

    # font: original CN font + assigned glyphs at new slots
    src = io.open(T + r"\build_combined_font.py", encoding="utf-8").read()
    ns = {}
    exec(src.split("def main(")[0], ns)
    parse_font = ns["parse_font"]; decode_stream = ns["decode_stream"]
    make_encoder = ns["make_encoder"]; encode_records = ns["encode_records"]
    b = open(CN_FONT, "rb").read()
    info = parse_font(b)
    raw = decode_stream(b, info)
    bpg = info["bpg"]
    recs = [bytearray(raw[i * bpg:(i + 1) * bpg]) for i in range(len(raw) // bpg)]
    for ch, (s, g) in assigned.items():
        if 0 <= g < len(recs):
            recs[s] = bytearray(recs[g])
    codes = make_encoder(info["dct"])
    bits, positions, total = encode_records(recs, codes)
    outb = bytearray(); outb += b[:0x304]
    hs, ds, gps = info["hs"], info["ds"], info["gps"]
    gc, bp, us = info["gc"], info["bpg"], info["us"]
    outb += struct.pack("<4I", hs, ds, len(bits), total)
    outb += struct.pack("<HH", bp, info["uu"])
    outb += struct.pack("<III", gc, gps, us)
    outb += b[info["dpp"]:info["dpp"] + ds]
    outb += struct.pack("<%dI" % len(positions), *positions)
    outb += bits
    open(OUT_FONT, "wb").write(bytes(outb))
    print("wrote hybrid2 font", len(outb), "placements", len(assigned))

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
    stage = T + r"\modcpk_build\patch2_hybrid2"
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
    csv = T + r"\modcpk_build\patch2_hybrid2.csv"
    io.open(csv, "w", encoding="ascii", newline="\n").write("\n".join(lines) + "\n")
    out = T + r"\modcpk_build\patch2_hybrid2.cpk"
    r = subprocess.run([cpkmakec, csv, out, f"-dir={stage}", "-align=2048", "-mode=FILENAME"],
                       cwd=os.path.dirname(cpkmakec), capture_output=True)
    print("patch2_hybrid2 entries", len(rels), "exit", r.returncode, "MB", round(os.path.getsize(out) / 2 ** 20, 2))


if __name__ == "__main__":
    main()
