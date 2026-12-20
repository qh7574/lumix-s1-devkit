# S1 v14 worker entry without runner-origin mutation

## Intent and status

The human selected approach 1: a narrow AST worker-path anchor in the existing owner adapter. The human approved this short design and continuation within its boundary before successor scaffolding or implementation. The objective remains an honestly audited first complete stock boot PASS, followed by the authorized series; this change itself proves neither boot nor PASS.

## Established failure

The consumed v13 run exits during the runner's second admission at `s1_baseline_runner.run_case:316`. `candidate_v13.main` temporarily assigns the candidate path to `owner.__file__`; `owner` is exactly `sys.modules['s1_baseline_runner']`. The historical provenance guard then correctly rejects its origin inside the current candidate HERE. The exception precedes `prepare_case:321` and owner `Popen:341`. The OUT contains only manifest and preflight evidence; CASE and worker lease are absent. A post-run safe-point receipt is `_scratch/s1-takeover-20261211/v13-prevm-safe-point.json`. No guest-shutdown inference is made from process absence.

## Approaches

1. **Selected:** extend the SHA-authenticated owner adapter with one tightly counted AST substitution at the worker spawn. Preserve the runner module origin and existing worker argv gate. This adds one exact AST anchor alongside the existing two identity anchors.
2. Alternative: authenticate original runner argv in the worker Popen seam, then rewrite argv[1]. Feasible, but gives the worker gate a new transformation role.
3. Rejected: relax historical provenance checks, rewrite receipts, edit historical runner sources, or repair/reuse v13. These would weaken provenance or violate immutable consumed-scope constraints.

## Short design

- Create a fresh successor candidate scope `_scratch/boot-baseline-20261212-task294-command05-v14`, OUT `_scratch/boot-baseline-20261212-g3-task294-command05-v14`, and case `case-actual37-next01`. The case label is a scope identifier, not a counted cold boot: accounting stays cold35 until independently proven QEMU birth. Preserve all v13 bytes and historical source hashes.
- `owner_case_adapter_v14.build_run_case(owner, expected_sha, worker_source)` reads the original runner code identified by its code filename and checks the existing exact SHA. In the single `run_case` function, retain the two already-reviewed identity changes for the new case. At exactly one `subprocess.Popen` argv-list anchor whose first elements are `sys.executable`, `str(Path(__file__).resolve())`, and `'_strict-owner'`, replace only the second element with the explicit v14 candidate path. Reject missing/duplicate/different anchors. The normative caller supplies its fixed SOURCE; no command string, new CLI or arbitrary path routing is introduced.
- Keep the adapted function's shared `owner.__dict__` and original code filename. Do not copy globals or execute adapted code into the owner module. Keep `owner.__file__`, its loader/spec origin and historical execution receipt unchanged throughout the run.
- Define the fixed candidate SOURCE before building the adapted function. Remove only the `owner.__file__` save/mutate/restore operations in v14. Keep snapshot/seal hooks and their existing finally restoration. Worker argv, manifest/case/deadline/lease/lock checks remain unchanged except explicit successor identity names.
- Reuse previously accepted host/launcher support only as immutable pinned source inputs, never reuse old CASE or acceptance outputs. Recompute only successor control-source/plan/validation/review/capture/freeze bindings; do not refresh historical pins to accommodate changes.

## Proof and acceptance

1. A regression must fail against the consumed v13 adapter without changing v13. The existing diagnostic API test currently raises TypeError because the explicit worker_source interface is absent; this is preliminary evidence, not a passing regression suite.
2. In fresh offline tests, exercise the real adapted runner with isolated fixtures and stopped-before-spawn seams: assert the captured worker argv points to the exact candidate, original module provenance remains intact during repeated verification, and the same globals/strict-owner manifest/case/deadline are preserved. No VM, real case media, inherited case, guest requests or production prepare/preflight/run/freeze is allowed in these tests.
3. Negative tests cover changed runner SHA, wrong case/path, missing or duplicate spawn anchor, and candidate origin mutation still rejected by the unchanged historical guard. Tests must fail before the corresponding implementation and then pass.
4. Review the complete successor source membership, source-set before/after tests, candidate run/worker paths, immutable support closure and recovery. Independently review the final diff. Capture and freeze once only after the offline gates pass; perform fresh read-only admission before the gated prepare/preflight/run chain.
5. A successful host regression or admission is not boot PASS. Only later independently audited QEMU birth, same-case ownership, closure ordering, storage three-state evidence and complete stock milestones may change accounting.

## Constraints and non-goals

Fixed HEAD `ae6ca65220599f4d78d3e5f59ea1141b46f29552`, main, empty index. No reset, clean, full add, push, branch/worktree, real camera, old actual35 owner contact, guest business-state manipulation, v13 retry or v10/v12 closure CLI on the consumed attempt. No commit until the fixed-HEAD obligations reach their authorized terminal safe point. No unrelated refactor, provenance exemptions or acceptance-contract change.
