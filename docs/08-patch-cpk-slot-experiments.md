# patch CPK 槽位实验（2026-11-29 中午）——小补丁最后一段路

## 0. 结论速览

| # | patch3.cpk 内容 | 实机 |
|---|---|---|
| 1 | 官方 shader（GFDPSP2.GSC）重建，0.79MB | ✅ 正常启动 |
| 2 | 官方 shader + 我们重建的 font.ctbl，0.85MB | ✅ 正常启动 |
| 3 | 官方 shader + 港版 font_p5.fnt，1.77MB | ❌ 卡死 |
| 4 | 官方 shader + 港版 font_p5.fnt（头部垃圾字段清零），1.75MB | ❌ 卡死 |
| 5 | 官方 shader + 港版 font_p5.fnt（零填充到日版同样大小 1,832,005） | ❌ 卡死 |
| 6 | 官方 shader + **日版 font_p5.fnt 原样复制**，2.45MB | ❌ 卡死（关键对照！） |
| 7 | 官方 shader + 中文 301 文件（排除 4 个 1.03 更新文件），23.7MB | ❌ 卡死 |
| 8 | 官方 shader + 全部 305 中文文件，24.1MB | ❌ 卡死 |
| 9 | 官方 shader + 官方 patch2 全部内容 + 中文文件（合并 patch2），43MB | ❌ 卡死 |

**关键推断**：第 6 项用**与官方逐字节相同的日版字库**覆盖 font_p5.fnt 仍卡死 → 不是「中文字库内容不兼容」，而是「通过 patch3 覆盖字库（或大于某个体积的 patch3 cpk）」本身导致失败。
已正常启动的两个 cpk 都 < 0.86MB，全部卡死的都 ≥ 1.75MB → 高度怀疑 **patch3 槽位加载的 cpk 体积上限/工作缓冲区限制（约 1MB 量级）**，超限导致挂载失败→游戏缺少 patch3 的 shader→卡死。

## 1. 方法背景（社区资料）

- 老版 Amicitia Wiki（`Persona 5 Dancing in Starlight` oldid 961）写明：
  > The best workaround is to use the rePatch redux0 plugin to add unencrypted, modified files to the game's filesystem, overriding the original (just like the ux0:patch directory previously functioned on 3.60)
- ShrineFox 2020 新闻：DeathChaos 的 **日版本地化资源移植** 就是利用「update cpk」槽位代替重打包 data.cpk。
- 官方更新 1.02/1.03 的 `patch2.cpk` 相同，1.03 增加 `patch3.cpk`（内容为 `GFDPSP2.GSC` 一个文件）。

因此「把修改后的补丁 cpk 放进 `ux0:rePatch/<TID>/data/patchN.cpk`」的路线是社区验证过的；我们已成功让**小体积**的 patch3 生效（plain/ctbl 均正常启动）。

## 2. 我方实验细节

- 部署位置：`ux0:rePatch/PCSG01030/data/patch3.cpk`（rePatch reLoaded v2.1；也试过 Redux0 v3.0+reF00D，结果相同）；
- 所有测试 cpk 均为 `cpkmakec -align=2048 -mode=FILENAME` 重建（官方 shader 来自离线解密，见 docs/07）；
- 官方 shader 内容未改（第 1 项证明重建 cpk 本身可被挂载）；
- 第 6 项日版字库直接取自 `data.cpk` 的 `app_system/font/font_p5.fnt`，与官方逐字节相同。

## 3. 当前最佳假设：patch3 槽位 cpk 体积上限

- 正常：0.79MB、0.85MB
- 卡死：1.67MB、1.75MB、2.45MB、23.7MB、24.1MB、43MB
- 阈值落在 0.85–1.67MB 之间，怀疑游戏给 patch3 的挂载请求预分配了固定大小的 work buffer（或按官方 patch3 文件大小 829,568 附近估算）。
- 待验证：构造 patch3 = 官方 shader + 纯填充文件，分别在 ~0.9MB / ~1.2MB / ~1.5MB 测试，即可确认是否纯粹体积问题。

## 4. 如果确认是体积上限，后续方案

1. **改用 patch2 槽位**（官方 patch2 是 20MB，work buffer 可能更大）：把中文文件 + 官方 patch2 内容合并（43MB）已试过仍卡；可再试「官方 patch2 内容 + 部分中文文件」找上限，但 43MB 大概率超限。
2. **拆分到多个槽位**：patch1（1.02 eboot 才加载；1.03 不加载）、patch2、patch3 三槽分别放部分中文文件——需要先确认每个槽位的上限与 1.03 是否真加载 patch1。
3. **改更新版 eboot**：用 PC 端解密后的 1.02/1.03 ELF（`vitadecrypt.sce_self.decrypt_self` 可解密 SELF 段；klicensee 可由 zRIF 经 libzrif 得到）修改挂载表，把 mod.cpk 作为额外绑定挂载，并调大/绕过 work buffer 限制——这是目前最彻底的小补丁路线。
4. 回退方案：2GB data.cpk 替换 / 设备端合成安装器。

## 5. 工具与本轮新增脚本

- `tools/psvpfsparser_cli/main.cpp`：离线解密 PFS 文件层（配合 Vita3K psvpfsparser + libzrif），已成功解密官方 patch2/patch3/eboot；
- `tools/build_merged_patch2.py`：官方 patch2 + 中文文件合并；
- `tools/build_jpfont.py`、`tools/build_font_tests.py`、`tools/build_patch3.py`、`tools/build_fntfix.py` 等（见 git 历史）用于本轮对照实验；
- PC 端 SELF 段解密可复用 `C:\dev\nativ_src\decrypt`（Project Nativ 的 `vitadecrypt`，含 `sce_self.decrypt_self` + `fself2elf.py`，依赖社区公开 SCE 密钥表）。
