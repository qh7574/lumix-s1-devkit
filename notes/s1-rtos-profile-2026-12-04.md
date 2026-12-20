# S1 RTOS 板级 profile 验证记录（2026-12-04）

当前运行的原厂 RTOS 固件已经来自 S1。本分支将原来名为 `s5-rtos` 的 QEMU 板级配置拆出一个可显式选择的 `s1-rtos`，共享既有设备后端。它是 partial research machine；NAND 常驻 Stage-1 + SD 核心/插件仍是后续目标。

开发分支为 `s1-rtos-split`，起点 `9a3b0e9`，实现和首轮记录分别在 `60cdfce`、`f6dd72b`。隔离工作区为 `E:/Project/S1/_scratch/worktrees/s1-rtos-split`。原 main 的未提交成果保持；没有迁移默认启动入口，没有覆盖共享 QEMU 安装。

## 已实现的契约

| 选择 | 高低 RAM backing | 0x1f0000000 高内存 | 外设合成夹具 |
| --- | --- | --- | --- |
| `s5-rtos`，无两个兼容开关 | 低区与 0x80000000 高区别名 | 关闭 | 仍需显式启用 |
| `s5-rtos`，两个兼容开关为1 | 独立 | 128 MiB | 仍需显式启用 |
| `s1-rtos`，无两个兼容开关 | 独立 | 128 MiB | 仍需显式启用 |
| `s1-rtos`，两个兼容开关为0 | 仍独立 | 仍为128 MiB | 仍需显式启用 |

两个兼容开关是 `S1_SPLIT_HIGH_RAM` 和 `S1_LINUX_HIGHMEM`。机型保持四核 Cortex-A7、既有设备和实验容量设置，容量不代表真机物理 RAM。`ram-layout-json` 增加 profile、`high_alias.aliases_low` 和 `linux_highmem`，并保留 `physical_camera_capacity_verified=false`。其中 `backing_bytes` 仍为 `-m` 指定的基础 RAM 大小，不是独立高区和高内存的总分配字节数。

维护源码入口：

- [S1 QOM子机型](<../_scratch/qemu_harness/s1-rtos.c>)、[profile谓词](<../_scratch/qemu_harness/s1_rtos_profile.h>)。
- [补丁安装器](<../_scratch/qemu_harness/patch_qemu.py>)安装本地文件、Meson注册，并在公共后端使用两个profile谓词。
- [实际QEMU探针](<../_scratch/qemu_harness/s1_machine_profile_test.py>)每例清除继承的全部 `S1_*` 环境变量，只设置该例声明的值，私有拥有一个VM。
- [只读scene/modal合同](<../_scratch/qemu_harness/s1_checkpoint_contract.py>)和[6项行为测试](<../_scratch/qemu_harness/test_s1_checkpoint_contract.py>)。新swap计数不能代替场景语义。

## 二进制与输入身份

本次独立构建的 Linux/WSL QEMU 9.2.4 候选位于 [_scratch/s1-rtos-split/artifacts/qemu-system-arm](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/artifacts/qemu-system-arm>)，SHA256为：

```text
07fc9daa8ebaf37e76255b112a0c1dc13cc787982b4f271fd1710e31b920250a
```

独立构建使用项目临时区内的4 GiB ext4镜像；构建结束由trap卸载。两次应用补丁后关键文件hash相同，没有覆盖 `/root/s1/qemu-src/build*` 或 `/root/s1/qemu-install`。原构建的前后身份保持：scene22为 `7407a6aaba47fc9512a7d8d98ea43771a667681996c3fa653fc9c164408fa28d`，原output-fixture为 `f65d550ed5e5b409d85ff6fa45edac98d21e60082995def91b4f99d9adc2be81`。

候选构建时的关键源码SHA256：

| 文件 | SHA256 |
| --- | --- |
| `s1-rtos.c` | `5c717ffe2f9bddcbee2048354702d8f413a30db095b448e278811100bbceca63` |
| `s1_rtos_profile.h` | `2579a77be81c9e093c0d2d20deb5337910c08cae16f1f5c1c3f8f7f0f19de36a` |
| `patch_qemu.py` | `a1dd8715aa4c97ba567b467b1ee9041a7d6f1aba01919fedb5a34984f9eba19d` |
| 生成后的公共 `s5-rtos.c` | `8833d970812ab9609b8c10f0b2ae55069469e3f8d7b5ff08c46c6439b776da56` |

完整本地源码校验清单见 [final-source-hashes.txt](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/final-source-hashes.txt>)。原S1 program SHA256为 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`，原只读NAND为 `2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905`；native重放在program入口读回完整RAM，SHA与原program一致。

## 本轮验收结果

下表按各自的测试单位列示，不能把不同类型的计数相加成GUI通过率。

| 检查 | 结果 | 证据与范围 |
| --- | --- | --- |
| 原二进制对照 | S5两组40检查通过；S1两组unsupported machine type | [profile-red回执](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/profile-red/report.json>) |
| 新候选profile探针，审阅后复跑 | 4/4案例、86/86检查通过 | [profile-post-review回执](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/profile-post-review/report.json>)；真实ARM store验证三组低高地址隔离/别名、高内存首末端sentinel、四核、报告、默认夹具及输入/PCIe值。父环境刻意带入APU/frame变量仍被清理 |
| 主机单元套件，审阅后复跑 | 25/25通过 | [host-post-review日志](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/host-post-review.log>)，包括6项scene/modal门测试及新增相对二进制路径身份回归 |
| 临时重放配方定向检查，审阅修复后 | 4/4通过 | [recipe-post-review日志](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/recipe-post-review.log>)；异常后不运行027、辅助文件漂移拒绝、loader1漂移拒绝、正常输入在启动前记录身份。没有启动完整GUI重放 |
| NAND实际MMIO回归 | 6/6案例、102/102检查通过 | [两机型回执](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/nand-two-machine/report.json>)；每机型writable boot0、writable boot1、readonly boot0。program/AND、不可把0写回1、partial/OOB/BCH保留、reset、erase64及邻块隔离、越界不损坏、只读不变、所有输入hash保持 |
| 既有boot FIFO探针 | 两机型均通过 | [closeout回执](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/closeout-checks/report.json>)；每机型12/12完整quarter顺序及显式flush丢弃旧数据。沿用现有探针的ARM代码与断言，只指定私有输出、候选binary和机型 |
| 已有输出拒绝 | 通过，exit1 | sentinel和目录内容保持；没有启动新测试VM |
| 缺少二进制拒绝 | 通过，exit2 | 没有创建输出目录 |
| 启动失败处理 | 通过，exit1 | `/usr/bin/false`作为失败启动输入，四例均保存失败而不报告通过；原四个进程命令行和身份保持 |

NAND与boot结果验证现有研究模型，不证明真机NAND ECC、时序、磨损或完整SoC行为。没有运行会全局pkill的旧 `verify_gdb.sh` 或旧完整suite；历史IRQ park问题仍未修复。各私有NAND子进程已结束。

## GUI结果与迁移门槛

原027观察的85份证据/依赖已经封存在 [seal清单](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/seal/manifest.json>)，原scene2→0x1001、swaps6。视觉身份和RTC持久化没有得到验证。

原二进制独立重放在005报告 `0x31000002` / LR `0x56088f`，013后modal81，025等待编辑入口失败。新S1候选另一次重放执行完001..025，013/016/018严格语义门通过，原厂program身份正确，能到地区确认和日期编辑。026复现CENTER未释放失败；027释放重采样断言仍失败，raw/logical为0x10，scene2、save_gate0。完整结果与边界见 [closeout记录](<s1-qemu-closeout-2026-12-04.md>)及 [native原始回执](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/native-replay/replay-result.json>)。

因此目前仅保留显式候选。若继续GUI，应在新私有VM保持真实released电平，直到原采样/转换的可观测状态确认raw/logical已释放；单次断点不能替代完整扫描证明。没有通过强写modal、TCB、逻辑输入或保存门控绕过失败。新候选单次越过modal81不足以宣称其根因修复。

默认迁移仍需完成GUI稳定重复、视觉身份与RTC持久化验收。真实APU/DSP/GPU和NAND常驻底座/SD插件不在此次拆分实现内。

## 重现命令与保留现场约束

以下在WSL Ubuntu-24.04执行，从此隔离worktree出发；每次给探针一个全新的输出目录。原始大镜像和既有主机辅助库仍来自原根工作区，只读使用。

```bash
cd /mnt/e/Project/S1/_scratch/worktrees/s1-rtos-split
export TMPDIR="$PWD/_scratch/s1-rtos-split"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/mnt/e/Project/S1/_scratch:/mnt/e/Project/S1/_scratch/upstream/s5-emulator/display
QEMU="$PWD/_scratch/s1-rtos-split/artifacts/qemu-system-arm"
python3 -B -m unittest discover -s _scratch/qemu_harness -p 'test_*.py' -v
python3 -B _scratch/qemu_harness/s1_machine_profile_test.py \
  --qemu "$QEMU" --out "$PWD/_scratch/s1-rtos-split/profile-new-run"
```

原独立构建的精确执行入口保留为 [build-candidate.sh](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/build-candidate.sh>)，日志见 [build.log](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/build.log>)；入口在发现既有镜像时会拒绝重建。若确实需要重新编译，应将脚本副本的 `BASE` 指向本项目 `_scratch` 下一个全新目录，其余 `HARNESS`、`UPSTREAM`、只读 `ORIGINAL` 和构建参数保持；不清理/复用现有镜像，不覆盖原构建。本次已编译的关键命令为：

```bash
python3 -B "$HARNESS/patch_qemu.py" "$MOUNT/source" --upstream "$UPSTREAM"
# 在同一隔离source再应用一次，核对关键文件hash一致后：
cd "$MOUNT/source"
./configure --target-list=arm-softmmu --prefix="$BASE/uninstalled" \
  --without-default-features --disable-werror --disable-docs --disable-tools \
  --disable-guest-agent --disable-slirp --disable-vhost-user --disable-tcg-interpreter
ninja -C build -j8 qemu-system-arm
# 没有运行install；仅将候选复制到独占artifacts。
```

本轮私有NAND、boot和拒绝路径的精确调用保留在 [nand_two_machine.py](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/nand_two_machine.py>)与 [closeout_checks.py](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/closeout_checks.py>)。二者使用独占输出且拒绝重复目录；原目录存在时不可直接重跑。原厂链重放入口 [checkpoint_work.py](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/checkpoint_work.py>)只创建私有VM，调用形式为：

```bash
python3 -B _scratch/s1-rtos-split/checkpoint_work.py replay \
  --machine s1-rtos --qemu "$QEMU" \
  --out "$PWD/_scratch/s1-rtos-split/native-replay-new-run"
```

重放会显式保留封存的PHY/APU、UART、frame/display输入夹具，不代表硬件默认启动通过。它还依赖原root的辅助模块与封存请求，不能在缺少这些输入时声称可直接复现。禁止把原现场启动器原样运行到其硬编码输出。

原scene22控制器/QEMU为PID2241/2242，原native-swap为21310/21311。测试不连接这些现场的GDB/QMP，不提交controller命令，不重启或停止它们。最终只读复核 [final-preservation.json](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/final-preservation.json>) 确认四个原进程存活且命令行匹配封存，program/NAND/两原build及候选hash保持，记录的私有测试PID已结束、构建镜像未挂载。所有临时脚本/报告/镜像留在当前项目的 `_scratch` 并保持ignored，维护源码和说明才进入Git。

## 审阅状态与本轮决策

一次全新上下文的整分支只读审阅现已完成，范围为 `9a3b0e9..4db7473`、全部12个变更文件及文档引用的临时配方，模型为 `xinchi/gpt-6.1-sol`。先前失败派发不计入有效审阅；本次一次性headless运行进程exit0、`final.reason.kind=completed`，报告实际正文8584字符，见 [完整报告](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/review-referenced-final.md>)和 [完成回执](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/review-referenced-summary.json>)。临时overlay只在进程内引用现有provider配置，没有复制密钥或修改保存的profile，前后配置hash一致。

原始判定是 **With fixes：0 Critical、3 Important、1 Minor**。独立审阅未发现明确的RAM布局实现回归。以下按实际后果保留三项Important分级，并在单次修复pass中完成；没有另派第二轮审阅，后续结论来自回归验证。

| 发现 | 修复及RED→GREEN证据 |
| --- | --- |
| I1：相对二进制路径可能运行PATH中的同名文件，却报告本地候选hash | [探针](<../_scratch/qemu_harness/s1_machine_profile_test.py>)在参数检查、hash与启动前统一resolve绝对路径。[维护回归测试](<../_scratch/qemu_harness/test_s1_machine_profile_test.py>)实际启动两份有区分标记的退出桩：RED四次均为decoy，GREEN四次均为本地candidate；不启动QEMU。旧86/86运行使用绝对路径，没有证据受该问题影响。 |
| I2：026恢复守卫把任何AssertionError加release文件存在当作可继续 | [临时配方](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/checkpoint_work.py>)删除该恢复分支，任何请求异常均保存`ok=false`、异常和可观察部分状态后终止。`test_failed_release_context_never_runs_request027`以未完成VFP恢复记录复现RED：旧代码实际执行027；GREEN不执行027且保留失败。后续到027须先让026自然成功，或另行诊断并提出明确、已验证的恢复阶段。 |
| I3：只校验封存副本，未绑定实际辅助模块和loader1 | 同一配方在启动前核对25份实际辅助源文件与原seal，加入[补充输入pin](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/replay-inputs.json>)的loader1，并在每条请求前重新核对、将路径/hash写入结果。RED中修改live helper或loader仍可到启动哨点；GREEN在哨点前拒绝，并保留input-preflight失败回执；正常输入会在启动前记录身份。 |

I2/I3的配方及其[4项定向检查](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/test_review_recipe.py>)按原计划保留在ignored临时区，不新增共享启动入口。源码与补充pin的本轮身份见 [post-review-source-hashes](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/post-review-source-hashes.txt>)；原seal、旧GUI失败回执未修改。实际25份辅助源当前与封存一致，见 [只读输入审计](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/review-live-input-audit.json>)。本轮补记的loader1 SHA256为 `4913f493636ed435d185ca3e5bea7a49eec28195606c99845d38ec68d91ccc5b`；这是后续重放约束，不能倒推旧运行已核验相同loader1身份。

修复后的完整主机套件25/25、配方4/4、实际profile4/4案例86/86通过，精确入口见 [post-review-verify](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/post-review-verify.sh>)。QEMU C源码与候选binary没有变化，因此不重做构建、NAND或boot。没有重跑完整GUI，也不将这些主机安全检查称作GUI027修复。

**Deferred minor M1：** S5新增报告字段尚未逐项断言，两个兼容开关也未覆盖各自单独为1的组合。当前代码的两个谓词与已读S5回执均正确，故保留为Minor覆盖建议，未加入本次Important修复pass。

审阅的五项Review Focus逐项结论在完整报告中：真实失败证据保留；父环境清理、S5兼容及实际backing报告符合已覆盖契约；拒绝路径符合既有回执。第1/5项所涉及的安全普适性问题由I1–I3处理，独立开关矩阵仍属M1。


执行ledger中的决策完整保留如下：

1. 手工把隔离worktree放入原项目ignored `_scratch`，遵循用户临时区域限制；代价是用Git管理该worktree，而非原生工具的自动放置。
2. 计划/设计沿用notes，ledger和证据统一放 `_scratch/s1-rtos-split`；代价是不用skill默认目录与记账脚本，改为等价人工记录。
3. 已授权路线在当前会话内执行，不再索取同一实施确认；代价是没有每个任务一个独立实现者，需由末尾的一次独立整分支审阅补足；本轮已完成该审阅及重要修复验证。
4. 在原重放modal81及新重放027输入验收未闭合时保留显式候选；代价是默认迁移延后。
5. 加入只读scene/modal门，阻止把swap/无异常当转场；代价是未来合法新阶段需新增命名契约，不能静默放行。

审阅中Declined to judge的11项行为逐一裁决如下；这些裁决没有豁免Important缺陷，也不扩大本阶段完成声明。

| 放下的判断 | 执行者裁决与依据 | 代价/若判断错误的影响 |
| --- | --- | --- |
| GUI027具体根因 | 保持失败，不将其归因于QOM拆分；本轮仅修复验证安全性 | 完整GUI仍须后续私有VM诊断与稳定重复，默认迁移延后 |
| 原binary modal81根因/是否修复 | 保持未知；新候选一次越过不构成根因修复证明 | 若误判将掩盖原流程的重复性缺口 |
| frame-0005视觉身份 | 保持未独立核验，不称为已验收拍摄主界面 | 交付仍缺视觉身份确认 |
| RTC时间持久保存 | 保持未验收；clock_valid不能代替寄存器变化与持久化验证 | 仍不能承诺日期已持久保存 |
| 实机物理RAM容量 | 继续报告未验证，只采用研究内存布局 | 不得据模型容量制定真机内存方案 |
| backing_bytes是否总分配量 | 按既有契约解释为基础-m大小；高区和highmem另列 | 只读单字段的消费者可能误计总宿主分配量 |
| 真实APU/DSP/GPU/像素链 | 维持不在本阶段实现内，所有合成夹具显式 | 研究通过不代表真实硬件链已可用 |
| 真机NAND ECC/时序/磨损 | MMIO回归仅验证现有研究模型 | 真机可靠性仍需独立验证 |
| NAND常驻Stage-1与SD核心/插件 | 明确保留为后续最终目标 | 本阶段不能宣称最终固件移植完成 |
| 历史IRQ park及完整IRQ兼容 | 保持历史问题未修复，未扩大定向回归结论 | 未覆盖的中断路径仍可能失败 |
| 原VM此刻实时存活 | 独立review未探测现场；主agent随后只读复核四PID/命令行、身份及全部新私有PID结束状态 | 存活与身份保持不证明guest内部健康或完整运行 |

最后的 [post-review保护回执](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/post-review-preservation.json>) 以exit0确认原四PID与命令行、program/NAND/两原build及候选身份保持，新增profile私有PID均结束，并核对26项实际输入；构建镜像未挂载。候选继续显式使用，保留worktree和ignored证据，不合并main、不替换共享安装。


## 续接独立复核（f8af9cb之后）

已检查四个新增提交、QOM继承、两个内存谓词与补丁安装，未发现板级C实现阻塞问题。发现实际测试漏检：默认关闭APU时原探针搜索s1-apu-runtime，但真实region为s1-apu.explicit-runtime-request；显式启用APU_BOOT/RUNTIME的真实QEMU反例仍获PASS。红测保存continuation-review-01/apu-guard-red-control与apu-guard-red-observation.json。

探针现核对实际bootstrap-mailbox/bootstrap-controls/explicit-runtime-request三个region，报告发现的区域。相同真实反例修复后在该门正确失败；不是机型回归，不能把该预期负向结果记成默认启动通过。新增2项名字识别测试，主机全套27/27通过。正常四组实际ARM profile复跑94/94检查通过；同时对S5增加各自split-only与highmem-only实际对照，共46/46检查通过。报告身份/alias/highmem字段也已统一核对S5与S1，补齐此前M1的本轮实际覆盖；两个独立开关案例保留在本轮ignored回执，不声称正式默认矩阵已扩展。证据统一位于_scratch/s1-rtos-split/continuation-review-01，未重用或覆盖旧输出。

本轮只改测试与说明，候选二进制仍为07fc9daa...250a，未重建C源码、未迁移默认入口、未合并main或覆盖原构建。后续继续新机型GUI释放重采样问题，不将测试修复记作GUI027已修复。
