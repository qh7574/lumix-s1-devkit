# S1 原厂机身输入字节审计

## 范围和复跑

只读对象为 `_scratch/s1_plain/03_program.bin`，装载 VA 基址 `0x00130000`，大小 14,811,136 bytes，SHA-256 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`。文件偏移按 `VA - 0x00130000` 计算。本次没有启动 VM、访问 QMP/GDB、改写固件或 guest 状态；用 Python `struct` 解析小端表，并用已安装的 Capstone ARM Thumb 解码局部指令。

从仓库根目录复跑：

```sh
python3 -B tools/s1_explore/audit_body_inputs.py
```

脚本核对固定 SHA，不写文件；SHA 不匹配时会停止。完整解析输出在命令 stdout。

## 两个“键名表”冲突的来源

`0x00C3AAB4`（文件偏移 `0x00B0AAB4`）才是程序中按 8 字节对齐的 `{mask:u32, name_pointer:u32}` 记录序列。目标字节例如：

| VA | 文件偏移 | 原始 bytes | 解读 |
|---|---:|---|---|
| `0x00C3AAEC` | `0x00B0AAEC` | `10 00 00 00 53 36 DA 00` | mask `0x10`, ptr `0x00DA3653`, 字符串 `KEY_CENTER` |
| `0x00C3AB0C` | `0x00B0AB0C` | `00 01 00 00 0E 34 DA 00` | mask `0x100`, ptr `0x00DA340E`, `KEY_SHUTTER_HALF` |
| `0x00C3AB14` | `0x00B0AB14` | `00 02 00 00 B7 34 DA 00` | mask `0x200`, ptr `0x00DA34B7`, `KEY_SHUTTER_FULL` |

当前二进制中 `0x00C3AAB4` 的字面量命中位于 `0x0040D240`，与 `_scratch/s1-input-evidence.disasm.txt` 的原厂 CLI 扫描一致：它从该基址按 `index << 3` 取每条记录的名称指针。字面量搜索未找到 `0x00C3AAD0`；这只说明没有该值的直接小端指针，不排除通过计算形成地址。

`0x00C3AAD0`（文件偏移 `0x00B0AAD0`）不是另一张独立表的记录边界，而是 `0x00C3AAB4 + 0x1c`，正好落在第 3 条 `KEY_UP` 记录的名称指针字段。把这里强行按 `{name_pointer, next_u32}` 读，会把下一条记录的 mask 配给当前名称：

- `0x00C3AAD0`: ptr=`0x00DA3602` (`KEY_UP`)，紧邻后续 word=`0x8`（实际属于下一记录 `KEY_DOWN`）。
- `0x00C3AAF0`: ptr=`0x00DA3653` (`KEY_CENTER`)，紧邻后续 word=`0x20`（实际属于下一记录 `KEY_PLAY`）。
- `0x00C3AAEC` 才是中心键的完整对齐记录：mask=`0x10`, ptr=`0x00DA3653`。

因此文档从 `0xC3AAD0` 开始按 `{pointer,mask}` 解释，所得 `KEY_CENTER=0x20`、`KEY_RIGHT=0x10` 等是错位配对。它与 `0xC3AAB4` 的记录字节重叠，不能作为版本差异或独立复制表的证据。`lumix-s1-mod/registry/mc892_v24.json` 声明的 program SHA 与目标文件相同；没有发现支持相关输入代码来自另一版本的哈希证据。

## CENTER 原始和逻辑位

`0x002E35E4`（文件偏移 `0x001B35E4`）的 literal 在 `0x002E3680`，值 `0x7F082814`。局部代码以 halfword 读该 MMIO，检查 bit 4；bit 4 清时先置 raw `0x1000`。对应 Thumb 字节：`0x2E35EA: 12 88` (`ldrh r2,[r2]`)、`0x2E35EC: D2 06`、`0x2E35F0: 41 F2 00 00` (`movw r0,#0x1000`)。

converter `0x002E1B1A` 遍历运行时指针 `0x026D7B84` 指向的 27 组 `(raw,converted)`，并 OR 匹配的第二个 word。目标文件中的源表候选位于 VA `0x00DDCC48`（文件偏移 `0x00CACC48`），第 8 项在 `0x00DDCC88`，字节 `00 10 00 00 10 00 00 00`，即 `0x1000 -> 0x10`。这和对齐的名称记录 `KEY_CENTER=0x10` 相符。已有 `_scratch/s1-input-evidence.json` 另记录运行时该 raw→logical 关系动态成立；本脚本本轮只复验静态源字节，没有重做该运行时观察或证明初始化散布来源。

## `0x7F081038` 与快门位

扫描代码在 `0x002E2A6C` 读 literal `0x7F08106C`，减 `0x6c` 得基址 `0x7F081000`。`0x002E2A90` 的 halfword load `B8 F8 38 00` 因而访问 `0x7F081038`；接着 `UBFX #4` 和 `EOR #1`，即 bit 4 清时产生有效的 1。该结果在 `0x002E2AAE` (`41 EA 40 01`, `orr.w r1,r1,r0,lsl #1`) 贡献 raw source bit `0x2`。目标文件转换源表 `0x00DDCC50` 为 `0x2 -> 0x200`，而对齐名称记录 `0x00C3AB14` 将 `0x200` 命名为 `KEY_SHUTTER_FULL`。

同一扫描上下文先读 `0x7F08103C`：`0x002E2A76` 的 `LDRH.W [r8,#0x3c]`、`0x002E2A82` 的 `UBFX bit4` 不反相，经 `0x002E2526` 去抖后保存在 `[sp+0x18]`。`0x002E2AA8` 取回该值，`0x002E2AAE` (`41 EA 40 01`) 以未移位值合入累积 mask，因此 pad bit4 高产生 raw source bit `0x1`。转换表 `0x00DDCC48` 首项 `0x1 -> 0x100`，对齐键名记录 `0x00C3AB0C` 为 `KEY_SHUTTER_HALF`。所以目标字节静态候选为 `0x7F08103C` bit4 high = HALF。

`0x7F081038` 则是独立路径：bit4 经 `EOR #1` 反相后送入 `0x002E24B4`，在 `0x002E2AAE` 左移一位合入 raw `0x2`，转换为 `0x200`，由 `0x00C3AB14` 命名为 `KEY_SHUTTER_FULL`。这与 `lumix-s1-mod/s1_input_map.py` 中把 GPIO list index 3 / `0x7F081038` 标作 half 冲突，静态证据支持 half 为相邻 pad `0x7F08103C`。两条地址/位链是代码推导，不是对实体开关电平的动态测量。

## ADC 扫描与证据边界

`0x002E2830` 扫描器先调用 ADC helper `0x0027660C` 读取 bank 0 的 12 路；随后通过 `0x002E2810` 设置 `r0=0x14`、`r1=7`，读取原厂 ADC 全局通道 20–26；再直接设置 `r0=0x1b`、`r1=4` 读取通道 27–30。`r5` 被设为 buffer `0x02A6ACDC - 0x18 = 0x02A6ACC4`，`0x002E2924` 读 `[r5,#0x1a] = 0x02A6ACDE`，即 ch21 的 halfword，并传给 `0x002E35E4`。故 ADC1 ch21（本地 bank1/ch1）确实进入该 helper。

`s1_input_map.py` 的 ADC 键名仍按旧 `KEY_NAMES` 对照表取名。把它记录的数值产生的 raw mask 经目标 converter pairs、再经对齐 `C3AAB4` 名称记录投影，候选如下。下表是名称校正投影；除 ch21 helper 分支外，不代表重新动态验证样值。

| V2.40 旧候选/输入 | raw source mask | converter 输出 | 对齐 `C3AAB4` 名称 |
|---|---:|---:|---|
| ADC1 ch26=240（旧标 PLAY） | `0x800` | `0x40` | `KEY_DISPLAY` |
| ADC1 ch26=900（旧标 DISPLAY） | `0x80` | `0x80` | `KEY_DELETE` |
| ADC1 ch20=387（旧标 CENTER） | `0x100` | `0x20` | `KEY_PLAY` |
| ADC1 ch20=0（旧标 Q_MENU） | `0x4000` | `0x4000` | `KEY_LCD_EVF` |
| ADC1 ch20=184（旧标 FUNCTION_3） | `0x200000` | `0x400000` | `KEY_FUNCTION_4` |
| ADC1 ch21=0（旧标 FUNCTION_2） | `0x100000` | `0x200000` | `KEY_FUNCTION_3` |
| ADC1 ch21=128..240（旧标 SHUTTER_FULL） | `0x2000` | `0x800` | `KEY_MOVIE` |
| ADC2 ch27=0 / 387 / 602 / 184（旧方向梯形码 `0x8/0x10/0x20/0x40`） | same | `0x4/0x8/0x2/0x1` | `KEY_UP` / `KEY_DOWN` / `KEY_RIGHT` / `KEY_LEFT`；最后一项另有同mask拨轮别名，旋钮标签仍未知 |
| ADC1 ch26 的 pad gate active-low | `0x400` | `0x400` | `KEY_AF_AE_LOCK` |

ch21=128..240 的原厂路径是：`0x002E2924` 取 buffer halfword `0x02A6ACDE`；`0x002E35E4..0x002E360C` 在 `[0x80,0xF0]` 返回 raw `0x2000`；`0x00DDCCB8` 的 converter pair 为 `0x2000 -> 0x800`；对齐名称表记录 `0x00C3AB1C` 是 mask `0x800`, `KEY_MOVIE`。这支持 MOVIE 候选，不支持把该梯形样值称为 HALF 或 FULL。ch21=0 在 helper 的 `sample<=0x38` 分支置 raw `0x100000`；pair `0x00DDCD00` 转为 `0x200000`，对齐名称是 `KEY_FUNCTION_3`。原表另含一些非 `KEY_*` 的相同mask别名；脚本保留这些别名，但表中主候选只列正式 `KEY_*` 名称，不据此认领拨轮、grip 或 joystick 功能。

GPIO `0x7F081038` 扫描静态链单独得到 FULL 候选，不与 ADC ch21 混成同一个输入源。mode、drive、selector 及 rotary 的 numeric label 本次不按错位名称表推断，仍标 unknown；输入控制名称目前是固件字节链上的静态候选，不是新动态/实体按键观察。

## 结论状态

- **已由目标字节确认**：`C3AAB4` 的 CENTER 名称记录为 mask `0x10`；`C3AAD0` 是该记录序列内部的错位起点，读成 `CENTER=0x20` 来自将后继 mask 配给当前名字。
- **已由目标静态代码与内嵌表支持**：CENTER GPIO raw `0x1000` 转换为 `0x10`；GPIO `0x7F081038` 的候选链指向 shutter-full `0x200`。
- **不是固件版本差异证据**：V2.40 registry SHA 等于目标 SHA。
- **尚未独立验证**：当前 runtime 的 table copy/scatter；HALF GPIO 候选及 ADC/GPIO 映射的 QMP 或实体机行为。
- **HALF 静态来源候选已追到**：`0x7F08103C` bit4 high 经 `0x2E2526` 去抖产生 raw `0x1`，转换为 logical `0x100` (`KEY_SHUTTER_HALF`)；本轮未实际驱动该 GPIO。
- **已静态追到**：ADC1 ch21=128–240 在目标字节链中转换为 `KEY_MOVIE`，不是 HALF 或 FULL；GPIO `0x7F081038` 的字节链候选是 FULL。mode、drive、selector 与 rotary 标签保持 unknown。
