import io,re
T=r"C:\dev\tmp"
lines=io.open(T+r"\utf8_cands.tsv",encoding="utf-8").read().splitlines()
items=[]
for l in lines:
    off,n,t=l.split("\t",2)
    items.append((off,int(n),t))
# 关键词：UI 文本
kw=["です","ます","ください","ください。","？","！","設定","開始","終了","戻る","決定","キャンセル","プレイ","モード","難易度","スコア","保存","読み込み","表示","音量","明るさ","操作","ヘルプ","チュートリアル","カスタム","衣装","アクセサリー","コレクション","リザルト","選択","変更","確認","説明","ゲーム","ダンス","キャラクター","ステージ","楽曲","曲","ボタン","画面","音声","振付","コミュ","ストーリー","ショップ","アイテム","ドレス","ヘア","カラー","ウィッグ","ネイル","コスチューム"]
dev=["リスト","エディット","パターン","変数","モーション","グループ","背景","カメラ","配置","テスト","デバッグ","フラグ","ID","No.","数値","座標","角度","時間","フレーム","ポーズ"]
out=[]
for off,n,t in items:
    if any(d in t for d in dev) and not any(k in t for k in ("設定","開始","終了","戻る","決定","プレイ","保存")):
        continue
    score=sum(1 for k in kw if k in t)
    if score==0 and len(t)>10 and not any(k in t for k in ("です","ます","ください")): continue
    out.append((off,n,t,score))
print("filtered:",len(out))
io.open(T+r"\utf8_visible.tsv","w",encoding="utf-8",newline="\n").write("\n".join(f"{o}\t{n}\t{t}" for o,n,t,s in sorted(out,key=lambda x:x[0]))+"\n")
for o,n,t,s in sorted(out,key=lambda x:x[0])[:80]:
    print(o,n,t)
