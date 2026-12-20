# S1 当前进度及 readiness 报告独立核验（2026-12-07）

## 本轮范围

核验起点 `main@fc1330fb1a6dd6c05a70b7b36071c696701ddf63`。只读检查现有提交、原始JSON、二进制和图像；新建独立审计目录并运行宿主回归，不启动/连接VM、不修改实现、不重跑已封存case或旧helper main、不push。用户指定其他agent执行，我只负责核验。

## 进度结论

**已越过此前VFP访问检查缺陷，存储链有明显改善；完整启动仍卡在G3输入就绪/服务完成链，没有拍摄HUD、完整单轮或正式十轮通过。** 当前适用结论仍是可进行有限启动烟雾测试，不能据此验收第三方正确启动。

| 项目 | 核验结果 |
|---|---|
| 主线提交 | `997b502`恢复VFP检查及维护工具测试；之后主要为诊断结果记录，起点HEAD为`fc1330f` |
| 新候选 | SHA256 `4232f214fda596b26c5c109dfed905add0b81a4d6fa599255fffd1b90610152b` |
| VFP语义 | 冻结候选反汇编确实按A/M配置调用对应检查，已不是无条件返回true；现有v4原内核审计含异常、save、reload链。未由此认定全部历史坏头writer都已定位 |
| 存储 | 累计25个actual cold，PASS16 / INCONCLUSIVE9 / FAIL_CONFIRMED0；另列1次QEMU创建前宿主失败 |
| 最近原ledger | 第15–25轮均为completed_success；诊断hook不同，不算同配置正式10轮或完整启动重复性证明 |
| 最新第25轮 | 独立重新调用只读存储解释器，G2 PASS；UI首次按下前readiness超限，held/delivery均not_pressed |
| 图形 | 实际查看第17轮frame-0001：地区/时区选择页，Berlin/Paris/Rome/Madrid、地图、GMT+1:00、Set。是有效设置页，非拍摄HUD；不能据此证明最新第25轮也到地区页 |
| G3–G7 | 地区Set/时钟保存/HUD、可见交互、稳定窗口、完整阴性门、正式10轮及第三方接入最终验收未完成 |

## 对下游当前报告的核验

1. 重算其解码报告引用的5份源JSON摘要全部匹配。独立比较两个暂停时点的四段读取：4/488/194/4字节，地址与全部字节一致。194字节合法，最后两字节不能因word解码丢弃或填充。修正解码器保留尾部的做法正确。
2. 最新readiness原始记录为23个离散样本，起始tick4625、末tick4755（+130）；全部20字节mask的第二word为0x100，GPIO16/raw0/logical0。代码先保留原样本，再拒绝超出128tick窗口；没有把+130样本当有效就绪，也没有按下CENTER。这不是额外按键或擅自延长等待求通过。
3. 当前completion新事件/step为零，不能推断所有可能回调从未执行。command51动态观测路径本轮未到达，不能称其执行失败。
4. 栈中command04候选和0x48ee51值存在，但没有TCB/saved-SP/活动调用和请求尾部绑定。相同暂停字节不证明整个区间一直等待、不证明任务死亡或具体调度根因。下游对这些限制的描述成立。
5. 我在新审计目录直接从固定原program切片反汇编，已补上静态位置：`48ee3c movs r0,#4`、`48ee3e str r0,[sp,#32]`、`48ee4c bl 48ebd0`、`48ee50 ldrh.w r0,[sp,#192]`。0x48ee51与Thumb返回地址相符，且与栈中command04布局一致。但这只加强静态解释，不把栈残留升级为活动请求。见[原代码反汇编](../_scratch/independent-review-20261207-progress-v1/stock-48ee20.asm)。
6. generic receive-return仍没有同消息/接收任务绑定，不能仅凭r0=0或队列编号把它当成目标completion消费者。
7. 下游说本次离线调查没有新增cold attempt或提交，与当前history/HEAD相符。历史“7个后台作业已收集”和其自动目标active状态无法由本轮进程检查独立重建；本轮仅确认当前无相关QEMU/strict/baseline进程。

## 工作区、身份及新鲜验证

- 独立重算最新manifest的481个显式expected_inputs文件，全匹配；执行器484项预检还包含其他项目，不能混为481份文件。
- 重算postcommit checkpoint引用的105份证据，全匹配。这不等于重新穷尽核验其声称的819份继承证据或1183项继承pins。
- 原37个保护文件字节匹配，原index摘要匹配；git status仍为继承的6处tracked修改和8个未跟踪条目（其中包含目录），不自动提交或清理。
- 新鲜宿主回归130/130、退出0；这不是重跑完整cold或supported51专项63项测试。后者本轮只读其封存收据，不能把历史GREEN说成本轮新跑。
- 最新G2独立重判PASS；新候选二进制反汇编确认有效VFP检查；全部25轮原startup ledger与attempt记录逐轮对照保存。
- 审计材料：[evidence.json](../_scratch/independent-review-20261207-progress-v1/evidence.json)、[fresh-storage-verification.json](../_scratch/independent-review-20261207-progress-v1/fresh-storage-verification.json)、[history-crosscheck.json](../_scratch/independent-review-20261207-progress-v1/history-crosscheck.json)、[host-tests.log](../_scratch/independent-review-20261207-progress-v1/host-tests.log)、[新候选反汇编](../_scratch/independent-review-20261207-progress-v1/candidate-vfp-access-check.asm)。

## 发现的问题与下一步建议

**一、诊断在积累，G3尚未形成可重复闭环。** 新增12次实际cold后仍未有完整单轮；其中部分主动停止于观测器未知caller，最新轮连按键前条件都未满足。它们是有价值的边界证据，不能统称guest已卡死。下一项应围绕一条明确假设取得task/请求/服务回应/唤醒的同轮绑定；不继续只靠重复cold或栈字符串延伸根因。

**二、区分不同轮的前沿。** 旧轮曾到地区页、曾观察到按键包进入channel274、task292的command0x51；最新轮只有按前mask0x100及无动态绑定的sender293/command04字节。不能把这些拼成同一轮因果链。定位48ee51这一步本轮已完成，执行agent可直接核对上述反汇编，下一步重点应是task293的原TCB/保存帧合同及与当前mask事务关系，而非重复常量搜索。

**三、已知观察器假阴性仍在。** supported51 M1允许零output pointer的自然链可能被保守判为incomplete；当前未命中该路径，不能把它当最新失败原因，但后续观测该路径前应核对原协议允许值并补相应控制。继承的短读不保留已返回partial bytes问题也未消失；错误日志应继续明确取证缺口。

**四、空间已构成实际执行约束。** E盘当前约11GiB可用、使用率98%；最新每轮nvme.raw的逻辑及实际分配均为3GiB。按目前策略完整保留十轮工作盘至少还需30GiB加日志/构建空间，现有空闲不足。正式系列前需扩容或采用经过验证、保持每轮独立和摘要可核对的存储方案。不要擅自删除旧失败或复用工作盘来腾空间。

**五、文档commit不等于诊断工具已版本化。** supported51单元的git tracked文件数为0，其代码/测试/构建/证据依赖ignored scratch。重要修复patch_qemu已提交，但这套续跑链不能仅靠git clone恢复。保持原封存不动，后续应为可复用工具和自包含核验包提供明确版本与备份；不用把每次临时诊断都合入主代码，但也不能把note-only commit当全部成果已保存。

目前未发现最新报告把G3或完整启动误判为PASS，也未发现本轮核验范围内的身份或保护文件损坏。建议继续围绕自然完成/等待唤醒链收敛；不需要退回PCIe重做，也不应恢复旧VFP bypass或强写mask求绿。本轮不替执行agent推进运行，最终基线审核仍未通过。
