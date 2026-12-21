# lumix-s1-devkit

**Panasonic Lumix DC-S1（MC892 / V2.40）** QEMU 模拟器、实时拟物网页控制台、卡启动引导器、动态 Hook 插件框架与 Safe-To-Flash 刷机门禁一体化研究工作区。

---

## 免责声明与非官方声明

- **与官方无关**：本项目为独立社区研究项目，**与松下株式会社（Panasonic Corporation / Panasonic Entertainment & Communication Co., Ltd.）及 Lumix 官方无任何关联、授权、赞助或背书关系**。文中提及的 Panasonic、Lumix、DC-S1 等商标与型号名称均归其各自权利人所有，仅用于技术兼容性描述。
- **仅供学习与研究**：本项目全部源码、文档与工具**仅供个人学习、逆向分析、嵌入式仿真与安全研究使用**。
- **不承担任何责任**：使用本项目（包括但不限于编译、模拟、修改固件、加载卡内插件或任何形式的实机尝试）产生的一切直接或间接后果——包括设备变砖、校准数据损坏、存储卡数据丢失、保修失效、法律风险或其他损失——**均由使用者自行承担**，项目作者及贡献者不对任何行为和结果负责。
- **虚拟机与实体机边界**：QEMU 仿真通过**不等于**全部场景的实体相机安全（物理机 `uiTSK` 栈上限、真实 NAND/BCH ECC、多核缓存一致性与供电掉电时序无法仅靠仿真穷尽验证）。
- **不含官方固件与密钥**：本仓库**不包含**任何松下官方固件镜像、专有二进制文件或固件加解密密钥；涉及固件解包/重打包的功能需使用者自行合法提取设备密钥并通过环境变量注入。

---

## 当前验证状态（2026-12-21）

- **原厂冷启动仿真基线**：基于固定版 GPU080 QEMU 完成连续 10 轮独立工作盘冷启动验证（`stock-10x`，**10/10 PASS**）：真存储挂载 + 真实 QOM 按键完成首次设置向导 + 拍摄 HUD ↔ 菜单往返 + 128 拍稳定 + 三阶段 1600×1200 渲染帧 SHA 核验 + 干净退出。
- **实体机已验证闭环（Panasonic Lumix DC-S1 V2.40 + exFAT 存储卡）**：
  - 加固版安全刷写包 `S1___V24.bin`（含 Stage-1 卡启动引导器 + 机内 Safe-Updater 硬门禁 v2）成功刷入实体机并正常冷启动，机内门禁（`0x005918E4`）在运行内存中生效。
  - 卡端 Stage-2 核心 `S1_DK.BIN` 通过 IEEE CRC32 + SHA-256 双重校验加载，并按 `.S1P` 头部 `load_addr` 自动定位槽位。
  - 卡内插件 `BACKUP.S1P`（Slot 2 @ `0x00E70000`，0 个 `.text` 热 Hook）在实体机上成功导出完整 **512 KiB 原厂 EEPROM/校准备份（`S1_BAK.BIN`，524,352 B）**，经宿主核验 `S1BK` v2 尾部 CRC32 与 SHA-256 均 100% 匹配。
- **仅 QEMU 验证、尚未实机测试**：运行时 `.text` 动态热 Hook 示例插件（`KEYMON.S1P`、`CHAIN.S1P`）及异常刷写实机拦截路径目前仅通过 QEMU 与宿主测试，尚未在实体机启用。

---

## 目录结构

```text
lumix-s1-devkit/
├── s1-emulator/                 # DC-S1 固定版 QEMU 定制源码、运行器与回归测试
│   ├── s1-devices/              # [入 Git] 全部 S1 定制外设与机器源码（GPL-2.0-or-later）
│   │   ├── hw/                  #   s1.c, s1-rtos.c, s1_nand.c, s1_pcie.c, s1_ssp_peer.c,
│   │   │                        #   s5-rtos.c, s5_body_inputs.c, s1_gpu.c, mc892_osd_gpu.c, mc892_vin.c 等
│   │   └── plugins/             #   s1_gpu_events.c（TCG GPU 事件插件）
│   ├── runner/                  # 原厂冷启动验收器与安全基线工具
│   │   ├── stock_coldboot_runner.py
│   │   ├── stock_trace_allowlist.json
│   │   ├── gpu080_strict_adapter.py
│   │   └── qarm.py / s1_uart2_command14_peer.py
│   ├── scripts/                 # QEMU 补丁、构建与 NAND 镜像生成脚本
│   ├── tests/                   # NAND 模型（含 32 位命令写与镜像尺寸强校验）及安全差值回归测试
│   ├── qemu-src/                # [本地, gitignored] 上游 QEMU 9.2.4 完整源码树
│   └── bin/                     # [本地, gitignored] 编译产物 qemu-system-arm 与 s1_gpu_events.so
│
├── s1-emulator-live/            # 浏览器实时可视化控制台
│   ├── server.py                # 仅监听回环地址的 HTTP 控制台后端（支持原厂 / --stage2 模式）
│   ├── web.html                 # 拟物风格 DC-S1 全机身按键、拨盘与开关前端界面
│   ├── gpu080_session.py        # GPU080 实时 VM 会话与帧流/按键输入驱动
│   ├── desktop.py / session.py  # 桌面客户端与底层会话组件
│   ├── tests/                   # 离线 HTTP / 会话 / 输入契约单元测试（64+ 用例）
│   ├── legacy-gui/              # 早期桌面 GUI 启动器归档
│   └── runtime/                 # [本地, gitignored] 运行时会话输出（帧图、日志、写时复制盘）
│
├── s1-tools/                    # 第三方固件、卡启动插件与刷机安全门禁工具链
│   ├── stage1-bootloader/       # Stage-1 卡启动引导器（ABI 2.0，IEEE CRC32 + SHA-256，双点注入）
│   ├── stage2-hook-sdk/         # Stage-2 动态 Thumb-2 Hook 引擎（4B 对齐 SMP 原子写、15 区红线防火墙）
│   │   └── plugins/             #   KEYMON.S1P（按键遥测）、CHAIN.S1P（链式 Hook 示例）
│   ├── updater-safe-gate/       # UPD-v2 AES-5 工具、PC 严格审计器、机内硬门禁 v2 与 512 KiB BACKUP.S1P
│   ├── service-unlock/          # 原厂 V2.40 服务模式首次跳签与菜单解锁工具（s1_menu_unlock.py / s1_svc_write.py）
│   ├── reverse-utils/           # 逆向分析与帧缓冲诊断脚本（lumix_ram_dump.py 等）
│   └── firmware/                # [本地, gitignored] 本地原厂固件输入（stock/）与构建产物（out/）
│
├── CURRENT.md / ROADMAP.md      # 当前项目进度与长期验收判据
├── AGENTS.md                    # 协作约定与工作区操作边界
└── LICENSE                      # 开源许可证
```

---

## 环境要求

- **操作系统**：Linux（Ubuntu 24.04 / WSL2）
- **Python**：3.10+（需安装 `Pillow`）
- **交叉编译工具链**（编译 `s1-tools/` 时需要）：`arm-none-eabi-gcc`、`gcc`
- **本地准备项（不随仓库分发）**：
  - 编译好的模拟器二进制：`s1-emulator/bin/qemu-system-arm` 与 `s1-emulator/bin/s1_gpu_events.so`
  - 官方 DC-S1 V2.40 固件包、QEMU NAND backing image 及 FAT32 测试盘
  - **AES-5 固件密钥环境变量**：使用 `s1-tools/updater-safe-gate/` 进行 UPD-v2 解包、验证或打包时，需通过环境变量 `S1_AES5_KEY` 传入用户自行获取的 16 字节（32 位十六进制字符）密钥：
    ```bash
    export S1_AES5_KEY="<32-hex-chars>"
    ```
    未设置时工具会明确报错退出，仓库代码本身不硬编码任何固件密钥。

---

## 快速上手

### 1. 启动拟物网页实时控制台

```bash
# 原厂固件实时交互模式（默认监听 http://127.0.0.1:8765）
python3 -B s1-emulator-live/server.py --port 8765

# Stage-1 卡引导 + Stage-2 动态 Hook 与 .s1p 插件实时模式
python3 -B s1-emulator-live/server.py --port 8765 --stage2

# 自定义 NAND 镜像与 FAT32 卡镜像
python3 -B s1-emulator-live/server.py --port 8765 --nand <path/to/nand.bin> --seed <path/to/card.raw>
```

### 2. 运行离线单元测试与模拟器回归测试

```bash
# 实时控制台全部离线单测（不启动 VM）
python3 -B -m unittest discover -s s1-emulator-live/tests -p 'test_*.py' -v

# 模拟器安全差值与写盘器单测
python3 -B -m unittest s1-emulator/tests/test_stock_coldboot_safety.py s1-emulator/tests/test_span_writer.py -v

# NAND 控制器 32 位命令写 + 镜像尺寸严格校验专项测试
python3 -B s1-emulator/tests/s1nand_cmd32_and_image_size_test.py

# 原厂完整冷启动验收（设置向导 -> 拍摄 HUD -> 菜单 -> 半按快门返回 -> 128 拍稳定）
python3 -B s1-emulator/runner/stock_coldboot_runner.py --case coldboot-check-01
```

### 3. 编译与验证卡引导 / Hook SDK / Safe-Updater 门禁

```bash
# Stage-2 动态 Hook 引擎宿主单元测试（无需密钥）
gcc -O2 -Wall -Wextra -Werror \
    -Is1-tools/stage1-bootloader -Is1-tools/stage2-hook-sdk \
    s1-tools/stage2-hook-sdk/test_s1_hook_host.c -o /tmp/test_s1_hook_host && /tmp/test_s1_hook_host

# 一键编译 Stage-1 + Stage-2 + Safe-Gate v2 + 512 KiB BACKUP.S1P，并跑 12 项攻击拦截自测
export S1_AES5_KEY="<32-hex-chars>"
python3 -B s1-tools/updater-safe-gate/build_safe_updater.py

# 端到端 QEMU 验证（Stage-1 4 场景 / Stage-2 链式 Hook / Safe-Gate + 512 KiB EEPROM 备份）
python3 -B s1-tools/stage1-bootloader/verify_stage1_qemu.py --skip-build
python3 -B s1-tools/stage2-hook-sdk/verify_stage2_qemu.py
python3 -B s1-tools/updater-safe-gate/verify_safe_updater_qemu.py
```

---

## 致谢（Acknowledgments）

本项目的逆向研究、硬件仿真与卡启动工具架构受益于以下优秀开源与社区项目，谨此致谢：

- **[QEMU](https://www.qemu.org/)** — 强大的开源处理器与全系统仿真底座（本项目基于 QEMU 9.2.4）。
- **[LumiMod/s5-emulator](https://github.com/LumiMod/s5-emulator)** — 同代 Panasonic Lumix S5（MN2WS03101 / pvc03v）QEMU 机器模型与硬件外设研究的先驱工作。
- **[LumiMod/Luminol](https://github.com/LumiMod/Luminol)** — Lumix 卡加载自定义固件与插件架构的重要设计启发。
- **[wynnmod/s5m2-emulator](https://github.com/wynnmod/s5m2-emulator)** — Lumix S5M2 仿真器与底层硬件建模参考。
- **[LumiMod/lumix-s5-v29-firmware](https://github.com/LumiMod/lumix-s5-v29-firmware)**、[LumiMod/Lumix_Tool](https://github.com/LumiMod/Lumix_Tool)、[LumiMod/s5-autofocus-research](https://github.com/LumiMod/s5-autofocus-research)、[LumiMod/s5-update-bypass](https://github.com/LumiMod/s5-update-bypass) — Lumix 固件容器结构、协议与安全机制研究参考。
- **[CraneBW/lumix-s1-mod](https://github.com/CraneBW/lumix-s1-mod)** — DC-S1 固件修改社区参考项目。

---

## 许可证（License）

本仓库采用 **GNU General Public License v2.0 or later（GPL-2.0-or-later）** 许可协议（与 QEMU 及 `s1-emulator/` 派生设备模型保持完全合规一致），详见根目录 [LICENSE](LICENSE)。
