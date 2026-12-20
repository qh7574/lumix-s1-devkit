# S1 QEMU 界面检查点收尾（2026-12-04）

本轮按用户授权先封存已有成果，再实施独立 `s1-rtos` 候选。开发位于原项目 `_scratch/worktrees/s1-rtos-split` 的同名分支；原 main 上的未提交修改和两个原现场保持不动。

## 已封存的实际结果

原 `live-apu-native-swap-20261204-01` 第027请求完成于09:27。原CENTER将scene2切到0x1001，输出`rendered/frame-0005.png`，累计swaps6。RTC软件有效位为1；RTC时间寄存器未发生变化，状态仍为`clock_advances=false`，不能据此证明时间持久保存。图片视觉核验因服务限流暂未完成。

隔离worktree的`_scratch/s1-rtos-split/seal/manifest.json`封存了85份证据/依赖文件及原进程、显式S1环境开关，并重新核对以下身份：

- 原program：`1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`。
- 原只读candidate NAND：`2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905`。
- 原output-fixture构建：`f65d550ed5e5b409d85ff6fa45edac98d21e60082995def91b4f99d9adc2be81`。

此seal是已有观察的身份清单，不是完整相机启动通过回执。原scene22的8组离线约束另已重新验收通过，不能与新027六帧现场混为同一个运行结果。

## 独立重放发现的复现缺口

使用原output-fixture二进制、原loader1/NAND与相同显式夹具，在私有VM重放001..027。结果保存在`_scratch/s1-rtos-split/baseline-replay`，VM已由自身上下文清理；原program、NAND、两个原构建hash及四个原进程均保持。

重放在025期待原编辑入口670b4c时断言失败，实际scene仍为0x70db。最早已保存的异常在005末：原2772b8报告r0=0x31000002，LR=56088f，相关r5=0x81；013结束的活动selector为81，而原成功现场同位置为0。016、018后仍有modal81，原成功现场则分别进入Clock Set提示和scene2日期编辑。为何本次产生该报告尚未闭合，不能归因于机型拆分，因为重放使用的是原二进制。

两边首帧像素hash相同；重放第二帧开始不同，后续frame2/3/4像素hash完全相同。因此“新swap”不足以证明转场。旧观察脚本的`run_until`吞掉有界超时，`next_swap`可返回None，顶层只在没有异常时记ok；前24次请求的执行完成不能当作24个阶段语义通过。

新增`s1_checkpoint_contract.require_scene(stage, state)`以12字节原scene/selector快照检查rtc-release、region-confirm、clock-editor、clock-saved四个观察阶段。它只读取并核验状态，不改变固件、modal、事件或TCB。6项单元测试覆盖成功端点、实际modal81、错误scene、缺少原Clock Set提示、不完整快照和未知阶段。合并主机套件为24项通过。私有重放器在013/016/018加入该门；正式默认启动入口保持原样。

## 独立 S1 候选范围

新增明确的`s1-rtos` QOM机型，共享原RTOS设备后端；独立高低RAM和0x1f0000000/128MiB高内存成为S1机型默认。S5默认别名和原环境兼容开关保留。APU/PHY、运行响应、三路输出、UART14、有限frame/display输入仍需显式启用。

旧二进制的红灯对照：S5默认与显式S1兼容两组通过，新S1两组因unsupported machine type失败。独立新构建重复应用补丁后文件身份一致；4组实际QEMU探针共86项通过，包含真实ARM低高地址写入、DTB高内存首末端、4核、RAM报告、输入/PCIe默认值及frame/display/APU运行夹具默认关闭。主机单元套件24项通过。

## 新候选的独立 native 重放

同一封存请求在新候选 `s1-rtos` 私有 VM 重放，省去两个已内置的内存环境开关，其余夹具保持显式。原 loader1/NAND 自然加载到 program 入口，完整 RAM dump 的 SHA256 为 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`，与原 program 一致。请求001..025执行完成，013/016/018的严格语义门均通过，分别为地区界面modal0、Clock Set提示modal0e、日期编辑scene2/modal0；这些门只证明对应端点。

026复现已知 CENTER 未释放失败，记录的scene2、raw=0x10、save_gate=0和已释放DOWN证据满足受限恢复前提。027随后在释放重采样断言失败，raw和logical CENTER仍为0x10，scene仍为2、save_gate仍为0；转换停点r0=4096被保留供后续调查，未强写guest输入、modal或TCB。该次结果保存于 `_scratch/s1-rtos-split/native-replay/replay-result.json`，总结果为失败（exit1），私有VM已关闭，原身份和四个原进程在该次结束检查中均保持。

此次新候选越过了原二进制重放的modal81失败点，但单次对照不能证明该问题根因已修复。完整GUI重复仍被027释放重采样失败、视觉身份和RTC持久化未验收阻挡。新机型作为显式候选使用；在这些验收点闭合前，不切换默认入口，不将本轮称作NAND常驻底座或SD插件移植完成。

## 定向回归与交付记录

后续私有定向回归已经完成：S5/S1各三组NAND实际MMIO测试全部通过（6/6案例、102/102检查），两个机型的12-quarter启动FIFO及显式flush均通过；已有输出、缺少二进制和启动失败三种拒绝路径通过。主机套件在审阅前复跑24/24，实际QEMU profile同期复跑4/4、86/86，父环境夹具变量被每例清理。原program/NAND、两份原build与候选身份保持，原四个进程命令行保持；所有本轮私有测试子进程已结束。

完整契约、hash、命令、原始回执和决策见 [S1 profile验证记录](<s1-rtos-profile-2026-12-04.md>)。对 `9a3b0e9..4db7473` 的一次全新上下文只读独立审阅现已实际完成：`xinchi/gpt-6.1-sol`，进程exit0、终态completed，报告为0 Critical、3 Important、1 Minor，见 [完整审阅报告](<../_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/review-referenced-final.md>)。三项Important经过单次RED→GREEN修复：profile探针统一解析二进制绝对路径；临时重放在包括026的任何异常后保存失败并终止；启动前及每条请求前核对实际辅助源文件和补记的loader1身份。审阅后主机套件25/25、临时配方检查4/4、实际profile86/86通过，没有再派第二轮审阅。

S5布局报告与两个开关独立组合的覆盖建议M1保留为deferred Minor。审阅的11项Declined to judge已在验证记录逐条裁决，均不提升为硬件或GUI完成声明。本轮没有重做完整GUI；旧native027的失败回执和原封存清单未改写，补记loader1身份仅约束后续重放，不能倒推旧运行已验证该输入。NAND、boot和此前拒绝路径的既有结果继续沿用；QEMU C实现、候选二进制与默认入口没有变化。
