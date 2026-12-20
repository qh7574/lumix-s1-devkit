# S1 actual35/v11 独立 fresh scope 设计

## 意图

在 `E:/Project/S1` 的 `main` 分支上，继续完成一次真正新的原厂配置 QEMU 冷启动诊断，取得新的 host monotonic 计时证据、owner 收尾证据和三态记账；随后再依据新证据做最小修复，推进完整 baseline PASS、冻结配置连续十轮、第三方独立 profile 及 A→B→A 协议，最后交原审核 agent 正式验收。

actual34 是已经消耗的历史运行，结论为 incomplete / storage INCONCLUSIVE / evidence_admissible=false；本设计绝不删除、覆盖、重命名或重放 actual34 的任何 marker、receipt、case、盘、timing 或 recovery 文件。

## 目标

- 创建独立 actual35/v11 scope，拥有独立的 entry、review、source-freeze、recovery、admission、driver、launch、case 和 accounting 身份。
- 让一次 fresh run 在 no-resend、create-only、固定预算约束下完成或形成不可重放 incident。
- 记录 owner/controller/QEMU 的真实 PID、start_ticks、argv、case 绑定和关闭顺序。
- 记录新运行的原始 timing receipt/sidecar；不把 actual34 的 derived timing 当作新侧录。
- 将 actual34 作为历史 accounting 前缀，仅在 fresh QEMU 身份独立证明后追加 actual35，并保持 PASS / INCONCLUSIVE / FAIL_CONFIRMED 三态分离。
- 在 fresh 诊断结果明确后，再做最小、可回归的性能或行为修复。

## 非目标与反目标

- 不操作实体相机，不刷写物理介质，不 push。
- 不把 actual34 的 incomplete 结果改写成 PASS，不从相同媒体哈希推断 storage PASS。
- 不放宽固定 5 秒 step guard、10 秒 local window、8 秒 deep point、128 raw scan ticks、key hold 16 ticks、owner 600 秒、graphics 1200 秒或 whole case 1800 秒预算。
- 不把继承 dirty 文件、protected37 或 unrelated GUI/framebuffer 文件夹夹带进提交。
- 不在 actual34 目录上做“清理后重跑”。

## 约束与不变量

1. **仓库边界**：branch 必须为 `main`；HEAD 必须由完整 40 位值显式绑定；运行前 index 必须为空；继承 entry-status.bin、entry-diff.patch、protected37 和 old273 的逐字节 SHA 必须不变。
2. **独立身份**：新 scope 使用新的 workspace/entry/review identity、新的 SOURCE/HERE/OUT/CASE、不同的 case id 和新的 QEMU PID/start_ticks。不能仅 monkeypatch actual34 的路径。
3. **create-only**：新 scope 的 output、marker、receipt、日志、freeze、archive、case 和 accounting 文件在运行前必须不存在；任何 unknown effect 永久消耗该 scope，不得 resend。
4. **输入冻结**：新 freeze/recovery 重新验证源文件、firmware/ELF/disk/key 等外部输入 SHA；历史 v4/v10 recovery 只能作为显式 pinned dependency，不能被重建或隐式复制为新证据。
5. **计时语义**：使用 host `time.monotonic`；保存 exclusive totals；不把 parent/child inclusive totals 相加；`runner_step_or_other_wall` 不是纯 step 时间；fixed-step rejection 发生在实际 `emu.step()` 前。
6. **owner 收尾**：只读取新 scope 的 owner shutdown/snapshot/quit/process identity；不发送新的 guest 请求、不 kill 进程来补证据。
7. **三态记账**：新 case 只能在真实 QEMU identity 通过后追加；storage 只能是 PASS、INCONCLUSIVE 或 FAIL_CONFIRMED；完整 baseline PASS、证据可采纳性和正式验收分别记录。

## 方案与取舍

### 方案 A：独立复制新 scope（采用）

从现有 v10 的已验证逻辑复制出新目录和新常量，保留 actual34 为只读历史，按新 entry/review/freeze/recovery 身份完整走 admission。优点是隔离失败、保留历史 hash anchor、最小化首次 fresh 运行改动；代价是需要逐项复核路径和 SHA，不能依赖“复制即可信”。

### 方案 B：把 v10 全面重构为可配置 scope

将 candidate/admission/freeze/accounting 改成显式 scope 配置。长期更整洁，但首次 fresh 运行前改动面大，容易同时改变 admission、生命周期和 timing 语义，因此暂不采用。

### 方案 C：只生成 actual34 revision-2 封存包

安全但不产生新的 fresh timing/owner/accounting 证据，无法推进当前目标，作为并行审计补充而不是主路线。

## 设计结构

### 1. 新 scope source/review 身份

- 新 entry/status/diff/review 文件只在新 scope 创建。
- 离线测试、whole-source review、entry digest、configuration digest 先完成。
- 新 scope 的 manifest 必须绑定当前完整 HEAD、branch、保留的 dirty/status/diff 字节摘要和 protected37/old273 验证结果。

### 2. 新 freeze/recovery

- 采用 create-only freeze/recovery。
- recovery archive 重新打开校验：成员集合、成员 SHA、控制 manifest/self-member 和 payload hash 语义。
- 外部依赖只记录显式 SHA，不把大型盘、firmware、ELF 或密钥材料未经允许复制进 archive。
- 任一源文件在归档前后 SHA 变化则 fail closed。

### 3. 新运行链

```text
fresh admission
  -> new driver started marker
  -> new launch started marker
  -> prepare
  -> preflight
  -> run / owner
  -> fresh timing receipt + sidecar
  -> owner snapshot / unique quit / process closure
  -> close audit
  -> three-state accounting
  -> immutable checkpoint
```

每个阶段都只能写一次；任何 unknown effect 只允许进入 incident/blocked 结论，不允许重试。

### 4. 新 timing 记录

- 使用新 case 的 `guest/timing-command-NNN.json` 和对应 receipt。
- 计时主锚是新运行产生的 receipt/sidecar；派生分析文件必须记录输入哈希和 exclusive aggregation。
- 不重用 actual34 的 `last-window-timing.json`，不把历史 call 730 当作新诊断。

### 5. owner 与记账

- owner shutdown receipt 必须证明 snapshot 先于唯一 quit，且 owner/controller/QEMU 的 PID/start_ticks/argv 与新 case 绑定。
- close accounting 读取 immutable actual33/actual34 历史前缀，只追加新 case，不改变旧前缀。
- 任何缺失 natural/snapshot/runtime/span 或 fixed-step guard 终态，都保持 INCONCLUSIVE/blocked，不猜 guest failure。

### 6. 后续修复与验证顺序

1. 先完成一次 fresh 诊断与 close accounting。
2. 从 fresh timing 找出主要可归因热点；只提出一个最小修复假设。
3. 先写失败回归测试，再实施单一修复；运行相关测试和完整 v10/v11 离线套件。
4. 重新建立 fresh scope freeze/recovery，不能把旧运行结果混入新验证。
5. 依次推进完整 PASS、连续十轮、第三方独立 profile、A→B→A。
6. 最后交 original review agent；未满足所有 gate 前不得声称正式验收。

## 实施前置与停止条件

在设计获批准后，才进入实现计划。任何以下条件失败都停止在 blocked/inconclusive，不重试并保留现场：新 scope 输出已存在、HEAD/branch/index 不符、protected37/old273 改变、外部 SHA 不符、竞争进程存在、owner identity 不完整、fixed budget 不足、timing capture 不完整或 close audit 缺证。

## 当前明确状态

本设计只描述 actual35/v11 独立 scope；已创建独立 source 目录与 plan-only entry，并完成离线 identity/bootstrap/isolation 测试；尚未 admission、启动 VM、生成 actual35 recovery、修改正式工具脚本或 push。Task 1 设计/计划文档已提交；scratch 实现、测试与报告未版本控制。
