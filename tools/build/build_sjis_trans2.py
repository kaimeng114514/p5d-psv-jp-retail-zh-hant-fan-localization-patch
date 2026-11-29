#!/usr/bin/env python3
"""Translate the eboot cp932 UI message table (24 entries) into Chinese, using only characters
that the game's own JP ctbl can map. Validates encoding, length and JP-ctbl coverage."""
import io, struct

T = r"C:\dev\tmp"

TRANS = [
    (0x324120, "範囲を正しく設定してください。\n", "請正確設定。\n"),
    (0x324148, "プラクティスモードを開始します。\n宜しいですか？\n", "要開始練習模式。\n確認？\n"),
    (0x324180, "設定を変更してリトライします。\n宜しいですか？\n", "更改設定後重試。\n確認？\n"),
    (0x3241b8, "鑑賞モードを開始します。\n宜しいですか？\n", "要開始鑑賞模式。\n確認？\n"),
    (0x3241e8, "振付レッスンモードを開始します。\n宜しいですか？\n", "要開始編舞課程模式。\n確認？\n"),
    (0x324220, "設定を変更しないで戻ります。\n宜しいですか？\n", "不更改設定直接返回。\n確認？\n"),
    (0x32428c, "チュートリアルを開始します。\n宜しいですか？\n", "要開始説明。\n確認？\n"),
    (0x3242f4, "リプレイを開始します。\n宜しいですか？\n", "要開始重播。\n確認？\n"),
    (0x3244f8, "ゲームを進めていくと、\n鑑賞できるイベントが増えていきます。\n新たなイベントが解禁したら、\n積極的に見てみましょう。\n",
     "進行遊戯後，\n可鑑賞的活動会増加。\n新活動解禁後，\n積極観賞。\n"),
    (0x32481c, "サインアウトしたため、\n現在この機能は利用できません。\n", "登出後，\n現在無法使用此機能。\n"),
    (0x32485c, "ダウンロードコンテンツを確認しています。\n", "正在確認下載内容。\n"),
    (0x32488c, "ハイスコアを上書きします。\n宜しいですか？\n", "要更新最高分。\n確認？\n"),
    (0x3248c0, "あなたのスコアは見つかりませんでした。\n", "得点不存在。\n"),
    (0x3248f0, "コミュイベントを開始します。\n宜しいですか？\n", "要開始交流。\n確認？\n"),
    (0x324924, "部屋から出ますか？\n", "要離開房間？\n"),
    (0x324e74, "コンフィグの設定を初期状態に戻しますが\n宜しいですか？\n", "要還原設定為預設。\n確認？\n"),
    (0x324eb4, "サーバーにセーブデータがありません。\n", "伺服器上没有資料。\n"),
    (0x324ee0, "セーブデータの取得に失敗しました。\n", "取得資料失敗。\n"),
    (0x324f0c, "サーバーのセーブデータが壊れています。\n", "伺服器資料受損。\n"),
    (0x324f3c, "セーブデータを上書きします。\n宜しいですか？\n", "要更新資料。\n確認？\n"),
    (0x324f70, "セーブデータを上書きしました。\n", "更新完成。\n"),
    (0x324f98, "セーブデータの上書きに失敗しました。\n", "更新資料失敗。\n"),
    (0x324fc4, "VRモードに切り替えますか？\n", "要切換至 VR 模式？\n"),
    (0x324fe8, "VRモードを終了しますか？\n", "要結束 VR 模式？\n"),
]


def jp_ctbl_unicodes():
    jpct = open(T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl", "rb").read()
    C_off, C_end = struct.unpack_from("<II", jpct, 0x10)
    C = struct.unpack_from("<%dH" % ((C_end - C_off) // 2), jpct, C_off)
    return set(u for u in C if u)


def main():
    known = jp_ctbl_unicodes()
    ok = True
    allchars = set()
    for off, jp, cn in TRANS:
        jb = jp.encode("cp932")
        try:
            cb = cn.encode("cp932")
        except UnicodeEncodeError as e:
            print(f"ENCODE FAIL {off:#x} {cn!r}: {e}")
            ok = False
            continue
        if len(cb) > len(jb):
            print(f"TOO LONG {off:#x}: {len(cb)}>{len(jb)} {cn!r}")
            ok = False
        missing = [c for c in cn if ord(c) not in known and c != "\n"]
        if missing:
            print(f"NOT IN JP CTBL {off:#x}: {''.join(missing)} ({cn!r})")
            ok = False
        allchars.update(cn)
    print("entries", len(TRANS), "chars", len(allchars))
    print("chars:", "".join(sorted(c for c in allchars if c != "\n")))
    if ok:
        lines = [f"{off:#x}\t{jp.replace(chr(10),'|')}\t{cn.replace(chr(10),'|')}" for off, jp, cn in TRANS]
        io.open(T + r"\eboot_sjis_trans.tsv", "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
        print("wrote eboot_sjis_trans.tsv")


if __name__ == "__main__":
    main()
