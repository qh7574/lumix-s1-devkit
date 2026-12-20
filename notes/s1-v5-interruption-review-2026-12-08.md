# v5 中断现场进度验收（2026-12-08）

核验起点main@713ea8d。用户提供的中断信息为“5项公开入口RED，另外两项检查进程和输出阶段，正在接入”。本轮仅核验文件、回执、实现和纯宿主测试；没有接着修改实现、生成准入、创建VM或恢复旧case。

## 验收结论

**actual29补记与历史保护可接受；watch交接有离线修复证据；当前公开CLI准入尚未接完，拒绝放行v5新运行。** 中断留下可继续实现的现场，不是可直接运行的最终安全检查点。

| 项目 | 当前状态 |
|---|---|
| actual29记账 | 新累计索引已补齐：29 cold、存储19 PASS/10 INCONCLUSIVE/0 FAIL_CONFIRMED、完整PASS0；旧28行和原incident保留 |
| watch交接修复 | 已有真实继承wrapper离线RED/GREEN及修订；尚无v5 guest动态验证 |
| 原单步预算、kind0清理、terminal与历史恢复 | 有离线修订及回执，不能当作最终运行准入 |
| 历史联合回归 | 233项：232通过、1项文件系统symlink能力跳过；当前admission源码已再次变化，不能说该回归验证了当前全部代码 |
| 本次新增公开入口测试 | 新鲜重跑7项：2通过、5失败，exit1 |
| v5最终验证/freeze/恢复/launch | 尚未闭合；无v5 fresh输出目录、工作盘或VM，无actual30 |
| 原厂UI | 没有新增推进；首次设置、日期保存、拍摄HUD及G4–G7仍未完成 |

## 本次明确未完成的接线

当前`admission_v5.py`已增加`phase_conflicts()`和`verify_output_phase()`。新鲜测试确认两个辅助合同通过：仅排除同PID/start_ticks/argv/phase的当前candidate进程；prepare/preflight/run输出目录必须处于对应未消费阶段。

但`candidate_v5.py::main()`仍直接derive/mkdir/save、preflight/save或run_case，没有调用新增的审查/验证/恢复材料读取及实时准入。新的五项公开入口测试因此全部失败：

1. prepare缺review-disposition时仍进入创建/保存流程。
2. preflight的原验证日志被改时未在写出前拒绝。
3. run的HEAD漂移未经过预期live拒绝。
4. run的进程冲突未经过预期live拒绝。
5. prepare正例实际只观察到save，未调用live检查。

这些测试将owner/guest动作替换为受控宿主回调，本轮没有真的启动VM。它们证明的是公开入口缺少所要求的准入调用，并非已经发生多VM冲突或覆盖真实证据。

`launch_once_v5.py`自身仍有外层`check_admission()`；不能因此假设公开candidate CLI也具备相同检查。外层审查与子进程每phase实时检查解决的是不同边界。新helper在局部通过，并不证明已接入verify_live与全部公开入口。

## 为什么不能沿用233项GREEN

独立核对`green-integrated-v5-01.json`的原日志SHA全部匹配，原结果有效地描述其运行时源码。对其source map与当前文件逐项比较，仅`admission_v5.py`已经变化。新增`test_candidate_entry_v5.py`也不属于那次联合suite。当前源码尚未取得同源最终GREEN，应保留原回执，不更新原SHA冒充已覆盖。

本轮7项测试执行前后所有v5顶层Python源摘要一致，没有代执行agent修复。结果：[tests.json](../_scratch/independent-review-20261208-v5-interruption-v1/tests.json)、[完整测试日志](../_scratch/independent-review-20261208-v5-interruption-v1/candidate-entry-tests.log)。

## 工作区与历史保护

- 原37个保护路径全部匹配，原空暂存区匹配，继承dirty/untracked未触碰。
- 原v4冻结273份源码全部匹配，actual29原case未被本轮重开或重跑。
- 新累计记账为cold29/storage19PASS10INC/full0/formal false；当前未发现相关QEMU、strict、baseline或v5 candidate进程。
- main最新实现者提交713ea8d只记录此前预算及历史恢复修订；中断后的admission/helper和入口测试位于ignored scratch，不能从main提交内容推断它们不存在或已经提交。
- 核验材料：[evidence.json](../_scratch/independent-review-20261208-v5-interruption-v1/evidence.json)。

## 给续接执行agent的具体下一步

1. 直接读取当前`test_candidate_entry_v5.py`、`admission_v5.py`及`candidate_v5.py`；保留已有RED，不从旧commit回滚或重做watch修复。
2. 在任何prepare创建目录、preflight写回执和run创建case/owner动作之前接入对应材料、恢复身份、实时HEAD/进程及输出阶段检查。绑定实际phase；只排除精确当前candidate进程，不能忽略同脚本其他实例、owner/controller或QEMU。
3. 输出阶段由真实调用链验证，不仅让辅助函数单测通过。prepare要求不存在；preflight/run要求对应原先成功且未消费的阶段。内部_strict-owner另有归属合同，不可机械套用“无owner进程”检查导致自身无法执行。
4. 先让当前7项正确GREEN，再跑受影响准入/生命周期/适配回归；最终同源联合验证、当前源码审查处置、freeze、逐成员恢复及fresh live gate完成后再决定新case。
5. 不临时放宽watch归属、quota、readiness128/held16及600/1200/1800预算来通过准入；不恢复actual29，不预登记actual30。
6. 若需改源码集合或HEAD，将其明确纳入新的最终身份；保留此前回执，不刷新旧期望来伪装匹配。

本轮结论仅验收已有进度与未完成边界，不是v5运行许可、guest修复证明或完整启动验收。
