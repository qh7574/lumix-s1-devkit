# S1 CENTER 探索输入适配实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将独立探索通道的 Enter key-down 接到固定 QEMU 的 CENTER GPIO，并把完成的原厂派发边界与有界释放证据写入请求收据。

**Architecture:** 保持请求 schema 与非 Enter QMP 键不变。Enter key-down 调用探索模块里的专用 CENTER adapter，使用 QOM 电平、已完成原厂扫描和 route 状态作为门槛，限制为最多 16 个原厂 scan tick，并在 finally 释放；异常按 outcome unknown 停止请求循环。

**Tech Stack:** Python 3 stdlib、现有 emulator QMP/RSP/runner 封装、unittest。

**Spec:** `notes/s1-explore-center-control-design.md`

## Global Constraints

- 仅在 `/home/qh7574/projects/S1` 的 `main` 工作；保留现有所有未提交更改。
- 不触碰 Agent B、冻结/原始输入、历史 case；不启动 QEMU。
- 按固定 QEMU 属性 `s1-center-key-released` 控制 CENTER，true=释放、false=按下。
- 释放门槛必须是两次不同 tick 的完成原厂扫描，GPIO bit4=1 且 raw/logical bit `0x10` 都清零；route index/handler 必须通过既有 readiness 条件。
- CENTER key-down 最多推进 16 个原厂扫描 tick，并无论成功或异常都尝试释放；超时或观测不确定时停止 case，绝不重放输入。
- Enter dispatcher 到达只证明输入进入派发链，不证明页面接受、设置保存或画面刷新。

## Review Focus

- QOM 按下失败、派发超界和扫描过程中异常时，释放是否仍执行：`test_center_press_always_attempts_release_after_qom_or_scan_failure`。
- 缺失、重复或未完成扫描 tick 是否拒绝作为 release readiness：`test_center_rejects_stale_or_incomplete_release_samples`。
- 达到 dispatch 后是否停止而不多推进 guest，且 receipt 准确记录：`test_center_pulse_stops_at_original_dispatch`。
- 非 Enter key 是否仍走既有 QMP qcode：`test_non_enter_keys_keep_qmp_mapping`。
- 异常 receipt 是否标为 unknown 并终止、不会执行同一请求第二次：`test_center_unknown_outcome_is_never_replayed`。

## 文件变更范围

- `tools/s1_explore/explore_control.py`：CENTER GPIO adapter、原厂边界观测、Enter 分派。
- `tools/s1_explore/test_explore_control.py`：纯离线协议、状态机与 unknown/no-replay 测试。

## 执行步骤

### Task 1：钉住 CENTER adapter 行为

- [ ] 在 `test_explore_control.py` 添加释放样本验证、成功有界 dispatch、异常后仍释放、非 Enter 仍 QMP 和 unknown/no-replay 测试。
- [ ] 单独运行这些目标测试，确认它们因 `center` adapter/dispatch 行为尚未实现而失败。
- [ ] 在 `explore_control.py` 实现最小适配层，依赖注入 QMP、原厂状态读取和 bounded next-stop 回调；仅使用历史证据支持的 PC/寄存器语义。
- [ ] 将 `key enter down=true` 路由到 pulse adapter；`down=false` 走有界 release verification；其他键保持现状。
- [ ] 运行 `python3 -B tools/s1_explore/test_explore_control.py` 与相关 outer budget 回归，确认请求失败会留下 unknown receipt 并停止。
- [ ] 审阅本计划范围内的 diff，运行 `git diff --check`，按限定文件建立本地提交；不要 stage 其他已有变更。

## 已知限制

离线测试仅验证控制协议和状态机；后续新 case 仍需确认固定 binary/QOM、连续完成扫描、原厂 route/filter/page 结果及可见 swap。现有 008 失败请求不重放，009 未完成前探索控制循环仍不可达。