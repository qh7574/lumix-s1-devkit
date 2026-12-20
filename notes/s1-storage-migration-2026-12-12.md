# S1 storage migration handoff

> **2026-12-13**　[WSL 独立工作区与自检入口](s1-wsl-workspace.md)。协作请直接打开 `/home/qh7574/projects/S1`，下文旧盘符仅供历史核对。

The user will move Ubuntu-24.04 to D. After that, the assistant will copy the complete S1 workspace into the distribution's Linux filesystem, verify it, and handle the historical absolute-path bindings. Preserve the E copy until verification and explicit cleanup authorization.

## Capacity and current storage

- Ubuntu currently resides at C:\Users\Scrkte\AppData\Local\wsl\{f7d7c656-f5cc-46c9-bbfa-4561caa44588}\ext4.vhdx, 17.45 GiB at measurement.
- E:\Project\S1 contains 81210 files totaling 214.74 GiB in logical lengths at measurement. Include .git, .superpowers and all ignored _scratch artifacts. A Git clone alone omits runtime dependencies and working evidence.
- C and D are partitions of the internal ZHITAI TiPlus5000 NVMe. D had approximately 40 GiB free at measurement. A conservative ordinary-copy estimate is about 235 GiB for distribution plus workspace; preferably reserve 260 GiB or more for ongoing runs. Project size above is the sum of logical file lengths. Sparse-aware copying may use less actual space, which must be measured before relying on that reduction.
- Linux / currently uses ext4 on /dev/sdd. /mnt/e is a Windows E drive 9p mount. File reads repeatedly waited in p9_client_rpc during the run.

## User's step, after the task's processes have closed

Save any other Ubuntu work and close its terminals. In Windows PowerShell, choose a new unused target directory and execute:

```powershell
wsl --terminate Ubuntu-24.04
wsl --manage Ubuntu-24.04 --move D:\WSL\Ubuntu-24.04
wsl -l -v
```

Installed WSL 2.5.10 help explicitly advertises --manage and --move. Keep the existing Ubuntu-24.04 distribution name. Tell the assistant the resulting location once the move finishes. Project files on E have not moved with the distribution.

## Assistant's subsequent step

1. Confirm the distribution's new VHD location, capacity and stable state.
2. Copy the full project into a fresh Linux directory, for example /home/scrkte/projects/S1. Preserve Git metadata, inherited dirty files, ignored sources, original evidence, permissions and bytes. Verify before any source cleanup.
3. Retain the original absolute Linux root /mnt/e/Project/S1 as an explicitly documented compatibility mount pointing at the new Linux directory, or perform a reviewed successor-path conversion. Existing sealed history embeds this path; broad search-and-replace would invalidate its identities. Ensure the compatibility path resolves to ext4 rather than the external disk before running.
4. Compare HEAD/main/index, inherited status/diff bytes, protected37, the frozen v14/v15 source maps, actual firmware/QEMU/seed hashes and required external dependencies. Check complete copy membership and content before treating the Linux copy as authoritative.
5. Configure the active chat/workspace to use the Linux project. Retain the E copy until verification and a separate decision about its removal.
6. Start a fresh unused case after current source and admission checks. The previous case is consumed. First prove source1 completion and first frame, then proceed to same-case storage, settings save, HUD, interaction and stability. Record a timing comparison under the same software and budgets.

## Resumption point

Reviewed fix02 is _scratch/actual36-v13-work/controller-lifecycle-fix02/lifecycle_fix02.py. The latest consumed scope is _scratch/boot-baseline-20261212-task294-command05-v15, case-actual38-next01. It ended at a host request001 timeout after LIVE_READY. No live source1 completion has been established. The next run should preserve that distinction and use the migrated filesystem to test the same integration.

## Completed migration on December 12

Ubuntu-24.04 now uses D:\WSL\Ubuntu-24.04\ext4.vhdx. The authoritative S1 checkout is /home/qh7574/projects/S1 on ext4. The Windows E copy remains at af21c22 as a backup. Open the Linux checkout for all new work.

The transfer preserved 81,243 files, 230,584,288,400 logical bytes and 7,147 directories including ignored evidence. Zero chunks became sparse extents. Initial allocation was about 20 GiB. The source SHA-256 list is /home/qh7574/projects/s1-transfer.jsonl with digest 130962c7249186930750863fc2de7e4158bd942c5844bc8941381d164d94b802. Target reread found a refreshed .git/index. After equal staged entries were verified, the original index was restored and checked along with the remainder. No membership or hash mismatch remained. Subsequently only the two detached worktree pointers were rebased from E to the Linux path. The historical worktree still resolves to 68d58c9.

Git main at af21c22 had an empty staging area. WSL porcelain and binary diff matched v15 byte for byte, including pre-existing Windows/Linux line-ending differences. All 37 protected files, 490 v14 and 491 v15 source pins, QEMU, seed, loader, program and NAND hashes passed. No historical evidence was rewritten.

Before each session verify the compatibility mount. The bind is session-local. From Ubuntu, with the original E mount available, use the following only when the target still resolves to the original 9p directory.

```sh
sudo mount --bind /home/qh7574/projects/S1 /mnt/e/Project/S1
findmnt -T /mnt/e/Project/S1
test /mnt/e/Project/S1 -ef /home/qh7574/projects/S1
```

Use the compatibility path for frozen tooling. Require ext4 and the same directory before launch. Windows applications opening E directly still access the old copy.

## E duplicate cleanup and active launch method

This supersedes the temporary bind and E backup instructions above. Ubuntu-24.04 now holds the active checkout at /home/qh7574/projects/S1. No E project files are required. Rechecked the 81,243 migrated files and all 81,241 original members still on E. Two old Codex temporary references were already absent. Nine differing revisions were separately copied to /home/qh7574/projects/s1-e-preserved. The current E Git metadata including the new temporary reference was independently archived and verified in /home/qh7574/projects/s1-e-git-final.zip (542 files). Cleanup removed 80,679 verified copies followed by 563 read-only copies rehashed on both sides. Some Windows Git directory handles remained unavailable. No forced closure. The temporary WSL bind has been unmounted.

From the native checkout use the scoped launcher below for legacy diagnostics. It supplies the former path inside a private mount namespace. The temporary parent directories use tmpfs and the actual checkout remains on ext4. The wrapper requires root for private mounts and runs a supplied local command, so use trusted commands only.

```sh
cd /home/qh7574/projects/S1
sudo bash tools/s1_baseline/run-in-ext4.sh git rev-parse HEAD
```

Ordinary editing and Git commits use the native checkout as qh7574. After cleanup the Linux object connectivity check passed. Verification manifests and cleanup receipts are in /home/qh7574/projects/s1-*.json and s1-transfer.jsonl.
