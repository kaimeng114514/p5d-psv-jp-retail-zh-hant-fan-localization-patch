T=r"C:\dev\nativ_lib\decrypted\PCSH10109\elf\eboot.bin.elf"
b=open(T,"rb").read()
print("size",len(b),"magic",b[:4])
tests=["明智","吾郎","服装","服裝","角色","設定","教學","遊玩","錄音","測試","開始","服裝設定","明智 吾郎","坂本","高巻","喜多川","佐倉"]
for s in tests:
    pat=s.encode("utf-8")
    i=b.find(pat)
    print(repr(s),"utf8",hex(i) if i>=0 else -1)
