# S1 进度快照：command04 v4 离线阶段独立核验（2026-12-07）

核验起点 `main@2171185`。用户粘贴的输出明显截断且重复，不作为实际执行次数或完成依据。本轮只读取仓库和既有证据、重跑纯宿主测试并新增本报告；未启动VM、未修改执行agent实现、未重新运行旧case或其一次性审计/收尾入口。

## 直观进度

| 目标节点 | 当前事实 | 是否完成 |
|---|---|---|
| 四核原厂启动、Linux、存储初始化 | 最新actual28严格op29=0且endpoint命中，独立索引证据保持 | 单轮存储门已通过 |
| VFP任务隔离修复 | 继续使用已核验4232候选，未回退旧bypass | 已有修复证据 |
| 时区提示画面 | actual28记录为Please set the time zone / Set | 已到达 |
| 地区地图页 | 旧轮曾显示并经实际看图；最新轮未到达 | 历史到达，未形成可重复闭环 |
| 地区Set、日期编辑、保存 | 自然输入就绪/完成链仍未闭合 | 未完成 |
| 拍摄HUD、交互、稳定窗口 | 无完整单轮PASS | 未完成 |
| 连续10轮与第三方接入最终验收 | 正式系列未开始 | 未完成 |

累计为 **28次实际cold / 存储PASS19 / INCONCLUSIVE9 / FAIL_CONFIRMED0 / 完整baseline PASS0**，另外保留历史宿主启动失败1次。没有第29次cold；v4尚无manifest、freeze或VM。当前无相关QEMU/strict/baseline进程。机器启动前进度不能由v4测试数换算成百分比。

## 本次相比上轮增加的实质证据

1. actual26已取得task293的TCB、保存帧和command04请求，单停点分类为active_command04_pending；同case worker匹配请求并返回原始A002、发送208字节。但client完成与mask0x100的因果关系仍未证明，A002语义未分类。
2. actual27被宿主观察器错误地拒绝高RAM响应地址，未完成首个readiness样本；审计又触发KeyError(anchor)。这是取证工具问题，不能称为guest坏指针/启动错误。
3. actual28完成readiness端点采样并再次取得task293 command04/F11E快照，但仍未按下CENTER。关闭审计因缺少同轮command04发送/worker链拒绝准入，记账保持BLOCKED_PARTIAL；不是基线通过，也不是可以遗漏的实际cold。
4. 离线追查发现startup响应tap包装startup.base_run，而G3 completion使用namespace的untraced_run_until，原响应观察链并未自然延续到G3。当前源码读取支持这一机制。旧tap对错误CPU/mode/code样本不计成功counts，因此旧counts不能证明全生命周期attempt额度。
5. v4正在统一startup/G3原runner和attempt journal，补同请求send/worker/native response/client copy/wake/wait原始状态的关联。已有离线控制，不等于在真实guest中捕获了这条链。

## v4目前完成到哪

| v4内部工作 | 状态 |
|---|---|
| Task1：共享生命周期与额度策略 | 离线实现及测试已通过 |
| Task2：跨startup/G3 raw bridge、单步归属 | 离线实现及测试已通过 |
| Task3：command04采集、同请求关联及独立重算 | 离线合同及测试已通过，尚无v4动态证据 |
| Task4：生成器安装小片段 | 3项离线测试通过 |
| Task4：完整真实runtime/adapter接入、源码审查、最终suite/freeze/恢复包 | 未完成 |
| v4唯一fresh case及关闭审计 | 未开始 |

本轮独立新跑：稳定只读工具 **21/21**，v4离线suite **59/59**，均exit0。测试使用模拟guest I/O，不能替代真实owner接入或新cold。未另行声称本轮跑过完整宿主130项或整机测试。

## 证据及工作区检查

- actual28索引的123份证据重算全匹配；最新原ledger为completed_success、精确group12000/op29/context[293,141]/status0。
- 原37个保护路径及原空index保持；继承6项tracked修改和8个untracked条目未触碰。
- 当前HEAD2171185只提交结果note。此前8dfd816已将task293稳定快照工具纳入tools/s1_baseline；较上一轮“工具全在scratch”的情况有改善。v4仍属于未完成临时实现。
- 测试和核验产物：[evidence.json](../_scratch/independent-review-20261207-status-v2/evidence.json)、[tests.json](../_scratch/independent-review-20261207-status-v2/tests.json)、[稳定工具日志](../_scratch/independent-review-20261207-status-v2/stable-tool.log)、[v4日志](../_scratch/independent-review-20261207-status-v2/v4-offline.log)。

## 结论与下一项

没有发现执行agent把完整启动误判为PASS；它保留了actual27/28的失败审计。主要问题是过去部分cold消耗在观察器地址策略或覆盖缺口，UI进度没有同步推进。v4修复取证工具方向有依据，但尚未证明真实安装和动态效果。

下一里程碑应明确为：完成v4 Task4接入及冻结，唯一新case取得同一command04的发送→服务回应→client copy→wake参数/原wait返回状态（或明确的首个缺失边界）。即便捕获全链，也需继续证明readiness自然清除、原CENTER被消费并推进设置页；不能把协议取证成功当拍摄HUD成功。无需再重复已有基础策略和合同测试来替代真实接入。
