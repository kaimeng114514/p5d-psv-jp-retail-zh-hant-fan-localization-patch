import io
T=r"C:\dev\tmp"
p=T+r"\build_batch4_items.py"
s=io.open(p,encoding="utf-8").read()
extra='''GLOSSARY += [
    ("マウス", "鼠"), ("ヘッド", "頭"), ("くん", "君"), ("ちゃん", "醬"),
    ("チビ", "小"), ("シンジ", "真嗣"), ("ネット", "網絡"), ("メルヘン", "童話"),
    ("ウサ", "兔"), ("じゃりこ", "砂子"), ("み", "美"), ("き", "希"),
    ("お", "阿"), ("ス", "斯"), ("んり", "恩里"), ("いち", "一"),
    ("べっ甲", "玳瑁"), ("トーカン", "托肯"), ("モルガナ", "摩加納"),
]
'''
s=s.replace('def build_inverse():', extra+'def build_inverse():')
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched3")
