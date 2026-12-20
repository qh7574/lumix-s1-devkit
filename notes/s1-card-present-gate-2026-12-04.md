# ELB 0x47c 位语义：更正上一轮的"自清位"结论（2026-12-04）

## 结论（先更正）

上一轮把 `ELB 0x47c` bit0 当作"自清的训练请求位"，在训练完成时把它清零。**这个修正是错的**，它让原厂固件的 RC 访问全部被静默丢弃，枚举因此从未成功。真正的语义是：**bit0 必须保持为 1（卡在位），完成状态在 bit6**。

## 证据链（三条互相独立）

### 1. 两个 RC 访问器都以卡检测为前置门

原厂内核反汇编（镜像 `stock-kernel-uncompressed.bin`）：

```
pvc03v_pcie_readl_rc  0xc01af328
  push {r3,r4,r5,lr}
  bl   0xc01af9f8        ; chk_card_remove
  cmp  r0, #0
  popne {r3,r4,r5,pc}    ; 非 0 直接返回，读被丢弃、输出不写
  ...
pvc03v_pcie_writel_rc 0xc01af350   ; 同样先 chk_card_remove，非 0 则丢弃写
```

`chk_card_remove`（0xc01af9f8）：

```
if (global[0]==0) return 0;
if (global[4]==0) return 0;
r0 = ELB[0x47c]; if (!(r0 & 1)) return 1;      // 非 0 = 卡已移除
r0 = ELB[0x494]; return !(r0 & BIT(4));        // 非 0 = 卡已移除
```

即：**`0x47c` bit0 读到 0 ⇒ 之后每一次 DBI/ELB 访问都被丢弃**，而且不报错。

### 2. 运行轨迹直接印证

| 运行 | 模型 | ELB `0x494` 是否被读 |
|---|---|---|
| `strict-pcie-trace-live-20261204-01`（"自清位"之前） | bit0 回显 1 | **有**（`0x47c`/`0x494` 成对出现，约 490 次） |
| `strict-dfs-after4-20261204-01`（"自清位"之后） | bit0 被清零 | **一次都没有** |

`0x494` 只在 bit0==1 时才被 `chk_card_remove` 读取。修复后它彻底消失，说明门一直是关的。

此前把那 ~490 次交替读当成"内核在忙等 0x40"，是误读——那其实是每次 RC 访问各触发一次 `chk_card_remove`（读 0x47c，再读 0x494）。

### 3. 内核控制流证明枚举跑了但没找到桥

`strict-kernel-probe-20261204-02` 的实测命中（全部 `stock_code_matches=true`）：

| 函数 | 命中次数 |
|---|---|
| `dw_pcie_host_init` / `pvc03v_host_init` | 1 / 1 |
| `dw_pcie_setup_rc` | 1 |
| `pci_scan_child_bus` | 1 |
| `pci_bus_add_devices` | 1 |
| **`pci_scan_bridge`** | **0** |
| `update_msi_enable_ok` | 1 |

枚举流程走到了 `pci_scan_child_bus`，但**从未进入 `pci_scan_bridge`**——因为 bus 0 dev 0 的配置读返回了全 1（访问被丢弃，读结果未被写入），内核认为那里没有设备。没有桥 ⇒ 不会扫 secondary bus 1 ⇒ 不编程 ATU（`info mtree` 无任何出站视口） ⇒ BAR0 未分配 ⇒ `/sys/bus/pci/devices/0000:01:00.0` 不存在 ⇒ DFS 的 ENOENT/ENXIO ⇒ `0xC201`。

## 修正内容

`s1_pcie.c`：

- 训练完成时**置 bit6**，**不再清 bit0**（`0x47c` 读回 `0x41`）。
- 链路判定仍用内部 `training_complete`，不依赖 bit0。

## 与上一轮结论的关系

上一轮"链路修正后命令 1–5 全部通过、ELB 访问 502→12"被当作修复成功的证据。**其中"通过"是假通过**：RC 访问被丢弃后枚举不发生，也就不会触发原来第 3 条的崩溃。ELB 访问数暴减本身就是门关闭的症状，不是链路变好的指标。

仍成立的部分：`wait_linkup` 的慢路径确实要求 `0x47c` 读回 `0x40`，且它是 50 次重试后才走错误路径的兜底分支；正常路径由 `pvc03v_pcie_link_up`（`0x464` bit8）先行返回成功，不会进入该兜底。所以 bit0 保持 1 不违反正常路径。

## 修正后的实测结果

用 `pcie-cardfix-build-20261204-01`（`806d3822…`）重跑：

| 项目 | 修正前（bit0 被清） | 修正后（bit0 保持） |
|---|---|---|
| 配置/链路回归 | 通过 | **通过**（链路 0x0→0x100→0x0，NVMe/MSI 全绿） |
| ELB `0x494` 读取次数 | **0** | **246**（门打开） |
| `pci_scan_bridge` | 0 次 | **2 次** |
| `pci_scan_child_bus` | 1 次 | 2 次 |
| `info pci` 中桥 | secondary 1 / subordinate 1 | secondary 1 / subordinate **255**（客机写入了） |
| BAR0 | 未映射 | 仍未映射 |
| stage 3 | 通过（假通过） | **失败**（CPU3 不在 RTOS 入口） |

即：卡检测门恢复、枚举真的开始跑，但 **bus 1 的配置读仍然拿不到设备**：`other_conf` 只发生 1 次，BAR0 始终未分配，`0000:01:00.0` 仍不存在。

## 新证据：客机走的是 ECAM 式窗口，不是逐次 ATU 编程

反汇编 `dw_pcie_rd_conf`（0xc01ae614）可见其它总线（bus≠root）的读取分支：

```
c01ae6a8  汇编出 ecam 偏移 = (bus<<24)|(devfn<<16)|(reg&~3)
c01ae6d4  r0 = *(pcie + 0x20)      ; cfg0_base
c01ae6e0  r0 += ecam 偏移
c01ae6e8  bl  readl
c01ae6fc  r0 = *(pcie + 0x38)      ; cfg1_base（另一分支）
```

在 `0xc01ae6d4` 处实测到：

- `cfg0_base = 0xc3000000`（ioremap 后的内核虚拟地址）
- `cfg1_base = 0xd4000000`

**结论：内核期望存在一个已建立的配置窗口**（由 ATU 预先映射），随后直接用 `readl(基址 + ECAM 偏移)` 访问下游总线。QEMU 侧 `info mtree` 里没有任何 ATU 出站视口，说明该窗口从未建立，因此 bus 1 的 32 次配置读都落在未映射地址上，返回全 1，设备被判定为不存在。

设备树也支持这一点：`pcie0@7C1C0000` 的 `reg` 给出四个区域——`elb` 0x7c30c000/0x1000、`phy` 0x7f0f0000/0x4000、`blk` 0x7c015000/0x400、**`dbi` 0x7c1c0000/0x2000**。我们只映射了 DBI 的 0x1000，DT 声明的是 0x2000。

## 下一步（明确、可执行）

1. 在 `0x7c1c1000` 起补第二个 0x1000 窗口，并确认它是 iATU 寄存器文件（unroll）还是 ECAM 直通；内核里没有 `unroll`/`iatu` 符号，因此更可能是需要由 ATU 建立的窗口，而不是 unroll 寄存器堆。
2. 让 ATU 出站视口真正被编程：确认客机写入 DBI 0x900–0x9ff 是否到达模型（当前不可观测，`S1_PCIE_TRACE` 只记录 ELB）。
3. 只有在 `pci_scan_single_device` 能在 bus 1 读到 `1b36:0010` 之后，BAR 分配、`0000:01:00.0`、`/dev/nvmd` 才可能依次成立，op29 才会离开 `0xC201`。

## 更正（2026-12-05）

本文第 2 步的前提判断有误：`info mtree` 里**并非没有** ATU 视口，区域名是 `PCI Outbound Viewport 0 [CFG]`，当时的过滤串写成 `pcie` 才漏掉。视口一直被正确编程（base 0、limit `0x0fffffff`、target bus=1）。真正的阻塞点是客机配置窗口的物理地址落进了 RAM，详见 [PCIe 配置窗口](s1-pcie-config-window-2026-12-05.md)。

## 边界

- stage 3 的失败是**封存命令的前置条件**（要求 CPU3 停在 `0x11aa0`）与"枚举变慢"冲突，不是固件损坏；修好枚举后需要把该前置条件改成"等待到达"而不是"立即断言"。
- 探针仍存在同函数高频调用的噪声（`chk_card_remove` 292 次），但低频率点（host_init/setup_rc/scan_bridge/other_conf）的命中是可信的。
- 上述结论均来自单次运行，未做重复验证。

