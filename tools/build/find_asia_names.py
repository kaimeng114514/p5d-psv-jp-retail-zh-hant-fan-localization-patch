T=r"C:\dev\nativ_lib\decrypted\PCSH10109\elf\eboot.bin.elf"
b=open(T,"rb").read()
names=["雨宮","坂本","高巻","喜多川","新島","奥村","佐倉","明智","竜司","龍司","祐介","双葉","吾郎","蓮","杏","真","春","ジュス","カロリーヌ","ラヴェンツァ","モルガナ","真下","荒垣","結城","岳羽","伊織","桐条","山岸","アイギス","天田","コロマル","エリザベス","テオドア","ラビリス","皆月","鳴上","花村","里中","天城","久慈川","巽","白鐘","堂島","足立","初音","ミク","マーガレット"]
for n in names:
    pat=n.encode("utf-8")
    i=b.find(pat)
    if i>=0:
        # 读完整串
        s=i
        while s>0 and b[s-1]!=0: s-=1
        e=b.find(b"\0",i)
        try: t=b[s:e].decode("utf-8")
        except Exception: t="?"
        print(n,hex(i),repr(t))
    else:
        print(n,"-")
