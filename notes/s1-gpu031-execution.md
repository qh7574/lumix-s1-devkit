# GPU-031 独立 MENU ADC 与首次拒绝采样诊断

状态：EXPLORATORY；真实 HUD、MENU 往返、返回后 128 个不同原始扫描 tick 与第二独立盘均未验收。

## 构建边界

GPU-031 从冻结 GPU-030 派生，只替换 board：新增独立外部 12-bit `s1-menu-adc0-sample`，默认 4095。setter 仅写该外部字段，不直接写 Guest ADC result、状态、队列或 IRQ。Guest 自然启动 bank0 conversion、且 channel5 mask 有效时才采样；ADC2、CENTER 与 shared idle 输入保持独立。GPU、parser、pair 和自然发布/ACK 路径继承冻结 GPU-030。

实际构建一次成功，随后独立逐文件核对 200 sources、184 frozen copies、13 production inputs、1036 reused link inputs。4 条命令为 3 compile + link，14 处参数变化；另有父/子两条 readelf。记录并核验 TMPDIR、PATH、LANG、LC_ALL 四项环境值。独立对真实二进制核对 669 个命名动态符号（63 definitions + 606 imports），父子全部属性相同，插件和导出清单不变。产物冻结，不覆盖或重建。

| 输入或产物 | SHA256 |
| --- | --- |
| `tools/s1_explore/s5_menu_adc.c` | `3a11c0a79122aaac8aae8a813bee0d804f08f0d71d4c7f0ba0303d9cc59a96c0` |
| `tools/s1_explore/build_gpu031.py` | `bda542a01355931afa471d1827348fac4176a543f570ad74cc5c8ba065f3da8c` |
| `_scratch/s1-explore/device-build-001/gpu-031/qemu-system-arm` | `c85ab7f0bdc2465c26f9bcfd417422e9fb9b6adee60a933e644fbc647abe6e15` |
| `_scratch/s1-explore/device-build-001/gpu-031/build.json` | `b04923e7ed1ebe94341d6d58fdfb7c43e6a5b333d52aaf1a2f583b610e590ff1` |
| `tools/s1_explore/gpu031_probe.py` | `dd10695b6e5469e528ec503d565c1687de9f344cfe7a7a546bd3d98d7673db8a` |
| `tools/s1_explore/gpu031_flow.py` | `70a22178a6bdf866ba637fffcd708a25f7baf6626b52bf2fcdb48c5c16442619` |
| `tools/s1_explore/test_gpu031_flow.py` | `d9e99f93777e570437f7f54e4e457746458b4add5fa57e16901bc83249535302` |

构建日志：`_scratch/s1-explore/gpu031-build.log`。运行入口 `gpu031_probe.py` 原生只读与隔离 wrapper `--check-inputs` 均通过，1236 pins；9项 runner 负例拒绝。flow mock 和无写入/子进程 tripwire 通过。`test_gpu031_flow.py` 为9 tests PASS。

## 宿主验证及诊断范围

`test_menu_adc.py` 提取实际 board 的 10 个函数、完整 machine state 与相关声明，用宿主 C fixture 对照冻结 GPU030 conversion。4 项测试通过；conversion 4608 cases / 74114 checks，accessors 20495 checks，independence 77 checks。所有 4096 个合法 sample 可往返；越界值及 visitor 失败不改 machine state；所有 fixture IRQ 调用数为零，UBSan 无报告。此测试不替代 QOM runtime、Guest 行为或可见菜单验证。

GPU031 flow 只补首次 prompt 拒绝证据：缓存原 `ui_state()` 同一次返回；仅对原 route/readiness 两个精确异常记录该 sample、event、gate、dispatched 与 edges，再原样抛出。没有第二次采样、重试、额外执行、输入边沿或就绪门放宽。9项宿主 mock 验证通过。原地区/日期与 passive menu-origin 路径保留；本 flow 没有发 MENU 输入。

explore-110 / 111 / 112 永久封存，不恢复或重跑；不读取 110 / 111 故障后帧。新实际差异立即停止，不能用宿主审计通过替代 Guest 验收。

## explore-113：GPU-031 首次 CENTER 尝试停止

- 新盘经绝对路径 wrapper 准入后启动，固定 512 events / 600s。GPU-031 原 route、readiness、64 tick cadence、48 event reserve 和 parent CENTER 路径未修改。case 永久封存，不恢复/重跑。
- 最近四个自然 ready scan 为 event 81/83/85/87，tick 842/899/957/1000；窗口本身通过既有64 tick条件。首次采样在 event88、CPU0、PC `0x2e35e6` 仍为 route1/handler `0x58b7d7`/selector `0x1001`/modal `0x23f`，LCD4、key mask0、pending0、GPIO16、raw/logical0。RTC sampled byte16=1、status `1227882551` 与 cached `1227882547` 有差异。
- 原 `_released_samples()` 的 bounded resampler 随后在 event89 自然停于 CPU2 submit PC `0x3d2f4e`，natural identity 已验证；这发生在首个release pair完成前。调用方 graphics-stop guard 在 `frames/ui_graphics/step` 前停止，故该submit未capture/step，CENTER edges 仍空，无低边沿、无GPU fault，也没有 MENU 输入。trace有 batch20 full-window publish，SHA `074cb3192f1054437f3a0dfa3f2fd2653bda16ba3ea52ee4fc1e19e4e57b3fa8`；它只是 RAM 发布证据，不是显示/HUD证据。
- observation 1199937B SHA256 `3b3d76137bbd1687297fb07cde790596593fd7934c45204c54f9a90b9fee291c`；native-manifest 704931B SHA256 `4718a304d0c8983ba62dd45d4d2c1b08ad392a89b17ea9bf7d3826c8c9ed48d6`；trace 1411355B SHA256 `d8404b8d8c01d50f60e8b83854d1356852dd2a01b1d88109fcee6d3c42adb5c4`。owned QEMU PID466334 已退出，returncode=-9 是探针收尾。本次首差异说明预按等待期间可插入自然 graphics stop；后继修复须通过原 ScanStops 完整处理自然图形路径，并继续严格执行原 release/readiness 门。没有据此猜测 RTC 差异来源。
