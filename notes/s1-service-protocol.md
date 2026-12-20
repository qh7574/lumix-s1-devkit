# DC-S1 服务模式 USB 协议 · 阶段 0 记录

> 状态：**传输层与指令集已确认（间接证据充分），服务端实现位置已排除到"不在 Linux 用户态"**。
> 尚未完成：S1 program 明文 / S1 AES key / 0x5C 处理器在 RTOS 中的具体代码。
> 本文所有"已确认"均标注证据来源；标注"待验证"的必须实机跑过才能写进结论。

---

## 1. 设备与端点

| 项 | 值 | 来源 |
| --- | --- | --- |
| VID:PID | `04DA:2370` | 实机（S1 与 S5 相同） |
| 接口类 | `FF / A0 / B0`（厂商自定义） | S1 服务模式 RAM `0x83608C00` 配置描述符实测 |
| 配置描述符 | `09 02 27 00 01 02 00 C0 01` + `09 04 00 00 03 FF A0 B0 00` | 同上 |
| 端点 | `0x01` bulk OUT 512 / `0x81` bulk IN 512 / `0x82` interrupt 64 | 同上（与 S5 实机一致） |
| Linux 侧 | `usbd` 用 FunctionFS 暴露 `/dev/ttyGS`，并自己提供上述描述符 | `_scratch/s1rfs2/usr/pvc/bin/usbd` 内嵌 `09 04 00 00 03 FF A0 B0 00`（文件偏移 0xE148） |

**门铃**：每次传输前 `bmRequestType=0x40, bRequest=0x00, wValue=0, wIndex=0`（0 长度），
写完帧后 `wIndex=1`；读回复时 `wIndex=1` 再取数据。
参考实现：`_scratch/upstream/Lumix_Tool/tools/s5svc.py`（WinUSB via ctypes，最完整）、
本地 `tools/lumix_ram_dump.py`（pyusb，已可在 S1 上用）。

---

## 2. 帧格式

### 2.1 小块帧（16 字节，`0x35/0x38/0x75/0x9B/0x9C`）

```
[0]=0x08  [1]=0x00  [2]=0xFF  [3]=opcode  [4:8]=参数(LE)  [14]=sum([1:14])&0xFF  [15]=0
```

`0x38`/`0x35` 还会用 `[6]` 当区域/选择字节（`0x38` 的 area 默认 `0x20`）。

### 2.2 块读帧（1030 字节，`0x5C`）

```
[0]=0x01  [1]=0x00  [2]=0xFF  [3]=0x5C  [4:8]=起始地址  [8:12]=起始地址+0x400
[1028]=sum([1:1028])&0xFF  [1029]=0
```

### 2.3 回复

先读 1 字节"类型"（必须等于请求的 `[0]`），再读正文：

| 请求 | 正文长度 | 正文 `[3]` | 数据位置 |
| --- | --- | --- | --- |
| `0x5C` | 1030 | `0x05` | `[4:1028]`，共 1024 字节 |
| `0x9C` | 16 | `0x01`（且 `[4]==0x00` 表示成功） | 无 |
| `0x38` | 16 | `0x36` | `[4:6]` 为 2 字节 |
| `0x9B/0x75` | 16 | `0x36` | `[4:6]` |

> 注意：`0x5C` 回复里 `[3]` 是 `0x05` 而不是 `0x5C`，且回复自带 `[1028]` 校验和——旧脚本里"读不出"多半是只读了 1 次或漏读类型字节。

---

## 3. 指令集（以 S5 实机验证过的为准）

| opcode | 语义 | 参数 | 说明 |
| --- | --- | --- | --- |
| `0x35` | 索引缓冲读（2 字节） | `[4:6]`=index，`[6]`=selector | GX9 时代指令，S5 上 selector `0x20`/index 0 返回 `3067` |
| `0x38` | 设置区字读（2 字节） | `[4:6]`=index，`[6]`=area(0x20) | S5 index `0x3F80..0x3F8F` 返回机型 ASCII 串 |
| `0x75` | RAM 相对字读（2 字节） | `[4:8]`=index | 地址 = base + 2*index，**base 未知**；上游标"可能卡死某些机身" |
| `0x9B` | 绝对地址字读（2 字节） | `[4:8]`=addr | 只读，风险最低 |
| `0x5C` | 绝对地址块读（1 KiB） | `[4:8]`=addr（需 1KiB 对齐） | **S1 上已实测可用**（已 dump 71MB） |
| `0x9C` | 绝对地址半字写 | `[4:8]`=addr，`[8:10]`=u16 | 唯一已知写指令；无 flash 擦写原语 |

来源：`_scratch/upstream/Lumix_Tool/tools/s5svc.py` 的 `READ_OPCODES = {0x35,0x38,0x5C,0x75,0x9B}`
与 `notes/STATUS.md`（"probe-zero 返回 `01 00 FF 05` 成功头，块读处理器存在"）。
**这基本上就是阶段 0 想要的 opcode 语义表**——但没有 flash 读/写/擦除，也没有"NAND 直读"。

### 3.1 已在 S5 program 明文里核到的编译痕迹

`cmp #imm` 立即数扫描（修正字节序后，S5 program 明文 16.6MB）：

| imm | ARM 命中 |
| --- | --- |
| `0x35` | 6 |
| `0x38` | 19 |
| `0x5C` | 28 |
| `0x75` | 11 |
| `0x9B` | 13 |
| `0x9C` | 14 |

但**没有任何 256 字节窗口内聚齐 ≥3 种**（聚簇检测 0 命中）→ 分派不是一条 `cmp` 长链，
更可能是"指令族高位/低四位查表 + 跳转"，或每个 opcode 在独立函数里。
`0x406`（1030）与 `0x400` 作为 `movw`/字面量在 program 明文里也没有被引用——
说明 1030 这个数是**发送端**（Linux/usbd）定的，接收端按"类型字节 + 长度"处理。

---

## 4. Linux 侧为什么找不到处理器

| 证据 | 结论 |
| --- | --- |
| 全 rootfs 只有 `usbd` 打开 `/dev/ttyGS`，且有 `USBD_cdc_bulk_in/out`、`ep%d`、`usbd_icomm_read_thread` | 收帧的是 usbd |
| `usbd` 内**无** `0x5C/0x9C` 常量（12700 行反汇编，`_scratch/usbd_ann.txt`） | 它不解析 opcode |
| `usbd` 的 ICC 读包装 `0x197C4`：`cmp r2,#0x80 / movge r2,#0x80` | 单次 ICC ≤128 字节，装不下 1030 字节帧 |
| `usbd` 用 `pvc_mem_open(2)`+`pvc_mmap` 维护 2 个物理内存映射槽 | 1024 字节载荷走共享/DMA 内存，不走 ICC |
| `usbd` 链接 `libDFSLib`（`DFSLib_DeviceSectorRead/Write`） | 扇区读写在库内部，走另一条通道 |
| `usb_mem.ko` 只有 0x130 字节代码：`0x10000000` 分配 `kmalloc(0xd0)` 返回 `ptr+0x81000000`，`0x10000001` 释放 | 只是 DMA 缓冲分配器，不是协议 |

→ opcode 的真正执行者在 RTOS（CPU0–2，`program`）或某个裸机协处理器，
Linux 侧只是"把 16 字节帧转发出去、把回复读回来"。

---

## 5. S1 服务模式 RAM 现状（已 dump 的部分）

| 区间 | 内容 | 备注 |
| --- | --- | --- |
| `0x00000000` | 376 字节 ARM 引导桩（`f10c00c0`…CP15 cache/MMU 设置+跳转），之后全 `0xFF` | `_scratch/s1ram/boot_0x80000000.bin` 的 0x0–0x178 |
| `0x00000800` | DTB（FDT，0xF9B=3995 字节，`panasonic,pvc03v`） | 与容器组件的 dtb 不同源 |
| `0x06280000` | **`0xFF`（program 不在）** | 交接文档已记，实测复现 |
| `0x20000000` | 4MB 高熵数据（无 S 盒、无 UPD 结构） | `ram_20000000_4m.bin` |
| `0x80000800` | 同上 DTB（缓存别名） | `dtb.bin` |
| `0x80400000` | rfs1 squashfs（2.95MB） | `rootfs_0x80400000.sqfs` |
| `0x80700000`–`0x81052B68` | rfs2 squashfs（9.32MB） | 已解包到 `_scratch/s1rfs2/` |
| `0x82008000`–`0x82500000+` | 服务模式 Linux 内核（`Linux version`@`0x8237C06D`，`Kernel panic`@`0x82420319`） | 明文字符串可读 |
| `0x85460000`–`0x87000000` | **从未 dump（27.6MB）** | ★ 见 §6 E1 |

已排除的假说：
- 服务模式 RAM 里**没有** loader1/2/3 的可执行体（拿 S5 loader1/2/3 明文的 432 个信息窗口去搜 S1 全部 91MB 转储，只命中 1 处 64 字节且在 `0x300` 的向量表公共头部）；
- 服务模式 RAM 里的 AES S 盒只在 rfs2 镜像内部（是 rootfs 里的用户态文件）；
- 内核里 `0x82231100` 的 switch（含 `0x5C/0x9C` 分支）是在**构造**命令（`strh #0x5c` 写进自己的栈缓冲），是 I2C/协处理器命令构造层，不是收帧解析。

---

## 6. 下一步实验（需接相机，全部只读）

> 前提：机内电量充足（服务模式空闲 4–7 分钟会自动关机）。

**E1 · program 是否驻留在 `0x86280000`（S5 的加载地址）**
```bash
python tools/lumix_ram_dump.py probe --start 0x85460000 --end 0x87060000 --step 0x100000 --span 0x400
```
判读：出现非 `FF`、高熵、且 `0x86280000` 处字节稳定 → program 在，直接
`python tools/lumix_ram_dump.py dump --start 0x86280000 --size 0x00E40000 --out _scratch/s1ram/prog_86280000.bin`（14.3MB，约 1 分钟）。

**E2 · SRAM 区（S5 的 loader3 在 `0x7B100000`）**
```bash
python tools/lumix_ram_dump.py probe --start 0x70000000 --end 0x7C400000 --step 0x100000 --span 0x400
```
若 `0x7B000000` 一带非空 → 抓 1MB，用 S5 loader3 明文做 64 字节窗口比对定位结构，
再在附近找 program 的 AES key schedule（`_scratch/upstream/Lumix_Tool/tools/schedscan.py` 思路：扫 `0x10` 间隔的轮密钥特征）。

**E3 · SVA/NAND 窗口假说（`0x40000000`）**
```bash
python tools/lumix_ram_dump.py probe --start 0x40000000 --end 0x48000000 --step 0x100000 --span 0x400
```
S5 文档称 RTOS 侧 `SVA = 0x40000000 + (flash - 0x01240000)`；若 S1 的 MMU 也这么映射，
这里能直接读到 NAND 内容——那就是免密钥的 program 来源。

**E4 · 低物理区全扫（交接文档 5.1 的原计划）**
```bash
python _scratch/scan_full.py 0x00000000 0x08000000 0x100000
```

读完 E1/E2/E3 后本节可结案：要么拿到 program 明文（→ 直接去找 ECDSA 分派），
要么确认 S1 的 program 只在正常模式内存中（→ 只能走"休眠保活/正常模式驻留"或 UART）。

---

## 7. 阶段 0 结论（当前）

1. USB 传输层完全掌握，S1 上 `0x5C` 块读稳定可用（71MB 实测无错）。
2. 指令集已列出 6 条（`0x35/0x38/0x5C/0x75/0x9B/0x9C`），**其中没有 flash 擦写**，
   所以"服务模式直刷固件"这条路按现有证据不成立；`0x9C` 只能改 RAM/寄存器映射到的地址。
3. 处理器不在 Linux 用户态（ICC 128 字节上限 + usbd 无 opcode 常量），在 RTOS。
4. 拿 S1 program 明文的三条候选路径，按性价比排序：**E1（地址段未扫）> E3（SVA 映射）> E2（SRAM 残留）**。
