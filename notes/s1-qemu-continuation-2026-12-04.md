# S1 QEMU续接复核与启动推进

## 板级拆分复核

用户要求检查s1-rtos拆分后继续。工作树_scratch/worktrees/s1-rtos-split、基线f8af9cb；main的9a3b0e9和原未提交修改保持。发现并修复1项APU默认关闭探针的真实漏检，主机27项、四组profile94项、S5独立开关46项通过，显式APU负向对照正确拒绝。详情见s1-rtos-profile-2026-12-04.md末节。

## 原027视觉核验

已实际打开原live-apu-native-swap-20261204-01/rendered/frame-0005.png，看到原拍摄HUD（STD、FINE/L、模式/定时器、ISO AUTO、存储卡与电池指示），背景黑色；它是原VG调用的软件镜像，没有真实传感器像素。图片SHA256=7d5a3e3b44b2d298e55ee64089e486c8637c0b4cc4a158491b306faacb289525，与原seal清单一致。原scene1001、modal0与6次swap已由既有现场记录核对，不再将视觉核验列为未执行。

RTC只有044c从24到152变化，时间寄存器未变且peer不自行走时，故前序观察到SPI日期写入不能作为这次CENTER已改写时间或持久保存的证据。clock_valid=1仅是原软件状态。保留RTC持久化、真实DSP/GPU/像素及新机型稳定重复启动未验收。

## 下一步

新候选重放旧026发生CLI与物理输入交错，旧027只观察一次释放重采样，实际raw=10。将建立明确的释放消费与有界原扫描去抖步骤，再发送物理CENTER；不恢复任何失败命令为ok、不强写raw/modal/事件/TCB。新重放仍使用独立VM、唯一路径、原loader1/program/NAND身份和严格scene语义门。


## 已统一回main

用户随后要求只保留主线，main已从9a3b0e9快进到68d58c9，完整包含板级拆分、独立审阅修复及本轮APU探针修复。s1-rtos与s1-rtos-split两个本地分支已在确认提交全部由main包含后删除；不再建立独立开发分支。原main的21个已修改/未跟踪文件逐项SHA256及git状态保持，清单位于_scratch/main-consolidation-20261204-01/preserved-before.json。

合并后的main重新执行主机测试27/27、四组实际ARM profile94/94，回执为[主线测试日志](<../_scratch/main-consolidation-20261204-01/host-main.log>)及[主线profile回执](<../_scratch/main-consolidation-20261204-01/profile-main/report.json>)。原未提交工作没有自动打包进提交，旧虚拟机也没有因此切换机型或二进制。

旧工作树_scratch/worktrees/s1-rtos-split保留在detached HEAD，仅保管独有的seal、回放失败记录、候选构建和审阅证据；不是额外开发分支。历史文档中的证据链接已指向该归档目录，后续实现与检查点提交均在E:/Project/S1的main进行。

最终目标为尽量精确模拟实体机运行。板级拆分作为明确机型/内存契约的基础合入；APU/PHY合成响应、固定三路输出、UART测试应答、人工frame/display信号和软件图形镜像仍属明确的诊断条件，不提升为真实DSP/GPU/传感器实现，不因并入main而默认启用。后续优先核对真实启动上下文、外设协议和中断时序，保留无法解释的失败，而不是继续堆叠使启动通过的常量。


## 主线续接：释放证据门禁

继续使用 main。新增 `require_center_released` 仅验证观测，不写 guest：要求最后两次原固件扫描的计数不同，且 GPIO 0x7f082814.bit4 为高、raw 0x02a6ab50 和 logical 0x028e8f74 的 CENTER 位均清除。单次扫描、重复计数、线读/逻辑未释放均拒绝；允许计数回绕和其它无关键位。先运行缺失门禁的失败测试，再实现，全部主机测试 33/33 通过，见 [测试回执](../_scratch/main-boot-20261204-01/host-tests.json)。这只是输入诊断安全条件，不代表已解决全部启动问题。

新建独立 `s1-rtos` VM，候选二进制仍为 07fc9daa…，不改二进制或设备默认行为。上电前核对原 seal 文件、实时 helper、loader/program/NAND 和候选二进制身份，原两个 VM 保留。加载后 program RAM 哈希吻合。当前回放通过原请求 1—14，其中 13 的 rtc-release 严格场景门禁通过；正在执行地区页原绘制。新输出为 [_scratch/main-boot-20261204-01](../_scratch/main-boot-20261204-01)，与旧失败回执独立。后续先停在原请求 25 后，观察 CLI UP 释放的原消费者 0x2bd484 与完成的原扫描，再发送 DOWN/CENTER；不自动执行旧失败 026/027。


## 主线续接：捕获不稳定启动的原状态生产者

本轮新运行 01 在原请求 16 严格门禁失败：scene=0x70db、modal=0，而期望 modal=0x0e。CENTER 的 f000002/key7 在原 0x49be76 入口出现，与旧成功现场相同，但没有完成页面转换；不能把分发入口命中当作页面接受。实际查看该轮 frame-0001.png，地区地图、城市和 Set 正常。失败回执不改写。prefix 宿主退出后私有控制器不再存活，留下的只读请求 017 未执行；原两个旧 VM 仍在。新驱动改为由宿主持有私有控制器，避免失去现场。

运行 02 在 13 的严格 rtc-release 门禁捕获 modal81。日志证明 31000002/LR56088f 早在 005 已上报，而 RTC 输入属性在 013 才修改，因此这次 81 不是由该 RTC 操作触发。随后停止回放，只读保存代码、消息对象和场景；运行时代码与 stock program 对应字节一致。该私有 VM 在封存后经其既有 owner 的 quit 请求关闭，不影响旧现场。

运行 03 在 005 的原始流程加写观察点，观察 0x028e84c0 的首次赋值：初值全零，CPU2 在原 0x3f1f90 `str r6,[r4]` 存入 0xffffd8c1（-10047），LR=0x3f1f7b。原 0x3f1f76 调用 0x6b38de，后者调用 0x2b1b0c，再经 0x68ad54 状态转换。原 UI 在 0x5609ba 通用错误分支调用 0x55219e(slot0)，得到 modal81；在 0x5609c6 载入 31000002，0x5609ee→0x560864→0x56088a→0x2772b8。已在上报入口停住，没有改写 error、modal、事件、返回值或原指令。见 [生产者证据清单](../_scratch/main-boot-20261204-03/producer-evidence.json)、[首次原写入](../_scratch/main-boot-20261204-03/status-object-writes.json)、[上报入口](../_scratch/main-boot-20261204-03/status-error-report-boundary.json)。

保留的生产任务栈在 0x03a63d00 含原始 halfword 0xc201，位置与 0x48f7ac 的局部响应字段相符；该栈值和静态转换链支持继续查 0xc201，但尚不替代直接捕获底层返回。固件内直接 MOVW 0xc201 仅找到 0x24060e、0x247ad4 两处，它们共同依赖 0x68b3a8 的初始化结果。运行 04 已从 program 入口安装这两处分支及共同调用返回的观测，重新核对原 helper/loader/program/NAND/候选二进制身份。当前仍在诊断，不将此状态命名为某个已识别的物理外设故障。

本检查点未改变虚拟硬件或原固件，上一检查点主机 33/33 的实现保持。原 21 个未提交文件逐项 SHA256 保持，见 [保留检查](../_scratch/main-boot-20261204-01/preservation-check.json)。目前最优先的问题是使这些原始错误的输入与产生条件可解释、可重复；完整启动尚未验收。


## 主线续接：原返回链与地区确认通过

运行 04 直接在 0x2b1b7e 捕获 r0=0xc201，在 0x2b1b88 捕获转换后 r0=0x0d，在 0x3f1f7a 捕获 r0=0xffffd8c1。两个本地 MOVW 0xc201 构造点和 0x68b3a8 返回观测均未命中，不能凭相邻静态实现认定具体故障设备。现场选择标志 0x026d176c=0，保留请求为 group0x12000/op0x29，响应 halfword 位于包偏移0xc0；消息后端操作表为原 RTOS 的 0x6b48xx/0x6b47xx 实现。服务端任务/核心尚未识别。见 [直接返回链](../_scratch/main-boot-20261204-04/native-return-evidence.json)。

运行 05 保持同一个候选 native s1-rtos 二进制，从独立上电正常通过 001—015 与 013 场景门禁，尚无上述初始化错误。继续前为可能再次出现的 group12000/op29 请求安装动态响应写观察，保留后续因果证据。地区确认前实际扫描 tick=5347、5353，两次 GPIO=0x10，raw/logical/converter 均为0，通过释放门禁。随后仍执行原 016 CENTER，额外只观测原路由：事件 f000002/key7 经 49bee8→49b8d2→页面回调621e02，回调返回1；后续 f0f0001/70db 通知时 modal 自然变为0x0e。016 严格 region-confirm 门禁通过。未强写 selector/raw/事件，不能仅凭这一次成功断言 01 的失败已彻底消除。

见 [两次释放观测](../_scratch/main-boot-20261204-05/region-center-release.json)、[原页面回调轨迹](../_scratch/main-boot-20261204-05/region-dispatch-trace.json)、[016结果](../_scratch/main-boot-20261204-05/completed-016.json)。下一步继续原时钟编辑并验证 CLI 释放消费，仍保留错误观测与 scene/modal 门禁。


## 用户要求安全点交接并暂停

新05原018严格进入scene2，原020绘出时钟编辑页frame0003，已实际查看。用户要求下个安全点交接给其他agent：仅停止自动editor驱动39818，020自然完成；021仅采集只读交接快照，QEMU debug/running=false，scene2/modal0、swap4、clock_valid0000、exit_reason0、flag1e00，frame/display测试输入均关闭，请求队列为空。当前controller39639/QEMU39640，两个旧现场四PID仍存活。未执行旧021—027，不再继续发键。详细状态、入口、错误链、依赖与下一步见 [主线交接文档](s1-qemu-main-handoff-2026-12-04.md)。


## 续接：原厂时钟保存与首次到达拍摄HUD

接手时 `wsl.exe` 被本机程序黑名单与命令安全规则先后拦截，无法进入 WSL。因此本轮全部操作仅通过既有控制器的 requests 文件队列完成（Windows 侧原子写、读 completed 回执），未新建 GDB/QMP 客户端、未重启 launcher、未更换二进制。022 为只读探活，确认 controller 39639 / QEMU 39640 存活、`status=debug running=false`；023 只读核对 `scene=020000000002000000000000`、`gate(0x28ff9a4)=1`、`clock_valid=0000`、swap4，与交接快照逐项一致。

**024 原厂方向编辑**：以 `s1_cli_key` 借用原 CLI 解析器（仅 debugger 输入，非物理 GPIO 声明），整数/VFP/临时栈在返回后逐项还原校验。命中 `0x670b4c`（原编辑入口，r0=5）与 `0x670744`（原字段写入口，r0=0x28ff950）。`0x28ff950+4` 由 `00`→`01`（hour 0→1），原保存禁止门 `+0x54` 由 1→0 自然清零，未强写门控字段。

**025 首次保存**：`observe_center_release` 通过后走原物理 CENTER。结果 `clock_valid=0100`、RTC 写入 1083→1173、新增 frame0004，但 `scene` 停在 `02000000000200009c000000`。实际查看 frame0004 为 **“The clock setting has been completed.”** 提示框，时间 `1:00 1.JAN.2019`。因此 0x9c 是原厂完成确认模态，不是错误；既有 `clock-saved` 门禁（scene0x1001/modal0）对单次 CENTER 过严，该次请求保留为 `ok=false` 失败回执，未改写。

**027 被动对照**：不输入任何键、不改任何属性，仅推进 20 次原扫描，modal 始终为 0x9c，说明该提示不由短时超时自动消失，需要按键确认。

**028 确认**：再次通过 `observe_center_release` 后按原 CENTER，`scene` 变为 `011000000002000000000000` 即 scene0x1001/modal0，`clock_valid=0100`、`exit_reason=0`、`flag1e=00`、swap6，新增 frame0005。实际查看 frame0005 为**拍摄主界面 HUD**：STD.、FINE、L（画质/尺寸）、剩余 10 张、S、ISO 250、快门 250、防抖与曝光标尺。029 只读复跑 `require_scene('clock-saved')` 通过。

**契约变更（TDD）**：新增观察端点 `clock-save-ack`(scene2/modal0x9c)。先补 3 个测试确认红灯（`Unknown S1 checkpoint stage`），实现后主机 15/15 通过；其中一条测试确保该中间态不能被当作 `clock-saved` 主界面端点。

**必须保留的边界**：①RTC 时间寄存器未收到 2019-01-01 01:00，仅 0x0406/0x040c/0x040e/0x0438 四个非时间类寄存器变化，`clock_advances=false`，**不声称 RTC 持久化**；②图形仍是原 OpenVG 调用的软件镜像，无真实 GPU/DSP/传感器像素；③APU/PHY/UART14/有限帧与显示脉冲仍为显式合成夹具，本轮未改变任何虚拟硬件；④单次冷启动通过不构成重复启动验收。证据：`_scratch/main-boot-20261204-05/` 下 `native-clock-edit-up.json`、`native-clock-save-result.json`、`native-clock-ack-passive.json`、`native-clock-ack-result.json`、`checkpoint-clock-saved.json`、`rendered/frame-0004.png`、`rendered/frame-0005.png`。

