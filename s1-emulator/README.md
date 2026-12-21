# s1-emulator — Panasonic Lumix DC-S1 (MC892) QEMU 模拟器

固定版 DC-S1 V2.40 研究用 QEMU 模拟器源码、定制设备模型、运行器与回归测试。

## 目录结构

- `qemu-src/`（gitignored）：完整固定版 QEMU 源码树（已合入 GPU080 最终设备源码 + 修复 32 位命令写与镜像尺寸强校验的 `s1_nand.c`）。
- `s1-devices/`（入 Git）：S1 全部自研/定制外设与机器源码：
  - `hw/`：`s1.c`, `s1-rtos.c`, `s1_nand.c`, `s1_pcie.c/h`, `s1_ssp_peer.c/h`, `s1_boot_*.h`, `s5-rtos.c`, `s5_body_inputs.c`, `s1_body_input.h`, `s1_gpu.c/h`, `s1_gpu_objects.h`, `mc892_osd_gpu.c/h`, `mc892_vin.c/h`, `dmp_pair.h`
  - `plugins/`：`s1_gpu_events.c`（TCG GPU 事件插件）
- `bin/`（gitignored）：统一编译好的 `qemu-system-arm` 与 `s1_gpu_events.so`。
- `runner/`：冷启动验收器与运行工具（`stock_coldboot_runner.py`, `stock_trace_allowlist.json`, `gpu080_strict_adapter.py`, `qarm.py`, `s1_uart2_command14_peer.py`）。
- `scripts/`：构建与 NAND 镜像脚本（`build.sh`, `patch_qemu.py`, `mk_s1_nand.py`, `s1_doctor.py`）。
- `tests/`：NAND 模型与安全基线回归测试（`s1nand_*.py`, `test_stock_coldboot_safety.py` 等）。

## 常用命令

```bash
# 运行安全差值与写盘器离线单元测试
python3 -B -m unittest s1-emulator/tests/test_stock_coldboot_safety.py s1-emulator/tests/test_span_writer.py -v

# 运行 NAND 模型 32 位命令写 + 镜像尺寸严格校验回归测试
python3 -B s1-emulator/tests/s1nand_cmd32_and_image_size_test.py

# 运行原厂完整冷启动验收（已完成连续 10 轮 stock-10x 10/10 PASS 基线）
python3 -B s1-emulator/runner/stock_coldboot_runner.py --case coldboot-check-01
```
