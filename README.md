# Persona 5 Dancing Star Night — PS Vita JP Retail (PCSG01030) → Traditional Chinese Fan Localization Patch

把 **日版卡带**（PCSG01030，Persona 5 Dancing Star Night）的文本/UI 替换为 **繁体中文**（数据来源：港版中文 PCSH10109）的补丁工程。

> 本仓库**不包含任何游戏本体数据**（无 data.cpk / vita.cpk / eboot.bin / 字体文件）。仓库内容为构建工具、逆向分析记录和字符映射表。所有补丁产物必须由使用者用自己的游戏数据在本地生成，仅供个人研究/自用。

## 当前进度（2026-11）

| 项目 | 状态 |
|---|---|
| 中文数据替换（剧情/菜单/教程/UI 贴图） | ✅ 可用：把港版中文文件合并进 `data.cpk`（约 2GB），经 rePatch 加载后剧情/菜单/教程均为中文 |
| eboot 动态文字中文化（系统提示 + CONFIG 标签） | ✅ 已完成补丁与 SELF 重封装，实机确认生效（如「台詞語音」「訊息推進」） |
| 字体槽位映射（重建 `font.ctbl`） | ✅ 已完成：141 个用字 → 唯一槽位，C 段仅改 268 项，逐字渲染复核 |
| **小体积补丁（mod.cpk，约 28MB）** | ⚠️ 未完成：游戏能挂载额外 CPK，但**完全不查询其中文件**（见 `docs/03-mod-cpk-small-patch.md`） |
| 交接文档 / 测试记录 | ✅ `docs/` |

## 为什么补丁是 ~2GB

P5D 把全部资源放在单个 `data.cpk`（1.79GB，10,151 个文件，8,561 个已 CRILAYLA 压缩）里，游戏只认自己的 `data.cpk` / `vita.cpk` 两个 CPK 槽位。要让中文文本/字体/UI 生效，唯一可行方式是整体替换 `data.cpk`（合并港版中文文件）。同类 Vita 汉化补丁（如《迷宫旅人》英文移植 1.38GiB、Steins;Gate Elite 汉化因体积过大只发完整包）也是同样情况。

## 仓库内容

```
docs/    逆向与构建技术文档（字体映射、eboot 补丁、mod.cpk 实验、CPK 格式、测试日志）
tools/   构建脚本（Python/C）
data/    字符→字库槽位映射表（JSON，141 字）
```

## 构建流程（概览）

1. 从自己的游戏/卡带导出 `data.cpk`、`vita.cpk`，用 FAGDec 导出解密 eboot（`eboot.fagdec.elf` + `self_auth.bin`）。
2. 用港版中文数据（自己的 PCSH10109 副本）提取 `c_` 前缀文件与 `c_font_p5.fnt`。
3. `tools/build_cn_ctbl2.py`/`build_final.py`：识别中文字库槽位，重建 `font.ctbl`（C 段：槽位→Unicode）。
4. `tools/build_cpk_final.py`：把替换文件追加进 `data.cpk` 并就地改写 TOC 行（不改变 TOC 大小）。
5. `tools/patch_jp_messages.py`：给日版 eboot 打中文文本补丁（25 条 Shift-JIS 系统提示 + 24 条 UTF-8 设置标签），并用 `p5d_inject` 等价算法重封装成可加载的 SELF。
6. 用 rePatch 加载：`ux0:rePatch/PCSG01030/{data/data.cpk, eboot.bin, self_auth.bin}`。

细节见 `docs/`。

## 已知结论（给后来者）

- 数据文本编码是 **字库槽位号**（PersonaEncoding 变体），动态文字（eboot 内 UTF-8 字符串）经 `font.ctbl` C 段映射到槽位；日/中字库槽位顺序不同，必须重建 C 段，否则两者不能共存。
- eboot 替换需 rePatch reLoaded + nonpdrm + 0syscall6；解密 SELF 用 `p5d_inject` 等价方式重打包，需同时提供 `self_auth.bin`。
- **额外挂载 CPK（mod.cpk）不可行**：挂载调用成功（异步状态 2），但即使放入损坏字体作为探针，游戏也完全不读其内容；把已存在的 `vita.cpk` 槽位替换为小 CPK 会让游戏卡死（说明游戏只从自己注册的槽位读数据）。详见 `docs/03`。
- 若要做“下载体积小”的补丁：目前只能做**设备端安装器**（下载 ~30MB，在 Vita 上用卡带原版 data.cpk 现场合成 2GB 补丁）。

## Roadmap

- [ ] 真·小补丁：定位游戏里 `criFsBinder` 的优先级/绑定注册逻辑，尝试让额外挂载的 CPK 参与文件查询
- [ ] 完善 CONFIG 菜单未翻译标签（如「ゲーム全般」「自動メッセージ送り」帮助文本）
- [ ] 提供设备端 VPK 安装器（小下载，本地合成 data.cpk）

## 免责声明

仅供个人学习、研究与自用。请使用自己合法拥有的游戏数据。禁止分发任何游戏本体文件。
