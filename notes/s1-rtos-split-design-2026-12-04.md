# S1 界面检查点收尾与独立 RTOS 机型设计

用户于 2026-12-04 同意先收尾现有界面成果，再开始 S1 机型拆分。本文将该路线落实为本次开发边界，实施方式由执行者选为当前会话内完成，最后做一次独立代码审阅。

## 目的与边界

S1 原厂 RTOS program 已由原厂 loader 链运行；本次拆分的是 QEMU 板级模型。交付一个明确的 `s1-rtos` 入口及 S1 内存默认配置，保留 `s5-rtos` 默认行为与原有显式 S1 兼容开关，为后续 NAND 常驻 Stage-1 + SD 核心/插件提供稳定验证底座。本次不实现插件、真实 DSP/GPU、传感器像素或实机刷写。

## 已有基线

- 开发基线：main 的 9a3b0e9；原工作区的未提交修改不带入本分支。
- 新现场：`live-apu-native-swap-20261204-01` 第 027 请求完成，scene 从 2 到 0x1001，swaps=6；图片为 `rendered/frame-0005.png`。未独立确认图片视觉身份，不将其表述为拍摄主界面验收完成。
- S1 program SHA256：`1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`；原只读 candidate NAND：`2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905`。
- 现存 build-output-fixture：`f65d550ed5e5b409d85ff6fa45edac98d21e60082995def91b4f99d9adc2be81`。scene22 与 native-swap 的控制器、QEMU、端口和输出互不混用。

## Approaches

1. 继续只在 `s5-rtos` 叠加开关：变更少，但内存身份和运行配置继续不清晰，不采用。
2. 完整复制 S5 SoC 实现：短期易改，长期产生两份设备实现和修复漂移，不采用。
3. **采用：独立 S1 QOM machine + 共享既有后端**。单独的 `s1-rtos.c` 注册 S1 机型，公共后端通过小型 profile 头文件选择已证实的 S1 内存行为；外设夹具继续显式启用。用户同意的“共享通用设备、拆分 S1 配置”按此实现。

## 机型契约

- `s1-rtos` 继承共同设备、4 核 Cortex-A7 和当前实验 RAM 容量；名称/描述明确为 partial research machine，容量不代表实机容量。
- `s1-rtos` 默认使 0x80000000 高区与低区使用独立 backing；默认映射原 DTB 的 0x1f0000000/128 MiB 高内存。无需 `S1_SPLIT_HIGH_RAM`、`S1_LINUX_HIGHMEM` 环境变量。
- `s5-rtos` 默认仍低高别名；原两个环境变量为 1 时保留已有兼容行为。
- 不因选择 S1 机型自动开启 PHY/APU、APU runtime/output、UART14、frame/display fixtures 或改变外部电平。已有 CPU 研究补丁的适用范围本次不扩大。
- `ram-layout-json` 报告应与实际 backing 相符，明确 high view 是否别名、是否有 Linux highmem，并继续声明物理容量未验证。
- 当前启动脚本不直接改写；提供新的显式二进制、显式机型、独占输出目录验证入口。任何默认启动入口迁移均以重复启动/对照通过为前置。

## 收尾与验收

1. 只读封存 027 证据、所有依赖和夹具配置的 hash 清单；原现场不执行新命令，不连接其调试端口。
2. 在独立 VM 重放原 loader1 与已知设置流程。命令 026 的部分执行和失败必须追溯后处理，不用伪造完成文件跳过未知状态。图片视觉核验暂因服务限流保留未验证项。
3. 测试先证明旧二进制缺少 S1 机型，再证明新机型默认 RAM 隔离、128 MiB 高内存、S5 别名兼容、夹具默认关闭、属性/IRQ/输入兼容。使用真实 ARM store 与实际 QMP 结果，不以源码字符串代替行为。
4. 新源码与构建均隔离；重新应用补丁应幂等且缺锚点失败。用独立 PID/端口私有 VM 检验 NAND、boot 和原厂 program 身份。
5. 新旧现场 identities 与存活状态在结束时复核。全分支审阅后提交；本次不自动合并原 main 或覆盖共享安装。

## 执行约束

所有临时内容留在当前项目 `_scratch`；长期源码和说明才进入 Git。隔离 worktree 位于原项目 `_scratch/worktrees/s1-rtos-split`，因为原工作区保留未提交工作和运行现场；不能使用会在项目外建临时目录的默认工具路径。计划与说明沿用现有 `notes` 目录。禁止运行按机型名称全局 pkill 的旧回归入口。构建不得覆盖 `/root/s1/qemu-src/build*` 或 `/root/s1/qemu-install`。未经验收的接口不切换默认入口；NAND 常驻底座与 SD 插件在本阶段之后。
