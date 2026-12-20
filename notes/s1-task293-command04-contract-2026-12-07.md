# task293 / command04 静态合同（2026-12-07）

本单元从 `main@efc4ce07a6817e5917df5175641512dea65f248a` 接手。原厂 program SHA256 为 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`，映射基址 `0x130000`。以下均为静态原码结论，不把第25轮栈字节提升为活动请求。

入场[保护与身份记录](<../_scratch/boot-baseline-20261207-task293-command04-v1/entry.json>)核对37处继承文件并逐一备份，暂存差异为空；最新 manifest 的481份显式文件摘要全部匹配，无相关WSL活体QEMU/owner。可用空间97,307,066,368字节。未重建QEMU，未改变候选4232f214…、原固件或介质。原case、manifest、源码及失败回执保持只读。

## 原包装和调用者

[包装反汇编](<../_scratch/boot-baseline-20261207-task293-command04-v1/static/command04.asm>)确认入口 `48ee06`，push20字节、局部492字节；其SP即488字节请求C。参数保存为 handle@C+28、output@C+2c、r2/r3@C+30/+34。`48ee3c/3e`写command4，`48ee4c`调用共用RPC包装 `48ebd0`，返回地址为Thumb `48ee51`；返回读取C+c0的16位状态。另有原本地直接分支 `242da0`，不能假定每次都走Linux服务。

有界二进制BL候选经原码核对，直接调用点为 `2b23c8`、`6b3b72`、`6b3c00`，见[候选索引](<../_scratch/boot-baseline-20261207-task293-command04-v1/static-xrefs/branch-candidates.json>)及[调用者范围](<../_scratch/boot-baseline-20261207-task293-command04-v1/static-xrefs/ranges.json>)。索引只覆盖所解码直接Thumb BL，不排除间接调用。原 `6b3b72` 使用output=当时SP、r2=04000000、r3=0；另一个 `6b3c00` 为特定错误分支后的替代调用。这些是静态候选，不指定第25轮实际高层调用者。

[共用包装](<../_scratch/boot-baseline-20261207-task293-command04-v1/static/rpc-common.asm>)在C写group12000/kind0、flag1、当前任务ID及优先级，status=F11E@C+c0、retained=C+10@C+c4。`48ec66`发送后，在成功分支 `48ec74`调用原generic wait574984，返回地址48ec79。generic receive任意返回0不构成此请求的完成证据。

## task293 身份及保存帧

[注册原码](<../_scratch/boot-baseline-20261207-input-delivery-v1/static-delivery/stock-delivery-registration-head.asm:305>)明确OS293、入口literal21a7ac=21c4b7、priority8d、stack5800@3a5e748。复用原创建API的324字节stride，TCB预期T=2a5f590、table slot=2a60074；仍必须实际读取slot和完整324字节核对，不能替换为这些预期地址求通过。原loop见[entry范围](<../_scratch/boot-baseline-20261207-task293-command04-v1/static-final/task293-entry.asm>)。

复用已经原码核对的[保存帧合同](<../_scratch/boot-baseline-20261207-task292-state-v1/static-task292/final-report.md>)：native3/wrapper4/reason1、context8000与current table排除当前运行任务后，F=[T+8]；tag0/CPSR低6位13才允许cooperative解码。F+cc的saved r4应为T，F+ec为574a13；generic外LR在F+104，若为48ec79，generic保存的r6在F+f8指向C。共用RPC保存的外LR在F+13c，应为48ee51，且C=F+140。此公式来自原push/sub大小，不是任意stackwalk。

command04包装自己的调用者LR在C+1fc；只接受上述三个已核对返回值 `2b23cd/6b3b77/6b3c05`。每段范围须先证明位于本任务原生栈内。C的完整488字节须在栈界内；取head56及tail8已足够核对sender/command/status/retained；output内容不是本次活动绑定的必要条件。状态为F11E只能称本停点活动等待尚pending，不代表guest错误或缺失唤醒根因。

## 与mask和completion的关系及缺口

[mask原码](<../_scratch/boot-baseline-20261207-task293-command04-v1/static/mask-completion.asm>)在64625a设置2918044的100，并由646292调用29325c；[发送包装](<../_scratch/boot-baseline-20261207-task293-command04-v1/static-final/completion-enqueue.asm>)将它送channel275。task293原loop在21c4ce接收275，成功后21c4da调用21c492；[分发原码](<../_scratch/boot-baseline-20261207-task293-command04-v1/static-dispatch/task293-message-dispatch.asm>)区分message+10字段并走原分发/回调。

因此mask事务和task293有原channel路径关系。但尚无同轮活动请求/实际消息/高层处理器绑定，不能断言command04就是目标completion的阻塞原因，也不能由第25轮的旧栈布局推出整个128tick窗口持续等待。目标completion64631a至646362的自然清除已有旧轮证据，本轮不重采或混用。

## 最小下一观测设计与执行计划

沿用现有Python唯一owner、同轮严格G2与readiness流程；新版本只在首次原readiness扫描停点补一次只读快照，随即主动停止该诊断。问题：该停点的task293是否以原保存帧绑定command04 pending，或是可反驳此假设的另一状态？不要求盲跑UI来回答。

- 新增可版本化纯读取策略与行为测试；先RED后GREEN。验证真实原码、actual CPU/stop、四核完整整数行、任务表/TCB/栈界、known frame/caller，保留短读partial bytes和明确missing bytes。
- 运行时仅复用现有scan停点，无新断点/单步/额外等待；所有读取与同stop/full rows绑定，错身份/未知tuple取证不足则终止，不扩栈或重试。
- 原supported51路径在本诊断不会被运行；其零output pointer M1继续保留，不能归因给第25轮，也不能在未来重用前忽略。
- 一个新case、新盘、新manifest；父481显式文件期待保持，不刷新旧摘要。G2不足不执行快照UI请求。readiness128/held16/cap8及600/1200/1800预算保持。
- 新增独立离线重算和阴性控制，封存后单次owner quit与所属PID消失。实际尝试按顺序追加，无完整PASS或正式十轮声明。

执行方式沿用用户明确授权的main/inline/无需逐节点确认。此时只完成静态合同，未启动第26轮；累计仍25次cold、存储16 PASS/9 INCONCLUSIVE、完整PASS0、正式系列未开始。静态脚本和原反汇编在ignored scratch，不能把本note提交称为工具或运行证据已经全部版本化。后续稳定策略单独入库，运行依赖另做自包含恢复包，不含原固件。
