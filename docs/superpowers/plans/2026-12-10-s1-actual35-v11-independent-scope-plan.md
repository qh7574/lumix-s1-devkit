# S1 actual35/v11 独立 fresh scope Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在不触碰 actual34 历史证据、继承 dirty 文件或 protected37 的前提下，创建独立 actual35/v11 scope，完成一次 fresh 原厂 QEMU 诊断、owner 收尾、三态记账与 checkpoint commit，并为后续最小修复、十轮系列和 A→B→A 验收建立可复用边界。

**Architecture:** 采用独立复制 scope，而不是复用或重构 actual34。新 scope 以显式 SOURCE/HERE/OUT/CASE、entry/review/freeze/recovery 和 accounting identity 运行；所有输出 create-only，unknown effect 永久消耗本次尝试。actual34 只作为不可变历史前缀和审计参照，不成为新运行输入。

**Tech Stack:** Python 3、Ubuntu-24.04 WSL、QEMU/原有 S1 RTOS owner/controller 链、JSON/JSONL evidence、SHA-256、Git；沿用现有 v10 unittest 与离线审计工具，不新增第三方依赖。

**Spec:** `docs/superpowers/specs/2026-12-10-s1-actual35-v11-independent-scope-design.md`

## Global Constraints

- 分支必须为 `main`，运行前 index 必须为空；不执行 `git clean`、reset、push 或物理相机操作。
- actual34 的 marker、receipt、CASE、盘、timing、manifest、archive、checkpoint、index 不得删除、覆盖、改名复用或重跑。
- 保留继承 dirty 文件、protected37 和 old273；其逐字节 SHA 必须在新 scope admission 前后相同。
- local window 固定 10 s；fixed-step protection 固定 5 s；deep point cap 8；128 distinct raw scan ticks；key hold 最大 16 ticks；owner 600 s；graphics 1200 s；whole case 1800 s。
- 计时使用 host `time.monotonic`；只聚合 exclusive totals；不把 parent/child inclusive totals 相加；`runner_step_or_other_wall` 不解释为纯 step time。
- 新输出全部 create-only；unknown effect 后禁止 resend；失败必须保留为不可重放 incident。
- storage 只允许 `PASS`、`INCONCLUSIVE`、`FAIL_CONFIRMED` 三态；媒体哈希相等不得单独推出 storage PASS。
- 未满足所有 gates 前，不得声称 complete baseline PASS、十轮完成、A→B→A 完成或 formal acceptance。
- 临时文件统一放 `_scratch/actual35-v11-work/` 或新 scope 自身的临时区域，不得散落到项目外；临时内容不得纳入版本控制。

## Review Focus

- **旧 scope 泄漏**：新脚本误写 actual34 的 HERE/OUT/CASE 或复用已存在 marker；Task 1/2 的 isolation tests 必须断言旧路径只读且新路径独立。
- **输入冻结漂移**：新 freeze/recovery 在归档前后接受源文件或外部 firmware/ELF/disk/key SHA 改变；Task 3 的 fail-closed tests 必须覆盖变更和 symlink/reparse ancestor。
- **unknown effect 重放**：driver/launch 任一阶段返回 unknown 后再次执行；Task 4 的 create-only tests 必须验证 marker 保留、二次运行拒绝。
- **owner 关闭误判**：PID 缺失、PID reuse、snapshot/quit 顺序错误仍被记为 closed；Task 5 的 identity/closure tests 必须覆盖 absent、reuse、ambiguous 和 sequence mismatch。
- **计时归因误加总**：把 inclusive parent/child 或 `runner_step_or_other_wall` 当作可相加纯 step time；Task 6 的 timing tests 必须覆盖 exclusive aggregation、derived input binding 和 fixed-5s rejection。

---

### Task 1: 建立 actual35/v11 独立 scope 与身份配置

**Files:**
- Create: `_scratch/actual35-v11-work/bootstrap_scope_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/scope_config_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/test_scope_isolation_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/entry-v11.json`
- Modify: none in actual34; no inherited dirty file may be edited.

**Interfaces:**
- Produces `scope_config_v11.ROOT`, `.HERE`, `.OUT`, `.CASE`, `.SOURCE`, `.MANIFEST`, `.TASK_ID`, `.CASE_ID`, `.ADAPTER_VERSION` and `assert_scope_absent()` for later tasks.
- Consumes current `main` HEAD, actual34 read-only SHA anchors, protected37/old273 verification helpers.

- [ ] **Step 1: Write failing isolation tests**

  Add tests asserting the new scope names are exactly `_scratch/boot-baseline-20261210-task294-command05-v11` and `_scratch/boot-baseline-20261210-g3-task294-command05-v11`, are distinct from actual34, remain under repository root, and reject pre-existing output/CASE/marker paths.

- [ ] **Step 2: Run tests to verify they fail**

  Run: `wsl -d Ubuntu-24.04 -- python3 -B -m unittest -v test_scope_isolation_v11`
  Expected: FAIL because `scope_config_v11.py` and the explicit scope assertions do not yet exist.

- [ ] **Step 3: Implement scope configuration and bootstrap**

  Implement `scope_config_v11.py` with explicit absolute/relative path derivation, no import-time writes, and `assert_scope_absent()`. Implement `bootstrap_scope_v11.py` as a dry-run/create-only verifier that checks branch, HEAD, empty index, protected37/old273 and actual34 read-only anchors before creating only the new source directory.

- [ ] **Step 4: Run tests to verify isolation**

  Run the same unittest command.
  Expected: PASS; tests must also report that actual34 files remain byte-identical and no VM/process was started.

- [ ] **Step 5: Commit**

  Commit only the new design/plan identity files if they are intentionally versioned; do not stage `_scratch/**` or inherited dirty files. Use message: `chore: define actual35 independent scope`.

### Task 2: Copy and adapt the v10 logic without changing historical source

**Files:**
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/candidate_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/admission_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/worker_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/launcher_span_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/launch_once_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/execute_once_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/test_identity_pins_v11.py`

**Interfaces:**
- Produces `candidate_v11.main(['prepare'|'preflight'|'run'])`, worker argv binding, and admission checks that accept only the new scope.
- Consumes Task 1 scope constants; historical v10 modules may be imported only through explicit immutable SHA-pinned paths.

- [ ] **Step 1: Write failing identity-pin tests**

  Test that v11 admission rejects actual34 SOURCE/HERE/OUT/CASE, rejects a changed HEAD, rejects non-empty index, and rejects changed protected37/old273 bytes.

- [ ] **Step 2: Run tests to verify they fail**

  Run: `wsl -d Ubuntu-24.04 -- python3 -B -m unittest -v test_identity_pins_v11`
  Expected: FAIL because the v11 modules and pins are absent.

- [ ] **Step 3: Implement adapted modules**

  Copy only the required v10 logic into the new scope, changing every production path and identity pin to v11; retain no dynamic fallback to actual34. Keep imports inert. Preserve the exact fixed-budget and no-resend semantics. Add an explicit `historical_actual34_sha256` map that is read-only evidence, not a writable output.

- [ ] **Step 4: Run identity and existing offline tests**

  Run: `wsl -d Ubuntu-24.04 -- python3 -B -m unittest -v test_identity_pins_v11 test_scope_isolation_v11`
  Expected: PASS with no new output directories created by the test process.

- [ ] **Step 5: Commit**

  Commit only intentionally versioned source/design files; keep generated scope artifacts untracked under `_scratch`.

### Task 3: Create and verify v11 source freeze/recovery

**Files:**
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/freeze_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/recovery_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/test_freeze_recovery_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/recovery-receipt.schema.json`

**Interfaces:**
- Produces `freeze_source_v11(candidate, expected_head, extras=...)`, a create-only `source-freeze.json`, recovery archive/receipt, and explicit self-manifest payload hash excluding `manifest_payload_sha256`.
- Consumes v11 admission and source pins from Task 2.

- [ ] **Step 1: Write failing freeze/recovery tests**

  Cover: missing output root, symlink/reparse ancestor, source mutation between pre-archive and post-archive hash, archive member mismatch, duplicate output, and external input SHA mismatch.

- [ ] **Step 2: Run tests to verify they fail**

  Run: `wsl -d Ubuntu-24.04 -- python3 -B -m unittest -v test_freeze_recovery_v11`
  Expected: FAIL because v11 freeze/recovery is not implemented.

- [ ] **Step 3: Implement fail-closed freeze/recovery**

  Use explicit file lists, resolved containment checks, create-only file opens, pre/post SHA verification, archive reopen validation, explicit control member and canonical payload-hash semantics. Never rewrite actual34 manifest/archive or use its raw SHA as the new package SHA.

- [ ] **Step 4: Run freeze/recovery tests and inspect receipts**

  Run the unittest command plus a read-only receipt parser.
  Expected: PASS; receipt binds new HEAD, source membership, external inputs, archive members and self-manifest semantics.

- [ ] **Step 5: Commit**

  Commit only source/test/schema changes; generated freeze/archive outputs remain untracked until Task 7’s explicit checkpoint allowlist.

### Task 4: Run one fresh v11 diagnostic with no-resend semantics

**Files:**
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/test_launch_once_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/test_execution_boundary_v11.py`
- Generate only after all admission gates pass: new driver marker, launch marker, cold receipts/logs, v11 OUT/CASE and owner artifacts.

**Interfaces:**
- Consumes v11 admission and freeze/recovery.
- Produces one fresh v11 run result or one immutable incident; no retry path.

- [ ] **Step 1: Write failing no-resend tests**

  Test that a first unknown result preserves started markers, that a second invocation refuses with `already consumed`, that old actual34 markers are never accepted as v11 outputs, and that fixed-step rejection occurs before `emu.step()`.

- [ ] **Step 2: Run tests to verify they fail**

  Run: `wsl -d Ubuntu-24.04 -- python3 -B -m unittest -v test_launch_once_v11 test_execution_boundary_v11`
  Expected: FAIL before implementation.

- [ ] **Step 3: Implement and execute the single fresh command**

  Use only the explicit v11 command chain after user-approved dynamic-run gate: admission → driver → launch → prepare → preflight → run. Record host monotonic timing, owner/controller/QEMU identity, new raw timing receipts and all phase logs. Do not invoke the actual34 command or delete any old output.

- [ ] **Step 4: Verify the run result and process state**

  Run v11 close/inspection tooling; expected result is either a fresh admissible run record or a clearly labeled incomplete/incident record. Verify no competing owner/QEMU remains and that all produced files are create-only and hash-bound.

- [ ] **Step 5: Commit only after audit**

  Do not commit generated artifacts until Task 5 close audit and Task 6 timing binding pass. If the run is unknown, preserve it and stop; no resend.

### Task 5: Owner shutdown, closure audit and three-state accounting

**Files:**
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/close_accounting_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/audit_closed_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/test_closure_accounting_v11.py`
- Generate: v11 shutdown evidence, close audit, accounting, incident and index.

**Interfaces:**
- Produces `check-closed-actual35-{audit,incident,accounting,index}.json`, with `closed`, process identity observations, PASS/INCONCLUSIVE/FAIL_CONFIRMED counters, and explicit non-claims.
- Consumes v11 case result and immutable actual33/actual34 history prefix.

- [ ] **Step 1: Write failing closure/accounting tests**

  Cover snapshot-before-quit ordering, unique quit sequence, PID absent, PID reuse, ambiguous argv change, actual QEMU identity uniqueness, immutable historical prefix, and all three storage states.

- [ ] **Step 2: Run tests to verify they fail**

  Run: `wsl -d Ubuntu-24.04 -- python3 -B -m unittest -v test_closure_accounting_v11`
  Expected: FAIL before v11 accounting exists.

- [ ] **Step 3: Implement create-only close/accounting**

  Require exact v11 case identity and actual QEMU PID/start_ticks before appending; never infer storage PASS from media equality; preserve fixed-5s TimeoutError exactly and classify absent evidence as inconclusive/blocked rather than guest failure.

- [ ] **Step 4: Run close audit and verify counts**

  Expected: actual history prefix unchanged; one new v11 attempt only if QEMU identity is proven; counters are mutually consistent; formal series remains false unless all baseline gates pass.

- [ ] **Step 5: Commit the checkpoint allowlist**

  Stage only the new v11 checkpoint, index, manifest, archive and required recovery receipt explicitly. Never use `git add .`; verify inherited dirty/protected paths are not staged. Commit message: `chore: record actual35 v11 diagnostic checkpoint`.

### Task 6: Derive timing evidence and perform one minimal repair

**Files:**
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/analyze_timing_v11.py`
- Create: `_scratch/boot-baseline-20261210-task294-command05-v11/test_timing_v11.py`
- Modify only after fresh evidence: the smallest production source file implicated by the new timing data.

**Interfaces:**
- Produces timing analysis bound to fresh v11 receipt/sidecar hashes and a single repair hypothesis.
- Consumes Task 4 raw timing and Task 5 close audit.

- [ ] **Step 1: Write failing timing regression test**

  Assert exclusive aggregation, no inclusive double counting, `runner_step_or_other_wall` labeling, timing input hash binding, and fixed-5s guard preservation.

- [ ] **Step 2: Run test to verify it fails**

  Run: `wsl -d Ubuntu-24.04 -- python3 -B -m unittest -v test_timing_v11`
  Expected: FAIL before the v11 analyzer/repair guard exists.

- [ ] **Step 3: Implement analyzer and one repair only**

  Use the fresh v11 call order and receipt as the sole dynamic timing source. State one hypothesis, make the smallest code change, and preserve save contract: complete compact JSON snapshot, exactly one complete write, atomic replacement and failure propagation. The previously rejected incremental snapshot optimization must not be adopted without a new red/green performance proof.

- [ ] **Step 4: Run targeted and full offline suites**

  Run the new timing tests and the existing v10 launcher/timing/save-contract tests. Expected: all pass, frozen source hash changes are intentional and captured by a new freeze; unrelated inherited files remain unchanged.

- [ ] **Step 5: Commit the repair separately**

  Commit only the minimal repair and its tests; do not mix the historical checkpoint commit.

### Task 7: Fresh baseline PASS, ten-run freeze series, third-party profile and A→B→A

**Files:**
- Create: new v11 series/profile/protocol runners and tests under `_scratch/actual35-v11-work/`.
- Create: formal series/profile/protocol checkpoints under `tools/s1_baseline/recovery/` only after each audit passes.
- Modify: none of actual34 artifacts.

**Interfaces:**
- Consumes the repaired, re-frozen v11 scope and Task 5 accounting APIs.
- Produces original complete PASS, ten consecutive fresh cold PASS records, independent third-party profile, and original A→B→A protocol evidence.

- [ ] **Step 1: Write failing series/protocol tests**

  Assert fresh case identity per run, frozen configuration equality across ten runs, cross-case/stale rejection, third-party independence, and exact A→B→A order.

- [ ] **Step 2: Run tests to verify they fail**

  Run the protocol unittest module.
  Expected: FAIL because no series/profile/protocol evidence exists.

- [ ] **Step 3: Implement bounded runners**

  Each run is create-only and independently auditable; no stale receipts or cross-case artifacts are accepted. Third-party profile must not share mutable case output or owner state with original profile.

- [ ] **Step 4: Execute and audit all gates**

  Run original fresh PASS, ten-run series, third-party profile and A→B→A only after prior gates pass. Record all raw hashes, timing, closure and rejection evidence.

- [ ] **Step 5: Submit to original review agent**

  Provide the complete evidence index and explicit non-claims. Formal acceptance is true only when the original review agent returns acceptance; otherwise leave pending.

### Task 8: Final verification and branch review

**Files:**
- Modify: none unless a Critical/Important review finding requires a tested fix.
- Generate: final verification report in `_scratch/actual35-v11-work/`.

- [ ] **Step 1: Run fresh completion checklist**

  Verify current goal, branch/HEAD/index, protected37/old273, actual34 hashes, v11 checkpoint hashes, no running processes, and no push.

- [ ] **Step 2: Run full relevant test suites and read results**

  Expected: zero unexpected failures; any incomplete or inconclusive gate is reported rather than upgraded.

- [ ] **Step 3: Dispatch fresh whole-branch review**

  Use the selected execution method’s reviewer; review must inspect the plan, design, evidence index and all changed files.

- [ ] **Step 4: Fix only Critical/Important findings with red/green tests**

  Minor findings remain explicitly deferred; no second unfocused fix pass.

- [ ] **Step 5: Mark goal complete only with fresh evidence**

  If any baseline, ten-run, third-party, A→B→A or formal acceptance gate remains unmet, keep the goal active and report the exact blocker.

---

## Plan self-review

- **Spec coverage:** Tasks 1–3 cover independent identity and fail-closed recovery; Tasks 4–6 cover fresh run, closure/accounting and timing-driven repair; Task 7 covers the remaining PASS/series/profile/protocol objective; Task 8 covers verification and review.
- **Interface consistency:** Task 1 exports scope constants; Task 2 consumes them and exports admission; Task 3 consumes admission and exports freeze/recovery; Task 4 produces one run; Task 5 consumes it and exports accounting; Task 6 consumes fresh timing; Task 7 consumes repaired frozen scope; Task 8 verifies all outputs.
- **Review focus coverage:** Each of the five listed failure classes has a named failing test in its owning task.
- **Proportion:** The plan keeps implementation bodies out, pins only exact paths, signatures, values, commands and evidence gates.
