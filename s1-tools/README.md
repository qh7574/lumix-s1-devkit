# s1-tools — DC-S1 V2.40 第三方固件、卡引导插件与刷机安全门禁工具集

> [!WARNING]
> **实验性硬件工具（风险自担）**
> - **已在 DC-S1 V2.40 实体机（exFAT 存储卡）验证通过**：加固版 `S1___V24.bin`（Stage-1 引导器 + 机内 Safe-Gate v2）刷入与冷启动、Stage-2 `S1_DK.BIN` 双校验加载与槽位解析、`BACKUP.S1P` 实机导出完整 512 KiB 原厂 EEPROM 备份（`S1_BAK.BIN`，524,352 B，CRC32 + SHA-256 全过）。
> - **尚未在实体机测试（目前仅 QEMU / 宿主通过）**：运行时 `.text` 动态热 Hook 插件（`KEYMON.S1P`、`CHAIN.S1P`）以及非法固件包的实机门禁拦截路径。
> - **务必注意**：`candidate_stage1_safe.bin` 仅用于 QEMU 仿真，**切勿直接作为物理 NAND 镜像刷机**；更换卡上 `S1_DK.BIN` / `.S1P` 后请**拔电池 5 秒以上冷启动**以清除 `dram_sleep` 内存状态。

## 目录结构

- `stage1-bootloader/`：DC-S1 V2.40 Stage-1 卡启动引导器（ABI 2.0，IEEE CRC32 + SHA-256，双点安全注入，支持 `dram_sleep` 暖唤醒复位，4 场景 QEMU 回归）。
- `stage2-hook-sdk/`：Stage-2 动态 Thumb-2 Hook 引擎（强制 4B 对齐 SMP 原子写入、单调跳板池、15 区红线防火墙）+ `.s1p` 插件加载器（按头部 `load_addr` 自动定位槽位并拒绝冲突）+ `KEYMON.S1P`/`CHAIN.S1P` 示例插件。
- `updater-safe-gate/`：
  - `s1_upd_tool.py`：UPD-v2 AES-5 加解密、解包/重打包与 PC 严格审计（`SAFE TO FLASH`）。
  - `s1_safe_gate.c` / `s1_v24_gate_table.h`：机内 Safe-To-Flash 硬门禁 v2（52/52 非 `program` 分区 SHA-256 锁 + 15 个零缺口保护区 + Channel-4 刷写门控 + 12 项攻击拦截自测）。
  - `backup_plugin.c`：`BACKUP.S1P` v2（Slot 2 @ `0x00E70000`，512 KiB 全 EEPROM 零 TOCTOU 流式快照 + 非破坏式保护 + CRC32/SHA-256 校验尾）。
- `service-unlock/`：原厂 V2.40 实体机首次服务模式（`PLAY + AF-ON`）跳过 ECDSA 验签与菜单置灰解锁工具（`s1_menu_unlock.py`、`s1_svc_write.py` 与完整操作说明，详见 [service-unlock/README.md](service-unlock/README.md)）。
- `reverse-utils/`：逆向与帧缓冲诊断脚本（`lumix_ram_dump.py`、`s1_qemu_framebuffer.py` 等）。
- `firmware/`（gitignored）：本地固件输入（`stock/`）与构建输出（`out/`，含实机拷卡目录 `out/sd_card/`；其中 `step2_card_plugins/S1_PLUG.LST` 默认仅启用零 Hook 的 `BACKUP.S1P`）。

## 常用命令

```bash
# 一键编译 Stage-1 + Stage-2 + Safe-Gate v2 + BACKUP.S1P、跑 12 项宿主门禁拦截测试并导出实机拷卡目录
export S1_AES5_KEY="<32-hex-chars>"
python3 -B s1-tools/updater-safe-gate/build_safe_updater.py

# 仅重新编译卡端 Stage-2（S1_DK.BIN）与示例插件（无需密钥、无需重刷机内固件）
python3 -B s1-tools/stage2-hook-sdk/build_stage2_bundle.py

# Stage-2 Hook 引擎宿主单元测试
gcc -O2 -Wall -Wextra -Werror -Is1-tools/stage1-bootloader -Is1-tools/stage2-hook-sdk \
    s1-tools/stage2-hook-sdk/test_s1_hook_host.c -o /tmp/test_s1_hook_host && /tmp/test_s1_hook_host

# 端到端 QEMU 联合验证（Safe-Gate v2 + 3 插件 + 512 KiB S1_BAK.BIN 写出校验）
python3 -B s1-tools/updater-safe-gate/verify_safe_updater_qemu.py
```
