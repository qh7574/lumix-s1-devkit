# NVMe admin DMA 与 MSI→GIC 首个通过检查点（2026-12-04）

## 结论

在固定二进制 `d7ef13f`（`pcie-model-build-20261204-01/artifacts-window-v2`）上，实际 ARM 探针首次完整通过：**NVMe Identify 经 DMA 回读、MSI-X → DesignWare MSI → GIC 352 投递与结束中断、守卫与合成介质不变**。回执 `_scratch/nvme-admin-control-20261204-05/report.json`，`passed=true`、`physical_flash_safety_verified=false`。

## 阻塞原因：三处都在探针侧，模型未改

首轮 `nvme-admin-control-20261204-01` 失败，初看像 MSI 未实现。逐项核对后确认是测试自身三处问题：

1. **MSI-X 表基址写错（决定性）**：探针其余所有 BAR0 访问都用 `0xc0400000`（CC、AQA、ASQ、ACQ、门铃都在此基址且命令确实执行），唯独 MSI-X 表用了 `0xc0404000`。表被写到错误位置，端点仍指向默认目标，MSI 自然不投递。改正为 `0xc0400000` 后 `DW MSI status=1`、`GICC_IAR=0x160(352)`、EOI 后清零，一次通过。
2. **MSI-X BIR 断言与自身算法矛盾**：原断言要求 `BIR==4`，但 QEMU nvme 的 `msix-exclusive-bar` 属性默认 `false`（`hw/nvme/ctrl.c:8960`），表在 BAR0+0x2000、BIR=0；探针自己的表地址计算也以 BAR0 为基。已改为 `BIR==0` 并注明依据。
3. **采样顺序**：原探针在敲门铃**之前**读状态却期望已挂起，随后又先写 EOI 再读 IAR（`0x7000200c` 是 `GICC_IAR`、`0x70002010` 是 `GICC_EOIR`）。已改为：敲门铃 → 有界轮询状态位 → 读 IAR → 以读到的值写 EOIR → 清状态位。

另删除了对 `0x830` 写 `0xffffffff` 作为"全清"的步骤：反汇编原内核 MSI 处理 `0xc01ae340` 可见它按位清除（`1 << bit` 逐位写回 `0x830`），从不写全 1。该写法只在"写 1 清除"模型下成立，而当前模型是异或；由于原厂驱动的逐位写法与两者等价，**没有修改 `hw/pci-host/designware.c`**，避免无证据地改动上游语义。

## 关键观测值（通过轮）

| 项 | 值 | 含义 |
|---|---|---|
| `0x50` | `0x2000` | MSI-X 表偏移，BIR=0（BAR0） |
| `0x58` | `1` | 门铃后 DW MSI 状态 bit0 置位 |
| `0x4c` | `0x160` | `GICC_IAR` 返回 352 |
| `0x54` | `1` | 中断应答位 |
| `0x5c` | `0` | EOI 后状态清零 |
| `0x48` | `0x11234` | 完成队列项（命令 0x1234 完成，相位位正确） |
| serial / vendor | `s1-synthetic-test` / `0x1b36` | Identify 数据经 DMA 正确回读 |
| `0x28` | `0x11c` | 越界写负测仍在原指令 abort（窗口修复保持有效） |

## 边界

- 端点身份 `1b36:0010` 与序列号是通用模型值，不冒充真机 CFexpress。
- 训练/复位 10us 延迟仍未按真机校准。
- 合成介质是新建 64MiB 空文件，不是原 NAND；`medium_unchanged=true` 仅说明本次未改写。
- 未涉及原 nvmd/DFS 开机路径，也未涉及刷写安全；`physical_flash_safety_verified` 保持 `false`。

## 下一步

按计划 `notes/plans/2026-12-04-s1-pcie-storage.md` 第 4 项：用同一固定二进制跑原内核 PCI 枚举与 nvmd/DFS 开机路径，核对匹配 op29 的终态响应是否由 C201 变为 0；随后复跑机型 94 项默认档回归。
