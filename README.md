# P5D 日版繁中汉化补丁（PS Vita / PCSG01030）

《Persona 5 Dancing in Starlight》**日版卡带（PCSG01030，官方更新 1.03）** 的繁体中文汉化补丁工程。

## 免责声明

- 本补丁为**非官方、非商业性的同人汉化补丁**，仅供个人学习、研究与交流使用，与 SEGA、ATLUS、Sony Interactive Entertainment 及其关联公司**没有任何关系**。
- 《Persona 5 Dancing in Starlight》及其相关角色、文本、图像、音乐等内容的著作权归原权利人所有。本补丁仅替换**修改后的运行数据**（eboot 文本、字库、patch2 内的中文数据与字体），**不包含、也不分发游戏本体**；使用者需自行拥有正版日版游戏卡带及官方更新。
- 本补丁**完全免费发布**，禁止任何形式的倒卖、付费转载、捆绑销售或用于商业用途。
- 请于下载后 **24 小时内**删除本补丁；如喜欢本作，请支持正版。
- 本补丁按「现状」提供，不对兼容性、稳定性作任何保证；因使用本补丁造成的任何损失（包括但不限于存档损坏、设备异常），作者不承担责任。
- 使用本补丁即视为同意以上条款；如不同意，请勿下载或使用。

## 许可协议

本仓库的**代码、文档、翻译文本与字符映射数据**采用 **PolyForm Noncommercial License 1.0.0**：

- 允许：个人学习、研究、修改与分享（仅限非商业用途）
- 禁止：任何形式的商业使用，包括倒卖、付费转载、捆绑销售、用于收费服务或产品等
- 转载或分发时，请保留本许可协议与出处

游戏本体及官方素材（角色、文本、图像、音乐等）的版权归 SEGA、ATLUS、Sony Interactive Entertainment 等原权利人所有，不在本许可范围内。

许可全文见 [LICENSE](LICENSE)。

## 致谢

- **fumi**（抖音：<https://m.douyin.com/share/user/MS4wLjABAAAAm4FfPdXRVCW3Mt-mXUtrnIxoRttsSizvzUcJ7FKq5bb14sSHoIte5NkwN5_bXRoS>）—— 为本项目提供了友情赞助。

## 下载

最新发布版：**v1.2**

- Releases：<https://github.com/kaimeng114514/p5d-psv-jp-retail-zh-hant-fan-localization-patch/releases>
- 压缩包：`P5D_zh-hant_patch_v1.2.zip`

## 安装

需要：已破解（HENkaku / taiHEN）+ rePatch reLoaded（`repatch_ex.skprx`）+ 官方更新 1.03。

解压发布包后，把 `PCSG01030` 文件夹整体复制（拖拽）到：

```
ux0:/rePatch/
```

完成后目录结构应为：

```
ux0:/rePatch/PCSG01030/
├── eboot.bin
├── self_auth.bin
├── data/patch2.cpk
└── sce_sys/manual/001.png ～ 030.png
```

安装完成后启动游戏即可（首次启动稍慢属正常）。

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
