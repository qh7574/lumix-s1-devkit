# 平台配置窗口：端点终于被内核看见（2026-12-05）

## 做了什么

在 `s1_pcie.c` 增加一个**默认关闭**的平台配置窗口（`S1_PCIE_CFG_WINDOW=1`）：

- 在物理 `0x400000000` 与 `0x410000000`（原厂 DTB `ranges` 的 parent 地址）各挂 4 KiB 内存区；
- 读写时从**客机自己编程的 iATU target** 解出 bus/devfn（`host->root.viewports[OUTBOUND][atu_viewport & 3].target`），再走 `pci_host_config_read_common` / `write_common`；
- 找不到设备返回 `~0`，与 QEMU 自带视图口一致；
- 带 `S1_PCIE_TRACE=1` 时打印每次访问（offset、size、devfn、返回值）。

窗口大小取 4 KiB 是因为内核只把 `where & ~3` 作为偏移传给 `readl`，bus/devfn 在 ATU target 里。

## 效果（`strict-cfgwin-trace-20261205-01`）

| 指标 | 加窗口前 | 加窗口后 |
|---|---|---|
| `other_conf_read_window` 命中 | 1 | **20** |
| 内核能否读到设备 | 否（全 1） | **是** |

窗口实际返回（节选，均来自 `S1_PCIE_CFGW` 日志）：

```
off=0x000 -> 0x00101b36     vendor 0x1b36 device 0x0010   ← NVMe
off=0x008 -> 0x01080202     class 0x010802（NVMe）+ rev 02
off=0x034 -> 0x00000040     capability list at 0x40
off=0x080 -> 0x00026010     MSI-X capability
off=0x010 -> 0x00000004 → 0xffffc004    BAR0 尺寸探测：64 位、16 KiB
off=0x03c -> 0x00000100     interrupt line/pin
```

即：**设备身份、class、能力链表、BAR 尺寸都由内核自己读出来了**，不再是之前那种"读回全 1、判定无设备"。

## 后续证据修正：资源已分配，存储初始化仍未闭环

本节旧结论“资源未分配”和“stage3之后客机坏状态”已撤回。后续`strict-cfgwin-live-20261205-02`的owner记录捕获了`pci_bus_size_bridges=1`、`pci_bus_assign_resources=1`、`pci_bus_add_devices=2`，原内核已将桥窗口分配到`0x400000000–0x4000fffff`、BAR0分配到`0x400000000–0x400003fff`。见[原始记录](../_scratch/strict-cfgwin-live-20261205-02/owner-wait-samples.json)。

`info pci`的not mapped和Command memory-enable=0不能单独否认资源地址分配；它们也不能证明原NVMe驱动已经probe。原厂`/dev/nvmd`、匹配op0x29及完整启动仍未验收。

E14对应的读取包含CPU3当前页表下Unmapped的内核VA，不应再用作客机wedge证据。高频内核探针和立即断言前置条件会影响墙钟预算，后续应以真实进度等待、降低观测开销并保留原失败回执；不能简单把超时归因为客机故障。续修源码、实际ARM红灯和仍未完成的验证见[AXI孔径续修记录](s1-pcie-axi-repair-2026-12-05.md)。

## 边界（重要）

- 这是**假设驱动的模型扩展**，不是与真机协议核对过的行为；默认关闭，只有显式 `S1_PCIE_CFG_WINDOW=1` 才生效。
- 关闭该开关时，PCIe 配置测试与 NVMe/MSI 探针**均通过**（`pcie-config-control-20261205-01`、`nvme-admin-control-20261205-01`），默认路径未改变。
- 窗口只覆盖 4 KiB，若客机改用完整 ECAM 偏移（bus/devfn 编码在地址里）会失效；当前内核不是这种用法。
- 交付物：`pcie-cfgwin-build-20261205-02/artifacts/qemu-system-arm`（`ee0c5db9…`）。

## 下一步

1. 先修复并验证按iATU类型路由的MEM/CFG孔径，避免BAR MMIO被当成配置访问；保留默认关闭。
2. 严格驱动在命令2后增加host-only进度等待，再执行封存命令3；原失败记录和新的请求依赖必须各自保留，不把原断言失败称为wedge。
3. 在全新运行验证原NVMe probe、`/dev/nvmd`、匹配op0x29零响应与原启动端点，之后做重复冷启动。资源分配已有证据，不再作为未完成步骤重复调查。
