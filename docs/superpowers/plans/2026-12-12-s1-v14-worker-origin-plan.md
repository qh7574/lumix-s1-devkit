# S1 v14 Worker-Origin Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Route the inherited runner's one internal worker to a fresh v14 candidate without changing the historical module origin or weakening admission.

**Architecture:** Extend the existing SHA-bound owner adapter with one exact AST worker-spawn anchor. Retarget only fresh control identities in a new scope; preserve inherited runtime/support bytes. Retain the strict worker argv and historical provenance gates.

**Tech Stack:** Python 3.12, stdlib AST/unittest, WSL Ubuntu-24.04, fixed Git main checkout.

**Spec:** docs/superpowers/specs/2026-12-12-s1-v14-worker-origin-design.md (human approved).

## Global Constraints

- Fixed HEAD `ae6ca65220599f4d78d3e5f59ea1141b46f29552`, main, empty index. No branch/worktree or commit during these tasks.
- Preserve consumed v13, its OUT/CASE identity, frozen hashes and all historical sources. No retry/freeze/capture in v13.
- No reset, clean, full add, push, real camera, old actual35 owner contact, guest business-state manipulation or old-case reuse.
- No production prepare/preflight/run or guest/QEMU during offline tests. Isolated temporary fixtures only.
- Counts stay cold35 / storage 19 PASS, 16 INCONCLUSIVE, 0 FAIL / complete stock PASS0 until independent run evidence proves otherwise.

## Review Focus

- Real runner globals and provenance must survive the entire run branch, including repeated admission and finally restoration (Task 2 integration tests).
- A missing/duplicated/different spawn AST must fail closed even when its fixture SHA is supplied (Task 1 negative tests).
- Successor renaming must not redirect immutable runtime support or silently import consumed current-control modules (Task 2 source-set checks).
- Capture/freeze/recovery must bind the actual final sources and plan, not copied v13 evidence (Task 3 gates).
- Temporary test state, mock paths or old output existence must not become production admission evidence (Task 2 isolation tests, Task 3 independent review).

### Task 1: Narrow worker-path adaptation

**Files:** Create `_scratch/s1-takeover-20261211/test_v14_owner_worker_path.py`; create successor `owner_case_adapter_v14.py`, `scope_config_v14.py` under `_scratch/boot-baseline-20261212-task294-command05-v14`. A create-only builder may live outside the candidate scope.

**Interfaces:** `build_run_case(owner, expected_sha: str, worker_source: str) -> FunctionType`; `invoke(runner, manifest, case, approved_manifest, approved_case, root)` unchanged. Candidate path is fixed v14 SOURCE. Case is `case-actual37-next01` with index 1.

- [ ] Write tests using the real SHA-bound runner source and isolated synthetic owner globals; capture intended argv without creating production media or launching a process. Assert original `owner.__file__`, code filename and shared globals are unchanged, argv[1] equals fixed candidate, and manifest/case/deadline/strict-owner arguments are intact.
- [ ] Run against the unimplemented successor interface (or the v13 adapter via an explicit baseline switch) and record the expected failure for missing worker routing; do not call production candidate entrypoints.
- [ ] Create only the minimal successor control copies. Implement exactly one Popen argv-list anchor replacement, retaining the existing case-name/index changes; exact counts must be [1,1,1]. Reject changed SHA and wrong fixed worker path; retain lexical path safety.
- [ ] Add failing negative cases then implement their guards: missing/duplicate/different spawn anchor, changed SHA, wrong case/path. Use temporary changed-source fixtures, never edit inherited runner bytes.
- [ ] Run `python3 -B _scratch/s1-takeover-20261211/test_v14_owner_worker_path.py`; require all tests pass, no VM or production output.
- [ ] Review the Task 1 diff. Defer commit under the global fixed-HEAD constraint.

### Task 2: Integrate fresh candidate and source closure

**Files:** Create the 11 explicit v14 control-source counterparts of the v13 source tuple; create `entry-v14.json`. Reuse original pinned support files as immutable inputs. Create `_scratch/s1-takeover-20261211/test_v14_candidate_origin.py` and source-set/offline validation driver.

**Interfaces:** Fixed HERE `_scratch/boot-baseline-20261212-task294-command05-v14`, OUT `_scratch/boot-baseline-20261212-g3-task294-command05-v14`, CASE `case-actual37-next01`. Existing prepare/preflight/run/internal-worker CLI contracts remain gated and are not exercised on production outputs during this task.

- [ ] Derive a create-only builder from reviewed source reads, not from copied receipts. It must refuse existing destination/outputs and record all source/destination hashes. Retarget current v13 control names and identity strings only; retain v12 runtime/launcher and immutable support references.
- [ ] Write an isolated run-branch regression demonstrating v13-style `owner.__file__` mutation is rejected by repeated provenance verification. Verify this failure before implementing the successor run branch.
- [ ] Move fixed SOURCE before adapter construction, pass it explicitly, and remove only owner.__file__ save/mutate/restore. Preserve snapshot/seal hooks and finally behavior. Keep worker argv admission unchanged except successor names.
- [ ] Tests must inspect owner module identity and call unchanged `verify_loaded_historical_modules` before/during/after the synthetic run boundary. Confirm origin mutation still fails. Test exceptional restoration and rejected paths; all filesystem effects confined to TemporaryDirectory.
- [ ] Verify explicit local-source membership, inherited bytes and declaration projection. Retarget projection only if its declaration is current-scope-specific, with a new pinned helper rather than editing the v13 helper. Add the approved design/plan to the successor source set.
- [ ] Run all applicable v14 offline suites including adapted admission/capture/freeze/recovery/worker tests in isolated fixtures; inventory which inherited suites are applicable before execution. Do not blanket-discover scratch tests that can run guest entrypoints. Record commands, failures, source hashes and before/after membership; no omitted failures.
- [ ] Review final diff and prove v13 source/freeze hashes still equal the safe-point receipt. Defer commit.

### Task 3: Complete-source audit, fresh capture/freeze and admission

**Files:** Fresh successor validation, whole-source review, disposition, captured entry, freeze and recovery artifacts; supporting receipts outside candidate HERE as needed.

**Interfaces:** Existing gated create-only capture/freeze and read-only admission APIs retargeted to v14. Validation and review bind the exact final source-set hashes.

- [ ] Independent reviewer reads the complete successor control diff and immutable support closure, verifying Task 1/2 proof and the worker launch/lease/lock/closure chain. Resolve proven Critical/Important findings; do not waive provenance or misrepresent generic API risks as demonstrated normative failures.
- [ ] Bind reviewed plan SHA, validation SHA, source membership and disposition in successor material. Capture once on explicit fixed HEAD, with stable lossless repo snapshots and empty index.
- [ ] Revalidate the post-capture source set without modifying captured bytes; independently check final bindings.
- [ ] Run the normative successor freeze exactly once. Collect terminal receipt; never resend an unknown outcome. Verify recovery archive/receipt and source identities.
- [ ] Fresh read-only admission must verify HEAD/main/index/repo snapshot/source/recovery/process/output gates. Preserve its receipt. No QEMU launch if any gate fails.
- [ ] Only after those checks, execute the one gated prepare/preflight/run chain for the new CASE; audit QEMU birth, same-case ownership, closure ordering and storage independently. No PASS/count from invocation alone; no old v10/v12 closure CLI on successor data.
- [ ] Keep all commit actions deferred until the fixed-HEAD obligations reach their authorized terminal safe point.

## Self-review

The plan covers the single approved change, negative input classes, source isolation, immutable evidence and launch gates. It does not redesign guest behavior or acceptance. Signatures and fixed identity names are shared across tasks; only Task 1 changes the adapter interface. Offline runner tests must use prevented-effect seams and must not invoke original production entrypoints. No task authorizes a freeze/launch retry or a commit.
