# 电子说明书繁中化（可选组件）

日版卡带的电子说明书是 `sce_sys/manual/` 下的 PNG 页面（960×544，29 页）。
亚洲版（PCSH10109）自带官方繁中说明书页面，可以替换成繁中。

## 原理

rePatch reLoaded 支持替换 Vita 游戏的 LiveArea **说明书**（Manual 属它支持的
LiveArea 覆盖项之一）。说明书必须放在 **rePatch** 目录，放到 `ux0:/patch/` 无效：

```
ux0:/rePatch/PCSG01030/sce_sys/manual/001.png ... 030.png
```

- 游戏卡带原版页面不受影响，删除该目录即可回退
- 不要放 `param.sfo` 等其它 sce_sys 文件

## 步骤

1. 从亚洲版游戏数据中取出官方繁中说明书页面 29 张（`sce_sys/manual/001.png`～`029.png`；
   `09/` 子目录是韩文，不要用）
2. （可选）在开头加入自定义贡献页：本仓库提供了 `tools/make_manual_credits_page.py`
   生成 960×544 的 `001.png`
3. 若加页：原 29 页顺延为 `002.png`～`030.png`
4. 全部上传到 `ux0:/rePatch/PCSG01030/sce_sys/manual/`
5. 在 LiveArea 点说明书图标验证

> 注意：插入新首頁会让官方页面内部的页码索引（如「角色介紹 > 3」）整体错开一页，
> 属已知的小瑕疵。

## 说明

- 官方说明书页面属于游戏素材，本仓库不提供页面文件，请使用自己合法拥有的游戏数据
- 本仓库仅提供增页（`manual/001.png`，自制页面）与生成脚本
