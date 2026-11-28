# 小体积补丁尝试：mod.cpk（ModSupport）实验与结论

目标：不替换 2GB 的 `data.cpk`，只用一个小 CPK（约 24.5MB，305 个改动文件）覆盖游戏内容。

参考：社区 [zarroboogs/pXd-patches](https://github.com/zarroboogs/pXd-patches)（美版 P3D/P5D 的 Mod Support 补丁：给 eboot 挂载表增加 `mod.cpk` 项，游戏启动时额外挂载它）。

## 1. 日版补丁移植

日版 eboot（`eboot.fagdec.elf`）里的 CPK 挂载逻辑：

```
0x8117F1B6  函数：创建 binder → 循环挂载 CPK 列表
  0x8117F1D6  movw r0,#0xF7F4 ; movt r0,#0x8139  → r0 = 0x8139F7F4（挂载表）
  0x8117F1E4  r6 = r0 + 4        （表项名指针）
  0x8117F280  adds.w r6,r6,#0x104 （表项步长）
  0x8117F284  cmp r7,#2 ; blt 循环  （挂载 2 个 CPK）
表结构：{ 0x104 字节/项：i32 handle=-1; char name[256] }
  entry0: "vita.cpk" (0x8139F7F4)
  entry1: "data.cpk" (0x8139F8F8)
挂载路径格式：sprintf("%s%s/%s", "app0:", "/data", name) → app0:/data/<name>
```

移植做法（`tools/build_modsupport_eboot.py`）：

1. 在段 1 空区 0x814F7354 新建挂载表：`mod.cpk / vita.cpk / data.cpk`（三/四/六项变体都做过）；
2. 把 0x8117F1D6 的 movw/movt 改为指向新表；
3. 把 `cmp r7,#2` 改为对应项数；
4. 表项布局与步长保持 0x104 不变。

SELF 校验通过，实机 eboot 正常加载（中文 CONFIG 标签生效）。

## 2. 实测结论（重要）

| 实验 | 结果 |
|---|---|
| 挂载表 = [mod.cpk, vita.cpk, data.cpk] | 游戏正常运行，但全部为日文（mod.cpk 内容不生效） |
| 挂载表 = [mod.cpk, data.cpk]（去掉 vita） | 正常运行、日文 |
| 挂载表 = [data.cpk, mod.cpk]（交换顺序） | 同上，说明**不是挂载顺序/优先级问题** |
| 挂载表 = [mod_id.cpk, data.cpk]（FULL 模式，带原始 CPK 文件 ID） | 仍然日文，**不是文件名/ID 查找差异** |
| **探针测试**：用只有 10KB 的 `probe.cpk`（内含**故意损坏的字体文件**）替换 mod 槽位 | **毫无反应，游戏正常日文** → 游戏完全不读额外挂载 CPK 的内容 |
| 挂载失败探针（status==6 时死循环） | 用 [mod.cpk, data.cpk] 挂载时**没有**触发 → 额外 CPK 挂载**成功**（异步状态=2） |
| 把 `vita.cpk`（卡带已有文件）通过 rePatch 替换成小 CPK | 游戏**卡死** → 游戏只从自己注册的槽位读数据，替换已有槽位有效、缺内容会卡 |

补充：rePatch 源码（reDux0 `getNewPath`）确认重定向只检查 `ux0:rePatch/<TID>/` 下副本是否存在，**不要求卡带原文件存在**，所以 `app0:/data/mod.cpk` 的重定向本身没问题。

## 3. 结论与下一步假设

- `mod.cpk` **已被游戏成功挂载到 binder**，但游戏的文件查询路径**不会查询这个额外绑定**；
- 推测游戏在挂载后还会做一步「绑定注册/优先级设置」（`criFsBinder_SetPriority` 或 bind id 注册），未打补丁的额外绑定不在查询范围内；
- 下一步方向：
  1. 定位 `criFsBinder` 的优先级/注册函数（可尝试在 mount wrapper 0x81284710 → 0x812843CA 内部逻辑中找）；
  2. 或在挂载循环里给额外 CPK 调用 `SetPriority`（需要知道该函数地址与参数）；
  3. 若均失败，只能走「替换 data.cpk（2GB）」或「设备端合成安装器」路线。

## 4. 复现方法

1. `tools/build_mod_cpk.py`：用官方 `cpkmakec.exe`（CRI CpkMaker 1.36，Mod Compendium 自带）把 305 个改动文件打包成 `mod.cpk`（118.5MB → 24.5MB）；
2. `tools/build_modsupport_eboot.py first` 生成三挂载项 eboot；
3. 部署 `mod.cpk` 到 `ux0:rePatch/PCSG01030/data/mod.cpk`、eboot 到 `ux0:rePatch/PCSG01030/eboot.bin`；
4. 结果见上表。
