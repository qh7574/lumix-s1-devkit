# S1 QEMU 续接交接：真实固件启动链（2026-12-02）

## 用户意图和停机要求

用户明确：最后需要 **S1 的固件在 QEMU 里面完整跑起来，以便验证自定义固件**。主机 GUI、跑通 ARM 诊断小程序、像素测试或静态报告都不是最终完成。总体移植方向仍是 NAND 永久底座 + SD 卡插件。

用户随后要求“在下个安全点交接，然后取消目标停下来，交给下一个 agent 继续”。本会话已暂停自动 goal，activation 已 disarmed；auto-wake 已确认 disabled。不得将本次交接理解为授权本会话继续推进后继模型。下一位 agent 等用户明确继续，再恢复目标或新建目标。

**已到安全交接点并停止。** 源码修改完整保留；18点扫描自然执行通过。完整扩展回归最终exit1，原因是新增跨bank负例中的GDB RSP单步超时，未完成全部STR验收；不是通过，也不是本次停机请求杀掉测试。无QEMU残留，自动目标paused/disarmed，auto-wake disabled。下一位先处理这次超时并补齐回归，再扩后继309。

## 环境、约束与版本状态

- 工作区：`E:/Project/S1`，WSL 对应 `/mnt/e/Project/S1`。
- Windows Python：`py` 可用，Python3.14 + stdlib Tk；WSL 发行版 `Ubuntu-24.04`，调用需要 `-u root`。
- 研究 QEMU：`/root/s1/qemu-install/bin/qemu-system-arm`；已存在的构建树 `/root/s1/qemu-src`。维护源在 `_scratch/qemu_harness/`，`build.sh` 会补丁/复制再构建。
- 现有架构参数：`-M s5-rtos -cpu cortex-a7 -m 512M -smp 4 -accel tcg,thread=single`。
- 所有新增临时脚本、报告、镜像、截图都放工作区 `_scratch/`；不得把临时内容加入版本管理。
- 本地仓库 `main`，HEAD 仍为 `5d0b421 Record local S1 source and documentation baseline`，没有提交本轮变更，没有推送。Windows Git 需使用单次 `git -c safe.directory=E:/Project/S1 ...`，本轮没有更改全局 Git 配置。
- 接手时已有7个 tracked 修改：`record_boot_model.py`、`static-loader2-next-phy-findings.md`、`s1_boot_phy.h`、`s1_boot_remap_test.py`、`s1nand_machines.py`、`notes/s1-qemu-firmware.md`、根 `交接文档-2.md`。必须保留这些累计成果，不得整体 reset/revert。
- 原厂 loader/program 和标准/既有实验 NAND 不可覆盖。显式 fixture 不代表真实硬件校准；不得改 guest 指令、跳 PC、写 ready/mailbox 或预载 program 伪装自然执行。
- QEMU 运行/构建由一个主 agent 串行拥有，子 agent 不得另起 QEMU。证据 label 必须唯一；本轮 apply/verify 脚本有防重放断言，**不要直接再次运行同名脚本覆盖既有证据**。

## 接手基线与本轮成果

1. 先核对了 GUI：`py _scratch/smoke_gui_window.py` exit0，实际 Tk/QMP、frame-demo PC0x60、SRAM标记0x53314642、320×180 PhotoImage、暂停/继续/停止与MMIO读取拒绝均通过，无Tk回调异常。证据 `_scratch/s1-qemu-gui/ui-smoke/20261201-232103/verification.json`；截图 `controller.png` / `guest-frame-viewer.png` 经视觉检查控件完整、guest渐变像素可见。GUI reviewer 另跑4个单测全通过。
2. 用户澄清完整原厂固件目标后，已把主线转回 NAND loader2，未继续扩 GUI。
3. 接手时维护/实际构建/归档 `model-phy-post-mode0-340-result-fixture` 的 PHY header SHA256 一致：`cf409cc235b116dc79b7ceeda7c8da16e1060691ab89a100948ac4a5a7719ae2`。该基线已实际通过45C8整个函数，1A0=0被原算法接受为零delta，未生成新采样。
4. 最新旧边界 `_scratch/qemu-rtos/nand/boundary-phy-round308.json`：49CC新写7C3C0100=30800000，旧100=24000003、12C=7、1C8=85；49E4 r0=AAEEC。它与4750的首次308是独立请求。

### A. 首个独立 round308（已完整验证）

- 实现源修改：`s1_boot_phy.h` 新增 `cal_post340_step`，在显式 `S1_BOOT_PHY_CAL_FIXTURE=1`、bank3C、成功340来源和真实29个有序写之后，仅给49CC首85请求清bit28。
- 不放宽旧post308/post309 token；缺失/重排/额外同值/未知附近命令/手工底板/跨bank/重复请求均有真实STR负例。
- 运行脚本：`_scratch/apply_round308.py`（已执行勿重放）、`_scratch/verify_round308.sh`（已执行勿重放）。
- 证据 label：`phy-round308-first-fixture`；完整 build exit0、suite6/6、regression4/4、11个STR总结、三个NAND CRC/载荷/pages51+检查通过。
- 实际49E4/r0=0/r5=8。归档 `model-phy-round308-first-fixture` 已与实际构建源码一致；机器diff111行。

### B. 不写 guest 寄存器/内存的 native reset 复核（已验证）

`_scratch/probe_round308.py` 从原生四核复位开始，只预载原始loader1；不设置guest复位寄存器，不预载L2/L3/program。证据：

`_scratch/qemu-rtos/nand/bootlayout/run-phy-round308-second-boundary/verification.json`

- 首轮49E4/r0=0、10020800000、1C885；main CRC09f15c3f。
- 第二轮49CC/r5=9、1C895、旧10020800000；main CRCf2132b3b。
- 第二轮49E4/r0=AAEEC、10030800000；main CRC8fa2f1e5。
- 1AC/1D4/1A0均0、mailbox07070707、其他三核7B1001EC、0UNDEF。

### C. 有界18点扫描（自然执行通过；完整STR回归超时，尚未全验收）

- 静态原bin验证492C函数索引8..25，共18点；编码85,95,...,195。
- 新实现：header当前592行；新增 `cal_round_index/cal_round_step`，首85成功后每次必须依序出现结果selector0/6，再出现新setup `12C0/1C8编码/12C7/1C8编码`；仅允许9..25，25后丢弃来源。未知/缺序/额外写、重复或跳点会失效，不能靠恢复底板重新授权。
- 脚本：`_scratch/apply_round308_loop.py`（已执行）、`_scratch/verify_round308_loop.sh`（当前这轮）、`_scratch/probe_round308_loop.py`。
- label：`phy-round308-loop-fixture`。
- 已确认真实 native reset 执行18次308并清bit28，完整492C函数返回 **7B102AF8/r0=0**；最终1C8=**0x115**，1AC/1D4保持0。没有新生成采样数据，也未证明物理训练。
- 证据：`_scratch/qemu-rtos/nand/bootlayout/run-phy-round308-loop-native/verification.json`；原始dump及`observations.json`同目录；简洁log `native-phy-round308-loop-fixture.log`。
- 完整suite6/6与regression4/4通过；STR回归在第9个总结后，于test.py:761的跨bank负例执行emu.step时TimeoutError退出，整条pipeline exit1。没有报告模型assertion失败，但超时根因未解决，不能推断只是基础设施偶发问题。未执行到12组总结，未创建model-phy-round308-loop-fixture正式验收归档。

## 现在的真实阻塞：4BE0 内独立309

同一native probe在18点扫描之后独立捕获：

- **7B104D14 写前**：r0=7C3C、r1=100、r2=30900000、r5=0、r10=22。旧10020800000、12C0、1C8115、D0=0；main CRCe0a6dfd5/high ee987cea/param f423f4f0。
- **7B104D2C 等待返回**：r0=AAEEC，10030900000；main CRCfc014b02；high/param不变。
- 到写前的最后序列（真实trace5202..5207）：12C0、1C8115、D0=0960DC81/0、D0=0960E001/0。
- 此309不得借用4780原首次post309授权。当前模型故意不响应它。

### 下一位 agent 的最小下一步

1. 先读本文件最终安全点结论、最新模型归档、native verification，不必重跑GUI或旧PHY全部探索。
2. 读 `_scratch/phy-round-review/phy-loop-review.md`、`592-header-and-next309-handoff.md` 与 `.dis`，核对592行header状态。先分析并复现本次STR单步超时，不直接跳到后继模型；保留原失败log，改用新label输出。
3. 为扫描末轮25保留独立 terminal provenance，依序确认最后 `12C0/12C6` 结果读选择，再确认最终写回 `12C0/1C8115/12C7/1C8115`，再确认4BE0新增 `12C0/1C8115/D0=0960DC81/0/D0=0960E001/0`，只据已抓请求授权首4D14-309。不要只看100=208和1C8=115就ACK。
4. 真实通过首个4D2C/r0=0后再抓下一轮309。静态r5范围本次是0..21，共22次；后续D0=0960E001|(index<<4)，每轮309后80A0=10000000/0/10000000，结果读取selector0/6。新增请求必须以动态证据核验。
5. 静态4BE0两6bit字段仍abs差/min/tie；1C0[21:20]作为共同跳过条件。零数据22个tie得到索引11，预期新8360命令 **FF000B0E**。当前白名单只有FF00060E，不能泛化所有0E；应等动态捕获后独立验收（4E50等待、4E54返回）。函数内没有110/340。
6. 后继成功会8364 W1C、将两lane的1C8清bit0（115→114）、D0=03C0DC01/0，4ED4 r0=0返回2B0C；更远的2B44又是另一308，尚未自然到达。

### 当前 review 提醒

- 独立review未发现592行round_next的off-by-one或来源复用漏洞：8→9→...→25→0；bool与index快照在失效前计算，offset100 invalidate后只从本次合法请求恢复；不设旧post308 token。
- 末轮当前立即丢来源是保守行为；下一扩展必须新增terminal状态并测试终端正确/缺失/错值/提前写回，不能直接添一个无约束done。
- 1AC/1D4仍为普通backing，cal_invalidate不清它们；现有gate未要求它们为0。不能宣称模型只允许零数据路径。若将后继FSM限定为当前验证的零结果路径，应新增污染/重跑负例或正确处理非零结果分支。
- 完整STR自测很慢（数十分钟量级），不是卡住。每STR6个同步RSP往返，旧代码无固定sleep且已关ACK；不要随意更改通用GDB协议。可另行设计仅自测的批量真实STR RAM stub，但本轮未实现/运行。

## L3 / program 后续风险（仍未动态完成）

- 原始loader2文件38912B，SHA256 `e07145ab4ed2b74447ea461b19ce2a7febb664473cdf2337034ff3baeb694e70`；body文件0x1800→VA7B100000。
- 详见 `_scratch/qemu-rtos/nand/static-loader3-findings.md` 和 `_scratch/phy-round-review/l3-next-acceptance.md`。DDR/L2总体尚未返回、自然L3/program仍未证明。
- L3实验布局 `bootlayout/s1-nand-bootlayout-l3p27.bin` CRC0667af65，L3放page27..50，但当前C9/BBT/OOB metadata不自洽；CRC/payload/pages51+检查不校验这些语义。
- C9在page50，spare c9ff4000ff02ffff给上界64、主/备BBT页128/16320；页128/192 OOB全FF，program marker59但logical indexFFFF。backup16320使起块256>64，可导致0块加载却返回成功。
- 不可看到0x130004就宣称program自然加载；必须在交接前把RAM `[0x130000,0x130000+0xE20000)` 与原 `03_program.bin` 全量字节/哈希匹配。
- metadata实验只能创建新镜像，保留标准/现有实验镜像及全部loader/program bytes。review认为page128/192与L3页27..50及program块4..116不重叠；最小扫描上界117比旧猜146更紧。只读校验草稿 `_scratch/phy-round-review/validate_l3_metadata_candidate.py` **未经执行**，未生成任何新镜像。

## GUI 留存及已知非主线缺口

- 启动：`py tools/s1_qemu_gui/launcher.py` 或 `py -m tools.s1_qemu_gui`；双击`tools/s1_qemu_gui/start.cmd`也可。
- 图形测试只有显式custom-test raw ARM reset blob；帧查看器用明确guest RAM地址/布局，不能称S1显示ABI。
- 已知小缺陷：Tk close在主线程同步等待session.close，慢QMP/启动握手时关闭会卡到超时；未修，未证明残留进程。不要为了此小问题再次偏离完整固件主线。

## 常用命令与保护点

```text
wsl -d Ubuntu-24.04 -u root --exec bash /mnt/e/Project/S1/_scratch/qemu_harness/build.sh
wsl -d Ubuntu-24.04 -u root --exec python3 /mnt/e/Project/S1/_scratch/qemu_harness/run_suite.py --tier all
```

完整fixture自测需显式 `S1_BOOT_PHY_CAL_FIXTURE=1`；native probe会清除继承S1变量并自设最小环境，NAND写入关闭。当前脚本/label不能重放；需要复现时复制到新的 `_scratch` 脚本、使用新证据目录。Python在Windows写维护源要注意newline转换；本轮两份维护源为CRLF，`git diff --check`默认把CR报trailing whitespace，使用 `git -c core.whitespace=cr-at-eol diff --check` 已通过。不要为此无差别重格式化全部历史修改。

## 最终安全点回执

最终回执：`_scratch/qemu-rtos/nand/handoff-phy-round308-loop-fixture.json`，收尾校验脚本exit0。

- 完整模型验收状态：**未通过/未完成**，pipeline exit1；`remap-selftest-phy-round308-loop-fixture.log:16-40` 记录test.py:761→696→35→mmio_write→emu.step→RSP.recv→TimeoutError。保留9个既有PASS总结；不得宣称12组通过。发出job_kill时工具报告任务已自行结束，因此不将超时记为人为取消。
- build成功、suite6/6、regression4/4、native18点完整函数返回成功。收尾只读NAND校验再次通过：5cc039aa/7c059951/0667af65及payload/pages51+保持。没有新启动QEMU测试。
- 当前源码及失败运行日志已冻结到 `_scratch/qemu-rtos/nand/handoff-model-phy-round308-loop-unsealed/`；其名称明确unsealed，**不是**正式model验收归档。其中有两份维护源、build/suite/native/selftest log、增量diff、失败VM的cmdline/stderr/gdb-console、closing-nand-check及handoff-receipt。
- `s1_boot_phy.h`：592行、26103字节、SHA256 `1cd3d705655ee7fe7e62c3a799eeafe35f951a2e788a6109b558e39e4272f696`；维护/已安装构建源/交接快照完全一致。
- `s1_boot_remap_test.py`：1040行、52865字节、SHA256 `30742af05e9dcb53f19935856e612a563e1feb0e1cd2fb156aed5c99cd8f3a2d`；维护/交接快照一致。
- 临时脚本/报告/快照已用git check-ignore确认被忽略。没有commit、push或重置其他修改。CRLF感知的git diff --check通过。
- 已确认QEMU进程为0；两位子agent已结束；自动目标paused、activation disarmed、auto-wake disabled。用户要求安全点停机已执行，本会话不再继续固件推进。

给下一位的简短启动词：先读取本交接、unsealed receipt和失败selftest log，核对592/1040行源码hash；先解决/复现跨bank负例中的RSP单步超时并补齐回归，再按独立terminal provenance推进4D14的309。不要重做GUI验收，不要将18点扫描PASS当成完整DDR/L2/L3/program/相机GUI完成。
