import io
T=r"C:\dev\tmp"
p=T+r"\build_batch4_items.py"
s=io.open(p,encoding="utf-8").read()
for bad in ['("ス", "斯"), ','("み", "美"), ','("き", "希"), ','("お", "阿"), ','("いち", "一"), ','("んり", "恩里"), ']:
    s=s.replace(bad,"")
extra='''GLOSSARY += [
    ("ステージ", "舞台"), ("ゴージャス", "華麗"), ("コップ", "杯"),
    ("アイギス", "亜吉斯"), ("モルガナ", "摩加納"), ("カツラ", "假髪"),
]
'''
s=s.replace('def build_inverse():', extra+'def build_inverse():')
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("patched4")
