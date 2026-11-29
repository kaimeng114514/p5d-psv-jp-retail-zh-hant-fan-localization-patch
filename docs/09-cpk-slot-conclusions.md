# patch CPK 槽位实验结论（2026-11-29 下午，第二轮）

在 `docs/08` 的基础上继续做了 patch2 / patch3 两个槽位的对照实验。结论已经把问题范围压到**单个触发点**。

## 1. 完整实验矩阵

### patch3 槽位（官方 patch3 = 1 个文件 GFDPSP2.GSC，0.79MB）

| # | patch3.cpk 内容 | 大小 | 结果 |
|---|---|---|---|
| 1 | 官方 shader 重建 | 0.79MB | ✅ 启动 |
| 2 | 官方 shader + 我们重建的 font.ctbl | 0.85MB | ✅ 启动 |
| 3 | 官方 shader + 400KB 随机填充 | 1.18MB | ✅ 启动 |
| 4 | 官方 shader + 港版 font_p5.fnt | 1.77MB | ❌ 卡死 |
| 5 | 官方 shader + 港版 font_p5.fnt（头部垃圾字段清零） | 1.75MB | ❌ 卡死 |
| 6 | 官方 shader + 港版 font_p5.fnt（零填充到日版大小） | 1.75MB | ❌ 卡死 |
| 7 | 官方 shader + **日版 font_p5.fnt 原样复制** | 2.45MB | ❌ 卡死 |
| 8 | 官方 shader + 301 个中文文件（排除 4 个 1.03 更新文件） | 23.7MB | ❌ 卡死 |
| 9 | 官方 shader + 全部 305 个中文文件 | 24.1MB | ❌ 卡死 |

### patch2 槽位（官方 patch2 = 100 个文件，19.1MB；1.02/1.03 相同）

| # | patch2.cpk 内容 | 大小 | 结果 |
|---|---|---|---|
| 10 | 官方内容原样重建 | 19.12MB | ✅ 启动 |
| 11 | 官方内容 + 1.1MB 随机填充 | 20.20MB | ✅ 启动 |
| 12 | 官方内容 + **日版 font_p5.fnt 原样复制** | 20.78MB | ❌ 卡死 |
| 13 | 官方内容 + 港版 font_p5.fnt + font.ctbl | 20.02MB | ❌ 卡死 |
| 14 | 官方内容 + 203 个非 P3 中文文件 | 31.92MB | ❌ 卡死 |
| 15 | 官方内容 + 全部中文（合并 patch2） | 43.1MB | ❌ 卡死 |

## 2. 结论

1. **rePatch 覆盖官方补丁 CPK 的方法本身完全可用**：
   - patch2 重建（19.12MB）、patch3 重建（0.79MB）都能正常启动；
   - patch2 增加 1.1MB 随机填充（20.2MB）也正常 → **体积、文件数量、随机内容都不是问题**（推翻了 docs/08 中的“体积上限”假设）。
2. **唯一触发点：CPK 中出现 `app_system/font/font_p5.fnt` 条目就必卡死**，与：
   - 字库内容无关（连**与官方逐字节相同**的日版字库也卡）；
   - 槽位无关（patch2、patch3 都卡）；
   - 大小无关（1.75MB 和 20.78MB 都卡）。
3. `font.ctbl` 单独覆盖正常（#2）。
4. 字库文件本身结构正常：日/中两套 FNT0 都能完整解出 3886 个 32×32 字形；两者 0x18–0x304 区域逐字节相同，仅压缩数据大小不同；港版头部 0x0C 字段有非零垃圾值（已尝试清零，无效）。

## 3. 最可能的原因（待验证）

- 游戏加载字库的方式与普通文件不同（例如：用 **固定文件 ID / 特定 binder / group loader**，或在补丁挂载前就完成字库加载），补丁 CPK 里出现同名字库条目会破坏这一加载路径（典型的可能是 name/ID 查找命中错误条目）。
- 官方 patch2/patch3 里**都没有字库文件**，从未触发该路径。

## 4. 后续可试方向（按性价比排序）

1. **给补丁 CPK 加 ID 表**：用 `cpkmakec -mode=FULL` 重建 patch2，把字库条目的 ID 设为 **data.cpk 里字库的 ID（34）**，其他条目 ID 也按 data.cpk 对应文件 ID 分配。如果游戏按 ID 查字库，就能命中正确的补丁字库（同时可能顺便解决“中文字库”问题）。
2. **字库条目换一个文件名**（如 `app_system/font/font_p5_cn.fnt`）放进 patch2：如果游戏不卡，说明是“同名条目”导致的问题；再配合 eboot 修改字体加载路径。
3. **修改更新版 eboot**：我们已具备离线解密工具链（pvsyfsparser 解 PFS 层 + `vitadecrypt` 解 SELF 段 + zRIF→klicensee），可以直接改 1.03 eboot 的挂载表/文件加载逻辑。
4. 稳定方案：2GB data.cpk（已验证可中文）或设备端合成安装器。

## 5. 本轮新增脚本

- `tools/build/build_patch2_nop3.py`：官方 patch2 + 非 P3 中文合并；
- `tools/build/build_patch2_fontonly.py`：官方 patch2 + 中文/日文字库对照包；
- `tools/build/build_patch2_controls.py`：官方内容重建 / 随机填充对照包；
- `tools/build/build_size_tests.py`：patch3 体积阶梯对照包；
- `tools/build/build_jpfont.py` / `build_fntfix.py` / `build_fntpad.py` / `build_font_tests.py`：字库对照实验包。
