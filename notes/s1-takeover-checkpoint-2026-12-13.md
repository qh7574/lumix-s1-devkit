# S1 主线接手检查点：2026-12-13

## 当前目标与仓库

- 权威工作区：`/home/qh7574/projects/S1`，分支 `main`。
- 起始 HEAD：`5d115f2de74566bbe0c80726a7231e79bcadcef5`。继承工作区有既存修改和未跟踪文件，暂存区为空；本检查点仅显式纳入新恢复材料，不包含这些继承修改。
- 保持单主线，不创建分支或 worktree、不 push；不接触实体机、不写原始固件、NAND 或种子，不重放历史 case。

## v20 持久化

v20 source scope 为 `_scratch/boot-baseline-20261212-task294-command05-v20`，目标 `case-actual43-next01` 已运行并已消费。v20 冻结与 G0 预检当时覆盖514项冻结源码、923项输入，预检零摘要不匹配、零 owner 冲突。`validation-roundfive.json` 是离线集成验证结果，不是运行准入或启动通过；完整恢复包含969个成员，保存运行工具与历史恢复依赖。恢复包 SHA-256：`2ec6c7117b9c398a2579f7b065278588854b280a25015e10f8cf2a413c60306d`。

本检查点保留 v20 README、source membership、freeze/recovery manifest 与 receipt、round-five validation、运行回执和恢复包。3.1 GiB 的 actual43 case 工作目录、固件、NAND、raw 磁盘和运行中间产物不进入 Git。

## actual43 实际结果

`case-actual43-next01` 是实际第43次冷启动（历史标签与累计冷启动计数分开记）。真实 QEMU 冷启动到 APU/RTOS、LIVE_READY、EGL/OpenVG、原厂首次交换帧及时区提示；同轮实际进入 DFS init52，观察到 init52 初始化返回及 RTOS 入站回调。没有观察到本地队列回调入口 `0x296d28` 或返回 `0x296d36`，没有 init52 完整闭合、op29 联合完成、设置页/HUD 或完整基线通过证据。case 结果为 **INCONCLUSIVE**；不得计为 storage PASS 或完整 PASS。

冷启动局部命令8：10秒内层窗口运行5.075秒后，固定5秒单步因剩余4.937秒而拒绝；已完成23次显式单步。错误由内层 guard TimeoutError 逸出外层 observe loop；属于宿主观察预算中断，不能推断 guest 失败。局部计时显示 span 序列化/文件生命周期、重复断点装卸和消费者快照均有开销。

命令11被接受但没有 timing/completion。离线复现证据显示真实 StartupGuard 拒绝 `_strict_analyzer()` 临时替换已执行依赖模块对象，报 `executed cached module replaced or removed`；普通受守卫导入复用原模块身份可以通过。分析器组合测试此前未同时启用持久守卫，是覆盖缺口。另一个独立协议缺陷是 launcher 捕获 `FiniteRequestRejected` 后直接 `continue`，未写已接受请求的失败/拒绝 completion，导致等待超时并错过最终快照与 quit 路径。

actual43 的原 owner/controller/QEMU 后由按身份核验的授权清理执行 SIGTERM；清理回执证明三者退出且证据摘要未改变，但正常 quit 未获证明。最终结论仍为 INCONCLUSIVE。

## 计数

接手时累计真实冷启动42次：storage PASS19、INCONCLUSIVE23、FAIL_CONFIRMED 0、完整原厂 PASS 0。actual43 新增一次 INCONCLUSIVE，故当前累计43次：storage PASS19、INCONCLUSIVE24、FAIL_CONFIRMED 0、完整 PASS 0。正式连续十轮未开始。

## 下一步

1. 为真实 StartupGuard + 原始分析器 + terminal request 建立组合 RED/GREEN 回归；分析器必须复用经认证的同一模块身份或通过守卫认可的导入路径，保留缓存守卫。
2. 修复已接受请求的明确终态：区分执行前拒绝和执行失败，保证每条请求至多执行/发布一次，并验证快照与 quit 仍有可达路径。
3. 先以针对性离线回归验证，再从新的、未消费的 case 启动冷启动；禁止重跑 actual43。
4. 实施局部观察可恢复的预算交接，明确未发出、已发出结果不确定、已完成 step 与真正 deadline/guest 异常，保持原始期限和证据语义。随后优先验证 `0x296d28 → 0x296d36 → init52 → op29` 同轮存储门。
5. 首个完整 PASS 后再进入固定配置连续十轮与第三方 profile 工作。

## 复核路径

- v20 持久化清单和结果：`_scratch/boot-baseline-20261212-task294-command05-v20/README-v20.md`、`source-freeze.json`、`recovery-manifest-v20.json`、`recovery-receipt.json`、`validation-roundfive.json`、`cold-run-receipt.json`、`recovery-tools-v20.tar.gz`。
- actual43 与根因复核：`_scratch/s1-takeover-20261212-main/recovery-policy-20261212/fix-round-5/actual43-postdriver-audit.json`、`actual43-two-boundary-diagnosis.json`、`actual43-cache-conflict-reproduction.json`、`actual43-cache-import-contrast.json`、`actual43-cache-coverage-audit.json`、`actual43-authorized-cleanup-result.json`、`actual43-final-protection-audit.json`、`g5-negative-controls-actual43-discovered.json`。
- 实现与回归：`_scratch/s1-takeover-20261212-main/poststartup/finite_successor.py`、`bridge_successor.py`、`test_finite.py`、`test_bridge.py` 和 `lifecycle/` 下的 snapshot/terminal 实现及测试。
- 预算原始分析：`_scratch/s1-takeover-20261212-main/recovery-policy-20261212/fix-round-5/actual43-two-boundary-diagnosis.json`，同时含宿主阶段计时与其适用限制。

以上仍以 scratch 现场中的哈希与原始运行文件为详证；本 note 只摘要报告，不改变 case 判定或源材料。
