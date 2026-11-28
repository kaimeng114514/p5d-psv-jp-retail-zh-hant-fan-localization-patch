# eboot 中文文本补丁与 SELF 重封装

## 1. eboot 结构（PCSG01030 日版）

用 FAGDec 导出（Vita 端或真机解密）：

```
eboot.bin          # 原版加密 eboot（作为 SELF header 模板 + 段压缩参数来源）
eboot.fagdec.elf   # 解密的 ELF（6,092,508 字节）
self_auth.bin      # 144 字节，rePatch 加载 eboot 时必需
```

解密 SELF 结构（从原 eboot.bin 读出）：

```
SceHeader (0x1000):
  magic 0x454353, version 3, sdk 0xC0, header_type 1
  header_len=0x1000, elf_offset=0xA0, phdr_offset=0xE0,
  section_info_offset=0x180（5 个 SegInfo × 32 字节）
  controlinfo_offset=0x230, controlinfo_size=0x2C0
ELF 段：5 个（type=1），zlib 压缩，alignment 0x800 对齐
```

## 2. 文本补丁

日版 eboot 内有两类中文替换目标：

1. **Shift-JIS 系统提示**（25 条）：如「ダウンロードコンテンツを確認中です。」→「下載内容確認中。」
   - 按 `cp932` 编码搜索原字符串，等长（或更短+补 0）替换；
   - 个别条目嵌有 UI 控制字节，用前缀定位到 NUL 结束。
2. **UTF-8 CONFIG 标签**（24 条）：如「セリフ音声」→「台詞語音」、「自動メッセージ送り」→「訊息推進」
   - 注意译文 UTF-8 字节数不得超过原字符串，超出会报错，需改写措辞。

注意：**日文原字符串必须原样保留在脚本里**（不能对日文部分做任何字符替换），否则会找不到对应消息。

## 3. SELF 重封装（p5d_inject 等价实现）

`tools/patch_jp_messages.py` 的 `build_self()`：

1. 从原 `eboot.bin` 复制 `SceHeader` 与 5 个 `SegInfo`（压缩/加密标志沿用原值）；
2. 把补丁后的 ELF 的 5 个段用 zlib level 9 重新压缩；
3. 保持原段的相对顺序与偏移，按 0x10 对齐重新排布（`header_len` 之后）；
4. 写回 segment table（offset/length/compression/encryption）、`self_filesize`/`elf_filesize`；
5. 拷贝 ELF ehdr 与 SELF program header 表；
6. control info：
   - type 4（ELF digest）：`co+16+0x14` 处写入 `SHA256(整个补丁后 ELF)`；
   - type 5（NPDRM）：`co+16` 起 0x80 字节清零。
7. 输出 `eboot_patched.bin`（约 3.18MB）。

参考实现：`p5d_inject.c`（本工程早期 PC 端工具）以及 PSVita-RE-tools/p5d_inject 的思路。

## 4. 校验（tools/validate_self2.py）

- 5 个段解压后与补丁后 ELF 逐字节一致；
- ELF ehdr / program header 表一致；
- control type4 digest = SHA256(补丁后 ELF)；
- control type5 NPDRM 全零；
- 文件大小字段 = 实际文件大小。

全部通过后，实机 rePatch 加载成功（CONFIG 显示「台詞語音」「訊息推進」等中文标签，证明 eboot 补丁生效）。

## 5. 运行环境要求

- rePatch **reLoaded**（`ur0:tai/repatch_ex.skprx`，本次使用 v2.1）或 reDux0（需确认 eboot 支持）；
- `nonpdrm.skprx` + `0syscall6.skprx`（解密 SELF 加载必需）；
- `ux0:rePatch/PCSG01030/eboot.bin` + `self_auth.bin` 同目录。

## 6. 已知坑

- 早期把诊断代码（UDF/死循环）写到 **数据段（不可执行）** 导致错误弹窗，误判为挂载故障；代码注入必须放在 segment0（RX）内；
- 修改 eboot 后 hash 变化属正常，重新校验 SELF 结构即可。
