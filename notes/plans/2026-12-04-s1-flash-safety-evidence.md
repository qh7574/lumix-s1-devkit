# S1 firmware safety evidence implementation plan

> Use superpowers:executing-plans inline; user authorizes continued work on main without further planning confirmation.

**Goal:** Build reliable boot/failure evidence for eventually testing camera firmware flash safety; a diagnostic HUD pass is not a physical safety certification.

**Architecture:** Keep firmware and device responses unchanged while fixing host-side acceptance. Classify complete success, observed guest failure, and incomplete observations separately. Match each RPC by its actual client packet plus command and sequence. Resolve the read CPU virtual address to physical memory and cross-core aliases before tracing the initial response producer. Later add explicitly scoped negative controls and persistent-write validation when the corresponding real hardware protocols are identified.

**Tech Stack:** Existing Python unittest harness, original ARM firmware, QEMU native s1-rtos, WSL Ubuntu-24.04.

**Spec:** User instruction and notes/s1-c201-independent-review-2026-12-04.md.

## Constraints

- Work and checkpoint commits on main only; preserve original 21 dirty user files and every historical receipt.
- No physical camera writes, firmware patches, forced success values, or default-enabling diagnostic fixtures.
- No global pkill or unsafe reuse of shutdown scripts. Fresh VM/output per experiment; preserve a failed VM through its owner for causal inspection.
- Pin candidate, loader, NAND, firmware, launcher and helper identities. Never treat timeout or an unmatched initialization handshake as op29 success.

## Tasks

- [ ] 1. Add s1_boot_evidence.py and test_s1_boot_evidence.py. Pin C3 and O as incomplete, C2 as observed failure, require matched terminal op29 response plus real endpoint for complete success. Reject wrong command, packet, pending sentinel, mismatched response, and invalid input evidence. Red/green tests, then checkpoint commit.
- [ ] 2. Add a maintained strict replay/controller entry beside the harness. Leave archived replay script/receipts unchanged; add explicit outcome and phase evidence, identity manifest and owner cleanup. Verify actual cold boot and an intentional incomplete control.
- [ ] 3. Observe response at 48e84c/48e850 with actual CPU, packet identity and header; query CPU-specific VA-to-PA mapping and verify physical/virtual values. Resolve CPU3 kernel alias before relying on write-watch non-hits. Seal first producer or report narrower observation only.
- [ ] 4. Run same immutable configuration to a terminal condition; distinguish guest faults from harness timeouts. Add negative controls only where their semantics and expected failure are verified. Document remaining gaps in NAND/update/recovery/power-loss and true hardware equivalence; do not call flash safety validated without them.

## Review focus

- Reused RPC buffers or unrelated op52 handshake must not match op29.
- Partial runs must not increase successful-boot counts.
- CPU/ASID aliases and device/DMA writes must not be excluded by a single VA watch.
- Fixture-triggered success is diagnostic; real update persistence and recovery are independent requirements.
- Host timeout, guest failure and unknown hardware status remain separately inspectable.
