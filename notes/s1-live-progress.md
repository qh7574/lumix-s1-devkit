# Agent B · S1 实时界面进展

## 2026-12-18 live-029/030：独立盘地图选区与本地窗口交付

同一完成的 build-016，未改设备/未构建。live-029首帧15.791s，实际GTK窗口显示
Berlin/Paris/Rome/Madrid地图；一次RIGHT500ms被漏采，脉冲前后MMIO read_count均461、
trace没有raw2/index变化。原样保存负结果，不把不同SHA当方向成功；暂停/继续、截图、
正常退出QEMU0已通过。GUI回归取证过程中发现WSLg的gdk窗口抓屏返回全黑；黑图保留在
`_scratch/s1-live/window-1797602521865864660.png`，不计画面通过。
后改为已有GTK widget tree的Cairo渲染，命名`widget-render`并明确不是屏幕实拍或Guest帧。
补X11合成release/press的80ms去重复边界；不改全局或上游设置。

live-030使用新独立盘，唯一UI变化是默认方向有限脉冲改1200ms（可选500ms），
CENTER仍3000ms。`ui-regression.json`记录map_selection_and_lifecycle_observed。
新鲜released filter门tick417、index1后发RIGHT；tick428原厂scan raw2，tick429
raw/logical2、index2；释放后tick442 raw/logical0、index2，均busy/mask为0。
首变化guest-000051.png已目视蓝色地图选区，10761个高亮mask像素不同；后续完整文字
显示Athens/Cairo、GMT+2（与028Helsinki/Cairo字符串不同，不冒称城市完全复现）。
时序是RIGHT读回→原厂index632.07ms→导出844.02ms→接收862.06ms→GTK提交943.84ms；
请求→接收874.96ms。以上不是compositor实际呈现或物理LCD延迟。

live-030重点文件均在 `_scratch/s1-live/cases/live-030/`：
- `screenshot-1797602917917437042.png`：初始时区提示；
- `screenshot-1797602921365327927.png` / `guest-000033.png`：RIGHT前地图；
- `guest-000051.png`：首张对应选区变化；
- `screenshot-1797602927944085314.png`：Athens/Cairo、GMT+2完成态；
- `widget-render-1797602928144906441.png`：running控件树；
- `widget-render-1797602929772259368.png`：paused/RETAINED、方向禁用；
- `widget-render-1797602930477576088.png`：resume running、方向恢复；
- `ui-regression.json` / `events.jsonl` / `input-trace.jsonl` / `manifest.json` / `exit.json`。

首帧15.257s，21张changed帧，整体1.475FPS，低于2–5FPS期望；包括静止与暂停，
不能宣称纯动态FPS。暂停query-status paused、settle后帧号稳定，继续running，截图成功，
无fault，QEMU0/error=null、窗口关闭并释放vm.lock。旧B七个未提交文件SHA仍需交付前重核。
这是028后另一独立盘的可见选区复现，并不证明完整原厂启动、全部方向或LCD归属。

交付命令：`python3 -B -m tools.s1_live.desktop`。源码初版提交76b5a39；
本安全点仅提交自己UI修正、测试与说明。宿主回归目标51项，不代替上述guest证据。
保留A全部改动；CURRENT.md仍交A。正式PASS=0。

## 2026-12-18 新界面 B 接手：live-028 复核与本地窗口

最新用户指令优先：B 优先 VM，A 并行日期。只在 B 独占目录工作；旧 B 未提交
`build_display.py`、lease/structure 文件、`probe_sequence.py` 和测试原样保留，
初始 SHA 清单在 `_scratch/s1-coordination/pi-dual/b/ui-handoff-preserved.json`。
接手 HEAD=e7fe3f2；CURRENT.md 与 A 文件未改。

已目视 live-028 三张原图：`screenshot-1797601288285020382.png` 为时区提示；
`...1291555436476.png` 为 Berlin/Paris/Rome/Madrid 地图；
`...1297121400652.png` 为 Helsinki/Cairo、GMT+2。实际 pulse 是 CENTER3000ms、
等待新鲜 released map filter 门、RIGHT500ms（不是旧笔记所写160ms）。
原厂 scan index1→2、raw/logical最终回零，无fault，QEMU=0。
只读审计结果写在 `_scratch/s1-live/live-028-ui-audit.json`，不改旧case；
首张地图蓝色选区变化是 guest-000035.png（已目视，不仅是SHA不同），
RIGHT读回→原厂index变化104.22ms→导出271.82ms→接收298.49ms，
请求→接收301.32ms；原截图是5秒后完整文字态，不把它的保存时间当首帧延迟。

新增 `python3 -B -m tools.s1_live.desktop`：直接 WSLg GTK3 窗口，使用已安装
共享库的窄 ctypes ABI，无浏览器/Tk/pip/sudo；当前 GTK窗口开关 smoke 通过。
固定核验完成的build-016 QEMU=9a056827…、plugin=c770e778…、receipt=fa1c1d52…，
不改设备、不重新构建。输入仍调用既有LiveSession唯一owner；新增UI包装先写want-vm，
内部非阻塞锁取得或放弃立即清意向。忙则退出申请，不旁接A。
截图、生命周期、失焦释放、禁重复/忙时不排队均保留；默认CENTER3s、方向500ms。
新增图像选区候选审计与通过真实窗口action路径的有界新盘回归脚本。

第一次GUI回归申请遇A的explore-167占锁；如约让出，没有创建case、没有连接/控制A、
没有发送输入，意向已清。继续离线完善测试，稍后重新申请新窗口，不重跑旧case。
当前50项UI/session/server宿主测试通过；不以此替代新盘真实复现。
后续目标：同build-016独立盘地图可见变化、原厂扫描释放、实际窗口截图及暂停/继续/退出。
LCD ownership unknown，formal_pass=false；不涉及被上游阻止的请求或设置。

---

以下为旧 B 历史记录；状态以本页最新段落和实际 case 为准。

本次安全点交付 Ubuntu/WSL 后端与浏览器控制界面，属于开发探索。
长期交互目标仍待闭环：原厂 CENTER 消费、进入地图、方向改变选区，以及
第二独立盘复验均未完成。`formal_pass=false`，LCD ownership unknown。
本文件只记录 B 线；按用户要求不修改 `CURRENT.md` 或 A 的探索记录。

## 启动与实现

在项目根目录运行：

```bash
python3 -m tools.s1_live --port 8761
```

浏览器打开 `http://127.0.0.1:8761/`，点击启动。后端默认 600 秒时限，
非阻塞取得共享 `vm.lock` 并检查 QEMU 冲突，Agent A 优先。每轮创建新
`live-NNN`、独立约 3.2GB NVMe seed 副本并核验 SHA256。通过私有 QMP
socket 管理生命周期和 QOM 输入，通过原有 synthetic UART2 command14
peer 服务固件。只控制自己创建的 QEMU。每轮保留 manifest、owner、事件、
帧和退出凭据，日志设 128MiB 上限；原始固件、seed 和 A 文件只读。

浏览器提供实时帧、CENTER/方向、暂停/继续、截图及安全退出，显示 case、
帧身份、帧龄和错误。HTTP 仅绑定 loopback，核验 peer、Host 和同源 Origin，
限制 JSON 请求体。单轮询链与按键去重避免重复发送，失焦、隐藏和 pagehide
请求释放；后台状态异常时禁止输入并标示保留帧。输入脉冲可选 160ms、1s、
3s、5s，后端限制为 160..5000ms，读回 QOM 电平；释放值为 CENTER
released=true、ADC=4095。取消使用代次和每次脉冲独立 Event，避免释放请求
在锁等待窗口被后续 clear 覆盖；事件 JSONL 写入有独立锁。读回成功不等于
固件已扫描消费。关闭页面仅释放输入；安全退出按钮停止 VM；Ctrl+C 退出
服务并回收其 VM。跨平台范围为浏览器；原生 Windows/macOS 后端未验证。

## 独立构建与帧 ABI

- 构建器：`tools/s1_live/build_display.py`；导出头：`tools/s1_live/display_export.h`。
- 构建凭据：`_scratch/s1-live/build-001/build.json`。
- QEMU SHA256：`93314a3df183c0550b6676636a7ccaf53c49041966fd2b4667d6dd0927cbe2c1`。
- GPU object SHA256：`45d40561e3a9a9604980e2d688947281e6678e914333f3ec7d2a2ea2b3fa04a2`。
- Parent receipt SHA256：`7d171e434a6c19e1f12cc28cc41203657a3f1f5c9186744bf1ca1e2a4afc18b7`。
- Parent QEMU SHA256：`6a0aefc29f5f2cf076548917100a519d7c17bc1b66e3699ab75738271abd52a3`。
- 补丁：`_scratch/s1-live/build-001/gpu051-display.patch`，SHA256
  `312b2f1e3b6de32c2549e7eb0eae3770ea29bb515cda2a2dd9ff4b1a30af0b27`。
- 构建未启动 VM；receipt 记录 `inputs_unchanged_after_build=true`。

补丁仅在 B 副本引入导出头，并在完整 `gpu_publish()` 成功后复制 `d->verify`。
mailbox 总大小 7,680,256 bytes，前 256 bytes 为 little-endian 头：

| 偏移 | 内容 |
| --- | --- |
| 0 | `S1LIVE01` magic |
| 8 / 12 | version=1 / header_bytes=256 |
| 16 / 20 / 24 / 28 | 1600 / 1200 / stride=6400 / RGBA8=1 |
| 32 / 40 / 48 | Guest PA / GPU batch / sequence |
| 56 / 64 | frame_bytes=7,680,000 / producer monotonic ns |
| 72..135 | 原始 RGBA 全帧 ASCII SHA256 |
| 136..255 | 保留零字节 |
| 256.. | 原始 verify bytes，无翻转或格式重解释 |

sequence 奇数为写入中，正偶数为稳定帧；消费者复制前后核对 sequence，
再核验 SHA256，拒绝撕裂、未知布局或损坏帧。单槽不排队，首帧立即导出，
后续至少间隔 200ms，不等待消费者 ack。Python mmap 读取并转换 PNG；
取帧不依赖 QMP pmemsave 或 GDB。ABI harness 已通过。
导出头注释中的 posix_fallocate/保留首帧描述是早期约定；当前实现实际
使用 ftruncate，未实现首帧 ack，以上述代码和运行结果为准。

## 实验记录

`live-001` 是失败的独立 case，保留原始证据且未重跑。日志观察器曾在
迭代文件后调用 tell()，出现 “telling position disabled by next() call”；
已改为有界 read/seek。补齐 `S1_EXPLORE_DMP=1`、`S1_EXPLORE_FIELDS=1`
后才进入新的 `live-002` 验证。

`live-002` 证据位于 `_scratch/s1-live/cases/live-002/`：
`manifest.json`、`events.jsonl`、`status.json`、`exit.json`、`latest.png`、
`guest-*.png` 和 `screenshot-1797567821837300129.png`。旧 case 不再写入。

| 项目 | 实际结果 |
| --- | --- |
| 启动到首帧 | 43.227050712 秒，包含输入核验、独立盘准备和 VM 启动 |
| 已接收/相邻 SHA 改变帧数 | 13 / 13；不代表 13 次可见交互变化 |
| 有效发布率 | 0.393825834 FPS，首末接收帧区间，包含中途暂停 |
| GPU batch | 1 至 38，允许丢旧帧 |
| Guest PA | `0x88cbe800`、`0x89411800` |
| 帧尺寸与完整性 | 1600×1200，RGBA 7,680,000 bytes，稳定序列及 SHA 校验通过 |
| CENTER | released=false 读回成功，随后 released=true、ADC=4095 读回成功 |
| RIGHT | ADC=602 读回成功，随后释放 ADC=4095、CENTER=true |
| 暂停 | query-status：paused / running=false |
| 继续 | query-status：running / running=true |
| 截图 | PNG 与帧元数据已保存 |
| UART2 synthetic replies | 7 |
| 退出 | stopped，error=null，QEMU returncode=0，结束时 VM 锁已释放 |
| 实际可见画面 | 原厂 “Please set the time zone” 提示 |

原厂按键扫描消费、地图进入及选区改变没有证据，不能计算按键到对应变化帧
的延迟。当前约 0.394 FPS 低于 2–5 FPS 初步期望；200ms 只限制导出上限，
不保证 Guest 发布频率。完整 LCD 选面归属与完整启动正式验收均未通过。

`live-004` 是一次 3 秒 CENTER 时长诊断：首帧 24.015 秒，共 16 帧、约
0.5148 FPS；最终仍为 `Please set the time zone`。`live-005` 是一次 5 秒
CENTER：首帧 40.963 秒，共 19 帧、约 0.5486 FPS；QOM 读回和释放通过，
批次从按下前 5 变为释放后的 10，最终帧显示 `Set` 和电池图标但仍在时区页。
两轮均只发送一次 CENTER，没有自动重试；SHA/批次变化只说明 Guest 发布
表面更新，不能证明路由消费。证据包括各 case 的 `input-protocol.json`、
`input-result.json`、`input-after.json`、`events.jsonl` 和 PNG。

## 安全点检查与后续

本次实现更新后复核 `python3 -B -m unittest tools.s1_live.test_session tools.s1_live.test_server -v`
25 tests 通过；py_compile、git diff --check 通过，二进制及补丁哈希与构建凭据
一致，VM_LOCK_FREE、NO_QEMU_PROCESS。新增测试覆盖有限时长边界、长脉冲被
释放打断和 HTTP hold_ms 校验；并发 JSONL 记录使用独立锁保护。
离线覆盖 mailbox 完整性、输入失败释放、暂停禁输入、HTTP 同源边界、
并发按键去重、前端单轮询链及三种页面释放事件；这些不替代真实固件消费。

本次接手 HEAD 为 `cc7e3a4`，之后提交 `ce0c85f feat(s1): add live Guest web controller`。
本轮修复已在共享 Git 写锁内提交为 `32490d7 fix(s1): make live input pulses cancellable`，
仅含 `tools/s1_live/` 的 6 个明确文件。提交时 Agent A 的文件保持未暂存；
随后 A 的改动已由其自己的 `9264c97`、`3e091af` 等提交落盘，当前复核工作区
仅剩本进度笔记未跟踪，没有其他未提交文件。新增 `tools/s1_live/probe_input.py`
用于一次性 bounded CENTER 诊断，不自动重试。进度笔记本身按约定未提交；
`_scratch` 大文件不提交。后续应在新独立 case 中配合原厂扫描证据观察 CENTER
路由，再闭环地图及方向选区，测量对应帧延迟并换盘复验。

## 2026-12-18 本轮安全点

生命周期控制已补齐取消边界：暂停和安全退出在等待 `command_lock` 前设置
pending intent、取消当前脉冲，`key()` 在发送按下电平前检查 intent/代次；拒绝
的 pause 会在 finally 清除 blocker。CENTER 释放同时尝试 CENTER=true 与
ADC=4095，失败会记录未确认并禁止继续输入；事件 receipts 和 `events.jsonl`
在同一锁内按时间顺序写入。`test_session`/`test_server` 共 35 项通过，另有
`test_input_trace` 的 8 项 C mock 边界测试通过。

新增 `input_trace.h` 与 `build_display.py --input-trace`。构建器在新的 scratch
目录复制并认证父 GPU051 recipe，加入独立 plugin 事件 100/101/102，分别绑定
固定 scan/filter/router PC；header 对 CPU/Thumb、16 字节程序身份、逐页 RAM
映射和 backing offset 做只读检查，日志路径拒绝 symlink、非空文件和非 0600
文件，限制 1024 条/512 KiB。重复状态去重以免启动扫描耗尽窗口；边界只证明
进入固定指令前的样本，不证明 dispatch、消费或 LCD 选面。

`build-003` 首个修正版 SHA256 为
`ee8d2b8c677d8c5bec0f6bb22659e4f3eb01466511eeddb3bf7d302099f9f573`；最终按事件
分别保存状态的去重版本 `build-006` QEMU SHA256 为
`06c0069132319f510848ec7e344c7b168dae2f6152d25606642fb2f79a7bf701`，receipt
三条命令成功且父输入保持不变。`live-006`
在一次 5 秒 CENTER 后保存了真实地区地图画面，但 trace 在窗口前后到达上限，
不能归因消费；`live-007` 的 CENTER→RIGHT 画面仍为时区页；`live-008` 延迟
CENTER 后保存地区地图，但既有 GPU fault 使 RIGHT 未发出。四轮均为开发探索，
`formal_pass=false`，地图选区闭环仍未完成。

`live-010` 使用当前独立 `build-006`（QEMU SHA256
`06c0069132319f510848ec7e344c7b168dae2f6152d25606642fb2f79a7bf701`，plugin
SHA256 `0e9b7d3fbbe06d3c064e912e8994783da4b9400c88dda5c2f4513ea6449f9fe4`）。
在已观察到时区页帧 SHA256
`ef8e75e374f93f87580da1a6d223b0502e52d050fac8c78eb234c1f6c6a869b1` 后静置
2.5 秒，CENTER 仅按下 1000 ms；QOM 读回按下/释放成功，释放 receipt 的
`monotonic=317720.738399355`，`cancelled=false`，ADC=4095、CENTER=true。
首帧 62.437 秒，共 9 个 changed frames，发布率约 0.3753 FPS，QEMU
returncode=0、error=null。

为避免把过早 RIGHT 当成闭环，释放后最多 1 秒只接受更新的 scan/filter 样本，
要求 `route=32`、`scene=db7000000002000000000000`、`raw=logical=0`、
`busy=[0,0]`、mask 全零。该门槛未出现，`right-gate.json` 的 sample 为 null，
因此本轮没有发送 RIGHT，也没有重按 CENTER。后续帧 SHA 又回到/保持时区页，
代表性 `guest-000025.png` 仍显示 “Please set the time zone”；没有地图或选区
变化证据。trace 在 CENTER 前的稳定样本仍是 route=1、scene
`01100000000200003f020000`、raw/logical=0，不能证明 dispatcher 接受或固件
消费。该轮 `formal_pass=false`，地图→选区闭环仍未完成。

随后 `live-011` 使用同一 `build-006` 在 QMP capability 握手阶段超时，未取得首帧、
未发送输入；QEMU returncode=0，`exit.json` 保留 `TimeoutError`，VM 锁已释放。
该轮不作为固件行为证据，且没有重跑旧 case。

`live-012` 在同一 `build-006` 上完成了按下期间的 trace 观察。目标时区帧后静置
2.5 秒，CENTER 按下 3000 ms；按下约 75 ms 后取得新的 scan：
`route=32`、scene=`db7000000002000000000000`、`raw=16`、`logical=0`、
busy 全零、mask 全零。CENTER 释放 receipt 的 monotonic 为
`319104.306315645`；释放后新鲜 scan 为 route=32、同一 scene、raw/logical=0。
门槛成立后立即发送 RIGHT 1000 ms，ADC=602 读回成功并释放为 4095；之后 trace
出现 raw/logical=2，说明输入至少进入原厂扫描状态。

本轮首帧 53.657 秒，共 6 个 changed frames，发布率约 0.3216 FPS。`guest-000015.png`
显示地区地图画面，GPU fault 在 RIGHT 后约 2.8 秒触发，最终没有取得可靠的
选区变化前后帧对。CENTER/RIGHT 的输入前后 Guest frame 仍是相同 batch 9，
因此不能把新帧 SHA 或 trace 单独归因于 RIGHT 消费。该轮仍为
`formal_pass=false`；地图→选区闭环和 LCD ownership 未正式通过。

离线复核发现 QOM getter/setter 只读写 `s1_center_key_released`，Guest MMIO
分支才实际读取 `0x0f082814` bit4；宿主 qom-get 读回不证明 Guest 在脉冲中采样。
已在 `tools/s1_live/build_display.py` 加入隔离构建阶段的只读 CENTER 采样见证设计：
新增 `s1-center-state-json`，记录 Guest MMIO read_count、按下期间 read_count、
setter epoch 和最后读取时间；该改动尚未完成新 build 或动态验证。

本轮完成见证实现与离线回归。`tools/s1_live/session.py` 在 CENTER 或方向脉冲前后
尝试读取可选 QOM 属性 `s1-center-state-json`，将 `center_state_before` 和
`center_state_after` 写入 `last_input` 及 `input-result` receipt；旧 build 缺少该
属性时记录 `available=false` 并继续保持普通 QMP 输入兼容。新增测试覆盖前后状态
收据；`tools.s1_live.test_session` 与 `tools.s1_live.test_input_trace` 共 28 项通过，
`py_compile` 和 `git diff --check` 通过。

在共享 `vm.lock` 空闲时创建新的隔离 `_scratch/s1-live/build-007`，没有启动 VM。
三条构建命令均返回 0，receipt 标记 `vm_started=false`、
`inputs_unchanged_after_build=true`。新 QEMU SHA256 为
`d1b31b926126b407fdaf6bf9054bea8d91503b83775fb5b7e700858d2babf18a`，GPU object
SHA256 为 `f261d7d289aa693f547f78d06dfcd37b5b3ac72e5db46730f0dd62b5ecee32f6`，
独立 input-trace plugin SHA256 为
`1458c30135e8fa501aecf982da812b585de0a45e149f6a6dbed11d621cd0250b`。
静态产物含 `s1-center-state-json`、Guest MMIO read counter 和按下期间 counter，
但尚未启动 build-007 做动态见证，因此 CENTER 消费、地图选区和 LCD ownership 仍未验证，
`formal_pass=false`。

## 2026-12-18 build-009 / live-013~014 安全点

发现 build-007 的构建器只复制并修改 staged `s5-rtos.c`，但实际链接仍使用 parent 的
`board.o`；因此源码和 receipt 有 witness，运行时 QOM 报属性不存在。live-013 保留了
这个失败证据：首帧 23.775 秒，CENTER/RIGHT、截图、暂停/继续和安全退出完成，QEMU
returncode=0；其 seed 副本 SHA256 为 `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`。

`tools/s1_live/build_display.py` 已修正为在隔离目录重编译 staged `s5-rtos.c` 为
`board.o`，并在链接时替换 parent `board.o`；`vin.o` 仍按原 SHA 复用。build-008 的
首次编译因 `-Wshadow=compatible-local` 失败，保留日志；修正变量复用后 build-009 四条
命令均返回 0。build-009 QEMU SHA256 为
`276a84328bbbc0f4b0a2983609af5072d5c22b83100301ea7a31289f847caa0f`，board.o SHA256 为
`848ea6507df8f55d03a27032e7474409c14d5da9eb8470a3b153ae6d21960d0b`，二进制 strings/nm
均确认包含 `s1-center-state-json` 和 `s1_center_state_json`。

live-014 使用 build-009 新独立盘动态确认 CENTER MMIO witness：按下前
`read_count=153`，按下 3000 ms 后 `read_count=250`、`read_count_while_pressed=97`，
因此 Guest 在按下期间实际读取了 `0x0f082814`。trace 的 scan/filter 记录同步见到
`raw=16`、`logical=16`，释放后回到零；但这轮 scene 仍为时区页，未出现 live-012
的 route=32 地图状态。RIGHT 的 ADC=602 脉冲和释放收据成功，MMIO witness 的
`read_count_while_pressed` 没有增加，帧只证明 Guest 发布表面变化，不能据此认定方向
消费或选区改变。live-014 截图仍为真实原厂 “Please set the time zone” 画面；QEMU 正常
退出、seed SHA 与冻结输入一致、VM 锁已释放，`formal_pass=false`。

当前可操作入口仍为：

```bash
PYTHONPATH=. python3 -m tools.s1_live --port 8761 --build-dir _scratch/s1-live/build-009
```

浏览器打开 `http://127.0.0.1:8761/`，点击启动后可实时看 Guest GPU 发布画面，按
Enter、方向键、暂停、继续、截图和安全退出。当前 build-009 已可用于 witness 诊断；
地图进入、方向选区可见改变和 LCD ownership 仍待新独立 case 证据闭环。

live-015 使用 build-009 新独立盘按下 CENTER 5000 ms，并实时检查 trace；没有 route=32，
只有 route=1、scene `01100000000200003f020000`，CENTER witness 为
`read_count_while_pressed=119`。随后 RIGHT 1000 ms 的收据完成，未增加 CENTER witness
计数，截图仍是时区提示。QEMU returncode=0，VM 锁空闲，seed 副本在该轮运行中保持初始
SHA 核验并留下完整 events、trace、截图和 exit 证据。

## 2026-12-18 build-010/011、live-016~021 安全点

build-010 在 pair20 guard 前加入只读 producer witness：SHA、96 字节的 24 个 little endian
字段和两路游标日志；原 SHA guard 保持不变。live-016 同时得到成功 producer 基线：
SHA `7e662981965a5b08ddf80022e181ac9adc3b293c5797de541635b50272a1bffc`，lane0/lane1
固定 pin 分别为 704/3200 字节。CENTER 期间 route32 地区地图出现，但释放后经历 busy/mask
过渡，未发方向。build-011 又补充了 busy、mask、gate、region_index/mirror/option 的只读
trace 字段，并修复 reused link inventory 被清空的 builder 问题；1037 项 reused 输入保持
认证，QEMU SHA 为 `9353551cb27ba3b61f2162f2a298797f01f9840d06891c9acdee49aee245640b`。

live-017/018/019/020 在独立盘上复现了 route32、selector `0x70db` 的地区地图和释放稳定态。
其中 live-017/live-020 pair20 都实际捕获 producer 拒绝：SHA
`71326806a0e82e74928becd37d7835210098c8bef0fd5a125f149679147fa86`，lane0 游标
`count=0x6650,stride/tail=0x6700`，lane1 为 `count=0x54e0,stride/tail=0x57c0`，对应
DMA 长度 26192/21728；后续固定 lane pin 也不匹配 704/3200。因此没有删除或放宽验证，
也没有实施未经证据支持的 producer 兼容补丁。该差异是运行时 producer 游标/队列状态差异，
不是可安全替换的常量摘要。

live-021 完成输入闭环。CENTER 释放后的 scan/filter tick=436 同时满足 route=32、scene
`db7000000002000000000000`、raw/logical=0、busy=[0,0]、五个 mask 全零、gate=[1,0,255,0,0,0]，
region_index=1/mirror=1。随后在该门控成立后发送 RIGHT=602 持续 1000 ms，QMP 按下读回
602、释放读回 4095，实际 1003.5 ms。后续原厂 scan/router trace 看到 raw/logical=2，
region_index 1→2→3，最后释放回 raw/logical=0，证明方向被 Guest 原厂扫描/路由消费且选区
状态发生改变。Guest GPU 在 pair20 guard 拒绝后按既有 fault 规则停止新发布，所以最终 PNG
仍是地区地图的最后发布帧；trace 是选区变化证据，LCD ownership 仍 unknown，formal_pass=false。
本轮随后移除了 `S1_LIVE_KEEP_QMP_ON_FAULT` 保留逻辑；以后 fault 路径立即按原流程释放输入、退出
QEMU 并释放 VM 锁，不会在 fault 后开始新输入。

## 2026-12-18 pair20 producer 差异分析安全点

在 [producer_compat.py](../tools/s1_live/producer_compat.py) 中加入离线窄判定器，并用
[live-016](../_scratch/s1-live/cases/live-016/vm/qemu-trace.log) 作为正控、
[live-017](../_scratch/s1-live/cases/live-017/vm/qemu-trace.log) 作为负控。判定器逐项核对
96B producer 的固定字段、两 lane 的 base/VA 映射、
`cursor_words=(DMA-base)/4`、`end_words=cursor+length/4`、RAM 窗口、lane 不重叠、
固定 pair20 命令身份和 payload SHA；它不修改运行时 acceptance path。

两份 producer 的固定字段完全相同，变化只在 lane 游标区域：成功样本 lane0 为
`cursor=0x15f60,end=0x16010`、lane1 为 `0x4cf0/0x5010`，对应 DMA/长度
`09bbc580/704`、`09bf7bc0/3200`；拒绝样本为 `0x6650/0x6700`、`0x54e0/0x57c0`，
对应 `09b7e140/704`、`09bf9b80/2944`。两组都满足地址映射和长度数学，所以这些条件
本身不能授权兼容。拒绝样本还缺少独立 payload 身份，不能证明它是同一条合法命令流。

正控报告为 `compatible=true`，拒绝样本报告为 `compatible=false`；将正控 offset 20
篡改 4 字节的负控因 `end != cursor + length/4` 失败。当前仍缺少拒绝样本的独立 command
payload 身份、命令语义解码，以及 producer 代次/所有权跨 submit/read 边界证明。因此不
新增动态 cursor 白名单、不放宽范围、不删除原 SHA/lane payload 校验，也不启动新的 VM。
分析报告保存在 `_scratch/s1-live/cases/pair20-compat-analysis.json`。

下一次设备侧取得两路实际 payload 身份的最小安全切入点已经确定为
`s1_gpu.c:gpu_prepare()` 成功建立 `d->dma[2]`、`d->len[2]`、`d->pa[2]` 之后，
并且在 `gpu_load()` 的两路 lane 分支消费之前。实现应复用现有 `d->mutex` 生命周期，
逐 lane 仅通过已经核验的 `gpu_read_ram(d->pa[i], buffer, d->len[i])` 读取合法 DMA
映射，记录 SHA256、DMA、长度、producer generation 和当前 pair/submit 身份；每次读前
重做 low/high RAM 映射、窗口、长度、lane 不重叠和 command span 检查。摘要只能作为
证据，不能授权消费。只有 payload 身份、命令语义、producer 代次/所有权和当前 mode
上下文全部匹配时才允许进入现有 `gpu_load()`；任一条件缺失或越界立即拒绝并保持
fault fail closed。这是下一次设备侧实现的最小切入点，当前未在设备路径实现或放宽校验。

## 2026-12-18 live-022~024 payload 设备侧诊断

build-012/013/014 保留原 guard 和所有 pin。live-022 因新诊断 VA 符号扩展而未采字节；
live-023 增加逐项值确认 lowmap/highmap=1、VA 被扩展为 ffffffff89b64800。
按原设备 uint32_t 取值修复诊断后，build-014 的 live-024 得到完整两路字节，
producer 与双读 payload 均 stable=1。lane0 DMA=09b7e140、704B、SHA
`de945a55ccf1e1a76b2cc0c6ab1f0e40c7deba9b19743ffc216fe32666b90579`；lane1
DMA=09bf9b80、2944B、SHA
`40b8bf30297378c05f461064f1f86261dfc413ef86a1f2e24362da861a499530`。
producer=71326806…，CPU2、submit=20、events=119、next_object_generation=91；
producer_generation 明确为 unobserved，不把对象代次冒充 producer 代次。
完整日志 chunk 重组成 case 内 pair20-lane0.bin/1.bin，摘要一致。两路各有两个 launch；
像素 mode8，目标 D DMA=09fe2a00（运行时证实布局48x32/192）；这不是 seed pair20 的两块80x48 bitmap合成，
即“第20次”不等于固定命令身份。原 guard 仍拒绝并 fault，CENTER 因 fault 取消并释放，
QEMU=0，无 fault 后输入。

勘误：上节 26192/21728 是游标 word index，并非 DMA 长度。拒绝实际长度704/2944；
合法对照游标 word index 为89952/19696、实际长度704/3200。两 lane 游标均变化。
下一步以原厂 submit entry 的指令身份、packet/descriptor/producer 来源关系、单次观察代次
和实际 payload 快照构建一次性命令 lease；只有跨边界完全匹配才考虑普通严格 D 资源路径，
原 seed profile 及 SHA 不删除，先负控后独立构建验证。


## build-015/live-025：动态命令来源 lease 首次贯通

显式 --dynamic-commands（要求 --input-trace）增加原厂 Thumb 003d2f4e 入口
observer，仅在 CPU2、16B代码身份、lr=003cf781、r0=r5=r4+0x30、flags1/type10、
packet+0x28 producer 指针、固定 G/producer lane base 及精确 cursor/descriptor 关系
成立时快照两路总计<=131072B。单次 submit epoch 不是分配器 generation；只在
doorbell 同producer/G/packet/descriptor/payload、锁/两路fresh/ready成立时一次性 claim，
实际 load 再比较 payload 和 producer。D 资源代次仍由既有 objects 严格检查，
未伪造 producer 生命周期 generation。seed SHA/profile完整保留；alternate仅走既有
DMP dry parse + 有效 D layout/mapping/资源代次路径，无新资源授权。

build-015 SHA=a6b7016be5261e02567b6c4f7392c26a6cc75ed256d0d7cb2105d7399faa28a8。
live-025 独立盘 epoch20 claim、pair20 profile=live_D；对象 batch20
DMA09fe2a00/CPU89fe2a00/6144B/48x32 stride192，jobs2 writes480；
随后主表面持续至batch124、30帧全部变化、无fault，首帧16.779s。无RIGHT，尚不是交互验收。
退出证据在 case，冻结输入 build receipt unchanged=true、1037 reused inputs。

build-016 进一步绑定 lease 捕获 pair==当前pair，防旧快照跨pair复用；SHA
9a056827facf5d832115094bc012c705910f8bf9959309bfbc85cefdf59911cd。
C harness直接包含设备实现并mock内存，覆盖bounds/溢出/VA、payload/descriptor/producer
改变、代码/调用者/类型/producer链错误、重复消费/过期pair、fresh和对象poison拒绝。
python unittest command_lease/producer_compat/session/server 共46项通过。
下一步 live-026 fault前released地图门+RIGHT160ms，关联index与真实帧并独立新盘复现。
