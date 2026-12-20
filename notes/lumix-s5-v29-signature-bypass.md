# 松下 Lumix S5（MC801）V2.9 固件改造与本项目"绕过签名验证"分析

对象仓库：`https://github.com/LumiMod/lumix-s5-v29-firmware`
本地：`D:\Project\lumix-s5-v29-firmware`（默认分支 main）+ `D:\Project\lumix-exp1`（tag `all-intra-ecdsa-exp1-20261129`, commit `e95fb4d`，验签相关文档与 QEMU 测试主要在这个 tag 里）

---

## 1. 项目在干什么

给松下 Lumix DC-S5（初代，机型串 `MC801`）做"非官方固件"：改 UPD 更新包里的组件，再塞一个驻留模块（`S5_MOD.BIN`）实现全 I 帧录制、码率解锁、17 点 LUT、控制中心 UI 等功能。

交付两种形态：

| 形态 | 内容 | 装法 |
| --- | --- | --- |
| A | `S5_MOD.BIN` 放 SD 卡根目录 | 相机正常开机，loader 从 A: / B: 读模块 |
| B | `S5___V30.bin` 单文件 | 走相机自己的"固件更新"菜单刷入 |

关键难点不是改代码，而是**让相机接受这个包**——原厂包有 ECDSA 签名。

---

## 2. 原厂 UPD 包长什么样（我逐字节核对过）

`S5___V29_BASE_LOADER.bin`（90 238 464 字节，SHA-256 `072507cf…cc1662`）：

| 偏移 | 内容 |
| --- | --- |
| 0x000 | `UPD\0`，0x004/0x008 = `0x200`（表/数据基址） |
| 0x00C | 机型串 `MC801` |
| 0x01C / 0x01E | BCD 版本 `0x0300`（V3.0）/ `0x0300` |
| 0x038 | `0x200` |
| 0x03C | 整包长度 `0x0560EC00` |
| 0x040 | **CRC32**，覆盖 `[0x200:EOF]`（实测 = `zlib.crc32(pkg[0x200:])`） |
| 0x200 | 标签 `panasonic` |
| 0x220 | **64 字节签名 blob**（极可能是 ECDSA P-256 的 r‖s） |
| 0x2A0–0x2E0 | 0x00–0x40 头部的完整副本（打包器会断言两者一致） |
| 0x2EC | **组件表**，每项 `0x5C` 字节：名字[12] + 偏移 + 长度 + unk + enc + SHA-256[32] + IV[16] |
| 数据区 | 基址 `0x200`，各组件按表项 `off + 0x200` 放置 |

组件表里 24 个条目（`program` 0xFE7000、`postboot1..5`、`osdover` 0xA00000、`music`、`eep_*`、`storage`/`history` 等；`enc=3` 加密，`enc=2` 明文）。

加密：**AES-128-CBC，每组件独立 IV，16 字节主固件密钥（`<REDACTED_S5_AES5_KEY>`），只跑 5 轮**（仓库自带的 `tools/panasonic-aes5`，macOS arm64 二进制；`pack_firmware.py` 调用它 `--encrypt`）。

> 附带说明：我第一版纯 Python 实现（1–10 轮、轮密钥窗口、CBC/ECB-with-IV 变体）全都没对上，一度以为它不是标准 AES——事后查明是我自己的逆密码写错了次序（InvMixColumns 与 AddRoundKey 顺序反了）。改正后标准 **5 轮 AES-128-CBC** 与表内 SHA-256 逐字节吻合（详见 §2.5），所以下面关于指令级细节的结论，是我对解出来的原厂 program 真反汇编得到的，不是转抄仓库文档。

---

### 2.5 组件密文怎么解（2026-11-29 实测定案）

- **算法**：AES-128，**5 轮** key schedule（`expand_key(key, 5)`），**CBC**；IV 取表项 `+0x3C` 的 16 字节，密文长度就等于组件长度 `size`，前后没有额外头/尾。
- **密钥**：16 字节 `<REDACTED_S5_AES5_KEY>`（仓库 `pack_firmware.py` 的 `KEY_HEX`）。
- **怎么算"解对了"**：把 `loader1/4K`、`loader2/38K`、`loader3/48K` 和整个 **16.6 MB 的 `03_program`** 解出来后，SHA-256 与表项 `+0x1C` 逐字节吻合；`0x40` 的 CRC32 也自洽。这是可判定的正确，不是"看起来像"。
- **纯 Python 实现**（只用标准库）：`D:\Project\_scratch\aes2.py`（密码学）+ `decrypt_pkg.py`（拆包）。用法 `python decrypt_pkg.py <包> <输出目录> [组件名...]`，16.6 MB 的 program 约 5 分钟。**不再需要 macOS 的 `panasonic-aes5`**。
- 顺带一个反证：那个 34 KB 的 macOS 二进制里既没有 ARMv8 的 `aes*` 指令，也搜不到 AES 的 S 盒表，说明作者要么纯逻辑实现、要么调系统库——这也解释了"逆二进制找表"为什么会一无所获，以及我之前为什么只能靠试。
- 交叉印证：第三方仓库 [`yis2014/Lumix_S5`](https://github.com/yis2014/Lumix_S5) 的 `lumix_ml/decrypt_all.py` 开头也记载为 "Algorithm: 5-round AES-128-CBC"，与我实现的完全一致。

---

## 3. 一次"固件更新"在机内走的链条

（地址都相对 `03_program.bin` 的装载基址 `0x86280000`）

```
菜单 → 版本显示 → 固件更新
  → 正常更新包装函数 0x0681E8EC
  → 共同更新器       0x0686749E
      → 头校验       0x06867CC4（含版本比较 0x06867D12: bge）
      → 组件包解析   0x068C72AA → 0x068C6DFA
          → 验包分派 0x068C704E   ← ★ 签名验证在这里被决定
      → loader 写请求 0x06860A52
          → sector 写循环 0x06407758
          → 命令 0xFC 分派 0x064061FA
          → loader 写处理   0x064124CC
          → NAND 擦 0x064117A0（0x60/0xD0）/ 编程 0x06411888（0x80/0x10）
      → 之后才写 program / postboot / osdover …
```

早启动救援通道（通道 4，`0x063CA890`）走的是同一个共同更新器和同一个验包分派——**这是"改了共享校验代码会同时影响救援通道"的原因**，仓库里 `RECOVERY_WRITE_AUDIT.md` 专门讲了这个坑。

注意：三个 loader 即使在包里和原厂完全一样，也会被重写（原厂更新器不做"旧 loader 相同就跳过"的比较）。

---

## 4. ★ 绕过签名验证的核心

### 4.1 两个开关

1. **全局签名开关**：`ldrh r0, [r0, #0x1A]`，其中 `r0 = *(u32*)0x068C71CC`。我解出原厂 `program` 后读了那个常量池字，值是 **`0x06318000`**。旁路工具里写 `0x8631801A`，是同一地址的 `0x80000000` 别名（非缓存映射），仓库两种写法混用，指同一个 16 位开关。
2. **栈上逐组件 SHA 开关**：`[sp+0xF8]`，1 = 解密后再算每个组件的 SHA-256 并与表内值比对，0 = 不算。

> 地址写法约定：本文件用"文件内 VA" = `program` 装载基址 `0x06280000` + 文件偏移（仓库的 QEMU 测试也是这么装的）。仓库的补丁脚本改用 `0x86280000` 当基址，是同一套偏移的别名写法——两者算出的文件偏移完全相同（例如 `0x068C704E` 与 `0x868C704E` 都落在偏移 `0x64704E`）。

### 4.2 原厂逻辑（`0x068C7044` 起，以下是我从解密的原厂 program 里反汇编出来的，不是推测）

```
0x068C7044  0120  movs r0,#1
0x068C7046  3e90  str  r0,[sp,#0xF8]     ; 默认：逐组件 SHA-256 打开（=1）
0x068C7048  6048  ldr  r0,[pc,#0x180]    ; 常量池 @0x068C71CC = 0x06318000
0x068C704A  408b  ldrh r0,[r0,#0x1A]     ; 读 0x0631801A（工具写法 0x8631801A）
0x068C704C  0128  cmp  r0,#1             ; 只认"恰好等于 1"
0x068C704E  21d0  beq  0x068C7094        ; 原厂；补丁改成 23e0 b 0x068C7098
0x068C7050  …                            ; ECDSA 验签块（0x7050–0x7092）
0x068C7094  0020  movs r0,#0
0x068C7096  3e90  str  r0,[sp,#0xF8]     ; 把逐组件 SHA 关掉（就是这 4 字节）
0x068C7098  e834  adds r4,#0xE8          ; 组件解析/解密/校验主流程
```

验签块内部看得见的调用：`bl 0x068C3384` 取签名上下文 → `ldr r1,[r0,#0x58]` → `memcpy(dst=sp+0x88, src, 0x40)` → `bl 0x068C08C6`，且 `r2 = r4+0x20`——`r4+0x20` 正是组件在包里的 64 字节签名位置（容器 `0x220` 那一块）。校验失败跳到 `0x068C7190`。也就是说"签的到底是什么"在指令层面就是"拿组件 `+0x20` 的 64 字节做一次 P-256 校验"。

> 说明：我反汇编的是作者包里的 `program`（已经打过补丁），所以 `0x068C704E` 处实际看到的是 `23e0`；原厂值 `21d0` 来自仓库 guard 表与 QEMU 断言，两者反汇编出来的目标地址一致。其余各行（`0x7044`–`0x704C`、`0x7050`–`0x7092`、`0x7094`–`0x7098`）在原厂/补丁包里逐字节相同。

即：**flag==1 → 认为"已经可信"，跳过验签块并关掉逐组件 SHA；flag≠1 → 进验签块，并保留逐组件 SHA 作为附加校验。**

### 4.3 两字节补丁

```
0x068C704E:  21 D0  →  23 E0
             beq      b
```

Thumb 编码（T1 条件分支，offset = imm8×2，基址 = 指令地址+4）：

| 指令 | 目标 |
| --- | --- |
| `D021` beq +0x42 | `0x068C704E + 4 + 0x42` = **0x068C7094** |
| `E023` b   +0x46 | `0x068C704E + 4 + 0x46` = **0x068C7098** |

差别只有 4 字节，而这 4 字节正是 `movs r0,#0 / str r0,[sp,#0xF8]` 那两条"关 SHA"的指令。

于是补丁后的行为是：**无条件跳过 ECDSA 验签块，同时不关逐组件 SHA 开关**——SHA 保持前置默认值 1。

### 4.4 仓库自带 QEMU 断言的原文（`tools/check_update_gates_qemu.py:62-71`）

```python
global_base = struct.unpack_from('<I', blob, 0x068C71CC - 0x06280000)[0]
for flag in (0, 1, 2):
    e.write_mem(global_base + 0x1A, struct.pack('<H', flag))
    e.write_mem(STACK + 0xF8, struct.pack('<I', 0xDEADBEEF))
    pc = execute(e, 0x068C7044, (0x068C7050, 0x068C7098))
    per_component_check = struct.unpack('<I', e.read_mem(STACK + 0xF8, 4))[0]
    assert pc == (0x068C7098 if signature_patched or flag == 1 else 0x068C7050)
    assert per_component_check == (0 if not signature_patched and flag == 1 else 1)
```

读法：

| 情形 | 停在哪 | `[sp+0xF8]` |
| --- | --- | --- |
| 原厂 + flag=1 | 0x068C7098（先经过 0x7094 清零） | 0 |
| 原厂 + flag=0/2 | 0x068C7050（进验签块前停） | 1 |
| 补丁 + flag=0/1/2 | 0x068C7098（直接落到解析） | 1 |

这正是"**永久跳验签、但保留逐组件 SHA-256 和容器 CRC32**"的准确含义。

### 4.5 首次刷机为什么还要另一个工具

补丁在 `03_program.bin` 里，而**执行这次更新的程序是相机上正在跑的旧 program**（原厂的，会验签）。所以第一次必须先用另一个仓库 `LumiMod/s5-update-bypass`：开机按 PLAY+AF-ON 进 USB 工程模式（`04DA:2370`），那个工具**只写 RAM**、不碰 NAND、不改指令缓存，把全局开关写成 1（工具自己的 `full` 模式，即"ECDSA + SHA 都跳过"），于是当次更新走 4.2 的 `flag==1` 分支。装好之后机内 program 自带 4.3 的两字节，以后就不再需要这个工具。

### 4.6 这个 bypass 到底绕过了什么

| 检查 | 谁在查 | 补丁后 |
| --- | --- | --- |
| 版本比较 `0x06867D12` | 原厂 | **保留**（不能靠跳签实现同版本重刷/降级） |
| 容器 CRC32 @0x40 | 原厂 | **保留**，但打包器自己会重算 |
| 组件表解析/布局 | 原厂 | 保留 |
| **ECDSA P-256 验签** | 原厂 | **跳过**（0x220 的 64 字节签名原样留在包里，已无效） |
| 逐组件 SHA-256 | 原厂 | **保留**，但打包器按改后明文重算并回写表项 |

所以严格说：**被绕过的是唯一带密钥的真实性锚点；留下的 CRC32 与 SHA-256 都是无密钥、由攻击者自己算的"自洽性"校验**，只能防传输损坏/误改，不能防伪造。仓库文档也是这么写的（"这些检查是包自证的，不构成对来源的证明"）。

### 4.7 打包器怎么让这些自洽（`tools/pack_firmware.py`）

1. 把 `program`/`postboot3`/`osdover`（可选 `music`）的明文交给 `panasonic-aes5 --encrypt`，IV 沿用表项原值；
2. 密文写回 `off+0x200`；
3. 用改后**明文**的 SHA-256 覆盖表项 `+0x1C`；
4. 重算 `zlib.crc32(pkg[0x200:])` 写入 `0x40`；
5. 逐组件解回来再比一次 SHA（往返校验），并断言 `[0x00:0x40] == [0x2A0:0x2E0]`；
6. 断言只改了允许范围：`0x01C–0x020`、`0x040–0x044`、`0x2BC–0x2C0`、组件 SHA 字段、组件数据——**IV 和 0x220 的签名 blob 不在允许范围，也就是从来不会被重新生成**。

我的核对（`S5___V29_BASE_LOADER.bin` vs `S5___V29_ALL_PATCHED.bin`）：

| 项 | 结果 |
| --- | --- |
| 24 个组件表项 | 只有 `program`、`postboot3` 的 SHA-256 变了 |
| `0x220` 的 64 字节 | **两包完全相同** |
| `[0,0x2EC)` 内差异 | 只有 `0x40–0x43`（CRC32） |
| CRC32 | 两包都等于 `zlib.crc32(pkg[0x200:])` |

一致性上还有一个强证据：仓库的启动保护区策略（`tools/boot_integrity_policy.json` + `BOOT_INTEGRITY_REPORT.md`）把 3 个 loader 全量和 15 个 program 区间钉在原厂哈希上。对"只改两字节"的本地候选，**14 个区间与原厂一致，1 个（验包分派 `0x068C697C–0x068C734C`）只含声明的那两字节**，loader 三个全等。也就是说"整个绕过 = 两个字节"这句话是被单独验证过的，不是推断。

---

## 5. 其余部分怎么工作（顺带说清，免得以为整个项目只有跳签）

- **`S5_MOD.BIN`**：32 字节头（magic `S5MD` 0x444D3553、ABI 1、装载 `0x07100000`、入口 `0x0710323D`、payload 31848、bss 5832、CRC32 `0xF53178BE`）+ 载荷。我本地验过：CRC 与头字段全部自洽。
- **loader（`loader/s5_loader.c`，装到 `0x070F8000`）**：开机早期读 A: 再读 B: 的 `S5_MOD.BIN`，校验头、拷到 RWX 区、CRC、清 bss、刷 D-cache/失效 I-cache，再跳入口。模块缺失或 CRC 错就**逐 hook 回落原厂行为**，不砖。
- **五个 hook**（用 BL / B.W 打到原厂指令上）：按键分发 `0x064759C6`、设置菜单 `0x068596AE`、LUT 选择 `0x0686A074`、LV 风格闸门 `0x066AE7C4`、EGL Swap `0x064C3CDA`（重放 `push.w {r4-r8,lr}` 后从 `0x064C3CDF` 续跑）。
- **功能侧**：全 I 帧/码率类改动是 `program` 里 60 多处半字补丁（如 `0x068261B6: 4628→2000` 解除录制时长、码率表 200 Mbps → `bitrate*1e6`、默认 300 Mbps），控制中心是 OpenVG 覆盖层 + 中文字库，LUT 是 `postboot3` 里的直接 YCbCr 3D LUT + 注入代码洞 `0x879F7900`。
- **打包脚本 `build_loader_and_mod.py`** 对每个要打补丁的地址都有**原值 guard**，基底不是 V2.9 就报错而不是打歪——这是它比"一把梭 patch"可靠的地方。

---

## 6. 风险与边界（仓库自己声明的，我认为靠谱）

1. 首次刷入必过 RAM 旁路工具，那一步是"降级安全模型"，工具本身写 RAM 出错的后果没人验证过。
2. 跳签只影响**更新时**的接受；相机正常运行时的代码完整性、Secure Boot 之类它没碰也没验证。
3. 原厂更新器会连 loader 一起重写，而救援通道的共享校验代码已被改动 → 仓库自己结论是"不能声称必然可救"。
4. QEMU 只做**分段逐指令**验证（156 例），没有真实 NAND 擦写、断电、整机救援测试；文档里明确说"156 例 ≠ 156 次刷机"。
5. 加密算法原本不在仓库里（只有 macOS 二进制）——**这一条 2026-11-29 已补齐**：算法与密钥见 §2.5，纯 Python 可跑，Windows/Linux 用户不再需要那台 macOS。

---

## 7. 移植到 DC-S1 的可行性评估（2026-11-29 追加）

### 7.1 直接可复用

| 资产 | 复用方式 |
| --- | --- |
| `pack_firmware.py` 的打包闭环 | 改密文 → 覆盖表项 SHA-256 → 重算 `0x40` CRC32 → 往返解密验证 → 允许范围断言。只需替换 `OFFICIAL_SHA256`、`DEFAULT_OFFICIAL_BIN`，并把"按 index 取组件"改成"按名字取"（现在 `BASE_TARGETS` 写死 3/7/20/19，S1 的编号很可能不同） |
| 跳签的字节模式 | `40 8B 01 28 D0 21` = `ldrh r0,[r0,#0x1a]; cmp r0,#1; beq +0x42`。S1 明文 program 里按这 6 字节搜，命中率应该很高；再确认常量池指针与目标偏移，`D0→E0` 同法 |
| 保护区哈希门控 | `boot_integrity_policy.json` + `verify_boot_integrity.py` 换 S1 原厂基准即可，逻辑通用 |
| loader + mod 架构 | 头/CRC/清 bss/cache 刷/逐 hook 回落的设计直接沿用；`S5_MOD.BIN` 的头结构我本地验过自洽（CRC `0xF53178BE`） |

### 7.2 必须先解决的缺口

1. **S1 官方包**：已拿到 DC-S1 Ver.2.4 —— `S1___V24.zip` → `S1___V24.bin`（90,226,176 B，sha256 `1c54dd84bddb4ebf041713eb47a1d37b6996162479055153a4699459b21ee0bd`）。容器**与 S5 同源**：`UPD\0`、表基址 `0x2EC`、项长 `0x5C`、`0x40` 处 CRC32 本地重算吻合、`0x220` 有 64 字节签名、头部 `0x2A0` 双份一致；机型串 **`MC892`**，BCD **`0x0240`**，**40 个组件槽**（S5 也是 40）。
2. **解密**：S5 的算法（5 轮 AES-128-CBC + 那把 key）对 S1 **解不开**——`loader1` 解出来的 SHA-256 与表项不符。已排除的变体：轮数 1–10、CBC/ECB/零 IV、IV 取表项/头区任意 16 字节窗口/前驱 16 字节/模型串填充、密钥变体（反转、异或 FF、`key+0`/`0+key`、SHA-256/MD5 派生、与模型串异或、与 IV 异或、`AES(key,iv)`/`AES(iv,key)` 等）。S1 包里所有明文组件都是全 0/全 FF 占位（不含任何密钥材料），S5 的 key 也不在 S1 包里。**结论：S1 用的是另一把 key，很可能是按机型写死在它自己的更新器代码里——不拿到它，就产不出能被 S1 接受的包。**
3. **S1 地址表**：版本比较 `0x06867D12`、菜单门控 `0x0681E9A2`/`0x0681E9DE`、5 个 hook 点、码率表、LUT 注入点、loader 里 4 个 FS 函数地址，全部要重新定位。
4. **仿真环境**：`tools/*qemu*.py` 依赖外部仓库 `LumiMod/s5-emulator`（`toolchain/build/qemu-system-arm`、`probe/qemu_arm.py`），且按 S5 板级参数搭建，S1 需改内存映射。
5. **RAM 旁路工具**：地址（`0x068C71CC` → `0x86318000` → `+0x1A`）、工程模式入口（`04DA:2370`）、按键组合均为 S5 专属。
6. **功能侧差异**：S1 的部分视频能力（V-Log、4K60、RAW 输出）由付费软件密钥 DMW-SFU1/SFU2 解锁，与"码率/全 I 帧"补丁相互影响；EVF/LCD 分辨率与菜单布局不同，控制中心（960×640 OpenVG）与 LUT 条需重做布局。

### 7.3 建议顺序

1. 拿到 `S1___V24.bin`，先做**不解密**的容器解析（magic / 机型串 / BCD 版本 / CRC32 位置 / 表基址 / 组件名与 index），判断是否同源容器。
2. 解决解密（用 macOS 跑同一工具最省事），以表内 SHA-256 做判别器。
3. 在 S1 program 里搜 `40 8B 01 28 D0 21` 定位跳签点，同时定位版本比较与 hook 点。
4. 最小包（只跳签、零功能改动）+ 移植后的打包器，先求"被 S1 接受"。
5. 移植 RAM 旁路工具或确认 S1 等效入口。
6. 功能移植（LUT / 控制中心 / 全 I 帧）另起一轮。

### 7.4 工作量

- 若容器与解密同源：跳签最小闭环约 **1–3 天**（定位 1 天、打包器 1 天、验证 1 天）。
- 全功能移植：**周级别**，UI 与视频部分需按 S1 重做。
- 卡点权重：解密 ≫ 地址定位 > 仿真环境 > 功能实现。

### 7.5 风险

- 固件为松下版权物，不宜分发；S1 实机刷写风险不低于 S5。
- 跳签只解决"包被接受"，不解决"包内容正确"；S1 的救援通道是否与 S5 同构**未验证**，不能假设一定可救。
- 改动可能影响 DMW-SFU 密钥激活状态与保修。

### 7.6 2026-11-29 当天对 S1 实测到哪一步（结论：只剩"key"这一道门）

| 项 | 结果 |
| --- | --- |
| 容器格式 | 与 S5 同源（见 7.2 第 1 条），40 槽、项长 `0x5C`、`0x2A0` 双份头、`0x220` 签名都在 |
| 组件表 index | `program` 仍 3、`postboot3` 仍 7；但 `music`=18、`osdover`=19、`osddata`=20、`fileinfo`=21（S5 是 19/20/21/22）→ 打包器必须改成**按名字取**（`BASE_TARGETS` 现在写死 3/7/20/19，直接用会打错组件） |
| 尺寸 | `program` `0xE20000`（S5 `0xFE7000`）、`osdover` `0x980000`、`osddata` `0x9E0000`、`rootfs1` `0x400000`、`rootfs2` `0xC00000`；其余多数与 S5 相同 |
| 机型特有组件 | 多 `apu0_data_i/e`、`apu0_code_i/e`、`lns_fpga`、`avchd_info`；少 `lens_hist`、`rc_data/code`、`nr_data/code`、`hm_c_prog` |
| `unk` 字段 | 与 S5 一致（program `0x80000`、postboot3 `0x16E0000`）→ 装载布局大概率没变 |
| loader1/2/3 | SHA-256 与 S5 全不同 → 启动桩是机型专属，S5 的 loader 补丁和保护区基准都不能照搬 |
| 明文组件 | 7 个 `enc=2` 组件的 SHA-256 与表项完全吻合（表语义在 S1 上再次确认），但内容全是 0x00 / 0xFF 占位模板 |
| 解密 | **卡点**：S1 的 key 未知（排除清单见 7.2 第 2 条） |

剩下能走的路，按可行性排序：

1. **从 S1 实机取**：S1/S1R/S5 同代同平台，服务菜单里的 ROM/EEPROM 导出路径（参考 [`Siegfried82/lumix-s1m2-research`](https://github.com/Siegfried82/lumix-s1m2-research) 里 S1M2 的实测）若在 S1 上可用，dump 出闪存里的更新器代码，就能找到那把 key。
2. **向社区要**：S5 的 key 在 [`LumiMod/lumix-s5-v29-firmware`](https://github.com/LumiMod/lumix-s5-v29-firmware) 与 [`yis2014/Lumix_S5`](https://github.com/yis2014/Lumix_S5) 里都是已知量，但两个仓库都**没有**记录 S1/S1M2 的 key（yis2014 的 `keys/KEY_MATERIAL_PUBLIC.md` 明确写"body payload key 未恢复"）。
3. 若日后能拿到任意一份 **S1 明文 program**（实机 dump 或他人提供），就可用它当已知明文 oracle，反推 S1 是否只是换 key、算法是否相同——那时移植才真正开始。

---

## 8. 一句话总结

> 这个项目的"绕过签名验证"不是破解 ECDSA，而是**让 verifier 不被调用**：在 `03_program.bin` 的 `0x068C704E` 把 `beq`（目标 `0x068C7094`，刚好是"关掉逐组件 SHA"那 4 字节）改成 `b`（目标 `0x068C7098`），于是每次更新都无条件跳过 ECDSA 验签块、同时保留逐组件 SHA-256 + 容器 CRC32。签名字段原样留在包里但已无人校验，SHA/CRC 由打包器按改后内容重算，属于自洽性检查而非真实性证明。首次安装靠外部工具在 RAM 里把同一个全局开关置 1 来完成一次"合法"更新。

补两句 2026-11-29 当天的进展：① 组件密文就是 **5 轮 AES-128-CBC**（key 见 §2.5），纯 Python 实现能把官方 `program` 解到逐字节哈希吻合，macOS 黑盒工具可以不用了；② 同一套算法**解不开 DC-S1（MC892）的 V2.4 包**——S1 用的是另一把 key，这是移植 S1 目前唯一的硬卡点（详见 §7.6）。

---

## 9. 实机上怎么把 key 弄出来（2026-11-29 追加）

### 9.1 关键发现：key 是 program 里的明文常量表

在 S5 V2.9 已解密的 `program` 里，`0x070D5840` 起就是一张明文密钥表（前面是 "ThreadX SMP/Cortex-A7 …" 版本串，`0x070D5830` 是两个 `01 00 00 00` 标志 + 4 字节 0）：

| VA | 内容 | 说明 |
| --- | --- | --- |
| `0x070D5840` | `<16B S5 主固件 AES-5 key>` | **正文 AES-128 key**（就是解包用的那把） |
| `0x070D5850` | `<16B 附件 key 材料>` | 16 字节其它材料 |
| `0x070D5860` | `<镜头 key 素材 #1>` | 镜头 key 素材 #1 |
| `0x070D5870` | `<镜头 key 素材 #2>` | 镜头 key 素材 #2 |
| `0x070D5880` | `<镜头 key 素材 #3>` | 镜头 key 素材 #3 |
| `0x070D5890` | `<镜头 key 素材 #4>` | 镜头 key 素材 #4 |

AES 的 S 盒表在 `0x06F50454`（全 program 只有一处引用：`0x068C072C` 的字面量）。

这意味着：**只要拿到 S1 的 program，同一张表里的第一项就是 S1 的 key**；而"表在哪"可以用那几串 ASCII 当锚点（跨机型大概率共用同一套镜头 key 素材）。判定器现成：用 S1 官方包的系统组件 SHA-256 试解，对得上就是它。

### 9.2 取 program 的三条路（按成本排序）

1. **服务模式 USB 读内存（只读，首选）**：S5 的工程模式（驱动模式拨盘拨到单拍 + 按住 `PLAY` + `AF-ON` 开机）会枚举成 `VID 04DA / PID 2370`，其厂商协议支持**按 1 KiB 粒度读任意内存**——这就是 `LumiMod/s5-update-bypass` 的 `s5_unlock/s5_unlock_core.py` 用来读写 RAM 的那套：
   - 读帧 1030 字节：`p[0]=01 p[1]=00 p[2]=FF p[3]=5C`，`p[4:8]=addr`，`p[8:12]=addr+0x400`，`p[1028]=sum(p[1:1028])&0xFF`，`p[1029]=0`；控制传输 `0x40/0x00/wIndex=0` → 批量写 `EP 0x01` → `wIndex=1` → 读 1 字节（期望 `01`）→ `wIndex=1` → 读 1030 字节（`rx[3]==0x05`，校验和在 `rx[1028]`），数据 = `rx[4:1028]`。
   - 我已经把这套协议实现成只读工具 `tools/lumix_ram_dump.py`（`probe` / `dump` / `findkey` / `verify` 四个子命令），并用 S5 的 program 做过离线回放：`findkey --pkg …` 能自动把主固件密钥认出来（命中在 `0x070D5840`）。
   - 待验证的只有一件事：S1 是否也有同样的 04DA:2370 读能力。先 `probe` 粗扫（每 1 MiB 读 32 字节），看到代码窗口再 `dump`，16 MiB 大约 1.5–3 分钟。
2. **服务菜单 ROM/EEPROM 导出到 SD**：`Siegfried82/lumix-s1m2-research` 里对 S1M2 实测过服务菜单的 ROM 备份与 EEPROM 导出；S1 同代，按键组合不同但菜单可能同构。拿到镜像后在里搜 S 盒/锚点即可。
3. **拆机读闪存**：SPI NOR（25 系列）用 CH341A + SOP8 夹子，或 eMMC/NAND 走 ISP。最可靠，但要开壳，且有把机器搞坏的风险。

### 9.3 拿到 program 之后的流水线

```bash
python tools/lumix_ram_dump.py probe  --start 0x80000000 --end 0xA0000000 --step 0x100000
python tools/lumix_ram_dump.py dump   --start <code_win> --size 0x1000000 --out s1_program.bin --resume
python tools/lumix_ram_dump.py findkey --file s1_program.bin --base <code_win> --pkg S1___V24.bin --index 0
python tools/lumix_ram_dump.py verify --key <32hex> --pkg S1___V24.bin
```

`findkey` 会先按四串镜头 key 锚点取候选、再按 S 盒附近常量池取候选，然后直接拿官方包逐个判定，命中即打印地址与 key。

### 9.4 风险

- 工程模式下的读操作本身风险低（松下自己的诊断通道），但**地址瞎猜**、或误用写操作（`0x9C` 帧）会当场挂机；工程模式下没有正常关机路径，只能拔电池。
- 拆机读闪存若焊接不良，可能连恢复都做不到。
- 固件与密钥属版权/商业机密范畴：自己研究可以，别分发。

---

## 10. 2026-11-29 晚：DC-S1 实机服务模式实测记录

### 10.1 结论先行

- S1 的工程/服务模式 **USB 协议与 S5 基本同源，但数据端点不同**：S5 工具硬编码 `0x82`，在 S1 上那是 64 字节中断端点，**真正的批量 IN 是 `0x81`**。这一条是当天所有"读超时"的根因。
- 读帧不是 1024 字节，而是 **1 字节状态 + 1030 字节整帧**；少读 6 字节会把 OUT 管道堵死。
- 服务固件**每次上电只允许约 273 次读（约 270 KiB）**，之后 `[Errno 10060]`，`dev.reset()` 只能重枚举、救不回通信，必须拔电池重进服务模式。
- 已 dump 出 S1 的启动 rootfs（RAM `0x80400000`，2.95 MB squashfs/LZO），完整解出 181 个文件；其中 `bash`、`libc`、`dfs`、`lighttpd`、`cam.fcgi`、`MC892_allmenu.xml` 都能正常打开。
- **但这一层和 EEPROM 里都没有 S1 的 payload key**：`rfs1` 只是最小启动环境（大量二进制软链到 `/mnt/rfs2/...`），应用层在 **`rfs2`（12 MB，未 dump）**；`dfs` 是 EEPROM 读写工具，不是更新器。

### 10.2 协议要点（可直接复用）

```
控制 0x40/0x00/wIndex=0 → usleep 10~20ms → 写 EP 0x01（1030B）
 → usleep 30~50ms → 控制 0x40/0x00/wIndex=1 → 读 1 字节状态（期望 0x01）
 → 控制 0x40/0x00/wIndex=1 → 读 1030 字节
帧：p[0]=01 p[1]=00 p[2]=FF p[3]=5C p[4:8]=addr p[8:12]=addr+0x400
    p[1028]=sum(p[1:1028])&0xFF p[1029]=0
回复：rx[3]==0x05 rx[1028]==sum(rx[1:1028]) rx[1029]==0 数据=rx[4:1028]
```

写半字是 `0x9C`、16 字节帧（**当天没执行过**，风险自负）。

### 10.3 S1 的 RAM 地图（实测）

| 地址 | 内容 |
| --- | --- |
| `0x80000000` | ARM 引导代码（`c0000cf1 0000a0e3 …`） |
| `0x80000800` | DTB：`panasonic,pvc03v`、GIC `0x70001000`、PL011 `0x7f050000` 系列、SDHCI `0x7c300000` 系列；**无 memory 节点、无 bootargs** |
| `0x80400000` | **启动 rootfs（squashfs v4.0，LZO，2.95 MB，566 inode）** → 已 dump 并解包 |
| `0x80800000`–`0x853FFFFF` | 高熵数据（内核/页缓存/压缩内容），1 MiB 网格抽样未见 `MC892`/`panasonic`/AES S 盒 |
| `0x85400000` 以上 | 读出来全 `0xFF`（未映射），读到也不挂机 |
| `0x06280000` | 全 `0xFF`（S5 的 program 槽位在 S1 上未映射） |

### 10.4 为什么"服务模式 dump program"走不通

- 服务固件只把**自己的** 内核 + initramfs 放进内存；`program`（14.2 MB）是 NAND 里的加密组件，服务模式下并未加载/解密到 RAM。
- 想读 program 的明文，只有两条路：正常固件运行时读 RAM（服务模式同时不可用），或者从 NAND 读密文再用 key 解（又回到 key 问题）。
- 因此 2026-11-29 当天**没有**拿到 S1 的 key；`tools/lumix_ram_dump.py` 的 `probe/dump/findkey/verify` 保持可用，等有正确目标地址再跑。

### 10.5 当天产出的可复用件

| 文件 | 用途 |
| --- | --- |
| `tools/lumix_ram_dump.py` | 服务模式工具：`list / info / try / raw / probe / dump / findkey / verify`；自动发现 `bulk IN 0x81`；`raw` 用于诊断短帧 |
| `_scratch/sqfs.py` | squashfs v4（LZO）解析器：`SQ.read_file` 支持 fragment，`walk` 列树 |
| `_scratch/s1rfs1/` | S1 启动 rootfs 解包结果（181 文件，0 失败） |
| `_scratch/s1dump_resume.py` | 分块续传 dump（wedge 后需要人工重启相机） |
| `_scratch/scan_mem.py` | 1 MiB 网格扫 RAM 找 S 盒/机型串 |
| `机内导出/S1A.TXT·S1F.TXT·S1U.TXT` | 服务菜单 ROM BACKUP 导出的 3×128 KB EEPROM 镜像（非固件） |

### 10.6 若要继续，现实选项

1. **正常模式取 rfs2**：若能进 Linux shell（串口/SSH/调试口），`rfs2` 在运行时是明文的，直接 `dd` 即可；S1 的 DTB 里 PL011 `0x7F050000` 系列是现成线索。
2. **JTAG/拆机**：读 NAND 只能得到密文；读运行中的 DDR 才能得到明文，需要板级调试口。
3. **等明文 program 外流**：任何一份 S1 的明文 program / 已解密 rfs2 都能当 oracle，直接跑 `findkey` 定位 key 表。
4. **换目标**：S1 的 `rfs1` 与更新器结构已确认同源，若拿到 `rfs2` 里的更新器，才谈得上移植跳签；在那之前，S1 移植的卡点仍是 key。

---

## 11. 推断：原作者的明文 program / AES key 是怎么来的（2026-11-29 追加）

**一句话**：不是破解 ECDSA，也不是爆破 128 位 key，而是「服务模式抓 RAM 窗口 → 用官方包里的全零明文组件当已知明文 oracle → 在窗口里逐 16 字节扫出 key → 离线解密整包」。

### 11.1 仓库里能直接看到的证据

1. `tools/panasonic-aes5` 有三个模式：`--encrypt`、`--selftest`、**`--scan-window`**。其自检文案是 “NIST AES-128, **physical GM1** five-round block and substitution tables verified”，扫描文案是 “Scan requires a **16-byte to 16-MiB window and two exact 64-byte controls**”。
   → 5 轮 AES 变体的块/替代表来自 GM1（DMC-GM1）血统的既有逆向成果；key 是**用两对 64 字节已知明文/密文控制**在某个 ≤16 MiB 的窗口里扫出来的。
2. 构建链要求 `--dec-dir ../s5_v29_decrypted`：作者动手改之前，手上已经有一份**解密后的** S5 V2.9 组件。
3. `LumiMod/s5-update-bypass` 的 README 反过来引用 `../s5_v29_decrypted/验签开关验证.md` —— 这个明文工作区是团队既有资产，不是本仓库生成的。
4. S5 官方包里有**全零明文**组件（S1R2 报告：`history` 16,384 块里 16,353 块全零；`ipu_data`/`eep_*` 等也有零块），天然提供控制对；官方包本身可从松下官网下载。
5. `s5_unlock/s5_unlock_core.py` 里 `0x5C` 读 1 KiB / `0x9C` 写半字的原语齐全，且旁路工具要写的 `0x8631801A` 就在 program 的数据段里 —— **服务模式下 program 是驻留且可寻址的**，读它不需要拆机。

### 11.2 外部旁证

- `yis2014/Lumix_S5` 的 `keys/KEY_MATERIAL_PUBLIC.md`（我 2026-11-29 抓的原文）：
  - 镜头 key 素材是“**从主核运行时**读出来的”（物理地址 `0x08AB4E88` / `0x08AB4E98`，即 `WZdHXAXgu7Cn691V`、`ML/k5tjCr9zKjRfR`），并保留了 `dumps/keyregion.bin`、`dumps/keyregion_big.bin` 两个 “**raw capture windows**”；
  - 明说 “No body payload AES key has been recovered and validated”，且候选 key 是拿 “S5 body `program` **known-plaintext oracle**” 逐组合验的。
  → 方法论完全一致：**RAM 抓窗 + 已知明文 oracle 判 key**；他们没扫中，LumiMod 扫中了（所以有 `--scan-window` 这个模式）。
- `Siegfried82/lumix-s1m2-research` 反复强调他们的卡点是“**缺少完整 RAM 转储 / 设备侧任意地址读**”——反过来证明 S5 阵营把这一步做成了。
- 媒体对 LumX 项目的报道也提到：S5 时代软件层能拿到东西，S1M2 因为 49 个组件没有可信明文、缺完整 RAM dump，才转向拆机飞线。

### 11.3 备选路径（并列，但仓库证据更弱）

- **闪存拆机/飞线 dump**：如果更新器是“解密后写 NAND”，整片 NAND 镜像里 program 就是明文，key 表直接可见，连 oracle 都不需要。LumX 对 S1M2 正走这条路。但本仓库的工具是 `--scan-window`（面向 RAM 窗口）而不是 NAND 解析器，所以主路径更像服务模式抓 RAM。
- **内部泄露**：无法证伪，但 `panasonic-aes5` 是从 GM1 算法表出发写的自研工具，不像厂商内部工具。

### 11.4 反证（说明他们确实没走别的路）

- 重新打包后的 `loader1/2/3` 密文与官方逐字节一致（README 明说）→ key、IV、5 轮算法与官方完全一致，不是“近似算法”。
- `0x220` 的 64 字节签名在 base 与 patched 两包中**完全相同** → 他们没有换公钥自签（那是 yis2014 的 K2/K3 路线），只是让 verifier 不被调用。

### 11.5 对 S1 的可操作结论

同样的流水线在 S1 上缺的只有“一份含 key 的明文窗口”：
1. 若能拿到 S1 正常运行时的 RAM 捕获（串口/JTAG/调试口），直接用 S1 全零明文组件（`ipu_data`/`history`/`ninsho_db`…）当控制对，跑 `--scan-window` 等价实现；
2. 服务模式那条路我们已经验证：能读 1 KiB，但 program/rfs2 不驻留，所以读不到；
3. 拿到 key 后即可用 §2.5 的纯 Python 实现解包，再复刻两字节跳签（S1 明文中搜 `40 8B 01 28 D0 21`）。


## 12. DC-S1 服务模式 RAM 实测（2026-11-29）

### 12.1 读通道
- 端点：bulk OUT 0x01、**bulk IN 0x81**、interrupt 0x82（64B）。S5 工具硬编码 0x82，是早期超时的根因。
- 帧：1 字节状态 + 1030 字节整帧；时序 ctrl(0x40,0,0,wIndex=0) → 写 → ctrl(1) → 读状态 0x01 → **ctrl(1)** → 读 1030。
- "273 次/上电"的额度是假象：超时多为瞬时，重试/close+reopen 可恢复；稳定速率 14–21 块/秒（1 KiB/块）。
- USB3 线会让设备枚举为 bcdUSB 0x0310，用户换 USB2 线后为 0x0210，稳定性更好。

### 12.2 内存地图（服务模式）
| 物理地址 | 内容 |
| --- | --- |
| 0x80000000 | ARM 引导码（`c0000cf1 0000a0e3`） |
| 0x80000800 | DTB（panasonic,pvc03v；PL011 0x7F050000 系列；SDHCI 0x7C300000 系列） |
| 0x80400000 | rfs1 squashfs（2.95 MB，566 inode，181 文件） |
| 0x80700000 | rfs2 squashfs（9.32 MB，451 inode，378 文件） |
| 0x81052B68 | rfs2 结束 |
| 0x81200000 / 0x84000000 | 0xFF / 稀疏零 |
| 0x82000000 | 高熵数据（6.2 bit/byte，未识别） |
| 0x85400000 以上 | 0xFF |

### 12.3 rfs1/rfs2 内容结论
- rfs1 是最小启动环境：bash/init/libc、内核模块 3.18.18、`/etc/menuxml/MC892_allmenu.xml`、`/etc/www/cam.fcgi`、`/usr/pvc/bin/dfs`（内含疑似内嵌 squashfs 片段）。
- rfs2 是应用层：`/usr/pvc/bin/{psm,usbd,dlna,link,nws,picm,lvdp,cfx_apl,...}`、lighttpd、openssl、wpa_supplicant、MT6630 WiFi 固件。
- `etc/inittab` 有 `AMA0::respawn:/sbin/getty -L ttyAMA -s vt100` → **串口 console 存在**（PL011）。
- rfs2 由 `/dev/mtdblock1` 挂载（netstart 脚本），闪存里是明文 squashfs。
- **userspace 没有任何固件更新器、没有 /dev/mtd 访问**；psm 只有网络/DLNA/PTP-IP 功能。更新与验签和 S5 一样在 RTOS `program` 里。

### 12.4 关键否定结果
- 8 MB 服务模式 RAM 中：无 AES S 盒、无 ThreadX、无 UPD 容器字样、无 S5 镜头 key 串。
- 0x06280000（S5 program 槽）在 S1 未映射（全 0xFF）。
- 结论：**S1 的 program 在服务模式下不驻留主线内存**；要拿它的明文/key，只能走正常固件运行时的内存（串口 shell / NAND 读取）或硬件手段。

### 12.5 下一步
1. 串口：PL011 0x7F050000 系列 + `ttyAMA` getty，拆机接 3.3V TTL 115200 8N1。
2. 若拿到 shell：`cat /dev/mtdblock*`、挂载 rfs2、找 program 分区；用 S 盒/锚点扫 key，再 `tools/lumix_ram_dump.py verify`。
3. 可选：整片 DRAM（0x81060000–0x85400000，约 70 分钟）复核 program 是否驻留。
4. 备选：NAND/eMMC 芯片读取、JTAG。

### 12.6 整片 DRAM dump 结论（2026-11-29 夜间）
- 范围 0x81060000–0x85460000（70,909,952 B，69,248 块，0 失败，约 66 分钟）。
- 全片检索：无 AES S 盒、无 ThreadX、无 UPD 容器、无镜头 key 串、无 MC801；只有内核/模块/守护进程的 .rodata 与页缓存（rfs1 的一份副本在 0x82519000、lighttpd/menuxml 路径串、`ICC map area` 格式串等）。
- 结论：**服务模式下 program 完全不驻留主 DRAM**。program 只在正常固件运行时存在（与 Linux 并行/分核），因此只能从正常模式取：UART shell 读 `/dev/mtdblock*`，或拆芯片读 NAND。
- 已确认闪存里是明文 squashfs（rfs1/rfs2 从 mtd 挂载、可读），所以 program 分区大概率也是明文，直接含 key 表。

### 12.7 服务模式地址空间全图（2026-11-29 深夜）
| 物理地址 | 内容 |
| --- | --- |
| 0x00000000 | ARM 异常向量表（`ea000012` 等），内核低端内存 |
| 0x04000000–0x1C000000 | 0xFF |
| 0x20000000–0x203A0000 | 高熵（6.4–6.7 bit/byte）、无任何 magic/字符串/文件系统结构，疑似加密或压缩的子系统镜像 |
| 0x24000000–0x7F000000 | 0xFF / 0x00 |
| 0x80000000–0x85460000 | Linux DRAM：引导码、DTB、rfs1、rfs2、内核/守护进程 |
| 0x85460000–0xE0000000 | 0xFF |
- `p[2]` 空间选择字节被固件忽略（0x00–0xFF 全部返回同一份数据）；0x5B/0x5D/0x5E/0x9C 等兄弟 opcode 一发出就卡死服务固件（只能拔电池）。
- 结论：**服务模式可读范围内没有 program 明文、没有 key 表**；0x20000000 的高熵区没有可用结构。取 program 只能走正常模式（UART shell 读 `/dev/mtdblock*`）或 NAND 芯片直读。

### 13. 上游项目 LumiMod/Luminol 的关键情报（2026-11-30 凌晨）
来源：`LumiMod/Luminol` 的 `docs/S5_HARDWARE_AND_FIRMWARE_ARCH.md`（32 KB，已存 `_scratch/S5_ARCH.md`）。S1 的 DTB 是 `panasonic,pvc03v`，与 S5 同 SoC，所以该文档的内存地图对 S1 同样有参考价值。
1. **服务模式跑的就是 RTOS program**：`03_program.bin` 常驻 `0x06280000..0x07267000`（15.90 MiB），非缓存别名 `0x86280000`；`.data` 在 `0x0631801A` 附近（RAM 验签开关），`.data` 初始镜像 `0x070879B8..0x070DC95C`，尾部 `0x070DC95C..0x07267000` 是 1.54 MiB 全 0xFF 空洞。
2. **服务模式入口**：RTOS `uiTSK001`（`0x063C88AE`）在 `0x063C8BE2` 检测按键，通道 3 = 单拍 + AF-ON + PLAY → 置 `*(u16*)0x062B5C26 = 2`；通道 4 = 自拍 + AF-ON + PLAY + SD 卡 → 盲刷。
3. **休眠保活**：电源开关走 `0x0644F9BE`（`s5_fw_power_off_dram_sleep`）→ LPDDR4 Self-Refresh，置 SRAM `0x70029CF4=1`；下次开机 ~0.4s 跳过 NAND 重读，`crt0` 只重建 `0x08A67000+`，**`0x06280000..0x07267000` 完整保留**。→ 正常模式休眠后再进服务模式，program 应仍在 RAM。
4. **服务模式空闲 4–7 分钟自动关机**（`0x5C` 1 KiB 读约 250 KB/s，`0x9C` 半字写约 2 ms/次）。
5. **S1 的 program 基址未知**：`0x06280000` 读出来是 0xFF；需要扫 `0x0–0x08000000`（1 MiB 步长）找基址，再按 `.data`/S 盒/镜头 key 锚点定位 key 表。
6. 网络服务版本：lighttpd 1.4.45、hostapd 2.5-devel、wpa_supplicant 2.5/2.6 时代、DLNA/psm/mtkbt 自研；内核 3.18.18（2015），Dirty COW 等 LPE 可用，但需要先有代码执行入口（正常模式 WiFi/HTTP）。
7. 服务模式 `0x20000000` 的 4 MB 高熵区：无 magic、zlib/lzma 解不开，疑似加密/不透明 DMA，无可用结构。
8. 用户明确：**不拆机**。所以路线限定为：服务模式 RAM 读（找 program 基址）→ 或正常模式 WiFi/HTTP 漏洞链（lighttpd/wpa_supplicant/Bluetooth）。
9. 待办：相机进服务模式后跑 `_scratch/scan_full.py 0x00000000 0x08000000 0x100000`（30 秒内）；找到 program 基址后 dump `.data` 区（`基址+0x5C0000..基址+0x660000`），用 `WZdHXAXgu7Cn691V`/`ML/k5tjCr9zKjRfR` 锚点取 key，`tools/lumix_ram_dump.py verify --pkg S1___V24.bin` 验证。
