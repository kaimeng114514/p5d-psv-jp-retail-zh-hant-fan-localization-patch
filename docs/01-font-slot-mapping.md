# 字体槽位映射与 font.ctbl 重建

## 1. 文本编码（PersonaEncoding 变体）

游戏里的文本有两种：

- **数据文本**（剧情、菜单、教程）存放在 `data.cpk` 内的文本文件里，每个字符是**字库槽位号**，编码规则：
  - 槽位 < 0x80：1 字节；
  - 否则 2 字节：`b2 = ((idx - 0x20) % 0x80) + 0x80`，`b1 = ((idx - 0x20 - b2) / 0x80) + 0x81`；
  - 解码：`idx = (b1 - 0x81) * 0x80 + b2 + 0x20`。
- **动态文本**（eboot 内的 UTF-8 字符串：系统提示、CONFIG 标签）引擎会先通过 `font.ctbl` 的 C 段把 **Unicode** 映射成槽位。

因此：
- 中文数据文本 = 港版中文字库的槽位号；
- 动态文本 = Unicode，需要一份「中文字库槽位 → Unicode」表。

## 2. FNT0 字库格式

三套字库（日 `font_p5.fnt`、韩、中 `c_font_p5.fnt`）结构相同：

```
FNT0 header (0x18)
  magic "FNT0", version, width=32, height=32, Unknown0/1/2
0x18..0x304   unknown block（日/韩字库此段完全相同）
0x304         FNTCompressed:
  HeaderSize(u32)  DictionarySize=3072 (512 × 3×u16 Huffman)
  CompressedBlockSize(u32) BytesPerGlyph=1030 (6 + 32×32)
  GlyphTableCount=3886     GlyphPosTableSize=15548 UncompressedFontSize=4002580
...            Huffman 压缩的 GlyphPosTable，然后压缩的字形位图
```

三套字库都是 **3886 个槽位**，但**槽位里放的字符顺序不同**（中文按中文文本首次出现顺序排，日文按日文排）。

## 3. font.ctbl（FCT0）

`app_system/font/font.ctbl`，22,024 字节：

```
header 0x20:
  magic "FCT0", version, 0x20, 0x30C,
  C_off=0x1950, C_end=0x37AC, D_off=0x37AC, D_end=0x4A9C(?)
C 段 0x1950..0x37AC = 3886 × u16：槽位 → Unicode（这是引擎用的映射表）
D 段 = 排序后的 Unicode 列表（未用于运行时）
```

验证方法：日版字库槽位 970 → Unicode 0x97F3（音），渲染日文字库 970 号字形确认是「音」。

## 4. 中文字库槽位识别

流程（`tools/build_cn_ctbl2.py` + 人工复核）：

1. 解析 `c_font_p5.fnt` 的 3886 个 32×32 字形位图；
2. 用 Windows CJK 字体（JhengHei Bold / SimHei / Meiryo / YuGothic）渲染目标汉字，和二值化字形做 IoU 匹配，取候选；
3. 人工看渲染对照图纠正形近字（如 変/變、壊/壞、景/最、踏/拒 等曾被认错）；
4. 对译文里无法可靠识别的字改写措辞规避（例如「訊息視窗」→「訊息窗」、「登出後」→「退出後」）；
5. 最终得到 **141 个汉字 → 141 个互不重复槽位**，全部逐字渲染复核。

映射表见 `data/cn_char_slots.json`（字符 → 槽位）。

## 5. 重建 font.ctbl

- 先清掉原 C 段里这些 Unicode 所对应的日文槽位（置 0），避免引擎反查时命中日文字库槽位；
- 再把目标 Unicode 写到对应中文槽位；
- **C 段以外保持逐字节不变**（已验证：0x1950–0x37AC 以外与原文件完全一致）；
- 最终共改动 268 个 u16。

这样中文字库同时满足：
- 数据文本：直接命中中文槽位；
- 动态文本：Unicode →（新 C 段）→ 中文槽位。

## 6. 踩坑记录

- 中文字库有些字有多个副本（不同字重/变体），匹配到任意一个正确字形都可用；
- JIS 新字体与繁体字的槽位要手动映射：変→變(1450)、壊→壞(1402)、状→狀(1608)、没→沒(1657)、増→增(1491)、学→學(893)、應→應(2087)、遲→遲(1552)；
- 「請」在中文字库中没有找到可靠槽位，最终译文改用不含「請」的措辞。
