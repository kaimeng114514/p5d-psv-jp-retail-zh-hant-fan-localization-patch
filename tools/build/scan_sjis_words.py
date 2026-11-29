import re
T=r"C:\dev\tmp"
b=open(T+r"\nps\fagdec103\eboot103.elf","rb").read()
def chunks_around(pos, width=160):
    s=pos
    while s>0 and b[s-1]!=0 and pos-s<width: s-=1
    e=b.find(b"\0",pos)
    if e<0 or e-pos>width: e=pos+width
    raw=b[s:e]
    try: return raw.decode("cp932")
    except Exception: return None
words=["セーブ","ロード","ネットワーク","サインアウト","エラー","トロフィー","実績","オンライン","ダウンロード","インストール","バージョン","アップデート","タイトルへ","もう一度","最初から","ゲームを終了"]
for w in words:
    pat=w.encode("cp932")
    i=0; found=[]
    while True:
        i=b.find(pat,i)
        if i<0: break
        t=chunks_around(i)
        if t: found.append((hex(i),t))
        i+=1
    if found:
        print("###",w)
        for h,t in found[:6]: print("  ",h,repr(t[:100]))
