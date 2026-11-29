#!/usr/bin/env python3
"""Batch 2: character names, room names and remaining menu labels (UTF-8 eboot strings)."""
import io, struct

T = r"C:\dev\tmp"

T2 = [
    # --- P3/P4/P5 character names (0x2F5E84 .. 0x2F607C) ---
    (0x2F5E84, "真下 かなみ", "真下 加奈美"),
    (0x2F5F24, "真田 明彦", "真田 明彦"),
    (0x2F5F80, "荒垣 真次郎", "荒垣 真次郎"),
    (0x2F5FD0, "雨宮 蓮", "雨宮 蓮"),
    (0x2F5FDC, "坂本 竜司", "坂本 龍司"),
    (0x2F5FEC, "モルガナ", "摩加納"),
    (0x2F5FFC, "高巻 杏", "高巻 杏"),
    (0x2F6008, "喜多川 祐介", "喜多川 祐介"),
    (0x2F601C, "新島 真", "新島 真"),
    (0x2F6028, "奥村 春", "奥村 春"),
    (0x2F6034, "佐倉 双葉", "佐倉 双葉"),
    (0x2F6044, "明智 吾郎", "明智 吾郎"),
    (0x2F6054, "ジュスティーヌ", "正義"),
    (0x2F606C, "カロリーヌ", "加洛林"),
    (0x2F607C, "ラヴェンツァ", "薇恩"),
    (0x2F9104, "ジュスティーヌ＆カロリーヌ", "正義＆加洛林"),
    # --- room names ---
    (0x2F0B64, "クラブベルベットルーム[P3D]", "ビロードクラブ[P3D]"),
    (0x2F0B8C, "ゆかりの部屋", "由香里房間"),
    (0x2F0BA0, "順平の部屋", "順平房間"),
    (0x2F0BB0, "真田の部屋", "真田房間"),
    (0x2F0BC0, "美鶴の部屋", "美鶴房間"),
    (0x2F0BD0, "風花の部屋", "風花房間"),
    (0x2F0BE0, "アイギスの部屋", "亜吉斯房間"),
    (0x2F0BF8, "天田の部屋", "天田房間"),
    (0x2F0C14, "クラブベルベットルーム[P5D]", "ビロードクラブ[P5D]"),
    (0x2F0C3C, "竜司の部屋", "龍司房間"),
    (0x2F0C4C, "モルガナの部屋", "摩加納房間"),
    (0x2F0C64, "杏の部屋", "杏房間"),
    (0x2F0C74, "祐介の部屋", "祐介房間"),
    (0x2F0C84, "真の部屋", "真房間"),
    (0x2F0C94, "双葉の部屋", "双葉房間"),
    (0x2F0CA4, "春の部屋", "春房間"),
    # --- remaining menu labels ---
    (0x2FD0C0, "プレイカスタム", "遊玩設定"),
    (0x2FFF24, "リプレイ再生", "重播再生"),
    (0x304AC0, "リプレイ再生", "重播再生"),
]


def jp_ctbl_unicodes():
    jpct = open(T + r"\nps\jp_ctbl_ex\app_system\font\font.ctbl", "rb").read()
    C_off, C_end = struct.unpack_from("<II", jpct, 0x10)
    C = struct.unpack_from("<%dH" % ((C_end - C_off) // 2), jpct, C_off)
    return set(u for u in C if u)


def main():
    known = jp_ctbl_unicodes()
    # verify offsets: original string at offset must start with the japanese text (utf-8)
    elf = open(T + r"\nps\fagdec103\eboot103.elf", "rb").read()
    ok = 0
    errs = 0
    out = []
    for off, jp, cn in T2:
        jb = jp.encode("utf-8")
        if elf[off:off + len(jb)] != jb:
            print(f"OFFSET MISMATCH {off:#x}: {elf[off:off+len(jb)]!r} != {jb!r}")
            errs += 1
            continue
        cb = cn.encode("utf-8")
        if len(cb) > len(jb):
            print(f"LONG {off:#x} {len(cb)}>{len(jb)} {cn!r}")
            errs += 1
            continue
        miss = [c for c in cn if ord(c) not in known]
        if miss:
            print(f"NOT-IN-CTBL {off:#x} {cn!r} missing {''.join(miss)}")
            errs += 1
            continue
        out.append((off, jp, cn))
        ok += 1
    print(f"ok={ok} errs={errs}")
    io.open(T + r"\utf8_batch2.tsv", "w", encoding="utf-8", newline="\n").write(
        "\n".join(f"{off:#x}\t{jp}\t{cn}" for off, jp, cn in out) + "\n")
    print("wrote utf8_batch2.tsv")


if __name__ == "__main__":
    main()
