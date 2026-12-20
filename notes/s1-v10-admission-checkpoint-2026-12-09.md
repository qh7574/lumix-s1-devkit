# v10 actual33 准入源码检查点（2026-12-09）

Guest 边界没有推进：未启动 QEMU，未创建 actual34；累计 cold33，storage PASS19 / INCONCLUSIVE14 / FAIL_CONFIRMED0，完整 PASS0，正式十轮未开始。既有 33 条记录和 actual33 归档不变。

本次重新核对 main@29048c64c0d54e15284ca339d0a6d6a23809f49d，index 空，继承 tracked dirty / untracked 保留；根、E:/Project、E:/、_scratch、notes、tools 适用祖先位置未找到 AGENTS.md，v10/continuation/s1_baseline 也未找到该文件。不存在最终 freeze，未消费 v10 动态 case。WSL 当前 boot_id 为 b2ce5314-8331-4bb0-b080-9365fe4f3c92；actual33 历史 boot 不同，不跨 boot 比较 start_ticks；当前冲突扫描为空。这是检查点时刻事实，不替代下一次启动前新扫描。

当前源码的真实调用链为 candidate.main -> check_admission -> verify_live -> verify_actual33_package / actual33_identity_states；freeze、prepare、preflight、run、run-prepared 和 strict worker 均有对应准入边界。归档、固定历史、历史关闭和当前进程扫描分别检查。actual29 固定补充 SHA 10bbb0e99e4ab05cdbe2522deebe9cfb294f42a83691fbac062c141b28200595，仍来自原 v9 目录，不重建历史。

本次最小生产修复为 actual33 同 boot 的当前进程身份完整性：在声明 PID 复用之前要求 PID、正 start_ticks、正 ppid 和非空完整 argv。RED 控制证明原先缺 ppid、非法 ppid、空 argv 和零 start_ticks 被错误地当作复用；随后同一控制 GREEN。复用 PID 的父进程不与旧父链强行比较；同 birth 的原进程即使被重挂或 argv 改变也继续拒绝。派生审查者 actual33-review 经复核撤回此前的历史/当前 ppid 必须相同 Important，未找到该建议所称绕过路径。该复核不是外部审核者，也不是最终原厂验收。

验证证据：

- `_scratch/boot-baseline-20261209-continuation/red-current-identity-r11.json`：exit1，五类不完整身份未拒绝，真实 RED；对应 log SHA 39c687b11424e24964ac8ba3e4afd6291b9021822cf82fd1ed27a39ef5ac12d0。
- `green-current-identity-r11.json`：2 项 exit0；`green-actual33-admission-r11.json`：11 项 exit0，包含实际生产包 105 成员重开、历史逐值前缀、身份和 live gate 负控。
- `green-public-actual33-r11.json`：真实 candidate.main -> check_admission -> verify_live 的 5 项入口控制 exit0；仅 OS 事实和离线输入为 fixture，生产 gate 未 mock。覆盖辅助包检查调用必达、缺回执、篡改成员、当前冲突、身份未知，均副作用前拒绝。此前这些控制未被 canonical 验证和 source_paths 成员绑定，本轮已将控制源码加入 `candidate_v10.source_paths()`，并将五个具体用例加入 `check_v10.NEW_TESTS`。
- 新 RED：更新后的 `test_command_controls_are_in_real_source_membership` 和 `test_full_validation_selects_new_timing_and_command_contracts` 各自失败，分别指出控制文件未纳入 source membership、五项新入口控制未纳入 canonical 测试选择。GREEN：改完 `candidate_v10.py` 与 `check_v10.py` 后两项均 exit0。
- `_scratch/boot-baseline-20261209-task293-command04-v10/validation-current-turn3.json`：全量同源三组 245/56/21 项，全部 exit0，总322项，321通过、1项因当前文件系统不支持 symlink 能力跳过；`source_before == source_after == source_sha256`，errors=[]，no_guest_execution=true。第一组实际包含五项 public actual33 entry 控制；旧 turn2 的317项只证明此前源码，不替代本轮。
- 本轮只读 final-source-review 与追加 v10-public-gate-review 均未发现 Critical/Important；ppid 意见保持撤回，不要求被复用 PID 的当前父链等于历史父链。后者指出 `execute_once_v10.py` 在子进程 `launch_once_v10.py` admission 之前写 outer marker/log，导致已知 admission 拒绝也会消耗 wrapper token；记录为 Minor：安全 fail-closed、没有绕开后续 prelaunch gate，但可能牺牲一次明确拒绝后的可重试性。直接 `launch_once` 生产 CLI 自身仍先做完整 admission。该项延期，不据此修改生产逻辑。

r11 源码检查点仍只作历史证明，SHA 44ab5f1892062971737bbcdc881d6a53c4b0085765a6e3b6b0ad309d62f88c3a；它对应 turn2 的旧317项验证，不替代本轮。r12 source-only 检查点现已创建并逐成员重开核验：tools/s1_baseline/recovery/task293-v10-admission-source-20261209-r12.tar.gz，363 个成员，SHA `ec97a70944556402c2d8b612f37484cf73395efa68ecd22d71effa9c51dbba33`；配对 JSON 收据绑定 turn3 验证 SHA `0e843102be99a66de8b960f15aa07ade16a6cb92228949228d4e7e83acbcdf51`、322项（321 pass / 1 symlink skip）、protected37 和 sealed273。此时实际33身份为 boot_changed、当前 conflict scan 为空、无 guest execution、complete_baseline_pass=false；这只是当时快照，不能替代提交后的 fresh live gate。此段更新晚于 r12 封包，故不在 r12 成员内；提交后正式 freeze/recovery 需包含当前版本本说明及外部依赖 SHA。不含固件/工作盘，不授予启动准入。

旧执行限制的更正：旧说明中“schema 推断无法执行”不是实际权限拒绝；已被真实工具执行与本次用户完整授权 ops_bash 推翻。用户授权后不再以该旧限制停工。上轮重复读取 HEAD/status 属执行者无效工作，不是外部阻塞。目标控制面 resume 返回 `the model cannot resume a paused goal; the user must resume it`，仅影响自动目标状态；直接授权的当前工作继续，不将其解释为仓库权限拒绝。

剩余：把本轮 validation、审查结果与源文件核验材料打包成 r12 source checkpoint；显式提交所选任务文件；提交后按当前完整 HEAD 建立正式 source freeze/recovery，重开全部成员并核验外部依赖 SHA，fresh live gate 通过后最多进行一次新鲜有界诊断。上述任一门槛失败则不启动，且源码变化须重跑相关验证。固定10秒局部、5秒step、cap8、128不同tick/held16、owner600/graphics1200/whole1800不变。

下一项可否证问题：本次真实最后局部窗口，runner wall、断点/读取、consumer save、序列化/文件生命周期和残差各多少；已计量非 step 工作是否耗尽另一个固定5秒 step 所需余量。runner wall 包含传输与调度，父子 inclusive 不相加；未覆盖保存/导出等列残差。不把该诊断或宿主 GREEN 当设置/HUD/完整 PASS。
