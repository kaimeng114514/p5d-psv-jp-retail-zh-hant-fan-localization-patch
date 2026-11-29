T=r"C:\dev\nativ_lib\decrypted\PCSH10109\elf\eboot.bin.elf"
b=open(T,"rb").read()
for s in ("カラーウィッグ","カラーコンタクト","ウィッグ","ヘアセット","衣装","コスチューム","服装","服裝","ビキニ","ワンピース","サングラス","メイド服"):
    pat=s.encode("utf-8")
    i=b.find(pat)
    print(repr(s),hex(i) if i>=0 else -1)
    if i>=0:
        st=i
        while st>0 and b[st-1]!=0: st-=1
        e=b.find(b"\0",i)
        try: print("   ",repr(b[st:e].decode("utf-8")))
        except Exception: pass
