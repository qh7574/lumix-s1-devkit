# PCIe 配置窗口：ATU 已编程，但客机窗口落在 RAM（2026-12-05）

## 结论

**ATU 出站视口其实一直被正确编程，我上一轮"无任何 ATU 视口"的结论是错的**（原因：`info mtree` 里区域名是 `PCI Outbound Viewport 0 [CFG]`，我按 `pcie` 过滤，正好漏掉）。真正的阻塞点是：**客机用来做下游配置访问的窗口物理落在 RAM 里，和 ATU 窗口 [0, 0x0fffffff] 不重叠**，所以那些读从未进入 PCI 配置空间。

## 更正：上一轮的过滤错误

上一轮记录写"`info mtree` 中没有任何 ATU 出站视口区域（`pcie.cfg*`/`pcie.mem*`）"。实际名称由 `designware_pcie_viewport_name()` 生成：

```
"PCI %s Viewport %u [%s]"   →   PCI Outbound Viewport 0 [CFG]
```

用正确名称重查（`strict-window-probe-20261205-01`）：

```
0000000000000000-000000000fffffff (prio 0, i/o): PCI Outbound Viewport 0 [CFG]
0000000000000000-00000000ffffffff (prio -1, i/o): alias PCI Inbound Viewport 0 [MEM] @system ...
```

直接读 DBI 的 ATU 寄存器（`xp /4wx 0x7c1c0900` 起，偏移按 `designware.c` 定义）：

| 寄存器 | 偏移 | 值 |
|---|---|---|
| `ATU_VIEWPORT` | 0x900 | 0 |
| `ATU_CR1` | 0x904 | `0x4`（type = CFG0） |
| `ATU_LOWER_BASE` | 0x90c | `0x0` |
| `ATU_LIMIT` | 0x914 | `0x0fffffff` |
| `ATU_LOWER_TARGET` | 0x918 | `0x01000000` → **bus = 1** |

即窗口 base 0、长度 256 MB、目标是 bus 1，与内核想扫的 secondary bus 一致。

## 内核确实每次访问都重新编程 ATU

`dw_pcie_rd_conf`（0xc01ae614）的 other-conf 分支：

```
c01ae6a8  由 devfn/reg 组出 ATU target（bus 字段来自调用参数）
c01ae6d0  bl 0xc01ad36c          ; 编程出站 ATU
c01ae6d4  r0 = *(pcie + 0x20)    ; cfg0_base
c01ae6e0  r0 += (where & ~3)
c01ae6e8  bl readl
```

所以"客机从不编程 ATU"也是错的；每次下游配置访问都会编程一次。

## 真正的阻塞点：窗口物理地址在 RAM

在断点处读到的窗口基址（虚拟）与用 LPAE 页表走出来（TTBR0=0x82003000；`TTBCR=0xb5023500`，EAE=1、N=0）的物理地址：

| 字段 | 虚拟地址 | 物理地址 | 页表项 |
|---|---|---|---|
| `cfg0_base` | 0xc3000000 | **0x83679000** | `e1=0x80000082007003`、`l2=0x82007000`、`e2=0x83679003`（4 KB 页） |
| `cfg1_base` | 0xd4000000 | **0x836fc000** | 同上，`e2=0x836fc003` |
| 对照：内核代码 | 0xc0008000 | 0x82008000 | 2 MB 块，与线性映射一致 |

`0x83679xxx` 位于高 RAM 别名区（RAM 从 `0x80000000` 起、512 MB），**不在 ATU 窗口 [0, 0x0fffffff] 内**。于是每次 `readl(cfg0_base + off)` 读的是 RAM 内容，不是配置空间：vendor ID 读不成 `1b36`，`pci_scan_single_device` 认为那里没设备，`0000:01:00.0` 不会出现，DFS 随后 ENOENT/ENXIO，最终 `0xC201`。

## 内存布局对照（DT 与机器不一致）

从原厂 DTB 解出的 `/memory`：

```
memory@82000000  reg = <0x00 0x82000000 0x00 0x2000000>   ; 32 MB @ 0x82000000
memory@1F0000000 reg = <0x01 0xf0000000 0x00 0x8000000>   ; 128 MB @ 0x1F0000000
```

两点值得记下：

1. `va_cfg0_base` 的 PA `0x83679000` 距 `0x82000000` 只有 23.5 MB，**落在 DT 声明的 32 MB RAM 区内**——进一步支持"这个 VA 指向的是一张 RAM 后备页"，而不是真实 MMIO 窗口。
2. 客机编程的 ATU 窗口是 `[0, 0x0fffffff]`（256 MB），而 DT 声明的最低 RAM 在 `0x82000000`，二者**不重叠**。但我们的机器用 `-m 512M` 把 RAM 放在 `0x80000000` 起，且 `loader1.bin` 被放在物理 `0x0`——所以真要在这个窗口上放配置区，必须先解决与低地址装载镜像的冲突。

## 一个待解释的矛盾

客机把 ATU 窗口 base 写成 **0**，却在 VA 0xc3000000（PA 0x83679000）上做访问——两者本应对应同一个物理窗口。

静态可以确认字段身份：`dw_pcie_host_init`（0xc01ae750）里这段

```
c01aebb0  ldr r3, [r4, #0x20]     ; 已有 va 就跳过
c01aebb8  bne 0xc01aebf8
c01aebc0  ldrd r2, r3, [r4, #0x10] ; 物理基址（64 位）
c01aebcc  bl 0xc018dd8c            ; remap
c01aebd4  str r0, [r4, #0x20]      ; 存的是虚拟地址
```

说明 `+0x20` 是 **`va_cfg0_base`（虚拟）**，物理基址在 `+0x10`。此前把 `+0x20` 当"基址"读到的是 ioremap 的结果，不是平台给的物理地址。所以矛盾的正确提法是：`+0x10` 那个物理基址是什么、它是否落在 ATU 窗口内。

最可能的情形是：物理基址为 0（`ranges` 里没有 `config` 区，DT 只有 `elb/phy/blk/dbi`），ARM 对 `ioremap(0)` 不予真正映射，返回的是一张 RAM 后备页，于是配置读读到 RAM。这尚未验证。

## 访问那一刻的实测（`strict-atu-moment-20261205-01`）

在 `0xc01ae6d4`（ATU 已编程、`readl` 尚未执行）处同时读到：

| 项 | 值 |
|---|---|
| `cfg0_phys`（`pp+0x10`，平台给的物理基址） | **0x400000000** |
| `cfg1_phys`（`pp+0x28`） | **0x410000000** |
| ATU `viewport` / `cr1` / `cr2` | `0x0` / `0x4`(CFG0) / `0x80000000`(ENABLE) |
| ATU `lower_base` / `upper_base` | **`0x0` / `0x0`** |
| ATU `limit` | `0x0fffffff` |
| ATU `lower_target` | `0x01000000` → bus 1 |

并且 `info mtree` 里**机器在 `0x400000000` 上没有任何映射**（`0000000400…`/`0000000410…` 均无命中）。

于是出现一个必须如实记录的不一致：

- 平台/DT 把 PCIe 窗口放在 **0x400000000**（与 DT `ranges` 的 parent 一致），驱动据此 `ioremap`；
- 但 ATU 出站窗口被写成 **base 0**，覆盖 `[0, 0x0fffffff]`；
- 机器既没有 `0x400000000` 上的 MMIO，也没有覆盖该地址的 ATU 窗口。

三者互不相交，所以下游配置读不可能到达 PCI 配置空间。这不是"某个位写错"，而是**平台窗口在我们机器里根本不存在**。

## 更正（同上）

本文开头"`va_cfg0_base` 的 PA 是 `0x83679000`、落在 RAM 里"这句话，来自我自实现页表走查；而 `pp+0x10` 实测为 `0x400000000`，说明 ioremap 的**输入**是平台地址而非 0。两者不一致，最可能是我的走查在这个 VA 上不可靠（该 VA 可能是 vmalloc 区的别名页）。**结论应以 `pp+0x10`＝`0x400000000` 为准**，`0x83679000` 一说不应继续引用。

## 下一步（按代价）

1. 在模型里为 **`0x400000000`／`0x410000000`** 建立配置窗口（DT `ranges` 声明的 parent 地址），按 ECAM 方式从偏移解出 bus/devfn/reg，转发到根总线（可参照 `designware_pcie_root_data_access`）。
2. 用固定二进制重跑，判据是：`pci_scan_single_device` 能在 bus 1 读到 `1b36:0010`、BAR0 被分配、`info pci` 里 `0000:01:00.0` 出现。
3. 之后再谈 `/dev/nvmd` 与 op29 是否离开 `0xC201`。

## 边界

- 单次运行的寄存器与页表读数；未重复验证。
- 页表走法是手工实现（LPAE 两层 + 4 KB/2 MB 判定），已用内核代码段 `0xc0008000 → 0x82008000` 做过一致性对照，但仍是自实现，未与 QEMU 官方翻译交叉验证（`gva2gpa` 在此现场返回 `Unmapped`，未能用于对照）。
- `0x7c1c0000` 在该现场页表中为 fault——说明驱动访问 DBI 时用的是另一个上下文/映射，未深究。
