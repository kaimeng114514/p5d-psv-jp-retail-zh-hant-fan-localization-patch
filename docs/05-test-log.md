# 实机测试日志（2026-11-28/29）

环境：PS Vita（HENkaku，3.6x），插件 `nonpdrm` / `0syscall6` / `repatch_ex (rePatch reLoaded v2.1)`，后续测试过 `repatch.skprx (rePatch Redux0 v3.0) + reF00D`；
游戏：**日版卡带 PCSG01030**（Persona 5 Dancing Star Night），非数字版。

## 1. 关键结论汇总

| # | 补丁形态 | 实机结果 |
|---|---|---|
| 1 | `data.cpk` = cn3（港版中文数据合并，1.99GB），无 eboot | **剧情/菜单/教程全中文** ✅（动态文字因字库槽位问题乱码） |
| 2 | 同上 + 中文 eboot（文本补丁 + 重建 ctbl） | 数据中文 ✅；动态文字预期中文（后经 CONFIG 截图确认「台詞語音」「訊息推進」等中文标签生效） |
| 3 | 小补丁：eboot ModSupport（3 项挂载）+ `mod.cpk`（FILENAME 模式） | 启动正常，**全日本文** ❌ |
| 4 | 小补丁：hedge 4 项挂载（mod 前后各一） | 全日本文 ❌ |
| 5 | 小补丁：idhedge 6 项挂载（含 FULL 模式 + 原始 ID 的 mod_id.cpk） | 全日本文 ❌ |
| 6 | 2 项挂载 `[mod, data]` + 挂载失败探针（status6 死循环） | 未死循环 → **mod.cpk 挂载成功**（异步状态 2） |
| 7 | 探针 `probe.cpk`（10KB，内含损坏字体）替换 mod 槽位 | 游戏**无任何异常**、全日本文 → **游戏不查询额外挂载 CPK 内容** |
| 8 | 2 项挂载 `[data, mod]`、`[data, mod_id]`（交换顺序） | 仍全日本文 → 不是顺序/优先级方向问题 |
| 9 | 通过 rePatch 把 `data/vita.cpk`（卡带已有文件）替换为小 CPK | 游戏**卡死**（缺 vita 内容）→ 说明**替换已有槽位有效**、额外挂载无效 |
| 10 | 诊断 eboot：把代码 UDF/死循环放在数据段（不可执行） | 出现错误弹窗（误报，后改为 segment0 内空区修正） |
| 11 | 绝对路径挂载（`gro0:...`/`ux0:...` 直接路径，绕过 rePatch） | 卡死（CRI 不接受该路径形式或被 PFS 拒绝） |
| 12 | 2026-11-29：安装日版更新 1.02/1.03 后，测试 `patch1.cpk` 空槽（rePatch 与 `ux0:patch` 两种放法） | 游戏正常启动、**全日本文** → 1.03/1.02 eboot 不加载 patch1（或加载但优先级低于 data） |
| 13 | 把 `mod.cpk` 顶替官方 `patch2.cpk` / `patch3.cpk` | 卡死（官方补丁内容缺失或明文不被接受） |
| 14 | PC 离线解密官方 patch2.cpk + 更新 eboot（pkg2zip + psvpfsparser native F00D） | ✅ 成功：patch2 变明文 CPK（100 文件）、eboot 变明文 SELF、keystone 校验通过 |
| 15 | 合并版 `patch2.cpk`（官方 100 文件 + 我们 305 个中文文件，41.1MB）放入 `ux0:rePatch/PCSG01030/data/patch2.cpk`（reLoaded v2.1） | 卡死 |
| 16 | 同上，切换 rePatch **Redux0 v3.0 + reF00D** 后重启再试 | 仍卡死 |

## 2. 排查过程中的重要事实

- 卡带 `gro0:/app/PCSG01030/data/` 内确有 `data.cpk`（1,875,781,360 B）与 `vita.cpk`（1,454,198,192 B）；卡带还在 `gro0:/license/app/PCSG01030/` 带一个 512 字节 `.rif` 许可证文件；
- `eboot.bin` 补丁生效（CONFIG 显示中文标签），说明 rePatch + nonpdrm + 0syscall6 的 eboot 替换链路 OK；
- `mod.cpk` 挂载调用成功但不被查询（推断缺少 bind 注册/优先级补丁）；
- `probe.cpk` 里的坏字体完全没被读取 → 额外 CPK 内容对游戏不可见；
- 把 mod CPK 放在 `data/mod.cpk`（路径 `app0:/data/mod.cpk`）能被 rePatch 重定向（rePatch 源码确认不要求原文件存在）；
- 日版更新 1.02 与 1.03 的 patch2.cpk 完全相同（SHA256 相同），1.03 仅多 patch3 + 新 eboot；
- 更新 PKG 里的 `patch2.cpk`/`patch3.cpk`/`eboot.bin` 是 PFS 文件级加密；`pkg2zip` 只能解 PKG 容器，文件级解密需要 `psvpfsparser`（native F00D）+ base 游戏 zRIF；
- 解密后的官方 patch2 是普通 CPK（ID 0..99、100 文件），与我们的中文文件有 4 个重合（`data/msg.bin`、`mainmenu/commu/commu_ui_ef_221.bin`、`mainmenu/init_P3.bin`、`staff/staff_P5D.bin`）。

## 3. 最终可用方案（截至记录）

- **可用**：中文 `data.cpk`（1.99GB，合并港版数据 + 重建 ctbl + 中文字库）+ 中文 eboot（3.18MB）+ `self_auth.bin`；
- **不可用**：小 CPK 覆盖（额外挂载不被查询；明文 patch2 替换卡死），原因分别见 `docs/03` 与 `docs/07`；
- 若需“下载小”：只能做设备端合成安装器（下载 ~30MB，在 Vita 上把中文文件合并进卡带原版 data.cpk 的副本，占用 ~2GB 存储）。

## 4. 待办

1. 用 PC 端 FAGDec 处理解密后的更新 eboot（明文 SELF → ELF），改挂载表后重打包 —— 最有希望的小补丁路线（`docs/07` 第 6 节）；
2. 完善未翻译的 CONFIG 文本（如「ゲーム全般」「自動メッセージ送り」说明文字）；
3. 可选：写 Vita 端 VPK 安装器。
