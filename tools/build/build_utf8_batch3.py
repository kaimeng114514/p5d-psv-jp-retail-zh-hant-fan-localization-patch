#!/usr/bin/env python3
"""Batch 3: P3/P4 collab character names, customize help lines, CONFIG help lines.
Validates UTF-8 length and JP-ctbl character coverage; writes utf8_batch3.tsv.
"""
import io, struct

T = r"C:\dev\tmp"

T3 = [
    # --- P4 character names ---
    (0x2F5E10, "鳴上 悠", "鳴上 悠"),
    (0x2F5E1C, "花村 陽介", "花村 陽介"),
    (0x2F5E2C, "里中 千枝", "里中 千枝"),
    (0x2F5E3C, "天城 雪子", "天城 雪子"),
    (0x2F5E4C, "久慈川 りせ", "久慈川 理世"),
    (0x2F5E60, "巽 完二", "巽 完二"),
    (0x2F5E6C, "白鐘 直斗", "白鐘 直斗"),
    (0x2F5E98, "堂島 菜々子", "堂島 菜々子"),
    (0x2F5EAC, "マーガレット", "馬格利特"),
    (0x2F5ECC, "足立 透", "足立 透"),
    (0x2F5ED8, "初音 ミク", "初音 未来"),
    # --- P3 character names ---
    (0x2F5EF4, "結城 理", "結城 理"),
    (0x2F5F00, "岳羽 ゆかり", "岳羽 由香里"),
    (0x2F5F14, "伊織 順平", "伊織 順平"),
    (0x2F5F34, "桐条 美鶴", "桐条 美鶴"),
    (0x2F5F44, "山岸 風花", "山岸 風花"),
    (0x2F5F54, "アイギス", "亜吉斯"),
    (0x2F5F64, "天田 乾", "天田 乾"),
    (0x2F5F70, "コロマル", "可羅丸"),
    (0x2F5F94, "エリザベス", "伊麗沙白"),
    (0x2F5FA4, "テオドア", "提奥多"),
    (0x2F5FB4, "ラビリス", "比莉斯"),
    (0x2F5FC4, "皆月 翔", "皆月 翔"),
    # --- customize help lines ---
    (0x2F71F0, "お気に入り", "喜好"),
    (0x2F720C, "モーション", "動作"),
    (0x2F7D20, "持っている衣装を選択出来ます", "可選択持有的服装"),
    (0x2F7D4C, "お気に入りに登録した衣装が見れます", "可観看登録喜好的服装"),
    (0x2F7D80, "ボイスを再生します", "播放語音"),
    (0x2F7D9C, "ポーズを変えられます", "可変更姿勢"),
    (0x2F7DBC, "ＶＲを使用します", "使用VR"),
    (0x2F7DEC, "身に着けてる衣装を外す", "脱去身上的服装"),
    (0x2F7E10, "持っている衣装からランダムで選ばれます", "由持有的服装中随機選択"),
    (0x2F7ED0, "ＶＲ鑑賞", "VR鑑賞"),
    (0x2F7F28, "センスを感じる組み合わせ", "感受品味的搭配"),
    (0x2F7F50, "小洒落た組み合わせ", "時尚的搭配"),
    (0x2F7F6C, "独創的な組み合わせ", "独創的搭配"),
    (0x2F7F88, "今年のトレンドになるかも？", "今年或許流行？"),
    (0x2F7FB0, "個性的な組み合わせ", "個性的搭配"),
    (0x2F7FCC, "クレイジーな組み合わせ", "過激的搭配"),
    (0x2F8038, "リストに登録されてません", "未登録列表"),
    (0x2F8840, "報酬を受け取る", "領取報酬"),
    (0x2F88E0, "報酬がない", "没有報酬"),
    (0x2F6B04, "カラーウィッグ４種セット", "彩色カツラ4種套組"),
    (0x2F6B38, "カラーコンタクト６種セット", "彩色隠型眼鏡6種套組"),
    # --- CONFIG help lines ---
    (0x2F99C8, "ゲーム全般", "遊戯全般"),
    (0x2F99D8, "[音量]", "[音量]"),
    (0x2F99F0, "SE音量", "SE音量"),
    (0x2F9A08, "画面の明るさ設定", "画面亮度設定"),
    (0x2F9A24, "[メッセージウィンドウ]", "[訊息窓]"),
    (0x2F9A48, "セリフ音声", "台詞語音"),
    (0x2F9A58, "自動メッセージ送り", "自動訊息推進"),
    (0x2F9A74, "ダンスゲーム全般", "舞踊遊戯全般"),
    (0x2F9A90, "ノートSE音量", "音符SE音量"),
    (0x2F9AA4, "ダンス音声", "舞踊語音"),
    (0x2F9AB4, "[ノート]", "[音符]"),
    (0x2F9AC0, "ノート SE", "音符 SE"),
    (0x2F9AD0, "スクラッチ SE", "刷盤 SE"),
    (0x2F9AE4, "L,Rボタンにスクラッチを設定", "設定L,R鍵為刷盤"),
    (0x2F9B0C, "ノートのタイミング調整", "音符時機調整"),
    (0x2F9B30, "ノートの遅延調整", "音符遅延調整"),
    (0x2F9B4C, "[その他]", "[其他]"),
    (0x2F9B58, "背景の明るさ", "背景亮度"),
    (0x2F9B6C, "衣装を曲ごとに記憶", "依楽曲記住服装"),
    (0x2F9B88, "応援ボイス設定", "応援語音設定"),
    (0x2F9BA0, "ネットワーク機能", "連線功能"),
]


def jp_ctbl_unicodes():
    jpct = open(T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl", "rb").read()
    C_off, C_end = struct.unpack_from("<II", jpct, 0x10)
    C = struct.unpack_from("<%dH" % ((C_end - C_off) // 2), jpct, C_off)
    return set(u for u in C if u)


def main():
    known = jp_ctbl_unicodes()
    elf = open(T + r"\nps\fagdec103\eboot103.elf", "rb").read()
    ok = 0
    out = []
    for off, jp, cn in T3:
        jb = jp.encode("utf-8")
        if elf[off:off + len(jb)] != jb:
            print(f"OFFSET MISMATCH {off:#x}: {elf[off:off+len(jb)]!r} != {jb!r}")
            continue
        cb = cn.encode("utf-8")
        if len(cb) > len(jb):
            print(f"LONG {off:#x} {len(cb)}>{len(jb)} {cn!r}")
            continue
        miss = [c for c in cn if ord(c) not in known]
        if miss:
            print(f"NOT-IN-CTBL {off:#x} {cn!r} missing {''.join(miss)}")
            continue
        out.append((off, jp, cn)); ok += 1
    print(f"ok={ok} of {len(T3)}")
    io.open(T + r"\utf8_batch3.tsv", "w", encoding="utf-8", newline="\n").write(
        "\n".join(f"{off:#x}\t{jp}\t{cn}" for off, jp, cn in out) + "\n")
    print("wrote utf8_batch3.tsv")


if __name__ == "__main__":
    main()
