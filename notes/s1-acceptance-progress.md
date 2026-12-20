# S1 验收整合进度（Agent B）

更新时间：2026-12-20。Pi 39 已用 WSL root `run-in-ext4` 通道完成 fresh cases `007–016`，当前停在 `case-016` 收尾后。最新结果仍为 `G2 INCOMPLETE`、`formal PASS=0`。近期 case 的 QMP quit ACK 已为 `true`，snapshot 与 strict result 一致，owner/QEMU 已退出。UI 仍未闭合，case-016 在 MENU open 状态转换等待处结束。不要把启动成功或退出 ACK 单独记为完整原厂启动 PASS。

## 2026-12-20 · fresh cases 007–016 的动态边界

- `case-007` 首次绕过 sudo 环境阻塞并完成 strict startup，target op29/command-41 返回0，随后保留 later service transaction，UI 未通过。
- `case-008–011` 用连续的 released-scan、CENTER 逻辑等待和日期确认修复推进同一 owner UI seam。`case-011` 的 strict startup 成功，QMP quit ACK 为 true，但日期 prompt/return 状态仍未形成完整 UI 合同。
- `case-012/013` 取得地区与日期编辑、保存状态和 `clock_valid=0100` 的动态记录，确认返回转换仍耗尽。`case-014/015` 继续修正 stock input gates 和 HUD 释放条件。`case-016` 在 MENU open state transition wait exhausted 处安全收尾。
- 这些 case 都保留原始 strict ledger、startup evidence、UI adapter、snapshot、QMP 收据和退出状态。没有把跨 case 结果拼成 PASS，也没有过滤 command-3/4 或后续 command-41 的真实服务状态。
- 目前唯一可执行主线是修复未冻结的 UI seam 或原厂输入时序后，再开必要的 fresh strict case。正式合同仍要求同轮 G2、地区/日期、拍摄 HUD、MENU 打开/自然返回、返回后128个 distinct scan tick、snapshot 和 QMP ACK。


## 2026-12-20 · v6 UI scan seam安全点；fresh case-007待交互sudo

- case-006原始UI报告中，route/selector保持`0x1001`、modal为0、clock-invalid；13个输入边沿后状态未变化。旧`_gpu080_scan()`每次只调用`run_until([0x2e35e4])`，未single-step上次停住的CPU，故输入没有通过后续原厂scan被消费；固定128调用也只见9个distinct tick。
- `295b313` 只含`tools/s1_baseline/gpu080_strict_adapter.py`与`tools/s1_baseline/test_gpu080_strict_adapter.py`。v6在重复scan前single-step停住CPU；使用原已验证 held/released scan cadence；加入date prompt/saved、MENU open/return真实状态等待；post-return每条scan都验证HUD route/handler/selector/modal、valid clock及released input，并要求128 distinct ticks；edge事件写作计数，避免重复完整trace。没有改Guest、冻结源、B线或`tools/s1_live`。
- 20项adapter回归通过，另有`py_compile`、`git diff --check`、固定GPU080输入及negative controls通过。动态scan/state变化尚未由新VM验证。
- 紧接提交尝试case-007，启动命令在`sudo`读取密码阶段失败（本会话没有sudo缓存授权且没有TTY），因此私有ext4 wrapper和VM都没有运行。case-007路径仍不存在，QEMU/strict owner无残留，`_scratch/s1-coordination/vm.lock`空闲。可交互授权终端可用后继续同一新编号case-007，不能复用case-006。
- 目标command-41 `[293,141]` status0与后续`[30,143]` status`0xA007`仍逐笔保留，service sequence未变。case-006 QMP ACK仍unknown；formal PASS=0。

## 2026-12-20 · case-006 UI seam 完成输入链但未完成 distinct tick 门；case-007 被运行环境阻塞

- case-006 完成 strict stages 1–5、native init、DFS trace、owner snapshot，并在同一 controller/RSP/QMP owner 执行13个输入边沿：`menu-release-baseline`、region next/release/confirm、date confirm、MENU open/release、HALF down/up。目标 command-41 `[293,141]` 返回0，后续 `[30,143]` 返回`0xA007`；strict仍为`INCOMPLETE/unclassified_guest_status`，endpoint命中。
- `_scratch/s1-baseline-gpu080/case-006/guest/gpu080-ui-adapter.json` 记录`input_edges=13`、`scan_samples=128`，但固定128次scan调用只有9个distinct firmware tick，故adapter为`INCONCLUSIVE`，错误为`post-return scan window lacks 128 distinct ticks`。cleanup sequence10已接受且controller/QEMU已消失，QMP ACK仍`unknown`。
- 既有 GPU080 observer 代码证明 adapter 原先把selector地址`0x26c6a8c`当成route，且把128次调用误当成128个distinct tick；本轮已修正route=`0x26c6abc`、modal从scene `+8`读取，并将收集器扩展为达到128个distinct tick（最大4096调用）。同时把状态event改为事件计数，避免每条sample复制完整trace。提交为 `cdfb110`，没有修改Guest、冻结源、B线或`tools/s1_live`。
- 修正通过`py_compile`、`git diff --check`、GPU080 pins和negative controls离线核对。case-007仍未创建；依项目 ext4 launcher 运行时sudo要求交互终端，但当前API会话没有缓存授权，命令在VM前失败，未生成运行证据。当前保持G2 `INCOMPLETE`、QMP ACK `unknown`、formal PASS=0。

## 2026-12-20 · case-005 status5 的服务阶段合同已收敛


- 机器可读审计保存在 `_scratch/s1-baseline-gpu080/case-005/guest/status5-producer-analysis.json`（SHA256 `7b6677cf8a8e7d75f783a52963d640505ed331f91ea5d349065cec7348cd7d98`），对应 stock `stock-dfs.elf` SHA256 `bd9ac46a70ac37f8e77ef4472cc752a5c6e6c298a5a1fff869a254c33cc2a4d1`。新合同记录为 [GPU080 service phase contract](s1-gpu080-service-phase-contract-20261220.md)。
- 对 command `0x29`（decimal 41）按真实 ARM PC 计算，跳表字是 `0x1c464`，目标 `0x1c9e8`；该 handler `BL 0x16cf8`，返回 `0x1c9fc`，公共分发收口在 `0x1c540`。此前进度和机器审计中写成 `0x1c460 → 0x1ca04` 是相邻跳表字的偏移错误，原始审计文件保留不回写。
- op29 在 `0x16d98` 读取 `record+0xb4`，状态大于2经 `0x16d9c–0x16da0` 到 `0x16e88` 返回 `0xA007`。首笔状态1进入 `0x16e34 BL 0x16534`；`0x16534` 内 `0x16c18–0x16c58` 可写状态5，外层仍可返回0。保存 trace没有 `0x16c18/0x16c58` 动态停点，因此不宣称动态首写者已由该 store 直接捕获。
- 四个 case 都保存了同一后续响应顺序：command-41 `0`，command-3/4 `A00A/A002`，再一次 command-41 `A007`；case-004/005 的入口读数为状态1→5。stock command-3/4 handler 对状态5有独立阶段门，`A00A`是未满足门的返回，`A002`来自状态5后的恢复结果映射。command-41的0只完成该op29/RPC，不表示服务已ready接受下一笔command-41。
- 因此后续 `A007`按真实 later service phase 保留在 strict ledger，不能过滤、重排或清除状态。adapter 仅只读观察，现有 ELF/trace没有证明 startup-order 或 adapter 运行时修复。G2 `INCOMPLETE/matching_transaction_nonzero_status`，QMP ACK `unknown`，formal PASS=0。

## 2026-12-20 02:54 · case004 状态5写入者与单槽复用协议静态收敛

- ELF身份仍为case004 `stock-dfs.elf` SHA `bd9ac46a70ac37f8e77ef4472cc752a5c6e6c298a5a1fff869a254c33cc2a4d1`。原厂dispatcher `0x1c9e8` 读取 `r4` 请求结构，`0x1c9f8 BL 0x16cf8`，返回点 `0x1c9fc`，随后 `0x1ca00` 接收返回并回公共分发循环。case004 trace两次均为Guest CPU3、LR=`0x1c9fc`、同Guest VA `0x8da80`；第二次内容/context被改写。第一笔在第二次prepare前已返回0且controller记录strict `PAIRED_RESPONSE`。这是单槽dispatcher串行复用的协议形态；不是适配器并发重入。
- 通知链需区分Guest service return与host RPC completion：op29从`0x16cf8`返回`0x1c9fc`，dispatcher公共路径归还在`0x1c540`；strict response observer在`_scratch/qemu_harness/s1_startup_trace.py`记录外层RPC完成（case004 controller.log第140行首笔`0x29 0x0 True`，第152行第二笔`0x29 0xa007 True`）。内部辅助`0x19aec`由op29在`0x16dfc`调用，处理服务记录/状态提交，不是host通知函数。
- 状态5的动态最早生产点仍不能唯一确定。该ELF存在多个静态写5位置：`0x1458c`、`0x14650`及op29内部`0x16c58`；状态初始化`0x1be74`写1，成功/工作状态`0x16df4`写2。case004 trace只观察到op29入口首笔`+0xb4=1`、第二笔`+0xb4=5`，未记录各写点执行轨迹，故不能把其中任意一个称为本轮最早生产者。第二次状态判断`0x16d9c–0x16da0`将`>2`送往`0x16e88`并返回`0xA007`已由反汇编与trace闭合。
- 适配器是纯观察包装（`tools/s1_baseline/gpu080_strict_adapter.py` 的`_gpu080_dfs_observe`调用原observer并只读内存），UI gate未发输入；没有它生产第二笔的链证据。单buffer复用由原厂dispatcher结构决定，strict ledger仍将不同context事务分别配对。不存在安全的适配层状态清除/过滤修复；这会伪造Guest状态或隐匿真实RPC。
- 证据边界：静态请求/返回链与完成顺序已定位；状态5“最早动态写入者”仍为未知。禁止新增探针、重复case的限制使其无法在本轮动态补齐。G2仍`INCOMPLETE/matching_transaction_nonzero_status`，QMP ACK仍unknown，formal PASS=0。无新VM计划。

## 2026-12-20 02:39 · case004 第二笔 op29 因果链已闭合到 Guest 状态5

- 新只读函数 `gpu080_strict_adapter.py:adjudicate_request_cause()` 将同一 case 的 dispatcher snapshot、DFS event 顺序、strict response 顺序、controller log 和 UI gate 组合成机器可复核分类；输出保存在 `_scratch/s1-baseline-gpu080/offline-closeout-20261220-0239/case004-causal-verdict.json`，SHA256 `937adaac92dc8d96151758979f72af68e4907fd1eea2f5a087cfc73fb1e04ba9`。
- 分类为 `GUEST_REENTRY_AFTER_COMPLETION_SERVICE_STATUS_5`：两次都在原厂 dispatcher/op29，Guest CPU3，op29入口 LR `0x1c9fc`；请求结构同一 VA `0x8da80`，第二次改写 context `[293,141]` 为 `[30,143]`、payload word0 和 `+0x2c`。这证明同 buffer 后续复用/重入，仍没有证明上游生产者。
- 第一笔 op29 原厂返回0，之后 controller log 记录第一笔 command-41 strict `PAIRED_RESPONSE`，再出现第二次 dispatcher prepare；strict ledger response 也按 transaction1→transaction2。第二笔入口被动读到 `record+0xb4=5`，原厂 op29 直接返回 `0xA007`，没有再次进入底层设备探测。现有证据确认“完成通知后仍为状态5的原厂拒绝”，不能把状态5归因 GPU080/plugin、镜像后端或其它上游。
- UI 状态仍为 `UI_NOT_ADMITTED_G2_INCOMPLETE`，`input_edges=[]`，所以 strict UI gate 没有触发第二笔。现有 observer 为读取型，未构造请求。适配层已经补上缺失的因果分类；没有发现可改变 Guest 状态5或消除第二笔的运行时适配修复。
- 最终离线验证：18项 `test_gpu080_strict_adapter.py` 全部通过，py_compile 和 `git diff --check` 通过。G2仍 `INCOMPLETE/matching_transaction_nonzero_status`；退出仍 `INCONCLUSIVE:qmp_quit_ack_missing`；正式 PASS=0。不重复 case、不加探针。阻塞是原厂状态5的上游写入者/生产者和真实 QMP ACK，未形成新 case 的运行差异。

## 2026-12-20 02:20 · 请求身份与 strict 收尾实修：17项回归，case004保留INCOMPLETE

- `gpu080_strict_adapter.py --adjudicate-case _scratch/s1-baseline-gpu080/case-004` 已实际执行，退出2；新只读投影 `_scratch/s1-baseline-gpu080/offline-closeout-20261220-0220/case004-verdict.json` 绑定七份原文件字节SHA、同case/controller/QEMU/paused snapshot，未改旧case或冻结harness。
- dispatcher的112字节快照同VA `0x8da80`、内容/context不同，机器判定 `SAME_BUFFER_REUSED_AND_REWRITTEN`。payload `+0x20` 与RPC client packet不是同一身份字段；不再混称。原ledger仍保留两笔独立RPC transaction，严格重放每个response的实际transaction id，拒绝删除第二transaction、伪造status0、伪造success或错配response。
- 修复 `_adjudicate_exit()` 的真实漏洞：quit accepted和processes gone不再替代QMP ACK，需ACK显式true；case004 ACK unknown被拒绝，旧收据不回填。17项测试、语法、diff-check通过；首次测试字段层级错误与随后退出负控RED已记录于本轮执行，修复后GREEN。
- G2必要条件判定输出 `INCOMPLETE/matching_transaction_nonzero_status`，UI inputs仍空；此入口不是完整存储联合成功判定器，RPC全0也不足以通过init52/NVMe/geometry/block-read联合门，未将其伪装成已完成验收。没有HUD/UI闭合，更无正式准入或PASS。
- 明确阻塞：请求上游和状态5产生原因未定位，当前没有能改变真实Guest结果的已验证路径修复；不能用缩短窗口、过滤第二笔或放宽合同制造闭合。不再开无差异case，也不再加探针/审查循环。最小下一步须先有实际接入修复以及真实owner QMP ACK收据，再考虑唯一必要的新case；本轮保留PASS=0并停于该实证阻塞。

## 2026-12-20 case-004：第二笔入口服务状态为5

- 使用已核实 C4C=1、HALF=0、lens-release-high、GPU080本体/plugin、原 serial/argv 和新独立盘；首指令前输入回读正确，command1–5、native init、DFS observer完成。strict 结果为 `INCOMPLETE/unclassified_guest_status`，目标 `[293,141]` status0，后续 `[30,143]` status `0xA007`，endpoint命中。
- 动态只读状态：首笔 op29入口 `record+0xb4=1`，第二笔 `record+0xb4=5`。原厂反汇编的状态判断对 `>2` 直接进入 `0x16e88` 返回 `0xA007`；此前“状态2 busy、r2=30”的解释已纠正，不再使用。
- dispatcher-pre-op29 显示两次使用同一 Guest 请求缓冲区 `0x8da80`，第二笔是后续复用/改写，不能描述为两个独立 request buffer；context由`[293,141]`变为`[30,143]`，仍是 strict ledger中的独立 transaction。observer未构造请求，上游生产者仍未定位。
- UI gate因G2 incomplete阻止输入；首屏保留在 `_scratch/s1-baseline-gpu080/case-004/guest/rendered/frame-0000.png`，同轮 strict/paused/raw trace/退出收据均保留。quit accepted且进程消失，但QMP ACK unknown，formal exit gate不成立。
- case-004为本轮唯一新 case；不重复运行、不再增加探针。当前证据不足以归因 GPU080/plugin、镜像后端或其它 busy 源，正式 PASS=0。

## 2026-12-20 dispatcher-pre-op29 被动采集接线

- 原厂 dispatcher 静态代码在 `0x1c9e8` 读取 `r4` 请求结构的参数字节，并于 `0x1c9f8` `BL 0x16cf8`；`0x1c9fc` 是返回点。第二笔入口 `LR=0x1c9fc` 只证明同一原厂 dispatcher 调用，尚未定位 dispatcher 的上游队列生产者。
- adapter v3 在原 `DfsTrace` 安装后增加只读 `0x1c9e8` 事件，保存 dispatcher 的 `r4` 请求结构112字节和栈128字节；原 op29入口继续保存服务记录 `+0xb4`、函数 r2/r3 与 frame 邻域。没有 Guest 写入、事务过滤或判定变化。
- 11项回归、py_compile、diff-check通过。该接线产生与既有 case 不同的动态证据目标；提交后只运行新 case-004一轮，固定 C4C/HALF/lens/GPU080/独立盘并保留 strict 结果和截图。strict incomplete 时 UI gate继续阻止输入。

## 2026-12-20 参数解释更正与被动探针校正

- 原始入口寄存器显示第二笔为 `r1=0,r2=0,r3=0`；`[30,143]` 属于 request context，不是函数参数 `r2`。此前把 `r2=30` 与 `0xA007` busy 分支相连是错误解释，已在本记录追加更正，不修改历史 trace 或旧 case。
- 原厂反汇编仅建立条件可能性：服务记录 `+0xb4==2` 且第二参数 `r2!=1` 时返回 `0xA007`。当前 trace未保存第二次入口 `+0xb4`，因此不能声称 busy 已证实，更不能归因 GPU080/plugin 或镜像后端。
- adapter v3 探针现于既有 `DfsTrace.observe` 前被动保存 `+0xb4`、r2/r3 和 r11 frame 邻域，再让原 observer 继续；无 Guest 写入、无事务过滤、strict/UI判定不变。11项回归、py_compile、diff-check通过。
- 没有可验证的 Guest 修复，case-004 暂缓以避免无差异重复。后续只有在观测差异足够明确时才开唯一新 case；PASS仍为0。

## 2026-12-20 第二笔 op29：原始事务核对及被动状态采集修复

- case-002/003 原始 DFS trace 都记录首笔目标 context `[293,141]` status0，随后 CPU3 在同一原厂 `0x16cf8` op29 入口读取另一 request buffer：第二笔 context `[30,143]`，packet 分别为 `0x034363a4` 与 `0x034363a4`（Guest VA 不同），strict ledger 作为 transaction 2 配对到 `0xA007`。这是独立的后续 Guest 请求，不是 observer 生成或首笔重复响应。
- 同 SHA 原厂 `stock-dfs.elf` (`bd9ac46a…c2a4d1`) 的 ARM 指令显示服务记录 `+0xb4` 状态被读取；首笔执行路径在 `0x16df4` 写入状态2，忙状态分支 `0x16e80` 返回 `0xA007`。trace没有在第二入口保存该字节，因而动态状态值与请求上游仍待核实。现有 trace/QEMU日志未提供 GPU080 TCG callback 事件，镜像后端/plugin 因果均未成立。
- v3/v4 成功 G2 trace 各50项并止于首个 `op29_dispatch_return`；目标 context `[293,141]` 返回0。其采样截止边界没有覆盖 case-002/003 记录第二笔的后续阶段，不能证明相同范围不存在第二请求。
- `gpu080_strict_adapter.py` 升至 adapter v3：在 pinned DFS observer 安装后，包装既有只读回调，附记 op29入口记录索引、按原厂指令推导的 `+0xb4` 地址/值和 `r11` 64字节邻域。没有 guest 写入；不改 strict pairing、判定或 UI 准入。
- 离线 adapter 回归11项通过；Python编译、负控、diff-check通过。该提交修复“无法从 trace核实 busy 状态/帧上下文”的观测缺口，不是 Guest busy 状态修复。仅此一轮新 case-004用于同轮动态核验，保留 strict result 和首屏截图；strict 不通过时 UI gate仍阻止输入。

## 2026-12-20 case-003：对齐 GPU080 启动配置后的 strict G2 诊断

- fresh NVMe 起始 SHA `ca31154b…17e54b`，与 v3/v4 strict G2 对照和 case-002 使用同一 seed；program SHA `1fd2db11…cca0f06`。QEMU/plugin 为 GPU080 固定版本；argv 对齐 explore-282/283 的 C4C/HALF 参数顺序、`s1-original-axi-24` serial、plugin末尾位置。
- 首条 Guest 指令前 paused 状态回读 C4C=1、HALF=0；RTC peer lens-release-input从false写true并回读true。startup输入收据记录guest instruction未开始。command1–5、native init wait、DFS observer均完成。
- strict G2 endpoint命中但 `INCOMPLETE/unclassified_guest_status`。target op29 `[293,141]` status0，第二笔 distinct op29 `[30,143]` status `0xA007`，与case-002相同。trace事件数量286（case-002为325）；没有证据证明预置或observer窗口变化是因果，保留完整原始证据，不过滤事务。
- UI seam same owner运行并阻断于G2 gate：`UI_NOT_ADMITTED_G2_INCOMPLETE`，无输入边沿/scan sample。snapshot 009 与 strict result一致。运行中的第一版cleanup monitor等错日志名，监督者在确认queue无pending和snapshot/PID一致后经owner request仅发010一次；accepted且进程消失，QMP ACK未知。独立收据 `supervisor-quit.json` 与初始adapter错误记录并存。
- 已修正 monitor 等待逻辑为核对 `strict-result.json` 与 `strict-paused-state.json` 身份/outcome/sequence；错误退出时仅在能证明同case直属QEMU时发单次清理请求。10项离线回归、py_compile、diff-check通过。
- 此轮不是完整GPU080 UI/G2候选，也不是PASS。正式验收仍0；下一步静态追踪两轮共有的第二笔context `[30,143]`，不放宽strict判据或沿用旧case。

## 2026-12-20 · case-002/003 第二笔 op29 的只读来源诊断

在 case-002 与 case-003 的 `dfs-service-trace.json` 中，事件顺序一致：Guest CPU3 首次进入原厂 DFS `op29`（PC `0x16cf8`，请求 context `[293,141]`）并完成低层设备探测、PCI power/sysfs/NVMe 打开、geometry ioctl 和 mount；随后返回 status `0`。同一 Guest CPU3 随后再次进入 `op29`，请求 context `[30,143]`，dispatcher 返回 `0xA007`。两轮 transaction packet 分别是 `0x03a63e50` 与 `0x034363a4`，第二笔都不是第一笔 packet 的重复响应。

使用同一轮随 trace 保存、SHA 固定为 `bd9ac46a70ac37f8e77ef4472cc752a5c6e6c298a5a1fff869a254c33cc2a4d1` 的原厂 `stock-dfs.elf` 反汇编，`0x16cf8` op29 分支可解释拒绝状态：当服务记录状态字节 `record+0xb4` 为2且第二参数 `r2 != 1` 时，代码将返回值设为 `0xA007`；本次第二请求的 `r2=30`。这证明错误来自 Guest 实际调用到原厂服务的忙状态路径。observer 的 `DfsTrace.observe` 只校验指令、读取并保存寄存器/内存、追加断点，没有构造请求或写 Guest 状态。

目前未定位第二个 op29 的上游请求发起者，也没有第二次入口处服务记录的原始 `+0xb4` 值，因此不能进一步声称由“重复启动请求”、GPU080 plugin、QEMU 组合、init52 或观察窗口引起。case-002 与 case-003 完全复现；GPU080 282/283 的启动输入预置未改变 strict outcome。历史 v3/v4 successful evidence 仅保存一笔目标事务且 DFS trace 只有一次 op29 入口，但采集边界不同，不能据此排除较晚 Guest 请求。

判据继续保留全量观察到的 matching command-41/op29 transaction；第二笔仍使 G2 `INCOMPLETE/unclassified_guest_status`。不改合同、不滤除事务、不发 UI 输入、不启动新 VM。下一步若继续，需只读追踪第二个 DFS 请求的 caller/服务状态产生路径；无法取得发起链时应明确记录阻塞并维持当前诊断结果。

## 2026-12-19 compose_observation deadline 修复


- 真实 `_scratch/s1-baseline-gpu080/case-002/guest/requests/008.accepted` 含 `strict_deadline=time.monotonic()+45.0`，原提交代码只替换 `+` 前缀，理论上会拼接成重复数值。该 008 实际请求没有 UI hook；009 是 snapshot 请求。
- 现在 adapter 校验 strict observation 的 deadline 数值必须与 `--observe-seconds` 相同，然后保留原始语句不改写；只插入 UI seam。使用真实 008 accepted 文本组成后，deadline 仍唯一为45.0，生成代码 `ast.parse`/`compile` 通过。
- 当前 adapter 回归10项全部通过，包括真实009 snapshot 请求识别、真实008 observation 请求编译与 cleanup join 异常记录。py_compile、GPU080 pins、负控、diff-check 通过。
- 本次修复待限定路径提交。提交后按 steer29 继续 case-003 有界诊断。

## 2026-12-19 adapter v2：事务对照、启动输入与收尾修复


- v3/v4 与 case-002 起始盘 SHA 相同（`ca31154b…17e54b`），Guest `loaded-program.bin` SHA 相同（`1fd2db11…cca0f06`）；目标 op29 packet/context `[293,141]` 三轮都返回0。case-002 第二笔 command-41/context `[30,143]`/`0xA007` 是新事务，保持 strict incomplete。现有证据未证明 QEMU/plugin 差异是该响应的唯一因果。
- 对齐 GPU080 explore-282/283 启动输入：C4C bit4=1、HALF bit4=0；QEMU 首条 Guest 指令前验证机器 QOM、将 RTC peer lens-release 从 false 设为 true 并读回。argv 保留原 NVMe serial、GPU080 QEMU/plugin 和 plugin 末尾顺序；完整输入预置写入同 case 收据。
- 依据 case-002 `requests/009.accepted` 修正 snapshot 检测；严格记录完成后才由 monitor 请求一次 quit。snapshot 缺失或 wait/cleanup 异常记录为 retained/inconclusive；不重试 quit，也不把 process gone 当 QMP ACK。
- 验证：adapter 回归9项通过，`py_compile`、GPU080 pin、负控、diff-check 通过。首次增加 accepted 请求回归时测试因测试模块漏导入 `json` 失败；补齐后9项全部通过，首次失败保留在工作历史中。
- 下一步按 steer29 使用 case-003 做单轮有界诊断；先验证新编号、独立盘、空 vm.lock 与唯一 owner。strict G2 不完整则 UI gate 阻止输入。完整 UI 状态机与正式准入仍未完成，formal PASS=0。

## 2026-12-19 本轮 adapter 动态诊断与当前阻塞


- GPU080 QEMU/插件/receipt SHA 固定核验通过；启动命令行证实 plugin 在首条 Guest 指令前挂入，plugin 使用零参数 ABI。QEMU trace 未输出可独立核验的 GPU callback 文本，因此不声称回调已经发生。
- 目标事务成功响应后又有同轮第二个 op29 非零状态。现有 strict chain 把全部匹配 op29 status 纳入 outcome；本轮按 `INCOMPLETE` 保留，不忽略后续事务，也未进入 UI。原始材料完整留在 `_scratch/s1-baseline-gpu080/case-002/`。
- G2 baseline QEMU 9.2.4 不导出 GPU080 plugin 需要的 `s1_gpu_natural_event`；离线 profile gate 拒绝该组合，未启动不兼容二进制。
- adapter 已修复观察请求 seam 的时间识别，未来若 strict G2 完成可在同一 RSP/QMP owner 请求中运行 UI seam。现有 seam 仍是有界输入/状态诊断，完整 GPU080 日期、菜单返回、fresh帧、128 tick尚未迁入；strict owner 也没有 QMP quit ACK receipt。因此当前只保持诊断。
- 下一步追踪 `0xA007` 与严格观测停点/路径的关联，保留全量 op29 contract。任何改变必须经新鲜同轮证据，不用过滤事务或降低判据获得 UI 准入。

## 本轮 adapter 安全点

- adapter 只创建一个 strict owner；不会调用 GPU080 探索 runner 的 QEMU 创建逻辑。新 case 先复制独立 seed→NVMe，再由 strict owner 使用同一盘、同一 QEMU、同一 controller/RSP/QMP 继续。
- 同轮 UI seam 当前记录 reviewed QOM 属性读回、原始 scan stop、输入边沿和状态字；它是有界诊断入口，尚未替代 GPU080 完整 observer 的日期/菜单/帧/128 tick 合同，也不把独立 explore-282/283 画面拼入该 case。
- 负控：缺 G2 时 UI 不准入；UI case id 不同判 INCONCLUSIVE；quit ACK 缺失即使进程码为 0 也判 INCONCLUSIVE；owner 必须由 PID、controller parent、QEMU parent 和同盘 argv 共同证明。`--check-inputs`、`--negative` 不启动 VM。
- 当前尚未取得同轮 raw guest 现场，未启动正式首轮；下一动作是先重新检查 steer29、编号和 vm.lock，再以新 case 做一次有界诊断，核对 plugin 早期 trace、G2 storage receipt、UI seam 原始输出和 QMP quit ACK，失败保留原始现场并继续修 adapter。

## GPU080 UI 与 G2 同 owner 接入判定

- GPU080 282/283 的 UI 数据来自独立探索 owner/QEMU、独立盘和 `gpu080_date_delay.py` observer 链。画面、真实输入和返回后 128 distinct ticks 可逐轮复核；QMP quit ACK 缺失仍是失败的 owner 退出门，QEMU return 0 不等价于 ACK。profile 缺少 `qemu.git_commit`，intake 为 `NOT_ADMITTED`。这些 JSON 不可当正式 case 的同轮证据。
- G2 正式 owner 使用 `_scratch/qemu_harness/s1_baseline_runner.py` 与 `s1_strict_startup.py`，执行冻结 command1–5/native init wait，并在同一 trace 中产生 startup/G2 数据。旧 G3 入口证明 UI 可在 command5 后沿相同 owner/controller/QEMU 继续，且先取同轮 live G2；其当前 UI 覆盖只到首次设置/region 过程。
- 最短可行整合方向是从旧 G3 同 owner 生命周期派生全新 `tools/s1_baseline` A 子入口：先完整 G2 gate，再在同一 VM 中按 GPU080 已验证的真实输入顺序与安全上限跑日期、HUD、菜单、自然 HALF 返回、fresh 返回帧与 128 distinct ticks。该 runner 必须绑定同一新 case id、manifest/profile、binary/plugin、seed→独立盘、startup 时间线和唯一 owner，并在 G2 证据不足时不进入 UI。GPU080 的探索 owner 本身与 strict G2 owner 的入口不同，不能简单把现成报告搬入正式合同。
- QEMU/plugin 的早期接入点已定位：GPU080 `s1_gpu_events` 是零参数 QEMU TCG plugin，只在固定原厂 GPU 地址注册执行前回调，device 端继续负责身份、映射和限额检查；GPU080 `--check-inputs` 只读通过，25343 项链与 binary SHA `e620660e…e580f6`、receipt `5a6a6a10…b3f4c537` 固定。G2 strict launcher 在 QEMU `-S` 后、guest 首指令前可加载 plugin，通过 `--extra-arg=-plugin` 和固定 plugin 路径安装。因此 passive GPU lifecycle capture 可以覆盖 init52/op29 前的同一 VM；它不替代 G2 RSP 存储链、G3 原生帧或 UI 交互证据。此为静态兼容判断，尚未在 G2 owner 中动态加载 GPU080 plugin。
- 当前 GPU080 专属 observer 仍不能直接嵌入 strict owner：它把 QEMU 起机和 GDB stop ownership 封装在自己的 runner 中。最短接法是新建 strict-owner adapter，在新 A case 中先跑完整 G2，再让同一个 owner/controller/QEMU 继续 UI；将 GPU080 已验证的日期/HUD/菜单/真实 HALF 自然返回/fresh 帧/128 distinct tick 门控迁入该 owner，绑定同一 media/QEMU/owner。旧 G3 子入口证明“G2 后同 owner UI”可行，但目前只跑到首次设置/region UI，不能代替完整 GPU080 流程。
- 接下来制作独立 A 子入口与 GPU080 UI observer 的 strict-owner adapter，固定 plugin+QEMU 来源及早期事件顺序；保留全部原有 G2/GPU/输入/时间/退出守卫，并实现 same-case G2→UI 事件/帧关联。新增判定器与缺失 G2、跨 case UI、binary/plugin/盘/owner 身份不符、QMP ACK 缺失负控；先隔离离线接线及有界诊断，不跳过正式准入/冻结。
- 必需负控：缺少 G2 完整链时 UI 不运行；UI 引用旧 case、不同盘/seed、binary/plugin/profile 或 owner 身份时判 INCONCLUSIVE；QMP ACK 缺失单独阻断 formal PASS，即使 process return 为 0；伪造菜单/返回帧或不满 128 distinct ticks 不通过。G0–G5 正式合同和新 case 准入/冻结/来源/唯一 owner 门槛仍全部保留。

## 当前正式验收状态

仍为 `NOT_READY_FOR_INTEGRATION`，`formal_pass_count=0`，G2 storage 未与 GPU080 UI 同轮整合，首次正式单轮未启动。下一步按上述接入方向实现独立 A 子入口和判定/负控；不启动正式十轮，不操作 B 线、实体机或第三方固件。

## 当前离线证据与覆盖边界

- `python3 -B tools/s1_baseline/check_workspace.py`：PASS；923 个输入、514 个冻结源码、45 个恢复包外文件、930 个不同文件；`s1-rtos` 可用。这是工作区基线检查，不是启动证据。2026-12-14 本轮复核仍为 `v20 OK`，相同计数，`isolated=False`。
- 探索只读接入：`tools/s1_baseline/exploration_intake.py`、`test_exploration_intake.py`、`acceptance_profiles.md`；合成套件 21 项通过，2026-12-14 本轮再次复跑 `python3 -B -m unittest -v test_exploration_intake`，21 项全部通过（0.062 秒）。输出限定 `NOT_ADMITTED`、`formal_pass_count=0`，G6/G7 为未执行的准备计划。尚无 Agent A 真实发布 JSON，未导入其材料。
- `_scratch/actual45-v22-work/agent-b-lifecycle/` 完整离线套件 39 项通过，包含迟到 acknowledgment、非阻塞 host 封口和 terminal 检查。2026-12-14 本轮再次运行 `python3 -B -m unittest -v test_lifecycle_deadline test_completion_transaction test_host_transaction`，39 项全部通过（4.244 秒）；其中 `test_host_close_between_bridge_check_and_commit_exposes_race` 与 `test_bridge_commit_before_host_close_is_also_unserialized` 是刻意确认竞态仍可复现的反例探针，不能作为修复通过。该套件尚未证明终态创建与 request rename/同步副作用原子协调，仍需共享 admission/commit gate。
- 本轮对 v22 preview 与 canonical runtime 的静态接线检查发现：`candidate_v22.main()` 仅在 `run` 分支使用 `_fresh_owner_v22._finite_bridge_module.install_owner_host(candidate)`，worker 则从 lease 传入 deadline；`support/fresh_owner_v22.py` 仍委托继承的 `drive_owner` 与调用者提供的 `submit_request/deadline`。`agent-b-lifecycle/prepare_lifecycle.py`、`lifecycle_deadline.py`、`completion_transaction.py` 与 `host_transaction.py` 均未被 preview/canonical candidate 引用；`candidate_v22.source_paths()` 的有限 bridge、fresh-owner 与 v22 固定来源 pin 集也未纳入这些 helper。故 lifecycle helper 的独立测试不代表已接入候选；当前仍缺 authenticated shared deadline/scene seam 与候选级共享 admission/commit gate，不应仅因 preview 标为 NOT_ADMITTED 而把工程接线当作不可做。
- 2026-12-14 本轮重跑 lifecycle/transaction 离线套件 39 项全部通过；其中两项明确保留 host-close/request-rename 与 bridge-commit 的 check-to-commit 竞态。另运行 `test_unmet_candidate_contract`，3 项按预期失败：transaction host 绕过 supplied authenticated submit 并触达 raw save、candidate 入口没有 lifecycle adapter 引用、`_V22_SOURCE_FILES` 未包含 adapter。只读 auth-flow-review 沿 `candidate.main → _run_case_v22 → fresh_owner.install → drive_owner → owner.submit_request` 核对确认真实运行路径仍使用 legacy runner publication；`install_owner_host` 只做 gate/quit ledger 检查后转调原 submit。隔离 `candidate_lifecycle.install_host/install_controller` 与 shared `CompletionDecision` 尚未被候选调用；直接替换 submit 会丢失认证策略，直接再调用原 callback 会重复发布。接线前需有独立 authenticated preflight、exactly-once publication 和共享 admission/commit gate，并加入从真实候选 seam 驱动 fake host/controller 的离线回归；本轮未运行 candidate。
- v22 `round8-lexical-integration/preview` 为 `PLAN_ONLY_NOT_ADMITTED`。历史成功投影 run-01 的守卫/预算/运行时契约 76 项、run-03 的桥接/认证/支持执行/launcher 50 项及另外 3 项组合探针，仅证明各自 fixture 行为；无修改时，当前 run-03 的 `test_full_source_v22.py` 因两处引号语法错误在加载阶段退出 1。
- 失败记录必须保留：首轮 `agent-b-offline/validation.log` 为 `test_outer_budget_v22` 导入时 `ROOT` 未定义；fresh run-02 的 `BridgeRequestProjectionV22Tests` 子进程因 `ModuleNotFoundError: bridge_adapter_v22` 退出 1。源码对照确认该测试子进程硬编码候选目录；fresh run-03 将路径限定到 fixture runtime，明确模块组合执行 50 项、退出 0，用时 117.032 秒，其中 `BridgeRequestProjectionV22Tests` 被重复点名执行。两次运行的 fixture runtime Python 源码前后 SHA 均未变化；日志和 manifest 保存在 `_scratch/s1-acceptance/run-48bld9r3/`。成功子集不抹去失败，也不构成候选或 guest 通过。
- 为解除 canonical recipe suite 的语法加载阻断，在 `_scratch/s1-acceptance/canonical-source-tests/fixture-etsb4j9q/runtime/` 新建了 run-03 完整隔离副本；原始 runtime 中两条生成代码断言含无效嵌套引号，且原两条断言针对历史绝对路径，与 canonical `expected()` 输出不符。仅在新副本恢复 `round8-lexical-integration/preview/test_full_source_v22.py` 中这两条相同断言后，`test_full_source_v22` 10 项通过、退出 0；原始 run-03 的 Python 源码 hash 前后相同。此结果证明配方映射/收据/固定来源契约，不是完整 v22 测试套件或当前最终候选通过。
- 旧 `_scratch/s1-acceptance/recovery-drill/run_drill.py` 仅手写两个合成成员的 tar/hash 校验，明确 `used_v22_entrypoints:false`，只故意执行内容篡改负例。历史 `88452749…437993` 与后续 `60f3a26e…a69b5657` 是先后记录的归档摘要；归档已删除，无法重算旧字节、成员或 SHA 变化原因。它们不能证明真实恢复实现覆盖。
- 新 `_scratch/s1-acceptance/real-recovery-gate/run_gate_drill.py` 直接执行 v22 依赖的真实 `gates_v4.create_source_recovery/verify_source_recovery`，先核对历史 freeze SHA 和 gate SHA。经独立只读复核的 `run-gmxnha78/result.json` 记录 20 项通过：3 项正向检查及 17 项拒绝检查，覆盖 scope、source/external pin、缺少/额外/重复/绝对/遍历成员、软/硬链接、目录、内容/index 篡改、截断、输入软链接、外部内容变化和 create-only。归档、原始合成输入及恢复副本均保留；归档 SHA256 `713dce0c82361ecc23d405e2e2a7748e0827f662c934b9eb586e111fabb2e18e`，状态 `SYNTHETIC_REAL_RECOVERY_DEPENDENCY_ONLY`，formal count 0。独立审查确认 freeze/gate/harness/archive SHA 与 18 个输出摘要相符，无重要缺陷。
- 为保留实际进程退出证据，另一次同脚本运行退出 0，原始 stdout/stderr 与 runner metadata 在 `_scratch/s1-acceptance/real-recovery-gate/run-3_6aw7lp/`；该次归档 SHA256 `aacffee06716a505598c7ffb662c8a5838cbf46d7a3a792c008b1766bc7a0368`。首次 runner 记录写入路径时发生 runner 自身 JSON 解析错误并保留该临时产物；修正解析后再次运行成功。两次均为合成依赖级演练。
- run-03 全量 canonical discovery 的首个隔离副本因 `support/fresh_owner_v22.py` 用 `parents[3]` 推导仓库根目录、复制深度变化而导入失败：136 项已运行，退出 1；日志 SHA256 `2662af4d955dcf305e00726cff04b6558cb840c298766d0772731ca85b713cba`。在新的隔离副本仅调整该 support fixture 的仓库 root，并把两条无效/过时生成代码断言恢复为 canonical preview 输出后，8 个模块共 147 项通过、跳过 1 项（需授权 compatibility runner），退出 0；耗时 131.794 秒。原始 run-03 Python 源码前后 SHA 完全相同；fixture 调整、完整日志和结果 manifest 保存在 `_scratch/s1-acceptance/canonical-source-tests/full-6_4isz_v/runtime/`，日志 SHA256 `2b1c5b13868ebcd2b2c15351fadc8b5417354ed2ee9ef0c2b6500c08f58ce799`。这证明经明确 fixture 路径映射后的离线 suite，不是未修改原始副本的通过，也不构成候选/guest/formal pass。
- 新增真实 v22 recovery wrapper 合成演练，直接调用 `recovery_v22.create_recovery/verify_recovery`，使用仓库中实际固定 stock/oracle pins 及一个合成 runtime source。12 项通过，覆盖正向 create/verify、错误 binding 在写入前拒绝、不同 verify binding、fixed oracle/stock membership、普通 runtime 不可错分为 external、manifest/receipt/archive 篡改拒绝；记录与副产物在 `_scratch/s1-acceptance/recovery-v22-wrapper/run-zt9sdnu5/`，状态 `SYNTHETIC_V22_RECOVERY_WRAPPER_ONLY`、formal count 0，wrapper SHA256 `26266dd1ae0af4cae655b869f55f0673267dd34223a302ba43ce1248ac0be6d0`。独立只读审查确认此覆盖与 v4 通用 gate drill 互补；尚未覆盖历史 recovery receipt 继承/lineage、所有 binding 字段的独立负例、正式 freeze/admission/capture/launch，也不证明固定输入的业务来源真实性。
- 后续离线核查调用 canonical fixture 的真实 `recovery_v22.inherited_recovery_inputs` 与 `verify_recovery`：38 项通过。验证了 immutable v10 freeze 锚点下的 receipt/archive 固定 SHA、历史成员验证与 external-pin 继承、缺失/错误锚点拒绝、task/case/adapter identity 变体、四个 SHA binding 字段的缺失/格式/合法但不匹配变体、HEAD 变体，以及已有合成包装层正向 roundtrip；输出 `_scratch/s1-acceptance/recovery-v22-wrapper/lineage-cglh3ft3/result.json`，脚本 SHA256 `ff086ae455631b5aa22f530e4c6cbafd4e70840e7a0a3be1167a32150e653bcf`，状态 `OFFLINE_V22_BINDING_AND_PINNED_HISTORY_ONLY`。本演练导入 recovery_v22 时会执行被固定 SHA 校验的 gates_v4、historical_recovery_v10、admission_v10 等 helper 顶层代码；它不从历史归档恢复或执行 source payload，也未调用历史正式入口。独立复核确认结果 38 项与 harness 一致，固定 freeze/receipt/archive 摘要及正向 fixture 未变化；本地 harness 使用 Python `assert`，其实际通过运行未启用 `-O`。identity/SHA 格式/HEAD 格式负例以私有 `_binding` 检查为主（None 覆盖 `.get` 缺失分支），不能据此声称穷尽所有输入变体；合法但不同的四个 SHA 字段另由 `verify_recovery` 负例覆盖。名为 `no_historical_or_positive_mutation` 的检查实际只重验历史三份文件摘要，不检查 positive fixture；独立审阅额外确认 positive 文件未变。该结果 JSON 不含独立 stdout/stderr 与 runner exit metadata。

## 后续可执行工程与真实限制

`NOT_ADMITTED`、preview、baseline false、PENDING 及未启动 VM 是准备/流程状态，不是缺少离线开发授权。历史记录中“无获准候选所以不接线”的表述过宽；可以继续在新隔离副本修复测试、整合源码和验证构造/pins，不发布 READY，也不执行正式入口。

1. 完整 8 模块离线 discovery 已在显式修复复制深度的隔离副本完成；需要保持原始 run-03 未改动并保留该 fixture 映射限制，且任何新身份变更后仍需重新验证。该 suite 仍不等于当前最终候选身份验证。
2. 将 lifecycle successor 的 host/controller wiring、共享认证 deadline、scene 与同一 monotonic clock 接到隔离配方，同步 `NAMES`、source membership 与 pins。先补共享 admission/commit gate 及 close/request/commit 竞态回归；现有 wrapper 不足以证明 close 后没有副作用。
3. v22 恢复包装层的固定成员、control manifest、binding、receipt、历史固定锚点继承/lineage 与 binding 字段变体已在合成/离线 fixture 覆盖；仍需明确其与真实正式输入覆盖的区别，不可当作正式恢复验收。
4. Agent A 的真实发布 JSON、G6/G7 正式执行、可信 capture、正式冻结/准入和实际启动证据是后续独立门槛；不能反推为禁止本轮离线工程。

同步 Python/native 调用无法安全抢占；超时后不能声称调用或 owned process 已退出。sidecar 方案依赖共享目录的 create-only 可见性和同一 monotonic 时钟域。正常退出仍需已有 `processes_gone` 证据。

## 正式验收状态

未启动 VM；未连接或操作 QEMU/GDB/QMP；未消费正式许可；未运行实际冻结、准入、正式捕获或启动。没有正式 G6/G7 执行，也没有 Agent A 真实发布材料。不得把以上离线/合成通过描述为正式验收、固件 PASS 或实际启动通过。生命周期完成并经复核前，不发布 `READY_FOR_INTEGRATION`。

提交仅限既定四个白名单路径；本轮只更新此进度说明。提交前持 `_scratch/s1-coordination/git-write.lock` 的 Linux `flock`，核验 HEAD、空 index、白名单差异并 exact-path stage，保留其他贡献者改动。新增验证及材料在忽略的 `_scratch` 内，未加入正式配方或提交。

## 历史进展记录（以当前结论为准）

## 2026-12-14 lifecycle 事务接口复核更新

- 新增事务提交确认凭据：controller 在桥接提交回调成功后写入 create-only `bridge-commit` receipt；host 仅在 winner、接受请求、controller 投影与提交凭据一致时报告完成。缺少凭据时效果为 `unknown`，不会重发；桥接提交失败即使 winner 和 legacy 投影已存在也不会被 host 当成成功。
- 修复 seq010 有限 snapshot 分支的外层状态与 receipt 更新；通过 snapshot helper 的受约束读取验证 G2 输入，拒绝 symlink；发布异常会关闭有限桥并记录 publication capture。预存的同字节 completion 投影也拒绝复用。
- `python3 -B -m unittest discover -v` 在 `_scratch/actual45-v22-work/agent-b-lifecycle/`：30 项通过，包括 host ack 缺失未知、提交失败不产生 ack、seq010 symlink 与失败关闭。仅离线 fake/合成测试。
- 接口审计确认 `round8-lexical-integration/preview` 是 preview，不能代表最终候选；候选 factory 尚未调用 `prepare_lifecycle.install_host/install_controller`，生命周期模块也未加入 authenticated source pins。只读探索 intake 仍是 NOT_ADMITTED 计划输出，不是 launcher。故当前工作是事务 adapter 实现和接线准备，不是已完成候选集成，readiness 继续为 `NOT_READY_FOR_INTEGRATION`。
- 当前 checkout HEAD 为 `7ce118fdc9b1f74dd04f4dfb5666353fffa8e043`。该并发提交只修改探索进度文档与探索 runner；本轮未改动这两处。大量旁支未提交改动保持原样。lifecycle 文件位于 Git 忽略的 `_scratch`；本轮未暂存或提交。后续提交必须在协调锁下 force-add 仅限白名单路径，并先重新核验 HEAD、授权差异与并发改动。

## 2026-12-14 终态封口与候选接线审查

- `CompletionDecision` 新增 create-only `completion-decisions/terminal.json`。host 在缺少 bridge commit acknowledgment 或发现失败/未提交 completion 时永久封口；`claim_completion` 与 `finalize_completion` 检查封口，host 后续提交先检查该凭据。迟到 acknowledgment 不会重新开放 host transaction。
- 新增的迟到确认回归单测通过；`python3 -B -m unittest discover -v` 在 lifecycle 目录全量 31 项通过。验证仅覆盖离线 fixture，不能证明候选实际接线或跨进程真实 launcher 行为。
- `test_lifecycle_deadline.py` 仍保留 wrapper-only 顺序竞态探针：没有共享事务 decision 的旧包装器在 close/commit 交错时会出现 completion projection 与 unknown close 不一致。该结果用于限定旧路径，不是此次 transaction adapter 的通过证据。
- interface-audit 确认 `_scratch/actual45-v22-work/agent-b-offline/runtime/candidate_v22.py` 对应 `OFFLINE_FIXTURE_ONLY_NOT_ADMITTED` 投影，candidate SHA 与 original SHA 不同，validation returncode=1 且 formal pass count 为 0；不能当作获准非-preview候选。runner 每 case 创建 scene 并产生绝对 deadline，但 worker lease 到 controller bridge 没有共享、认证的 deadline 注入；observe 08 controller 另设 330 秒 deadline。故不接线、不运行候选。
- `NAMES`、`source_paths()` 与完整 source membership 有明确双层 pin 清单和精确集合测试；以后新增 lifecycle source 必须同步更新 pin 与 membership，并补 deadline 传递、过期、超预算、scene 绑定及 hash 拒绝测试。
- readiness 维持 `NOT_READY_FOR_INTEGRATION`。未操作 VM/QEMU/GDB/QMP/actual44，未运行正式冻结、准入、捕获或启动，未消费许可；lifecycle scratch 文件仍未暂存或提交，其他贡献者修改保持原样。

## 2026-12-14 非阻塞终态与只读 intake 复核

- 追加跨进程停顿回归：子进程持有 transaction advisory lock 时调用 host 结果判定，旧实现未在 0.5 秒内返回，测试按预期失败，证明阻塞 flock 会让 host 等待超出剩余 deadline。
- 修正为 terminal create-only receipt 可立即封口；host 对 ack/result 使用非阻塞锁争用，锁忙立即返回持久 `unknown`，不重试。全量 lifecycle/transaction 离线套件 36 项通过。该保证仅限有界等待、unknown 结果和禁止重试；已进入的同步 bridge commit 仍可能在封口后继续，不能声称取消或回滚副作用。候选级原子 commit/close seam 仍是阻断项。
- 再运行 `tools/s1_baseline/check_workspace.py`：v20 OK，923 inputs / 514 sources / 45 archive-external / 930 distinct files。合成恢复演练成员摘要通过、篡改拒绝，状态仍 `SYNTHETIC_RECOVERY_DRILL_ONLY`，archive SHA256 `60f3a26e20f7655263e3c71c5ce4ecde35b0e7b4593dd2c11930eac0a69b5657`，formal pass count 0。
- `explore-interface` 对三个只读 intake 材料的审查发现 `acceptance_status: PASS` 在没有 formal scope 时未被拒绝；新增回归先 RED，再将 `acceptance`、`acceptance_status`、`acceptance_result` 明确设为正式声明上下文。该回归和完整 intake 套件现为 21 项通过；argv 路径只检查、不执行，静态 lstat 竞态不构成当前执行风险。
- 正式候选/Agent A 发布材料、共享认证 deadline seam、G6/G7 正式运行和冻结/准入证据仍缺失。状态维持 `NOT_READY_FOR_INTEGRATION`；不启动 VM、不操作 Agent A case，不把合成结果作为正式验收。
- 最新独立终态审查后新增三项 RED→GREEN：host 在全部结果证据检查后末尾读取 terminal；finalizer 在 ack 发布及读回后末尾读取 terminal；controller bridge admission 在绑定共享 decision 时检查已存在的 terminal。跨进程测试暂停迟到 ack 发布，host 不等待锁即 seal `unknown`，放行后 finalizer 报错，后续 host 仍为 `unknown` 且 sequence 2 未发布。
- 完整 lifecycle/transaction 离线套件现为 39 项通过；intake 21 项通过；v20 workspace 检查仍通过（923 inputs / 514 sources / 45 archive-external / 930 distinct files）。旧 36 项与 20 项分别描述前一轮测试集。
- 线性化定义限定为 marker 原子 no-replace 创建永久关闭；host 成功与 ack 生效各以锁内证据核验/ack 读回后的末尾 terminal 检查为线性化点。ack 物理文件即使在迟到竞争后出现，也不能压过 terminal，host 结果仍为 `unknown`。marker 可在 `_close_exists()` 后、request rename 前出现，文件协议不能原子阻止 rename；controller 仅能在下个 bridge admission/check 观察已存在 marker，检查后仍可能被暂停。terminal create/fsync及同步副作用也无 hard-real-time 取消保证，候选仍需上游共享 admission/commit gate。

## 2026-12-14 authenticated preflight 接缝复核

- 复读 `_scratch/actual45-v22-work/agent-b-lifecycle-isolated-v1/tests/test_unmet_candidate_contract.py` 与 `candidate/test_lifecycle_wiring_v22.py`：合同探针要求认证策略拒绝时先于任何 raw save 发生，且候选入口和 source declaration 都真实引用 adapter；wiring 测试目前只覆盖共享 decision、scene/deadline 和 guarded run，不驱动候选 main，也不证明认证提交或 exactly-once。
- 沿真实离线调用链检查 `candidate_v22.strict_owner → fresh_owner_v22.install → drive_owner → owner.submit_request`：当前 `owner.submit_request` 被作为唯一执行提交的 side-effecting callback；`prepare_lifecycle.install_host(..., decision=...)` 会以 `host_transaction.submit_request` 替换所传 callback。现有 API 没有拆分出的认证-only preflight；直接保留 callback 会沿 legacy runner 发布，先调用 callback 再事务发布会重复发布，直接替换则丢失该认证策略。故当前不能安全增加可执行的 authenticated-preflight 接缝。
- 本轮仅完成只读代码与测试审阅，没有修改候选、lifecycle helper 或 source pins，也没有运行候选/测试。安全接线的前置条件是由认证所有者提供无发布副作用的 preflight 契约，并定义唯一 request publication 与 host/controller 共用 admission/commit gate；之后需从候选实际 seam 驱动 fake host/controller 回归，覆盖认证拒绝不落盘、成功只发布一次、终态竞态及异常终态。
- readiness 继续为 `NOT_READY_FOR_INTEGRATION`，`formal_pass_count=0`。没有 Agent A 真实发布材料、正式 G6/G7、正式冻结/准入或启动证据；未操作 VM/QEMU/GDB/QMP。

## 2026-12-15：显式策略预检隔离实验（未准入）

- 主线核验 HEAD：`86350b83f87e0363f5d9e8f85b217c9bd38edcfc`，分支 `main`。其他协作者的未提交修改保持原样。本轮实验位于忽略目录 `_scratch/actual45-v22-work/agent-b-preflight-isolated-v2/`，没有改动 canonical candidate、正式 pins 或 source membership。
- 修订设计边界：固定 SHA 的 `s1_baseline_runner.submit_request` 同时检查、发布与等待，不能当只读认证预检调用。隔离实现抽取的只是 payload/deadline/queue 协议检查，并要求显式 `request_policy`，其 literal `True` 才能允许事务发布；该接口是调用方信任契约，不提供身份认证，也不能证明 arbitrary callback 无写入副作用。缺少策略时 adapter 与 direct transactional submit 都 fail closed。
- 离线验证：补入缺失的 `candidate/support/fresh_owner_v22.py` 后，其真实 factory 单测先因缺少 `candidate/bridge_adapter_v22.py` 再次失败；两个依赖均从上游逐字节补入且哈希一致后，该单测通过，完整 `test_lifecycle_deadline` 11 项通过。本轮联合复跑 `test_request_preflight test_host_transaction test_completion_transaction test_lifecycle_deadline` 共 52 项，退出 0（4.549 秒）；12 个受测文件均符合有限 `source-copy.json` 哈希清单。两次缺依赖失败均保留；有限清单不是完整 v22 来源闭包，副本中其他文件与当前上游目录存在版本差异。隔离结果见 `_scratch/actual45-v22-work/agent-b-preflight-isolated-v2/EXPERIMENT-RESULTS.md` 与 `source-copy.json`。
- 新增的 close-to-rename 受控反例断言成功复现：terminal close receipt 在临时请求写入之后、rename 之前创建，但请求仍被发布。fresh-context review 同样确认 terminal decision lock 与 request lock 不共用原子 gate；这条竞态未修复。既有两条 bridge/host race 反例继续确认其他 check-to-commit 竞态。helper 通过数不代表候选集成通过。
- Fresh review 另确认：策略 callable 可被直接调用者任意提供，不能证明 caller/scene 来自 authenticated admission；无副作用只能由依赖契约保证。超过序列 999 时，按字典序取 `.accepted` 最新文件存在漏检风险。隔离副本不是完整 v22 来源闭包，candidate main/worker 未接入。
- 因无独立身份授权策略契约、共享 admission/commit gate 和完整 candidate seam，本轮不更新正式 source pins，不运行 candidate，不执行冻结/恢复正式入口，也不申请 formal pass。无 Agent A 发布、正式 G6/G7、冻结/准入或启动材料。readiness 继续为 `NOT_READY_FOR_INTEGRATION`，`formal_pass_count=0`；未启动 VM/QEMU/GDB/QMP，未消费许可。
