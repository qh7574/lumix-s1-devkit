# S1 QEMU host GUI（历史归档）

> **归档提示**：本目录为早期 Windows/Tk 桌面启动器归档，仅作历史参考。当前实时交互请使用上级目录的拟物浏览器控制台（详见 [../README.md](../README.md)）。

This directory is an isolated host-side controller.  It does not import or
modify `_scratch/qemu_harness`, does not patch guest bytes, and never writes a
ready/mailbox/PC value.  Runtime session files are written under
`_scratch/s1-qemu-gui/` (the source directory itself is the only repository
code changed by this task).

## Launch on Windows

From the repository root, with WSL distribution `Ubuntu-24.04` and the
research QEMU installed at `/root/s1/qemu-install/bin/qemu-system-arm`:

```text
py tools/s1_qemu_gui/launcher.py
```

Equivalent module form:

```text
py -m tools.s1_qemu_gui
```

The GUI starts QEMU only after **启动（暂停）** is pressed.  It uses the WSL
wrapper and a local QMP TCP endpoint, then obtains status and ARM PC from real
QMP commands (`query-status` and HMP `info registers`).  **暂停 / 继续 / 停止**
are QMP/process controls.  All session command metadata, QMP events, stderr and
serial tails are retained in a timestamped directory below
`_scratch/s1-qemu-gui/`.

## Entry and image contracts

* The default natural entry is the unmodified `_scratch/s1_plain/00_loader1.bin`
  loaded at reset address `0x0` with the reliable
  `_scratch/qemu-rtos/nand/bootlayout/s1-nand-bootlayout-l3p27.bin` image.  It
  is loader1-only preloading; it is not `rtos_patchboot`, direct-program
  preload, or a guest-ready shortcut.
* The standard NAND image and a user-selected physical NAND path are available.
  NAND writes are disabled by default (`S1_NAND_ALLOW_WRITE=0`); inherited
  legacy S1 environment variables are not used by a clean launch.
* `custom-test` accepts a user-provided raw reset blob.  It is an explicit test
  entry and must not be described as original firmware or natural-chain proof.
  The UI reports only loaded-byte metadata and the PC actually observed by
  QMP.  A diagnostic loader's marker is evidence for that loader only.
* `original` calibration is the default.  `synthetic` is an explicit software
  fixture profile and is never physical camera calibration.

## Frame boundary

The S1 QEMU model currently has no proven native camera framebuffer/scanout.
The **帧缓冲查看器** button reads real guest RAM using an explicit address,
width, height, stride and pixel format. Pause the VM first. RGB565LE, RGB888
and BGRX8888 are supported; each read is limited to 32 MiB of DRAM/native SRAM.
MMIO reads are rejected. The viewer does not guess an S1 camera display ABI.

To test custom code that writes pixels:

```text
py tools/s1_qemu_gui/build_demo.py
```

Choose `custom-test`, select
`_scratch/s1-qemu-gui/frame-demo/firmware.bin`, set address `0`, select NAND
`none`, and use one vCPU. Press **启动（暂停）**, **继续**, then **暂停** after a
few seconds. The observed PC should be `0x60`. Open **帧缓冲查看器**, press
**填入诊断示例参数**, then **读取实际 guest 帧**. The explicit test layout is
RAM `0x01000000`, 320 by 180, stride 640, RGB565LE. All pixels are written by
`tools/s1_qemu_frame_demo.S`; the host only decodes their format. This is a
custom firmware display test, not an S1 menu or sensor frame.

The smaller marker-only demo is
`_scratch/s1-qemu-gui/diagnostic/diagnostic.bin`: it parks at PC `0xC` after
writing `0x53315145` to SRAM `0x70028000`. Frame-demo writes `0x53314642` and
parks at PC `0x60`. Generated binaries and captures remain in `_scratch`.

Windows/Tk integration has exercised the actual buttons, QMP state, SRAM
marker, and 320 by 180 PhotoImage pixels. Reports and focused screenshots are
under `_scratch/s1-qemu-gui/ui-smoke/`; backend execution reports are under
`integration/` and natural loader-only boot reports under `natural-integration/`.
The original NAND chain still stops in loader2 initialization; full camera
startup, the original camera GUI, and NAND-base/SD-plugin integration remain open.

## Pure-logic checks

No QEMU or build is run by these checks.  They validate command construction,
path conversion, PC parsing and configuration safety only:

```text
py -m unittest discover -s tools/s1_qemu_gui/tests -v
```

The parent agent owns the single real WSL/QEMU integration run; do not run a
second QEMU instance in parallel.
