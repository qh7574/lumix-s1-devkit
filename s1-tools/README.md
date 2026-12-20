# s1-tools — DC-S1 V2.40 第三方固件、卡引导插件与刷机安全门禁工具集

> [!CAUTION]
> ## **警告：本项目所有工具当前未完成，无实机测试**

## 目录结构

- `stage1-bootloader/`：DC-S1 V2.40 Stage-1 卡启动引导器（ABI 2.0，IEEE CRC32 + SHA-256，双点安全注入，4 场景 QEMU 回归）。
- `stage2-hook-sdk/`：Stage-2 动态 Thumb-2 Hook 引擎（强制 4B 对齐 SMP 原子写入、单调跳板池、15 区红线防火墙）+ `.s1p` 插件加载器 + `KEYMON.S1P`/`CHAIN.S1P` 示例插件。
- `updater-safe-gate/`：
  - `s1_upd_tool.py`：UPD-v2 AES-5 加解密、解包/重打包与 PC 严格审计（`SAFE TO FLASH`）。
  - `s1_safe_gate.c` / `s1_v24_gate_table.h`：机内 5,220 B Safe-To-Flash 硬门禁 v2（52/52 非 `program` 分区 SHA-256 锁 + 15 个零缺口保护区 + 12 项攻击拦截自测）。
  - `backup_plugin.c`：`BACKUP.S1P` v2（512 KiB 全 EEPROM 零 TOCTOU 流式快照 + 非破坏式保护 + CRC32/SHA-256 校验尾）。
- `reverse-utils/`：逆向与帧缓冲诊断脚本（`lumix_ram_dump.py`、`s1_qemu_framebuffer.py` 等）。
- `firmware/`（gitignored）：本地固件输入（`stock/`）与构建输出（`out/`，含实机拷卡目录 `out/sd_card/`；注意 `candidate_stage1_safe.bin` 仅限 QEMU，切勿直接用于真机）。

## 常用命令

```bash
# 一键编译 Stage-1 + Stage-2 + Safe-Gate v2 + BACKUP.S1P、跑 12 项宿主门禁拦截测试并导出实机拷卡目录
export S1_AES5_KEY="<32-hex-chars>"
python3 -B s1-tools/updater-safe-gate/build_safe_updater.py

# Stage-2 Hook 引擎宿主单元测试
gcc -O2 -Wall -Wextra -Werror -Is1-tools/stage1-bootloader -Is1-tools/stage2-hook-sdk \
    s1-tools/stage2-hook-sdk/test_s1_hook_host.c -o /tmp/test_s1_hook_host && /tmp/test_s1_hook_host

# 端到端 QEMU 联合验证（Safe-Gate v2 + 3 插件 + 512 KiB S1_BAK.BIN 写出校验）
python3 -B s1-tools/updater-safe-gate/verify_safe_updater_qemu.py
```
