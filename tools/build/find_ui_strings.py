import io
T=r"C:\dev\tmp"
elf=open(T+r"\nps\fagdec103\eboot103.elf","rb").read()
for s in ("衣装設定","チュートリアル","ゲームヘルプ","はい","いいえ","キャンセル","コスチューム","ヘアアレンジ","アクセサリー","カラーコンタクト","カラーウィッグ","コスチューム設定","衣装"):
    for enc in ("utf-8","cp932"):
        try: e=s.encode(enc)
        except Exception: continue
        i=elf.find(e)
        if i>=0: print(repr(s),enc,"found",hex(i))
