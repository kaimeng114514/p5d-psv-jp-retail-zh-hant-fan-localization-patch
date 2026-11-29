# 小补丁方案重大突破（2026-11-29 下午）

## 1. 两个关键发现

### ① 字库在补丁 CPK 中必须「未压缩」存储

对比官方 `data.cpk` 的文件存储方式发现：

| 文件 | 官方存储 |
|---|---|
| `app_system/font/font_p5.fnt` | **未压缩**（FileSize = ExtractSize） |
| `app_system/font/font.ctbl` | **未压缩** |
| `data/msg.bin` 等普通文本 | 压缩（CRILAYKA） |

之前所有补丁 CPK 都用 `Compress` 打包字库 → 游戏加载字库时卡死。
按官方方式「未压缩」打包后，**patch2 里放字库可以正常启动**（实测）。

### ② 动态文本（UTF-8 标签）与故事文本使用不同的槽位映射

- 故事/数据文本使用**中文字库槽位码**（Asia 版数据），中文字库能正确渲染；
- 动态文本（eboot 内 UTF-8 字符串）由引擎用 **data.cpk 里的日文 ctbl** 映射 → 日文槽位 → 中文字库在该槽位的字形 ≠ 对应汉字 → 乱码。

**解决方案：合并字库**（`tools/build_combined_font.py`）：
1. 以中文字库字形为底（保证故事文本正确）；
2. 把每个中文标签字符的字形**再复制一份到它在日文字库中对应的槽位**（用日文 ctbl 的 Unicode→槽位映射）；
3. 用中文字库自带的 Huffman 字典重新编码（实现了 FNT0 的 **Huffman 编码器**，此前只有解码器）。

结果：无论引擎用哪套映射表（中文 ctbl 或日文 ctbl），标签都能显示正确中文。

## 2. 当前实机状态（2026-11-29 13:47 截图确认）

部署内容：
- `ux0:rePatch/PCSG01030/eboot.bin`：1.03 中文文本 eboot（SJIS 25 条 + UTF-8 24 条已翻译，FAGDec 模板重打包）
- `ux0:rePatch/PCSG01030/self_auth.bin`：FAGDec 解出的 1.03 授权
- `ux0:rePatch/PCSG01030/data/patch2.cpk`：44MB，含官方 patch2 内容 + 全部 305 个中文文件 + 合并字库

**已确认中文**：剧情/对话、菜单、教程说明文字、CONFIG 标签（台詞語音、訊息推進、BGM音量等）、系统提示。

**仍有问题**：
1. 少部分文本仍是日文或日式乱码——这些是**eboot 内的 Shift-JIS 动态字符串**（如教程对话框「チュートリアルを開始します。よろしいですか？」）以及其他未翻译的 UI 文案；eboot 里共约 4904 条 SJIS 日文字符串，目前只翻译了 25 条。
2. 个别字形显示错误（如「よ」显示成「冠」）：未翻译的日文文本用中文字库渲染时，日文槽位与中文字形不完全一致。翻译后即可消除。

## 3. 剩余工作（明确路线）

1. 从 eboot 提取全部 **用户可见** 的 SJIS 字符串（工具思路：`tools/build/find_ui_sjis.py` 扫描 cp932 串，排除 `%`/路径/调试串），翻译成繁体中文（必须 cp932 可编码且字节数 ≤ 原文）；
2. 对翻译后新用到的汉字，用字形识别脚本（`tools/build_cn_ctbl2.py` 的 IoU 匹配流程）在 Asia 字库中定位槽位；
3. 重建 `font.ctbl`（加入新字）和合并字库；
4. 重新打 eboot 补丁 + patch2。

这样能消掉剩余的日文与乱码。

## 4. 相关工具（本仓库）

- `tools/build/build_eboot103_cn.py`：1.03 eboot 文本补丁 + SELF 重打包
- `tools/build/build_combined_font.py`：FNT0 解码 + Huffman 编码 + 日中合并字库
- `tools/build/build_patch2_final2.py`：最终 patch2 打包（官方压缩方式 + 合并字库）
- `tools/build/fagdec_self2elf.py`：FAGDec 明文 SELF → ELF（带 digest 校验）
- `tools/build/decrypt_update_eboot.py`：PC 离线解密更新 eboot（PFS + SELF）
- `tools/build/zrif_to_klicensee.py`：zRIF → klicensee
- `tools/build/find_ui_sjis.py`：提取 eboot 内 SJIS 字符串（用于后续翻译）
