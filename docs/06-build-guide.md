# 完整构建指南（从自己的游戏数据到补丁）

> 需要：一台 Windows PC、Python 3.10+、Visual Studio C 编译器（可选，用于 cpk_extract）、FAGDec 导出的文件、你自己的港版中文数据。

## 0. 准备材料（均来自你自己的游戏）

- 日版卡带/数字版导出的：
  - `data.cpk`（1.79GB）
  - `vita.cpk`（1.45GB，本补丁不修改，仅供核对）
  - FAGDec 导出：`eboot.bin`、`eboot.fagdec.elf`、`self_auth.bin`
- 港版中文版（PCSH10109）导出的：
  - `data.cpk`（从中提取 `c_` 前缀文件、`data/C/*`、`c_event/*`、`app_system/font/c_font_p5.fnt` 等）

## 1. 中文数据合并 → 2GB data.cpk

1. 整理映射表 `map_cn.txt`：`<日版目标路径>\t<港版源路径>`（304 条，见 `README` 中的构建流程）；
2. 用 `tools/cpk_extract.c` 提取港版中对应的源文件到工作目录；
3. 运行 `tools/build_cpk_final.py`（依赖 `ctbl/font_cn_final.ctbl` 与 `map_cn.txt`）：
   - 在日版 `data.cpk` 末尾追加中文文件；
   - 就地改写 TOC 行（FileSize/ExtractSize/FileOffset）；
   - 输出 `jp_data_cn5.cpk`（约 1.99GB）。

## 2. 字体映射表 font.ctbl

1. 用 `tools/build_cn_ctbl2.py`：识别中文字库 3886 个槽位中与译文用字对应的槽位（人工复核渲染对照图）；
2. 用 `tools/build_final.py`：
   - 读取日版 `font.ctbl`；
   - 清掉译文用字的旧（日文）条目，写入新槽位；
   - 输出 `font_cn_final.ctbl`（22,024 字节，仅 C 段改动）。

## 3. eboot 中文文本补丁

1. 编辑 `tools/patch_jp_messages.py` 里的 `TRANS`（Shift-JIS 系统提示）与 `TRANS_UTF8`（UTF-8 标签）；
2. 运行：
   ```
   python tools/patch_jp_messages.py eboot.fagdec.elf eboot.bin eboot_patched.bin
   ```
   会完成：文本替换 → SELF 重封装（zlib 段 + digest/NPDRM 更新）；
3. 校验：`python tools/validate_self2.py`（段内容/ELF digest/NPDRM/文件大小）。

## 4. 部署（rePatch）

```
ux0:rePatch/PCSG01030/data/data.cpk     ← 1.99GB 中文数据（或用小补丁路线，见 docs/03）
ux0:rePatch/PCSG01030/eboot.bin         ← 中文文本补丁 SELF
ux0:rePatch/PCSG01030/self_auth.bin
```

插件（`ur0:tai/config.txt` 的 `*KERNEL`）：
```
ur0:tai/nonpdrm.skprx
ur0:tai/0syscall6.skprx
ur0:tai/repatch_ex.skprx     # rePatch reLoaded
```

## 5. 小 CPK（可选/实验）

```
python tools/build_mod_cpk.py        # FILENAME 模式，305 文件 → mod.cpk（24.5MB）
python tools/build_mod_cpk_id.py FULL  # FULL 模式（原始文件 ID）
python tools/build_modsupport_eboot.py first|last|hedge
```
注意：实测游戏能挂载但不查询额外 CPK，详见 `docs/03-mod-cpk-small-patch.md`。

## 6. 回退

删除 `ux0:rePatch/PCSG01030/` 整个目录即恢复原版日文；卡带本身从未被修改。
