# S1 QEMU 主线交接：2026-12-04

## 接手入口与用户授权

用户要求在下一个安全点交接给其他 agent，本轮已停止推进。最终目标仍是尽量精确模拟实体相机并完整启动；诊断夹具到拍摄 HUD 不等于真实硬件完整仿真。用户要求每个检查点提交本地 commit，完成 commit 后通常继续工作；**本次交接是明确的暂停例外**。不 push。

所有本地开发分支已归并为 `main`，只在 `E:/Project/S1` 的 main 推动主线。不要再创建临时开发分支或新工作树。旧 `_scratch/worktrees/s1-rtos-split` 为 detached 证据归档，包含不可丢失的候选二进制、seal、旧失败回执；不要清理。

先读本文件，然后读 [连续进度记录](s1-qemu-continuation-2026-12-04.md)。最新现场是运行05，不是原20261204-01拍摄HUD现场。

## 当前安全点：新机型时钟编辑页

输出目录：`E:/Project/S1/_scratch/main-boot-20261204-05`，WSL 对应 `/mnt/e/Project/S1/_scratch/main-boot-20261204-05`。独立候选 `-M s1-rtos`，不是旧 S5 现场。

已完成原设置流程001—020。原013/016/018分别通过 rtc-release、region-confirm、clock-editor 的严格 scene/modal 门禁。最新序号 **021 是只读交接快照**，并非旧原请求021；旧原021—027未在此现场执行。

- 控制器 PID **39639**，QEMU PID **39640**。WSL Ubuntu-24.04，root。
- QMP `status=debug / running=false`，四核暂停；核心PC分别 `465950 / 21eb2a / f6b2e0 / c0008590`。
- scene12bytes `020000000002000000000000`，即 scene2/modal0；swap4，clock_valid=`0000`，exit_reason=0，flag1e=`00`。
- 实际查看 `rendered/frame-0003.png`：Clock Set，2019-01-01 00:00:00，小时选中。尚未编辑保存。
- 原始键位全0；逻辑键 held word0=0，最后字段仍含 CENTER 释放信息；GPIO bit4高。继续输入前仍应重新观察两次新扫描，不能把交接快照当作未来释放证据。
- frame-test/display-test 均 `enabled=false`，没有自动帧时钟。
- 自动 `editor_driver.py` PID39818 已单独 SIGTERM，停止新请求；当前命令020在原控制器内自然完成，随后只读021成功。控制器和其持有者 `prefix_driver.py` 保留，不会自动发下一条请求。
- 动态响应观察尚未触发，`response_watches=[]`，native_init事件0、response事件0。原RAM写观察点 `0x028e84c0` 仍开启。

权威回执：[暂停快照](../_scratch/main-boot-20261204-05/handoff-safe-state.json)、[交接文件清单及 S1 环境](../_scratch/main-boot-20261204-05/handoff-manifest.json)、[完成020](../_scratch/main-boot-20261204-05/completed-020.json)、[完成021](../_scratch/main-boot-20261204-05/completed-021.json)、[停止自动驱动记录](../_scratch/main-boot-20261204-05/handoff-driver-stop.json)、[当前画面](../_scratch/main-boot-20261204-05/rendered/frame-0003.png)。

`continuation-editor.json` 最后只记录到019，因为自动驱动是在等待020时停止；不能据此认定020失败。以原控制器 `completed-020.json` 与交接快照为准。

## 如何连接与继续

**只能通过现有控制器的 requests 目录操作该 VM。不要再连第二个 GDB/QMP 客户端。** 下一可用序号是022。不要重新执行 launcher，不要重启 prefix/editor/middle/region 自动驱动，不要复用已有输出目录新建 VM。

在 WSL 用 Python 原子写一个请求，例如：

```python
from pathlib import Path
import json
out = Path('/mnt/e/Project/S1/_scratch/main-boot-20261204-05')
assert not list((out / 'requests').glob('*.json'))
target = out / 'requests/022.json'
temporary = target.with_suffix('.tmp')
temporary.write_text(json.dumps({'code': "# 在此放入明确审核后的代码\n"}))
temporary.rename(target)
# 等 completed-022.json，必须 ok=true；失败先分析，禁止改写回执继续。
```

命令在原 Python namespace 中执行。可用：`emu, peer, runner, mirror, cores, word, run_until, next_swap, advance_original, observe_center_release, native_center_then_lcd, native_center_with_frame, native_source_and_lcd_cycle`。**尚无** `native_cli_direction / observe_cli_release`。

`run_until` 已有多层原生错误/初始化/响应观测；不要简单覆盖丢掉这些钩子。原 `status_traced_run_until` 会在0x2772b8原错误上报入口暂停并抛异常，避免带错继续。`response_run_until` 在0x48ec62识别 group12000/op29/f11e 请求后，动态观察实际包+0xc0；若原写入C201则保留写入者并抛异常。此动态响应分支在健康运行05尚未触发，不能称已充分验证。

要关闭私有 VM，通过其 owner 请求 `{'op':'quit'}`；这会结束对应 prefix 持有者。交接时不要关闭当前05或原两个旧现场。

### 建议下一步：完成时钟保存输入交接

不用重放旧021—024的探索性 CENTER。当前已在日期编辑页；下一位可先核对 scene、时间字段、`word(0x28ff9a4)`。原保存禁止门通常为1，必须用原方向编辑自然变0。

旧成功现场 `_scratch/qemu-rtos/nand/live-apu-native-swap-20261204-01/command-025.json` 定义 `reach_ui_callsite / native_cli_direction`，并以原 CLI 调用 KEY_UP。可以审核后在**新022或之后的明确请求**执行它，保留新的序号与代码身份，不伪称重放全部旧025。它会验证原UI任务上下文、原键表与CLI入口，借用原CLI后完整核对整数/VFP/栈恢复。这个输入是明确的 debugger CLI 输入，不是物理 UP 实现。

接着必须补齐以下观测，不能直接套旧失败026/027：

1. 确认 UP release 已被原 UI 消费，而不仅是原CLI入队成功。原 `0x2bd47e` 载入 UI packet+0x0c 调用 `0x404566`，`0x2bd484` 为返回后边界；入口8字节 `e06847f171f803e1`。在该边界记录R4所指原消息、payload，再核对 UP公共键索引3与原CLI动作0（OPEN）。消息头具体布局应以实际捕获验证，不盲信未执行的旧诊断假设。
2. 原CLI公共动作0对应内部OPEN=2，公共1对应内部TRIGGER=0；表在0xc3ae94。不要把内部动作2误当成队列载荷必须为2。
3. 如用 KEY_DOWN 恢复小时0，同样检查原编辑分支、保存门0、上下文恢复和 DOWN公共索引4的release消费。不要在release仍排队时切物理CENTER。
4. 每次物理 CENTER 前调用已存在 `observe_center_release(label)`，它观察原 sampler 2e35e4→converter2e1b1a→后续sampler，要求两次新tick及GPIO/raw/logical均释放。它不会自行改变 GPIO 属性；属性此前已由原helper finally置true。观察最多16对扫描，若超界则保留失败，不写raw/逻辑位。
5. 编辑引起的绘制可能需有限原 source/LCD cycle 才能让UI继续处理队列；可通过既有helper推进，同时必须持续观测CLI release消费，避免错过该边界。单次无新frame不是死锁证据。不要仅加固定sleep或放宽门禁。
6. 再用原 `native_center_with_frame` 保存；严格要求 `require_scene('clock-saved', snapshot)` 即 scene1001/modal0，clock_valid0100、exit_reason0、flag1e0、新帧以及实际拍摄HUD视觉核验。保留原RTC前后寄存器差异，不能把clock_valid1当持久化成功。

旧运行中的026/027失败回执必须保留，不可改为ok，不可跳过失败自动继续。旧运行05中的只读021也不要冒充原设置021。

## 本轮已验证的进展

提交序列（都在 main，本文件最终交接提交在其后）：

| commit | 内容 |
|---|---|
| 2669d44 | 只读 CENTER 释放证据门禁；6个新增测试，主机总33/33 |
| de99a91 | 不稳定启动的原状态生产者与失败证据 |
| 8b7c000 | native S1 地区确认通过、实际释放扫描与原页面回调轨迹 |

本轮没有改虚拟硬件 C 实现或 firmware，没有重建或覆盖任何 QEMU 二进制。`require_center_released` 在 [s1_checkpoint_contract.py](../_scratch/qemu_harness/s1_checkpoint_contract.py)，测试在同目录 `test_s1_checkpoint_contract.py`。先见缺失门禁测试失败，后实现，完整主机33/33；[测试回执](../_scratch/main-boot-20261204-01/host-tests.json)、[日志](../_scratch/main-boot-20261204-01/host-tests.log)。

运行05的地区确认前 tick5347、5353 两次 GPIO10/raw0/logical0/converter0。原事件 f000002/key7 实际走49bee8→49b8d2→页面回调621e02，回调返回1，随后通知 f0f0001/70db 时modal自然变0e；原016门禁通过。原018随后进scene2，原020绘制时钟编辑页成功。一次通过还不足以证明所有冷启动竞态已修复。

## 未解决问题：启动初始化错误链

运行02、03、04复现过原错误31000002/modal81。02日志表明005已上报，RTC输入到013才修改，所以不能把这次错误归因于013的RTC动作。

03用真实写观察点捕获：0x028e84c0初值全零，CPU2在原0x3f1f90 `str r6,[r4]` 首次存入0xffffd8c1（-10047），LR3f1f7b；3f1f76调用6b38de。UI经5609ba通用分支→55219e(slot0)得到modal81→5609c6载入31000002→5609ee/560864→56088a/2772b8。原现场代码字节与stock相同。03在原上报入口前停住，没有清错误。

04直接捕获 `2b1b7e:r0=c201 → 2b1b88:r0=0d → 3f1f7a:r0=ffffd8c1`。backend标志026d176c=0，请求group12000/op29，响应halfword包+c0=C201。固件内两个直接MOVW C201地址24060e、247ad4及共同68b3a8观测均未命中，不能仅凭静态邻近代码认定具体物理外设。原消息后端操作表已保存，但服务端任务/核尚未定位。

健康05到交接点上述请求没有出现，因此为以后可能出现的请求安装动态响应写观察点。下一位若捕获C201写入，应先检查写入CPU/PC、是否为copy-back、原消息生产者与服务初始化；不要将其强行转换成功或只清modal81。

证据：[03生产者封存](../_scratch/main-boot-20261204-03/producer-evidence.json)、[04直接返回封存](../_scratch/main-boot-20261204-04/native-return-evidence.json)、[04实际消息操作表](../_scratch/main-boot-20261204-04/native-message-operations.json)、[05新增响应钩子源码](../_scratch/main-boot-20261204-05/install_response_trace.py)。

其他本轮输出01—04均为独立诊断历史：01地区确认失败，控制器随prefix退出后不在，017只读请求未执行；02在13失败，后经owner quit关闭；03原状态写观察成功，后经owner quit关闭；**04仍暂停在原错误上报入口**，controller PID39511，单独保留作错误调查，不是健康续接现场。

## 必须保留的原现场与身份

两个旧 VM 原有的四个进程，交接前均已检查存活：

| 现场 | 控制器/QEMU PID | 用途 |
|---|---|---|
| live-phy-apu-gui-20261203-22 | 2241 / 2242 | 旧错误现场；不操作、不接新客户端 |
| live-apu-native-swap-20261204-01 | 21310 / 21311 | 原027拍摄HUD成功现场；不发新请求 |

新05候选二进制在归档工作树 `_scratch/worktrees/s1-rtos-split/_scratch/s1-rtos-split/artifacts/qemu-system-arm`，SHA256 `07fc9daa8ebaf37e76255b112a0c1dc13cc787982b4f271fd1710e31b920250a`。当前VM实际exe已再核对一致。

| 输入 | SHA256 |
|---|---|
| `_scratch/s1_plain/00_loader1.bin` | `4913f493636ed435d185ca3e5bea7a49eec28195606c99845d38ec68d91ccc5b` |
| `_scratch/s1_plain/03_program.bin` | `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06` |
| `_scratch/qemu-rtos/nand/analysis-phy-full53-image-20261203-01/candidate.bin` | `2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905` |

NAND摘要以实际原始seal/运行input-identities和校验脚本为权威；接手应重新逐字核对，禁止凭简称或文件名换镜像。加载后的program RAM完整哈希已核对。新05继续读取归档 `seal/files` 的旧命令及实时root helper，每条自动命令前核对原helper身份；新追加观测代码另有执行摘要，不改原seal。

原成功旧拍摄HUD仅是原VG软件镜像，图像frame0005 SHA256 `7d5a3e3b44b2d298e55ee64089e486c8637c0b4cc4a158491b306faacb289525`。没有真实传感器像素、GPU/DSP执行。旧RTC保存只见044c:24→152，时间寄存器未变、peer.clock_advances=false；不声称时间已持久保存。

## 工作区与操作约束

原未提交文件21项内容必须保留；原清单 `_scratch/main-consolidation-20261204-01/preserved-before.json`，读取用utf-8-sig。主要为 record_boot_model.py、static-loader2-next-phy-findings.md、notes/s1-qemu-firmware.md、交接文档-2.md，以及用户未跟踪的交接/GUI工具文件。不要 `git add -A`、reset、清理ignored目录或把它们打包进本轮提交。

所有 `_scratch/main-boot-20261204-*`、旧现场、seal和归档候选是本机保留的ignored证据；Git commit不会把它们带到另一台机器。交接agent应在同工作区使用它们；若迁移机器需额外搬运相关依赖。

RSP禁止发送 `?`，此QEMU会清除当前CPU的break/watchpoint。`Hg`只选寄存器线程，单步必须显式 `vCont;s:{cpu+1}`；现有 StopRunner/emu.step 已按此处理，别换回默认step。不要全局pkill，不运行会杀全局QEMU的旧verify脚本，不覆盖 `/root/s1/qemu-src/build*` 或安装目录二进制。

PHY/APU bootstrap/runtime/output、UART固定应答、host source/LCD脉冲仍为显式诊断夹具，默认关闭；不要为boot绿灯堆常量或称真实DSP/GPU/传感器已实现。native S1默认独立高RAM与Linux高mem是板级契约，physical capacity仍未验证。完整启动、重复冷启动、RTC持久化、真实图形/传感器及未知初始化响应均未验收。

本轮到此暂停。继续者先核对暂停快照和请求队列为空，再在新的明确命令中推进，检查点验证后在main提交，用户之后会把结果交回本agent复核。
