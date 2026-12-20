# S1 接管与 actual30 中断检查点（2026-12-08）

接管 main f49aa8dafb957497a6a33188b5a92ed0798deaa9。330 份 v5 冻结源码和 37 个保护输入逐项匹配，继承 dirty、未跟踪文件与空暂存区保持。

## actual30

独立审查期间实际观察到 owner3856、controller3877、QEMU3878 的同 case 进程链，QEMU 使用该 case 的新 NVMe 盘。接管后这些进程与监听端口均消失，case 没有最终结果、owned-processes 或 shutdown 回执。WSL 当前启动晚于最后日志写入，并存在非正常关闭日志。终止的具体发起者未确定，不能归因为固件错误或认定优雅退出。

保留该轮为宿主运行中断的 INCONCLUSIVE。原 v5 源码、启动 marker、case 和未完成临时 JSON 均保留，不恢复或重发。补充记账明确完整 PID/start_ticks 原始回执缺失，不伪造 owned-processes。累计 actual30，storage PASS19 / INCONCLUSIVE11 / FAIL_CONFIRMED0，完整 PASS0，正式十轮未开始。

原字节索引、宿主状态与独立历史补充位于 `_scratch/boot-baseline-20261208-takeover-v6/actual30-interruption.json`、`host-state.json`、`attempt-history-through-actual30.json`。补充历史前29行与原历史逐项相同。

## 后继运行

最后完整 span 有416个 transport stop、416个 run，响应事件为0，无已验证 watch handoff。该数据只能证明观测进度，不能证明客机没有执行目标路径。4,226,582字节缩进JSON的本次离线序列化耗时0.105秒，同字段紧凑JSON为1,969,935字节、0.0146秒。仅此单次宿主测量，尚未证明动态提速。

后继版本复用已验证v5逻辑，采用新源码目录和新case，紧凑保存完整JSON字段。新运行通过本会话的持续前台监督执行，尽早保存实际进程出生身份与boot_id。响应cap8、readiness128、held16、请求600/已声明图形1200/整轮1800秒保持。先完成同源回归、源码冻结与恢复检查，再运行一次新的无按键诊断。从原始证据确认 watch交接、同轮G2和command04链之后继续设置/HUD路线。

## v6 源码检查点

最终离线回归271项，270通过，1项因当前文件系统不支持符号链接跳过，三条组件命令均退出0。331份当前源码在测试前后及提交前逐项相同，三份原始测试日志摘要匹配。330份旧冻结源码、37个保护输入和空暂存区再次核验。

独立审查发现的进程出生身份解析问题已修复，三项定向测试经历RED后全部GREEN。审查准许门禁通过后执行一次无按键诊断。两项次要问题保留记录。旧close_accounting CLI仍按29轮历史记账，本轮只使用独立actual31收集器。早期进程回执若缺失，须据真实关闭记录另作只读补充，不能补造身份。

55成员增量源码恢复包已从归档逐项重新读取核验，SHA256为e60fc248d0e18a129b0d3866ec2d6ce60f51e2de79345ea3c2c0f083599e5114。文件位于tools/s1_baseline/recovery/task293-v6-compact-source-20261208.tar.gz及同名JSON回执。该包用于恢复本次源码与证据，最终启动冻结包随后绑定本提交。

本检查点尚未创建新QEMU。累计仍为actual30，storage PASS19 / INCONCLUSIVE11 / FAIL_CONFIRMED0，完整PASS0。下一步核验最终冻结恢复包，再以前台监督启动唯一actual31，继续追踪同请求响应、copy、wake与wait返回。

## actual31 封存与轮询返回缺陷

actual31已实际创建owner1552/controller1583/QEMU1584。最终快照成功，唯一quit获accepted，三进程均消失，完整生命周期回执已收集。独立只读记账位于`_scratch/boot-baseline-20261208-takeover-v6/actual31-accounting.json`，前30行保持。累计actual31，storage PASS19 / INCONCLUSIVE12 / FAIL_CONFIRMED0，完整PASS0。

本轮535次span运行，响应事件0，原始watch消费者成功交接3次。首次frame之后command2的35秒调用返回实际停包`T02thread:04;`。原launcher捕获StopRunner限时暂停的TimeoutError后返回完整四核寄存器，上层继续native-init-wait。v6桥接层把这个既有轮询返回判成永久失败，strict阶段2中止，DFS尚未载入，存储及command04均取证不足。此次结论限定为观察工具兼容性缺陷。

v7在新目录中保留明确的原始runner超时回执、T02停包与同停点四核寄存器，恢复轮询返回。轮询不记作响应事件、端点或PASS。缺少runner回执、watch停包、短寄存器读取仍终止。离线复现4项最初1项ERROR，修复后与既有watch、绝对预算控制联合22项通过。后续仍需最终同源回归、审查及新case动态验证。

## v7 最终源码检查点

独立审查发现轮询可能吞掉response最终CPU清理失败，旧离线审计也缺少轮询记录验证。定向RED已复现清理失败被放行。修复后43项联合测试通过，进一步9项专门控制全部通过，包含原断点清理、持久化失败、G3保存的raw入口、正常响应与轮询混合journal，以及时间、归属、额度和采样伪装负例。

最终同源回归284项，283通过，1项因文件系统不支持符号链接跳过。335份源码在测试前后逐项一致，最终报告为`validation-reviewed.json`。早期275项回归及其原始日志保留，review disposition绑定最终报告文件名和摘要。独立审查确认三项Important均解决，准许其余冻结、恢复及现场门禁通过后进行一次预算不变的新诊断。

67成员增量恢复包从归档逐项重新读取核验，位于`tools/s1_baseline/recovery/task293-v7-polling-source-20261208.tar.gz`及同名JSON回执，SHA256为`1b05283aac82d08b03dc646a2a0242fa8ef654fda94862d721aa7c7909a8371b`。包中包含最终v7源码、回归证据、审查结果、actual31历史和actual32监督/收集器。

本检查点尚未创建actual32。累计actual31，storage PASS19 / INCONCLUSIVE12 / FAIL_CONFIRMED0，完整PASS0，正式十轮未开始。旧close CLI仍采用29轮历史，后续实际记账使用独立actual32收集器，以封存actual31历史为起点。下一步绑定本提交完成最终freeze/recovery，随后连续监督actual32，继续追同轮G2与command04，再推进设置和HUD。

## v7 启动前中断与 v8 续跑检查点

v7监督、launcher和candidate进程均已退出。首次进程检查时WSL boot_id仍与v7启动记录相同；随后封存采样时已变为3fa920d6-475b-4d99-90e1-85c424e06722。原case只有2581594112字节的未完成NVMe副本，没有media-start、owner lease或QEMU创建证据。按原runner顺序，介质复制和摘要核验先于owner创建。具体终止原因未确定。原marker、源码和partial disk全部保留，不重放旧启动。证据位于`_scratch/boot-baseline-20261208-takeover-v8/v7-pre-qemu-interruption.json`。累计仍为actual31，存储PASS19 / INCONCLUSIVE12 / FAIL_CONFIRMED0，完整PASS0。

v8的47份Python源码逐份采用v7/V7到v8/V8的名称替换，保留原观察行为、身份门禁和预算。独立复核发现systemd默认退出会清理残留子进程；真实短时进程RED/GREEN确认显式KillMode=process可保留现场，监督服务还显式Restart=no。该项修正后无剩余Critical或Important。现有同源回归284项，283通过，1项文件系统符号链接能力跳过；335份源码测试前后相同。继承dirty、37个保护输入和空index核验通过。

新增可恢复本地源码包70成员已逐项重读校验，SHA256为`aa0a8420e55d8bc969be960d3743eaa597752198f00edad8b7b1e9f09aa31147`，位于`tools/s1_baseline/recovery/task293-v8-fresh-source-20261208.tar.gz`及同名JSON。后续绑定本commit完成freeze，并通过独立systemd临时服务连续监督唯一fresh case。这只改变宿主监督进程的生命周期；实际QEMU创建后才登记actual32。G2、command04返回链、日期保存、HUD和后续完整基线仍需本轮实际证据。
