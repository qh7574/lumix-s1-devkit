# S1 Graphics Discovery Successor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Repair canonical graphics discovery before source1 preimports without changing frozen history or losing accepted fix01 completion sealing.

**Architecture:** A new immutable subclass authenticates and loads fix01, temporarily inserts the canonical display directory around the inherited factory, and removes only its own insertion in finally. Real StartupGuard, composer, next_request and run remain unchanged. Full bridge tests stop at a precreated timing exception without executing payload.

**Tech Stack:** Python 3.12 unittest/importlib/ast in WSL Ubuntu-24.04 root, Python -B.

**Spec:** docs/superpowers/specs/2026-12-12-s1-graphics-discovery-successor-design.md

## Global Constraints

- Frozen v14 and all historical sources/evidence remain byte-identical, including the original guarded RED script and receipts.
- New implementation lives at `_scratch/actual36-v13-work/controller-lifecycle-fix02/lifecycle_fix02.py`; test utilities and create-only receipts live under `_scratch/s1-takeover-20261211` and are not staged.
- Base is fix01 SHA `aff5786cf37a3f368d03bde4ae0f11331ab27ed83526485274c8f5b0a711ca5a`; its core SHA remains `0dd4e25e7e4b819d839219446b5286e6ca8314f64dc2acf4978648ef7edbc118`.
- Preserve main/current checkpoint HEAD577e6c85f5b248387adaff9fc61be1d7892af36b/empty index/17 inherited unstaged modifications until an independently verified authorized whitelist checkpoint.
- No mirror construction, payload execution, guest/QEMU/native calls in offline tests. Fixture-established finalized external install state must be declared as a simulated boundary.
- No reset/clean/full-add/push/branch/worktree/real camera/guest business-state manipulation.

## Review Focus

- Removal of discovery setup must make the same full bridge clean-path behavior test fail before timing.
- Poisoned canonical cache remains rejected by actual guard, not swallowed by wrapper.
- Display insertion restores before factory returns or propagates the exact exception; preexisting entries survive; fixture cleanup cannot mask restoration failure.
- Generated bootstrap creates successor subclass; only bootstrap path/hash retarget changes; completion methods remain fix01's methods.
- Timing sentinel records exact issued code/filename/namespace/sequence and is captured as failed test-interruption outcome, never source1-ready/PASS.

## Independent Review Disposition

Derived reviewer `plan-review-graphics` approved implementation with the corrections incorporated below. Preserve original RED files; new runner original mode uses fixed fix01, successor mode new subclass. Real bridge constructs/enters scope and issues/runs request; finalized install state is fixture-only. Factory window owns display insertion, later mirror constructor retains its own path behavior. Task4 below is future direction, not sufficient live-entry authorization. User authorizes reviewed revisions without further item-by-item questions.

### Task 1: Create successor regression and observe behavioral RED

**Files:** Create `_scratch/s1-takeover-20261211/test_graphics_discovery_successor.py` and `run_successor_tests.py`; never modify `test_v14_guarded_graphics_discovery.py` or its receipts.

**Interfaces:** runner `--mode original|successor --label SAFE [--test Class.method]`; load original fix01 or new successor; call tests.configure(api, mode). Test same clean-path desired behavior under both modes.

- [ ] Write full real bridge fixture using finalized external-install boundary, actual guard and real next_request/run. Close only external OpenVG import, reuse authenticated historical test seam. Timing sentinel raises a precreated exception, never executes code.
- [ ] Implement create-only runner: reject unsafe/used labels before test execution; reject zero tests/missing modules/pins as harness error, not expected RED; bind runner/tests/API hashes, mode, label, test names/results, error identity assertions and timing reached in receipt.
- [ ] Run original mode desired behavior with unique label. Expected one unittest failure caused by actual ModuleNotFoundError graphics_hle, no timing; other harness errors invalidate RED.

### Task 2: Immutable fix02 wrapper and GREEN

**Files:** Create `_scratch/actual36-v13-work/controller-lifecycle-fix02/lifecycle_fix02.py`; extend only new successor tests if necessary.

**Interfaces:** LifecycleBridge subclass of pinned fix01.LifecycleBridge; `_source1_factory(self, request)` override; reexport FinalRequest/ExecutionOutcome/ExternalObservation/StageError/SUPPORT_RECEIPTS; create_bridge(namespace), captured_source(), transform_launcher(source).

- [ ] Write tests for clean-path timing reach, exact guard receipts/factory/cache identities; backend failure exact identity/path cleanup; preexisting display path preserved; poisoned cache rejected. Assertions check path and hooks BEFORE fixture cleanup. Fixture cleans owned module cache after guard exit, wrapper must not evict modules.
- [ ] Implement pinned fix01 load with temporary module registration for dataclasses, collision/symlink checks and restoration. Verify canonical display source path is under fixed ROOT/no symlink and hash authority matches guard; insert a unique str entry only if absent; remove that exact object in finally, preserving all other entries.
- [ ] Delegate to inherited factory unchanged; create bridge with accepted guard. Retarget fix01 generated bootstrap's exact path/hash occurrences to SELF/current SHA, leaving lifetime/completion dispatch unchanged.
- [ ] Run successor mode full suite; require all green. Generated bootstrap must create actual successor, inherited completion methods must be identical to fix01 methods. Run relevant historical completion tests through new wrapper with output only under new diagnostic region; do not rerun historical create-only writers.

### Task 3: Independent implementation review and source checkpoint

**Files:** new create-only review/checkpoint receipts under `_scratch/s1-takeover-20261211`; update chronological SDD ledger.

- [ ] Have independent derived reviewer audit exact new implementation/tests, final source hashes and focused results. Resolve Critical/Important findings and reverify affected behavior before claiming fixed.
- [ ] Verify frozen490 and historical RED bytes, current HEAD/main/empty index/inherited status+diff. Bind new source and test hashes and review result in create-only checkpoint; explicitly no runtime admission or boot PASS.
- [ ] Update ledger and durable diagnostic note at verified terminal safe point, whitelist local commit of durable files only; no scratch/temporary files staged. Rebind future runtime work to actual new HEAD.

### Task 4: Future live successor gate (separate detailed reviewed plan required)

- [ ] Plan and independently review the fresh owner/candidate source projection that routes real launch bootstrap through fix02; preserve original owner fixes and all historical pins.
- [ ] Bind complete source closure to actual new HEAD and unused case, run offline entrypoint regression and fresh capture/freeze/recovery/live admission gates.
- [ ] Launch at most one fresh case after every gate passes; never resend unknown operations or reuse consumed markers. Continue three-state accounting and full stock acceptance, then ten runs/independent A→B→A only after first full PASS.
