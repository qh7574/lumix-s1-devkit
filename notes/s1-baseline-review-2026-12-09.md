# S1 原厂基线独立复核（2026-12-09）

本轮从 main@e6bf7ce14164b0b6650dde32bf2fee858bbf9931 只读复核。未启动、恢复或控制 VM，未重跑完整宿主测试，未改动运行工具、已封存 case 或累计账本。只新增本复核记录。

## 当前进度

| 项目 | 本次核验结果 |
| --- | --- |
| 实际 cold 次数 | 33，前32轮账本保持，actual33 已有真实进程归属和最终结果 |
| 存储 | PASS19 / INCONCLUSIVE14 / FAIL_CONFIRMED0，包含本次独立重算的 actual33 |
| 完整 baseline | PASS0，正式连续十轮尚未开始 |
| 当前相关 VM / owner | 无。actual33 的 owner523 / controller539 / QEMU540 均已退出 |
| 界面 | actual33 的唯一渲染帧为 Please set the time zone，尚无本轮 HUD |
| 工作区 | 原6处 tracked dirty 和8项 untracked条目保留，index为空，protected37全部匹配 |

actual33 尚未写入独立累计补充。`_scratch/boot-baseline-20261208-v9-host-session2/actual33-accounting.json` 在本次复核时不存在。下一执行者应先使用已存在的只读收集逻辑，在新文件中追加第33轮并保持前32行原值。不能重发旧 launcher。

## 工具和恢复证据

- v9 validation-final.json 记录285项，284通过，1项文件系统符号链接能力跳过，三个命令均退出0。本次重算全部336个源码摘要、测试前后源码集合和三份日志摘要，均匹配。完整宿主 suite 本次未重跑。
- 最终 recovery-tools-v9.tar.gz 的819个登记成员逐项重开、重算匹配，归档SHA256为09a8f45b536eb6f028fe2874c480ad9ecaac6c0704e7bc3e3587b67108d0c80c。e6bf7ce提交中的79成员源码包为另一份增量恢复包。
- 现有源码审查记录无Critical/Important，保留一个非阻断覆盖缺口。single-write测试使用read_text比较，可能掩盖换行字节差异。旧审查与处置保持原样，本复核未将其改写为完整启动验收。

## actual33 的实际边界

证据目录为`_scratch/boot-baseline-20261208-g3-task293-command04-v9/case-001/`，监督记录为`_scratch/boot-baseline-20261208-v9-host-session2/`。

- cold-run-receipt显示prepare/preflight退出0，run退出2。完整prepare/preflight/run用时1815.847秒，其中run为1326.869秒，不能把前者直接解释为1800秒guest case预算违规。
- v8在command007帧推进中止，v9完成command007，在command008后续观察中触发TimeoutError('original startup step lacks its fixed 5s remaining budget')。这是可确认的执行推进，尚未增加完整启动通过数。
- 原journal记录778次span run、782次raw attempt、4次consumed_by_original_owner交接、0个response event和0个binding。交接日志的存在不代表完整span通过。
- 最后一条raw记录为CPU2、PC0x296dd4，剩余约4.91秒。command008包含330秒外层观察窗口和run_until(...,10)局部调用。应离线追溯局部截止、保存、原消费者单步和整体预算的关系，不能仅凭异常归因guest、QEMU或宿主负载。
- startup endpoint_hit=true，但transactions为空，strict/g2-live均为target_rpc_not_observed，G2为INCONCLUSIVE，G3 ui_sent=false。未观测到目标事务不能推出目标事务未执行。
- 本次直接调用冻结audit_closed_v9.audit_case进行只读重算，194.352秒完成。storage_gate和verdict均为INCONCLUSIVE，evidence_admissible=false，无audit implementation error。缺runtime_v9完成封印、完整span capture prefix、natural51及task293终态快照。command04的首个缺失边界仍为same_request_send_binding，不能证明响应链或根因。
- 独立关闭审计通过。snapshot011、唯一quit012、12512字节controller日志前缀SHA和所属进程退出一致。无新增guest请求。

## 下一执行范围

先补齐actual33累计记录，随后离线分析首次预算拒绝与目标事务观测缺口。确定一个可否证问题后再实施必要修复和定向回归。保留固定5秒单步保护、cap8、readiness128、held16和600/1200/1800预算。若需调整观测结构，应明确实际覆盖与观察者扰动，并使用新版本与新case验证。不得通过扩预算、重置额度、忽略异常、强写guest状态或反复重跑同一case求通过。

继续原G0—G7路线。同轮严格G2后才能推进设置、日期保存和HUD，随后可见操作与返回、128个不同原扫描tick、负向控制、冻结配置连续十轮及第三方接入契约。当前仍处于工具动态诊断与G2恢复阶段。
