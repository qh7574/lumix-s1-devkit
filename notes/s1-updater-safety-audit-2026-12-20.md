# S1 updater 实机安全审查

日期：2026-12-20
审查对象：`live@727094d`、`tools/s1_updater/` 及 `_scratch/s1-updater-proto/` 产物

## 结论

当前仓库不能批准任何自定义包写入实体 S1。审查结论为 **BLOCKED_FOR_PHYSICAL_FLASH**。现有结果只证明了若干宿主机检查、QEMU 模拟器运行和虚拟 FAT32 文件读回。它们没有证明实体机上的更新器、外部 MCU、NAND 写入顺序、断电行为或恢复路径安全。

实体机目前唯一可接受的刷写对象是从可信 Panasonic 来源取得的、未修改的官方包。自打包的 `S1___V24_STAGE1_SAFE.bin`、任何 `MC892.upd` 重命名包以及带 Stage-1/Stage-2/插件的卡都不得用于实体机。

## 阻断项

1. `build_safe_updater.py` 在 `0x00591700` 写入 `0xBF00`，关闭 ECDSA 分支，在 `0x003BD932` 写入 `0xBF00`，关闭版本递增限制。这是安全边界修改，不是安全验证。QEMU 通过不能替代实体机验签和回滚行为。
2. `s1_safe_gate.c` 对 accessory caller 和 Channel-4 blind-flash caller 直接跳过门禁。门禁本身不能保证所有进入这些路径的包都经过同样的红线检查。调用者身份只靠返回地址匹配，当前没有实体机动态证据证明该判定不可伪造或不会被异常调用复用。
3. PC validator 的 `SAFE TO FLASH` 只表示其实现的静态规则通过。它允许 `program` 核心分区发生大范围变化，并允许 ECDSA/version switch 处于补丁状态。这个 verdict 不能被解释为 Panasonic 签名有效、硬件兼容或可恢复。
4. Host harness 的 7/7 篡改拦截和 QEMU 报告属于软件模型测试。没有实体机原厂 updater 的零写入观测，也没有断电、卡错误、外部 MCU 与 lens FPGA 故障注入。
5. `BACKUP.S1P` 在 QEMU 虚拟 FAT32 盘写出 `S1_BAK.BIN` 并校验 CRC，只证明模拟 VFS 路径。没有证明实体卡、真实 VFS ABI、缓存刷新、文件系统错误和校准备份可恢复。
6. 当前分支 `live` 与 `main` 分离，工作区还有 B 线未提交修改。该状态不适合作为实体机刷写发布树。生成的 90 MB 包和 3 GiB 虚拟盘位于 `_scratch`，没有纳入可复核的发布清单。
7. `notes/s1-update-runbook.md` 含有直接写 RAM、跳过签名和菜单刷写步骤，并且文档自身写明真机 USB 枚举与菜单刷写仍未验证。它不能作为安全操作手册。

## 已做的只读复核

- `s1_upd_tool.py verify` 对自定义包返回 `SAFE TO FLASH`，但报告显示 `program_matches_stock=false`、ECDSA=`0xbf00`、version check=`0xbf00`。这正好说明 verdict 没有涵盖实体机签名和回滚安全。
- 单 bit `usbcharge` 篡改包被拒绝，官方原包通过。这个结果只覆盖实现中列出的规则。
- `verify_safe_updater_qemu_report.json` 显示虚拟盘写入统计和 `S1_BAK.BIN` CRC 一致。报告没有实体机证据。
- `git status` 显示 B 线七个文件仍为 dirty，未触碰这些文件。

## 放行前必须补齐

- 恢复到以官方未修改包为唯一刷写基线，撤销或隔离所有关闭 ECDSA/版本门的路径。
- 删除或禁用 Channel-4/accessory 直接 passthrough，改为同一套严格校验，且对 caller 身份做不可绕过的验证。
- 为每个会写 NAND、EEPROM、MCU 或 FPGA 的路径建立明确的拒绝默认值、长度/范围检查、掉电策略和可证明的恢复流程。
- 在不接实体机的前提下，先完成静态审计、仿真器负控、故障注入和可重复构建。任何“QEMU PASS”只能标为模拟器结果。
- 发布前生成独立 manifest，列出所有输入、SHA-256、构建器版本、工具链版本和产物来源。当前 `_scratch` 产物不能直接发布。

在上述条件完成前，任何要求“确保实机安全刷写”的结论都应判为未满足。