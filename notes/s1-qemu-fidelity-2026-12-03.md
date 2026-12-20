# S1 QEMU 仿真边界与 NAND 写擦修正（2026-12-03）

目标仍是能检验自定义固件的 S1 模拟器，并服务于 NAND 永久底座 + SD 插件架构。原厂固件通过一个启动停点不等于硬件高保真或移植完成。

## 工作区与并行现场

本轮开始时工作区已有未提交的 CPU、PHY、NAND、图形工具和交接记录改动。保留这些改动。WSL 中另一运行现场使用 `s1_live_gui.py`，持有 `advance-d4be0-serial.lock`；本轮未连接其 GDB/QMP、未暂停/继续/终止该 VM，也未重建或替换其 `/root/s1/qemu-install` 二进制。

隔离构建、脚本、合成 NAND、VM 输出和验证记录统一位于 [`_scratch/qemu-nand-fidelity-20261203/`](../_scratch/qemu-nand-fidelity-20261203/)。E 盘 DrvFS 不支持所需符号链接，因此隔离构建使用该目录内的 `linux-build.ext4`，临时挂载到同目录的 `linux-build`，完成后卸载。失败的第一次普通目录构建保留原日志；它不代表源码编译失败。

## 这次修改解决的问题

[`s1_nand.c`](../_scratch/qemu_harness/s1_nand.c) 的可写路径原先把每次 program 当作覆盖赋值：短写还会把未提供的尾部字节恢复为 `0xFF`。这可能让遗漏 erase 的自定义固件在模拟器上错误通过。

修正后：仅对已提供的 stream 字节执行 `old & incoming`，未写字节保留旧值，四个 quarter 之外的 BCH 间隙不变；原有 block erase 才能恢复已编程位。此做法也与本轮 QEMU 源码快照 `hw/block/nand.c` 的 `nand_blk_write_*` 使用 `mem_and` 的通用 NAND 模型一致。这里没有新定义 S1 芯片的 program 次数限制、ECC 算法、忙时序或磨损模型。

控制器命令 `0x100` 现在丢弃尚未提交的写缓冲，避免 reset 之后的 status/commit 将旧数据意外写入 flash。原有 boot 读 FIFO 的兼容保留规则不变。默认只读行为不变；输入 NAND 文件不会被写回。可写后备数据仍只存在于当前 VM 的 RAM，尚无跨 VM 的持久化 NAND 层。

## 已完成的隔离构建与启动兼容复验

QEMU 9.2.4 完整编译成功（1778/1778）。本轮可执行文件：[`artifacts/qemu-system-arm`](../_scratch/qemu-nand-fidelity-20261203/artifacts/qemu-system-arm)，为 WSL/Linux x86-64 可执行文件。SHA-256：`a41feee0c87f2efd73acbade9b02dee3c3b2d2a4ac9b0b9eea82664e35f6da67`。它是独立候选，没有替换共享安装。

新旧二进制均通过三个原有检查：`s1nand_test.py`、`s1nand_machines.py`、`s1_boot_test.py`。旧脚本仅在临时副本中重定向固定输出路径，原始测试文件未改写。本轮没有把这些结果称作重跑完整的 6/6 套件、4/4 回归。

新二进制只预载原厂 loader1，由原厂代码自然载入主程序。在 PC `0x130004` 对 RAM `[0x130000,0xF50000)` 的 14,811,136 字节逐字节比对成功；RAM 与 `03_program.bin` 的 SHA-256 同为 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`。随后 core 2 到达 `eglInitialize`，并在入口 LR 对应返回地址 `0xFAEB60` 读到返回值 `1`。期间未注入 IRQ、未修改 guest 指令或寄存器；仍明确启用了既有 PHY/APU fixture、ADC11=768 和 SPI 开放总线假设。

验证前后，输入 NAND 的 SHA-256 和共享安装 QEMU 的 SHA-256 均保持不变。详细结果见 [旧二进制基线](../_scratch/qemu-nand-fidelity-20261203/baseline-compat-03/verification.json) 和 [新二进制复验](../_scratch/qemu-nand-fidelity-20261203/candidate-compat/verification.json)。

重新运行隔离启动复验时，使用一个未存在的新 label：

```bash
cd /mnt/e/Project/S1
python3 _scratch/qemu-nand-fidelity-20261203/verify-isolated.py \
  --qemu /mnt/e/Project/S1/_scratch/qemu-nand-fidelity-20261203/artifacts/qemu-system-arm \
  --label candidate-compat-repeat-01
```

此 smoke 以原厂 program 为比对基准，并不是任意自定义固件的通用通过标准。

## 当前必须保留的仿真边界

- 原厂 loader1 → loader2 → loader3 → program 已有自然执行和完整 program RAM 比对证据。当前 RTOS 底座仍是 `s5-rtos`，不能仅改名称便称作已验证的 S1 SoC。
- DDR/PHY 的通过窗口与 ACK 含 fixture；`physical_training_proven=false`。APU fixture 校验固定原厂代码哈希并发布引导 ABI，没有执行 DSP 算法。
- CPU 研究补丁包括 VFP、alignment 和异常返回 T 位方面的兼容处理，不能把它们等同于原始 Cortex-A7 行为。
- `S1_NAND_BOOT=1` 的默认 READ PAGE 兼容路径仍由两个既有 guest PC 范围决定是否清 row bit6；这不是已确认的芯片寄存器契约。为搬移后的自定义固件提供了显式选项 `S1_NAND_FORCE_PHYSICAL_ROWS=1`：在调用方明确设置时，对已配置 NAND 容量内的 row 保留 +0x14..+0x16 寄存器中的 bit 6，不改变默认原厂启动路径。本轮不承诺任意 24-bit 越界 row 的读取语义正确。该选项验证的是当前模型行为，不证明真实芯片 plane 语义。详见下文的同指令流 MMIO 对照。
- 图形现场的持久化记录证明 `eglInitialize` 返回 1。记录中已见创建窗口表面和 `eglMakeCurrent` 调用入口，但尚无可复核的首个 GL 绘制/`eglSwapBuffers` 成功返回和原厂首帧像素。


## 新增 NAND program/erase MMIO 红绿回归

`_scratch/qemu_harness/s1nand_program_test.py` 是无编译器依赖的裸 ARM guest 回归：guest 通过 `0x70021000` 发命令、写入并从数据口读取四个 520-byte quarter；QMP `pmemsave` 另核对完整 1 MiB RAM-backed flash。输入镜像/guest 数据/向量的 SHA-256 前后不变，且脚本拒绝覆盖已有输出目录。测试固定在 `0x264000` 执行，以符合当前源码已有 physical-row PC 区间，故并未验证搬移代码后 boot-loader plane-hint 的通用行为。

测试覆盖重复 program 按位 AND、全 `0xFF` 写不能恢复 0、partial 540-byte stream 保留未写尾部/OOB/BCH gap、`0x100` 丢弃未提交 buffer（`S1_NAND_BOOT=0/1`）、64-page erase 边界与 bad marker、只读 program/erase、越界 program 和不完整末端 erase block 的 status/error 及无越界破坏。BCH 断言只验证字节保留，不是 ECC 计算验证。

旧二进制的独立 suite `_scratch/qemu-nand-fidelity-20261203/baseline-tests/report.json` 为预期红灯：两个 writable boot 模式各失败 6 项语义断言，readonly 通过；两次完整 backing dump 各有 6,161 字节不符。候选 `_scratch/qemu-nand-fidelity-20261203/candidate-tests/report.json` 三次独立 VM（writable boot0、writable boot1、readonly boot0）全部通过：51/51 checks、88/88 quarter 检查；两次 writable dump 均与期望逐字节相同（0 mismatch）。两个 report 记录的输入 hash 均不变；旧安装二进制 SHA-256 前后仍为 `3cb43077875836db689af488e74f819595d3c11d11f6e18a38cb916922032560`，候选仍为 `a41feee0c87f2efd73acbade9b02dee3c3b2d2a4ac9b0b9eea82664e35f6da67`。guest 完成标志和 park PC 检查通过；报告中的 QEMU 子进程 exit code `-9` 是 qarm 清理私有 VM 的结果，不是 guest 断言失败。

复现（WSL Ubuntu-24.04；运行前确认输出目录尚不存在，脚本也会拒绝覆盖）：

```bash
cd /mnt/e/Project/S1
S1_NAND_STRICT=1 S1_NAND_DUMP=10 S1_TEST_INHERITED=discard-me python3 -B _scratch/qemu_harness/s1nand_program_test.py --qemu /root/s1/qemu-install/bin/qemu-system-arm --out _scratch/qemu-nand-fidelity-20261203/baseline-tests
# 退出 1：预期红灯
S1_NAND_STRICT=1 S1_NAND_DUMP=10 S1_TEST_INHERITED=discard-me python3 -B _scratch/qemu_harness/s1nand_program_test.py --qemu /mnt/e/Project/S1/_scratch/qemu-nand-fidelity-20261203/artifacts/qemu-system-arm --out _scratch/qemu-nand-fidelity-20261203/candidate-tests
# 退出 0：候选通过
```

这仍只验证当前 `s1-nand` QEMU MMIO 模型和 1 MiB 合成镜像，不代表真实 NAND 芯片的 ECC、忙时序、磨损、保持性或耐久性，也不代表完整 SoC/固件验证。六个测试 VM 使用各自私有端口；未接触另一个 agent 的图形现场、QMP/GDB、串行锁或共享构建/安装。

## 新增可选物理行读页模式

当前已有 loader1 兼容路径会按 guest PC 判断 READ PAGE 的 row bit 6 是否为 plane hint。为了让搬移到其他地址的自定义 guest 可以选择按寄存器里的页号原样读页，设备新增环境开关 `S1_NAND_FORCE_PHYSICAL_ROWS=1`。它只覆盖 `S1_NAND_BOOT=1` 的 PC-window 兼容变换；不启用时，旧默认行为不变。这个开关是显式的 host 侧测试配置，不是固件设置的 NAND 寄存器，也不构成真实芯片 plane 语义的证明。

裸 ARM 回归 [`s1nand_row_address_test.py`](../_scratch/qemu_harness/s1nand_row_address_test.py) 用**同一份 guest 指令字节**分别放在 `0x00100000`（窗口外）和 `0x00264000`（窗口内），经 NAND MMIO 读取 row `0、63、64、65、127`，每页从 guest 数据口读回 4 个 quarter，并用 `pmemsave` 交叉检查 backing 未变化。旧版基线报告 [`row-address-baseline-v2/report.json`](../_scratch/qemu-nand-fidelity-20261203/row-address-baseline-v2/report.json) 在默认模式显示窗口内与窗口外不同：窗口外 `64/65/127` 读成 `0/1/63`；开启物理行模式时相同断言失败。候选 [`row-address-candidate-01/report.json`](../_scratch/qemu-nand-fidelity-20261203/row-address-candidate-01/report.json) 中四组情形全部通过，四个 quarter 比较全部为真（20/20 each）；默认窗口外映射仍是 `0/1/63`，启用开关后恢复 `64/65/127`。镜像 hash 未变；四组使用相同 guest stub SHA-256 `f9c91e1a0865adc907feb7ce7349da5e285db405bc0fb41749b6e8487f95c23a`。

新候选是 QEMU 9.2.4 的隔离增量构建 [`row-address-candidate-01/qemu-system-arm`](../_scratch/qemu-nand-fidelity-20261203/artifacts/row-address-candidate-01/qemu-system-arm)，SHA-256 `ca087848caf09d9e9df0f5b0865a958e2a59c525f8d6cda83358e00acc527c18`。新候选额外通过既有三项 NAND/boot 检查和自然启动 smoke，见 [`candidate-row-physical-compat-01/verification.json`](../_scratch/qemu-nand-fidelity-20261203/candidate-row-physical-compat-01/verification.json)；它仍启用了既有 PHY/APU fixture，不能解释为完整高保真/完整相机启动。又以该候选重跑 NAND 写擦回归，见 [`candidate-row-program-01/report.json`](../_scratch/qemu-nand-fidelity-20261203/candidate-row-program-01/report.json)，3/3 VM 及 51/51 checks、88/88 quarter 检查通过。

复现物理行对照（WSL Ubuntu-24.04；输出目录必须为新路径且脚本拒绝覆盖）：

```bash
cd /mnt/e/Project/S1
python3 -B _scratch/qemu_harness/s1nand_row_address_test.py \
  --qemu /mnt/e/Project/S1/_scratch/qemu-nand-fidelity-20261203/artifacts/row-address-candidate-01/qemu-system-arm \
  --out _scratch/qemu-nand-fidelity-20261203/row-address-repeat-01
```

默认 loader1 PC 兼容仍依赖两个观测到的 guest 地址窗；当自定义固件使用此物理行模式时，调用方必须显式设置 host 环境变量，不能把它当作由硬件寄存器自动检测出的模式。后续仍需获得真实硬件/更多独立固件证据，确认 plane-hint 的通用规则，再决定是否能取消 PC 特判。

## 独立审阅与收尾范围

本里程碑限定为已配置 NAND 容量内的 bit 6 物理行选择与显式 PC-independent 读取。独立只读审阅未发现阻塞此范围的 Critical/Important 新问题。四个实际情形为 boot0 窗口外、boot1 窗口内默认、boot1 窗口外默认、boot1 窗口外 force；未单独运行窗口内 force，不能把报告表述为完整的 2×2 开关/地址组合。

审阅另指出旧模型已有的越界边界错误：[`s1_nand.c`](../_scratch/qemu_harness/s1_nand.c) 的 FIFO/blk_off 是 `uint32_t`，READ PAGE 与后续 quarter 路径的 `page * 2112` 先按 32 位计算。row `2,033,602` 的真实 byte offset 是 `4,294,967,424`，截断后为 `128`；在 1 MiB backing 下可能读取低地址数据，而非 `s1_nand_flash_byte` 为越界地址定义的 `0xFF`。这是源码与整数算术核对所得，尚未新增高 row 的 guest-MMIO 实测；本轮保留实现和原始测试证据，将此项作为下一次独立改进的候选，不宣称全 24-bit 值空间正确。

收尾文档修改明确了上述覆盖范围与遗留边界，并删除了物理行复现命令的两个多余反斜杠；用 Bash 中的 `python3` 命令替身验证修正前失败、修正后两段复现指令均完整传参，没有启动测试或 VM。设备源码和两个 NAND 回归脚本未变，不为文档修改重建相同二进制。新的静态检查、原始行读回产物核对、忽略规则和只读进程/哈希快照保存在 [`row-closeout-20261203/`](../_scratch/qemu-nand-fidelity-20261203/row-closeout-20261203/)。
