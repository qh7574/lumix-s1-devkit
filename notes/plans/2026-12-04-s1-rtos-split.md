# S1 Checkpoint Closeout and RTOS Machine Split Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Freeze the observed S1 scene-0x1001 checkpoint and add a separately selectable, behavior-tested `s1-rtos` QEMU machine without disturbing the two existing VMs or changing S5 defaults.

**Architecture:** Register a thin S1 QOM subclass of the existing shared RTOS backend. A small profile header supplies the native S1 memory choices, while the common backend retains explicit S5 compatibility switches. Keep fixture selection independent of machine identity.

**Tech Stack:** Python 3 stdlib/unittest, QEMU 9.2.4 C/QOM, WSL Ubuntu-24.04, Ninja, native ARM guest probes.

**Spec:** `notes/s1-rtos-split-design-2026-12-04.md`

## Global Constraints

- 原工作区的未提交修改不带入本分支。
- 所有临时内容留在当前项目 `_scratch`；长期源码和说明才进入 Git。
- 原现场不执行新命令，不连接其调试端口。
- 禁止运行按机型名称全局 pkill 的旧回归入口。
- 构建不得覆盖 `/root/s1/qemu-src/build*` 或 `/root/s1/qemu-install`。
- 不因选择 S1 机型自动开启 PHY/APU、APU runtime/output、UART14、frame/display fixtures 或改变外部电平。
- 未经验收的接口不切换默认入口；NAND 常驻底座与 SD 插件在本阶段之后。

## Review Focus

- Replaying a previously failed request must preserve its known partial effects or fail with evidence; a forged completion file is never an acceptable substitute (Task 1).
- Parent-shell S1 environment variables must not silently turn a default-off fixture on in a claimed native-default test (Task 2).
- Explicit legacy S5 compatibility flags must retain their behavior after native S1 gains defaults (Task 2).
- RAM-layout reporting must describe actual independent backing, not retain a misleading S5 alias report (Task 2).
- Failed startup, an existing output directory, or a missing asset must stop a private test without touching the preserved VMs or shared binaries (Task 3).

---

### Task 1: Freeze and repeat the observed checkpoint

**Files:**
- Modify: `notes/s1-qemu-progress-2026-12-04.md`
- Create: `notes/s1-qemu-closeout-2026-12-04.md`
- Temporary only: `_scratch/s1-rtos-split/{progress.md,seal,baseline-replay}`

**Interfaces:**
- Consumes: original scene directory `E:/Project/S1/_scratch/qemu-rtos/nand/live-apu-native-swap-20261204-01`, its command JSON files, launcher and recorded identities.
- Produces: an immutable-copy evidence manifest with SHA256 values, a per-command replay result and a verified endpoint/explicit remaining gap. Later tasks use these hashes and fixture settings as their comparison baseline.

- [ ] **Step 1:** Snapshot the original 027 completion, scene/display/RTC reports, rendered image, command recipes and launcher dependencies into an exclusive ignored seal directory; hash rather than duplicate the large NAND/program files. Record original process IDs and command lines.
- [ ] **Step 2:** Independently assert completion=true, scene 2→0x1001, swaps=6 and clock_valid=1; explicitly retain the unchanged RTC-time/visual-identity limitations.
- [ ] **Step 3:** Build a temporary replay launcher from the original source using a unique output, binary and machine parameter. Inspect command dependencies; represent the actual known 026 partial execution in the replay without synthesizing completion evidence.
- [ ] **Step 4:** Run a private repeat against the original output-fixture binary, using original loader1/NAND and the same explicit fixtures. Compare scene, swaps, original code identity and request results; save failures without writing through them.
- [ ] **Step 5:** Record exact repeat results and fixture boundaries in closeout notes, update the chronological progress note, and commit only the intended notes.

Verification: private replay result reports its actual endpoint and expected command results, while the original program/NAND hashes and original VM identities remain unchanged. No claim of pixel-level UI identity or RTC persistence is implied.

### Task 2: Add native S1 machine profile with red-green behavioral coverage

**Files:**
- Create: `_scratch/qemu_harness/s1-rtos.c`
- Create: `_scratch/qemu_harness/s1_rtos_profile.h`
- Create: `_scratch/qemu_harness/s1_machine_profile_test.py`
- Modify: `_scratch/qemu_harness/patch_qemu.py`
- Modify: `.gitignore` (retain only these maintained sources)

**Interfaces:**
- Consumes: common machine `MACHINE_TYPE_NAME("s5-rtos")`; original `S1_SPLIT_HIGH_RAM` / `S1_LINUX_HIGHMEM` compatibility settings.
- Produces: `MACHINE_TYPE_NAME("s1-rtos")`; `s1_rtos_native_profile(Object *obj) -> bool`, `s1_rtos_split_high_ram(Object *obj) -> bool`, and `s1_rtos_linux_highmem(Object *obj) -> bool` inline predicates; CLI `s1_machine_profile_test.py --qemu PATH --out NEW_DIRECTORY`.

- [ ] **Step 1:** Write the real-QEMU profile probe first. Clear inherited `S1_*` environment values per case. Assert that a native `s1-rtos` starts, has four CPUs, executes real ARM stores at low/high pairs 0x400000/0x80400000, 0x5b7618/0x805b7618 and 0x2008000/0x82008000 with independent values; expect S5 default aliasing and S5 explicit split compatibility.
- [ ] **Step 2:** Probe native highmem at 0x1f0000000 and its 128 MiB extent, inspect actual memory-tree/QMP output and `ram-layout-json`, and assert display/frame/APU synthetic runtime fixtures remain off absent explicit enablement. Add the native-with-legacy-flags-zero case so compatibility environment values cannot disable S1's required RAM layout.
- [ ] **Step 3:** Run the probe against `build-output-fixture-20261204/qemu-system-arm` and record RED: missing `s1-rtos`; S5 characterization cases should retain their observed behavior.
- [ ] **Step 4:** Implement the S1 subclass with a partial-research description and `s1-rtos.ram` identity; share the parent backend. Install the local profile header and C file through `patch_qemu.py`, add Meson registration, replace only the two memory-selection gates and correct RAM-layout reporting.
- [ ] **Step 5:** Recreate patches in an isolated source tree, apply twice, and reject missing/ambiguous anchors. Build only into an isolated destination. Run the same actual-QEMU probe to GREEN, including native/legacy memory and default-off checks.
- [ ] **Step 6:** Run host unittest discovery and the existing focused RAM/NAND/boot compatibility checks through private VM ownership. Commit implementation and tests.

Expected RED: old QEMU exits with unsupported machine type for S1, while existing S5 compatibility cases retain their behavior. Expected GREEN: all profile cases and focused checks pass; a real high-address store cannot corrupt the paired low S1 address.

### Task 3: Integrate validation, review, and handover

**Files:**
- Create: `_scratch/qemu_harness/s1_profile_validate.py` only if a reusable safe runner is needed after Task 1; otherwise keep the temporary replay recipe with its hashed manifest.
- Create: `notes/s1-rtos-profile-2026-12-04.md`
- Modify: `notes/s1-qemu-closeout-2026-12-04.md`

**Interfaces:**
- Consumes: Task 1 manifest and endpoint; Task 2 native machine and behavioral report.
- Produces: explicit native-machine launch/build commands, validation reports, limitations, and an independently reviewed feature branch.

- [ ] **Step 1:** Run the frozen original-loader replay in a new private scene using the new candidate `s1-rtos`, omitting the two now-intrinsic memory flags while retaining all explicit fixtures. Compare against Task 1; if the original replay cannot reach its old endpoint, retain the new machine as an explicit candidate and document the blocker rather than switching defaults.
- [ ] **Step 2:** Run missing-asset/existing-output/startup-failure negative cases on any new reusable runner, proving they only terminate its owned subprocess. Test changes to the runner RED→GREEN before implementing them.
- [ ] **Step 3:** Record exact binary/source hashes, native vs legacy RAM contracts, build/replay commands, test counts and remaining IRQ/vision/RTC/hardware boundaries. Verify old scene processes and all original identities again.
- [ ] **Step 4:** Request one fresh whole-branch review against this spec and plan. Fix Critical/Important findings in a single red-green pass; record deferred minors and decisions.
- [ ] **Step 5:** Commit reviewed results and report the feature branch, code paths, verified behavior and next gate. Do not merge main or replace a shared install in this task.

Final verification: the new machine is selectable and behavior-tested, the reported default/fixture state is accurate, native replay status is explicit, the original two VMs are intact, and Git contains only maintained source/docs/tests rather than generated firmware or temporary evidence.
