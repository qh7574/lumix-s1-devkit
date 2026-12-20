# S1 original PCIe storage path implementation plan

> Use superpowers:executing-plans inline on main. User has requested continued autonomous mainline simulation work and checkpoint commits; no further design question is needed for this required hardware component.

**Goal:** Replace the missing PCIe transport behind the original DFS/NWA/NVMe error with observable standard bus behavior, without patching the guest or forcing success.

**Architecture:** Reuse QEMU's DesignWare host and NVMe endpoint, with a small native S1 board adapter for the original DTB register windows and IRQs. Enable it explicitly as experimental. Keep endpoint media in a new synthetic test file, never the preserved NAND candidate. Audit platform wrapper behavior against original kernel accesses before implementing unknown registers.

**Tech Stack:** QEMU9.2 C board/device model, original ARM/Linux firmware, Python actual-ARM and host identity regressions, isolated offline WSL build.

## Evidence and boundaries

- Original DFS op29→16cf8→16534→3605c returns7→C201. The actual PCI adapter open at74298→740bc returns2 with error slot7. Three observed power opens/ioctls pass; three sysfs0000:01:00.0 opens fail ENOENT; three /dev/nvmd opens fail ENXIO. Actual libc TLS/code verified, no guest calls injected.
- Original NAND DTB matches stock28_dtb.bin byte for byte (4096 bytes, SHA d70a6ba5647d982e006c342f5079a79b89375675bc633f4a17ded3803a9b59f2). No old prepared-DTB assumption is allowed.
- DTB compatible panasonic,pvc03v-pcie/snps,dw-pcie. ELB7c30c000/1000, PHY7f0f0000/400, BLK7c015000/400, DBI7c1c0000/2000. CPU outbound PCI ranges start PA400000000. SPI interrupts320,321,322 plus INTx333; GIC IDs add32. Confirm which platform source routes MSI, do not blindly label all four interrupts.
- Current s1-pcie-phy-status is a synthetic poll state, not a link partner or endpoint. query-pci in the current VM is empty. Original builds, paused failed VMs, the21 dirty files and archived receipts remain intact.
- Physical camera NAND geometry, CFexpress identification, power loss, persistence, ECC and original updater recovery remain unqualified. A generic virtual NVMe endpoint is explicitly synthetic media, not proof of real-card equivalence.

## Files and work units

- [x] 1. Seal failure chain and model absence. Done9c87df0; original code/errno/transaction identities, host74 tests, original DTB match and empty PCI topology retained.
- [ ] 2. Add s1_pcie.h/s1_pcie.c adapter and opt-in board wiring in patch_qemu.py. Update local-file copy/build Kconfig/Meson plumbing only as required. Use existing DesignWare implementation for config transactions, ATU, PCI DMA and MSI; avoid a second incomplete NVMe implementation. Default-off S1 and legacy S5 mapping must remain unchanged.
- [ ] 3. Add s1_pcie_test.py. First run against old binary must fail missing property/device. Run actual ARM stores through original DBI/ATU/config windows, enumerate root and one explicit endpoint, validate BAR sizing/assignment, device absence, DMA bounds and MSI delivery/ack. Model unsupported mappings as errors rather than readiness. Build in a new workspace ext4 image; do not overwrite any preserved binary.
- [ ] 4. Re-run machine94 checks and original strict DFS trace against new pinned binary. Check kernel PCI enumeration, original nvmd probe/open and matched op29 terminal response; trace any new failure. Verify actual original GUI endpoint independently. Commit each verified node and continue.

## Next uncertainty to resolve

The S1 ELB/BLK wrapper initialization and exact MSI wiring need original kernel evidence. Generic DesignWare by itself is insufficient. Inspect the stock kernel or capture its current MMIO accesses before selecting wrapper bits; record every unverified assumption in device diagnostics. Keep stored/original DTB and runtime device tree distinctions explicit.

## First implementation checkpoint

Recovered31,120 stock kernel symbols with compressed name/type/address/marker checks; three resident functions match64 guest bytes each. Probe lies inside original inittext, so its post-boot recycled bytes are not accepted as identity. Original platform object is allocated. Original probe IRQindex0 handler c01afdb4 is MSI→GIC352; IRQindex1 handler c01afa40 is ELB control→GIC353. INTx mapping→GIC365. Link check readsELB464 bit8; card presence usesELB494 bit4; guest writes47c=41 to train.

Explicit S1_PCIE=1 adapter builds independently; default remains off. Reuses DesignWare's actual dw-pcie secondary bus and standard NVMe. Actual ARM/LPAE config reaches one endpoint above4GiB and observes no endpoint when absent. Link zero at reset, conditional training, disable clears. The10us training/reset timers are an uncalibrated experimental choice, not physical timing evidence. Existing PHY bench profile remains separately explicit. RootID16c3:abcd and virtualNVMe1b36:0010 are generic model identities; Panasonic DBI identity override behavior, ELB control IRQ/hotplug/migration and multi-slot support are not qualified.

The actual out-of-range ARM store revealed a QEMU DesignWare bug: subtracting64-bit base from32-bit inclusive limit wraps the enabled mapping. Old candidate4663df4 lets an out-of-window write change NVMe PCI command00100000→00100006. Corrected window derives limit upper32 from base, and disables inverted ranges. Candidate d7ef13fb920460d4978904196154b1429e7c8e36f0a9bf4729167b31bbe0c81f traps that same ARM store, preserves PCI command, and still enumerates correctly; unrelated high RAM guard remains intact. Reports pcie-config-control-20261204-06/07. Case05 showed high RAM priority already protected it; do not claim the old bug swallowed that RAM.

Host75/75 and default machine94/94 pass. Original binaries and21 user files unchanged. DMA/MSI/admin completion and original nvmd/DFS boot remain the next gates; config-only success is insufficient.
