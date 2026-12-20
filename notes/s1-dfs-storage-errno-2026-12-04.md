# DFS 存储失败的实测 errno 链（2026-12-04）

## 结论

用"延迟安装"的 DFS 观察器（前 4 条封存命令完全不挂断点）抓到一次完整的失败路径。**op29 返回 `0xC201` 的直接原因是客机内两个打开失败：`/sys/bus/pci/devices/0000:01:00.0/device` 返回 ENOENT、`/dev/nvmd` 返回 ENXIO，重试 3 次后放弃。** 而 QEMU 侧拓扑是正确的（NVMe 就在 `bus 1 / dev 0 / fn 0`），所以问题在**客机根本没有完成 PCI 枚举**，而不是设备地址不对或 NVMe 驱动逻辑有误。

同时纠正此前记录中的一处错误：`/dev/pvc_pci_power` 实际是**打开成功**的（fd `0x10`），其 ioctl 也返回 0，不是失败点。

## 方法

`--dfs-trace-after N`：只有第 N 条封存命令跑完后，才通过一条**纯宿主侧**命令安装 DFS 观察器（不写客机内存、不改封存命令）。这样第 1–N 条命令的执行环境与"无追踪"对照完全一致，避免此前 `--dfs-trace` 从开机就挂断点导致 stage 3 前置条件被破坏的问题。

运行：`strict-dfs-after4-20261204-01`，`--dfs-trace-after 4`，PCIe + NVMe 端点，固定二进制 `867c8ebe…`。

| 阶段 | 结果 |
|---|---|
| 命令 1–4 | 全部通过（与无追踪对照一致） |
| 安装 DFS 观察器（宿主侧） | 通过，`DFS_TRACE_INSTALLED 3036` |
| 命令 5 | **通过** |
| 观测段 | `observed_failure`（`guest_error_report_or_matched_c201`） |

DFS 事件 43 条，全部命中且 `stock_code_matches=true`。

## 实测调用链

每个驱动操作重试 3 轮，每轮完全相同：

| 步骤 | 结果 |
|---|---|
| `open("/dev/pvc_pci_power")` | **成功**，fd `0x10` |
| ioctl on that fd | 返回 0 |
| `open("/sys/bus/pci/devices/0000:01:00.0/device")` | **失败** `r0=0xffffffff`，errno **2 (ENOENT)** |
| `open("/dev/nvmd")` | **失败** `r0=0xffffffff`，errno **6 (ENXIO)** |
| 3 轮后 `pci_storage_failure_exit` | 适配器返回 2 |

errno 不是推断：观察器在原 `__errno_location`（`0x410585c4`，与 libc 字节一致）处读取 `TPIDRURO + TLS 偏移`，两条记录的 `libc_code_matches_stock` 均为 true。

错误值向后传递（全部实测）：

```
device_backend_return      r0=0x7
mount_backend_return       r0=0x7
lower_error_return         r0=0x7
lower_operation_return     r0=0x7
normal_status_conversion   r0=0x7   r11=0xfffffffb
converted_status_return    r0=0x0   r11=0xc201
op29_dispatch_return       r0=0xc201
```

## 拓扑核对

在保留现场上只读查询：

```
info pci:
  Bus 0, dev 0, fn 0: PCI bridge 16c3:abcd
      secondary bus 1, subordinate bus 1
      IO [0x0000,0x0fff]  memory [0,0x01ffffff]  prefetch [0,0x000fffff]
  Bus 1, dev 0, fn 0: Class 0264, 1b36:0010
      BAR0: 64 bit memory (not mapped)
```

- 端点确实位于 DFS 期望的 `0000:01:00.0`，**不是**地址错位。
- **BAR0 未映射**，桥窗口仍是 QEMU 的初始默认值（`designware.c` realize 里的 dummy 值）→ 客机从未做过资源分配 → 枚举没有完成。
- `info mtree` 中**没有任何 ATU 出站视口区域**（`pcie.cfg*` / `pcie.mem*`）→ 客机从未编程 iATU → 没有任何通往 secondary bus 的配置访问通路。既然没有该通路，bus 1 的扫描必然失败，`0000:01:00.0` 也就不会出现在 sysfs。

## 边界

- 单次运行结论；未做重复验证。
- 观察器只增加停点，但任何断点都会让客机变慢；本次未用于跨配置比较，只用于取单次调用链。
- 尚未确定客机为何没有编程 ATU：可能是平台驱动在 `pvc03v_pcie_host_init` 某处提前返回，也可能是枚举前的前置检查不满足。内核侧控制流正在用 `s1_kernel_probe.py` 实测。
- 与真机行为的一致性未验证。
