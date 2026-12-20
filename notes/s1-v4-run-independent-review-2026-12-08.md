# v4 唯一运行回执独立核验（2026-12-08）

核验起点main@51b2bd523b29dd74bc7913ad3bfb04a5a0fb02ea。用户提供的回执停留在run进行中；本轮检查时最终运行结果已经落盘。本轮只读检查、重算摘要并新增本报告，没有启动/恢复VM、向owner发命令、修改实现或重跑任何已消费入口。

## 当前结果

**QEMU已实际创建并执行，本次运行已结束；v4在原G2之前被新span工具拒绝继承watchpoint而中止，没有取得command04同请求链或新增完整启动进展。** 这次不是尚未创建VM，也不是guest明确失败。

| 检查项 | 独立核验结果 |
|---|---|
| 最终源码 | 273份冻结成员当前SHA全部匹配；validation记录的前后source集合相同，日志SHA匹配 |
| 离线套件 | 原日志为199项、196通过、3跳过，exit0；跳过项均涉及该文件系统不支持的symlink fixture。本轮核对收据/日志，未重跑199项 |
| 恢复包 | 归档SHA匹配，939个成员从tar不解包逐个核对bytes/SHA，全部匹配；33项外部依赖本轮未全量重新哈希 |
| prepare/preflight | 已有exit0回执；原preflight报告762项。完成这些不等于运行成功 |
| 实际QEMU | owned-processes和pause/strict原记录一致指向owner390/controller391/QEMU392；日志显示原指令执行和首帧生成，满足实际冷启动发生证据 |
| run | candidate run exit2，约502.416秒；外层launch-final记录exit1；cold-run-receipt为DIAGNOSTIC_NONPASS |
| strict/G2 | startup_endpoint_not_observed，transactions为空；DFS服务观察器尚未安装完成，无G2成功证据 |
| G3/command04 | ui_sent=false；span停在startup，事件0、绑定0、step0，不存在同请求闭环动态证据 |
| 关闭 | snapshot005成功、唯一quit006 accepted；所属进程已退出；6414字节日志前缀SHA匹配，当前无相关QEMU/控制器进程 |
| 累计 | 原索引仍cold28/storage19PASS9INC/full0；现在已核实又发生1次cold，实际总数应补记29，新增为启动期INCONCLUSIVE。旧28行和本次原回执保持，正式闭合审计/记账尚待执行agent完成 |

## 已定位的第一处工具冲突

`guest/controller.log`保留command002失败的完整调用链：StartupTrace → Task275ChainTap → BoundedMaskFollowup/KeyMaskProducerTap → ResponseTap → NativeInitTap → ResponseSpan。最后一层在`span_transport.py`抛出：

`response actual stop is neither an original caller nor declared span point`

`guest/response-span-v4.json`最后raw stop为：

`T05thread:03;watch:2918044;`

实际为CPU2、PC十进制6005996（0x5ba4ec）。继承`key_mask_producer_tap.py`明确安装TABLE+4=`0x02918044`、长度4、kind2写观察点；其`run()`原本在raw返回后识别watch、记录原写入并退役观察点。v4 span位于该消费者内层，`valid_stop`排除所有watch，且该PC不属于声明断点，于是先抛异常，外层旧消费者没有机会处理。

因此本次已确认的是**新span与继承watchpoint消费者的交接合同不兼容**，不是坏guest指针、op29非零响应、command04服务失败、VFP修复退化或PCIe回归。不能将原failfast简单改成所有watch都放行；应有明确的观察点归属、地址/类型及同停点交接，保持未知停点拒绝策略。

command002失败后，G3阶段只读检查又因缺少`dfs-service-trace.json`而停止；这是前序未完成的后果，不是第二个独立guest根因。case-result的harness_errors目前为空，只给出通用INCONCLUSIVE reason；真正observer terminal保存在span和controller日志中，后续汇总应显式携带，避免把工具中止误读为固件不启动。

## 工作区与证据保护

- 本次case-result引用的10份原始产物SHA重算全匹配；关闭prefix另独立核对。
- 原37个保护路径匹配、原空index匹配，继承dirty/untracked未触碰。
- 51b2bd5为note-only检查点；冻结代码未因本轮核验改变。
- `launch-started.json`保留effect_state=unknown是事前一次性marker；不能用它覆盖已有cold-run/launch-final/owned/strict/closure事实，也不能因此重发启动。
- 用户回执所述权限参数问题属于执行调用层自报；仅凭仓库文件不能完整重建调用参数、审批或沙箱历史。本轮不将其当作已独立证实的全量结论，也不将其与watch交接失败混为根因。
- 独立审计材料：[evidence.json](../_scratch/independent-review-20261208-v4-run-v1/evidence.json)。

## 交给执行agent的下一步

1. 先收集已经落盘的最终run/strict/closure回执，确认本case永久已消费；不恢复、不重试、不改旧marker。
2. 在新只读收尾scope中完成actual29的独立partial审计与追加记账，明确G2不足、G3未运行、observer terminal原因；保留旧28行。不要因审计不准入漏记实际cold，也不要把记账成功当诊断链成功。
3. 新版本先用本次真实stop和继承wrapper组合建立最小RED：合法key-mask watch应交回原消费者，未知watch仍拒绝；原消费者只处理/单步一次，span不得冒领为自己的响应事件、补计或重置quota。
4. 验证同时覆盖实际startup和G3桥接、断点/watch/timeout/错误stop区别及terminal/cleanup；不删除旧观察器或扩大guest预算来绕过问题。
5. 修复后新版本冻结、必要回归及恢复包检查，再决定新fresh case；继续G2→G3→HUD路线。不修改原厂状态、不回退VFP、不重做PCIe，也不把199项离线检查当整机接入已经可靠。

本次独立核验不推进实现。当前仍无完整baseline PASS，正式十轮未开始。
