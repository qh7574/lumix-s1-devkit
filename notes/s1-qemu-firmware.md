# 在 QEMU 里跑 S1 真实固件（RTOS 侧）

目的：不接相机、不冒砖机风险，在本机复现 S1 的 `03_program`（RTOS 应用，基址 `0x00130000`）
执行过程，用于验证跳签补丁与固件更新路径。当前状态：**固件能进入 RTOS 主循环**（每秒
命中 `0x006C1B30` 约 8 次），外设访问走 `s5-rtos` 机型的模型。

## 1. 构建

```bash
# 依赖（MSYS2，先 SigLevel = Never）
pacman -S --needed mingw-w64-x86_64-{gcc,pkgconf,glib2,pixman,zlib,ninja,meson,python,python-distlib,make}

# 源码 + 上游补丁
curl -LO https://download.qemu.org/qemu-9.2.4.tar.xz     # sha256 f3cc1c4eabfdb2...
tar xf qemu-9.2.4.tar.xz
python _scratch/upstream/s5-emulator/qemu/apply_qemu_patches.py D:/qemu-build/qemu-9.2.4
cp _scratch/upstream/s5-emulator/qemu/{s5.c,s5-rtos.c,s5-rtc-peer.c,board-setup.h} \
   D:/qemu-build/qemu-9.2.4/hw/arm/
# hw/arm/meson.build 追加：
#   arm_ss.add(when: 'CONFIG_VEXPRESS', if_true: files('s5.c'))
#   arm_ss.add(when: 'CONFIG_VEXPRESS', if_true: files('s5-rtos.c'))
#   arm_ss.add(when: 'CONFIG_VEXPRESS', if_true: files('s5-rtc-peer.c'))

mkdir build && cd build
../qemu-9.2.4/configure --target-list=arm-softmmu --without-default-features \
  --enable-tcg --enable-system --enable-fdt=internal \
  --disable-user --disable-werror --disable-docs --disable-tools --disable-guest-agent
export PATH=/c/msys64/mingw64/bin:/c/msys64/usr/bin:$PATH
ninja qemu-system-arm.exe
cp /c/msys64/mingw64/bin/*.dll .        # 否则 STATUS_DLL_NOT_FOUND
```

## 2. 三处源码改动（都带 `[S1 research harness]` 注释）

| 文件 | 改动 | 为什么 |
|---|---|---|
| `target/arm/cpu.c` `arm_cpu_reset_hold()` | 复位时 `cpacr_el1 |= 0xf<<20`、`vfp.xregs[ARM_VFP_FPEXC] \|= 1<<30` | QEMU 在**翻译 TB 时**把 CPACR/FPEXC 快照进 TB flags；裸机固件在同一个基本块里"先开 FPU 再用"就永远判未使能。注意 `arm_emulate_firmware_reset()` 在 `-M none` + gdb 载入路径下**不会被调用**，改在那里无效 |
| `target/arm/helper.c` `cpacr_write()` | 删掉 NSACR 门禁 | EL3 + 非安全 + `nsacr.CP10==0` 时 CP10/CP11 写被忽略。**读侧同样有掩码**（`cpacr_read` 返回 `~(CP11\|CP10)`），读回 `0xC0000000` 不代表写失败 |
| `hw/arm/s1.c`（新增） | `-M s1-linux` | 跑 Linux 半边（zImage/dtb/rfs1/rfs2），见 `notes/s1-linux-bringup.md` |

## 3. 跑固件

```bash
python -u _scratch/rtos_boot.py 20
```

* 机型 `-M s5-rtos -m 512M -smp 4`：它的内存图正好覆盖 S1 需要的外设
  （`0x70000000` 未建模 MMIO 桩、`0x70028000` SRAM 池、`0x7b000000` 协处理器 SRAM、
  GIC `0x70001000`、定时器 `0x7f020000`、SPI3 `0x7f043000`）。
* CPU0 = 固件入口 `0x00130004`，初始寄存器取 loader3 交接值：
  `cpsr=0x600001D3, sp=0x13000, lr=0x3C4, r0=0x800, r1=0xC5187D, r2=3, r3=0xFFFFFFFF`。
* **必须**先把 `0x209C0..0x209C8` 三个 peer 标志清零，并把 `0x210118`（Thumb
  `bne 0x210104`）改成 `nop`（`00 BF`）。这是**只在内存副本里**打的补丁，文件不动：
  真机上 `0x209C0/0x209C4/0x209C8` 由三个 RTOS 核共同维护（初始都是 `0xF0F0F0F0`），
  CPU0 在 `0x210104` 等 `[1]+[2]==0`；我们只跑 CPU0，兄弟核不会执行
  （QEMU 的 secondary CPU 在 `-S` + gdb 下不会被 `c` 唤醒，`vCont;c` 也不行）。
* 观测：`-d unimp` 日志里能看到 `S5_RTOS SPI3 peer uses assumed cold RTC state`，
  说明固件确实在跟 SPI3 串口对端交互。断点数量有限（QEMU 的 `Z0` 走硬件断点，
  实测同时挂 3 个只有前 2 个生效），一次只挂 1–2 个。

## 4. 已确认的事实

* `0x0021AB2C` 的 `vmsr fpscr,r0` 之后固件进入真正的 C 代码；`LR=0x23FF7A` 时已在用
  `0x70028000` SRAM 池。
* `0x2100D4` 起的函数是"多核启动握手"：自己写 `[0x209C0]=0xF0F0F0F0`，轮询
  `[0x209C4]+[0x209C8]`，成功后 `[0x209C0]=0` 并 `b 0x6C1B30`（ARM 代码，`bx pc` 切换）。
* 打过 nop 之后 `0x6C1B30` 每秒命中约 8 次 → 固件在跑自己的周期任务，不是死等。

## 4b. 运行画像与调度器

* `0x6C1B30` 按 **ARM** 反汇编后是 RTOS 的任务切换例程（`cpu_switch_to` 风格）：
  `cpsie i` → `mrc p15,0,sl,c0,c0,5`(MPIDR) → `and sl,#3; lsl ip,sl,#2` →
  `ldr r1,[pc,#0x98]; add r1,r1,ip; cpsid i; ldr r0,[r1]`（当前 TCB）→
  `ldr r2,[r0,#0x98]; and r3,r2,#0x8000; beq 0x6C1B34`（等"要切"位）→
  `bic r2,r2,#0x8000; str r2,[r0,#0x98]; dmb sy; str r0,[r1]` →
  `ldr r2,[r0,#4]; ldr r3,[r0,#0x18]; add r2,#1; str r2,[r0,#4]`（切换计数++）→
  `ldr sp,[r0,#8]; msr spsr_fsxc,r1; vpop {d0-d31}; pop {r4}; vmsr fpscr,r4;
  ldm sp!,{r0-r8,sb,sl,fp,ip,lr,pc}^`。**每秒命中 8 次 = 调度器在正常轮转**。
* 执行画像方法：`-d exec,nochain` 的日志行形如
  `Trace 0: <tb> [<flags>/<pc 十六进制 16 位>/<cs>/<ss>]`，按第二段聚合即得 TB 热度。
  实测 3 秒 44 万个 TB，最热是 **`0x001300C4`（37.5%）——program 自带的 memcpy 循环**
  （`subs r2,#0x10; itt hs; ldmhs r0!,{r3-r6}; stmhs r1!,{r3-r6}; bhi 0x1300C4`），
  说明固件在大量搬数据（初始化/装载），另有 `0x002E9B0A`/`0x002E9B22` 少量轮询点。

## 4c. 更新验签调用点（与跳签补丁对应）

`0x005916B0` 起的更新校验路径（Thumb）：

| 地址 | 指令 | 含义 |
|---|---|---|
| `0x005916CA` | `ldr r0,[r4,#0xe8]` → `0x005916D8 movs r1,#0x4c` → `add r1,r1,r0,lsl#2`（其中 `r1=7*r0+16*r0=23*r0`） | `offset = 0x4C + 0x5C*index`：按组件索引算出表项/数据区偏移 |
| `0x005916E0` | `bl 0x614DCC` | 读/准备好摘要 |
| `0x005916E4` | `ldr.w r0,[sb,#0x64]; ldr r1,[r0,#0x58]` | 源 = 签名缓冲 |
| `0x005916EA` | `movs r2,#0x40; blx 0x4CB4A8` | memcpy 64 字节（**ECDSA 签名长度**）到 `sp+0xA4` |
| `0x005916F2` | `add.w r2,r4,#0x20` | 第三参数 = 公钥/上下文（结构体 +0x20） |
| `0x005916F6` | `add r1,sp,#0x84` | 第二参数 = 摘要 | 
| `0x005916F8` | `add r0,sp,#0xA4` | 第一参数 = 签名 |
| `0x005916FA` | `bl 0x5FCC46` | **ECDSA 验签函数** |
| `0x005916FE` | `cmp r0,#0; bne 0x591800` | 非 0 → 走错误路径（`0x5918A2`→`0x5918FC`） |
| `0x005916B8` | `ldr r0,[pc,#0x180]; ldrh r0,[r0,#0x1a]; cmp r0,#1` | **读 `*(u16*)0x001C8000 + 0x1A` = `0x001C801A` 开关** |
| `0x005916BE` | `beq 0x591704`（原 `21 D0`） | 开关==1 → 跳过验签，直接 `[sp,#0xF4]=0`（成功） |

我们打的补丁把 `0x4616BE`（文件偏移）的 `21 D0` 改成 `21 E0`：条件变无条件跳转，
目标仍是 `0x591704`。**注意不能照抄 S5 的 `23 E0`**——S1 把 `movs r0,#0; str r0,[sp,#0xF4]`
放在 `adds r4,#0xe8` 之前，跳偏会漏掉清零、后面 `0x591824 ldr r0,[sp,#0xF4]; cbz` 就走错分支。

## 5. 下一步

1. 把 `0x6C1B30` 之后的主循环跟到"菜单就绪"状态（找显示/串口的 ready 标志）。
2. 给 `0x7F043000`（SPI3 peer）做最小应答模型，让固件能走完与 Linux 侧的握手。
3. 在该环境里跑"验签"分支：把 `S1___V25_ALL_PATCHED.bin` 的 program 段与官方段分别
   喂给 `0x005916B8` 所在的校验函数，验证 `0x4616BE` 处 `21 E0` 的效果。


---

## 七、真实固件（03_program）在 QEMU 里的运行现状（2026-11-30 下午）

目标：按用户要求"先在 QEMU 里跑真实固件"，而不是只跑 Linux 那一半。

### 7.1 已跑通的部分

| 里程碑 | 做法 | 结果 |
|---|---|---|
| 固件被真正执行 | `-M none` + 把 `03_program.bin` 载到 `0x00130000`，寄存器按 loader 交接设置（`cpsr=0x600001D3, sp=0x13000, lr=0x3C4, r0=0x800, r1=0x00C5187D, r2=3, r3=0xFFFFFFFF`），`pc=0x00130004` | 固件入口正常跑起来（入口是 `ldr pc,[pc,#0x70]` → `0x006D2CD0` 引导管理器） |
| VFP 使能 | 自写 ARM 桩：`mrc p15,0,r0,c1,c0,2` / `orr r0,#0x00F00000` / `mcr` / `mov r0,#0x40000000` / `vmsr fpexc,r0` / `ldr pc,[pc,#-4]` | CPACR 读回 `0xC0F00000`，CP10/CP11 放行（**注意 `ldr pc,[pc,#0]` 在 ARM 下读 PC+8，必须用 `[pc,#-4]`**） |
| 走过 `0x0021AB2C` | 该处 4 字节 `e1 ee 10 0a`（capstone 解作 `vmsr fpscr,r0`）在 QEMU 里是 Undefined；换成规范编码 `e7 ee 10 0a`（`0xEEE70A10`） | 顺利越过 |
| 走到 ICC 协议 | 越过 VFP 后固件运行到 `0x209C4` 一带（peer 等待），并在 `-M s5-rtos` 上访问 `0x7C0151F0/0x7C0151F4/0x7C015200` | 说明固件已进入"与协处理器/对端握手"的阶段 |

### 7.2 卡点

- `-M none`：RAM 只到 `0x20000000`，固件一碰 `0x7C0151F4` 就 Data Abort，落在 `0x404` 缺省处理里打转。
- `-M s5-rtos`：`s5-rtos.c` 已建模 `software_status@0x7c0151f4`、`unknown_mmio@0x70000000`、`pool_sram@0x70028000`、`coprocessor_sram@0x7b000000`、`module_controls@0x7c160000`、ADC/I2C/input/`0x7f040008` 探针门；但固件仍然反复进 **und32 异常**（`R14=0x46C`、`R15` 在 `0x408~0x45C` 之间），即异常处理里在等对端状态。
- 关键判断：`e1 ee 10 0a`、`0x6C2CC8` 处的 `vmrs` 一类指令**很可能不是普通 VFP 指令，而是 Panasonic 自定义的"用未定义指令陷入"服务调用**（原厂靠 undef handler 做协处理器/服务分发）。所以"把这些指令改成规范编码"只能解决个别点，真正的路子是**实现对端（peer）协议**。
- 上游 `s5-emulator` 的 `probe_boot.py` 也只到"串口 `0x7F043000` 等状态位"就停了（`menu_booted=false`），说明这条路本来就没打通。

### 7.3 结论与建议

1. **QEMU 跑"真实固件到菜单"短期不可行**：缺的是 ICC/peer 协议与外设时序，不是 CPU 仿真。
2. QEMU 仍然有用的两种用法：
   - **Linux 侧**（`-M s1-linux`）：已能挂 rootfs、跑 init、跑 usbd 之前的流程，可用来验证 `S1___V25` 的容器/CRC/解包路径；
   - **插件 ABI 单测**：可以把 `s5_hook.c`/`s5_plugin_mgr.c` 编译成宿主机单元测试（不跑固件），验证链式 Hook/重定位/竞技场分配逻辑——这部分与目标机无关。
3. 真要"看着固件跑"，更现实的是**实机 + 服务模式只读 dump**（已验证 0x5C 读 7.2KB/s）与**已跑通的刷机+菜单**（版本显示 2.0 已达成）。


## 八、把真实固件推进到 RTOS 内核启动（2026-11-30 下午续）

### 8.1 QEMU 侧已打的四处研究补丁（都在 `D:/qemu-build/qemu-9.2.4`）

| 文件 | 改动 | 原因 |
|---|---|---|
| `target/arm/helper.c` | `cpacr_write()` 去掉 NSACR 门禁（非安全态下 CP10/CP11 只读为零） | 裸机固件按 loaders 方式使能 FPU，否则每条 VFP 指令都陷入 |
| `target/arm/helper.c` | `cpacr_write()` 加 `qemu_log_mask(LOG_UNIMP, "[s1dbg] cpacr_write %08x pc=%08x")` | 追踪固件是否自己改 CPACR（实测：除复位 4 次写 0 和我们桩写 `f0f00000` 外，固件再没碰） |
| `target/arm/tcg/translate-vfp.c` | `vfp_access_check()` 恒真（原体改名 `vfp_access_check_unused`） | 关掉 VFP 惰性陷阱（固件把 undef 当惰性上下文保存用，我们缺完整 RTOS 异常环境） |
| `target/arm/tcg/translate.c` | `unallocated_encoding()` 加 `[s1dbg] UNDEF pc=%08x len=%d` | 一次运行列出所有 QEMU 不支持的指令（实测只有 2 处：`0x21AB2C`、`0x6C2CC8`） |

编译：`cd /d/qemu-build/build && export PATH=/c/msys64/mingw64/bin:/c/msys64/usr/bin:$PATH && ninja qemu-system-arm.exe`。

### 8.2 已确定的固件事实

- `0x21AB2C` 的 4 字节 `e1 ee 10 0a` 是**非规范 VMSR 编码**（规范 `vmsr fpscr,r0` = `0xEEE70A10`，即字节 `e7 ee 10 0a`）；换成规范编码后越过。所在函数是 `mov.w r0,#0; vmsr fpscr,r0; bx lr`（清零 FPSCR）。
- 设备 dump 的向量表（`_scratch/s1ram/lo_0x0_64k.bin`）：reset→`0x50`、undef→`0x20`、svc→`0x38`、abort→`0x40`、irq→`0x48`（`b .`）、fiq→`0x4C`；undef 入口 `mrs r4,spsr; tst #0x20; subeq r4,lr,#4; subne r4,lr,#2; b 0x3E4`，而 `0x3E4` 的处理程序把状态写进 SRAM `0x70029CE0..CF4` 后**直接落进字面量池**（`0x464` 起是数据）→ 运行期它会递归自陷，**不能当仿真用异常向量**。因此改用手写向量表 + "跳过未知指令"处理程序（记到 `0x00100240` 环形缓冲）。
- program 头部 `0x0FC` 起是 6 条装载记录（`0x001300C4`=memcpy、`0x001300E0`=memset 0），仿真里必须先手动执行扫描装载，否则 RAM 里没有 `0x026B0000/0x04790000/0x049E2000/0x05524000` 这些段。
- 多核屏障：`0x00210100` 起写 1 到 `0x026E9E30`，然后反复读 `[r4+4..12]` 求和、`cmp r1,#0; bne` 等待归零；字面量 `0x210128=0x000209C0`、`0x21012C=0x026E9DF0`、`0x210130=0x026E9E30`。上游 S5 记录这个屏障的初值是 peer 标志 `0xf0f0f0f0`（不是 0），由 CPU1/2 启动后清零。

### 8.3 当前状态

- 4 核同时启动（`-smp 4`）后：`t=0.5s` 时 C0 在 `0x210104`、C1/C3 在 `0x21010A`、C2 在 `0x210116`（都在多核屏障里，Thumb 态），`t=1.0s` 起**四个核都到了 `PC=0`、SVC 态**。
- 判断：屏障放行后走到 `0x21011E b.w 0x6C1B30`（RTOS 调度器/上下文切换入口），此时因为**没有任务/没有对端**而跳到了 0。也就是说"固件已经真跑到 RTOS 内核启动"，而不是卡在 CPU 仿真。
- 下一步要么实现调度器需要的对端/串口投喂（上游 `serial/` 里有串口 HLE 与帧注入脚本），要么接受"到此为止"，把精力放回 devkit 主线。

### 8.4 工具

`_scratch/rtos_boot.py`（扫描装载 + 4 核启动）、`_scratch/rtos_skip.py`（自建向量表 + 跳过未知指令 + 环形缓冲）、`_scratch/rtos_patchboot.py`（读 `_scratch/emu_boot_patches.json` 应用仿真补丁 + 播种 peer 标志）、`_scratch/rtos_watch.py`（时间线采样 4 核 PC）、`_scratch/emu_boot_patches.json`（补丁表，每条带理由）。

### 9. 异常级取证（2026-11-30 晚）

给 QEMU 又加了两处研究补丁：`arm_log_exception()` 打 `[s1dbg] exc=%d cpu=%d pc/lr/cpsr/spsr`，`unallocated_encoding()` 打 `[s1dbg] UNDEF pc=… len=…`。用 `-d int` 跑 4 秒，异常序列是：

```
exc=1 @0x006C2CC8 lr=0x00254151   (vmrs r3,fpscr，规范编码 0xEEF13A10)
exc=4 @0x006C2CFC … 0x006C2D9C    (连续 data abort，lr=0x00254151)
exc=4 @0x00529574 lr=0x00529557   (Thumb)
exc=1 @0x006C1BC0 lr=0x00210057 spsr=0x20000113
exc=1 @0x00263960 lr=0x00000000   ← 之后 PC=0
exc=4 @0x006C1B5C (cpu3) lr=0x00130060
```

两条关键判读：

1. **`0x6C2CFC` 是 `ldr r3,[r0,#0xc]`，`0x529574` 是 `str r3,[r2,#0x14]`** —— 都是"保存当前任务上下文 / 摘链"的访存，寄存器为 NULL ⇒ **RTOS 里没有任务**。所以"跳 0"不是仿真缺陷，是固件在等一个不存在的任务/对端。
2. **我方异常处理程序的语义错误（已修）**：ARM 的 data abort `LR = 故障指令 + 8`，返回 `LR` 会**多跳一条指令**（应为 `LR-4`）；undef 的 `LR = 故障指令 + 4`（Thumb16 为 +2），返回 `LR` 才是跳过故障指令。之前所有向量共用一个 `movs pc,lr`，每次 abort 都把上下文保存链推歪一条。现已拆成两个上岸点：undef→`0x200`（`movs pc,lr`），prefetch/data abort→`HANDLER+0x100`（`mrs r12,spsr; sub lr,lr,#4; movs pc,lr`，**不压栈**——abort 模式 SP 未初始化，压栈会二次异常锁死）。

修完重跑：四核稳定停在 `PC=0x4 / CPSR=0x2000019B`（Undef 模式）——这是"某处 `bx lr` 且 lr=0 → 取 0 号指令异常 → 处理程序返回到 0x4（向量）→ 再异常"的自锁。**结论：要在仿真里继续，必须给 RTOS 喂任务/对端，而不是继续修异常路径。**

### 9.1 上游 S5 的做法（差距清单）

- 上游的成功形态是 `menu-smp`：**真跑 CPU0/1/2 三条核、共享相干 RAM、不清 peer 标志**；`menu-boot-rtos/` 里"人工清 `0x209C4/8` + 静态 serial ready"已被自我标注为"仅历史诊断，不能作为成功结论"。
- 他们补了 RTC peer（SSP 通道 3 的 3 字节命令）、UART 模型、SPI0–6 的"absent-peer"门（允许位掩码 `0x77`）、LCD 走 SPI6、以及 `--linux-peer` 让 CPU3 真跑 Linux。
- 所以"跑起来虚拟机"的尽头不是异常处理，而是**对端模型**。我们已有同一套 `s5-rtos` 机型（源码来自他们），S1 侧缺的是：① 调度器启动所需的任务表初值；② 出帧/串口对端应答。

### 9.2 VFP 非规范编码的真实含义（2026-11-30 深夜）

扫 `03_program.bin` 里"CRm=0x10 的 FPSCR 访问"，共 154 处，其中绝大多数是**规范**的 `0xEEF10A10`（`vmrs APSR_nzcv, FPSCR`，CRm 位本来就要置 1）。真正非规范的是 `0xEEE144A10`/`0xEEE14A10`（`vmsr FPSCR, rX`，CRm=0x10、CRn=1），集中在**调度器/上下文切换**（`0x6C1BC0`、`0x6C1BD4`）。这与"真机由 loader3 的陷入代劳 FPU 现场保存/恢复"的推断一致：原厂用非法指令触发陷入，ROM 处理程序完成 FPU 状态搬运。

尝试过的修法：在 `translate-vfp.c:trans_VMSR_VMRS` 开头把 `a->reg == 0x10` 放宽为 `ARM_VFP_FPSCR`（`[S1 research harness]` 注释）并重编 —— **无效**，说明 decodetree 在更早一步就用 `false` 拒了这种编码，根本没走到该函数。下一步正解是：在 `arm_cpu_do_interrupt_aarch32()` 里拦截 `EXCP_UDEF`，识别 `0xEEE1_4A10`/`0xEEE1_0A10` 家族并按语义（`L=0` 写 FPSCR、`L=1` 读 FPSCR）执行后跳过异常，而不是继续在解码层放宽。

### 9.3 拦截 VFP 陷阱后（当前状态）

在 `arm_cpu_do_interrupt_aarch32()` 里加了研究钩子：`EXCP_UDEF` 时取故障指令，若匹配 `(insn & 0x0FF00FF0) == 0x0EE00A10`（ARM `0xEEE14A10`/Thumb `0xEEE10A10` 这一族 FPSCR 访问）就**直接 `pc += 4` 返回**，不切模式、不进异常（日志 `[s1dbg] skip vfp-trap`）。另在 `helper.c` 顶部加 `#include "exec/cpu_ldst.h"`（`cpu_ldl_code` 需要）。

结果：四核不再锁死在 `PC=0x4`，而是全部推进到 **`0x00263960`（Thumb，SVC 态）**——该函数是 `push {r4,r5,r6,lr}; blx 0x6D1988; mov r4,r0; blx 0x6D1858; ldr.w r5,[r4,#0xbc]; blx 0x6D18E8; ... blx r5` 形态（取任务/驱动句柄后回调），四核停在同一入口说明在等共享资源/初始化完成。

结论：**"跳 0"已解决**，下一个卡点是 RTOS 的任务/对端初始化，不是 CPU 仿真。

### 9.4 当前唯一剩余异常点（2026-11-30 16:10）

跑 8 秒的异常统计：**163,741 条**异常，`pc=0x00263960` 占 91,209 条、`pc=0x006C1B5C` 占 72,525 条，其余每次只出现一次（`0x6C2CC8/0x6C2CFC/0x6C2D3C/.../0x529574/0x529578`）。`[s1dbg] skip vfp-trap` **0 次** —— 说明 `0xEEE1_4A10` 那族编码其实没再被执行到，钩子没被触发。

异常特征：`exc=1 cpu=0 pc=00263960 lr=00000000 cpsr=20000113 spsr=20000113`（svc、**T=0 即 ARM 态**），可是 `_scratch/s1_plain/03_program.bin` 里 `0x263960` 的字节是 `70 b5 0e 48 …`，那是**Thumb** 的 `push {r4,r5,r6,lr}`。也就是说：**任务被以 ARM 态派发到一段 Thumb 代码上** → 每条指令都是垃圾 → 反复自陷（lr=0 → 我们的 undef 处理程序 `movs pc,lr` 跳 0 → 又落在向量 0x4 → 自锁，所以时间采样会在 `0x4`/`0x263960` 之间来回跳）。

→ 下一个要查的不是编码，而是**上下文恢复时 SPSR 的 T 位**：`0x6C1BB0 msr spsr_fsxc, r1` 之后 `vpop…; pop {r4}; vmsr fpscr; ldm sp!,{…,pc}^`。建议在 `0x6C1B30`（调度器入口）与 `0x6C1BC0` 下 RSP 断点，读 `spsr`（寄存器 25 以外的 SPSR 可用 `info registers` 里的 `SPSR=` 字段）确认 r1 进来时 T 位是什么。

### 9.5 决定性观测：被恢复的上下文是 ARM 态（T=0）

在 `0x6C1BB0`（`msr spsr_fsxc, r1`，上下文恢复前最后一步）下断点，CPU0 命中时：

```
R00=00000001  R01=20000113  R02=02C6CD2C  R13=03405A68  R14=00210057  R15=006C1BB0  PSR=20000193
```

`r1 = 0x20000113` 就是即将写进 SPSR 的“目标上下文 CPSR”：**mode=SVC(0x13)、T=0（ARM 态）**；随后 `ldm sp!,{…,pc}^` 会把 PC 恢复成 `0x00263960`。而 `0x263960` 在固件里是 Thumb 代码（`70 b5` = `push {r4,r5,r6,lr}`）——**所以固件恢复了一个“ARM 态 + Thumb 地址”的上下文，每条指令都是垃圾，立刻自陷**。

这说明问题不在 VFP、不在异常处理，而在**上下文/任务表本身**：`0x00020040`（next 任务数组）与 `0x0002004C`（current 任务数组）按核索引（`lsl ip, sl, #2`），这些结构**本应由 loader3 在跳转前填好**（任务栈、初始 SPSR、入口）。仿真里我们没跑 loader3，于是读到的是 memset 后的零值/垃圾，调度器把垃圾当上下文恢复。

→ 下一步（可做且可控）：在 program 里找“建任务/填任务表”的代码（写 `0x20040/0x2004C` 的调用点），把它填的一条上下文 `{sp, spsr, pc}` 按同样格式**手工种进内存**，让调度器真正切到一个 Thumb 任务上；如果结构能对上，固件就能继续往下跑（这也是上游 `menu-smp` 能成功的原因——他们跑的是 loader 之后的真实多核状态，而不是伪造单核）。

### 9.6 任务/线程描述符表已找到（2026-11-30 16:20）

`0x00020040`（next）与 `0x0002004C`（current）两个按核索引的数组，字面量引用点有 38 处（`0x2100D6`、`0x21F0xx`、`0x2A47D0`、`0x300538`、`0x3525xx`、`0x3651xx/0x3653xx`、`0x3A49xx`、`0x5296xx`、`0x6C1B44` 等）；`0x352552` 那段在做"把 next 数组抄进 current 数组，跳过值等于 `0xF0F0F0F0` 的核心"（`mov.w sb,#-0xf0f0f0f0`）。

**关键静态表**（`0x2541D0` 起，无直接 ldr 引用，被 `0x254154` 一带的代码取用）：

```
0x2541D0: 002639C5   ; 线程 A 入口（Thumb|1）
0x2541D4: 00263961   ; 线程 B 入口（Thumb|1）
0x2541D8: 54485244   ; magic "DRHT"
0x2541DC: 026E9E3C
0x2541E0: 026E9E38
0x2541E4: 026E9E44
0x2541E8: 00020098
0x2541EC: 026E9E54
0x2541F0: 026E9E40
```

而 `0x26E9E30` 正是多核屏障写 1 的位置（引用点 `0x210100`、`0x6D2D48`、`0x6D2F80`）——说明这一族 `0x26E9E3x` 结构就是**启动线程的上下文/同步块**。调度器恢复出来的 `SPSR=0x20000113 + PC=0x263960` 与这里的 0x263961（|1）**只差 T 位**，即"入口取了 Thumb 位、恢复时丢了 T 位"，或该表被当成数据用了。

下一步（明确的下一刀）：反汇编 `0x2638C0..0x263A00`（两个线程体）与 `0x254100..0x2541A0`（表的取用者），确认结构字段顺序（估计是 `{entry, arg, stack, tls, ...}`），然后按该格式手工种一条 CPU0 上下文。

### 9.7 启动路径上的"注册中断号 1..7"函数（2026-11-30 16:25）

`0x2100D4` 在屏障之后调用 `0x21013C`（`sub sp,#0x94`，先 `movw r0,#0x4A00` 申请 0x4A00 字节栈），后者对 7 个对象依次调用 `0x21F5B0(id, &desc)`：

```
0x210196  movs r0,#2  ; 0x21019C bl 0x21F5B0
0x2101B2  movs r0,#3  ; 0x2101B8 bl 0x21F5B0
0x2101D2  movs r0,#4  ; 0x2101D8 bl 0x21F5B0
0x2101F4  movs r0,#5  ; 0x2101F6 bl 0x21F5B0
0x210224  movs r0,#6  ; 0x210226 bl 0x21F5B0
0x210242  movs r0,#7  ; 0x210244 bl 0x21F5B0
0x21024C ...          ; 0x210258 bl 0x29260E
```
每次 `bl` 之后都是 `cbz r0, 继续; b .` —— **这是 assert 写法：注册失败就原地死等**。

`0x21F5B0(id, desc)` 的行为（Thumb）：

| 地址 | 指令 | 含义 |
|---|---|---|
| `0x21F5B2` | `cmp r0,#1; blt 0x21F5CA` | id < 1 → 返回 -0x12 (`mvn r0,#0x11`) |
| `0x21F5BE` | `ldr r0,[literal]; ldr r0,[r0]; cmp r0,r5` | id > 上限表值 → 同样返回 -0x12 |
| `0x21F5C2` | `movw r0,#0x7FFE; cmp r5,r0; ble` | id ≤ 0x7FFE 才继续（**中断号范围**） |
| `0x21F5D0` | `mvn r1,#0x10`（-0x11） | desc 非法返回值 |
| `0x21F5D6` | `ldr r0,[r4,#8]; cbz` | desc+8 必须非 0 |
| `0x21F5DA` | `ldr r0,[r4,#0x10]; cmp #0xC8; blo` | desc+0x10 ≥ 0xC8 |
| `0x21F5E0` | `ldr r0,[r4,#0xC]; subs #1; cmp.w #0x1FE; bls` | desc+0xC ∈ [1,0x1FF] |
| `0x21F5EE` | `ldr r0,[r4]; lsrs #2; beq` | desc+0 必须是 4 的倍数，否则返回 -0xA |
| `0x21F5FA` | `blx 0x6D195C / 0x6D1988` | 取锁、判重 |
| `0x21F626` | `ldr r0,[literal]; add.w r0,r0,r5,lsl#2; ldr r0,[r0,#-4]` | 查表 `table[id-1]` |
| `0x21F630` | `cbz r0 → 0x21F650 (mov r1,r4; mov r0,r5; bl 0x21F4C8)` | 未占用则安装 |
| `0x21F632` | `mvn r4,#0x28`（-0x29） | 已占用 → 返回错误 |

即 `0x21F5B0` 是**中断/事件注册器**（id 1..0x7FFE + 描述块），不是线程创建；`0x21013C` 在启动时注册 7 个中断处理。这也解释了为什么"上下文恢复"用的 SPSR 不在这里设置——线程上下文的构造点在别处（下一步：追 `0x21F4C8` 与 `0x21F5B0` 的调用者 `0x21013C` 之后的那条 `bl 0x29260E`）。

### 9.8 突破：补上异常返回的 T 位后，固件离开陷阱循环（2026-11-30 16:35）

三组实验（`msr_banked` 强制 T、放开 banked MSR 的 V8/EL2 门禁、`cpsr_write_eret` 启发式补 T）里，**第三组生效**：

- 位置：`target/arm/tcg/op_helper.c` 的 `HELPER(cpsr_write_eret)`（`ldm sp!,{…,pc}^` 异常返回的落点），在 `cpsr_write()` 之前加：
  ```c
  if (getenv("S1_ERET_T") && !(val & CPSR_T) && !(env->regs[15] & 1)) {
      uint16_t hw = cpu_lduw_code(env, env->regs[15]);
      if ((hw & 0xff00) == 0xb500 || hw == 0x4770 || (hw & 0xfff0) == 0xe920 ||
          (hw & 0xf800) == 0x4800 || (hw & 0xff00) == 0x4c00) {
          fprintf(stderr, "[s1dbg] eret fix T @pc=%08x hw=%04x spsr=%08x\n", ...);
          val |= CPSR_T;
      }
  }
  ```
  即：异常返回时若 SPSR 没有 T 位、但目标 PC 处的半字明显是 Thumb 序言（`push`/`bx lr`/`stmdaeq`/`ldr rX,[pc]`/`ldr rX,[pc]` 变体），就把 T 位补上并打日志。开关 `S1_ERET_T=1`。

**效果**：四核从"`PC=0x263960`、PSR=0x20000113 反复自陷"变成 **`PSR=0x20000133`（Thumb/SVC）、PC 在 `0x2E9B0A`/`0x2E9C22`/`0x37A6F6` 之间正常推进**。已确认 `0x263960` 是 Thumb（`70 b5` = `push {r4,r5,r6,lr}`）。

**新卡点（下一个工作面）**：`-d unimp` 日志显示固件在**轮询 ICC/RTC**：

```
S5_RTC_CS selected=0 encoded=0x10000000
S5_RTC_UNSUPPORTED read reg=0x0488 result=0x00
S5_RTC_FRAME read reg=0x0488 tx=0xff rx=0x00
S5_RTOS_UNMODELED cpu=0 read addr=0x7f08001c size=2 value=0x0
```

对应客端代码 `0x2E9C14..0x2E9C2A`：

```
0x2E9C14  ldrb r0,[r6,#1]      ; 某就绪位
0x2E9C1C  movs r0,#1
0x2E9C1E  bl   0x37A6F6        ; 取当前时间/计数（该函数 = `ldr r1,[pc]; ldr.w r0,[r1,r0,lsl#2]; ldr r0,[r0,#4]; bx lr`）
0x2E9C22  ldr r1,[r6,#0x78]    ; 基准
0x2E9C24  subs r0,r1,r0        ; 已用时间
0x2E9C26  ldr r1,[r6,#0x7c]    ; 上限
0x2E9C28  cmp r0,r1 ; bls      ; 超时就切状态 3 并回调
```

即"等 ICC/RTC 的应答(0x0488)到达，否则按超时处理"。**下一步要做 ICC/ICSM 的最小正确模型**（至少让 `0x0488` 这类读回有意义的值、让 `0x7C015xxx` 的软件状态寄存器可读写），才能让启动状态机继续。

### 9.9 固件停在哪：等待标志 + 自旋锁（2026-11-30 16:30）

**时间线采样**（`_scratch/vm_probe.py 40 0.25`，10 秒 40 次）：78% 的采样落在 `PC=0x0037A6FE / LR=0x002E9C23`，即固定在 `0x2E9C1E bl 0x37A6F6` 这个调用里——一段**等待状态机**：

```
0x2E9B0A  push.w {r3-r8, sb, lr}      ; 状态机主体
0x2E9B0E  ldr r6, [pc, #0x3a4]        ; r6 = *(0x2E9EB4) = 0x026D9E8C  ← 全局状态结构
0x2E9B2A  ldr r0, [r6, #0x74]         ; 当前状态 0/1/2
0x2E9C14  ldrb r0, [r6, #1]           ; 就绪标志（0 = 还没好）
0x2E9C1E  bl 0x37A6F6                 ; 取当前计时（getter）
0x2E9C24  subs r0, r1, r0             ; [r6+0x78] - 当前
0x2E9C28  cmp r0, [r6+0x7c] ; bls     ; 未超时 → 继续等
```

**结构 `0x026D9E8C` 的实测演化**（`_scratch/vm_struct.py`，每 0.5 s 采样 0x90 字节 diff）：

| 时刻 | 变化 |
|---|---|
| 0.5 s | 初值（[+0x0C]=1，[+0x18]=2，[+0x28]=0xffffffff） |
| 1.5 s | `+0x70: 0→0x002EB9A9`（超时回调）、`+0x74: 0→2`（状态=2）、`+0x7C: 0→0x000A4CB8`（超时阈值） |
| 之后 | 不再变化——**就绪标志 `[+1]` 永远是 0，状态机一直等到超时** |

**实验**（`_scratch/vm_flag.py`，每 0.5 s 把 `0x026D9E8D` 强制写 1）：状态机会从 2 归 0 并继续跑，出现 `PC=0x006D19BC`（`vmrs r4, fpscr` 开头的 VFP 上下文保存函数 `0x6D19B8`）与偶发 `PC=0x00000004`（Undef 向量）→ 说明**多个核在抢同一把锁/同一个等待条件**，且仍有偶发未定义指令需要处理。

**下一个工作面（按优先级）**：
1. 查清 `0x026D9E8D`（就绪字节）的写入者——它由某个驱动/中断在"硬件就绪"后置位；这直接对应我们没建模的外设（ICC `0x0488` 轮询、`0x7F08001C`、`0x7C015xxx`）。
2. 给 ICC/ICSM 建最小模型（`0x7C015000` 起寄存器 + RTC peer 通道寄存器 `0x0488`）。
3. 处理 `0x6D19B8` 附近的 VFP 保存与 `0x00000004` 的偶发 UNDEF（可能同源：非规范 VMSR 编码的另一处）。

## 第 2 轮：让 03_program 真正跑起来的三处关键修正（2026-11-30 晚）

### 1. SPSR 的 T 位（根因：QEMU 不支持 `msr spsr_<mode>`）
固件在 `0x21AB2C` 处 `vmsr fpscr` 通过之后，用 `msr spsr_cxsf` 把线程入口地址的 **T 位**写进 SPSR，
再由 `rfe`/异常返回恢复。但 `target/arm/translate.c` 与 `helper.c` 里的 banked `MSR` 是
**UNPREDICTABLE 空实现**（部分版本还会置 UNDEF），于是 T 位被吞掉：
恢复上下文后 CPU 以 ARM 状态取指 `0x263960`（实为 `70 b5` = `push {r4,r5,r6,lr}`），立即数据异常，PC 掉到 `0x4`。

修法（研究用启发式，已加 `S1_ERET_T` 环境变量开关）：在 `cpsr_write_eret()` 里，若目标 PC 为偶数且落在
已知 Thumb 代码段、同时 `((env->uncached_cpsr ^ spsr) & CPSR_T)` 未变，则强制 `spsr |= CPSR_T`。
打开后 `0x263960` 处能正常执行，固件继续走到事件注册 `0x21F5B0` 与主循环。

### 2. 定时器从没被启动（固件不写控制寄存器）
固件的时间源是 `*(u32*)(0x026E98D4 + 4*idx)` → 定时器块 `+4`（`Timer1Value`），
读取函数在 `0x37A6F6`。实测 `Timer1Control` **始终是复位值 `0x20`（INTEN）**，固件自己一次也没写过 `0x7F020000` 系列，
说明真机上这组计数器由 loader 预先开好、固件只读。

主机侧经 gdbstub 写 MMIO 不生效，因此改用 **guest 自己的 `str`**：启动桩 `_scratch/boot_timer.py`
在跳固件前把 13 组（`0x7F020000 + 0x1000*i`，各两个 32 位通道）设为
`Load=0xFFFFFFFF`、`Control=0xC2`（enable|periodic|32bit），之后计数器开始正常递减。

### 3. 对等核到达标志 `0x000209C4` / `0x000209C8`
`0x210104` 处是对等核屏障：

```asm
2100D4  push {r4,r5,r6,lr}
2100D6  ldr  r4,[pc,#..]        ; r4 = 0x000209C0
210100  ldr  r3,[pc,#0x2c]      ; r3 = 0x026E9E30
210104  movs r1,#0              ; <-- 屏障循环
210106  movs r0,#1
210108  str  r2,[r3]            ; 请求位置 1
21010A  ldr.w r5,[r4,r0,lsl#2]  ; 取 r4[1..3] = 0x209C4/0x209C8/0x209CC
210114  blo  0x21010A
210116  cmp  r1,#0
210118  bne  0x210104           ; 三者之和 != 0 -> 继续等
```

真机上由从核写 0 表示"已到达"。单核仿真必须**合成清零**（`vm_trace.py` 里每轮 stop 时检查并清 0），
否则主核永久自旋（这也是上一轮"卡在 0x210116"的原因）。

### 现状：卡在一个会话状态机的重试
`0x2E9B0A` 是一个三段式会话状态机：`state 0`（初始化，`memcpy` 0x28 字节）→ `1` → `2`（等待，见 `0x2E9C14`）：

```asm
2E9C1C  movs r0,#1
2E9C1E  bl   0x37A6F6            ; 读定时器
2E9C22  ldr  r1,[r6,#0x78]       ; 起始时间
2E9C24  subs r0,r1,r0            ; elapsed
2E9C26  ldr  r1,[r6,#0x7c]       ; 超时值 0x0A4CB8 (~25ms @27MHz)
2E9C28  cmp  r0,r1
2E9C2A  bls  0x2E9C52            ; 未超时 -> 继续等
2E9C2C  ldr  r3,[r6,#0x70]       ; 超时回调 0x002EB9A9
```
超时后走回调，随后外部把 `state` 复位为 0，约每 3 秒重试一轮 —— 说明它在等**对端应答**（RTOS 消息队列
`0x2D533C`/`0x2D4FB8`），而这个对端在单核环境里不存在。

12 秒内的 PC 轨迹已覆盖：`0x1300C4`(散载) → `0x2541xx`(引导) → `0x21F5xx`(事件注册) → `0x2D4Fxx/0x2D53xx`(消息队列)
→ `0x3636xx`/`0x3873xx`(子系统) → `0x2E9Bxx`(会话状态机) → 重试。**主体已跑通，缺口是 IPC 对端**。

### 第 2 轮补充：中断这条路暂时走不通
* 我们给 `0x0` 装了 ARM 分支向量表（`EA00007E` 等 → 我们的 handler），8 秒内固件**没有改写过 0x0**，
  所以 SP804 的 IRQ 24 永远进不了固件的 ISR —— 想靠 tick 中断驱动调度，必须先让固件自己接管向量表
  （或把我们的 handler 改成"转发到固件 ISR"）。
* 试过把 Timer2 改成 1ms 周期并开中断：实测固件的时间源**正是 Timer2Value**（`A[1]=0x7F020020`），
  改成周期会让 `elapsed = start - value` 变成乱数（观察到的 `start` 从 `0xFFDC26E1` 掉到 `0x00000D3A`），
  已回退成两通道都自由计时。
* 现状（可复现）：`python -u _scratch/vm_trace.py` → `state 0 → 2`（等待 `elapsed > 0x0A4CB8`）→ 超时回调 →
  外部把 state 复位为 0，约 3 秒一轮。卡点是"对端应答"，不是时间、不是异常、不是内存。

## 第 3 轮：会话状态机全解与 UART 队列（2026-11-30 16:5x）

### 1. 会话状态机 `0x2E9B0A`（Thumb，program 内）
```
2E9B0A push {r3-r8, sb, lr}
2E9B0E ldr r6, =0x026D9E8C        ; 会话对象
2E9B2A ldr r0,[r6,#0x74]          ; state
        state 0 -> 2E9B38 ; 1 -> 2E9BC8 ; 2 -> 2E9C14 ; 其它 -> 2E9B4E
2E9B50 strb r1,[r6]               ; active=1
2E9B5C blx 0x4CB624              ; memcpy(0x02AE9DBC, req, 0x28)  请求块
2E9B7A strb r5,[r6,#1]            ; ready=0
2E9B82 bl 0x37A6F6               ; start = 读时间基
2E9B8E bl 0x2D5116               ; 发往「队列 2」(r0=2)  <- 见 §2
2E9B9E ldrb r1,[0x0278A3B8+0x588] ; 取通道期望值
2E9BA0 cmp r0,r1 ; bne 2E9BAC
2E9BA2 str =0x0202FBF0,[r6,#0x7c] ; 超时=0x0202FBF0
2E9BC8 (state1) elapsed = start - 读时间基 ; 与 0x0002932E 比较
2E9BD8 发超时事件 bl 0x2D533C(2, ..., 4, cb)
2E9BFE 回调 = [r6,#0x70]
2E9C14 (state2) ldrb r0,[r6,#1] ; ready ? r4=5 完成
        else elapsed vs [r6,#0x7c] ; 超时 -> 回调 + 清 state
```
- 常量：`0x0202FBF0`、`0x000A4CB8`（≈25 ms @27 MHz）、`0x0002932E`、数据块 `0x02AE9F04`。
- 行为：约 3 秒一轮「发请求 → 等 ready → 超时重来」。

### 2. `0x2D5116` / `0x2D533C` 是 UART FIFO 写入器
- `0x2D5116`：`r5 = *(0x026C94FC + 4*ch)`；`ldrb r0,[0x0278A3B8 + 556*ch]; lsls #0x1e; bpl 0x2D518A`（**通道未使能就直接跳过发送**）；使能后逐字节 `strh r1,[r5]` 写入 FIFO，`[r5+0x18]/[r5+0x38]` 是状态/控制，最后 `orr #0x20` 置发送位。
- **队列基址表 `0x026C94FC` 的内容 = 5 个 UART**：`0x7F050000 / 0x7F051000 / 0x7F052000 / 0x7F053000 / 0x7F054000`。
- 通道状态字节基址 `0x0278A3B8`，步长 556 B；实测 **ch0..ch4 全部为 0x00** → 所有通道都"未打开"，因此固件根本没往任何 UART 写过字节（`uart2.bin` 0 字节可印证）。

### 3. 已排除/未奏效的手段
- 4 核同入口、后放对等核、装 postboot1/3/5+osddata/osdover、Timer2 当 tick、`0x0209C4/C8` 合成清零 —— 都不能让通道打开或越过 state=2。
- 主机侧 gdbstub 写 MMIO 无效（读回不变），必须 guest 自己写。

### 4. 下一步（明确）
1. 找「打开通道」的那段初始化：它不引用 `0x0278A3B8` 字面量（全镜像只有 2 处常量池），说明通道结构体指针是**传进去的**（可能在 `0x026C94FC` 附近的结构里，或用 `adr/add` 计算）。用 watchpoint 抓首次写 `0x0278A3BC`（ch0 bit1）反而更快。
2. 若通道由"对端握手"打开，则需要先弄清对端是谁：CPU3 上的 Linux（`cpu_iccdrv.ko` + `libicc`）最可能，可用 QEMU 里的 Linux 端做对端；或按 4 个 UART 之一实现最小对端协议。
3. 备选：把 `0x2D533C` 的回调链截断（强制 ready=1）看固件是否继续走到菜单 —— 能走到就说明这只是可选的日志/诊断通道。

### 5. 强制 ready=1 的实验结果（2026-11-30 17:0x）
- 在 state=2 时把会话对象 `[obj+1]` 置 1：状态机返回 r4=5（成功），此后 PC 主要停在 **`0x6D19BC`**（282/350 次采样），另有 `0x1300C4`(散载)、`0x4CB5B8`(memcpy)、`0x210338`、`0x68E3FE` 等。
- 解读：越过会话等待后固件**进入空闲/等待事件**，说明这条会话通道只是启动序列中的一环，后面缺的是**中断驱动的调度**（tick）。
- 因此下一步最值得做的是让中断真正跑起来，而不是继续绕开会话：
  1. **用 loader3 的向量表**（`_scratch/s1_plain/02_loader3.bin` 前 0xC00 字节，`12 00 00 EA 05 00 00 EA ...` 是 ARM 分支表）替换我们现在自造的 `vectors.bin`，让异常/IRQ 走真机路径；
  2. 打开 SP804 的周期中断（需要先确认固件时间基用的是 ch1，IRQ 24），并且**别把 ch2 当 tick**（会破坏时间基）；
  3. 观察 IRQ 是否进入 loader3 的分派、再进 program 的 ISR；若能进，再回头看会话状态机与 UART 通道是否自洽。

### 6. 第 3 轮新发现：RAM 需要覆盖 0x20000000，且存在"指针被当成指令字"的总线错误
- `-d int` 日志显示两类数据异常（`[s1dbg] exc=4 ...`）：
  - `DFSR 0x1` + `DFAR 0x200001A7/0x20000233`：**地址越过 512MB RAM 末尾**（`-m 512M` 时 RAM 只到 `0x1FFFFFFF`）。把机器内存改成 **1024M** 后这一类消失 → 固件确实会访问 `0x20000000` 以上的窗口（实机服务模式里 `0x20000000–0x203A0000` 也是独立 4MB 区），QEMU 侧需要把这段包进 RAM。
  - 剩下 `DFSR 0x8`（同步外部中止）+ `DFAR 0xE3833027`、`0xE2011001`：这两个值**看起来就是 ARM 指令字**（`orr r3,r3,#0x27`、`and r1,r1,#1`），说明有指针被填成了代码字 → 典型的"跳到错误位置后把数据当指令/把指令当指针"。
- 另一处已修：`aprofile_require_alignment` 在 MMU off 时会把 RAM 当 Device 内存而强制对齐（真机 loader 会开 MMU，RAM 是 Normal）。已在 `target/arm/tcg/hflags.c` 里按研究用放行未对齐访问（`[S1 research harness]` 注释），重编译通过。
- 下一步：① 定位 `0x6C2CFC` 那段（LR=`0x254151`）到底是代码还是数据表，判断是"跳错入口"还是"缺重定位"；② 若属跳表/重定位问题，对照装载记录 `D` 字段（`0x001300C4`/`0x001300E0` 两种）看是否表示"拷贝后是否要做基址修补"。

### 7. `0x6C2xxx` 是 ARM 代码，故障来自「ARM/Thumb 状态错配」
- `0x6C2D48` 的字节 `1e ff 2f e1` = ARMeabi 的 `bx lr`；`0x6C2CFC` = `0c 30 90 e5` = ARM `ldr r3,[r0,#0xc]`；调用方 `0x25414C: blx 0x6C2BA8`（地址偶数 = ARM）。→ **这一段是 ARM 态代码**（VFP 保存/恢复）。
- 用 Thumb 反汇编它会出现 `b #0x6c27ea` 之类无意义跳转，说明我之前的扫描视角错了；故障 `DFAR=0xE3833027` 就是它在 ARM 态下读到"指令字当指针"的结果。
- 结合第 2 轮为过 `vmsr fpscr` 加的 **`cpsr_write_eret` 强制 T=1 启发式**：如果异常返回目标是 ARM 代码，这个启发式会把 T 弄错，导致后续按 Thumb 解码 → 一切都会跑飞。**这是目前最可疑的系统性风险**。
- 下一步（明确顺序）：
  1. 把 T 位启发式改成"只在返回目标确实位于 Thumb 库映射区时才置 T"，或干脆让 `spsr` 保持 CPU 复位时的 T 值并在 ARM/Thumb 之间只靠 `blx/bx` 切换；
  2. 用 `-d in_asm` 抽查 `0x6C2BA8`、`0x6D1858` 是否被当成 ARM 正确解码；
  3. 再看 `DFAR=0xE3833027` 是否消失。

### 8. 第 3 轮的关键修复：ARM 态 `vmrs r3,fpscr` 未被 QEMU 解码 → 连锁 Data Abort
- `-d int` 里 `[s1dbg] exc=1 pc=006c2cc8 lr=00254151`，该地址的指令是 **ARM `vmrs r3, fpscr`（`10 3a f1 ee`）**。QEMU 不把它当 VFP 指令（也不走我们放行的 `vfp_access_check`），直接抛未定义；随后 VFP 上下文保存没写全，`0x52954C` 里拿到的指针是脏的 → `DFAR=0xE3833027/0xE2011001`（都是指令字）两次外部中止。
- 处理：把 `0x6C2CC8` 的这 4 字节补丁成 ARM `mov r3,#0`（`00 30 a0 e3`，保存的 fpscr 视为 0），写在 `_scratch/emu_boot_patches.json` 里（`[S1 research harness]` 性质，只改仿真内存）。
- **效果**：`-d int` 的异常条数从 3 → **0**；状态机之后 PC 进入 `0x2733C8`（UART 发送循环：`strh r4,[r5,#8]` 写数据寄存器、`ldrh r5,[r4,#0xc]; lsls #0x1d; bpl` 等发送就绪），说明**固件已经开始往串口吐字节**。**⚠ 第 4 轮更正：这段不是 UART，是 SSP0 的收包等待，见 §9.4。**
- 注意：这一路径要靠"合成 ready"把会话状态机推过去（`_scratch/vm_ack.py`），否则会停在 `0x210116` 的会话等待里。

---

### 9. 第 4 轮：这台机器上的可复现重建（2026-11-30）

#### 9.1 起点
接手的机器上 **没有 QEMU、没有 `D:/qemu-build`、没有 MSYS2**；上一任的补丁源码只以文字形式留在这里。第 4 轮的目标是「从零重建一套能重复跑出第 3 轮状态的仿真」。

#### 9.2 构建（WSL2，不是 MSYS2）
- 原因：`repo.msys2.org` 实测只有 ~45 KB/s，toolchain 要下几百 MB；`download.qemu.org` 在这台机器上不可达；GitHub 有 ~3 MB/s，Ubuntu apt 正常。所以选 **WSL2 Ubuntu-24.04 + Linux 目标**，脚本本来就是纯 stdlib，整体搬进 WSL 反而少一层端口转发。
- 源码：`_scratch/dl/qemu-9.2.4.tar.gz`（`https://github.com/qemu/qemu/archive/refs/tags/v9.2.4.tar.gz`）→ `/root/s1/qemu-src`，装到 `/root/s1/qemu-install`。
- 一键重建：`_scratch/qemu_harness/build.sh`（幂等；`S1_QEMU_SRC`/`S1_QEMU_PREFIX` 可改路径，`reconfigure` 强制重配）。
- 补丁：`_scratch/qemu_harness/patch_qemu.py`，13 条 `[S1 research harness]` 补丁 + 2 条 REPLACE_ALL（掩码更正、`CPU_INTERRUPT_DEBUG` 别名），外加从 `_scratch/upstream/s5-emulator/qemu/` 覆盖安装 `s5.c/s5-rtos.c/s5-rtc-peer.c/board-setup.h` 与自写 `s1.c`，并注册进 `hw/arm/meson.build`。
- 编译期踩过的坑（都已在脚本里修掉）：
  - `target/arm/cpu.h` 不能从 `hw/` 里 include（`#error cpu.h included from common code`）→ 用 `cpu-qom.h`；
  - `CPU_INTERRUPT_DEBUG` 被 `include/exec/poison.h` 毒化（hw 代码不能用）→ 本地 `#define S1_CPU_INTERRUPT_DEBUG 0x0080`（值来自 `include/exec/cpu-all.h:260`）；
  - `GTIMER_*` 要 `#include "target/arm/gtimer.h"`（`PHYS=0,VIRT=1,HYP=2,SEC=3`）；
  - `--enable-vexpress/--enable-pl022` 不是 configure 选项（Kconfig 符号）→ 在 `hw/arm/Kconfig` 的 `VEXPRESS` 里 `select PL022`；
  - 用文本工具写含 `\n` 的补丁串会被双重转义 → `patch_qemu.py` 统一用 `L = chr(10)` + `L.join()`。

#### 9.3 工具链修正（都影响可观测性/速度）
- **`_scratch/qarm.py`**：
  - `RSP.send_ack = False`。QEMU 9.2 的 gdbstub 收到客户端 `+` ACK 后每包慢约 **42 ms**（实测：同 30×0x400 字节写，`ack=True` 1.275 s vs `ack=False` 0.006 s）；关掉后散载 60 s → 12 s。
  - 超长 `M` 包自动切分（`(packet_size-32)//2` 字节/包）。
  - `serial=` 参数（`-serial file:<path>`），`vm_ack.py` 用 `S1_UART` 环境变量接入。
- **`_scratch/qemu_harness/probe_stall.py`**：装载固件 → 合成 ready → 每 5 ms 采样 → 命中 `0x2733C8` 时 dump 寄存器与关键内存；每轮修复 `0x209C0..0x209CC` 被写回的 `0xF0F0F0F0`。
- **`_scratch/qemu_harness/disas.py`**：capstone 反汇编 + Thumb BL 调用者扫描（`python3 disas.py <va> [count]` / `callers <lo> <hi>`，数据源 `_scratch/qemu-rtos/ack/program.bin`，`BASE=0x130000`）。

#### 9.4 更正：`0x2733C8` 是 SSP0 收包等待，不是 UART 发送
- 现场：`r4=0x7F040000`，`[r4]=0x0607`（PL022 `CR0`）、`[r4+4]=0x02000000`（`CR1`，SSE=1）、`[r4+0xc]=0x03000000`（`SR`，**bit2 RNE=0**）。
- 反汇编：`0x2732F8` = SSP 配置（写 `CR0/CR1`）；`0x273348` = 5 字节包装；`0x273362` = 半双工传输：`CR1|=SSE` → 等 `SR.TFE`(bit0) → `strh rX,[ctrl,#8]` 写 DR → **等 `SR.RNE`(bit2)** → `ldrh rX,[ctrl,#8]` 读 DR → `strb rX,[buf],#1`；CS 通过 `str 0x10000000 → [0x7F080090]`（ch1 是 `0x7F080410`）切换；末尾清 SSE。等待点 `0x2733C8` = `ldrh r5,[r4,#0xc]; lsls r5,#29; bpl`。
- 调用者：镜像内 Thumb BL/BLX 落进 `0x273280..0x273420` 的只有 `0x27335C → 0x2732F8`；`0x273348/0x273362/0x2732F8` 的无字面量引用 → 是**运行时重定位进运行队列**的入口（与散载记录的 `hnd` 字段对应）。
- 为什么出不来：`s5-rtos.c` 的 `s5_rtos_spi_probe_data_ops`（data_gate）故意 hold 住 SSP0 的 DR，不替对端回数据。实验开关 `S1_SPI0_DR=1` 让它自己回零（跳过 data_gate，PL022 处理 DR），结果固件 **12 s 内跑到 `pc=0x70523638`**（外设空间，`r9=0x70028000`），即「无来源的零响应」会把固件带飞；默认（hold）稳定停在 `0x2733C8`。
- 上游对照：`_scratch/upstream/s5-emulator/menu-boot-rtos/README.md` 同样停在串行对端，并明确拒绝合成响应（`menu_booted=false`）。

#### 9.5 复现命令
```bash
wsl -d Ubuntu-24.04 -u root -- bash /mnt/e/Project/S1/_scratch/qemu_harness/build.sh   # 重建
cd /mnt/e/Project/S1
export S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm
python3 _scratch/vm_ack.py                                      # 合成 ready，跑到 0x2733C8
S1_UART=_scratch/qemu-rtos/probe/uart.log python3 _scratch/qemu_harness/probe_stall.py 12
python3 _scratch/qemu_harness/disas.py 0x2732b0 0x140
```
预期：`exc=` 共 9 条且全部被 managed-fpu 钩子处理；PC 直方图 `2733C8:96`；`uart.log` 为空（固件还没走到写 PL011）。

#### 9.6 下一步（从这份笔记继续）
1. 找 SSP0 应答载荷语义（帧格式已在 §10 抓到）：`0x26F614` 的调用者、`0x026E0981` 上的 watchpoint。
2. 中断通路：真实向量表（`_scratch/s1_plain/02_loader3.bin` 前 `0xC00`）+ SP804 周期中断（IRQ 24），看能否进入固件 ISR。
3. `s1-linux` 补 console（内核无串口驱动）。

### 10. 第 5 轮（2026-11-30 晚）：SSP0 帧协议实测

#### 10.1 新工具
- `hw/arm/s1_ssp_peer.c/.h` + patch 13：`S1_SSP0_PEER=1` 时把一个 **SSIPeripheral** 挂到 SSP0 的 SSI 总线（`PL022(spi)->ssi`），固件每发一帧就写进 `S1_SSP0_TRACE`（默认 `/tmp/s1-ssp0.log`），默认回 `0xFF`（空闲总线，不编造回包）。PL022 在 QEMU 里不驱动 SSI CS，所以帧边界用协议终止符 `0xA0` 还原。
- `S1_SSP0_MODE=ack|echo`：两个**假设**应答（`ack` = 每帧 `20 00 00 00 a0`；`echo` = `20 <请求字节1..3> a0`），默认关闭。

#### 10.2 抓到的协议（证据见 §10.3）
- 5 字节定长帧，末字节 `0xA0`；首字节是命令：实测出现 `F5/F4/F0/F2/F3/F1` 和 `E3/E4/E1`，另有 `7A/66/67` 等。
- 发送路径：`0x26F624` = `transfer(0, tx, rx)` → `0x273362`（5 字节半双工）；`0x26F62E` 批量发 9 条**镜像内预置帧**（帧池 `0x00CDCA34`）；`0x26F6F6` 现场拼 `E3/E4/E1` 三种帧。
- 首帧序列：`F5 02 00 00 A0`、`F4 01 00 00 A0`、`F0 00 00 03 A0`、`F2 77 90 00 A0`、`F3 01 00 00 A0`、`F0 01 00 03 A0`、`F1 01 00 00 A0`、`F2 33 90 00 A0`、`F2 11 90 00 A0`、`E3 00 02 00 A0`、`E4 AC 97 00 A0`、`E1 11 21 00 A0`、`7A 07 00 00 A0`；之后是大量长帧（疑似把内存块当数据往外送）。
- 应答检查 `0x26F614`：读接收缓冲 `0x026E0981`，要求 `[0]==0x20 && [4]!=0`，否则重试/超时。→ 对端应答应为 `20 xx xx xx a0` 形态。

#### 10.3 实验结果
| 模式 | 结果 |
| --- | --- |
| 无 peer（默认 data_gate hold） | 稳定停在 `0x2733C8`，PC 直方图 `2733C8:96` |
| peer 回 `0xFF` | 通过 `0x2733C8`，933 帧后经间接跳转跑到 `0x703B6740` |
| `ack` = `20 00 00 00 a0` | 同样越过等待，随后跑到 `0x7044E9C0` |
| `echo` = `20 <req1..3> a0` | 跑到 `0x703BD9EE` |

三者在跑飞点上都**没有异常**（`exc=` 0 条），说明是数据相关的间接跳转（`blx` 到垃圾指针）——应答载荷被当作状态/数据/函数索引使用，**不能靠猜**。

#### 10.4 采集/复现
```bash
export S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm
S1_SSP0_PEER=1 S1_SSP0_TRACE=/tmp/s1-ssp0.log python3 _scratch/qemu_harness/probe_stall.py 12
S1_SSP0_PEER=1 S1_SSP0_MODE=ack S1_SSP0_TRACE=/tmp/s1-ack.log python3 _scratch/qemu_harness/probe_stall.py 12
```
帧去重：解析日志里的 `FRAME n len=5: .. .. .. .. ..` 行即可。

#### 10.5 后续判断
- 最可能是「EC/PMIC 类寄存器端点」：`F0..F5` = 写/读不同寄存器组，`E1/E3/E4` = 另一组带 24 位载荷的命令；应答 `[1..3]` 是读回的数据或状态位。
- 下一步优先级：① 反汇编 `0x26F614` 的调用者看 `0x026E0981+1..3` 的用途；② 在 `0x026E0981` 打 watchpoint；③ 用 `echo` + 1 ms PC 采样锁第一次跑飞分支；④ 有实物则直接逻辑分析 SPI0 引脚。

## 11. 第 6 轮（2026-11-30 晚）：对端应答、追踪工具、可调试 VM

### 11.1 修复：`s1-ssp0-peer` 的返回值
第 5 轮的 `s1_ssp_peer_transfer()` 末尾固定 `return 0xff;`，所以 `S1_SSP0_MODE=ack|echo`
**从未真正驱动 SSI 总线**（三模式结果相同只是日志差异）。已改为 `return reply;`
（无 `S1_SSP0_MODE` 时仍回 `0xff` 表示空闲总线）。修复后 `ack`/`echo` 才进入固件的
`0x026E0981` 接收缓冲。

### 11.2 三模式实测（应答真正上总线后，`probe_stall.py`）
| 模式 | 总线回包 | 结果 |
|---|---|---|
| 无 peer（默认） | 无 | `pc=0x2733C8` 稳定停住（SSP0 等 RX） |
| peer，无应答 | `0xff` | `acked=1`，随后 `pc≈0x703AE8B0` 跑飞 |
| peer，`ack` | `20 00 00 00 a0` | `acked=2`，`pc≈0x703DC11A` / `0x7091F282`（每次不同） |
| peer，`echo` | `20 <req1..3> a0` | 同样越过 `0x2733C8` 后跑飞 |

三种都会**无异常**地跳进 `0x70xxxxxx`（未建模 MMIO 区）乱跑，且同一模式不同次运行
终点不同 → 属于「固件拿到答案后走了数据相关的间接跳转」。合成应答不足以继续。

### 11.3 两条死路（勿重试）
1. **在 `gen_bx()` 里注入 helper 追踪**（`patches_bx.py`：helper.h/op_helper.c/translate.c 三处）
   编译可过，但运行即 **QEMU SIGSEGV**（`dmesg`: `potentially unexpected fatal signal 11`，
   崩溃在 TCG 代码里），连无 peer 的基线也会崩。源码已从 tarball 单文件还原
   （`restore_bx.sh`），补丁保留但需 `S1_ENABLE_BX_TRACE=1` 才启用。
2. **`-d exec` 日志**：同样会让 QEMU 在 `0x6D1858/0x6D1860`（vmsr/vmrs 区）附近
   SIGSEGV；而且 `-D` 指向 NTFS 时写日志慢到 RSP 超时。定位间接跳转不能用它。

### 11.4 稳定性与可复现
- 无 peer：`vm_ack.py` 每次都到 `pc=0x2733C8`（直方图 `2733C8:96`），`crashes-delta=0`。
- 构建：`_scratch/qemu_harness/build.sh`（`S1_QEMU_SRC`/`S1_QEMU_PREFIX` 可覆盖）在干净
  tarball 上重复通过；`-M help` 有 `s1-linux`/`s5-linux`/`s5-rtos`。

### 11.5 一键可调试 VM（本轮交付）
`_scratch/qemu_harness/vm_hold.py`（Windows 侧 `_scratch/qemu_harness/run_vm.sh` 封装）：

```bash
wsl -d Ubuntu-24.04 -u root -- env WSL_UTF8=1 \
  bash /mnt/e/Project/S1/_scratch/qemu_harness/run_vm.sh
# 输出：stall reached: True  pc=002733C8  acked=1
#       gdb target: 127.0.0.1:<port>   (target remote 127.0.0.1:<port>)
# 加 --hold / HOLD=1 让 QEMU 保活，供 gdb 连上调试
```

实测 2026-11-30 21:16：`stall reached: True pc=002733C8 acked=1`，gdb 端口打印正常，
证据目录 `_scratch/qemu-rtos/vm/`（program.bin/cmdline.txt/qemu-stderr.log/…）。

### 11.6 当前判断
- **VM 层已可调试**：QEMU 可复现构建、gdb 可连、固件跑到 SSP0 等待点、现场可导出。
- **固件层未跑通**：卡在 SSP0 对端应答语义（`F0..F5`/`E1/E3/E4/E5` 5 字节帧；检查点
  `0x26F614` 要求 `[0]==0x20 && [4]!=0`）。合成应答会让固件跳进未建模空间乱跑。
- 继续的条件（按性价比）：① 真机 SPI0 逻辑分析抓一帧真实对端流量；② 在 `0x026E0981`
  打读 watchpoint 反查消费者语义；③ 换 loader3 真向量表 + SP804 IRQ24 把中断通路跑起来
  （与 SSP0 可能是同一事件循环的两个入口）。

**gdb 实测（2026-11-30 21:33，`gdb-multiarch` 15.1）**：

```
$ gdb-multiarch -batch -ex "set architecture arm" -ex "target remote 127.0.0.1:<port>" \
      -ex "info registers pc sp lr cpsr" -ex "x/4i \$pc"
0x002733c8 in ?? ()
pc   0x2733c8   sp   0x3405b0c   lr   0x7f081c00   cpsr 0x133
=> 0x2733c8: lsls r5, r5, #29
   0x2733ca: bpl.n 0x2733c6
   0x2733cc: ldrh r4, [r4, #8]
   0x2733ce: strb.w r4, [r2], #1
```

注意：QEMU 的 gdbstub 一次只服务一个调试器，`vm_hold.py --hold` 会在保活前主动
关闭自己那条 RSP 连接（否则 gdb 会卡在 `vMustReplyEmpty` 超时）。装 gdb 客户端：
`apt-get install -y gdb-multiarch`（Ubuntu 源偶发 502，需重试）。

---

## 12. 中断通路与自动化回归（2026-11-30 第 7 轮）

### 12.1 结论

QEMU 里 **SP804 周期中断 → GIC → CPU IRQ → 运行期向量表（VBAR=0）→ 处理程序 → 返回** 这条链路已经端到端打通，
`_scratch/qemu_harness/irq_fw.py` 一次运行拿到 `IRQ exceptions taken: ≈11000`、handler 计数器 `≈11000`（100 µs 周期，
25 s），并且返回后固件仍停在它自己的 `0x2733C8` 等待点。

### 12.2 必须记住的四个事实

1. **gpio 编号不是中断号**：`hw/intc/arm_gic.c: gic_set_irq()` 里 `if (irq < GIC_INTERNAL_NUM)` … SPI 换算成 `gpio + 32`。
   s5-rtos 用 `qdev_get_gpio_in(gic, 4 + 2*i)` 连 SP804#i ⇒ **SP804#0 的 timer0 = SPI 36，timer1 = SPI 37**。
2. **SPI 要写 ITARGETSR**：`GICD_ITARGETSR` 基址 `0x800`，SPI 36 在 `0x824`；使能在 `GICD_ISENABLER1 = 0x1104`（bit4）。
   只写 ISENABLER 不写 target，中断永远不会到 CPU（这就是之前 `IRQ lines: 0` 的一个原因）。
3. **ARM 模式向量槽里放的是指令**：异常入口执行 `0x18` 处的 ARM 指令，不是读指针。要写 `b handler`：
   `struct.pack("<I", 0xEA000000 | (((handler - 0x20) >> 2) & 0xFFFFFF))`。把 `0x00101000` 当指针写进去 → CPU 把
   `0x00101000` 当指令执行 → PC 跑进 `0x400~0x464`（loader3 代码区），这是之前"跑飞"的真正原因。
4. **执行状态**（guest 用 `MRC p15` 读出来，gdbstub 读不到 CP15）：固件停机时 `SCTLR=0x00C50078`（bit30 TE=0 ⇒
   异常入口是 **ARM 态**）、`VBAR=0x00000000`、`CPACR=0xC0F00000`。所以 **handler 必须是 ARM**，而"使能例程"是在固件
   Thumb 上下文里被调用的、**必须是 Thumb**；例程 `bx lr` 返回时 `lr` 必须带 Thumb 位（`pc|1`），否则切回 ARM 解码同样跑飞。

### 12.3 新增工具

| 文件 | 作用 |
|---|---|
| `_scratch/qemu_harness/thumb/handler_arm.S` | ARM 处理程序：清 `Timer0INTCLR`、`++[0x00100400]`、`GICC_EOIR`、`subs pc, lr, #4` 返回 |
| `_scratch/qemu_harness/thumb/enable.S` | Thumb 使能例程：`ISENABLER1=0x10`、`ITARGETSR 0x1824=0x01010101`、`LOAD=2700`、`CTRL=0xE2` |
| `_scratch/qemu_harness/thumb/gicstub_arm.S` | ARM 桩：开 `GICD_CTLR/GICC_CTLR/PMR`（不使能中断）后跳 `0x00130004` |
| `_scratch/qemu_harness/thumb/sysregs.S` | 把 `SCTLR/VBAR/CPACR/CONTEXTIDR` 抄进 RAM，绕开 gdbstub 读 CP15 的限制 |
| `_scratch/qemu_harness/irq_fw.py` | 端到端中断通路验证（loader3 向量表 + 固件 + 探针 handler） |
| `_scratch/qemu_harness/irq_sysregs.py` | 读 `SCTLR/VBAR/CPACR` |
| `_scratch/qemu_harness/irq_min.py` | 无固件最小中断测试（纯 stub） |
| `_scratch/qemu_harness/run_regression.py` | 一条命令三场景带断言回归，失败非零退出，报告 `_scratch/qemu-rtos/regression/report.md` |
| `patch_qemu.py` 第 14/15/16 条 | `S1_LOG_IRQ` 异常日志、`S1_LOG_GIC`（`gic_set_irq`）、`S1_LOG_SP804`（`sp804_set_irq`） |

### 12.4 复现

```bash
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm \
    python3 _scratch/qemu_harness/irq_fw.py 45
# 期望：stalled at 0x002733C8: True / IRQ exceptions taken: >10000 / handler counter: >10000

S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm \
    python3 _scratch/qemu_harness/run_regression.py
# 期望：baseline PASS / irq PASS / gdbstub PASS -> 3/3 passed
```

2026-11-30 实测：`baseline 12.8s`、`irq 9.3s`（10987 次中断）、`gdbstub 3.3s`，**3/3 通过**。

### 12.5 判据（出问题先看这个）

- `IRQ exceptions taken: 0` 且 PC 在 `0x400~0x464` → 向量槽内容被当指令执行（写了指针而不是 `b`），或桩/例程的 ISA 与当前状态不符。
- `IRQ exceptions taken: 1`、counter 仍 0 → 中断只进了向量，处理程序没被跑到（通常是 handler 用了 Thumb 而入口是 ARM）。
- counter 在涨但固件状态不再前进 → handler 没清 `Timer0INTCLR`/`EOIR`，中断风暴把固件饿死。
- SPI 号写错（用 4/5 而不是 36/37）→ `gic_set_irq` 日志里有对应线，但 CPU 永远不进 IRQ。

### 12.6 下一步

1. **让固件自己的 ISR 接这条线**：固件目前还没给 `0x18` 装真正的处理程序（loader3 槽位是 `b .`），拿到固件的 IRQ 处理入口后替换探针 handler 即可。
2. tick 语义：`+0x20` 时间源块保持 free-run（不能改成周期，改成周期会让固件停在 `0x37A6FE`），周期中断用 `+0x00` 块（SPI 36）。
3. SSP0 对端协议仍是主界面之前的主墙（§10/§11）。

## 15. 第 8 轮（2026-11-30 22:xx）：越过 SSP0 之后——EC 事件循环、关机分支、空闲循环

### 15.1 这轮要回答的问题

第 6 轮留下的问题是「固件在 `0x2733C8` 等 SSP0 应答，应答字节的语义是什么」。本轮的做法是把「应答」和「后续走向」分开观测：
`_scratch/qemu_harness/suspend_caller.py` 用 gdbstub 断点法（`Z0,384baa,2`）在真正的调用点抓现场，
`_scratch/qemu_harness/boot_explore.py` / `boot_irq_go.py` 做「改一处、看下一段」的实验。

### 15.2 关键事实：调用 `0x384BAA`（DRAM 自刷新 + park）的**真实调用者**

断点命中记录（`S1_SSP0_MODE=ack`，20 s 内稳定命中）：

```
hit pc=0x00384BAA lr=0x002ED34B cpsr=0x20000133
r0=00 00 02 6B  r1=00000000  r4=00000001  r8=0x026CE8EC  r10=0x001C9000  sp=0x03405B28
```

即调用点不是静态扫描时以为的 `0x3BB358`，而是 `0x2ED346`：

```
0x2ED2EA  movs r1,#0xc ; add r2,sp,#4 ; bl 0x26E82A        ; "取 EC 事件 0xC"
0x2ED2F4  ldrb r0,[sp,#4] ; lsls r0,#0x18 ; bpl 0x2ED314   ; bit7 = 0 -> 普通分支
0x2ED2FC  ldrh r1,[r5] ; cmp r1,#0 ; bne 0x2ED314
0x2ED302  bic r0,#0x80 ; strb r0,[sp,#4] ; bl 0x26E8B6     ; 清 bit7 回写
0x2ED31C  ldrh.w r1,[sp] ; cmp r1,fp ; bhs 0x2ED2EA
0x2ED324  bl 0x2ED0E8
0x2ED330  ldrh r0,[r0,#0x1c] ; cmp r0,r1 ; bhi 0x2ED346
0x2ED336  ldrh.w r0,[sl,#0xec] ; cmp r0,r6 ; bls 0x2ED346
0x2ED346  bl 0x384BAA                                      ; -> 关机/自刷新 + park
```

结论：这是 **EC 事件循环（事件号 0xC）**；事件字节 bit7 置位时按「关机/低电类事件」处理，
并且**只有阈值条件满足才真的关机**（`[r8]+0x1c` 与栈上计数比较、`[sl+0xec]` 与 r6 比较）。
我们的 stub 只是给了「任意 0x20 开头的 5 字节帧」，让这条路径每次都成立——不是固件"莫名其妙"要关机。

### 15.3 把这一次关机调用 NOP 掉之后：固件进入空闲循环

`boot_explore.py` 把 `0x2ED346` 的 `97 f0 30 fc`（`bl 0x384BAA`）改成 `nop;nop`，其余不动，启动路径变成：

```
0x1300C4 → 0x210116 → 0x37A6FE → 0x2D4194/0x2D4536 → 0x27342C/0x273474 → 0x2B5E92 → 0x21EB2A
```

`0x21EB1C` 起是**空闲循环**：

```
0x21EB1C  bl 0x223BBE
0x21EB20  bl 0x34497C
0x21EB24  dsb sy
0x21EB28  wfi
0x21EB2A  nop.w
0x21EB2E  bl 0x344968
0x21EB32  b 0x21EB1C
```

即：固件初始化完成、进入 idle，靠 `wfi` 等下一个事件。**这是本轮最大的进展**——
从"卡在 SSP0 等待"推进到了"固件自己的 idle 循环"。

### 15.4 为什么给它 100 µs 的 tick 也叫不醒

`boot_irq_go.py` 在 idle 时装好 `0x18 -> 0x00101000` 的 ARM 处理程序，并用 host 侧 MMIO 写
`GICD_ITARGETSR(0x70001824)=0x01010101`、`GICD_ISENABLER1(0x70001104)=0x10`、
`SP804#0 LOAD/CTRL`（SPI 36 = timer0），结果 **handler 计数 = 0**：中断一次都没进来。

原因在 cpsr：idle 循环里是 `cpsr=0x600001B3`，**I 位 = 1（IRQ 屏蔽）**。
也就是说这段 idle 是「屏蔽中断的等待」，它在等的是**别的核/别的事件**（不是我们的定时器）。
（顺带解释：在 `wfi` 处用 gdbstub 改 `pc` 会"卡住"——vCPU 处于 WFI 停止态，需要我们给它一个真实事件才行。）

### 15.5 本轮产物与复现

| 脚本 | 作用 |
| --- | --- |
| `_scratch/qemu_harness/suspend_caller.py` | 断点法抓 `0x384BAA` 的调用者（含 boot 内联、peer 标志修复、会话 ack） |
| `_scratch/qemu_harness/boot_explore.py` | NOP 掉关机调用，记录去重 PC 序列（`_scratch/qemu-rtos/explore/path.txt`） |
| `_scratch/qemu_harness/boot_irq_go.py` | 同上 + idle 时 host 侧武装 timer/GIC，验证中断能否唤醒 |

```bash
# 抓到"谁要关机"
S1_SSP0_PEER=1 S1_SSP0_MODE=ack python3 _scratch/qemu_harness/suspend_caller.py
# 跳过这一次关机，看下一段
S1_SSP0_PEER=1 S1_SSP0_MODE=ack python3 _scratch/qemu_harness/boot_explore.py 15
# 再给它一个 tick（结论：I=1，不会被唤醒）
S1_SSP0_PEER=1 S1_SSP0_MODE=ack python3 _scratch/qemu_harness/boot_irq_go.py 15
```

回归工具未受本轮影响：`python3 _scratch/qemu_harness/run_regression.py` 仍是 3/3
（baseline 12.7 s / irq 9.2 s / gdbstub 3.3 s，IRQ 10918 次、计数 10917）。

### 15.6 判断与下一步

- 剩余缺口不再是"某条指令没实现"，而是**外部世界模型**：EC 事件字节的语义（0xC 事件 bit7 何时该置位、
  阈值来自哪个电池/电源寄存器的值）、以及 idle 在等的那个跨核/跨器件事件。
- 若要继续推进，性价比最高的顺序：
  1. 把 `0x26E82A`/`0x26E8B6` 这一对 EC 读写函数彻底解出来（事件号 → 结构体布局），据此实现**语义化 EC 模型**，
     而不是"任意 0x20 帧都 OK"；
  2. 对照真机的 EC/PMIC 行为（逻辑分析仪或真机 dmesg）校准事件字节；
  3. 之后再谈主界面（UI 在主核 Linux 侧，需要先有可用的内核/显示链路）。

### 15.7 两个负结果（省后来者一次重复）

1. **在 idle 里 poke 邮箱**：把 `0x209C0/C4/C8/CC` 与屏障 `0x2100D4` 都写 1（`S1_IDLE_POKE=1`），
   idle 循环仍在 `0x21EB2A`，不被唤醒。
2. **让四个核都从 `entry+4` 启动**（`S1_ALL_CORES=1`，替代 park）：能看到副核短暂跑到
   `0x224470/0x297BD0/0x298C47`，但 CPU0 最终仍回到 `0x21EB2A` 的 `wfi`。
   → idle 等的不是这两个邮箱，而是别的事件（EC 状态、时钟/PMIC，或副核注册的某个句柄）。
3. **在 `wfi` 处用 gdbstub 直接改 `pc` 无效**（`pc` 一直停在 `0x00101100`）：vCPU 处于 WFI 停止态，
   必须先有真实事件才能继续；这也是 `boot_irq_go.py` 走「host 侧武装 GIC/timer」而不是「改 pc」的原因。

## 16. 第 9 轮（2026-11-30 22:5x）：四核 PC 普查与 idle 性质判定

### 16.1 工具

`_scratch/qemu_harness/cpu_survey.py`：与 `boot_explore.py` 同样的启动路径（NOP 掉 `0x2ED346` 的关机调用），
每 20 ms 对 **4 个 vCPU 分别** `select_thread(cpu)` + 读 PC，最后按核打印 PC 直方图。

### 16.2 结果（`S1_SSP0_PEER=1 S1_SSP0_MODE=ack`，12 s）

| 核 | PC 分布 | 说明 |
| --- | --- | --- |
| cpu0 | `0x0021EB2A` ×95（+ 少量一次性 init 点 `0x2126E8/0x37A6FE/0x2734xx/0x2D4FC6`） | 主核进入 idle |
| cpu1 | `0x00100304` ×95 | 我们放在 park 里的 `b .` |
| cpu2 | `0x00100304` ×99 | 同上 |
| cpu3 | `0x00100304` ×99 | 同上 |

- 会话对象指针 `0x002E9EB4` 读出来是 0（这一步的 gdbstub 读超时了，值是失败路径的兜底）——
  说明**运行到 idle 之后 gdbstub 的读请求会超时**（vCPU 在 WFI 停止态、且会话对象已释放）。
  这也是本轮改脚本时踩过的坑：`state` 读取必须 `try/except`。
- 结论：**固件只启动 CPU0，副核由固件自己留在原地**（真实机器上副核也常由 SRC 寄存器按需启动），
  所以 idle 不是"等副核"。

### 16.3 idle 的性质（结合 §15）

- idle 循环 `0x21EB1C` 匿名（无 BL 调用者，靠顺序落入），体内 `bl 0x223BBE`（一串
  `ldr r0,[pc]=槽位; ldr r0,[r0]; bl 0x54F34A` 的"遍历/刷新"式调用）→ `bl 0x34497C` →
  `dsb sy` → `wfi` → `bl 0x344968` → 回跳。
- idle 里 `cpsr=0x600001B3`（I=1）：这是**关中断的空闲**，说明它等的不是普通 IRQ，
  而是 FIQ/异步事件或跨器件事件。
- 本轮已排除的唤醒手段：写 `0x209C0..CC` 邮箱、写屏障 `0x2100D4`、四核都从 `entry` 启动、
  host 侧武装 SP804#0（SPI 36）100 µs tick（handler 计数 0）。详见 §15.7。

### 16.4 判断

到这一层，QEMU 侧的"能跑的东西"已经跑尽：固件完成了自身的早期初始化（含 EC 初始化、SSP0 交互），
最后停在**屏蔽中断的低功耗空闲**里等外部世界的信号。要继续往上走，缺的是「外部世界模型」：
EC 事件字节语义（事件 `0xC` 的 bit7 与阈值字段从哪来）、以及 S1 的供电/时钟/FIQ 事件源。
这已经超出"补一条指令/一个寄存器"的范围，需要用真机（逻辑分析仪或真机 dmesg）来校准。

## 17. 第 10 轮：EC 访问器解剖（0x26E82A / 0x26E5E0 / 0x26E6B4）

### 17.1 0x26E82A(index_from, index_to, buf) —— EC 寄存器**批量读**

```
0x26E82A  push.w {r4-r8,sb,sl,lr}
0x26E82E  mov r5,r1 ; mov r6,r2 ; cmp r0,r5 ; mov r4,r0 ; mov.w r8,#1
0x26E83A  bls 0x26E83E ; mov r5,r4            ; 保证 from <= to
0x26E83E  movs r0,#0x11 ; bl 0x387340         ; 互斥锁 0x11（信号量）
0x26E846  bl 0x26E6B4                         ; 取得 EC/SPI 控制器上下文
0x26E84A  movw r7,#0x420
0x26E850  add.w r0,r7,r4,lsl #1 ; mov r1,r6 ; bl 0x26E5E0   ; 读一个 16 位“寄存器”
0x26E85A  adds r4,#1 ; mov r8,r0 ; adds r6,#1 ; uxtb r4,r4
0x26E862  cmp r4,r5 ; bls 0x26E850
0x26E866  ... 释放锁（0x3873B8） ; mov r0,r8 ; pop
```

- 第一个参数是**寄存器索引（不是地址）**：`addr = 0x420 + index*2`，逐个读进用户缓冲区（每项 1 字节，`uxtb` 递增），
  返回值是最后一次传输的状态（`r8`）。
- `0x26E6B4` 只是 `movs r2,#8; movs r1,#0; movs r0,#3; b.w 0x27303E` —— 走的是 SSP0（通道 3）的初始化/取上下文。
- 也就是说：固件读 EC 用的是 **SSP0 上的“按索引读 16 位寄存器”协议**，索引 0x420 起的区域就是 EC 寄存器窗口。

### 17.2 0x26E5E0 —— 单次 EC 传输 + CS 门铃（关键新事实）

字面量池（`0x26E9D0` 起）：

| 地址 | 值 | 含义 |
| --- | --- | --- |
| `0x26E9D0` | `0x10000001` | 写到 CS 门铃的值 |
| `0x26E9D4` | `0x7F081C0C` | **SSP0 CS 门铃寄存器**（`s5-rtos.c` 的 `spi0_cs_capture` 尾部 `0x7f081c00` 区间） |
| `0x26E9D8` | `0x026E0939` | 帧/回复缓冲（写命令用） |
| `0x26E9DC` | `0x00CDCA27` | 帧池（`0x00CDCA34` 前的 13 字节头） |
| `0x26E9E0` | `0x028D9A68` | 另一块 staging（与 `10_dram_sleep` 的 `0x028D8240` 同一段） |

`0x26E5E0` 开头 `ldr r4,[pc,#0x3F0]`（= `0x7F081C0C`）、`str r1,[r4]`（r1=`0x10000001`）→ **拉 CS**；
随后在栈上组 5 字节帧（`[0]=[1]=[2]=0xFF`、`[0xC]=地址高字节`、`[0xD]=地址低字节`、`[0xE]=0xFF`），
再走 `0x27303E/0x2733EC` 那条 SSP0 传输路径。→ **CS 是我们没建模的那部分**（QEMU 的 PL022 不发 `set_cs`，
所以我们的 peer 只能靠 `0xA0` 终止符切帧；真实硬件上 CS 由 `0x7F081C0C` 门铃控制）。

### 17.3 对帧协议的修正解释

结合 §6.5.2 抓到的帧：

- `F0..F5 <a> <b> <c> A0`：EC **读**命令族（`a/b` 更像 16 位寄存器索引，`c` 是长度/类型），
- `E1/E3/E4/E5 <3 字节> A0`：EC **写**命令族（24 位载荷），
- 应答 `20 xx xx xx a0`：`[0]=0x20` 是“正常应答”标记，`[1..3]` 为返回数据。
  我们的 stub 恒给 0，等于告诉 EC 侧“所有寄存器都是 0”，这与“事件 0xC bit7 被置位 → 关机分支”是自洽的。

### 17.4 本轮结论

- EC 接口的**调用形态**已经清楚（索引读、门铃拉 CS、SSP0 传输、应答 0x20 头），但**寄存器语义**（哪个索引是什么、
  哪些位代表电源/电池/事件）仍未解出——需要真机采样或更长的静态分析（索引 → 结构体字段的映射在 `0x26E6BE`
  之后的解析代码里）。
- 代码与证据：`_scratch/qemu_harness/disas.py`（反汇编）、`_scratch/qemu-rtos/ssp0/frames-*.txt`（帧样本）。

## 18. 第 11 轮：应答载荷 A/B（ones 模式）与「关机判定不是看载荷」

### 18.1 新增能力

- `_scratch/qemu_harness/s1_ssp_peer.c` 增加第三种假设模式 `S1_SSP0_MODE=ones`：
  每帧回 `20 ff ff ff a0`（“EC 寄存器读出来都是 0xFF/空”）。
- `_scratch/qemu_harness/boot_explore.py` 增加 `S1_KEEP_SUSPEND=1`：**不**把 `0x2ED346` 的
  `bl 0x384BAA` 换成 NOP，用于和“已改”版本做 A/B。

### 18.2 结果

| 配置 | 结果 |
| --- | --- |
| `S1_SSP0_MODE=ack`，**不**改镜像（`S1_KEEP_SUSPEND=1`） | 仍走关机/自刷新路径，最终在 `0x7003xxxx` 外设区执行（§15 已见） |
| `S1_SSP0_MODE=ones`，**不**改镜像 | **同样**走关机路径，PC 走到 `0x7003194C / 0x7003D4A2 / 0x70048430 …` |
| `S1_SSP0_MODE=ones`，NOP 掉关机调用 | 正常推进到 idle `0x21EB2A`（与 ack 相同） |

- 结论：**关机分支的触发与应答载荷（0x00 还是 0xFF）无关**，它来自 `0x2ED334/0x2ED33C` 那两处
  **阈值比较**（`[r8]+0x1C` 与栈上计数、`[sl+0xEC]` 与 `r6`）。也就是说，固件在“EC 事件 0xC”路径上，
  只要那两个计数条件成立就关机；我们的模拟让这些计数值一直是 0 / 未初始化值，所以每次都成立。
- 这也解释了为什么此前 `ack`/`echo` 两种“语义猜测”都走到同一条死路：**它们改的是载荷，改不动计数器**。

### 18.3 下一步（给后来者）

1. 断点法继续往下：在 `0x2ED324`（`bl 0x2ED0E8` 之后）下断，看 `[r8]+0x1C`、`[sl+0xEC]`、`r6`、栈上计数各是什么，
   反推这两个“阈值”是配额/启动次数/电池电压。
2. 若确认是“启动计数器”，可以考虑在 harness 里把对应 RAM 值初始化成合理值（而不是改代码），这属于**环境建模**而非伪造协议。
3. 顺带：`S1_SSP0_MODE=ones` 与 `S1_KEEP_SUSPEND` 已固化进脚本，可直接复用做对照实验。

回归：QEMU 重新构建（含 ones 模式）后 `run_regression.py` 仍 **3/3**（12.8 s / 9.2 s / 3.8 s，IRQ 10936 次）。

## 19. 第 12 轮：EC 事件 0xC 处理器的“阈值”到底是什么

### 19.1 下断点读操作数（`_scratch/qemu_harness/thresh_probe.py`，BP=`0x2ED330`）

命中时（`S1_SSP0_MODE=ack`）：

```
pc=002ED330 lr=003873B1 sp=03405B28 fp=00000290 r6=00000200 r8=026CE8EC sl=001C9000 r1=00000000
[r8] = 001C9440                     ; 一个由 *0x026CE8EC 指向的结构体（固件内部分配）
[[r8]+0x1c] (u16) = 0x026b          ; 619
[sp] (u16)        = 0x0000          ; r1：比较的另一侧
[sl+0xec] (u16)   = 0x03c3          ; 963
```

判定点（`0x2ED32C..0x2ED33C`）：`cmp r0,r1; bhi 0x2ED346`（r0=0x26b > r1=0 → **关机**），
第二道 `cmp [sl+0xEC]=0x3c3, r6=0x200; bls 0x2ED346`（963 <= 512 不成立，不关机）。
数值都在 10 位 ADC 量程（`0x3ff`）内，`0x290`（656）、`0x26b`（619）、`0x3c3`（963）像是**模拟量采样/阈值**，
不是字节协议里的内容 —— 也解释了为什么改 SSP0 应答载荷（0x00 还是 0xFF）都不影响这个判定。

### 19.2 强行改这个值会怎样（`_scratch/qemu_harness/thresh_fix.py`，BP=`0x2ED32C`）

- 在命中点把 `[sp]` 写成 `0x3FF`：下一次判定 `cmp 0x3ff, 0x290` 走 `bhs 0x2ED2EA`（回到 EC 读循环），
  固件**不再关机**，但会**在这个处理函数里空转**（20 s 内命中 359 次，PC 只在 `0x2ED32C` 附近）
  —— 说明这是“轮询 EC 事件 0xC”的循环体，事件字节 bit7（0x80）表示“有新事件”，
  我们的应答首字节是 `0x20`（bit7=0），所以每次都被当作“无事件”直接返回，再被外层反复调用。
- 由此得到 `0x2ED2EA` 段的准确语义：
  ```
  r1=0xC; r2=sp+4; bl 0x26E82A        ; 读 EC 事件寄存器 0xC（1 字节）
  ldrb r0,[sp+4]; lsls r0,#0x18; bpl  ; bit7=0 -> 无事件 -> 直接 pop 返回
  ; bit7=1: 若 [r5]==0 则 bic #0x80 后 bl 0x26E8B6 回写（“消费/清事件”），然后 pop
  ```
  即 `0x2ED2EA` 是**事件轮询器**，`0x2ED31C` 分支是它读不到事件时的“空转/降级”路径。

### 19.3 结论与下一步

- 关机判定用的是**内部模拟量**（619）对**局部阈值/计数**（0）；在真机上它们来自 EC 的 ADC/电源状态，
  我们的模拟把这类量喂成 0，于是判定恒成立。**这不是 SSP0 帧内容能修的**，需要在设备模型层给出合理的 ADC/电源初值。
- 更值得做的是把 `0x2ED2EA` 的事件位（bit7）用起来：如果我们让 EC 事件寄存器读回 `0x80 | event`，
  固件就会走“消费事件”的路径（`0x26E8B6` 回写），可能推进到真正的处理分支。
  已验证过 `ack` 模式首字节 `0x20` 不行，下一步试 `0x80` 系列事件值。

### 19.4 回归

QEMU 未重建（仅脚本新增），`run_regression.py` 上一轮 3/3 仍有效。

### 19.5 第 12 轮补充：给 EC 事件寄存器喂 0x81（`S1_SSP0_MODE=evt`）

- `s1_ssp_peer.c` 新增 `S1_SSP0_MODE=evt`：第 2 字节回 `0x81`（bit7 + 事件码 1），其余 0。
- `S1_SSP0_MODE=evt S1_KEEP_SUSPEND=1 boot_explore.py`：路径仍是 `0x2D45FC → 0x273474 → 0x700307AE …`
  （即照旧走关机/自刷新），命中 123 种 PC —— **事件位不足以改变判定**，因为判定读的是内部模拟量（§19.1）。
- 结论同 §19.3：想越过这条判定，只能在设备模型/环境数据（ADC、电源状态）层面给出合理值，
  或者继续在 `0x2ED0E8`（滤波/换算例程）里找 619 的来源。此路暂记为“环境缺口”，不再用 SSP0 载荷试探。

回归（含 evt 模式重建后）：`run_regression.py` **3/3**（IRQ 10966 次）。

## 20. 第 13 轮：谁写入了那个 ADC 值（619）？

### 20.1 写 watchpoint（`_scratch/qemu_harness/wp_probe.py`）

在 `0x001C945C`（`[[r8]+0x1c]` 的低半字）挂 gdbstub `Z2` 写 watchpoint，第一次命中：

```
WATCH HIT pc=00211F62 lr=0066643D r0=00000000 r1=00020940 ...
word@1c945c = 0x0293026B      ; +0x1c = 0x026b, +0x1e = 0x0293
```

- 存储不是某个“EC 解析函数”写的，而是 **`0x6663AE(id, argp)`** 这个**内部消息/任务投递 API**：
  它校验 `1 <= id <= 0x7FFE`、`argp->len <= 0x8000`、`argp->cap >= len`（否则返回 `-0x11/-0x10`），
  然后把提交内容转交出去。调用点 `0x211F54: movs r0,#0x3C; strd r4,r5,[sp,#0x20]; bl 0x6663AE`
  （同一段里还有 `0x28 → 0x37A786`、`0x3D → 0x6663AE` 等命令号）。
- 结论：**619 / 659 这两个“模拟量”是固件自己的任务算出来的**（由消息号 0x3C/0x3D 的任务写入状态结构），
  不是从 EC 直接读的。这解释了 §19 为什么改 SSP0 载荷无效：链路是
  `固件任务 → IPC(0x6663AE) → 状态结构 [[r8]+0x1c] → 0x2ED334 比较`。要修正它，得让那个任务拿到合理的输入
  （电池/温度/电源），而输入又从 EC 寄存器来 —— 但中间隔了一层任务调度。
- 实践结论：这条关机分支不适合继续从协议层攻，**harness 侧 NOP 调用**（`boot_explore.py` 默认行为）是当前最干净的推进方式。

### 20.2 EC 帧清点（`_scratch/qemu-rtos/ssp0/frames-obs.txt`，914 种帧）

- 读命令 `F0..F5` 各带 3 字节载荷，例如 `f0 00 00 03`、`f1 01 00 00`、`f2 77 90 00`、`f2 33 90 00`、`f2 11 90 00`、
  `f3 01 00 00`、`f4 01 00 00`、`f5 02 00 00` —— 后两字节是 16 位寄存器地址（`0x9077`/`0x9033`/`0x9011` 一类）。
- 写命令：`E1 11 21 00`、`E1 11 22 00`、`E1 11 23 00`（地址 `0x11xx` 系列）；
  `E3 00 02 00`、`E3 00 d0 ff`、`E3 00 e0 ff`；`E4 ac 97 00`、`E4 dc 0e 00`、`E4 e0 08 00`。
- `0x26E5E0` 的 CS 门铃（写 `0x10000001` 到 `0x7F081C0C`）在 QEMU 里不产生 CS，帧边界靠 `0xA0` 还原 —— 这一点仍是当前抓帧的唯一手段。
- 备注：`frames-obs.txt` 是把“相同字节串”合并后的产物，跨行合并会产生 `2e 2e 2e` 省略号，做语义分析时要按 `0xA0` 重新切。

### 20.3 回归

本轮未改 QEMU 源码（只加脚本），`run_regression.py` 3/3 保持有效。

### 20.4 关于 idle 唤醒源（目标重点 2）的补充观察

`0x223BBE` 不是“轮询”：它是一串 **`ldr r0,[pc,#imm]; ldr r0,[r0]; bl 0x54F34A`**（连续 10+ 次，字面量池里是各全局对象指针），
形态像**注销/释放对象的清理例程**；`0x21EB1C` 的循环是 `bl 0x223BBE（清理）→ bl 0x34497C → wfi → bl 0x344968`。

即：我们看到的这个 idle **是关机路径的收尾**，而不是固件的正常主循环。这也意味着
“越过 shutdown → idle”并不等于“进入可观察运行态”；真正的运行态在关机判定之前的分支里。
下一轮建议：在 `0x2ED2CC`（`bls 0x2ED33E` 分支）处构造“不关机”且**不**回到轮询器的条件，
或直接改走别的初始化分支（`0x2F1766` 返回的启动模式）。

## 21. 第 14 轮：idle 的唤醒源（0x223BBE / 0x34497C / 0x344968 到底是什么）

### 21.1 反汇编答案（capstone，`disas.py`）

```
0x21EB1C: bl 0x223BBE          ; 清理/注销：ldr r0,[pc]; ldr r0,[r0]; bl 0x54F34A 连续十几次
0x21EB20: bl 0x34497C          ; mrs apsr; orr #0x80; msr cpsr_c  -> 关 IRQ，再 b.w 0x5B76EC
0x21EB24: dsb sy
0x21EB28: wfi
0x21EB2A: nop
0x21EB2C: bl 0x344968          ; push; bl 0x5B76EC; mrs apsr; bic #0x80; msr cpsr_c -> 开 IRQ
0x21EB30: b 0x21EB1C
```

- `0x34497C` = **关中断 + 调 `0x5B76EC`**；`0x344968` = **先调 `0x5B76EC` 再开中断**。
- 所以这个 idle 循环是「关中断 → WFI → 开中断 → 回到清理函数」的**低功耗空转**，
  唤醒源就是**任何变成 pending 的中断**（ARM 的 WFI 即使 CPSR.I=1 也会被 pending 中断唤醒，
  醒来后 `0x344968` 立刻清 I 位，pending IRQ 就会在下一拍被取走）。
- 关键点：它**不是**等待某个共享内存标志；`0x223BBE` 那串是清理调用，跟唤醒无关。

### 21.2 为什么我们的 tick 叫不醒它

- QEMU 侧 `S1_LOG_GIC=1` 能看到 `[s1dbg] gic_set_irq in=4 level=1/0` 在反复跳变 —— 定时器确实在拉 GIC 输入。
- 但 `S1_LOG_IRQ=1` 下 `[s1dbg] IRQ cpu=` **一条都没有**，`0x00100400` 的 handler 计数始终 0；即使：
  重写 `GICD_CTLR=1`、`GICC_CTLR=1`、`GICC_PMR=0xF0`、`IGROUPR1=0`、`ITARGETSR36=0x01010101`、
  `ISENABLER1=0x10`、每轮重写（`boot_irq_go.py` 已做），以及从 host 强清 `CPSR.I`（`S1_FORCE_I=1`）。
- 读不到 GIC 状态：HMP `xp /1wx 0x7000xxxx` **超时**（monitor 读设备 MMIO 会卡），gdbstub 读同样卡；
  在 WFI 停止态用 host 改 `pc` 去跑注入的 dump 例程**不生效**（PC 停在新地址但 CPU 不执行）。
- 也就是说：**固件在关机收尾阶段已经把 GIC/CPU 接口关掉**（或处于我们写不进去的状态），
  这跟 §20 的结论一致——这个 idle 是关机后的空转，不是可被中断驱动的运行态。

### 21.3 旁证：断点会改变走向

在 `0x21EB28`（WFI）下断点（`gic_bp.py`）后，固件 45 s 内**没到 WFI**，而是跑进了 `0x71xxxxxx`
的池 SRAM/未建模区 —— 说明这条路径对时序敏感，挂了断点就走到关机-自刷新分支去了。

### 21.4 结论

- 目标里的「找出 idle 的真正唤醒源」**已答**：它是 ARM 的通用中断唤醒（WFI + 开中断），没有私有轮询；
  唤醒后执行的仍是 `0x223BBE` 清理序列，**所以即使被唤醒也不会进入主界面**。
- 真正的运行态入口在**关机判定之前**的分支（`0x2ED2CC` 的 `bls` 分支、或 `0x2F1766` 返回的启动模式），
  而不是这个 idle。下一轮应把力气放在这两处，而不是继续给 idle 打中断。

## 22. 第 15 轮：转向 Linux 侧（更可能拿到“可观察运行态”）的第一次尝试

- 现状回顾：`03_program` 这条线在**关机判定**处撞上环境缺口（§19–§21），
  自然推进要么改镜像（NOP），要么伪造内部任务输入；而 NOP 之后到达的 idle 是关机空转，不是运行态。
- 于是试另一条更容易出“可观察运行态”的路：**用 `-M s1-linux` 直接启动真内核**。
  脚本：`_scratch/qemu_harness/s1linux_boot.py`（`-kernel parts/29_zimage.bin`、`-dtb s1-linux.dtb`、
  两个 rootfs slram 镜像装到 `0x80400000`/`0x80700000`、`-serial file:` 收日志）。
- 结果（15 s）：
  - `serial.log` **0 字节**；
  - `info registers`：`R15=0000000c R14=00000010 PSR=000001d7 ---- A abt32`（数据异常在 0x0c），`R08=83000000`。
  → 说明内核镜像**没有被正确解压/搬移**：`-kernel` 只是把 zImage 原样放在 `0x82010000` 并设置 r0/r1/r2，
  但 S1 的 zImage 是**由 27_zboot.bin 解压并重定位**的（vendor 的 boot stub），缺少这一步就跑飞。
- 下一步（下一轮）：
  1. 按 `27_zboot.bin` 的约定搭「zboot + zImage + dtb」的装载布局（参考 `_scratch/upstream/s5-emulator/linux-smp-analysis/` 里 S5 的做法）；
  2. 或直接把 zImage 当压缩流解到 `0x82008000`（zImage 头部自带解压器时可用 QEMU 的 `-kernel` + `force-raw` 技巧验证）；
  3. 目标：让 `console=ttyAMA,115200` 打出第一行内核日志——那就是本轮目标里“可观察运行态”的最直接证据。
- 注意：`_scratch/s1boot.py` 是 Windows 时代脚本（调用 powershell 杀进程、`D:/Project/S1` 硬路径），
  在 WSL 里跑会 `PermissionError`；新的 `s1linux_boot.py` 已去掉这些依赖。

## 23. 第 16 轮：真内核在 QEMU 里启动到 init（可观察日志已拿到）

### 23.1 vendor 的真实 Linux 布局（从 `27_zboot.bin` 反推）
`27_zboot.bin`（2048 B，ARM）字面量给出了 S1 的启动约定：

| 字面量 | 值 | 含义 |
| --- | --- | --- |
| `0x15c` | `0x83fff000` | 原始 DTB 地址（跳 zImage 时放 r2） |
| `0x160` | `0x83c00000` | zImage 地址（跳转目标 r4） |
| `0x164/0x168` | `0x70002000/4` | GICC 基址 / PMR（其它核用它初始化 GIC 后 WFI） |
| `0x158` | `0xff03` | `MPIDR & 0xff03 == 3` 判定（zboot 只让物理 CPU3 引导 Linux） |

CPU3 分支做的事：`*(u32*)0x82000000 = 3`（发布邮箱）→ `r0=0, r2=0x83fff000, r3=0x82008000, r4=0x83c00000` → `mov pc, r4`。
所以内核解压到 **`0x82008000`**，zImage 在 **`0x83c00000..0x83e80000`**，DTB 在**最后一页** `0x83fff000`，rootfs 两个 slram 段在 `0x80400000`/`0x80700000`（与 bootargs 一致）。

### 23.2 跳板与启动
新建 `_scratch/qemu_harness/linux/kboot.S`（24 B）：写 `0x82000000=3`，`r0=0, r2=0x83fff000, r3=0x82008000`，`mov pc, 0x83c00000` —— 等价于 zboot 的 CPU3 分支，不依赖 zboot 的邮箱等待（我们的单核 `s1-linux` 没有 RTOS 来发布邮箱）。
脚本 `_scratch/qemu_harness/s1linux_boot2.py`：
```
qemu-system-arm -M s1-linux -m 32M -smp 1 -serial file:<out>/serial2.log \
  -kernel _scratch/qemu_harness/linux/kboot.bin \
  -device loader,file=parts/29_zimage.bin,addr=0x83c00000,force-raw=on \
  -device loader,file=s1-linux.dtb,addr=0x83fff000,force-raw=on \
  -device loader,file=parts/30_rootfs1_slram.bin,addr=0x80400000,force-raw=on \
  -device loader,file=parts/31_rootfs2_slram.bin,addr=0x80700000,force-raw=on
```
（必须用 `-kernel` 给 QEMU 一个"内核"，否则 `-M s1-linux` 复位后 PC 停在 0，不会用到 loader_start。）

### 23.3 结果：内核完整启动，init 崩在用户态
串口 0 字节——**这份内核的 `console=ttyAMA,115200` 没有绑定成功**（log 里没有 `console [ttyAMA0] enabled`，也没有 ttyAMA 设备），所以只能从 RAM 里把 printk ring 读出来。
新工具 `_scratch/qemu_harness/logread.py`：定位「紧跟 `log_buf_len:` 的 `Booting Linux`」那一段 ring（本例在 `0x83da8010`），按地址顺序导出 139 条消息到 `_scratch/qemu-rtos/linux/kernel.log`。关键内容：
- `Booting Linux on physical CPU 0x0`、`Linux version 3.18.18 … #1 SMP Wed Oct 28 12:00:24 JST 2020`
- `On node 0 totalpages: 8192` / `Memory: 26680K/32768K available`
- `sched_clock: 32 bits at 27MHz`、`Switched to clocksource arm,sp804`、`BogoMIPS (lpj=6213632)`
- `slram: Registered device slram0 … 0x80400000, 0x300000`、`slram1 … 0x80700000, 0xa00000`
- `VFS: Mounted root (squashfs filesystem) readonly on device 31:0.`
- `Freeing unused kernel memory: 148K`、`Warning: unable to open an initial console.`
- `Internal error: Oops - undefined instruction: 0 [#1] SMP ARM` / `CPU: 0 PID: 1 Comm: init` / `PC is at 0x41016f98` / `Code: 1004 e590 ff11 e12f (4ff0) e92d`
- `Kernel panic - not syncing: Attempted to kill init! exitcode=0x0000000b`

### 23.4 对 oops 的判断
`Code:` 里 PC 处的 16 位单元是 `0x4ff0`，而完整 32 位 Thumb-2 指令是 `0xe92d4ff0`（`push.w {r4-r11,lr}`）——**PC 停在了一条 32 位 Thumb 指令的第二个半字上**，所以取指必然 UNDEF。这不是"push.w 不支持"，而是**执行状态/返回地址错误**：最可疑的是本机研究补丁里的 `HELPER(cpsr_write_eret)` T 位启发式（以及 `vfp_access_check` 永远返回 true），它们在用户态返回路径上可能把 T 位/PC 弄歪。
验证方法（下一轮）：用 `S1_MINIMAL_PATCHES=1` 只打机型/设备相关补丁重建一份"干净" QEMU，跑同一镜像对比 init 是否还崩。

### 23.5 这一轮的结论
- 「可观察运行态」在 Linux 线上已经成立：**内核启动、挂载真 rootfs、执行 /sbin/init**，完整 139 条日志可作为证据（`_scratch/qemu-rtos/linux/kernel.log`）。
- 卡点从"固件 idle"变成"init 在用户态被判定非法指令"，且高度怀疑是我方补丁引入，需要 A/B 验证。
- 串口不可用是这份内核自身的 console 绑定问题（S5 上游也记录过同样的 `unable to open an initial console`），所以日志通道 = RAM ring + `logread.py`。

## 24. Linux 线：init 阶段 Oops 的 A/B 隔离（2026-11-30，第 6 轮）

### 24.1 结论
`PC=0x41016f98` 的 `Oops - undefined instruction`（Comm: init，Code 显示 32 位 Thumb 指令 `e92d4ff0` 的第二个半字）**是本机研究补丁造成的**，罪魁是 `HELPER(cpsr_write_eret)` 里的 T 位启发式：

- 该启发式在 ERET 前后"看目标地址处半字像不像 Thumb 序言"，像就强行 `CPSR.T=1`。Linux 的异常返回（`__switch_to`/`ret_from_exception`）目标地址经常恰好命中 `0xb5xx`/`0x4770` 等模式，于是返回状态被改成 Thumb，后续取指落在 ARM 指令中间 → 取指 UNDEF。
- 固件线当初加它是为了"抛异常后返回固件 Thumb 代码"；Linux 线完全不需要。

### 24.2 A/B 数据
| 构建 | 补丁集 | init 阶段 | 结果 |
|---|---|---|---|
| `/root/s1/qemu-install` | 全 14 条 | `PC=0x41016f98` | `Internal error: Oops - undefined instruction` + `Kernel panic - Attempted to kill init`（139 行日志） |
| `/root/s1/min-install2` | `S1_MINIMAL_PATCHES=1`（只留机型/Kconfig，无 target/arm 补丁） | — | **无 Oops**，120 行日志，跑到 `&icc/&icsm driver version 1.3.0` |
| `/root/s1/noeret-install` | 全部补丁 **减去** `eret T-bit heuristic` | — | **无 Oops**，120 行日志，同上 → 定位完成 |

证据：`_scratch/qemu-rtos/linux/kernel.log`（139 行，全补丁、含 oops）、`kernel-minimal.log`、`kernel-noeret.log`（各 120 行、无 oops）。

### 24.3 复现命令
```bash
# 干净树 + 只跳过一个补丁
cd /mnt/e/Project/S1
S1_QEMU_SRC=/root/s1/noeret-src S1_QEMU_PREFIX=/root/s1/noeret-install \
  S1_SKIP_MARKERS="eret T-bit heuristic" bash _scratch/qemu_harness/build.sh
# 只保留机型补丁
S1_MINIMAL_PATCHES=1 bash _scratch/qemu_harness/build.sh
# 用指定 QEMU 跑 Linux 并解 ring
S1_QEMU=/root/s1/noeret-install/bin/qemu-system-arm python3 -u _scratch/qemu_harness/s1linux_boot2.py 22
python3 _scratch/qemu_harness/logread.py /tmp/ram32.bin --out /tmp/kernel.log
```

### 24.4 影响与取舍
- 固件线（03_program）需要该启发式（否则早期抛异常后返回 Thumb 会被判 ARM 解码跑飞），Linux 线不能要它。
- 现用"两个维护构建"折中：研究固件用 `/root/s1/qemu-install`，跑 Linux 用 `/root/s1/noeret-install`。
- 更干净的方案（未做）：把启发式改成**运行期开关**（`getenv("S1_ERET_T")`，默认关），这对固件脚本只需导出变量；下一步实现。

### 24.5 第 8 轮：启发式改为运行期开关（已解决 24.4 的取舍）
- 补丁 5 的守卫改成 `if (getenv("S1_ERET_T") && ...)`：**默认关**，固件脚本按需 `export S1_ERET_T=1`。
- 验证（同一套 `/root/s1/qemu-install`）：
  - Linux 线（不设变量）→ 120 行日志、无 Oops、`&icc driver version 1.3.0`；
  - 固件线（`S1_ERET_T=1`）→ `最终 pc=2733C8`，直方图 `2733C8:96`。
- `run_regression.py` 扩到 **4/4 绿**（baseline / irq / gdbstub / linux，linux 用同一构建），不再需要 no-eret 独立构建。

## 25. rootfs 修复与用户态首次跑起来（2026-11-30，第 7–8 轮）

### 25.1 关键发现：原有解包树是坏的
`_scratch/s1rfs1/sbin/init` 是 30012 字节的全零文件（`file` 报 `data`），`bin/sh` 不存在——之前所有「内核挂到 init」的结论只到**挂载 squashfs** 为止，用户态从未执行。用 `unsquashfs -d /root/s1/rootfs1 s1fw/parts/30_rootfs1_slram.bin.orig` 重新解包后 `/sbin/init` 是正常 `ELF 32-bit LSB ARM EABI5`，树 6.2 MB（原 26 MB 坏树）。

### 25.2 rootfs 缺 /dev → 内核打不开 console
原始 rootfs 里**根本没有 `/dev` 目录**，内核 `unable to open an initial console`，init 的 stdio 全丢。已补节点：`console c 5 1`、`null c 1 3`、`zero c 1 5`、`tty c 5 0`、`ttyAMA0 c 204 64`、`tty1 c 4 1`、`kmsg c 1 11`。

### 25.3 重打包与容量
`mksquashfs /root/s1/rootfs1 /tmp/rfs-init.sq -comp gzip -b 131072` → **2,711,552 B ≤ 3 MiB**（slram0 = `0x80400000 +0x300000`），可直接替换 `_scratch/s1fw/parts/30_rootfs1_slram.bin`（原图备份 `.orig`）。

### 25.4 无串口 console 的观测通道 = /dev/kmsg
内核 PL011 控制台**从未注册**（ring 里没有 `console [ttyAMA0] enabled`；`arm,pl011` compatible 正确、`rootfs1/lib/modules` 里也没有 serial 模块），所以 sysvinit 的输出全丢。替代方案：让用户态把证据写 `/dev/kmsg`，再从 32 MiB RAM dump 的 printk ring（`logread.py`）读回。

- `_scratch/qemu_harness/s1heartbeat.sh`（已装进 rootfs 并由 `/etc/init.d/rcS` 调用）
- DTB `chosen.bootargs` 追加 `init=/s1heartbeat.sh` 后实测 ring 出现：
  `[s1userspace] rcS reached: ` → … → `[s1userspace] init pid 1 ppid 0` → `[s1userspace] done` → `Kernel panic - Attempted to kill init! exitcode=0x00000000`（脚本作为 init 正常退出，符合预期）。
  ⇒ **用户态确实在跑、动态链接正常、/dev/kmsg 可用**。

### 25.5 待办
1. `s1init.sh`（挂 proc/sysfs/devtmpfs、把 rootfs2/slram1 挂到 /usr、再 `exec /sbin/init`）已写好并启动过，`k()` 的 `$*` 在 ring 里为空（格式化问题，`$?` 也没打出），需要改成 `echo "[s1init] proc=$ret"` 逐条打印再复测；
2. 查清 sysvinit 为何到不了 rcS（可能因 /dev/console 不可用而卡在早期）；
3. 让 PL011 真正注册（内核 serial 驱动缺失 or clock 依赖），拿到真正的交互控制台；
4. 把「用户态心跳」纳入 `run_regression.py`（断言 ring 含 `[s1userspace]`）。

## 25. 用户态真的跑起来了（mini-init + /dev/kmsg 观测通道）

- 原 rootfs 树是坏的：`_scratch/s1rfs1/sbin/init` 全是 0，`bin/sh` 不存在；改用 `unsquashfs` 从 `30_rootfs1_slram.bin.orig` 重解到 `/root/s1/rootfs1`（6.2 MB，真 ELF）。
- rootfs 缺 `/dev` → 内核 `unable to open an initial console`。补 console/null/zero/tty/ttyAMA0/kmsg 节点，`mksquashfs -comp gzip -b 131072` 重打包 2.7 MB（slram0 上限 3 MB）。
- PL011 没注册（无 `console [ttyAMA0] enabled`，rootfs 无 pl011 模块），控制台不可用 → 观测走 `/dev/kmsg` + RAM dump 里 printk ring（`_scratch/qemu_harness/logread.py`）。
- `init=/s1init.sh`（mini-init）：挂 proc/sysfs/devtmpfs/devpts、rootfs2→`/usr`、tmpfs→`/run`，跑 S02/S03/S10/S20，打 `userland-up bin=969 usrbin=969`，进静默 idle 循环。ring 里能看到 `Linux version 3.18.18 …`、`mount-usr rc=0`、`userland-up`、`idle-loop enter`。
- 坑：心跳每 10 s 写 kmsg 会把 256 KB ring 冲掉（`sleep` 在该 rootfs 不生效，60 s 跑 1653 轮）→ 心跳改成只写一次。
- 回归：`_scratch/qemu_harness/linux_check.sh` + `run_regression.py` 的 `linux` 场景；**注意 run() 的 checks 只看 helper 的 stdout，不读日志文件**。当前 **4/4 PASS**（baseline/irq/gdbstub/linux）。
- 未完成：S02/S03/S10/S20 都 rc=1（疑似缺 modprobe/busybox）；sysvinit 仍卡住；ices/icc 模块未加载。


## 26. sysvinit 真正接管（第 20–21 轮）

- **根因**：rootfs 里 `/etc/inittab` 是空的 → `/sbin/init`（sysvinit-2.88）只打 `Usage: init {-e VAR[=VAL] | [-t SECONDS] {0|1|2|3|4|5|6|S|s|Q|q|A|a|B|b|C|c|U|u}}` 就退出（之前的"卡住"是它根本没运行）。
- **修法**：补 `/etc/inittab`（`id:2:initdefault:` / `si::sysinit:/etc/init.d/rcS` / `x:2:respawn:/s1idle.sh`），并在 `rcS` 开头插入 `[ -x /s1mount.sh ] && /s1mount.sh`（挂 proc/sys/devtmpfs/devpts/run + rootfs2→`/usr`）。
- **证据**（`_scratch/qemu-rtos/linux/kernel-sysvinit.log`，经 `/dev/kmsg` ring）：`[s1mount] usr rc=0`、`[s1rcS] reached`（rcS 末尾 marker）、`[s1idle] alive`（inittab respawn 的 idle 进程），无 Oops/panic。
- **回归**：`run_regression.py` 的 `linux` 场景断言改为 `no-oops` + `rcS-reached`，当前 **4/4 PASS**（baseline/irq/gdbstub/linux）。
- 复现：`S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm python3 _scratch/qemu_harness/s1linux_boot2.py 40` → `python3 _scratch/qemu_harness/logread.py /tmp/ram32.bin --out /tmp/k.log`。
- 仍未做：串口 console（PL011 未注册）、S02/S03/S10/S20 的 rc=1、icc 模块、/lib/modules 缺失。

## 27. S1 NAND 控制器接口表与 QEMU 模型（2026-12-01）

### 27.1 结论：基址是 0x70021000，但证据来自 S1 自己的固件

不是照抄 S5：在 `03_program.bin`（VA 基址 0x00130000）里扫 MMIO 字面量，找到 5 处代码直接引用 0x70021000：

| 引用地址 | 指令 | 说明 |
| --- | --- | --- |
| 0x002644D2 | `ldr.w r8, =0x70021000` | 读页/搬运主函数（0x2644C2） |
| 0x0026483C | `ldr.w sl, =0x70021000` | 块扫描/初始化（0x264826） |
| 0x00265698 | `ldr.w r8, =0x70021058`（基址-0x58） | 页扫描循环（0x265600） |
| 0x002665F2 | `ldr.w fp, =0x70021000` | 页搬运（0x2665EE） |
| 0x0026B964 | `ldr.w sb, =0x70021000` | ID 探测/块头扫描（0x26B960） |

`00_loader1.bin@0x698`、`01_loader2.bin@0xad4/0x2854`、`02_loader3.bin@0x5d2c` 也各有一处 0x70021000，说明 loader 阶段同一个控制器。

**运行时反证**：`S1_NAND=1 S1_NAND_TRACE=1` 跑真实 03_program（`_scratch/vm_ack.py`），固件启动过程中访问 0x70021000 共 ~2000 次，发出 2 次 READ ID、64 次 READ PAGE（页 63→0），最后仍停在与 baseline 相同的 0x2733C8（SSP0 等待）。即 NAND 路径确实被执行，且不是当前卡点的原因。

### 27.2 寄存器表（偏移相对 0x70021000）

| 偏移 | 宽 | 方向 | 含义 | 固件证据 |
| --- | --- | --- | --- | --- |
| +0x00 | 16 | RW | 控制：bit5=ID 探测模式，bit0=… | 0x265222 `orr #0x20`；0x265254 `bic #1` 后写回 |
| +0x02 | 16 | W | 传输字节数：0x200=512、0x208=520 | 0x2644F6 `movw #0x208`；0x264176 |
| +0x04 | 16 | RW | 命令/触发。忙时 bit15=1（0x8006 后 `lsls #0x10/bmi` 轮询）；普通命令完成读 0 | 0x26526C、0x2645B8 |
| +0x06 | 16 | RW | bit0=ready；bit4=数据有效（驱动先 `|=0x10` 武装，读完清） | 0x2656BA、0x26572A、0x26BA8A |
| +0x08/+0x09 | 8+8 | R | 命令结果：READ ID 返回两字节 ID；READ STATUS 返回 0xC0（bit0=失败） | 0x26526E、0x266548 |
| +0x0e | 16 | RW | 通道/中断控制：bit8..15 通道选择（写 0xff00 清），bit1 | 0x26406A、0x264048 |
| +0x10 | 16 | W | 时序/模式：0x90（ID 探测）、0x30、0xff | 0x26520C、0x2656AE |
| +0x12 | 16 | W | 列地址（低 16 位） | 0x26409E（mode!=0x90 时同时写页） |
| +0x14/+0x16 | 16+8 | W | 页行 24 位（低 16 + 高 8） | 0x2640A0/0x2640A6 |
| +0x18 | 16 | W | 时序 0x30 | 0x2656AE、0x26B984 |
| +0x1c/+0x1d | 16 | RW | 数据端口：每 quarter 512 数据 + 8 spare，0x104 个半字=520B | 0x2640B0（写 520B）、0x264480（读） |
| +0x22 | 16 | R | R/B 与事件：bit0..3 各通道就绪，bit8 | 0x263FDC/0x263FE6、0x264142 |
| +0x30 | 16 | RW | 通道 B 控制：bit4=清 FIFO，bit0=启动，bit12 | 0x264120、0x264158 |
| +0x40 | 16 | RW | 通道 A 控制：bit4=清 FIFO（0x2644EE 用 `[r8+2+0x3e]`），bit0=启动，bit8=忙 | 0x2644EE、0x264158 |
| +0x42 | 16 | R | 错误：bit8=失败（`ldrh; lsls #0x17; bpl`） | 0x2644B2 |
| +0x58 | 16 | W | 0/2 写入（半页/通道选择，具体语义未定） | 0x2644E8、0x2656B?、0x26B9A? |
| +0x6c | 8 | R | 能力=1（单通道） | 运行时只读 2 次 |

写侧另有 0x26408C：按 `[state+1]` 的 0x60/0x90 模式，写 +0x12 列地址，普通模式再写 +0x14/+0x16 页行；0x2640B0 把 0x104 个半字写进 +0x1c。读侧 0x264480 从 +0x1c 读半字到缓冲，末尾查 +0x42 的 bit8。

### 27.3 命令字（运行时实测 + 静态）

| 命令 | 次数 | 含义 |
| --- | --- | --- |
| 0x100 | 69 | 复位/启动（驱动每次读页前发） |
| 0x102 | 2 | ID 探测前的模式设置 |
| 0x8006 | 2 | READ ID → +0x08/+0x09 |
| 0x8002 | 0（未在启动路径触发） | READ STATUS → +0x08=0xC0 | bit0=失败 |
| 0x7be | 64 | 读页 quarter（0x78e \| 0x30 变体），页 63→0 |
| 0x1 | 1 | 早期初始化写，模型按未知命令记录 |

判据是 `(cmd & 0x38e) == 0x38e`（0x38e/0x78e/0x7be 都命中）；0x700=同页下一 quarter；0x683e/0x7830=写页；0x182/0x1b2=擦块（写开关打开时才生效）。

### 27.4 几何

- 页 2112 B，固件按 4 × (512 数据 + 8 spare) 访问，physical 偏移 0 / 534 / 1060 / 1586（与 S5 die 布局一致），尾部 32 B 为 BCH。
- 块扫描是页 63→0 连续读（`_scratch/qemu-rtos/nand/firmware-nand.log`），即 64 页/块。
- ID 探测分支（0x265286–0x2652F0）：厂商字节须在 {0xAD,0x01,0x2C,0x98,0xEC,0xEF}，器件字节 0xAA/0xDA → 页 0x800（2 KiB）、0xAC/0xDC → 0x1000、0xA1/0xD1/0xF1 → 0x400。模型默认 ID=0x98AA（Toshiba，2 KiB）。

### 27.5 模型（_scratch/qemu_harness/s1_nand.c）

- SysBus 设备 `s1-nand`，4 KiB MMIO 窗口；`s1.c`（s1-linux）和打过补丁的 `s5-rtos.c` 在 `S1_NAND=1` 时挂到 0x70021000（`sysbus_mmio_map` 优先级 0，压过 -100 的 unknown_mmio 桩）。
- backing 是 132 MiB RAM（`S1_NAND_MB` 可调），默认全 0xff；`S1_NAND_IMAGE=<raw dump>` 预载；映射到 0x100000000 方便 dump。
- **安全**：默认只读。program/erase 只应答、不落盘，日志 `PROGRAM page=N ignored`；只有 `S1_NAND_ALLOW_WRITE=1` 才真正写，且擦除保留页 0 spare0 的坏块标记 0x00。
- 数据端口按命令顺序 FIFO 供 520 B quarter；`+0x06` bit4 在读命令后置位、quarters 取完清零；`+0x42` bit8 只在失败时置位。
- 其它开关：`S1_NAND_ID`、`S1_NAND_TRACE`（逐次 MMIO 日志）。
- 构建：`bash _scratch/qemu_harness/build.sh`（patch_qemu.py 把 s1_nand.c 加进 LOCAL_MACHINE_FILES 与 meson，并给 s5-rtos.c 打 `s1-nand` 补丁）。

### 27.6 验证

1. `python3 _scratch/qemu_harness/s1nand_test.py`（s5-rtos + 裸机序列）：
   - `READ ID -> 0x98 0xaa`、`READ STATUS -> 0xc0`
   - 页 0 数据 `000102…0f`、spare `c9a55a3c11223344`
   - program 尝试后重读页 0 不变（`PROGRAM page=0 ignored`）
   - 读页 1（+0x14 写 1）得到 `404142…47`、spare `deadbeef01020304` → 页行字段生效
   - 结果 **PASS**
2. `python3 _scratch/qemu_harness/s1nand_machines.py`：s1-linux 与 s5-rtos 两个机型跑同一序列，均 **PASS**。
3. 真实固件：`S1_NAND=1 S1_NAND_TRACE=1 python3 _scratch/vm_ack.py 10` → 2×READ ID、64×READ PAGE（63→0），最终 pc 仍 0x2733C8；日志 `_scratch/qemu-rtos/nand/firmware-nand.log`。
4. 回归：`run_regression.py` **4/4 PASS**（baseline/irq/gdbstub/linux，NAND 默认关闭，不影响基线）。

### 27.7 未做/下一步

- 固件块扫描读到的都是 0xff（没有 S1 NAND dump），因此找不到启动链 magic；需要真实 dump 或按散载表合成块 0 内容后，才能观察 FTL 是否继续。
- `+0x58` 的 0/2、`+0x02` 与 2048/4096 页几何、0x1 命令的实际语义未定。
- Luminol 的 loader/FTL 层尚未接到该模型（S1 侧只验证到驱动层）。

## 28. 可验证安全体系（L0–L3）：doctor / 单测 / 全链 / 回归（2026-12-01）

目标：让 S1 的 QEMU 具备与 Luminol 同等级的“可验证安全性”，即每条结论都有分层、可重复、失败可取证的断言，而不是靠人工看日志。

### 28.1 分层与入口

| 层 | 内容 | 命令 | 现状 |
| --- | --- | --- | --- |
| L0 | 环境预检：QEMU/机型/NAND 设备/源码补丁/镜像几何/工具链 | `python3 _scratch/qemu_harness/s1_doctor.py` | 12/12 PASS（<1 s） |
| L2a | NAND 裸机自测：读 ID/状态/页 0/页 1/只读 program 忽略 | `python3 _scratch/qemu_harness/s1nand_test.py` | PASS |
| L2b | 两机型同一序列（s1-linux + s5-rtos） | `python3 _scratch/qemu_harness/s1nand_machines.py` | PASS |
| L3 | 合成 NAND 镜像 + 真实 03_program 全链安全跑 | `python3 _scratch/qemu_harness/s1_chain_test.py` | PASS |
| R | 原有四场景回归（baseline/irq/gdbstub/linux） | `python3 _scratch/qemu_harness/run_regression.py` | 4/4 PASS |
| 总入口 | 分层编排 + 失败取证包 | `python3 _scratch/qemu_harness/run_suite.py --tier all` | **6/6 PASS** |

L3 单项耗时约 15 s（含 132 MiB 镜像从 ext4 加载），全量约 75 s。

### 28.2 L3 红线（每条都是断言，不是观察）

`_scratch/qemu_harness/s1_chain_test.py` 每次运行都会检查：

1. **镜像不变**：运行前后对运行副本做 SHA-256，必须一致（QEMU 只把镜像读进 RAM）。
2. **0 PROGRAM / 0 ERASE**：控制器日志里不得出现 `PROGRAM page=`/`ERASE block`。
3. **0 意外 UNDEF**：只允许固件已知的 3 个 FPU 陷阱服务点（0x6C1BC0/0x6C1BD4/0x6D19BC）。
4. **检查点**：最终 PC = 0x2733C8（SSP0 等待点），且 PC 直方图 ≥50% 停在该点。
5. **SSP0 对端握手**：`acks ≥ 1`。
6. **NAND 真被读**：≥1 次 READ ID、≥64 次 READ PAGE。
7. **DRAM 锚点**：EC 对象指针 `[0x2E9EB4]` 落在 0x02000000–0x04000000；peer 种子 `[0x209C4/0x209C8]` 已清零。
8. 失败时自动生成 `_scratch/qemu-rtos/chain/FAIL_<ts>/`：stderr 尾部、summary.json、`repro_cmd.txt`。

`run_suite.py` 再包一层：任一 suite 失败会在 `_scratch/qemu-rtos/forensics/<ts>_<name>/` 留下 stdout/stderr/summary/repro，四个 suite 的复现命令都写死在 bundle 里。

### 28.3 安全闸的实测证据

- 默认只读：`S1_NAND_ALLOW_WRITE` 未设置时，program/erase 只应答不落盘（L2 自测里有专门的“program 被忽略且页 0 不变”用例）。
- **写开关打开也不写**：用 `S1_NAND_ALLOW_WRITE=1` 跑完整启动（10 s），日志里 **PROGRAM=0、ERASE=0**，最终 PC 仍 0x2733C8。说明正常启动路径本身不写 NAND，写开关只是“允许”，不是“触发”。
- 未知命令：默认记录后继续；`S1_NAND_STRICT=1` 时置失败位并打 `STRICT: unknown command`，供 fail-closed 实验。
- 镜像来源：`mk_s1_nand.py` 从官方 UPD 合成，运行副本放在 `/root/s1/nand-run/`（ext4），工作区内的 `s1-nand.bin` 是源真相；两者逐字节一致（L3 记录 `source_sha256` 与运行副本 hash）。

### 28.4 NAND 镜像合成（S1 版 mk_flash_from_upd）

`_scratch/qemu_harness/mk_s1_nand.py`：

- 解析 UPD 表（0x2EC，0x5C/项），`name/off/size/unk/enc/sha256/iv`；
- `unk` 即 2048 字节页空间的 flash 偏移：loader1=0、loader2=0x1000（页 2）、loader3=0xA800（页 21）、program=0x80000（页 256）、resource/postboot1=0x1240000（block 146）——与 Luminol 的 S5 常量 `PROGRAM_PAGE=256`、`RES_PHYS_BLK_START=146` 完全一致；
- 物理页按 512+22、3×(512+14) 编码（与 S5 相同），spare 默认 0xff，`--oob s5` 写 0xC9/0x59/0xDD；
- 输出 65,536 页 × 2112 B = 138,412,032 B；page0==loader1、page21==loader3、page256==program 开头均已校验；
- 缺失分区（UPD 表里有、解密集中没有）：history/fileinfo/ninsho_db/avchd_info/wifi_info/menu_save。

### 28.5 当前 L3 结果与已知缺口

一次典型 L3（合成镜像 + `S1_NAND=1`）：

```
run 0: PASS  pc=2733C8 ec=026D9E8C acks=1 id=2 page=64 prog=0 erase=0 undef=3 expected=3 unknown=0 top=2733C8(94%)
```

- 固件启动时读 2 次 ID、扫描 block 0 页 63→0（64 次 READ PAGE），随后进入 SSP0 等待；扫描代码（0x265600 区域）在解析页内 4 个字构造 FTL 映射/坏块位图（0x265896 写 bitmap、0x264772 查表）。
- **缺口**：合成镜像的 block 0 尾页是 0xff，没有设备首次格式化写入的 FTL 表/BBT 条目，因此扫描找不到有效表（即使允许写，固件也不主动格式化：0 写）。这是下一阶段唯一挡在“FTL 挂载成功”前的信息缺口。
- 下一步候选：a) 断点 0x264772/0x265896 记录比较值，反推表项格式并合成；b) 用真实 S1 的 NAND 前 128 KiB dump 对照；c) 若有更完整 UPD（含 6 个缺失分区）先补齐。

### 28.6 复现

```bash
# 合成镜像（一次性，138 MB 输出到工作区临时区）
python3 _scratch/qemu_harness/mk_s1_nand.py \
    _scratch/S1___V25_ALL_PATCHED.bin \
    _scratch/qemu-rtos/nand/s1-nand.bin --oob s5

# 分层全跑
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm \
    python3 _scratch/qemu_harness/run_suite.py --tier all

# 只跑 L3
python3 _scratch/qemu_harness/s1_chain_test.py --seconds 10
```

## 29. 真实 loader 链的第一次尝试（2026-12-01）

> **已被 §30 修正**：本节把 0x5A0 当成 boot 页判定点是错的（真实判定在 0x672，
> 见 §30.5）；「读到 0x00」也是探针未按 sp 对齐读造成的假象。
> 本节保留作为过程记录，结论以 §30 为准。

目标：不再散载 03_program，而是让 CPU 从 reset 向量执行 loader1（NAND page 0），由 loader1 自己读 loader2/3/program。

### 29.1 已打通的部分

- `_scratch/qemu_harness/s1_loader_chain.py`：`-M s5-rtos`、`smp=1`、PC=0x0、cpsr=0x1D3、sp=0x100000，`S1_NAND=1` + 合成镜像。
- loader1 真实执行并**自己发起 NAND 读**：先读 page 8/9/10，再扫描 page 0..10（col=0、quarter 0），全部由 0x70021000 控制器完成；无 UNDEF。
- 这说明 loader1 走的正是我们建模的寄存器/命令子集（0x100/0x78e/0x38e、+0x1c 数据口、+0x42 错误位）。

### 29.2 卡点：boot 页标记检查

loader1 在 0x54E 从数据口预取 8 字节，0x5A0 处 `ldrb r1,[sp]; cmp r1,#0xC9`；不匹配则走 0x680，最后停在 0x6AA（`b .`）。

- `_scratch/qemu_harness/s1_loader_probe.py` 用断点 0x5A0/0x680 实测：命中 0x5A0 时 `[sp]` 的 8 字节是 **0x00**（不是 0xC9）；命中 0x680 后停在 0x6AA。
- 已试过把 boot 页（loader1/2/3）**每个 quarter 的 spare 都写 0xC9**（`mk_s1_nand.py --oob s5all`），结果不变——说明问题不在“标记写少了”，而在于 loader1 期望的**数据流顺序/预取来源**与当前模型不同（可能是 data-only 流 + 独立 spare 通道，或 boot 描述页格式）。
- 模型侧已加 `SPARE quarter=... page=... b0=...` 逐 quarter 跟踪，日志里能看到 page 9/10 的 q1 spare 被反复读取（0xff→0xC9 试验）。

### 29.3 下一步（精确靶点）

1. 在模型里加“数据口字节级 trace”（每次读 +0x1c 记录 page/quarter/offset/值，仅前 N 字节），跑 loader1 一页，得到它实际消费的 520 字节序列。
2. 对照 loader1 0x4A6–0x680 的拷贝循环，确认它是“512 数据 + 8 spare 交替”还是“512 数据连续、spare 另取”；据此调整模型的数据口语义或镜像布局。
3. 若确认需要 boot 描述页，再从 loader1 的读页地址计算规则（0x4A6/0x4C2 附近的 page 计算）反推它想找的页号，而不是固定 0..10。

### 29.4 现状

- 标准镜像已恢复为 `--oob s5`（CRC32 5cc039aa），L3 全链仍 **PASS**（0 写、检查点、锚点）。
- loader 链脚本/probe 脚本保留在 `_scratch/qemu_harness/`，不影响 L0–L3 套件。

## 30. loader 链攻关：三处模型缺陷与 boot 描述符实测

### 30.0 结论速览

- 定位并修正 **3 个真实建模缺陷**：`0x700` 不推进 quarter、`+0x40` 的 bit4 被回读、page 行的 `0x40` 平面位未剥离。
- loader1 现在**判定 boot 页有效**：0x672 命中 `0xC9` → 0x69C 接受分支（探针可复现）。
- 全量套件仍 **6/6 PASS**（L0 / NAND 自测 / 双机型 / L3 全链 / L3b boot 协议 / 回归）。
- 真实 loader 链**仍未跳到 loader2**：描述符字段只反推到一半，缺 OOB 真值。

### 30.1 新增调试能力（`s1_nand.c`）

| 开关 | 作用 |
| --- | --- |
| `S1_NAND_TRACE=1` | 每次 MMIO 访问打印 `off/size/val/+ 触发它的 pc` |
| `S1_NAND_DUMP=<n>` | 数据口前 n 字节按 `DATA seq/page/q/pos/val` 打印 |
| （trace 内含） | `BLOCK page= q=` 流开始；`SPARE quarter= page= b0=` 每 quarter 的 spare[0] |
| `S1_NAND_BOOT=1` | boot-loader1 模式：`+0x40` 读回屏蔽 bit4、page 行剥 `0x40` |

### 30.2 缺陷一：`0x700` 没有推进 quarter

原实现每次都用 `+0x12` 的 col 重新算 quarter，于是「读下一 quarter」永远落回同一块。
对齐 Luminol 语义后：`0x38e` 时锁存 `page_sel`/`q_sel`，`0x700` 让 `q_sel` 递增（0→1→2→3 封顶）再从锁存页取块。

证据：修正前 page 9 的 4 次 `0x700` 全部回 q1(`0x216`)；修正后依次回 q0/q1/q2/q3。

#### 30.2.1 直接断言（2026-12-01 晚补）

`s1nand_test.py` 不再只测单个 quarter：对 page 1 连发 `0x38e` + 三次 `0x700`，
四个 quarter 的 512 字节数据与 spare[0] 各不相同，逐项比对：

```
quarter walk = 43424140 83828180 c3c2c1c0 a3a2a1a0 (dwords) / spare0 de 11 22 33
```

只要 `0x700` 退回"按 col 重算"，这里就会退化成四次相同的数据 → 立即 FAIL。

顺带修掉两个**测试脚手架**的几何 bug（不是模型问题）：

1. 结果页原来在 `0x100200`，而 stub 代码本身长到 `0x2d0` —— 写结果等于改自己的代码；
   已移到 `0x103000`（machines 测试用 `base+0x101000`）。
2. 每个 quarter 实际 520 字节，缓冲间距却只有 `0x200`(512) —— 后一个 quarter 会覆盖
   前一个的 spare 区，导致 spare 读到的其实是下一块的 data。间距改为 `0x400`。

### 30.3 缺陷二：`+0x40` 的 bit4 被回读（最隐蔽的一个）

loader1 0x63A 是**前索引读-改-写**：

```
ldrh r1,[r0,#0x40]!   ; r0 += 0x40, 读回寄存器
orr  r1,r1,#1
strh r1,[r0]          ; 写回 原值|1
```

模型早期把写进去的 `0x10`（FIFO flush 位）当粘滞状态回读，于是写回 `0x11` → 模型认为「又要 flush」→ 把**刚填好的 FIFO 清空**，loader1 读到全 `0xFF`。
修复：boot 模式下 `+0x40` 读回屏蔽 bit4。**RTOS 路径必须保持粘滞**，否则 L3 的 block scan 由 64+ 页掉到 22 页，`block scan ran` 直接 FAIL（已实测，见 30.7）。

### 30.4 缺陷三：page 行的 `0x40` 平面位

loader1 会把从 spare 学到的 `0x40` 标志 OR 进 `+0x14` 页行（plane/读模式位，不属于页号）。
Luminol 用 `boot_loader1 && vec != 0x06280000` 判断；S1 侧用 `S1_NAND_BOOT=1` 显式开关，命中时 `page &= ~0x40`。

### 30.5 loader1 的真实判定路径（实测，取代 §29 的错误结论）

```
0x66A  mov  r0, sb            ; r9 = 页缓冲基址
0x66C  bl   0x2AC             ; 读 520 字节 (512 数据 + 8 spare)，0 = 成功
0x670  cbnz r0, 0x67A
0x672  ldrb r0, [sb, #0x200]  ; spare[0]
0x676  cmp  r0, #0xC9
0x678  beq  0x69C             ; 有效 boot 页
0x67A  adds r7,#1 ; cmp r7,#8 ; 8 次尝试
0x680  ...                    ; 全失败 → 0x6AA 死循环
```

§29 里把 **0x5A0** 当成判定点是错的：那是另一条辅助路径（0x54E 从数据口取 8 字节到栈），
而「读到 0x00」则是探针按 16 字节对齐读造成的假象。

### 30.6 boot 描述符（部分反推）

接受后：

```
0x69C  ldrb r1,[sb,#0x203] ; ldrb r0,[sb,#0x202]
0x6A4  orr  ip, r0, r1, lsl #8     ; ip = spare[2] | spare[3] << 8
0x6A8  b    0x390
...
0x462  orr.w r6, ip, r0, lsr #2    ; 下一次读的页号 = ip | (r0>>2)
0x466  strh r6, [r1, #0x14]
```

实测（`--boot-chain` 合成 spare[2..3]=0x0015 → 21 = loader3）：loader1 实际去读 **page 29 = 21|8**，随后 29、29、31。

⇒ 该字段不是裸页号，而是带一个 `|8` 子块偏移的编码；单靠现有布局无法同时满足 `page = ip|8 = 目标页`。

### 30.7 命令与证据

```
# boot 页判定（应出现 hit accept）
S1_NAND_BOOT=1 S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm \
  python3 _scratch/qemu_harness/s1_boot_probe.py 6
#   hit accept pc=0000069C r0=000000C9 ... spare=c9ff...

# 描述符解码（ip / r6 / 页写）
S1_QEMU=... python3 _scratch/qemu_harness/s1_chain_probe.py \
  _scratch/qemu-rtos/nand/s1-nand-chain.bin 5

# 单步全路径（含 accept 之后每一步的寄存器）
S1_NAND_BOOT=1 S1_NAND_SRC=... python3 _scratch/qemu_harness/s1_step_trace.py 30000

# 合成带描述符的镜像（仅实验，不进套件）
python3 _scratch/qemu_harness/mk_s1_nand.py _scratch/S1___V25_ALL_PATCHED.bin \
  _scratch/qemu-rtos/nand/s1-nand-chain.bin --oob s5 --boot-chain   # crc32 1108ba2d

# 回归
python3 _scratch/qemu_harness/run_suite.py --tier all             # 6/6 PASS
```

### 30.8 为什么停在这里（明确的前置条件）

UPD 容器只装**数据 payload，不含 OOB**；`0xC9` 标记和描述符字段是产线烧写时写在 spare 里的。
合成镜像只能靠反推，而 loader1 的页号算术里那个 `|8` 项在现有布局下无解（loader3 在 page 21，`21|8=29`），
继续调参就是在猜编码，收益低于风险。

**解锁真链的唯一前置条件：拿到带 OOB 的 NAND dump（哪怕只有前 64 页 / 128 KiB）。**
拿到后 `mk_s1_nand.py` 只需增加一个「直接搬运物理页（含 spare）」的入口，本节的三个模型修正即可原样复用。

### 30.9 新增 L3b 回归守卫

`_scratch/qemu_harness/s1_boot_test.py` 把 loader1 的读协议固化成断言（0.5 s）：

- 断点 0x69C（接受分支）/ 0x6AA（死循环）；
- 要求至少接受一页，且该被接受页的 `spare[0] == 0xC9`；
- 它同时覆盖 30.2–30.4 三处修正：任何一处回退都会让它 FAIL。

已并入 `run_suite.py --tier l3`（套件名 `boot-proto`），全量由 5 项变 **6 项**：

```
$ python3 _scratch/qemu_harness/run_suite.py --tier all
doctor PASS  nand-selftest PASS  nand-machines PASS
chain PASS  boot-proto PASS  regression PASS
6/6 suites passed
```

### 30.10 本节的净收益

即便真链未通，这三处修正把模型从「能读页」提升到「能跑真实 boot-loader 的读协议」：

1. quarter 推进 → 多 quarter 顺序读语义正确（RTOS 与 loader 共用）；
2. `+0x40` 回读语义 → 解释了「为什么 loader 会把自己刚填充的流冲掉」这类真实故障模式；
3. `0x40` 平面位 → 与 Luminol 对 S5 的处理完全对齐，便于两边交叉验证。

### 30.11 安全红线复核（可写模式，模型改动后重跑）

`--allow-write` 让 `s1_chain_test.py` 保留 `S1_NAND_ALLOW_WRITE=1`，用来证明
**固件本身不写 NAND**（不是靠模型只读挡住）：

```
$ python3 _scratch/qemu_harness/s1_chain_test.py --allow-write --seconds 10 \
      --out _scratch/qemu-rtos/chain-writable
run 0: PASS  pc=2733C8 ec=026D9E8C acks=1 id=2 page=64 prog=0 erase=0 undef=3 expected=3
    PASS image unchanged / 0 PROGRAM / 0 ERASE / 0 unexpected UNDEF / final pc checkpoint ...
```

即：即使把写通路打开，完整启动仍然 **0 次 PROGRAM、0 次 ERASE**，镜像 SHA-256 不变，
检查点仍是 0x2733C8。三处模型修正之后该结论依然成立。

## 31. 镜像溯源订正：UPD 是加密投递包，6 个"缺失分区"其实是空占位（2026-12-01）

### 31.1 实测数据

对 `_scratch/S1___V25_ALL_PATCHED.bin` 的 32 个表项逐条算 payload 前 8 KiB 的字节熵：

| 分区 | enc | size | 熵 | 实际内容 |
| --- | --- | --- | --- | --- |
| loader1 / loader2 / loader3 / program | 3 | 4 K … 14 MB | **7.96–7.98** | **密文** |
| postboot1–5、music、osdover、osddata、zimage、rootfs1/2 … | 3 | … | 7.97–7.98 | 密文 |
| history / fileinfo / ninsho_db / avchd_info / wifi_info / menu_save | 2 | 16 K … 896 K | **0.00** | **全 0x00 或全 0xFF 占位** |
| storage | 2 | 0 | — | 空 |

对照：`_scratch/s1_plain/00_loader1.bin` 开头是 `11 00 00 ea`（ARM 分支指令），
而 UPD 里 loader1 的开头是 `74 0b b5 94 …` —— **两者不同**，说明明文不来自这个 UPD。

### 31.2 结论（订正 §28 / §6.5.20 的表述）

1. **UPD 只提供布局**：flash 偏移、分区大小、加密类别（`enc`）。它不提供明文。
2. 镜像里的**明文载荷来自 `_scratch/s1_plain/`**（已解密的 46 个分区文件）；
   页面/块偏移仍由 UPD 表定标，这部分以前是对的。
3. 之前记为"缺 6 个分区"不准确：这 6 个（+`storage`）在包里就是 **`enc=2` 的空占位**，
   真机是首次开机时由固件格式化写入的。所以我们没有"丢"它们，**包里本来就没有内容**。
4. 因此合成镜像已经是**该投递包能给到的完整上限**：`mk_s1_nand.py` 输出与
   `_scratch/qemu-rtos/nand/s1-nand.bin` **逐字节相同**（crc32 `5cc039aa`），可复现。

### 31.3 影响面

- L3 的"块扫描只扫到 22/64 页、找不到 FTL 表"**不是合成错误**：FTL/BBT 属于
  设备首次格式化产物，且大概率写在 **OOB**（spare）里 —— 与本轮 loader 链卡在
  **同一个根因：没有带 OOB 的真实 dump**。
- 换句话说，剩下三个未决项（loader 链、FTL 表、6 个空分区）合并成**一个前置条件**：
  **一份带 OOB 的 NAND dump（前 64 页 / 128 KiB 即可开始）**。
  拿到后：`mk_s1_nand.py` 加"直搬物理页"入口 → loader 链与 FTL 表可同时解锁；
  6 个空分区仍需真机首次格式化后的内容，但它们的缺省是 0xFF，不影响启动路径。

### 31.4 可复现的溯源检查

```bash
# 逐条打印 enc / 大小 / 熵分类
python3 - <<'EOF'
from pathlib import Path
import struct, collections, math
raw = Path("_scratch/S1___V25_ALL_PATCHED.bin").read_bytes()
for i in range(32):
    o = 0x2EC + i*0x5C
    name = raw[o:o+12].split(b"\x00")[0].decode()
    rel, size, unk, enc = struct.unpack_from("<IIII", raw, o+0x0C)
    p = raw[rel+0x200: rel+0x200+min(size, 8192)]
    c = collections.Counter(p); n = max(len(p), 1)
    e = -sum((v/n)*math.log2(v/n) for v in c.values()) if p else 0.0
    print("%-10s enc=%d size=%9d entropy=%.2f" % (name, enc, size, e))
EOF

# 重新合成并确认与标准镜像完全一致
python3 _scratch/qemu_harness/mk_s1_nand.py _scratch/S1___V25_ALL_PATCHED.bin \
    /tmp/regen.bin --oob s5          # crc32=5cc039aa
```

`mk_s1_nand.py` 现在会额外打印 `enc=N`、`enc=2 blank placeholders …`，
并在"明文文件恰好等于 UPD 密文"时告警（防止把密文当明文烧进镜像）。

## 32. spare[2..3] 的真实含义：不是"下一级页号"，是存储区块基址（2026-12-01 晚）

### 32.1 从 Luminol 的 S5 零 dump 生成器反推

`_scratch/upstream/Luminol/qemu/mk_flash_from_upd.py` 里写死了 S5 的 OOB 约定：

| 区域 | spare 前缀 | 说明 |
| --- | --- | --- |
| loader1（页 0..7，**4 份副本**） | `C9 FF 40 00 00 02` | `C9`=有效 boot 页；spare[2]=0x40 是平面/读模式标志 |
| loader2 / loader3（页 8..50） | `C9 FF 92 00 FF 02` | 两级用**完全相同**的前缀 |
| program（页 256+） | `59 FF 00 00` | loader3 检 `'Y'` |
| BBT 哨兵（页 128/192） | `BB FF 03 00 00 FF` | 坏块表 |
| resource | `DD` + BE16(L) | 逻辑块号 |

`docs/S5_HARDWARE_AND_FIRMWARE_ARCH.md:136` 直接点明：**`0x92` 是 43 个存储分区的
Block 基址**。所以 spare[2..3] 是"**存储区/FTL 块基址**"，绝不是什么"下一级页号"——
loader2 和 loader3 用同一个值就是铁证。

### 32.2 与 S1 实测对上了

把 S1 镜像换成同一套约定（`mk_s1_nand.py --oob s5style`，crc32 `9c05bec1`）后，
loader1 的读页从 `29/31` 变成 **154/155**：

```
154 = 0x92 | 8 = 146 | 8        (146 = 0x92 = 存储区块基址)
```

这与 loader1 的算法 `page = (spare[2..3]) | (r0>>2)` 完全一致，说明
**loader1 在接受 boot 页之后，去读的是"存储区基址页"，也就是 FTL/BBT 的入口**，
不是下一级 loader。我们之前把 `ip` 当页号追是方向错了。

### 32.3 这改变了"卡点"的性质

- 之前认为：卡在"下一级 loader 地址编码未知" → 需要真实 OOB。
- 实际情况：卡在**"存储区基址页上没有 FTL/BBT 内容"** → 和 L3 的 block scan
  解析不到表是**同一个洞**。
- 而这个洞可以像 Luminol 那样**合成**：他们已经用 `BB FF ..` 哨兵页把 S5 的
  BBT 检查喂过去。S1 侧对应的工作是：在 154 附近按固件期望的格式摆一个最小 FTL/BBT。

### 32.4 下一步（不需要硬件）

1. 断点 0x664/0x680 观察 154/155 两页读回的数据被送到哪个缓冲区、随后哪个函数解析它
   （对应 L3 里的 0x264772 / 0x265600 块扫描）。
2. 按解析逻辑合成最小 FTL 头（参考 Luminol `BB FF 03 00 00 FF` 的哨兵做法）。
3. 一旦 loader1 放行，再回头处理 loader2/loader3 的加载地址。

### 32.5 对"要不要上硬件"的影响

见 §31.3 的合并结论：**硬件 dump 仍是唯一能拿到"真值"的路**，但 §32 说明
"让固件继续跑下去"这件事**不需要真值**——Luminol 的 S5 链路就是纯合成跑通的。
两条路并不冲突：合成让模拟器可用，真 dump 让结论可证。

## 33. 追 FTL 入口：两次黑盒实验与"12 个 quarter"的新线索（2026-12-01 夜）

### 33.1 已确认的流程（单步实测，`s1-nand-s5style.bin` crc32 `9c05bec1`）

```
0x672 chk spare[0]==0xC9  -> 0x69C 接受（page 3，spare = C9 FF 92 00 FF 02 FF FF）
0x69C ip = spare[2] | spare[3]<<8 = 0x0092
0x390 r0 = 0x92 -> 0x3A8 sl = (0x1800>>11)<<2 = 12      ; 期望 12 个 quarter
0x462 r6 = ip | (r0>>2) = 0x92 | 8 = 0x9A = 154          ; 写 +0x14
0x466..0x456 读 page 154 的 4 个 quarter（0x7BE + 3×0x700）
             再读 page 155 的 4 个 quarter
fp 始终为 0  -> 0x5BE `orrs ip,ip,r0 ; bne 0x680`
0x680 [sp,#0xc]==0 -> 0x6AA `b .`                        ; 死循环
```

关键量：**`sl = 12` = 3 页 × 4 quarter**，而 `fp`（已接受的 quarter 计数）始终为 0。
即 loader1 认为"读到的 quarter 一个都不合格"，只读了 154/155 两页就放弃（第 3 页没读到）。

### 33.2 实验一：page 154 的前 16 字节全写 0x0123（黑盒探针）

目的：验证"它是否把 154 里的 16 位数当下一页号"。
结果：**下一步读的页号没变**（仍是 154/155），说明决定不来自这两个页面的前 16 字节。
镜像 `s1-nand-probe154.bin` crc32 `346d92cd`。

### 33.3 实验二：按 S5 约定在 154/155 放 BBT 哨兵 `BB FF 03 00 00 FF`

目的：套用 Luminol 给 S5 喂 BBT 的做法。
结果：**仍然停在 0x6AA**，读页序列不变。
镜像 `s1-nand-bbt154.bin` crc32 `4c1e4663`。

### 33.4 结论：靶点从"内容"转到"per-quarter 接受条件"

两次负结果把靶点收敛了：问题不在 154/155 里放什么，而在
**`0x3CC..0x456` 这个 quarter 循环里，每个 quarter 的"合格"判定始终为假**（`fp` 不增）。

下一枪应该打这里（都不需要硬件）：

1. 断点 `0x5BA`（成功标志写入点）与 `0x452`（`r5` 自增处），观察 `fp/r5` 的变化；
2. 顺 `0x43E`（等 `+0x40` bit7）、`0x482`（读 `+0x22` bit1）、`0x44E`（写 `+0x40` |= 1）
   这三处，确认模型侧哪个状态位与真机不符 —— 很可能又是"命令寄存器位语义"问题
   （我们已经在 `+0x40` 上栽过一次）；
3. 若确认需要真机状态位，则回到硬件路线（见下面的取舍）。

### 33.5 取舍：继续软件路 vs 上硬件

| 路线 | 能解锁 | 代价 |
| --- | --- | --- |
| 继续软件（本节 33.4 的 1–3 步） | loader1 放行 → loader2/3 加载地址 → FTL 表格式 | 还需数轮，且每一步都是"猜语义" |
| 硬件：逻辑分析仪抓 boot 总线 | 前 64 页真值（含 spare）→ 所有语义一次性定标 | 需拆机/探点，几百元 |
| 硬件：坏板 + 编程器 | 全片真值（含 FTL/BBT） | 几百元 + 拆焊 |

两条路不冲突：软件路让模拟器"能跑"，硬件路让结论"可证"。
按项目目标（真机安全验证），最终仍建议拿一份真值；但软件路已证明**不需要真值也能前进**。

### 33.6 固件不校验芯片 ID（负结果，但很有用）

把 `S1_NAND_ID` 从 `98aa`（我们编的）换成 Toshiba 1 Gbit 的 `98d1`，跑完整启动：

```
s1nand: READ ID -> 0x98 0xd1        (两次)
READ PAGE 次数 = 64，最终 pc = 0x2733C8，PASS，prog=0 erase=0
```

**行为完全一致**。说明 03_program 这条路径**不校验 NAND ID**，因此：

- 我们镜像里的 `98aa` 不会误导固件，也不影响 L3 结论；
- 想确定真实型号，只能看**芯片丝印**或做芯片级读取，不能从固件行为反推。

### 33.7 从几何反推芯片规格（供硬件选型用）

镜像参数（UPD 表 + 固件访问模式）给出：

```
页大小 2112 = 2048 数据 + 64 spare
块大小 64 页 → 128 KiB 数据 + 4 KiB spare
总页数 65536 → 1024 块
数据容量 = 1024 × 128 KiB = 128 MiB = 1 Gbit
```

即**1 Gbit SLC/MLC、2 KiB 页、64 页/块的并行 NAND**（如 Toshiba TC58NVG0S3E 一族，
或 Samsung K9F1G08U0x）。这决定：

- 封装大概率是 **TSOP-48**（1 Gbit 世代常见）→ 可用夹子读，不必拆焊；
- 若实测是 BGA，则必须拆芯片。

**硬件动作前先做的一件事：拆机看丝印拍照片**，再定夹具/编程器型号。

### 33.8 本轮软件路线的净结论

| 尝试 | 结果 |
| --- | --- |
| 移植 S5 OOB 约定 | loader1 接受 boot 页、并按 `spare[2..3]` 去读存储区（154/155） |
| 154 前 16 字节放探针值 | 下一步页号不变 → 决定不来自这些字节 |
| 154/155 放 S5 式 BBT 哨兵 | 仍停 0x6AA |
| 换芯片 ID | 固件不校验，行为不变 |

靶点已收敛到**单个 quarter 的接受判定**（`0x3CC..0x456`，`fp` 不增）。
继续软件路就从这个循环的状态位下手；要一步到位则转硬件取真值。

### 34.6 `fp` 是"每趟 12 个"的趟计数，而每趟只读 8 个 quarter

在 `0x5B4`（`cmp fp, sl`）逐次取样（`s1-nand-c9boot.bin`）：

```
第 1 趟：fp = 0,1,2,3,4,5,6,7,8   （r0 0x20→0x2C，sb 0x70028000→0x70029000 = +8×0x200）
第 2 趟：fp 从 0 重新开始 …
```

- `fp` 在**每趟开始时重置为 0**，`sl = 12` 是单趟目标；
- 每趟只缓冲 **8 个 quarter**（`sb += 0x1000`），即实际只读了 **2 页**；
- 第 3 页的 `0x38e` 确实发出去了（日志里有第三个 `READ PAGE`），但它的 quarter 从未被搬走 —
  内层重试计数 `0x67C: cmp r7,#8` 在 8 次后直接跳到 `0x680` 收尾。

### 34.7 顺手发现并修掉一个模型缺陷：新的 `0x38e` 应重启数据流

第 2 趟的 `[sb+0x200]` 里出现的是**真实 ARM 指令**（`0900a0e1 500e00eb`、`1c1100e3 ac271fe5`），
而不是 FTL 页的数据 —— 说明新的一次页读被**残留 FIFO**服务了。

于是给模型加了：boot 模式下 `0x38e` 先 `fifo_clear()` 再 push（真机上新页读会重启数据流）。
**套件仍 6/6 PASS**（该改动只在 `S1_NAND_BOOT=1` 生效，L3 走的是 RTOS 路径）。

但加上之后读页序列没变，`fp` 仍只到 8 ⇒ 残留数据不是唯一原因，卡点回到"第 3 页算不出来/不被搬走"。

### 34.8 下一轮的两个具体假设

1. **`sl=12` 可能不是 quarter 数**。它由 `0x3A8: lsl.w sl, r0, #2`（r0=3）算出，
   而 r0 来自 `[sp,#0x18] >> 11`（0x1800>>11 = 3）——`[sp,#0x18]` 是调用者传入的参数，
   很可能表示"要读的**字节数**/块数"，而不是 quarter 数。下一枪：断 `0x390` 处追 `[sp,#0x18]` 的写入方。
2. **第 3 页的页号来自第二处公式**。`0x57C` 与 `0x466` 都写 `+0x14`，但 `0x57C` 用 `ip|(r0>>2)`
   且 `r0` 每页 +4；如果调用者本意是"连续三页"，`ip` 的低 4 位必须为 0（已用 sweep 验证），
   但扫出来仍失败 ⇒ 第 3 页可能不是 `ip|x`，而是别的来源（例如上一页数据里的字段）。

### 34.9 本轮状态

- 模型：新增 boot 模式 FIFO 重启（`s1_nand.c`），套件 **6/6 PASS**，标准镜像未动（`5cc039aa`）。
- 工具：`stamp_c9boot.py`（逐 quarter 打标记）、`sweep_ip.py`（`ip` 扫描 + 自动跑 loader）。
- 进展：`fp` 0 → 8（首次），`ip` → 三页窗口的映射完全确定。

## 35. 软件路线续攻：loader1 预取流水线与 FIFO 丢失（2026-12-01）

### 35.1 接手实验与既有解释的订正

原样运行 `python3 _scratch/qemu-rtos/nand/try_bbt_window.py 0x90 0x94`：两项均停在 `0x6AA`。`window/win90.bin` crc32=`1a62f8c4`，目标页 152/153/154，实际读页集合 0/1/2/3/8/9/10/152/153；`window/win94.bin` crc32=`d8844be1`，目标页 156/157/158，实际集合 0/1/2/3/8/9/10/156/157。BBT 哨兵没有放行；不能据此推断 FTL 格式。

接手时本文件实际缺少 §34 标题及 §34.1–§34.5，仅有 §34.6–§34.9；以下以仓库中的反汇编与新 trace 为准，不复造缺失实验记录。

### 35.2 入口参数与第九个 quarter 的直接证据（修正 §34.6）

复现（WSL，项目根目录）：

```bash
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm python3 -u _scratch/qemu-rtos/nand/trace_loader_reader.py _scratch/qemu-rtos/nand/s1-nand-c9boot.bin
```

镜像 crc32=`05c9a44b`；改模型前完整证据：`_scratch/qemu-rtos/nand/reader-c9boot.log`、`reader-s1-nand-c9boot/reader.json`、`reader-evidence-before.txt`，模型副本 `s1_nand-before-pipeline.c`。

- `0x31A` **仅进入一次**，参数 `r0=8, r1=0x1800, r2=0x70028000, lr=0x134`。函数保存寄存器并分配局部变量后 SP 从 `0x7002BFF0` 降为 `0x7002BFAC`（差 `0x44`）；`[sp+0x18]` 是保存的 **r1 字节数**，不是 r6。`sl=12` 的确是向上按页取整后的 quarter 数。
- 在第一次从数据口取数前，`0x578` 已有 `r3=4, r5=4, fp=0, r0=0x24`：先预取四个 quarter，再发第五个。这是流水线，不是“每趟最多读两页”。
- 两次走到读取循环（首次 ip=0；fallback 描述符后 ip=0x92）都在 `fp=8, r3=12` 时读取第九个 quarter；数据、栈上 spare 全 FF，`+0x42` 为 0，随后 `0x5A0` 的 C9 检查失败。**第九个 quarter 被取了，但 FIFO 已空。**
- `0x67C cmp r7,#8` 属于 fallback boot 描述符扫描，不限制主读取循环；§34.6 把它解释为数据读取上限是错误的。`0x5BE` 在 ip=0 且未成功时进入 fallback；fallback 学到 ip=0x92 后，同一失败直接走 `0x680→0x6AA`。
- MMIO 日志显示首次发页 8，再发页 9，**第一个实际 BLOCK 却是页 9 q0**，随后仅页 9/10 的 8 个 quarter。模型在每次 `cmd=0x100` 以及 boot 新页读时清 FIFO，丢掉了预取的第一页。这给出可检验的模型修正：boot 模式保留这两类命令前的未读 FIFO，只由显式 `+0x40/+0x30` bit4 flush 丢弃。

### 35.3 FIFO 修正验证成功：fp 8→12，标准镜像也正常返回

模型仅有两个局部变化（完整 diff：`_scratch/qemu-rtos/nand/pipeline-model.diff`）：去掉 boot 新页读清 FIFO；`cmd=0x100` 只在非 boot 模式保留原清空行为。显式 `+0x30/+0x40` bit4 flush 仍有效。没有修改 guest 指令或标准镜像。

独立守卫 `_scratch/qemu_harness/s1_boot_pipeline_test.py` 按真实时序先排四个 quarter，再先发后取，给 12 个 quarter 各放唯一数据与 spare。改前实际读 4..11 后四个 FF（`pipeline-before.log`，预期 FAIL）；改后 **0..11 全部 520 字节逐字节相符，显式 flush 也正确**（`pipeline-after.log`）。这不是仅检查计数。

真实 loader 验证：

```bash
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm python3 -u _scratch/qemu-rtos/nand/trace_loader_reader.py _scratch/qemu-rtos/nand/s1-nand-c9boot.bin --label pipeline-c9boot --stop-at-return
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm python3 -u _scratch/qemu-rtos/nand/trace_loader_reader.py _scratch/qemu-rtos/nand/s1-nand.bin --label pipeline-standard --stop-at-return
```

两者都在 `0x690` 正常返回：**fp=12, sl=12, target=0x70028000, bytes=6144，RAM crc32=505d4cff**；镜像分别 `05c9a44b` / `5cc039aa`。证据 `reader-pipeline-{c9boot,standard}.log` 及各自同名目录的 `loaded.bin/reader.json`。所以“全 quarter 打 C9”并非所需条件；静态 `0x56E..0x574` 也证明仅 `(r8 & 3)==0` 时检查 C9，即每逻辑页首 quarter。

第一次全套 5/6 的唯一失败是旧 boot 守卫只等 fallback 接受点 `0x69C`，主读取成功绕过了它。已增强 `_scratch/qemu_harness/s1_boot_test.py`：①未改动标准镜像在 `0x690` 返回且全部6144字节与 NAND 页8..10一致；②只在派生测试副本中破坏页8的 C9，显式触发并保留原 fallback C9接受断言；③运行上述流水线守卫。没有去掉 fallback 检查。

最终验证：

```bash
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm python3 _scratch/qemu_harness/run_suite.py --tier all
```

**6/6 PASS**，包括 RTOS chain 和回归4/4；日志 `_scratch/qemu-rtos/nand/suite-pipeline-final.log`。标准镜像仍 `5cc039aa`（`bootlayout-verified.log`）。

### 35.4 启动物理布局与 mailbox 卡点（尚未声称 loader2 已执行）

L1 ARM `0x124..0x130` 硬编码从 **NAND页8读0x1800到0x70028000**；UPD 合成器按容器分区偏移把 loader2 放页2，因此即使正常读满，标准布局得到的也是 loader2 中段。**UPD分区偏移不等于冗余启动布局**。此前 §32 把这一读解释成 FTL/BBT 入口、把 ARM 指令当成错误残留，证据不足；现由真实调用者与逐字节读取证据纠正，不应继续给页154猜 BBT。

新增 `_scratch/qemu-rtos/nand/make_bootlayout.py`，仅另存实验镜像（标准镜像及页51之后均不改）：

- `bootlayout/s1-nand-bootlayout.bin`，crc32 **7c059951**：loader1 四份放页0..7；完整 loader2 放页8..26（q0 spare=C9 FF 40 00 FF 02，其他 quarter 无需 C9）。
- `bootlayout/s1-nand-bootlayout-l3p27.bin`，crc32 **0667af65**：再把 loader3 放页27..50。依据 loader2 静态调用：prefix `0x1A0..0x1AC` 读页11起0x8000到0x7B100000；body `0x7B100164..0x7B100170` 读页27起0xC000到0。此镜像已逐字节核对载荷，尚未在链中实际取到 loader3。
- 复现生成/检查：`python3 _scratch/qemu-rtos/nand/make_bootlayout.py`；`python3 _scratch/qemu-rtos/nand/make_bootlayout.py --loader3-page 27`；`python3 _scratch/qemu-rtos/nand/check_bootlayout.py`。manifest 分别为 `bootlayout/manifest.json` 和 `manifest-l3p27.json`。

先用7c059951跑真实链：

```bash
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm S1_NAND_SRC=/mnt/e/Project/S1/_scratch/qemu-rtos/nand/bootlayout/s1-nand-bootlayout.bin python3 _scratch/qemu_harness/s1_loader_chain.py 6
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm S1_LOADER_SMP=4 S1_LOADER_OUT=/mnt/e/Project/S1/_scratch/qemu-rtos/nand/bootlayout/run-smp4-all S1_NAND_SRC=/mnt/e/Project/S1/_scratch/qemu-rtos/nand/bootlayout/s1-nand-bootlayout.bin python3 _scratch/qemu_harness/s1_loader_chain.py 6
```

证据 `bootlayout-chain-smp1.log`、`bootlayout-chain-smp4-all.log` 及后者目录 `snapshot.json`：已读页8/9/10，**SRAM前0x1800与loader2完全相同**，0 UNDEF。但 CPU0 停 **0x70029D18**：这属于 L1 已重定位的 handoff stub（原offset0x6C4），等 `[0x70029CF0]==0x01010100`，并非已进入 loader2 或卡在 NAND。四核运行目前只有 CPU2 写入标志（mailbox=00000100），CPU1/3仍 PC0；显式 `vCont` 后仍然如此，需先诊断初始化/运行掩码。不能伪造 mailbox 来宣称真实链通过。

### 35.5 已圈定但尚未实现的后继项（静态证据，不是动态成功）

- 真正 machine 是 `s5-rtos`：源 `_scratch/upstream/s5-emulator/qemu/s5-rtos.c` 每次经 `patch_qemu.py` 复制和打补丁。`s1.c` 是 Linux 机型，不要在错的 machine 加修正。
- mailbox通过后，handoff stub 在 `0x70029D64` 写 **0x7C148000=0x102**，`0x70029D70` 等低12位回显，再跳0。当前该寄存器落在unknown MMIO（恒0/丢写），无 remap。需要 boot-only 原生 alias：把 pool_sram（0x70028000，大小0x4000）别名到0；L2 body写0x116时切回原DRAM低alias。这是由固件写序列导出的待验证模型，不是假装完整SoC语义。
- L2 prefix link于0；最早 mailbox等待0xA0要求02020200；随后 `0xAF0` 等 `[0x7C015210]==0xEF`、`0xB70` 等bit7。应逐项取动态证据，不能一次性把unknown寄存器全置ready。
- L2 body link于0x7B100000；当前machine只有0x7B000000..0x7B02FFFF coprocessor SRAM，余下loader2的目标尚无RAM。需独立 boot-only 可读写 backing，至少覆盖到body BSS末0x7B108D3C。
- L2 body随后等待04040400、remap=0x116、读loader3页27..50并跳0。当前还未动态走到这些点。

### 35.6 多核握手已独立放行，实际下一卡点为 remap（接近交接时完成）

独立诊断脚本 `_scratch/qemu-rtos/nand/smp-debug/probe.py`，使用同一镜像 **7c059951**，未改模型或guest指令。复现：

```bash
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm python3 _scratch/qemu-rtos/nand/smp-debug/probe.py qmp 2
```

完整 `qfThreadInfo/qsThreadInfo` 枚举得到 `m01,m02,m03,m04,l`；使用 `Hc-1` 后，仅通过 QMP 连续运行2秒（不再每50ms暂停）。结果：**CPU0=0x70029D74，CPU1/2/3=0x70029DE4（WFI），mailbox=01010101**。再连续2秒仍停D74。证据 `smp-debug/qmp.json`（包含GDB线程描述、HMP CPU状态和快照）。这证明四核确实可以完成真实握手；此前“CPU1/3未运行”的现象不能直接归因为模型缺核或错误RSP掩码，短周期pause/resume与single-TCG调度的具体关系尚待A/B。

**当前实际下一卡点已是0x70029D74的remap回读等待**（原offset0x720，寄存器7C148000尚未建模）。主 `s1_loader_chain.py` 仍保留高频50ms取样，尚未合入独立诊断的可靠运行方式；下一单元先合入完整线程枚举、Hc-1和首段连续运行>=2秒，再加最小boot-only remap并跑全套。独立实验的QEMU已通过上下文quit结束，无其启动的残留后台任务。

软件路线继续，未提出任何硬件采购/拆机动作。

### 35.7 主 harness 已复现四核握手（2026-12-01 续接）

将 `smp-debug/probe.py` 的完整 `qfThreadInfo/qsThreadInfo` 枚举、`Hc-1`、QMP连续运行至少2秒合入 `s1_loader_chain.py`，去掉50ms暂停及未经证实的“必为RSP掩码”解释。命令（仍经指定WSL Ubuntu-24.04/root wrapper执行）：

```bash
S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm S1_LOADER_SMP=4 S1_LOADER_OUT=/mnt/e/Project/S1/_scratch/qemu-rtos/nand/bootlayout/run-continuous-d74 S1_NAND_SRC=/mnt/e/Project/S1/_scratch/qemu-rtos/nand/bootlayout/s1-nand-bootlayout-l3p27.bin python3 -u _scratch/qemu_harness/s1_loader_chain.py 4
```

镜像CRC **0667af65**。日志 `_scratch/qemu-rtos/nand/chain-continuous-d74.log`、上述目录 `snapshot.json`：CPU0 **70029D74**，其余三核 **70029DE4**，mailbox **01010101**，remap回读0，L2前0x1800逐字节匹配，0 UNDEF。下一步仅补显式boot-only remap模型。续接发现本工作区无Git元数据，旧goal也未继承；已建立同目标续跑goal，不执行任何版本管理写入。

### 35.9 DDR 已放行，L2 body 缺 backing 的动态证据

`S1BootDDR`（新 `s1_boot_ddr.h`，由patch注入actual machine）只对已见写序列做boot-only即时ack假设：reset状态0，写7C015010=101100EF→状态EF；清control bit7→6F，写7C015008=10D01再置bit7→EF。未知控制写不ready，status只读；不声称完整DDR硬件语义/延时。真实trace已有初始control写和1300万次status读，见run-remap-probe/snapshot。Luminol恒EF不是时序证据。

`bash _scratch/qemu_harness/verify_boot_chain.sh ddr-ack` → **exit0**，构建、suite **6/6**、真实STR自测、三镜像CRC/载荷核验均PASS。独立 `S1_QEMU=/root/s1/qemu-install/bin/qemu-system-arm python3 -u _scratch/qemu_harness/s1_boot_remap_test.py`（日志remap-ddr-selftest-str.log）也PASS：boot-off保留DRAM，102共享SRAM、116恢复原DRAM；DDR reset/未知写不ready、status不能被写强置。自测亦需完整qf/qs+Hc-1和连续2秒，否则短周期暂停可令第二次STR还未执行。

初次带body断点的harness错误地再次resume已命中的断点导致QMP断开，日志chain-ddr-probe.log为该失败，不作为成功证据。已修复“命中请求断点立即取证，不再次resume”。可靠复现：

```bash
S1_LOADER_BREAKPOINTS=0x7b100000 S1_LOADER_DUMPS=l2head:0x7b100000:0x40 bash _scratch/qemu_harness/probe_boot_chain.sh ddr-body-zero
python3 _scratch/qemu-rtos/nand/summarize_chain.py ddr-body-zero
```

CRC **0667af65**；CPU0 **7B100000**、其余 **1F8**、mailbox03030303，NAND页11..26确已读完，body前64B全0（CRC758d6336，不匹配真实body）。unmodeled-MMIO有16527次、2048项（已截断），含7B193448写1及body载荷写。无断点对照chain-ddr-ack.log PC在7B30xxxx→7B62xxxx滑行于零MMIO，**不代表正确执行body**。下一步boot-only真正RAM覆盖7B100000..7B1FFFFF（含body、BSS到7B108D3C及已见7B193448），再逐字节验证0x8000载荷。


### 35.8 原生 remap 已进入真实 L2，suite 6/6（先于§35.9完成的历史步骤）

新增 `_scratch/qemu_harness/s1_boot_remap.h`；`patch_qemu.py`将其复制并向每次从upstream重拷的actual `s5-rtos.c`注入include/state/init。仅 `S1_NAND_BOOT=1` 生效：7C148000保存真实写值；102启用pool SRAM 0x4000到0的高优先级原生alias，116关闭alias恢复原DRAM。没有复制guest字节、改PC或邮箱。首次构建因头文件memory声明及诊断误用不存在API失败，已修复后构建成功。

`bash _scratch/qemu_harness/verify_boot_chain.sh remap-final` 的构建和suite成功，`suite-remap-final.log` **6/6 PASS**（regression4/4）。随后独立alias自测失败是GDB debug memory写不触发MMIO，正在改真实guest STR自测；整条脚本exit1不能记整体成功。

另跑主harness（同§35.7参数，OUT=`bootlayout/run-remap-probe`，CRC0667af65）→日志 `chain-remap-probe.log`、目录snapshot：CPU0 **00000AF4**，CPU1/2/3 **000001F8**，mailbox **03030303**，remap **102**，低地址与SRAM的L2前缀匹配，0 UNDEF。**真实L1→L2 prefix已动态通过**，当前卡点是AF0/AF4的DDR状态，不再是L1 D74。AF0整32位比较7C015210==EF；此前AEE真实写7C015010=101100EF。后续B70同寄存器只等bit7（静态）。仅计划boot-only已见control写触发的即时ack假设，未知写不自动ready，不能照搬Luminol恒EF。

### 35.10 L2 body 真实载荷与四核握手已通过，首次DDR错误已定位

在显式boot分支加1MiB独立RAM `7B100000..7B1FFFFF`，由patch_qemu.py可复现注入，覆盖body/BSS及已见7B193448。`S1_LOADER_BREAKPOINTS=0x7b100000 S1_LOADER_DUMPS=l2body:0x7b100000:0x8000 bash _scratch/qemu_harness/verify_boot_chain.sh bodyram` → **exit0**：构建、suite **6/6 PASS**、STR自测、CRC核验通过。`python3 _scratch/qemu-rtos/nand/summarize_chain.py bodyram` 确认 **全部32768B与L2[1800:9800]精确一致**，RAM CRC **2a0db37b**。镜像仍 **0667af65**，标准仍5cc039aa。

`bash _scratch/qemu_harness/probe_boot_chain.sh bodyram-run` → CPU0 **7B1006E2**，副核 **7B1001EC WFI**，邮箱 **07070707**，0 UNDEF。6E2是报告后永久环，并非状态轮询。`S1_LOADER_BREAKPOINTS=0x7b101130 S1_LOADER_DUMPS=ddrparam:0x7002bf68:0x7c bash _scratch/qemu_harness/probe_boot_chain.sh body-ddr-return` 捕获 **r0=00030D7A**，参数dump CRC659183bc。静态唯一错误映射12EC literal21FC与动态吻合；根因12D4向7C015010置mask360后，12E4调用105DB4要求7C015210的mask360全部置位。现模型未知control写令status0，需只扩展这条已见ack行为，尚未到PHY0170。

`S1_LOADER_BREAKPOINTS=0x7b105db4 S1_LOADER_DUMPS=control:0x7c015010:4,status:0x7c015210:4 bash _scratch/qemu_harness/probe_boot_chain.sh body-status-mask` 保存写后掩码直接证据。下一项扩展支持已见CTRL 1011008F（清360）/101103EF（置360），未知写继续不ready；每次仍构建+suite6/6。

### 35.11 mask360已通过；当前动态卡点是首次PHY阶段（干净检查点）

`s1_boot_ddr.h`仅新增已见control **1011008F→status8F**、**101103EF→status3EF**，仍boot-only、unknown写不ready。`bash _scratch/qemu_harness/verify_boot_chain.sh body-mask360` → **exit0**，构建及suite **6/6 PASS**、regression4/4、四项真实STR自测均PASS（最后一项明确clear/request mask360）。日志 `build-body-mask360.log` / `suite-body-mask360.log` / `remap-selftest-body-mask360.log` / `crc-body-mask360.log`。三个原镜像CRC仍 **5cc039aa / 7c059951 / 0667af65**，没有改任何镜像。

`bash _scratch/qemu_harness/probe_boot_chain.sh mask360-probe` 的无断点对照：CPU0仍最终fatal park6E2，但unknown首项已是 **7C3C0170读294118次**；不能因最终PC相同就称没有进展。直接抓首次PHY调用：

```bash
S1_LOADER_BREAKPOINTS=0x7b101648,0x7b102510 S1_LOADER_DUMPS=phy_status:0x7c3c0170:4,phy_ctrl:0x7c3c01cc:4 bash _scratch/qemu_harness/probe_boot_chain.sh phy-first-wait
```

`chain-phy-first-wait.log` / `bootlayout/run-phy-first-wait/snapshot.json`：CPU0 **7B101648**，**r0=7C3C,r1=170,r2=8,r3=8**，副核7B1001EC、mailbox07070707，0 UNDEF。unknown精确记录 **7C3C01CC写03011000**、**7C3C0170写2**；两寄存器当前仍读回0。故真正下一单元：显式boot-only原生PHY寄存器backing，并仅在该已见控制写后置相应完成位（第一阶段bit3等置，而非等清）。**尚未实现PHY新模型，L3尚未动态到达。**

后继静态证据（均须等动态到达再补）：第一阶段后+170写0；+1CC=03021000、+170写1后等bit2=1。helper105D4C地址为(bank<<16)+offset，实际读105D5C。+100 bit28是等清；不要把所有状态统一ready。另一个命令通路为 **+8360写pack(a<<16|b<<8|c)**，+8364 bit0等置、写1确认；Thumb以7C3C8000+364访问同物理地址，不能误写成7C3C0364。训练后还有独立低位结果检查，尚未穷尽。详细PC、helper与静态后继已单独保存在 `_scratch/qemu-rtos/nand/static-loader2-phy-findings.md`，接手时先读该文件与本节动态快照，不必重做前置实验。

已审阅actual machine完整差异 `_scratch/qemu-rtos/nand/s5-rtos-boot-model.diff`（`python3 _scratch/qemu-rtos/nand/audit_boot_patch.py`独占创建；含旧plumbing与本轮boot分支），确认改的是经patch复制的s5-rtos，未改Linux s1.c或仅installed源码。修改/新增Python共六项py_compile exit0。当前无未收集构建任务，子智能体均已结束且未起QEMU；所有临时内容仍_scratch，无Git元数据/无版本管理写入。

### 35.12 L3后继静态核验（尚非动态成功）

新增临时静态报告 `_scratch/qemu-rtos/nand/static-loader3-findings.md`、ARM/Thumb反汇编与两个脚本，输入L3 SHA256 **8f231a90a0e4d120b0ed6de4092bf1d2e8e70eb7916568588da2f82d03557fbf**，前后相同。报告含生成与只读核验命令。L3入口0→50、SP13000，90等mailbox08080800；20C→604A读program，参数70029CF4若1会绕过读取，必须动态检查；最后跳130004。已有SP804映射7F020000，L3后继21CE等7F020024 downcounter差>=2，2010/2058另等336/1688单位，时基单位未证。

现镜像0667af65的program页256..7487全部数据与原03_program一致，大小E20000=113块；但 **OOB/BBT尚不足以正确加载**。L3从块0尾部回扫首C9在page50，spare c9ff4000ff02ffff→扫描上界64、主BBT页128、备用页16320；起扫块始终由备用BBT字段>>6+1得到256（不是实际成功选中的那张），所以仅补主BBT可能零块加载却返回0。program每块需spare[2:4] **BE16逻辑索引0..112**，目标130000+index*20000，现均FFFF会被拒绝。未来只能另存新实验镜像，同时自洽C9上界/两张BBT/内容与program索引；例如上界146、BBT页128/192让起扫块4，只是软件实验布局假设，不能冒充真实S1 dump。不要覆盖三份已有镜像，标准不进此实验。详细寄存器/断点/反汇编行引用见静态报告。

### 35.13 boot-only PHY首阶段已动态通过，第二阶段已实际到达

接手先核对§35.11/12、交接末两条、static-loader2-phy-findings及run-phy-first-wait CPU0/真实写，与文件现状一致。当前会话goal未继承，已建同目标active goal；没有重复FIFO/SMP/remap/mask360实验。

新增 `_scratch/qemu_harness/s1_boot_phy.h`，经patch_qemu.py的LOCAL_MACHINE_FILES与actual s5-rtos include/state/init可复现接入，严格位于 `S1_NAND_BOOT=="1"` 分支。7C3C/3D/3E/3F各有独立64KiB寄存器backing，reset全0；0170的bit2/3不允许guest直接强置。首轮仅01CC=03011000且0170真实写2生成bit3（readbackA），写0清除；未知命令不完成。此为最小即时应答假设，不是物理PHY训练证明。

所有命令使用 `wsl.exe -d Ubuntu-24.04 -u root -- env WSL_UTF8=1 bash -lc 'cd /mnt/e/Project/S1 && ...'`，其内执行：

```bash
S1_LOADER_BREAKPOINTS=0x7b1016a0,0x7b102568 S1_LOADER_DUMPS=phy_status:0x7c3c0170:4,phy_ctrl:0x7c3c01cc:4 bash _scratch/qemu_harness/verify_boot_chain.sh phy-stage1
python3 _scratch/qemu-rtos/nand/summarize_phy.py phy-stage1
python3 _scratch/qemu-rtos/nand/audit_phy_patch.py
python3 -m py_compile _scratch/qemu_harness/patch_qemu.py _scratch/qemu_harness/s1_boot_remap_test.py _scratch/qemu-rtos/nand/summarize_phy.py
```

`verify ... phy-stage1`完整 **exit0**，suite **6/6**、regression **4/4**、五项真实STR自测PASS；boot-off明确无PHY映射，boot-on验证reset/unknown不ready、配置写本身不完成、write2完成、清状态、bank隔离及不能直接写完成位。三镜像CRC仍 **5cc039aa/7c059951/0667af65**，载荷及pages51+全部PASS。审阅新 `s5-rtos-phy-stage1.diff`111行、复制header逐字节一致，确认actual machine boot分支接入，未改Linux机型。

真实CPU0 **7B1016A0**，r0=7C3C/r1=170/r2=r3=4；mailbox07070707、副核7B1001EC、0UNDEF。PHY trace五次依次为01CC03011000、0170=2→A、0170=0→0、01CC03021000、0170=1→1；dump status01000000/control00100203。首阶段已动态通过，第二阶段bit2当前未完成。证据为chain-phy-stage1.log、bootlayout/run-phy-stage1/snapshot.json及qemu-stderr.log。下一轮仅补这个已实际写入的phase2，再完整构建+6/6；L3尚未动态到达。

### 35.14 PHY第二阶段通过；下一动态等待8C18

仅扩展已见01CC03021000且0170写1→readback5（bit2）。同一指定wrapper内：

```bash
S1_LOADER_BREAKPOINTS=0x7b101e24,0x7b102680 S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000 bash _scratch/qemu_harness/verify_boot_chain.sh phy-stage2
python3 _scratch/qemu-rtos/nand/record_boot_model.py phy-stage2
python3 _scratch/qemu-rtos/nand/summarize_phy.py phy-stage2
```

完整 **exit0**：suite **6/6**、regression **4/4**、六项STR自测PASS，phase2负例（错config/write1、config单独写不完成）与bank隔离均PASS。三镜像仍 **5cc039aa/7c059951/0667af65**、载荷及pages51+PASS。新增record_boot_model.py用独占目录model-phy-stage2保存当前本地/actual源码与111行机器diff、SHA256；所有复制模型与actual逐字节一致。

真实CPU0 **7B101E24**，r0=7C3C/r1=8C18/r2=r3=1，副核7B1001EC、邮箱07070707、0UNDEF。真实PHY写98次，0170write1→5后继续配置，最后+74写10、+94写0；当前8C18=0（dump phy_main CRC1918a4fa，phy_high CRCc71c0011）。静态下一7B101E90还等+160 mask3全部置位，须先核对真实触发关系，不预置ready或同时补未知。现阶段未到8360命令或L3。

### 35.15 8C18写触发实验通过；mode0三笔后继写与160等待已动态确认

先未改模型只探针：`S1_LOADER_BREAKPOINTS=0x7b101e28 S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000,ddrparam:0x7002bf68:0x7c bash _scratch/qemu_harness/probe_boot_chain.sh phy-8c18-return`，实际1E28返回 **r0=AAEEC**（helper超时），参数CRC659183bc首word=0，证实mode0，并非根据最终fatal PC猜测。

仅在实际+94写0事件、且同bank已有phase2完成/+74=10/01CC03021000时，生成8C18bit0；8C18设为device-owned，未知94写清状态，未补160。这是**写序列关联实验**，不能由静态顺序声称94比74或延迟请求具有物理因果。只读子agent独立核对98条写、ARM状态与wait helper，支持分开实验；mode1会跳过8C40三笔却也等160，故后续mode0假设不可泛化。

```bash
S1_LOADER_BREAKPOINTS=0x7b101e90,0x7b102680 S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000 bash _scratch/qemu_harness/verify_boot_chain.sh phy-8c18
python3 _scratch/qemu-rtos/nand/record_boot_model.py phy-8c18
python3 _scratch/qemu-rtos/nand/summarize_phy.py phy-8c18
```

均用§35.13指定wrapper。完整 **exit0**、suite **6/6**、regression **4/4**、七项STR自测PASS；CRC仍 **5cc039aa/7c059951/0667af65**，镜像/载荷未改。model-phy-8c18独占归档复制模型一致，py_compile四文件exit0。CPU0 **7B101E90**、r0=7C3C/r1=160/r2=r3=3，次核7B1001EC，mailbox07070707，0UNDEF。真实101条PHY写，新三笔确为+8240=00024A05、+8C40=80000000→0。8C18=1、160=0；main CRC1918a4fa/high CRCceeba28b。下一项只在同bank先前8C18已完成且实际8C40已写80000000再写0的沿上实验160mask3，保留未知不ready；L3尚未到达。

### 35.16 mode0 160写沿实验通过；四bank配置完成并到首条8360命令

仅8C18已完成且实际8C40从80000000写为0时置160bits0/1=3；160 device-owned，单独0写/置沿/未知值均不ready。这是mode0软件序列假设，不声称真实PHY契约。wrapper内：

```bash
S1_LOADER_BREAKPOINTS=0x7b1024a8,0x7b102680 S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000 bash _scratch/qemu_harness/verify_boot_chain.sh phy-160
python3 _scratch/qemu-rtos/nand/record_boot_model.py phy-160
python3 _scratch/qemu-rtos/nand/summarize_phy.py phy-160
```

完整 **exit0**、suite **6/6**、regression **4/4**、八项STR均PASS；CRC仍 **5cc039aa/7c059951/0667af65**，三镜像payload/旧pages51+未变。model-phy-160归档与actual一致。真实CPU0 **7B102680**、r0=7C3C/r1=8364/r2=r3=1、lr=7B1026DC，副核7B1001EC，邮箱07070707，0UNDEF。真实PHY写565条，已经依次配置bank7C3C/7C3D/7C3F/7C3E；没有走静态mode2的1024A8等待。bank7C3C当前160=3、0170=5、8360=FF00000D、8364=0，main CRC557cac45/high CRC8110db8c。最后一条真实写就是7C3C8360=FF00000D（qemu-stderr.log612）；尚无8364写。下一项仅支持这条实际命令生成8364bit0，检查实际1确认与下一PC；不得一次性完成全部静态命令。静态后继与子agent边界已保存static-loader2-next-phy-findings.md。

### 35.17 8360首命令模型验证与入口断点订正

新增仅8360=FF00000D生成8364bit0、8364写1仅W1C bit0的最小应答（静态helper10269C有确认写，物理语义仍是假设）。`S1_LOADER_BREAKPOINTS=0x7b102680,0x7b1026a8 S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000 bash _scratch/qemu_harness/verify_boot_chain.sh phy-8360`完整exit0，suite6/6、regression4/4、九项STR自测、三镜像CRC/载荷全部PASS。model-phy-8360保存模型/111行机器diff，与actual复制一致；py_compile四文件exit0。

**纠正本轮口头进展：7B1026A8是函数入口，不是8364成功后继。** 上述真实探针先停26A8（r0=7C3C,r1=7002BF68、lr=7B103550）；真实写只有564条、未发生8360/8364写，二者dump均0。所以此轮仅能声明软件自测通过，不能声明真实首命令已过。早先phy-160中的真实8360=FF00000D动态证据仍有效。后继须避开入口断点并读实际写日志。

只读 `S1_LOADER_BREAKPOINTS=0x7b1026a8 S1_LOADER_DUMPS=phy_table:0x7b108000:0x40 bash _scratch/qemu_harness/probe_boot_chain.sh phy-table-8360 4` 完整exit0，表dump CRC3e7b9f07，7B108018首字节序列C4 A4 C4 A4；当前参数+14=2（已捕获param首word0）。ARM26F0指向该表，2700将pack FF00C401。因此后续实验只额外准许这个**由表及静态路径推导、当时尚未实际写入**的精确值，不泛化命令集合；probe新断点2710/2780以验证真实两命令及确认。static-loader2-next-phy-findings.md已同步这项入口断点订正。

### 35.18 三条8360命令动态通过；下一条FF00E203超时（最新干净边界）

全部命令仍使用§35.13指定WSL Ubuntu-24.04/root/env WSL_UTF8=1/bash-lc wrapper。先精确扩展表推导的FF00C401并避开入口断点：

```bash
S1_LOADER_BREAKPOINTS=0x7b102710,0x7b102780 S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000 bash _scratch/qemu_harness/verify_boot_chain.sh phy-8360-next
```

完整exit0，suite6/6、regression4/4、九项STR及CRC/载荷PASS。真实停2710、r0=0，日志已实际写FF00000D/FF00C401及各自8364write1→0，故现在才可声明两命令真实通过（此前26A8仅函数入口）。再只扩展表推导FF002402，trace上限从每bank256增至1024，保留其余命令未知不自动完成：

```bash
S1_LOADER_BREAKPOINTS=0x7b102738,0x7b102780 S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000 bash _scratch/qemu_harness/verify_boot_chain.sh phy-8360-third
python3 _scratch/qemu-rtos/nand/record_boot_model.py phy-8360-third
python3 _scratch/qemu-rtos/nand/summarize_phy.py phy-8360-third
```

完整 **exit0**，suite **6/6**、regression **4/4**、九项STR全部PASS，三镜像仍 **5cc039aa/7c059951/0667af65**、所有载荷及旧pages51+核验PASS。model-phy-8360-third独占归档与actual复制一致、机器diff111行（boot-only接入未变化）。真实CPU0 **7B102738 r0=0**，mailbox07070707、副核7B1001EC，0UNDEF。570条PHY写；原始qemu-stderr.log612..617直接证实 **FF00000D→ack1、FF00C401→ack1、FF002402→ack1**，每次8364读回0。main CRC557cac45/high CRC50e28b4b。

不改模型再抓第四条返回：

```bash
S1_LOADER_BREAKPOINTS=0x7b10275c S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000,ddrparam:0x7002bf68:0x7c bash _scratch/qemu_harness/probe_boot_chain.sh phy-fourth-boundary 4
python3 _scratch/qemu-rtos/nand/summarize_phy.py phy-fourth-boundary
```

完整exit0；CPU0 **7B10275C r0=00030EED**、r8=C2/r9=7C3C。实际571条PHY写的最后新增 **7C3C8360=FF00E203**，8364=0；mainCRC557cac45/highCRC2d3f314f，paramCRC659183bc。这是helper102650超时后映射30EED返回，当前固件尚未处理这一错误；不能由最终fatal PC猜测。前三命令仍各有真实确认，副核WFI/mailbox07070707/0UNDEF。**下一项仅将已实际出现的FF00E203加入同样8364bit0写触发完成，再完整build+6/6和真实下一PC。** 静态后继2774..2788 pack参数+2C/+30至cmd0B、2798..27A8 cmd0C，须实际到达逐项补，不预置所有ready。L3尚未动态到达，metadata/镜像不动。当前没有半途模型编辑。

### 35.19 第四条FF00E203真实通过；cmd0B的实际值FF00250B（2026-12-01）

接手后核对§35.18、交接末尾、static-loader2-next-phy-findings.md、当前header和run-phy-fourth-boundary/snapshot.json，现场一致；未重跑旧实验。仅在8360精确白名单加入已实际观察的FF00E203，复用8364.bit0与写1 W1C。真实STR自测新增近邻未知值FF00E202/FF00E303不完成、guest写FFFFFFFF不能强置完成、写0/写2不确认、写1清零与bank隔离；没有预置cmd0B/cmd0C。与model-phy-8360-third的精确差异存changes-phy-8360-fourth.diff。

所有命令仍经WSL Ubuntu-24.04/root/env WSL_UTF8=1/bash-lc，工作目录/mnt/e/Project/S1。新label完整执行（可复现入口experiment_phy_fourth.sh，拒绝覆盖旧证据）：

```bash
S1_LOADER_BREAKPOINTS=0x7b10275c S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000,ddrparam:0x7002bf68:0x7c bash _scratch/qemu_harness/verify_boot_chain.sh phy-8360-fourth
python3 _scratch/qemu-rtos/nand/record_boot_model.py phy-8360-fourth
python3 _scratch/qemu-rtos/nand/summarize_phy.py phy-8360-fourth
```

完整 **exit0**，suite **6/6**、regression **4/4**、九项STR汇总全部PASS，载荷逐字节与pages51+不变核验PASS；三镜像CRC仍 **5cc039aa/7c059951/0667af65**。model-phy-8360-fourth源码与actual复制一致、机器diff111行。真实CPU0 **7B10275C r0=0/r1=8364/r2=r3=1/r8=C2/r9=7C3C**；572条PHY写、mailbox07070707、副核7B1001EC WFI、0UNDEF。原始run-phy-8360-fourth/qemu-stderr.log612..619逐对确认四条命令FF00000D/FF00C401/FF002402/FF00E203及其guest写8364=1/readback0，不能用去重summary代替确认次数。mainCRC557cac45/highCRC2d3f314f/paramCRC659183bc；high CRC与先前超时相同，因为成功后状态也已确认清零，真实返回与raw trace才是通过证据。

为取得实际第五条命令，将下一只读探针设在 **7B10278C**（2788调用helper之后），而非仍在调用前的2780；模型不变：

```bash
S1_LOADER_BREAKPOINTS=0x7b10278c S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000,ddrparam:0x7002bf68:0x7c bash _scratch/qemu_harness/probe_boot_chain.sh phy-fifth-boundary 4
python3 _scratch/qemu-rtos/nand/summarize_phy.py phy-fifth-boundary
```

probe_after_phy_fourth.sh先断言完整验证结果、四对真实command/ack和r0=0，再运行以上probe。整脚本 **exit0**。真实CPU0 **7B10278C r0=00030EED/r1=0/r2=r3=1/r8=C2/r9=7C3C**；573条PHY写，原始qemu-stderr.log620的实际新增 **7C3C8360=FF00250B**，8364=0、没有第五次ack；副核/mailbox/0UNDEF保持。mainCRC557cac45/highCRC0e1d4ca5/paramCRC659183bc。当前模型只准许前四条；下一唯一语义扩展为已实际出现的 **FF00250B** 同一bit0完成，再新label完整验证。cmd0C和后续DF/EF命令仍不得预置；L3 metadata继续延后、三镜像不改。

### 35.20 实际cmd0B=FF00250B通过；cmd0C实际FF00540C超时（2026-12-01）

仅把§35.19实际观察的FF00250B加入同一8360精确白名单，真实STR增补近邻未知值FF00250A/FF00240B负例与实际FF00250B→8364bit0→write1确认；未加入cmd0C。差异changes-phy-8360-cmd0b.diff已核对。指定WSL wrapper内执行新通用入口（拒绝覆盖证据，完整verify成功后才运行下一只读probe）：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd0b phy-8360-fourth 0x7b10278c ff00250b phy-cmd0c-boundary 0x7b1027ac
```

入口实际执行 `S1_LOADER_BREAKPOINTS=0x7b10278c S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000,ddrparam:0x7002bf68:0x7c bash _scratch/qemu_harness/verify_boot_chain.sh phy-8360-cmd0b`，然后record_boot_model.py和summarize_phy.py，再以bp27AC运行probe_boot_chain.sh phy-cmd0c-boundary 4。整脚本 **exit0**；suite **6/6**、regression **4/4**、九项真实STR汇总、载荷/pages51+及三镜像CRC **5cc039aa/7c059951/0667af65**全部PASS；归档model-phy-8360-cmd0b与actual复制一致、机器diff111行。

通过时真实CPU0 **7B10278C r0=0/r1=8364/r2=r3=1/r8=C2/r9=7C3C**，574条PHY写；raw qemu-stderr.log612..621已断言五对实际command/ack，新增620写FF00250B、621由guest写8364=1/readback0。mainCRC557cac45/highCRC0e1d4ca5/paramCRC659183bc。随后只读probe在 **7B1027AC r0=00030EED/r1=0/r2=r3=1**；第575条实际PHY写 **7C3C8360=FF00540C**（raw622），8364仍0、无第六ack；highCRC **b5b23ae4**，main/param不变。两次均mailbox07070707、副核7B1001EC WFI、0UNDEF。下一仅补实际 **FF00540C**，再新label完整验证与后继取证；DF/EF及其他ready不预置，L3 metadata与三镜像不动。

### 35.21 按用户要求原地建立本地Git（2026-12-01）

在cmd0B完整验证期间，用户追加要求“原地建个本地git仓库”。已在/mnt/e/Project/S1初始化main，首个基线提交 **5d0b4218fa07**（Record local S1 source and documentation baseline）；43文件、563623B，提交后status clean、无remote。基线包含已验证的五条8360命令版本与至§35.20的记录。采用.gitignore明确白名单：notes、tools、根交接文档，以及虽然现存_scratch但持续维护的模型/构建/回归/证据汇总源码；一次性探针、docfix、日志、NAND/固件镜像、dump、model/run归档、第三方副本、.dsh会话数据均未纳入。已用git check-ignore和index大小/后缀检查确认。未移动任何现有文件或改变测试路径。

命令仍经既定WSL wrapper执行 `python3 _scratch/init_local_git.py`。首次init成功后暂存因Windows挂载目录与WSL root所有权不同触发dubious ownership，已先读取.git/HEAD/config确认仅有空main仓库，再仅为 **/mnt/e/Project/S1** 添加WSL root的精确safe.directory项；没有设通配信任。提交使用一次性通用Local baseline身份，未使用用户姓名或改全局身份。后续模型变更可直接 `git diff -- _scratch/qemu_harness/s1_boot_phy.h _scratch/qemu_harness/s1_boot_remap_test.py`，新实验仍按独占label归档与完整验证。

### 35.22 实际cmd0C=FF00540C通过；DF000316成为下一真实边界（2026-12-01）

仅准许§35.20实测FF00540C，真实STR增加未知payload FF00550C及未知prefix FE00540C负例，已知精确值仍按bit0/W1C并核对bank隔离。Git diff --check通过，源码diff只新增这一值与对应自测。指定WSL wrapper内执行：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd0c phy-8360-cmd0b 0x7b1027ac ff00540c phy-cmd16-df-boundary 0x7b1027d4
```

实际包含bp27AC的 `verify_boot_chain.sh phy-8360-cmd0c`、record_boot_model.py、summarize_phy.py，以及不改模型的bp27D4 `probe_boot_chain.sh phy-cmd16-df-boundary 4`；三dump参数与§35.20相同。整轮 **exit0**，suite **6/6**、regression **4/4**、九项STR、三镜像CRC **5cc039aa/7c059951/0667af65**与载荷/pages51+全部PASS，model-phy-8360-cmd0c源码与actual复制一致、机器diff111行。

通过点CPU0 **7B1027AC r0=0/r1=8364/r2=r3=1/r8=C2/r9=7C3C**、576条PHY写，原始raw622=FF00540C、623=8364write1/readback0，脚本逐对核验六次确认。main/high/param CRC **557cac45/b5b23ae4/659183bc**。下一只读probe CPU0 **7B1027D4 r0=00030EED/r1=0/r2=r3=1/r5=7B108028**，实际新增raw624 **7C3C8360=DF000316**、8364=0，无第七ack；577条PHY写，highCRC **72a4ed5c**，main/param保持。两次mailbox07070707、副核7B1001EC WFI、0UNDEF。下一仅承认已实际出现DF000316，不把DF/EF前缀泛化成ready；当前六条均为FF前缀，EF路径尚未实际执行。L3 metadata继续延后，三镜像不动。

### 35.23 实际DF000316通过；下一FF00400D（2026-12-01）

仅新增实测DF000316，未知DF000216/DF000416/EF000316真实STR负例与精确值bit0/W1C、bank隔离均纳入自测。指定WSL wrapper内执行：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd16-df phy-8360-cmd0c 0x7b1027d4 df000316 phy-cmd0d40-boundary 0x7b102828
```

整轮 **exit0**，新label完整verify的suite **6/6**、regression **4/4**、九项STR、载荷/pages51+及三镜像CRC **5cc039aa/7c059951/0667af65**全PASS，model-phy-8360-cmd16-df与actual复制一致、机器diff111行。CPU0 **7B1027D4 r0=0/r1=8364/r2=r3=1/r5=7B108028/r8=C2/r9=7C3C**，578条PHY写，raw624 DF000316→625 guest8364write1/readback0；七对实际command/ack全部断言。main/high/param CRC **557cac45/72a4ed5c/659183bc**。

模型不变的phy-cmd0d40-boundary probe在 **7B102828 r0=00030EED/r1=0/r2=r3=1**，第579条实际写raw626 **7C3C8360=FF00400D**、8364=0、无第八ack；highCRC **ed8a660f**，main/param不变。两次mailbox07070707、副核1EC WFI、0UNDEF。实际走到2828且无EF写，符合已抓mode0/+0C=0的静态分支；不能由此给EF任何ready。下一仅补FF00400D后完整验证，随后以2900返回点观察重复配置后的实际命令；L3 metadata及三镜像不动。

### 35.24 FF00400D首轮5/6；定位并修正NAND合成自测的多核隔离（2026-12-01）

仅新增实测FF00400D与近邻未知值FF00410D/FE00400D负例后，指定WSL wrapper运行 `bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd0d40 phy-8360-cmd16-df 0x7b102828 ff00400d phy-cmd0e-boundary 0x7b102900`。该轮整体 **exit1**，build完成；suite仅 **5/6**，regression仍4/4。失败为nand-machines的s5-rtos：data首8B=3233343536373839、spare=2a2b2c2d2e2f3031，而s1-linux通过。因此本轮没有执行remap/PHY STR、CRC或真实chain/probe，不能宣称FF00400D动态通过。失败suite原样保留，forensics/20261201_142018_nand-machines与failure-phy-8360-cmd0d40另存了原始machines日志/1MiB测试镜像/改前自测/qarm/当前header。

原始s5日志19/26/29三次READ ID，发生于同一个合成自测进程。代码证据：QemuArm(smp=1)省略-smp；upstream s5-rtos.c:31/1444固定min=max=default=4核；s1nand_machines.py只初始化CPU0，其余核未停车。这符合旁核走入合成stub争用FIFO的解释；未取得原失败进程的每核PC，不把它写成已动态证明的路径。单独diagnose_nand_smp.py的第一次无NAND环境拓扑尝试在QEMU启动期退出，没有得到QMP结果；该失败保留，不当作拓扑证据，也未覆盖重跑。

只修改 **s1nand_machines.py合成自测**：先完整枚举GDB线程并QMP查询实际CPU数，保留s5四核机器，把额外测试CPU初始化到本stub末尾现成ARM原生循环；CPU0原NAND指令序列、ID/status/error/data/spare断言不变。新增实际核数1/4、仅一次READ ID、全部核最终PC为park的强断言，并支持S1_NAND_MACHINES_OUT独占输出。没有改qarm、s5机器核数、NAND/PHY模型，也没有改真实固件链的CPU/mailbox/PC启动路径。record_boot_model.py此后同时归档该自测源码。

```bash
python3 -m py_compile _scratch/qemu_harness/s1nand_machines.py _scratch/qemu-rtos/nand/record_boot_model.py
python3 _scratch/check_nand_cpu_isolation.py
```

以上经既定WSL wrapper执行，exit0；**3/3**独占目录unit-cpu-isolation-1/2/3均s1-linux cpus1、s5-rtos cpus4、read_ids1、parkedTrue，原数据0001020304050607与spareC9A55A3C11223344正确。Git diff --check通过。下一必须新label完整build+suite6/6+STR+CRC+chain，不以三次focused PASS替代。

### 35.25 FF00400D恢复轮完整通过；重复配置后实际FF00060E超时（2026-12-01）

保留首轮失败、不覆盖任何label，指定WSL wrapper执行：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd0d40-r2 phy-8360-cmd16-df 0x7b102828 ff00400d phy-cmd0e-boundary-r2 0x7b102900
python3 _scratch/inspect_phy_records.py phy-8360-cmd0d40-r2 phy-cmd0e-boundary-r2
```

整轮 **exit0**；完整build、suite **6/6**、regression **4/4**、九项STR、三镜像CRC **5cc039aa/7c059951/0667af65**与载荷/pages51+全部PASS。套件内nand-machines强化断言也PASS：s1核1/s5核4、各read_ids1、parkedTrue、原data/spare正确。model-phy-8360-cmd0d40-r2保存源码与新自测，actual复制一致、机器diff111行。Git diff --check通过。

真实CPU0 **7B102828 r0=0/r1=8364/r2=r3=1/r5=7B108028/r8=C2/r9=7C3C**，580条PHY写；raw626 FF00400D→627 guest8364write1/readback0，八对实际command/ack逐对断言。main/high/param CRC **557cac45/ed8a660f/659183bc**。模型不变的phy-cmd0e-boundary-r2实际到达重复配置之后的 **7B102900 r0=00030EED/r1=0/r2=r3=1**，591条写；raw638新增 **7C3C8360=FF00060E**，8364=0、没有该命令ack；highCRC **62c6f5d2**，main/param不变。两次mailbox07070707、副核1EC WFI、0UNDEF。下一只加入实测FF00060E并完整新label验证，再看2920返回点；EF/后续未知命令仍不ready，L3 metadata及三镜像不动。

### 35.26 FF00060E完整通过；下一实测FF00000F（2026-12-01）

只补实测FF00060E，负例FF00070E/FE00060E、实际STR bit0/W1C和bank隔离纳入自测。既定WSL wrapper内执行：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd0e phy-8360-cmd0d40-r2 0x7b102900 ff00060e phy-cmd0f-boundary 0x7b102920
python3 _scratch/inspect_phy_records.py phy-8360-cmd0e phy-cmd0f-boundary
```

整体 **exit0**，build+suite **6/6**、regression **4/4**、九项STR、三CRC **5cc039aa/7c059951/0667af65**、载荷/pages51+及强化nand-machines全部PASS。model-phy-8360-cmd0e与actual复制一致、机器diff111行；Git diff --check通过。当前九个不同8360精确值已在真实链出现；由于重复配置，成功点此前共 **14对实际command/ack**，脚本均逐对断言，不把14当成14种命令。

CPU0 **7B102900 r0=0/r1=8364/r2=r3=1/r5=7B108028/r8=C2/r9=7C3C**，592条PHY写；raw638 FF00060E→639 guest8364write1/readback0。main/high/param CRC **557cac45/62c6f5d2/659183bc**。模型不变的phy-cmd0f-boundary停 **7B102920 r0=00030EED/r1=0/r2=r3=1**、593条PHY写；raw640新增 **7C3C8360=FF00000F**，8364=0、没有该条ack；highCRC **aab48953**，main/param不变。两次mailbox07070707、副核1EC WFI、0UNDEF。下一只补已实际出现FF00000F，再新label完整验证并在2940返回处抓后继；L3及metadata继续延后，三镜像不动。

### 35.27 FF00000F完整通过；下一实际FF000014（最新干净边界，2026-12-01）

仅增实测FF00000F，保留未知payload FF00010F/未知prefix FE00000F负例及实际STR/W1C/bank隔离。既定WSL wrapper内完整执行：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd0f phy-8360-cmd0e 0x7b102920 ff00000f phy-cmd14-boundary 0x7b102940
python3 _scratch/inspect_phy_records.py phy-8360-cmd0f phy-cmd14-boundary
```

整体 **exit0**，build+suite **6/6**、regression **4/4**、九项STR汇总、三镜像CRC **5cc039aa/7c059951/0667af65**、全部载荷/pages51+、强化nand-machines核数/单READID/全park检查全部PASS。model-phy-8360-cmd0f与actual复制一致，机器diff111行；Git diff --check通过。十个不同精确8360值已实测：**FF00000D、FF00C401、FF002402、FF00E203、FF00250B、FF00540C、DF000316、FF00400D、FF00060E、FF00000F**；成功点共 **15对**实际命令/guest8364确认（含五条重复），没有把命令号或prefix泛化为ready。

成功CPU0 **7B102920 r0=0/r1=8364/r2=r3=1/r5=7B108028/r8=C2/r9=7C3C**，594条PHY写，raw640 **FF00000F**→641 guest8364write1/readback0。main/high/param CRC **557cac45/aab48953/659183bc**。随后模型不变的phy-cmd14-boundary实际 **7B102940 r0=00030EED/r1=0/r2=r3=1/r5=7B108028**，595条PHY写，raw642新增 **7C3C8360=FF000014**，8364=0、没有该条ack；main/high/param CRC **557cac45/51b8aa06/659183bc**。两次mailbox07070707、副核7B1001EC WFI、0UNDEF。

当前header只有上述十值，**尚未加入FF000014**。下一唯一语义修改：精确FF000014→同一8364.bit0完成/guest写1确认，并加近邻未知值负例；用新label完整build+6/6+4/4+STR+CRC，再用2960返回处抓实际后继。可调用advance_observed_phy.sh phy-8360-cmd14 phy-8360-cmd0f 0x7b102940 ff000014 phy-cmd20-boundary 0x7b102960，必须先改精确值/自测，且旧label不覆盖。FF00AA20/FF00AA28及其他后继仍仅静态线索，不得提前ready。L3/metadata未动态到达，三镜像不改。

本地Git仍main，baseline **5d0b4218fa07**，后续已验证源码/记录保留为可审阅的未提交diff；没有新增remote或提交临时产物。§35.24首轮失败和§35.25恢复必须保留区分。收尾只读审计入口为_scratch/qemu_harness/check_phy_checkpoint.py，检查源码/归档/actual、完整测试、下一命令未建模、Git改动范围及QEMU进程，并将结果另存checkpoint-phy-8360-cmd0f.json。

收尾审计已实际执行 `python3 _scratch/qemu_harness/check_phy_checkpoint.py`，**exit0**；checkpoint-phy-8360-cmd0f.json确认源码/归档/actual一致、suite6/6/regression4/4/STR9/CRC3、十精确值、下一FF000014未建模、Git main/baseline5d0b4218fa07/43跟踪文件且仅七处预期未提交修改、无remote、**QEMU进程0**。全部8个root后台任务已完成并收集（其中首轮FF00400D明确exit1，恢复轮exit0），没有半途模型写入。这里的“干净边界”指可恢复且无运行任务，**不表示Git工作区无diff**。

### 35.28 FF000014完整通过；下一动态命令FF00AA20（2026-12-01）

继续时现场header和STR自测已经有仅FF000014的精确扩展，尚无该label的验证产物；先相对model-phy-8360-cmd0f核对，语义差异只有这一值，负例FF000114/FE000014、bit0/W1C与bank隔离俱在，未重复写入。preflight_cmd14.py确认无QEMU进程、Git diff --check通过。现有自动续跑goal为paused，resume工具明确要求用户从界面恢复，因此未重新创建goal；本次按用户“继续”直接执行授权工作。

所有运行仍使用既定WSL Ubuntu-24.04/root/env WSL_UTF8=1/bash-lc wrapper，工作目录/mnt/e/Project/S1；执行：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd14 phy-8360-cmd0f 0x7b102940 ff000014 phy-cmd20-boundary 0x7b102960
python3 _scratch/inspect_phy_records.py phy-8360-cmd14 phy-cmd20-boundary
python3 _scratch/audit_observed_phy_stage.py phy-8360-cmd14 phy-cmd20-boundary 0x7b102940 0x7b102960 ff000014 11
```

整轮与独立审计均 **exit0**；build、suite **6/6**、regression **4/4**、九项真实STR汇总、强化nand-machines单READID/实际1及4核/全park、全部载荷/pages51+和三镜像CRC **5cc039aa/7c059951/0667af65**全PASS。model-phy-8360-cmd14归档与维护源码/actual复制一致，机器diff111行。checkpoint-phy-8360-cmd14.json独占保存审计：十一种已观察精确值、Git仍43个跟踪文件/原七处未提交修改/无remote、无临时产物纳入、QEMU进程0。

成功CPU0 **7B102940 r0=0/r1=8364/r2=r3=1/r5=7B108028/r8=C2/r9=7C3C**，596条PHY写；raw642 **8360=FF000014**→643 guest8364write1/readback0。共 **16对**实际命令与确认（十一种值、五条重复），main/high/param CRC **557cac45/51b8aa06/659183bc**。随后不改模型的phy-cmd20-boundary在 **7B102960 r0=00030EED/r1=0/r2=r3=1/r5=7B108028**，597条写；raw644新增 **7C3C8360=FF00AA20**，8364=0，无第17次确认，highCRC **059c6587**，main/param保持。两次mailbox07070707、副核7B1001EC WFI、0UNDEF。

下一仅承认已实际出现的 **FF00AA20**，仍用同一device-owned bit0和guest写1确认，再新label完整验证；后继返回候选2980对应FF00AA28，但后者仍只作静态线索、尚不预置。L3 metadata未动态到达，三镜像不变。

### 35.29 FF00AA20完整通过；下一实测FF00AA28（2026-12-01）

只新增§35.28实际写出的FF00AA20，不泛化AA payload或FF prefix；真实STR新增FF00AB20/FE00AA20负例及精确命令bit0/W1C/bank隔离。既定WSL wrapper内执行：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd20 phy-8360-cmd14 0x7b102960 ff00aa20 phy-cmd28-boundary 0x7b102980
python3 _scratch/inspect_phy_records.py phy-8360-cmd20 phy-cmd28-boundary
python3 _scratch/audit_observed_phy_stage.py phy-8360-cmd20 phy-cmd28-boundary 0x7b102960 0x7b102980 ff00aa20 12
```

完整轮及独立审计均 **exit0**；build、suite **6/6**、regression **4/4**、九项STR、强化nand-machines实际核数/单READID/全park、载荷/pages51+与三镜像CRC **5cc039aa/7c059951/0667af65**全部PASS。model-phy-8360-cmd20和维护/actual源码一致，机器diff111行。checkpoint-phy-8360-cmd20.json确认十二种精确值、原七处diff/43跟踪文件/无remote与QEMU进程0。

成功CPU0 **7B102960 r0=0/r1=8364/r2=r3=1/r5=7B108028/r8=C2/r9=7C3C**，598条PHY写；raw644 **FF00AA20**→645 guest8364write1/readback0，共 **17对**实际command/ack（十二种加五重复）。main/high/param CRC **557cac45/059c6587/659183bc**。未改模型的phy-cmd28-boundary实际停 **7B102980 r0=00030EED/r1=0/r2=r3=1/r5=7B108028**，599条写；raw646实际新增 **7C3C8360=FF00AA28**，8364=0、无该条ack，highCRC **ab0d2efb**，main/param不变。两次mailbox07070707、副核1EC WFI、0UNDEF。

下一只准许现已动态出现的FF00AA28，再新label完整验证；29A4是后继DF表值命令的helper返回候选，仍先实际取证再决定。L3、metadata与三份既有镜像不动。

### 35.30 FF00AA28完整通过；尾部重复DF000316也已真实确认（2026-12-01）

仅加实测FF00AA28，STR负例FF00AB28/FE00AA28、精确值bit0/W1C和bank隔离继续保留。既定WSL wrapper运行：

```bash
bash _scratch/qemu_harness/advance_observed_phy.sh phy-8360-cmd28 phy-8360-cmd20 0x7b102980 ff00aa28 phy-cmd16-tail-boundary 0x7b1029a4
python3 _scratch/inspect_phy_records.py phy-8360-cmd28 phy-cmd16-tail-boundary
python3 _scratch/audit_observed_phy_stage.py phy-8360-cmd28 phy-cmd16-tail-boundary 0x7b102980 0x7b1029a4 ff00aa28 13 --probe-success --probe-last-command df000316
```

完整轮与独立audit均 **exit0**；build、suite **6/6**、regression **4/4**、九项STR、强化NAND合成自测、全部载荷/pages51+、三CRC **5cc039aa/7c059951/0667af65**全PASS，model-phy-8360-cmd28/维护/actual复制一致，机器diff111行。checkpoint-phy-8360-cmd28.json确认十三种精确值、原七文件diff/43跟踪文件/无remote/QEMU进程0；本次audit显式要求probe成功与尾值DF000316，不把成功探针误断言为未知命令超时。

成功CPU0 **7B102980 r0=0/r1=8364/r2=r3=1/r5=7B108028/r8=C2/r9=7C3C**，600条PHY写；raw646 **FF00AA28**→647 guest8364write1/readback0，共18对确认。main/high/param CRC **557cac45/ab0d2efb/659183bc**。模型不变的phy-cmd16-tail-boundary实际在 **7B1029A4 r0=0/r1=8364/r2=r3=1**；尾部并无新值，而是raw648 **DF000316**→649 guest8364write1/readback0，602条写、19对真实确认（十三种加六重复），highCRC **72a4ed5c**，main/param保持。两次mailbox07070707、副核1EC WFI、0UNDEF。

因此下一步**不增加任何命令值**，只读探测完整26A8函数返回3550及后续多bank/训练等待。只有29A4局部返回零不能直接宣称整个函数、L2或L3完成。独立静态review核对cmd20精确diff和真实STR测试未发现实质问题；临时audit/preflight已由git check-ignore证实忽略。L3 metadata与三镜像不变。

### 35.31 不改模型：完整命令函数/四bank确认与首个训练CC等待（2026-12-01）

保持model-phy-8360-cmd28不变，用新label只读probe。既定WSL wrapper内，先检查run目录和chain日志不存在，再运行 `S1_LOADER_BREAKPOINTS=0x7b103550 S1_LOADER_DUMPS=phy_main:0x7c3c0000:0x1000,phy_high:0x7c3c8000:0x1000,ddrparam:0x7002bf68:0x7c bash _scratch/qemu_harness/probe_boot_chain.sh phy-sequence-return 4`；随后bp改为 `0x7b104140,0x7b104110,0x7b103878`，label=phy-training-cc-boundary，同时dump四bank各自main/high的0x1000和ddrparam。两轮probe和 `python3 _scratch/audit_phy_training_boundary.py`均 **exit0**；审计独占保存boundary-phy-training-cc.json，维护/归档/actual源码一致，QEMU进程0、Git diff --check通过。

phy-sequence-return真实CPU0 **7B103550 r0=0/r1=8364/r2=r3=1**，602条PHY写，main/high/param CRC **557cac45/72a4ed5c/659183bc**。这才是26A8完整函数返回成功，而非局部helper成功。继续后实际命令bank顺序 **7C3C→7C3D→7C3F→7C3E**，每bank同样19条命令及19次guest8364=1/readback0；四bank共 **76对真实确认**，无未确认命令。

训练探针真实CPU0 **7B104140 r0=000AAEEC/r1=0/r2=r3=10000000/r4=7002BF68/r5=7B108078/r7=10010000/r8=7C3C/r9=54**，723条PHY写。这里是mode0路径413C等待 **bank+00CC.bit28=1** 后返回；dump的CC=0，并非8364超时。原始raw764..767依次四bank **8080=01000000**；raw768 **7C3C8084=02020202**，769 **0104=0**，770 **0100=10010000**，此前没有CC写。main/high/param CRC **ded3813f/6dcf0ed4/659183bc**；其他三bank mainCRC557cac45/highCRC892824ac。两轮均mailbox07070707、副核1EC WFI、0UNDEF，未改guest/PC/mailbox/镜像。

下一唯一语义扩展候选是上述**实际模式0配置下，精确0100=10010000触发CC.bit28**，仍只是写触发软件假设，不能当作物理训练时序证明。只保护这一device-owned完成位并做未知命令/缺配置/guest强置/bank隔离自测，不能顺带预置8C30、A4或后续训练ready；完成后必须新label完整build+6/6+4/4+STR+CRC和4140实际r0=0，再不改模型probe4190。L3及metadata仍未动态到达。

### 35.32 mode0 CC训练完成验证已落地；A4握手真实超时（2026-12-01）

接续审计 `checkpoint-phy-training-cc.json`，补记已经完成但先前未写入本笔记的训练轮。`phy-training-cc` 的build、suite **6/6**、regression **4/4**、九项STR、载荷/pages51+、三CRC **5cc039aa/7c059951/0667af65**均PASS；维护源码、model-phy-training-cc归档及actual一致。本轮仅对实际mode0配置8080=01000000、8084=02020202、0104=0下的精确0100=10010000产生device-owned CC.bit28；缺配置、未知值、guest强置与bank隔离均有STR负例，未知start清旧完成位。

成功现场CPU0 **7B104140 r0=0/r1=r2=r3=10000000/r4=7002BF68/r7=10010000/r8=7C3C/r9=54**，723条PHY写、CC=10000000。main/high/param CRC **98b0e52b/6dcf0ed4/659183bc**。模型不变的 `phy-training-a4-boundary` 实测CPU0 **7B104190 r0=000AAEEC/r1=r2=1/r3=0**，725条写；raw771 **7C3C8C14=1**，raw772 **7C3C00A4=1/readback1**，随后418C等待A4.bit0清零超时，CC仍10000000。main/high/param CRC **1decdf5a/fc728631/659183bc**。两个现场均四bank各19对、共76对8360/guest8364确认，mailbox07070707、副核1EC WFI、0UNDEF。审计保留原七文件diff、43跟踪文件、baseline5d0b4218fa07、QEMU进程0。

后续最小假设应是上述原mode0配置与CC完成、同bank8C14=1下，精确A4=1写入同步自清零；这只证明软件响应契约，不证明真实PHY训练时序。静态419C后会改0104=54、0148=00100000、CC写1，第二次A4等待返回42A0；这些只能作为新探针位置，必须在动态取证后决定是否扩展配置。L3/完整程序装载尚未完成。

### 35.33 首A4自清零完整验证；真实后继是可选校准失败（2026-12-01）

`advance_observed_phy.sh phy-training-a4 phy-training-cc 0x7b104190 df000316 phy-training-a4-second-boundary 0x7b1042a0` 已完整exit0：build、suite **6/6**、regression **4/4**、九项真实ARM STR、载荷/pages51+和三CRC **5cc039aa/7c059951/0667af65**全PASS；model-phy-training-a4维护/actual一致，机器diff111行。仅新增精确A4=1在同bank8C14=1、CC.bit28=1、100=10010000、8080=01000000、8084=02020202、104=0时同步自清；缺配置/enable=2/A4=3/selector改变/配置不触发/重复请求/bank隔离/无后继ready均有负例。独立只读review未发现该首握手的实质缺陷。

真实成功CPU0 **7B104190 r0=0/r1=0/r2=1/r3=0/r8=7C3C/r9=54**，725条PHY写，raw772 A4=1/readback0；main/high/param CRC **98b0e52b/fc728631/659183bc**。但名为 `phy-training-a4-second-boundary` 的后继probe**未命中42A0**，实际在Thumb **7B1006E2** 报错自环，r0=1只是报错例程设置的常量，不能当原始校准错误码；749写，CRC **931fc0d9/5711f175/b862f195**。不得按label名声称第二A4已执行或selector54已动态验证。

动态写序列在首A4后为8C14=0、104=54、148=00100000、CC=1/readback10000001、12C=8、128=203、12C=108、124=AC00F003。参数+38=1令4240调用3DCC；后面直接出现8300/896C清理，无第二A4或144采样写。保持模型不变，以新label `phy-calibration-128-boundary` 断在 **7B103E28 r0=203/LR=7B104244**，证明3E24实读128=00000203；再用 `phy-calibration-zero-return` 断在 **7B104244 r0=00061C9F**。前者main/high/param CRC **931fc0d9/6dcf0ed4/659183bc**，后者相同；两者errinfo CRC190a55ad。

因此新边界是128高字节P=0，3DCC的floor(2P/10)=0在扫描前返回61C9F，3BA8尚未调用。独立审计 `_scratch/audit_a4_stage.py` exit0，独占保存 `checkpoint-phy-training-a4.json` 与 `a4-contract-phy-training-a4.json`，核对四个现场各76对确认、单次A4/readback0、所有核/mailbox、无UNDEF、源码归档/actual与Git七文件/43跟踪文件、进程0。后继probe脚本exit0本身不代表校准成功。

静态代码只约束3DCC的P至少5、3BA8的P至少6，不能给出真实period/窗口。若用P=64、窗口[48,80]继续验证扫描，必须标为独立启用的synthetic fixture，不能称真机参数；仅补非零P也不充分，还需按CC=111/221/4及扫描位置生成148采样。第二A4、100.bit28清零、8C30及L3 metadata均未动态完成，三份既有镜像不改。

### 35.34 显式synthetic校准完整通过；第二A4首次实际到达（2026-12-01）

新增 **仅精确环境变量 `S1_BOOT_PHY_CAL_FIXTURE=1` 启用** 的每bank独立校准fixture。P=64与扫描index[48,80]均为人为合成软件参数，非物理实测；在原训练完成、104=54、A4=0、8C14=0等同bank配置下，精确148=00100000产生device-owned128高字节P；CC=111/221/4请求才按128/124方向与幅度生成148.bits25:20采样，配置写不重采样，未知请求/新训练使旧值失效。默认仍1024条/bank trace，启用时8192用于完整校准审计；第二A4、100bit28及8C30行为本轮未扩展。

独立临时wrapper `_scratch/advance_cal_fixture.sh` 完整 **exit0**：build、suite **6/6**、regression **4/4**、**十项真实ARM STR**（默认原九项，启用多一项）、载荷/pages51+、三镜像CRC **5cc039aa/7c059951/0667af65**均PASS。未知值、device-owned、窗口边界/窗外、三类CC采样、bank3D独立签名、重启/重配失效均验证；默认关闭专项 `cal-fixture-default-off.json` 确认首A4仍可自清，但128=203、148=00100000保持backing，不产生合成P或采样。维护/model-phy-cal-fixture/actual一致，机器diff111，Git仍原七文件diff/43tracked。

启用fixture实际CPU0 **7B104258 r0=0**，1760条PHY写，97条CC采样请求，证明3DCC与3BA8两个扫描均已执行并返回成功。最终 **128=40000010、124=A400F010、CC=10000004、148=0**；末次请求在index81窗外采样0，随后只写中心phase，不能为了末值7引入配置触发采样。main/high/param CRC **c09ed1e2/6dcf0ed4/7f0a41dd**。

模型不变probe `phy-second-a4-fixture-boundary` 这次**实际命中7B1042A0**，r0=AAEEC/r1=r2=1/r3=0，1762写；第二次8C14=1、A4=1/readback1仍超时。128/124/CC/148保持上列校准值，main/high/param CRC **45c2eb93/fc728631/7f0a41dd**。两run四bank各19对共76确认、mailbox07070707、副核1EC WFI、0UNDEF。`audit_calibration_fixture.py` exit0，独占保存checkpoint-phy-cal-fixture.json和calibration-contract-phy-cal-fixture.json，QEMU进程0。

下一仅在明确fixture profile中，对上述**已实际观察的第二A4配置**增加精确写1自清；默认profile仍保守。随后不改模型probe42E0，静态只知42C8重新写100=10010000、42DC等待100.bit28清零，不应提前把该值清零或声明L2/L3完成。

### 35.35 fixture第二A4完整过关；下一实测100.bit28清零等待（2026-12-01）

仅扩展已观察的第二A4：精确write1在原8080/8084/100配置、8C14=1外，还要求显式fixture enabled+armed、104=54、CC=10000004、128=40000010、124=A400F010及148采样字段0才同步自清。首A4仍原104=0路径；默认profile不放行第二A4。新增未知A4=3、相邻phase、unknownCC失效和bank隔离STR，未扩展100.bit28或8C30。独立只读review未发现实质缺陷；exact tuple之窄度为本fixture的有意边界。

执行 `_scratch/advance_fixture_handshake.sh phy-second-a4-fixture phy-cal-fixture 0x7b1042a0 phy-100-clear-fixture-boundary 0x7b1042e0` 完整 **exit0**：build、suite **6/6**、regression **4/4**、STR **10**、载荷/pages51+与三CRC **5cc039aa/7c059951/0667af65**均PASS。维护/model-phy-second-a4-fixture/actual一致，机器diff111。真实CPU0 **7B1042A0 r0=0**，1762写、97采样，前后两次A4=1均readback0；12840000010/124A400F010/CC10000004/148=0。main/high/param CRC **c09ed1e2/fc728631/7f0a41dd**。

随后模型不变probe实际 **7B1042E0 r0=000AAEEC/r1=r2=10000000/r3=0/r8=7C3C/r9=54**，1764写。第二A4后8C14=0，然后42C8真实再写 **100=10010000/readback10010000**；42DC要求该寄存器bit28清零而超时。此处是100自身bit28，不是CC.bit28；新start按既有规则使CC=00000004、128=00000010、148=0，124仍A400F010。main/high/param CRC **3e284080/6dcf0ed4/7f0a41dd**。两run仍76对命令确认、mailbox07070707、副核1EC WFI、0UNDEF。

`audit_second_a4_fixture.py` exit0，独占保存second-a4-contract-phy-second-a4-fixture.json；通用checkpoint-phy-second-a4-fixture.json已核对source/archive/actual、完整验证、Git七文件/43tracked及QEMU0。另用真实STR独立运行 `check_second_a4_default.py` exit0：精确S1_BOOT_PHY_CAL_FIXTURE=0时即使手写相同128/124/CC/148 backing tuple，第二A4仍1，而首A4仍能自清；second-a4-default-off.json保留证据。

下一语义仅可依据本次42C8实际写、42DC等待来构造100.bit28自清假设，仍限fixture profile且须区分初始0100训练与校准后重启；未知start、未校准/缺配置、bank隔离和重启失效必须保留。后继43xx的CC/8C30只作静态候选，不能提前ready。L2整体、L3与完整程序装载尚未完成，最终仍是NAND永久底座+SD卡插件目标；直接预载program的既有suite L3不能充当复位起链完成。

### 35.36 校准后一次性100.bit28自清完整通过；实测下一轮446C等待（2026-12-01）

依据§35.35的42C8/42DC实际写/等待，仅fixture profile新增bank-local `cal_restart_armed`：任意A4请求先清旧token，只有成功的精确校准后第二A4才置位；随后8C14=0、原mode0配置与完整tuple仍一致时，下一精确100=10010000才同步清bit28、读回00010000。该100写完成后沿既有逻辑清CC.bit28，invalidate同时清P/sample/token。未知100、unknownCC/148或新A4都不能重复借用授权；初始selector0训练仍不清100.bit28。新增unknown10010001消费token、无token精确写不清、另一bank不能借用、有效仅一次、再写不清及旧数据失效真实STR。独立只读review未发现实质问题，未把后继100等待一并泛化。

`advance_fixture_handshake.sh phy-100-clear-fixture phy-second-a4-fixture 0x7b1042e0 phy-third-100-fixture-boundary 0x7b10446c` 完整 **exit0**，build、suite **6/6**、regression **4/4**、STR **10**、payload/pages51+、三镜像CRC **5cc039aa/7c059951/0667af65**全PASS。维护/model-phy-100-clear-fixture/actual一致，machine diff111。成功实际CPU0 **7B1042E0 r0=0**，1764写、97采样、两A4完成；100两次写入的readback依次10010000、**00010000**，CC4/12810/124A400F010/1480。main/high/param CRC **43999a5e/6dcf0ed4/7f0a41dd**。

模型不变probe真实 **7B10446C r0=000AAEEC/r1=r2=10000000/r3=0**，1773写、97采样、**三个A4均readback0**。42C8自清后，真实又写104=0和100=10010000，再经CC等待/第三A4；随后104=54、148=00100000/readback0、CC=1/readback10000001，4454再次写100=10010000仍读回10010000；4468等待bit28清零。此为新一轮setup，不能复用42C8已消费的校准后token。终态10010010000/CC1/12810/124A400F010/1480/8C14=0，main/high/param CRC **514c0d8c/6dcf0ed4/7f0a41dd**。两run仍四bank76对确认、mailbox07070707、副核1EC WFI、0UNDEF。

`audit_100_clear_fixture.py` exit0，独占restart-contract-phy-100-clear-fixture.json；通用checkpoint-phy-100-clear-fixture.json确认完整套件/源码归档actual/Git七文件43tracked/QEMU0。独立 `check_100_clear_default.py` 真实STR exit0，100-clear-default-off.json确认env0时即使手写同校准tuple、清A4并释放8C14，100仍10010000；首A4仍正常。默认关闭不会借用fixture语义。

下一仅根据本次第三A4后的新148/CC1/100写序列研究446C响应，保留阶段区分；8C30、L2总返回、L3和完整program均未动态完成。用户要求继续推进并核对到自定义固件/GUI的距离，显示后端与真实S1出帧证据正在并行只读核验；不能给工期/百分比或拿Linux测试界面代替固件GUI。

### 35.37 STR真实单步等价验证与第三轮写前现场（2026-12-01）

隔离自测的每次ARM STR原用QMP cont/sleep2/pause，已先用忽略目录实验逐次执行真实RSP单步，要求T05/S05正常停止且PC10004，绝不是GDB debug write冒充MMIO。默认off131次真实STR约16.025秒、fixture246次约32.612秒，全原断言通过；再采用到正式mmio_write并独立跑两个完整profile，native-str-step-verification.json记录off原九类16.439秒/on十类30.286秒，均PASS。此计时对应新增第三轮负例之前的自测版本；后续十类STR仍逐指令检查stop/PC。**自然SMP loader仍保留>=2秒不间断调度，未改短。**

模型不变新增phy-third-100-fixture-prewrite，真实停在4454的STR尚未执行处，P已为64：CC10000001/10010010000/10454/12840000010/124A400F010/1480/8C140。prewrite-contract-phy-third-100-fixture-prewrite.json exit0，header SHA f840d46b79f483ca31dd35c7921e88344187ae691cd7377f721cbeb3506f6dea，与原model-phy-100-clear-fixture/actual一致；CRCaffa9cee/6dcf0ed4/7f0a41dd。证明该轮为新的148+CC1 setup，不能借前一校准后100 token。

### 35.38 第三轮100链完整通过；3C mode0函数返回0；自然运行到3D选择器51（2026-12-01）

fixture采用chain-aware而非tuple-only：42C8已成功自清才置next_eligible；随后4348必须prev100=00010000/1040/CC4/P0center/同cfg才保留；43D4第三A4成功在1040/CC10000004/P0center下转next_armed；4424合法148重arm保存/恢复新token，443C精确CC1验证新tuple，4454才清100.bit28并消费全部token/P/sample。unknown100/CC/148/A4、相邻phase、selector/config写均不能修复旧授权。真实STR覆盖无前一clear、缺第三A4、手写同tuple、失效与恢复、bank隔离、仅一次。独立只读review无实质bug。

`advance_fixture_handshake.sh phy-third-100-fixture phy-100-clear-fixture 0x7b10446c phy-mode0-return-fixture 0x7b104568 0`完整exit0：build、suite6/6、regression4/4、STR10、载荷/pages51+与三镜像CRC5cc039aa/7c059951/0667af65全PASS，维护/model-phy-third-100-fixture/actual一致，machine diff111。最后可选参数只是后继probe期望r0（旧默认AAEEC不变），不修改guest返回值。真实446C r0=0，1773写/97采样/三个A4；四次100 readback依次10010000、00010000、10010000、00010000，CRC2cfdd752/6dcf0ed4/7f0a41dd。

随后模型不变真实 **7B104568 r0=0**，1780写，证明**仅7C3C第一个bank的mode0训练函数到达成功尾部**。D0依次07a0dc81/0/03e0dc01/0，11C低位1，8084=00020202；CRC2cfdd752/fb7aaf29/7f0a41dd。D0 helper使用已清的100状态返回，未新增D0硬件完成模型，不能泛化为D0语义已测。third-restart-contract-phy-third-100-fixture.json与独立third-100-default-off.json均exit0：默认env0手写CC1/P64/center tuple仍不清100，首A4不受影响。76对命令/ACK、mailbox07070707、副核1EC、0UNDEF与Git七文件43tracked保持。

再不设断点自然运行4秒，phy-after-mode0-fixture-free真实到Thumb error park7B1006E2/LR7B10114F，1809写（3C1244/3D197/3F184/3E184），0UNDEF，三镜像/载荷事后校验仍全PASS。终端r0=1是错误处理常量，**不是原校准返回码**。新实际差异是3D写 **104=00000051**（3C是54），其余初始8080/8084/100与首A4均通过，但14800100000后128仍00000203、CC10000001/124AC00F003；现fixture只认54，因此3D未生成P。post-mode0-bank-diagnostics.json保留逐bank寄存器/序列。原校准返回码尚待专门捕获，不能先叫61C9F；下一只可按已观察的3D selector51改独立bank门控，3F/3E未观察的selector不预置。L2总完成/L3/完整程序装载仍未达到。

### 35.39 自定义固件/GUI剩余路径与当前主机依赖（2026-12-01）

来源映射：【1】_scratch/gui-readiness/gui-readiness-report.md；【2】_scratch/upstream/s5-emulator/display/README.md:13-50,82-119；【3】_scratch/gui-readiness/host-smoke/host-smoke.json；【4】本notes中直接03_program与NAND起链的分层记录。

现有直接装载03_program可做有限RTOS/指令/回归和局部自定义逻辑验证，不等于复位NAND起链或真实菜单【4】。当前无S1 native display/framebuffer/VNC接入或S1真实出帧证据；S5的OpenVG软件适配器、透明/预热帧及启动对话框只可作借鉴，原guest buffer/scanout与S1绘图ABI未证明【1】【2】。GUI路线可与PHY/NAND/L3并行：先确认S1真实绘图入口/窗口/调用，再看真实swap和启动对话框，之后才是完整菜单交互及原生scanout，最终合并到NAND永久底座+SD插件【1】。

主机实测为WSL Python3.12.3：现Quartz/CoreGraphics backend可以import但constructor明确UnsupportedVG（找不到CoreGraphics），Pillow10.2.0可独立生成RGBA几何PNG；Python cairo/gi-cairo导入失败，但尚不能据此断言系统libcairo缺失【3】。该PNG仅合成plumbing smoke，没有启动QEMU、没有写guest、不是S1GUI；不能拿import成功或PNG存在作为GUI完成【3】。更具体的S1 EGL/OpenVG/native-window候选地址与跨平台替代能力继续只读核查，暂不给天数或百分比【1】。

### 35.40 3D选择器51与独立函数返回验证通过；下一3F亦实际写51（2026-12-01）

仅把已实测3D的selector改为51：新增per-bank cal_selector用于configured、cal_tuple、next_tuple和未知selector消费，3C仍54，3F/3E保留先前synthetic默认且未验收。unit prepare3D改51，新增3C不能借51、3D不能借54的真实STR负例。其余P64/窗口/采样签名/一次性链未变，代码review未见实质bug。维护header314行/selftest550行。

`advance_bank3d_selector.sh`完整exit0。其通用wrapper的phy-bank3d-selector-fixture与phy-bank3d-selector-baseline两个checkpoint都明确只验证首bank3C的4568/r0=0，build、suite6/6、regression4/4、STR10、三镜像CRC/载荷/pages51+与source/model-phy-bank3d-selector-fixture/actual一致，machine diff111；**这两个baseline不能证明3D成功**。

3D的独立证据是conditional-capture-phy-bank3d-mode0-return.json和bootlayout/run-phy-bank3d-mode0-return/snapshot.json：真实 **PC7B104568/r0=0/r8=00007C3D/r9=00000051**，target_reached=true。临时s1_loader_chain_bank_probe.py从原driver派生，只在先命中3C同PC时移除host断点、执行真实pop一步、再重装断点，未赋PC绕行；skipped_breakpoints只有3C/r0=0一次，actual step后PC7B10366C，其他natural SMP>=2秒调度保留。3D最终100=00010000、CC=1、104=51、128=10、124=A400F010、148=0、8084=00020202；CRC **2cd1bae5/fb7aaf29/ee92b996**。

`audit_bank3d_selector.py` exit0：3C/3D各97采样、3A4完成、四次100状态依次10010000/00010000/10010000/00010000；初始8360/8364序列与已验证baseline逐条相同，故仍76对确认。独立bank3d-selector-default-off.json真实STR证明env0时3D51/P64/CC1手写tuple也不清100，首A4保持正常。事后source/archive/actual、Git七文件/43tracked与QEMU0在final-phy-bank3d-selector-fixture.json收尾。

再不设断点自然运行4秒，phy-after-bank3d-fixture-free仍到error park6E2/LR114F（终端r01不可当原校准码），0UNDEF，postCRC/payload仍全PASS。逐bank计数3C1244/3D1244/3F197/3E184；**下一7C3F实际写104=51**，初始808001000000/808402020202/10010010000和首A4已过，148后P仍0、128203/CC10000001/124AC00F003/8C140。post-bank3d-bank-diagnostics.json保留原序列。下一只可将F51按此证据纳入门控，并用r8=7C3F的条件断点验收；3E尚未进入该mode0函数，L2总返回、L3、完整程序与GUI均未完成。

GUI补充：host-libs-wsl.json实际找到libcairo.so.2和libpixman-1.so.0，Pillow/numpy存在，但Python cairo/cairocffi/aggdraw不存在；库发现不等于已实现或验证renderer。S1 ABI子任务要求实际03_program.bin地址级候选提取，已有loader2检索不应替代program的ABI证据，相关只读任务继续。

### 35.41 3F选择器51及3E原54均真实返回，四bank mode0通过；下一50000000启动等待（2026-12-01）

仅将已实测7C3F纳入selector51，C/E保留54、D51；周期/窗口/采样签名/一次性链未改。真实STR新增F51正例、F54负例、独立14采样、无第二A4不能借用旧授权、F完整两次clear链、E不能借F token和重复请求不清。header314行/selftest587行。`advance_fixture_handshake.sh phy-bank3f-selector-fixture phy-bank3d-selector-fixture 0x7b104568 phy-bank3f-selector-baseline 0x7b104568 0` exit0，build、suite6/6、regression4/4、STR10、三镜像CRC/载荷/pages51+、维护/model-phy-bank3f-selector-fixture/actual一致，machine diff111。generic两个4568 checkpoint仍仅首3C baseline。

独立参数化probe_mode0_bank_return.py沿原loader1/NAND起链，真实 **F:PC7B104568/r0=0/r8=7C3F/r9=51**；此前C/D分别真实pop至366C/3698，没有赋PC。F dump main/high/param CRC2cd1bae5/fb7aaf29/0202c3f8。audit_bank3f_selector.py exit0，C/D/F各97采样、三个A4均自清、四次100 set/clear/set/clear；原76对命令/ACK序列逐条保持。bank3f-selector-default-off.json独立真实STR证明env0时F51/P64/CC1手写tuple不清100。P64/窗口仍是显式软件fixture，非物理测量。

自然4秒已不再卡F：3C1248/3D1244/3F1244/3E1244写，最终仍errorpark6E2/LR114F/r01，0UNDEF、postCRC/载荷不变。进一步不改模型的独立E条件捕获 **PC7B104568/r0=0/r8=7C3E/r9=54**，target_reached=true；C/D/F三次真实pop至366C/3698/36C4。E main/high/param CRC2cfdd752/fb7aaf29/f423f4f0。故现有fixture下四bank的mode0函数都实际返回0；这不是整个DDR/L2/L3完成。

下一实际阻点来自新boundary-phy-post-mode0-500.json：ARM29EC启动后，2A38写前r0=7C3C/r1=100/r2=50000000，100原00010000、11C41000601、14C3、13410000、10454、CC1、12810、124A400F010、1480、808001000000/808400020202、8C140。写后100=50000000；**2A50/r0=AAEEC/r1=r2=10000000/r3=0** 真实证明2A4C等待100.bit28清零超时。写前main/high/param CRCb4052b32/fb7aaf29/f423f4f0，超时121c6b71/fb7aaf29/f423f4f0。该请求不同于先前10010000，不得复用已消费token或直接设ready。后继2A64读取148低2位、2AD0/2AF4/2B08后续函数尚未动态放行。原三镜像仍5cc039aa/7c059951/0667af65，L3原metadata尚未动。下一只围绕已抓50000000及其完成状态构造最小fixture合同和负例；L2整体/自然L3/完整program/GUI仍未完成。

### 35.42 四bank mode0后的50000000自清通过；下一148低2位检查实际失败（2026-12-01）

依据35.41两个原执行现场，仅在fixture下为已观察到的bank3C增加新500请求：最终4454真实链成功产生cal_mode0_done，随后精确旧100=10000、CC1、selector54、P0/中心phase/1480、11C41000601/14C3/13410000、808001000000/808400020202、A4/8C140下，实际100=50000000只清bit28为40000000。未知/邻近100、selector/11C/14C/134/8084改坏再恢复、跨bank借用、重复请求均不放行。新token由实际旧链置位；任何新100都会消费它。未增加148低2位状态，未将后继静态路径设为ready。header343行/selftest623行。

run_post_mode0_500.sh完整exit0；新标签phy-post-mode0-500-clear-fixture及phy-post-mode0-148-boundary，build/suite6/6/regression4/4/STR10/三镜像CRC与载荷/pages51+全部PASS，维护/model-phy-post-mode0-500-clear-fixture/actual一致，machine diff111。成功 **PC7B102A50/r0=0/r6=7C3C**；最后实际PHY写10050000000读回40000000，148仍0、CC1、12810。后继probe真实 **PC7B102A74/r0=00030F50/r5=3/r6=7C3C**；2A64读取148=0，2A6C以3检查低2位失败。两个现场主/高/param CRC完全相同：6fadb1af/fb7aaf29/f423f4f0。没有写148或伪造其返回。

`audit_post_mode0_500.py`独立审计exit0：四bank各97采样/三个A4/four100 set-clear-set-clear保持，只有C额外500→400；全部76对原命令/ACK保持。每现场写计数7C3C:1244, 7C3D:1240, 7C3F:1240, 7C3E:1240，mailbox07070707、副核1EC、0UNDEF、无NAND PROGRAM/ERASE。post-mode0-500-default-off.json真实STR将2A38 tuple手写到backing（包括旧10010000、11C/14C/134/8084）后，env0仍不清500。事后source/archive/actual与三镜像CRC5cc039aa/7c059951/0667af65、载荷/pages51+、main基线/原七修改/43tracked/QEMU0全通过。final-phy-post-mode0-500-clear-fixture.json保存收尾。

下一只可据已实际执行的500完成后148低2位检查，研究该请求的fixture结果状态；不可让手写148/未知请求制造完成，亦不能把500 clear当作29EC整个函数成功。其后2AD0等尚未到达，D/F/E的500请求亦未动态到达；自然L2/L3/完整program/GUI与NAND底座+SD插件目标仍未完成。

### 35.43 500完成的148低2结果通过；45C8内新11000000请求实际超时（2026-12-01）

在35.42实际失败证据上，只给同一次合法post_mode0 500请求产生148.low2=3；该结果在fixture中归设备所有，guest对148低2位直接写入不能制造完成，calibration新请求/新100/失效会清掉低2结果。原500链、精确tuple、仅bankC、默认off保持；新增重复500后148清零、手写1483/CC1不能恢复授权的真实STR断言。header347行/selftest628行，未加入11000000或后继ready。

run_post_mode0_148.sh完整exit0：phy-post-mode0-148-result-fixture build、suite6/6、regression4/4、STR10、三CRC与payload/pages51+、source/model-phy-post-mode0-148-result-fixture/actual全PASS，machine diff111。真实 **PC7B102A78/r0=0/r5=3/r6=7C3C**，10040000000、1483、CC1、P0/12810；main/high/param CRC **9d9fef55/fb7aaf29/f423f4f0**。这证明2A64/2A6C的148低2检查已实际通过，不是整个29EC函数返回。

后继新probe phy-post-mode0-110-boundary实际 **PC7B1046C8/r0=AAEEC/r1=r2=10000000/r3=0/r6=7C3C**，100=11000000/1480/1040/1080/D80/DC0、18803E0FFFF，CRC **52a1a366/fb7aaf29/f423f4f0**。真实新写入顺序：124=A0000110后恢复A400F010；45C8内四个D0命令00B20AA1/00B28AA1/00B0F001/00B14001各随后写0；1B8=0、188=03E0FFFF、104/108/D8/DC=0，最后46B0写100=11000000未清，46C4等100.bit28清零。D0复用此前已清100，不新增D0完成模型。四bank97samples/3A4/原四100状态与76ACK均保持；仅C多500→400、新110→110，写计数C1261/D1240/F1240/E1240。

`audit_post_mode0_148.py` exit0；defaultoff新独立真实STR用精确backing tuple仍不清500、不产生148低2结果；未知/近邻请求、改坏再恢复、bank借用与重用负例保持。事后source/archive/actual、postCRC5cc039aa/7c059951/0667af65、载荷/pages51+、原七文件/43tracked/main/QEMU0均通过，final-phy-post-mode0-148-result-fixture.json保留完整审计。

模型不变另抓46B0写前，boundary-phy-post-mode0-110-prewrite.json validated=true：实际r0=7C3C/r1=100/r2=11000000，100旧40000000、148仍3，11C41000601、124A400F010、12810、13410000、14C3、18803E0FFFF、104/108/D0/D8/DC=0、808001000000/808400020202、A4/8C140，CRC **5745b5ae/fb7aaf29/f423f4f0**。写后1480来自新100失效处理，不能误认为原500结果未生成。下一只围绕该新110请求和实测前置链构造fixture合同，禁止复用4454旧token、预置后继47xx/48xx结果或修改guest指令。原三镜像/L3 metadata未动，全部DDR/L2总返回、自然L3/program装入、GUI与NAND底座+SD插件最终目标仍未完成。

### 35.44 真实S1 program的EGL表/函数候选与独立PHY复核（2026-12-01）

GUI只读child已实际读取整个14811136字节03_program.bin，报告_scratch/gui-readiness/s1-abi/s1-program-gui-abi-report.md；新ASCII>=4共64370、UTF16LE>=4共5326，聚焦202候选、精确指针过滤113、124次pointer hits，有限窗口解码44个metadata-paired Thumb函数。不是loader2无GUI的间接结论，亦没有运行QEMU/build或安装依赖。准确program SHA256是 **1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06**；此前交接fd2...为缺首位1的63位抄录，不是固件变化。

原文件中EGL字符串区C831D4起，成对[string VA,function VA]表约CBF000..CBF110；按130000线性基址假设，GetDisplay tableCBF000=(DB3427,38C699)、Initialize CBF008=(DB3329,38C6B3)、CreateWindowSurface CBF030=(DB32B2,38D5EF)、MakeCurrent CBF0B0=(DB33D0,38ED81)、SwapBuffers CBF0E8=(DB3392,38F5E3)。奇数是Thumb函数指针；对应候选断点应清bit0：38C698/38C6B2/38D5EE/38ED80/38F5E2。这些是原program内部函数候选，不是已执行的调用ABI；scatter映射未动态核实。

父agent独立parent_candidate_audit.py只读原binary并逐字节验证上列五组表、字符串及swap关键原指令，exit0，parent-candidate-byte-audit.json validated_static_bytes=true。swap偶数入口38F5E2原bytes2de9f041；调用点38F67E原bytes33f0bdf8（静态BL3C27FC）；38F6B2原bytesf7e5跳共享尾38F2A4，后者原bytesbde8f081为pop.w；成功分支38F732原bytes0120。后续应抓入口r0/r1 display/surface候选、r2/r3/LR/SP/栈、38F67E调用前对象字段、返回r0，再找真实buffer/stride/pixel packing和变化。当前没有S1真帧/窗口/swap执行证据，S5地址/软件对话框/host Pillow合成仍不能代替。

旧s1_chain_test/rtos_patchboot会做RAM补丁、scatter预置和ECflag/ready写入，只保留既有回归用途；新GUI动态证据必须独立使用原program、禁止guest-ready绕行。当前没有启动新的direct-program VM。跨平台renderer移植仍应等待S1真实ABI/像素证据。

phy-post-review另对当前347/628模型、500/148两个final JSON与110写前证据进行只读复核，结论READY/未发现可复现实质缺陷：精确fixture1、bank隔离、真实4454 token、500一次性、148低2ownership和默认off保持。该review没有重跑测试；父agent的full6/6+4/4+STR10与独立defaultoff已经执行。位置以raw为准：500-only阶段2A50成功，随后2A64/2A6C检查148=0，实际错误返回在2A74；不能误写成2A4C再次失败。新110仍未实现，下一执行单元见_scratch/continuation-post-mode0-110-next.md。


### 35.45 首C110一次性清位真实通过；新30800000请求到达（2026-12-01）

以35.43独立46B0写前tuple为依据，仅fixture1、bankC新增cal_post500_step：成功500生成新token，必须依次经过真实16次PHY写（124 phase pair、四D0命令各跟0、1B8/188、104/108/D8/DC清零），再以旧10040000000/设备所有1483及完整精确tuple接收11000000。只清bit28为01000000，消耗新token与旧148结果，不复用4454授权、不设后继ready/data。所有额外/乱序/漏写均永久消耗该链；增加unknown/nearby/manualtuple/missingchain/bankborrow/repeat/defaultoff负例。header393行/selftest716行。独立只读review-first110结论READY，无实质bug，未运行build/QEMU。

新标签phy-post-mode0-110-clear-fixture完整wrapper exit0：build、suite6/6、regression4/4、STR10、CRC5cc039aa/7c059951/0667af65、全部payload/pages51+、source/model归档/actual均PASS，machine diff111。实际 **PC7B1046C8/r0=0/r1=0/r2=10000000/r3=0/r6=7C3C**，10001000000/1480，main/high/param CRC **2f1079b8/fb7aaf29/f423f4f0**。真实trace除110读回外逐项保持旧边界的全部先前事件。

后继phy-post-mode0-308-boundary实际 **PC7B104768/r0=AAEEC/r1=r2=10000000/r3=0/r6=7C3C**，真实4750写10030800000未清。110后实际依次写104789A3CE0/108710E4A56/D80E71B1A9/DC8764C232、18803E0FFFF、12C0/E428/E028/12C1/E428/E028；新的helper456C由固件真实执行，未预写结果。main/high/param CRC **e8841602/fb7aaf29/f423f4f0**；四bank97samples/3A4/原四100状态与76ACK保持，C新增500→400/110→010/308→308，写计数C1273/D1240/F1240/E1240。1C0=000483E0是先前guest backing，1A0=0；本改动没有生成它们。审计最初误把成功r1假定为bit28、把既有1C0假定reset0，均按原快照/旧dump修正断言，未改模型或重跑已完成label。

独立defaultoff真实STR复现完整46B0前tuple（含手写10040000000/1483及16写）仍不清110；默认off保留普通148backing，不等于设备产生3。audit_post_mode0_110.py exit0，final-phy-post-mode0-110-clear-fixture.json validated=true，事后三CRC/载荷/pages51+、原七修改/43tracked/mainHEAD5d0b4218fa07/no remote/QEMU0全通过。下一只针对真实到达的308请求抓写前tuple并建模；30900000及后继1C0/110/340/1A0尚未证明通过。全DDR/L2总返回、自然L3/program/GUI和NAND永久底座+SD插件目标仍未完成。


### 35.46 首C308清位真实通过；下一30900000单独请求（2026-12-01）

先在未改110归档模型下独立捕获4750写前（boundary-phy-post-mode0-308-prewrite.json）：r0=7C3C/r1=100/r2=30800000，旧10001000000/1480、104789A3CE0/108710E4A56/D80E71B1A9/DC8764C232、12C1/E028/E428、原11C/124/128/134/14C/188/high tuple保持，CRC77d7fa7f/fb7aaf29/f423f4f0。仅fixture1/C新增成功110生成的cal_post110_step，必须依次通过真实11写（新四literal、188、456C的12C/E4/E0两轮），精确30800000才清bit28为20800000一次。手写tuple/借用500/遗漏/乱序/未知近邻/改坏恢复/跨bank/重复负例均补入；不产生309或后继数据。header439行/selftest791行。独立review再次READY，未编辑/运行验证。

新phy-post-mode0-308-clear-fixture完整build/suite6/6/regression4/4/STR10/三CRC载荷pages51+/source归档actual PASS。实际 **PC7B104768/r0=0/r1=0/r2=10000000/r3=0/r6=7C3C**，10020800000/1480，dump CRC **9535ccdc/fb7aaf29/f423f4f0**。新后继phy-post-mode0-309-boundary实际 **PC7B104798/r0=AAEEC/r1=r2=10000000/r3=0/r6=7C3C**，4780写10030900000未清，dump CRC **8992580b/fb7aaf29/f423f4f0**。两请求之间没有额外PHY写。四bank97samples/3A4/原四100状态与76ACK保持；C写计数1274，仅增加308→208及309→309。先前guest1C0000483E0/1A00未改变。

独立defaultoff真实STR完整复现4750写前tuple+11写仍不清308；audit_post_mode0_308.py exit0，final JSON validated=true。事后三镜像CRC5cc039aa/7c059951/0667af65、全部payload/pages51+、原七修改/43tracked/mainHEAD5d0b4218fa07/no remote/QEMU0保持。下一只抓新309写前并实现该实际请求，不能提前设置1C0/48xx数据或完成。全DDR/L2/L3/program/GUI和最终NAND底座+SD插件尚未完成。


### 35.47 C309真实通过；后继47F8晚期110独立等待（2026-12-01）

仅fixture1/C增加成功308产生的私有cal_post308_done；真实308到309之间无PHY写，故该token携带已核验完整tuple，任何本bank写（连相同值重写）均消耗，只允许精确30900000+old10020800000/1480清bit28为20900000一次。未知/邻近100、改坏恢复、额外相同配置、跨bank、重复和手写208负例已增加。独立4780写前boundary-phy-post-mode0-309-prewrite.json证明old10020800000/1480与前tuple不变，CRC9535ccdc/fb7aaf29/f423f4f0。header453/selftest834。

新phy-post-mode0-309-clear-fixture完整build/suite6/6/regression4/4/STR10/三CRC与载荷pages51+/source归档actual通过。实际 **7B104798/r0=0/r1=0/r2=10000000/r3=0/r6=7C3C**，10020900000/1480，dump CRC **f42382d5/fb7aaf29/f423f4f0**。后继phy-post-mode0-late110-boundary真实 **7B104810/r0=AAEEC/r1=r2=10000000/r3=0/r6=7C3C**，47F8另写11000000未清，dump CRC **0a6620a1/ee987cea/f423f4f0**。其间固件读取既有guest1C0=000483E0（bits20..21为0），真实写80A0=10000000→0→10000000；没有新增1C0结果或沿用首110授权。四bank97samples/3A4/原四100状态与76ACK保持，C写数1278。

独立defaultoff完整pre309tuple仍不清309，semantic audit exit0/final validated=true；事后CRC5cc039aa/7c059951/0667af65、全部payload/pages51+、Git原七修改/43tracked/mainHEAD5d0b4218fa07/no remote/QEMU0保持。下一独立抓晚期47F8的110前态，只按新309+pulse来源建模；340、100.low2与1A0采样尚未放行。全DDR/L2/L3/program/GUI和NAND底座+SD插件未完成。


### 35.48 晚期110独立授权真实通过；340请求实际等待（2026-12-01）

在未改309归档模型下独立捕获47F8写前（boundary-phy-post-mode0-late110-prewrite.json）：r0=7C3C/r1=100/r2=11000000，旧10020900000/1480、新四literal与12C/E0/E4 tuple保持、80A010000000，dump CRC f42382d5/ee987cea/f423f4f0。只给成功309新发cal_post309_step，经实际80A0=10000000/0/10000000三写，step4+old209+1480+80A0bit28才允许晚期110清位为01000000一次。任意遗漏、错序、未知写或额外写均消耗；原首110仍由post50016写/old400/1483单独控制，不能借用。正负STR覆盖手写209/缺309/脉冲缺失错值/未知近邻/恢复/跨bank/重复。header472/selftest893，340及后继数据未建模。

新phy-post-mode0-late110-clear-fixture完整build/suite6/6/regression4/4/STR10、三CRC载荷pages51+/source归档actual全部PASS。真实 **7B104810/r0=0/r1=0/r2=10000000/r3=0/r6=7C3C**，10001000000/1480，dump CRC **77d7fa7f/ee987cea/f423f4f0**。后继phy-post-mode0-340-boundary实际 **7B104840/r0=AAEEC/r1=r2=10000000/r3=0/r6=7C3C**，4828写10034000000未清，dump CRC **a4009f5f/ee987cea/f423f4f0**。晚期110后无其他PHY写再发340。四bank97samples/3A4/原四100状态/76ACK保持；C写数1279；既有1C0000483E0/1A00均保持。

独立defaultoff完整晚期110写前tuple+三次pulse仍不清110，audit_post_mode0_late110.py exit0/final JSON validated=true。事后三CRC5cc039aa/7c059951/0667af65、全部payload/pages51+、原七修改/43tracked/mainHEAD5d0b4218fa07/no remote/QEMU0保持。下一只抓新340写前并最小清bit28；随后100.low2检查必须实际失败后才研究结果，不提前置3或1A0采样。全DDR/L2/L3/program/GUI和NAND永久底座+SD插件仍未完成。

### 35.49 C340清位完整通过；100.low2检查已独立实际失败（2026-12-01）

接手时晚期110与340写前已经落盘完成，未重跑旧label。boundary-phy-post-mode0-340-prewrite.json为validated=true，实际4828/r0=7C3C/r1=100/r2=34000000，旧10001000000/1480/80A010000000，CRC77d7fa7f/ee987cea/f423f4f0。仅fixture1/C增加成功晚期110产生的cal_late110_done：本bank任意额外写（含同值写）即消费，随后精确340+old010+1480才清bit28为24000000一次；不置low2/1A0。新增50行真实STR覆盖手写010、借首110、缺晚期110、未知近邻、tuple恢复、同值插写、跨bank、重复与单次有效。独立boot-static只读review未见实质问题；原bytes和采样静态合同保存在_scratch/boot-static-next/340-next-boundary-review.md。

新phy-post-mode0-340-clear-fixture的build/suite6/6/regression4/4/STR10/三CRC载荷pages51+全部exit0，维护/model归档/actual一致，machine diff111。真实4840/r0=0，10024000000、原1C0000483E0/1A00保持；后继phy-post-mode0-340-low2-boundary真实4860/r0=3/CPSR200001D3，4854原始读取10024000000后485C计算3&~100得到3，故即将BNE48F4。没有guest PC绕行或改结果。该检查的main/high/param CRCd9b14581/ee987cea/f423f4f0，C1279/D1240/F1240/E1240写，四bank各97采样/3A4、76对命令ACK保持。

seal_post_mode0_340.py与独立defaultoff真实STR均exit0，final-phy-post-mode0-340-clear-fixture.json validated=true；默认off手写完整pre340tuple仍不清340。事后三CRC5cc039aa/7c059951/0667af65、全部载荷/pages51+保持。此归档485行header/943行selftest；随后新低2结果改动必须使用新label验证，不得把340清位通过写成全DDR/L2通过。静态后继1A0=0会被原算法接受为delta0，不能假设它必然阻塞或必须合成数据。当前GUI主机入口并行开发于tools/s1_qemu_gui，自定义诊断源码tools/s1_qemu_diagnostic.S和tools/s1_qemu_frame_demo.S可重建测试镜像，尚未验收其GUI运行。

### 35.50 用户澄清验收目标：S1 原厂固件完整运行（2026-12-01/02 续接）

用户明确最终需要“S1 的固件在 QEMU 里面完整跑起来，便于进行自定义固件的验证”。因此主线必须推进原始 NAND 启动链、loader2/loader3、完整 program、真实固件显示及输入；主机 GUI、自定义诊断小程序、静态分析或局部 PASS 都不能作为最终完成。最终 NAND 永久底座 + SD 插件方向仍保留。

本次接手续测 `_scratch/smoke_gui_window.py` exit0，证据 `_scratch/s1-qemu-gui/ui-smoke/20261201-232103/verification.json`：真实 Windows Tk 窗口/QMP、frame-demo PC 0x60、SRAM 标记 0x53314642、320×180 PhotoImage、暂停/继续/停止、MMIO 读取拒绝及无 Tk 回调异常通过。截图显示控件和 guest 渐变像素正常。此结果仅证明主机控制及自定义代码像素通道，不证明原厂相机 GUI/完整启动。GUI 只读审查发现关闭时同步等待 QMP 可能造成响应延迟，尚未修复，未发现或证明进程泄漏。

主线恢复前确认维护/实际构建/`model-phy-post-mode0-340-result-fixture` 的 PHY header SHA256 均为 cf409cc235b116dc79b7ceeda7c8da16e1060691ab89a100948ac4a5a7719ae2。此前尚未写入本笔记的 `final-phy-post-mode0-340-result-fixture.json` 已记录真实 45C8 函数完整返回零，1A0=0 被原算法接受为零 delta；没有合成后继采样。`boundary-phy-round308.json` 则在模型不变时捕获下一独立扫描请求：49CC 写 7C3C0100=30800000，旧100=24000003、12C=7、1C8=85；49E4 实际 r0=AAEEC 超时。该308不同于4750首次308，不能借用原 token。原始 loader2 静态分析确认492C是r5=8..25的18点扫描，需逐轮动态验收，不能把首轮成功写成整个扫描或DDR/L2完成。

### 35.51 独立 round308 首轮真实通过，并从 native reset 捕获第二轮（2026-12-02）

`phy-round308-first-fixture` 已完成 build exit0、suite6/6、regression4/4、11个真实STR自测总结、三镜像CRC/载荷/pages51+检查；`model-phy-round308-first-fixture` 已保存与实际构建一致的维护源码。该扩展只在显式软件fixture、bank3C、成功340来源之后，严格消费真实观察到的29个有序写，允许49CC的首个308清bit28；不会借用4750的首次308 token，不生成后继309或1A0数据。负例涵盖缺失/重排/额外同值写、临近未知命令、手工底板、跨bank与重复请求。实际49E4/r0=0/r5=8通过。

进一步用 `_scratch/probe_round308.py` 独立从QEMU原生复位启动四核，只预载原始loader1；该probe不写guest寄存器/内存、不预载L2/L3/program。证据 `bootlayout/run-phy-round308-second-boundary/verification.json`：首轮49E4/r0=0、10020800000、1C885，main CRC09f15c3f；第二轮49CC/r5=9/1C895、旧10020800000，main CRCf2132b3b；随后49E4/r0=AAEEC、10030800000，main CRC8fa2f1e5。1AC/1D4/1A0均0、mailbox07070707、其余核7B1001EC、0UNDEF。此结果同时排除了旧probe显式设置复位寄存器对上述首轮成功的必要性。

独立原bin反汇编与报告位于 `_scratch/phy-round-review/phy-loop-review.md`、`phy-loop-loader2.dis`：492C循环索引8..25、setup selector0/7，结果读取selector0/6；零1AC/1D4使所有18个索引并列，原算法应最终选择索引17，写1C8=0x115，并返回2AF8/r0=0。这是软件fixture路径，不能表示物理训练成功。基于第二轮动态tuple与有界原算法的循环扩展已进入独立label验证；该完整循环和下一4BE0阶段尚需读取新的验证结果，不能以本节首轮PASS代替。



### 35.52 安全点停机：18点自然执行通过，完整回归STR超时（2026-12-02）

用户要求在安全点交接并取消目标停下。本会话已将goal置paused/disarmed，auto-wake disabled，两位子agent结束，QEMU进程0。最新完整交接为 [s1-qemu-handoff-2026-12-02.md](s1-qemu-handoff-2026-12-02.md)。

592行header的有界8..25扫描已从原生复位真实完成，2AF8/r0=0、1C8115、1AC/1D4=0；同一probe抓住新4D14/r2=30900000和4D2C/r0=AAEEC。build、suite6/6与regression4/4通过；然而完整STR回归在test.py:761跨bank负例的emu.step/RSP接收超时，pipeline自行exit1，未达到12个总结，不能作为完整验收通过。未报告assertion失败不代表模型已无缺陷；根因待下位复核。请求job_kill时任务已经结束，未将其错误归因为人为取消。

失败日志与当前源码已冻结至_scratch/qemu-rtos/nand/handoff-model-phy-round308-loop-unsealed；未建立正式model-phy-round308-loop-fixture归档。收尾receipt handoff-phy-round308-loop-fixture.json的handoff_checks_validated=true只代表交接核验，不代表模型全验收；model_full_validation_passed=false。维护/安装header/快照SHA1cd3d705655ee7fe7e62c3a799eeafe35f951a2e788a6109b558e39e4272f696；test SHA30742af05e9dcb53f19935856e612a563e1feb0e1cd2fb156aed5c99cd8f3a2d。三镜像CRC/载荷/pages51+收尾复验通过，原loader2 hash保持。下一位先补齐本次超时回归，再按末轮terminal链扩独立309；完整固件目标仍未完成。本会话停止。
