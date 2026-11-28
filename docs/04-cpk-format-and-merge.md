# CPK 格式与中文数据合并（2GB 补丁的生成方式）

## 1. CPK 头与 TOC（CRI CPK v2 rev3）

`data.cpk` / `vita.cpk` 的结构：

```
0x0000  "CPK " + 版本信息
0x0010  "@UTF" 表：header 表（1 行，列：CpkHeader/UpdateDateTime/FileSize/ContentOffset/ContentSize/TocOffset …）
0x0800  内容数据起始（alignment 0x800）
0x0810  主 TOC："@UTF" 含 7 列（DirName, FileName, FileSize, ExtractSize, FileOffset(u64,相对0x800), ID, ?）
        每行 0x1C(28) 字节 × 10151 行
```

主 TOC 头：

```
magic "@UTF" 之后：table_size, rows_offset, string_offset, data_offset, tname,
                   ncols(u16), rowlen(u16), nrows(u32)
rows_off = TOC+8+rows_offset
str_off  = TOC+8+string_offset
```

文件是否压缩：`FileSize != ExtractSize` 则为 **CRILAYLA** 压缩（不是 zlib）。`data.cpk` 中 8561/10151 个文件是压缩的（1.78GB 存 2.75GB 内容）。

## 2. 合并中文文件的“追加 + 改 TOC 行”技术

`tools/build_cpk_final.py` 的做法（不改 TOC 大小，避免重排）：

1. 以原版 `data.cpk` 为底；
2. 对每个要替换的目标路径，在 CPK 末尾按 0x800 对齐追加文件**原始（未压缩）**数据；
3. 只修改该 TOC 行的 `FileSize = ExtractSize = 新长度`、`FileOffset = 追加位置-0x800`；
4. 输出约 1.99GB 的 `data.cpk`（1.79GB + 118.9MB 追加）。

优点：实现简单、不破坏其他 9850 个条目、游戏无需改代码（rePatch 直接替换 data.cpk 路径即可）。

## 3. 小 CPK 的打包（cpkmakec）

官方工具 `CpkMaker 1.36` 的 `cpkmakec.exe`（Mod Compendium 依赖内）：

```
cpkmakec <csv> <out.cpk> -dir=<files dir> -align=2048 -mode=FILENAME
cpkmakec <csv> <out.cpk> -dir=<files dir> -align=2048 -mode=FULL
```

CSV 格式：`<本地路径>,<CPK内路径>,<ID>,<Compress/Uncompress>`

坑：
- `-mode=FULL`（同时写文件名表+ID表）要求 **CSV 里 ID 必须升序**，否则报 `Invalid number of file ID`；
- 一个 CPK 的 `ID` 需要与游戏原始 `data.cpk` 对应条目的 ID 一致（用于按 ID 查找）；
- 输出 CPK 的 TOC 紧跟在 header 表后（小 CPK 不 0x800 对齐），与游戏大 CPK 布局不同但同属 v2 rev3；
- 用 `cpkmakec <cpk>`（view 模式）可检查 `Content files / Compressed files / Filename info / ID info`。

## 4. 相关脚本

- `tools/cpk_extract.c`：C 实现的快速 CPK 列表/提取（含 CRILAYLA 解压）；
- `tools/build_cpk_final.py`：追加+改行方式生成中文 data.cpk；
- `tools/build_mod_cpk.py` / `build_mod_cpk_id.py`：cpkmakec 打包小 CPK（FILENAME / FULL+原始ID）；
- `tools/get_ids.py`：从 data.cpk TOC 提取每个文件 ID（供 FULL 模式打包）。
