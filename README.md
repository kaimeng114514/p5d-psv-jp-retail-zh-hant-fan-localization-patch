# P5D 日版繁中汉化补丁（PS Vita / PCSG01030）

《Persona 5 Dancing in Starlight》**日版卡带（PCSG01030，官方更新 1.03）** 的繁体中文汉化补丁工程。

## 致谢

- **fumi**（抖音：<https://m.douyin.com/share/user/MS4wLjABAAAAm4FfPdXRVCW3Mt-mXUtrnIxoRttsSizvzUcJ7FKq5bb14sSHoIte5NkwN5_bXRoS>）—— 为本项目提供了友情赞助。

## 说明

- **补丁成品请直接下载 Releases**（见下方链接），无需自己构建。
- 本仓库是补丁的**工程源码**：构建脚本、逆向分析文档、字符映射表与版本说明；
  游戏本体和补丁二进制文件（eboot.bin / patch2.cpk / 字体等）不随仓库源码提交（见 `.gitignore` 与 `dist/` 说明）。
- 补丁只替换**修改后的运行数据**（eboot 文本、字库、patch2 内的中文数据与字体），
  不包含、也不需要分发游戏本体；使用前请自备日版游戏卡带与官方更新。
- 补丁字形/文本数据来源于官方亚洲版（PCSH10109）中文数据，仅供个人研究与自用。

## 下载

最新发布版：**v1.0**

- Releases：<https://github.com/kaimeng114514/p5d-psv-jp-retail-zh-hant-fan-localization-patch/releases>
- 压缩包：`P5D_zh-hant_patch_v1.0.zip`

## 安装

需要：已破解（HENkaku / taiHEN）+ rePatch reLoaded（`repatch_ex.skprx`）+ 官方更新 1.03。

把压缩包内 3 个文件复制到：

| 文件 | 目标路径 |
|---|---|
| `eboot.bin` | `ux0:/rePatch/PCSG01030/eboot.bin` |
| `self_auth.bin` | `ux0:/rePatch/PCSG01030/self_auth.bin` |
| `patch2.cpk` | `ux0:/rePatch/PCSG01030/data/patch2.cpk` |

卸载：删除以上文件（或整个 `ux0:/rePatch/PCSG01030` 目录）即恢复日文。

## 内容

- 官方亚洲版（PCSH10109）繁体中文数据：剧情 / 对话 / 菜单 / 教程 / CONFIG / UI
- eboot 动态字符串汉化：角色名、房间名、服装 / 发型 / 眼镜 / 饰品名称、菜单、通知
- 字形尽量使用官方中文字形，逐字校对（髮 / 誕 / 盡 / 騎 / 銃 / 洸 / 緊 / 繼 / 兩 / 鬢 等大量修正）
- 官方字体缺失的字采用异体字形或改词规避
- 不替换 2GB 基础 `data.cpk`，补丁约 44MB

## 已知限制

- 启动时「ご注意」版权提示画面是基础 `data.cpk` 内的**预渲染贴图**，需整体替换 2GB 数据包才能修改，本补丁不做改动。
- 极少数官方字体中没有字形的商品名使用异体或近似写法。

## 仓库结构

```
dist/    本地构建输出目录（不提交到仓库；补丁二进制见 Releases）
docs/    逆向与构建文档（字体槽位映射、eboot 补丁、CPK 格式、测试记录、版本说明）
tools/   构建脚本（Python / C）
data/    字符→字库槽位映射表（JSON）
```

## 构建流程（概要）

> 如果只是安装补丁，请直接使用 Releases 成品；以下流程仅供想自行构建/研究者参考。

1. 从自己的游戏导出 `data.cpk`、`vita.cpk`，用 FAGDec 导出解密 eboot（`eboot.fagdec.elf` + `self_auth.bin`）。
2. 从港版中文数据（PCSH10109）提取 `c_` 前缀文件与 `c_font_p5.fnt`。
3. `tools/build_cn_ctbl2.py` / `tools/build_final11.py`：重建 `font.ctbl`（槽位→Unicode）、字体、eboot 文本、patch2。
4. 用 rePatch 加载：`ux0:rePatch/PCSG01030/{eboot.bin, self_auth.bin, data/patch2.cpk}`。

细节见 `docs/`（含字体加载逆向、CPK 槽位实验、官方基线方案等记录）。

## 说明

- 仅供个人研究与自用；请使用自己合法拥有的游戏数据。
- 不修改存档，可随时卸载恢复原版。

## 电子说明书繁中化

日版卡带的电子说明书也可以换成港版官方繁中页面（含自定义贡献人员首页）。
做法见 [docs/124-manual-zh.md](docs/124-manual-zh.md)，增页脚本在 `tools/make_manual_credits_page.py`，
自制首页见 `manual/001.png`。
## 汉化覆盖范围一览

完整列表见 [docs/136-coverage.md](docs/136-coverage.md)，主要包括：

- **剧情 / 对话（COMMU）**（下图为对话示例）：

![剧情对话示例](docs/images/commu-dialog.jpg)

- **教程（TUTORIAL，含官方中文演示资源）**（下图为教程界面示例）：

![教程界面示例](docs/images/tutorial-page.jpg)

- **主菜单**（下图为标题界面示例）：

![主菜单示例](docs/images/main-menu.jpg)

- **UI 操作提示**（下图为操作提示条示例）：

![UI 操作提示示例](docs/images/ui-buttons.png)

- 角色名、房间名、服装 / 发型 / 眼镜 / 饰品名称、DLC 文本
- **电子说明书繁中替换**（下图为繁中说明书页面示例）：

![繁中说明书页面示例](docs/images/manual-page.jpg)

- 字体优先使用官方繁中字形
- **模式说明弹窗、确认框 / 提示框**（下图为教程中的文字说明弹窗示例）：

![教程文字说明弹窗示例](docs/images/coverage-popup.jpg)

> 未覆盖：本体 data.cpk 内的预渲染图片（如版权警告「ご注意」）与极少量官方保留日文。
