import io
T=r"C:\dev\tmp"
p=T+r"\build_batch4_items.py"
s=io.open(p,encoding="utf-8").read()
# 1) 用原始 elf 计算 span，并使用原始日文文本
s=s.replace('''    elf = open(T + r"\\nps\\fagdec103\\eboot_dfix.elf", "rb").read()
    out = bytearray(elf)''','''    elf = open(T + r"\\nps\\fagdec103\\eboot103.elf", "rb").read()
    dfix = open(T + r"\\nps\\fagdec103\\eboot_dfix.elf", "rb").read()
    out = bytearray(dfix)''')
s=s.replace('''        z = elf.find(b"\\0", off)
        span = z - off
        try:
            cur = elf[off:z].decode("utf-8")
        except Exception:
            continue
        translated, encoded = translate(cur, inv)''','''        z = elf.find(b"\\0", off)
        span = z - off
        cur = text
        translated, encoded = translate(cur, inv)''')
# 2) 扩充词表（在列表开头插入常用颜色/材质等）
extra='''GLOSSARY += [
    ("ブルー", "藍"), ("ピンク", "粉紅"), ("レッド", "紅"), ("グリーン", "緑"),
    ("ホワイト", "白"), ("ブラック", "黑"), ("イエロー", "黄"), ("オレンジ", "橙"),
    ("パープル", "紫"), ("ゴールド", "金"), ("シルバー", "銀"), ("スカイ", "天空"),
    ("ライム", "萊姆"), ("マリン", "海洋"), ("ミラー", "鏡面"), ("スモーク", "煙霧"),
    ("チェリー", "櫻桃"), ("グレー", "灰"), ("ハーフ", "半"), ("リング", "環"),
    ("マーシャル", "軍用"), ("ライダース", "騎士服"), ("ブリキ", "錫"),
    ("パンクラチオン", "古希臘搏擊"), ("エイリアン", "外星人"), ("ビーム銃", "光束槍"),
    ("ハーフスーツ", "半套装"), ("スイーツ", "甜點"), ("サキュバス", "魅魔"),
    ("ケープ", "披風"), ("フード", "兜帽"), ("ベール", "頭紗"), ("クラウン", "皇冠"),
    ("オーラ", "光環"), ("ウイング", "翅膀"), ("エプロン", "圍裙"),
    ("インナー", "内搭"), ("アウター", "外套"), ("ベスト", "背心"),
    ("ニット", "針織"), ("セーター", "毛衣"), ("カーディガン", "開襟衫"),
    ("ブラウス", "罩衫"), ("ポロシャツ", "Polo衫"), ("タンクトップ", "無袖上衣"),
    ("チューブトップ", "抹胸"), ("レオタード", "緊身衣"), ("ボディスーツ", "連體衣"),
    ("モノキニ", "單件比基尼"), ("ワンピ", "連身裙"), ("ミニ", "迷你"),
    ("ロング", "長"), ("ショート", "短"), ("ハイ", "高"), ("ロー", "低"),
]
'''
s=s.replace('''def build_inverse():''', extra+'''def build_inverse():''')
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched")
