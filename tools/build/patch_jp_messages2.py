#!/usr/bin/env python3
"""patch_jp_messages.py: translate the JP P5D eboot's built-in system messages to kanji-Chinese
(Shift-JIS encodable), then rebuild a rePatch-loadable decrypted SELF.

The messages live in the eboot's data segment as Shift-JIS strings (same table structure the
Asian build uses for its Chinese/Korean text). We replace only the string bytes in place
(padded with NULs), so every code pointer stays valid.

usage: patch_jp_messages.py <fagdec_jp_elf> <fagdec_jp_self> <out_self>
"""
import struct
import sys
import zlib
from hashlib import sha256

TRANS = [
    ("範囲を正しく設定してください。\n", "正確設定。\n"),
    ("プラクティスモードを開始します。\n宜しいですか？\n", "開始学習模式。\n確認?\n"),
    ("設定を変更してリトライします。\n宜しいですか？\n", "変更設定再試。\n確認?\n"),
    ("鑑賞モードを開始します。\n宜しいですか？\n", "開始鑑賞模式。\n確認?\n"),
    ("振付レッスンモードを開始します。\n宜しいですか？\n", "開始編舞課程。\n確認?\n"),
    ("設定を変更しないで戻ります。\n宜しいですか？\n", "不変更設定返回。\n確認?\n"),
    ("チュートリアルを開始します。\n宜しいですか？\n", "要開始教學。\n確認？\n"),
    ("リプレイを開始します。\n宜しいですか？\n", "開始重播。\n確認?\n"),
    ("ゲームを進めていくと、\n鑑賞できるイベントが増えていきます。\n新たなイベントが解禁したら、\n積極的に見てみましょう。\n",
     "進行遊戲,\n可鑑賞事件増加。\n新事件解禁後,\n鑑賞。\n"),
    ("サインアウトしたため、\n現在この機能は利用できません。\n", "退出後,\n現在此機能不能使用。\n"),
    ("ダウンロードコンテンツを確認しています。\n", "下載内容確認中。\n"),
    ("ハイスコアを上書きします。\n宜しいですか？\n", "最高分上書き。\n確認?\n"),
    ("あなたのスコアは見つかりませんでした。\n", "分不存在。\n"),
    ("コミュイベントを開始します。\n宜しいですか？\n", "開始交流事件。\n確認?\n"),
    ("部屋から出ますか？\n", "退出房間?\n"),
    ("クロスセーブでは、セーブデータをクラウド上に保存し\nPlayStation4版と\nPlayStationVita版で\nゲームの進行状況を共有することができます。\n",
     "雲端保存資料,\nPlayStation4版及\nPlayStationVita版\n共有遊戲進度。\n"),
    ("コンフィグの設定を初期状態に戻しますが\n宜しいですか？\n", "設定回到初期状態。\n確認?\n"),
    ("サーバーにセーブデータがありません。\n", "伺服器没有保存資料。\n"),
    ("セーブデータの取得に失敗しました。\n", "取得保存資料失敗。\n"),
    ("サーバーのセーブデータが壊れています。\n", "伺服器保存資料損壊。\n"),
    ("セーブデータを上書きします。\n宜しいですか？\n", "上書き保存資料。\n確認?\n"),
    ("セーブデータを上書きしました。\n", "保存資料上書き完成。\n"),
    ("セーブデータの上書きに失敗しました。\n", "保存資料上書き失敗。\n"),
    ("VRモードに切り替えますか？\n", "切換VR模式?\n"),
    ("VRモードを終了しますか？\n", "終了VR模式?\n"),
]



TRANS_UTF8 = [
    ("ゲーム全般", "遊戯全般"),
    ("[音量]", "[音量]"),
    ("BGM音量", "BGM音量"),
    ("SE音量", "SE音量"),
    ("VOICE音量", "VOICE音量"),
    ("画面の明るさ設定", "画面亮度設定"),
    ("[メッセージウィンドウ]", "[訊息窓]"),
    ("セリフ音声", "台詞語音"),
    ("自動メッセージ送り", "訊息推進"),
    ("ダンスゲーム全般", "舞踏遊戯全般"),
    ("ノートSE音量", "音符SE音量"),
    ("ダンス音声", "舞踏語音"),
    ("[ノート]", "[音符]"),
    ("ノート SE", "音符 SE"),
    ("スクラッチ SE", "刷盤 SE"),
    ("L,Rボタンにスクラッチを設定", "設定L,R按鍵為刷盤"),
    ("ノートのタイミング調整", "音符時機調整"),
    ("ノートの遅延調整", "音符遅延調整"),
    ("[その他]", "[其他]"),
    ("背景の明るさ", "背景亮度"),
    ("衣装を曲ごとに記憶", "依歌曲記憶服装"),
    ("応援ボイス設定", "応援語音設定"),
    ("ネットワーク機能", "網路機能"),
    ("画像が見やすいように明るさを設定してください", "設定亮度以利観看画面"),
]


def build_self(base, elf):
    """p5d_inject() equivalent: SCE SELF header from <base>, segments zlib-compressed from <elf>."""
    (magic, version, sdk_type, header_type, metadata) = struct.unpack_from("<IIHHI", base, 0)
    assert magic == 0x454353, "base is not a SCE SELF"
    (header_len, elf_filesize, self_filesize, unknown, self_offset, appinfo_offset, elf_offset,
     phdr_offset, shdr_offset, section_info_offset, sceversion_offset, controlinfo_offset,
     controlinfo_size, padding) = struct.unpack_from("<14Q", base, 16)

    e_phoff, = struct.unpack_from("<I", elf, 28)
    e_phentsize, e_phnum = struct.unpack_from("<HH", elf, 42)
    assert e_phentsize == 32 and e_phnum > 0

    ph = []
    for i in range(e_phnum):
        p_type, p_off, p_va, p_pa, p_fsz, p_msz, p_fl, p_al = struct.unpack_from("<8I", elf, e_phoff + i * 32)
        ph.append((p_type, p_off, p_fsz))

    old = []
    for i in range(e_phnum):
        o, l, comp, enc = struct.unpack_from("<4Q", base, section_info_offset + i * 32)
        old.append((o, l, comp, enc))

    comp = []
    for t, off, fsz in ph:
        comp.append(zlib.compress(elf[off:off + fsz], 9) if fsz else b"")

    order = sorted(range(e_phnum), key=lambda i: old[i][0])
    new_off = [0] * e_phnum
    cur = header_len
    for i in order:
        off = max(old[i][0], cur)
        off = (off + 0xF) & ~0xF
        new_off[i] = off
        cur = off + len(comp[i])

    total = header_len + e_phoff + e_phnum * e_phentsize
    for i in range(e_phnum):
        total = max(total, new_off[i] + len(comp[i]))
    out = bytearray(total)
    out[0:header_len] = base[0:header_len]
    struct.pack_into("<Q", out, 32, total)   # self_filesize
    struct.pack_into("<Q", out, 24, total)   # elf_filesize (informational)
    for i in range(e_phnum):
        struct.pack_into("<4Q", out, section_info_offset + i * 32,
                         new_off[i], len(comp[i]), old[i][2], old[i][3])
    out[header_len:header_len + 52] = elf[:52]
    dst = header_len + e_phoff
    out[dst:dst + e_phnum * e_phentsize] = base[phdr_offset:phdr_offset + e_phnum * e_phentsize]
    for i in range(e_phnum):
        if comp[i]:
            out[new_off[i]:new_off[i] + len(comp[i])] = comp[i]

    digest = sha256(elf).digest()
    co, end = controlinfo_offset, controlinfo_offset + controlinfo_size
    while co + 16 <= end:
        ctype, csize, nxt = struct.unpack_from("<IIQ", out, co)
        if ctype == 4 and co + 16 + 0x34 <= total:
            out[co + 16 + 0x14:co + 16 + 0x34] = digest
        elif ctype == 5 and co + 16 + 0x80 <= total:
            out[co + 16:co + 16 + 0x80] = b"\0" * 0x80
        if not nxt or csize == 0:
            break
        co += csize
    return bytes(out)


def main(argv):
    if len(argv) != 3:
        raise SystemExit(__doc__)
    elf_path, self_path, out_path = argv
    elf = bytearray(open(elf_path, "rb").read())
    base = open(self_path, "rb").read()

    patched = 0
    for jp, cn in TRANS:
        jpb = jp.encode("cp932")
        try:
            cnb = cn.encode("cp932")
        except UnicodeEncodeError as e:
            raise SystemExit(f"cannot encode {cn[e.start:e.end]!r} in {cn!r}")
        if len(cnb) > len(jpb):
            raise SystemExit(f"translation too long ({len(cnb)}>{len(jpb)}): {cn!r}")
        pos = elf.find(jpb)
        span = len(jpb)
        if pos < 0:
            # entries may embed UI control bytes (e.g. the PlayStation logo glyphs): locate by a
            # stable prefix and replace through the entry's NUL terminator instead.
            prefix = "クロスセーブでは、".encode("cp932") if "クロスセーブ" in jp else None
            if prefix:
                p2 = elf.find(prefix)
                if p2 >= 0:
                    z = elf.find(b"\0", p2)
                    if z > p2:
                        pos = p2
                        span = z - p2
            if pos < 0:
                raise SystemExit(f"message not found in ELF: {jp!r}")
        if len(cnb) > span:
            raise SystemExit(f"translation too long for the entry ({len(cnb)}>{span}): {cn!r}")
        elf[pos:pos + span] = cnb + b"\0" * (span - len(cnb))
        patched += 1

    # UTF-8 label table (config menu labels): replaced with UTF-8 Chinese, same byte length or shorter.
    patched_u = 0
    for jp, cn in TRANS_UTF8:
        jpb = jp.encode("utf-8")
        cnb = cn.encode("utf-8")
        if len(cnb) > len(jpb):
            raise SystemExit(f"utf8 translation too long ({len(cnb)}>{len(jpb)}): {cn!r}")
        pos = elf.find(jpb)
        if pos < 0:
            print(f"  (utf8 string not found, skipped: {jp!r})")
            continue
        elf[pos:pos + len(jpb)] = cnb + b"\0" * (len(jpb) - len(cnb))
        patched_u += 1
    print(f"patched {patched_u} utf-8 labels")
    print(f"patched {patched} sjis strings")

    import os
    dump = os.environ.get("P5D_DUMP_ELF")
    if dump:
        open(dump, "wb").write(bytes(elf))
        print(f"wrote patched ELF {dump}")
    out = build_self(base, bytes(elf))
    open(out_path, "wb").write(out)
    print(f"wrote {out_path} ({len(out)} bytes)")


if __name__ == "__main__":
    main(sys.argv[1:])
