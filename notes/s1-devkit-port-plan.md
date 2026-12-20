# S1 DevKit 移植方案（照 Luminol S5 基座）

> 目标：把 Luminol 的「L1 防变砖底座 + L2 SD 卡核心 + L3 插件」搬到 DC-S1（MC892），
> 让后续功能全部以 **SD 卡插件** 形式热加载，尽量不再改 NAND。
> 参照实现：`_scratch/upstream/Luminol`（`9a2fce7`），MC801 / 固件 2.90。

---

## 1. S5 基座的机制（已从源码逐条核实）

### 1.1 三层结构

| 层 | 载体 | 地址 | 作用 |
|---|---|---|---|
| **L1 底座** | NAND `[3]program`（只改 6 处） | `0x070F8000` Safe-Updater v2.1（8KB，实占 5,224B）<br>`0x070FA000` Stage-1 引导器（8KB，实占 984B） | 外层面包门禁 + 从 SD 载入 Stage-2；**不含任何业务 Hook** |
| **L2 核心** | SD `A:\S5_DK.BIN`（回退 `B:\`） | 载入 `0x07100000`（256KB 槽） | 链式 Hook 引擎、`LIST.TXT` 显式插件加载、OpenVG UI + 内置矢量字库、KV 存储 |
| **L3 插件** | SD `A:\MODS\*.s5p` | Best-Fit 装入 3 段竞技场，合计 1,268KB | 「S5P1」零基址重定位二进制（`R_ARM_ABS32`），最多 16 个 |

竞技场：`0x07205000`+392KB、`0x07140000`+768KB、`0x070DD000`+108KB。
配套区域：`0x070FC000` 引导环境(+0x100 锁/+0x400 2KB DMA)、`0x07200000` 共享状态、
`0x07202000` BootGuard+4KB 环日志、`0x07204000` 低地址蹦床池(128×32B)、`0x879F7900` 高地址蹦床池。

### 1.2 底座怎么打（`tools/build_devkit.py`，`PROG_BASE_LOW=0x06280000`）

只动 program，6 件事：

1. `0x064759C6` 原 `BL 0x06643680`（软键分发）→ `BL ldr_soft_key_boot` ← **触发点 A**
2. `0x06642F5C` 原 `BL 0x066BFD22`（物理按键门）→ `BL ldr_phys_key_boot` ← **触发点 B**
3. Stage-1 payload 写入 `0x070FA000`（原地须全 `0xFF`，`payload+bss <= 0x2000`）
4. `0x070FC000` 起 BOOT_ENV 清零、`0x07200000` 起 APP_STATE 清零
5. **机身显示版本** `0x063B0000/02`：`0x0290 → 0x0200`（救砖：官方 2.90 凭 `2.9>2.0` 可刷回）
6. 外壳版本 `0x0300`（文件名 `S5___V30.BIN`），Gate4 用 `safe-updater --strict` 重打包；
   外层门禁钩子 `0x068C7274` → `0x070F8000`

### 1.3 Stage-1 做什么（`loader/s5_devkit_loader.c`）

- 两个触发点都是**透明透传**：先 `ldr_try_bootstrap()`，再调原厂函数。
- 用 `S5BootGuard`（`0x07202000`）防砖：连续失败 ≥2 次 → `safe_mode`，只透传不加载。
- 依次尝试 `A:\S5_DK.BIN`、`B:\S5_DK.BIN`：
  `s5_fw_fs_parse_path` → `s5_fw_fs_open(mode=1)` → `fs_read`(DMA) → `fs_close`
- 校验头（magic/abi/`load_addr==0x07100000`/`payload_size<=256KB`/bss/entry 为奇数=Thumb）
  → 拷到 `0x07100000` → CRC32 → 清 bss → `icache_sync_smp` → `entry(env)`；
  返回 0 才算成功，然后 `env->loaded=1`，后续开机直接透传。

### 1.4 Stage-2 做什么（`core/core_main.c`）

`s5_devkit_main`：`hook_init` → `ui_init` → `kv_init` → `plugin_mgr_init(&g_core_api)`
→ 三条自检（`0x06832924` 不安全序言须返 `-5`；`0x063C8BE2`/`0x070F8000` 保护区须返 `-2`）
→ `plugin_mgr_load_list()`（严格 `A:\MODS\LIST.TXT`，不在清单里的永不加载）
→ `ui_finalize_boot()` → `ui_install_hooks()`：

- 菜单入口 `0x0685942A`（原「在线说明书」调用）→ 改成 `Luminol`
- 四路物理键分发 `0x0663EB5A / 0x0663E87E / 0x0663FE34 / 0x0663E3A6`（inline 序言）
- 软键、轮询 `0x06642F5C`、`eglSwapBuffers` `0x064C3CDA`、EGL 退出/销毁
- 关机钩子 `0x0644F9BE`（dram_sleep 序言）：拔掉全部 Hook、清 `env->loaded`，
  **纯内存变更加上热重启** → 关机开机即热更新，无需拆电池

### 1.5 插件 ABI（`sdk/include/s5_plugin_abi.h`）

32 字节头：`{magic "S5P1"=0x31503553, abi_major=2, entry_off(Thumb|1), payload_size(4B 对齐),
bss_size, reloc_count, crc32(payload+relocs), flags}`；payload 后跟 `reloc_count` 个 u32
（`R_ARM_ABS32` 偏移）。插件通过 `S5CoreApi` vtable 使用：Hook 引擎、dcache/icache、yield_ms、
`file_read_all/file_write_all`、OpenVG 绘制、菜单注册、`kv_*`。

---

## 2. S1 的差异（已实测/已验证）

| 项 | S5 | S1 |
|---|---|---|
| SoC | pvc03v | pvc03v（同） |
| program 基址 | `0x06280000` | **`0x00130000`** |
| program 大小 | 16,674,816 | 14,811,136 |
| 入口 | `0x06280004`（ARM） | `0x00130004`（ARM，`mrc MPIDR` 分核） |
| 主固件 AES key | `<REDACTED_S5_AES5_KEY>` | **`<REDACTED_S1_AES5_KEY>`**（已解出全部组件，通过 `S1_AES5_KEY` 注入） |
| 跳签开关 | `*(u16*)0x0631801A` | **`*(u16*)0x001C801A`**（首字节补丁已写过，实测有效） |
| 显示版本块 | `0x063B0000/02` | **`0x00210000/02`** |
| 版本/跳签补丁点 | `0x064704E`（`21D0→23E0`） | `0x005916BE`（`21D0→21E0`） |
| 菜单置灰门 | `0x06692500` 段 | **`0x0041CBF8`**（含 gate `0x02900808`） |

**S1 program 里的空闲空间**（`0xFF` 长洞，文件 = 镜像 1:1，无重定位）：

| VA | 长度 | 备注 |
|---|---|---|
| `0x00DF6000` | 1,417,216 (1.35MB) | 镜像尾部，最像 S5 的"程序尾洞" |
| `0x001D0000` | 262,144 (256KB) | `eep_act` 之后 |
| `0x0013015C` | 130,724 (128KB) | 紧接引导脚本表之后 |

**装载脚本**（program 偏移 `0x0FC`，16B/项 `{src,dst,len,handler}`，`0xFFFF...` 结束）：
handler `0x1300C4` = memcpy、`0x1300E0` = **memset 0**。已解：
`[0..3]` 从镜像内拷贝到 `0x026B0000/0x04790000/0x049E2000/0x05524000`（后三者是字体/OSD/资源),
`[4]` 清 `0x00020000`+0x9CC，`[5]` **清 `0x026F0F3C` 起 7.56MB**（RTOS 堆）。
→ 结论：`0x00DF6000` 大洞**不是**这些记录的源，未被引导脚本占用（运行期是否被用仍需验证）。

**已知可复用的 S1 线索**：
- SD 路径串：`a:\%s.upd`@`0x00227A00`、`b:\%se.upd`@`0x00227A18`、`a:\xqd2.bin`@`0x002BCF24`
  → 更新器就是从 SD 读文件，跟着这些串能找到 S1 的 **fs API（parse_path/open/read/close）**。
- 更新主循环 `0x00591568` 起：`bl 0x50712A`（64 位文件偏移）→ `blx [ctx+0xC]`（驱动）
  → `blx [r0+4]`（读块）→ 进度回调 `0x5919E0`（50/百分比）。**这就是 fs 层的调用形态**。
- 菜单项状态机 `0x0041CBF8` + 状态表写手 `0x0422AF0`（表 `0x026BC9A8`）。

---

## 3. 移植工作分解

### P1 符号映射（离线，最重）
把 S5 registry（73 符号 + 17 Hook）压到 S1 的**最小集**，逐个用「串引用 + 调用形态 + 交叉验证」定位：

| 需要 | S5 参考 | S1 状态 |
|---|---|---|
| fs_parse_path / open / read / close / seek | `0x06426DA6 / 0x067DC0D4 / 0x06432F00 / 0x067DA160 / 0x067ADAC8` | **已定位**（见 §3.1） |
| 软键分发调用点 | `0x064759C6` | 待找（触发点 A） |
| 物理按键门调用点 | `0x06642F5C` | 待找（触发点 B） |
| 菜单入口调用点 | `0x0685942A` | 候选：`0x0041CBF8` 附近的菜单装配 |
| 关机 dram_sleep | `0x0644F9BE` | 候选：`10_dram_sleep` 组件的调用点 |
| 按键分发 4 个序言 | `0x0663EB5A…` | 待找 |
| UI 提交/OSD 取字 | `0x0683291C / 0x073636AC` | 待找（osdover/osddata 组件里） |

### 3.1 S1 文件系统 API（已从代码验证，2026-11-30）

| S1 地址 | 作用 | 证据 |
|---|---|---|
| `0x00558F22` | **fs_parse_path**(path, &drv, &rel) | 内部 `subs r0,#0x61` 即比较 `'a'`，处理 `a:`/`b:` 盘符，走 `0x48F662`（盘符查表） |
| `0x00558F88` | **fs_open_path**(path) → 1/0（存在且可读） | `bl 0x558F22` → 组 `{rel, u16=3, u16=1, 0,0,0}` → `bl 0x48F460`（底层 open）→ `bl 0x48F54E`（底层 close）→ 判定 `r4==0xA508` 或 0 |
| `0x00558FF2` | 同族包装（另一模式） | 同样先 `bl 0x558F22` |
| `0x0048F460` | **底层 open**(drv, &desc, &out, …)（drv=1 是 SD?） | 被 `0x558F88` 调用 |
| `0x0048F54E` | **底层 close**(fd, …) | 紧随 open 之后调用 |
| `0x0048F662` | 盘符→驱动号查表 | parse_path 内部 |
| `0x0048F86C` | `(path, r1, r2)` → bool，更新器用它判 `a:\%s.upd` 与 `a:\%se.upd` 哪个存在 | `0x2278EA/0x2278F8` |
| `0x004CB5F4` | sprintf(buf, fmt, arg) | `0x227906` 等，`adr r1` 取 `a:\%s.upd` |
| `0x003BCF6E` | **更新入口**：收 `sp+0x40` 结构（含路径指针）→ 返回 <0 为失败 | `0x22795E` |
| `0x00591568` 起 | 更新写循环（进度 50/100、`blx [ctx+0xC]`、`blx [r0+4]` 读块、`bl 0x5919E0` 回调） | 之前已解 |

→ **Stage-1 只要 `0x558F22` + `0x48F460` + `0x48F54E` + 读/seek 三件套即可把 `A:\S1_DK.BIN` 读进来**；下一步要在 `0x48F4xx–0x48F9xx` 里把 read/seek 也确认下来。

### P2 Stage-1 移植
- 用 S1 的 fs API 重写 `s1_devkit_loader.c`（路径 `A:\S1_DK.BIN`，槽位与 2 个触发点地址换成 S1）。
- 写进 `0x00DF6000`（1.35MB 洞）里的 `S1_DK` 槽 + 环境区，**先 QEMU 验证再上机**。

### P3 Stage-2 核心移植
- Hook 引擎（纯自研，无地址依赖）可直接复用。
- UI/字体部分依赖 S5 的 OpenVG/OSD 符号 → 第一版可**砍掉 OpenVG**，只做「按键 Hook + 插件加载 + 日志到 SD」。

### P4 插件 ABI
- `S5P1` 头与重定位逻辑与芯片无关，直接复用；只需把 Core API 里的厂商函数换成 S1 地址。

### P5 打包与回滚
- `s1_pack.py` 已有（补丁 + 重加密 + CRC + 版本）；新增：把 Stage-1/槽位写进 `0x00DF6000`、
  机身版本 `0x00210000/02 → 0x0200`（救砖靠官方 2.40 刷回）。

---

## 4. 红线与风险

- 不写 flash、不发 `0x9406/0x9606`、不读未映射地址（会掉总线，需拔电池）。
- `0x00DF6000` 大洞是否真空闲**必须先证**：建议用 QEMU `s1-rtos` 跑真固件，读该区的写事件。
- 每次底座改动都要保留「官方 2.40 刷回」路径（版本号 2.00 < 2.40）。
- Luminol 的 S5 地址一律不可直接复用，必须 S1 实测。
