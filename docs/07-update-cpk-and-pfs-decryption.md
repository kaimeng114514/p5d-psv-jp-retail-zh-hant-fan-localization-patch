# JP 日版更新（1.02/1.03）与 PFS 文件级加密/解密记录

记录日期：2026-11-29。这一轮查清了「日版官方更新 + patch CPK 机制」，并成功在 PC 上离线解密官方 `patch2.cpk` 与更新 eboot。

## 1. 日版游戏更新结构（PCSG01030）

NPS 数据库（`PSV_UPDATES.tsv`）中的日版更新：

| 版本 | PKG 大小 | 内容 |
|---|---|---|
| 1.01 | 3,223,616 | 仅 eboot/模块 |
| 1.02 | 23,310,608 | eboot + `data/patch2.cpk`（20,065,864） |
| 1.03 | 24,142,560 | eboot + `data/patch2.cpk` + `data/patch3.cpk`（829,568） |

关键结论：
- **1.02 与 1.03 的 patch2.cpk 完全相同**（SHA256 `F8478E7AC570A7DE36F2335516E611C598B576B6C07DEBE41D215EDCFC4E5947`）；
- 1.03 只是多了一个 `patch3.cpk` 和新 eboot；
- 更新 PKG 用 **base 游戏的 zRIF**（NPS `PSV_GAMES.tsv` 的 PCSG01030 行）即可解开 PKG 容器。

## 2. 更新文件是「PFS 文件级加密」

用 pkg2zip 解包更新 PKG 后：
- `sce_sys/param.sfo`、`changeinfo.xml` 等是明文（PKG 容器已解开）；
- 但 `data/patch2.cpk`、`data/patch3.cpk`、`eboot.bin` 仍是**随机字节**（熵 8.0，无 `CPK `/`SCE ` 头）——这是 PFS 的**文件级加密**（安装到 `ux0:patch` 后由系统在读取时解密）。

因此想要「合并自己的文件进 patch2」，必须先解密。

## 3. 离线解密（psvpfsparser 原生 F00D 模式）

使用的工具链：
- [pkg2zip 2.6](https://github.com/lusid1/pkg2zip)（解 PKG 容器）；
- [Vita3K/psvpfsparser](https://github.com/Vita3K/psvpfsparser)（Vita3K 分支，支持 **native F00D**，不需要联机 F00D 服务）；
- [KorewaWatchful/libzrif](https://github.com/KorewaWatchful/libzrif)（zRIF 解码）、libb64、zlib、OpenSSL 3；
- MSYS2 + mingw-w64 构建。

构建/解密步骤（本机已验证成功）：

1. pkg2zip 解更新 PKG：
   ```
   pkg2zip -x PCSG01030_update_1.03.pkg <PCSG01030 的 zRIF>
   ```
2. 给 Vita3K 的 psvpfsparser 写一个 CLI（本仓库 `tools/psvpfsparser_cli/main.cpp`），调用
   `execute(zrif, src_dir, dst_dir, F00DEncryptorTypes::native, ...)`；
3. 运行：
   ```
   psvpfsparser_cli <解包出的 patch/PCSG01030 目录> <输出目录> <zRIF>
   ```
4. 输出日志确认：
   ```
   Match found: ... eboot.bin
   Match found: ... data/patch2.cpk
   Decrypted: ... data/patch2.cpk
   keystone: matched retail hmac
   ```
5. 结果：`patch2.cpk` 变成明文 CPK（`CPK ` 头、TOC @0x810、100 个文件、ID 0..99），`eboot.bin` 变成明文 SELF（`SCE\0`）。

## 4. patch2.cpk 内容（解密后）

100 个文件，36.2MB 未压缩：
- `dance/field/*.GFS`、`dance/player/p3|p5/.../*.GAP`（DLC 角色模型/动作）；
- `data/msg.bin`；
- `mainmenu/init_P3.bin`、`mainmenu/commu/commu_ui_ef_221.bin`、`mainmenu/music_select/bg/bg_214.tga`；
- `staff/staff_P5D.bin`。

其中 4 个与我们的中文替换文件重合：`data/msg.bin`、`mainmenu/commu/commu_ui_ef_221.bin`、`mainmenu/init_P3.bin`、`staff/staff_P5D.bin`。

## 5. 合并版 patch2 与实机结果

**构建**（`tools/build_merged_patch2.py`）：
1. `cpk_extract.exe extract` 解密后的 patch2 → 目录；
2. 覆盖我们的 305 个中文文件；
3. `cpkmakec -align=2048 -mode=FILENAME` 重新打包（Compress）；
4. 得到 **41.1MB** 的 `patch2.cpk`（400 文件，135.5MB 未压缩）。

**部署**：放到 `ux0:rePatch/PCSG01030/data/patch2.cpk`（rePatch 重定向 patch 目录里的 patch2）。

**实机结果**：游戏卡死，无法进入（rePatch reLoaded v2.1 与 Redux0 v3.0 + reF00D 都试过）。

**结论**：>3.60 环境下，`ux0:patch` 里的补丁文件走 PFS 解密层；用明文 CPK 通过 rePatch 顶替 patch2 时会被当作加密数据处理（或被拒绝），导致挂载失败→卡死。
- 之前「把 patch2 换成小 CPK 卡死」也是同一原因，而不是缺少官方内容。
- Amicitia 的「解密 patch2 后放进 rePatch」方法可能只适用于 ≤3.60 或更旧的 rePatch 版本。

## 6. 后续可行方向（记录）

1. **改更新版 eboot**：现在我们已经能解出 1.02/1.03 的**明文 SELF**，可尝试用 `PSVita-RE-tools` 的 FAGDec（PC 端）把更新 eboot 解成 ELF，改挂载表（增加 mod.cpk 或调整 patch2 优先级），再用 self_auth 重打包 SELF（与 v1.00 中文 eboot 相同流程）。这是目前最可能让「小 CPK + 更新版游戏」同时成立的路线。
2. 或继续用「替换 data.cpk（2GB）」的已验证方案。
3. 或写 Vita 端安装器（下载小、设备上合成 2GB）。
