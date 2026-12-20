# S1 原厂 Guest 实时开发界面

## 当前推荐：WSLg 本地窗口（已完成的 build-016）

在 Ubuntu/WSL 的项目根目录，以普通用户运行一条命令：

```bash
python3 -B -m tools.s1_live.desktop
```

直接打开本地 GTK3 窗口并申请一个新 `live-NNN` 独立盘。无需浏览器、Tk、
新安装包或 sudo；使用当前系统 GTK3/GLib/GDK 共享库、Python 与 Pillow。
需要有效 WSLg `DISPLAY`。窗口不启动网络服务。固定核验已完成的
`_scratch/s1-live/build-016/` 二进制、plugin 和 receipt SHA；不运行构建器，
不受工作区中旧 B 未提交设备实验代码的影响。

- **Enter / CENTER**：一次 3 秒脉冲。等时区提示出现再按一次，等地区地图显示。
- **方向键 / 按钮**：默认一次 1200ms 脉冲；地图稳定且 CENTER 已释放后按右键。
  `--direction-ms 500` 可复现 live-028 时长，但 live-029 实测会漏采；默认值已由
  live-030 真机模拟回归校准。有限脉冲不是严格单步，原厂连按可能使一次跨多个选区。
  目前真实可见校准仅覆盖 RIGHT=602；其余方向仍是候选映射，不声明全部验证。
- **Pause / Resume**：先释放 CENTER 和方向，再由唯一 owner 发 QMP stop/cont，
  核对 query-status。暂停仍显示保留帧并标记 `RETAINED / STALE`。
- **Screenshot**：保存当前核验 Guest PNG 与 JSON 到本轮 case，并显示路径。
- **Safe exit / 窗口关闭**：取消脉冲、释放输入、正常 quit、等待自身 QEMU 退出后关窗。
  失焦/最小化会释放输入；长按不自动重发，忙时不排队。不要用 SIGKILL 退出。
- **New session**：前轮结束后创建另一新盘。共享锁忙则不创建 case、不重试、不连接
  别人的 VM；窗口显示错误。稍后手动再点，不打断 A。

窗口显示 case、来源、batch/sequence/PA/SHA、帧龄、FPS、暂停或故障状态。
画面是本轮成功发布且 SHA 核验的 Guest GPU 表面，**LCD 选面归属仍未知**，
部分发布中间态可能缺少文字/图标；不能把它称为完整原厂 LCD 模拟。
首次启动含约 3.2GB 独立盘复制与输入哈希核验，可能需要几十秒；正常最长 600 秒。
设备 fault 后原有 fail-closed 逻辑立即释放并退出，不继续发键、不读取 fault 后 RAM 补图。
原有 APU/PHY fixtures 和 synthetic UART2 peer 保持原样；正式 PASS=0。

只读复核旧证据（不启动 VM、不改旧 case）：

```bash
python3 -B -m tools.s1_live.ui_evidence _scratch/s1-live/cases/live-028
```

一次新盘、有限时限、无重试的本地窗口回归入口：

```bash
python3 -B -m tools.s1_live.ui_regression
```

回归使用同一窗口 action 路径：时区门→CENTER 3000ms→新鲜 released 地图门→
RIGHT 1200ms→原厂扫描释放→截图→暂停/继续→安全退出。保存 `ui-regression.json`、
`widget-render-*.png`、Guest PNG、输入 trace、事件、manifest 和退出收据。
WSLg 原生窗口抓屏返回过全黑；`widget-render` 仅是**现有GTK控件树的渲染**，
不冒充 compositor 屏幕实拍，也不作为 Guest 帧或LCD证据。
选择像素差启发式只定位候选变化帧，仍须目视确认；延迟按 host monotonic 记录
至成功导出/接收/提交 GTK，不伪称显示器实际呈现延迟。

## 当前实测（live-030，新独立盘，同 build-016）

- 首帧 **15.257秒**，21张 changed frames，整体发布率约 **1.475 FPS**。
- CENTER3秒进入地图，released map门后RIGHT1200ms；原厂scan索引 **1→2**，
  `raw/logical=2` 后最终均回0，QOM释放读回4095。
- 右键读回→首张可见蓝色选区变化：导出 **844ms**、宿主接收 **862ms**、
  提交GTK **944ms**；请求→接收875ms。不是物理显示器呈现延迟。
- 后续画面为 **Athens/Cairo、GMT+2**；live-028 则是Helsinki/Cairo，同属GMT+2
  高亮选区，不把两个盘的城市字符串宣称完全相同。
- 暂停时query-status为paused、帧稳定；继续读回running；截图与安全退出通过，
  无GPU fault，QEMU returncode=0。回归结束窗口关闭，锁释放。

证据目录：`_scratch/s1-live/cases/live-030/`，重点为 `ui-regression.json`、
`guest-000033.png`（按右前）、`guest-000051.png`（首张变化）、
`screenshot-1797602927944085314.png`（文字完成态）。

## 本机 Web 控制台

WSLg 窗口打不开时，从仓库根目录在 WSL 直接运行：

```bash
python3 -B -m tools.s1_live
```

在 **Windows 浏览器**打开 [http://127.0.0.1:8761/](http://127.0.0.1:8761/)。
默认只监听本机回环、固定使用已验证的 build-016，并与桌面端使用同一会话协调；
打开页面不启动虚拟机，点「启动」才申请共享锁并创建独立的 `live-NNN` 测试盘。
「重启」只停止当前 Web 服务拥有的会话，再申请新盘；「停止」不关闭网页服务。
可单独暂停/继续、保存并下载当前画面、记录并下载本页操作 JSON。
按键只支持方向和 SET/CENTER；无独立接口的 MENU/BACK/DISP/PLAY 不可用。
启动状态只显示本端能确认的独立磁盘和 Guest 帧，未观测步骤不显示通过。
日志分类来自当前会话事件，UART 只显示已记录的测试回复总数。

可用 `--port 8762` 更换本机端口。原 `--host` 和 `--build-dir` 参数保留；
其他显式指定的本地构建保留旧兼容模式，不包含 build-016 的桌面协调包装，
仍使用 shared VM 锁。不要与其他项目 VM 操作同时运行。结束本机 Web 服务时在其终端按 Ctrl+C。

### 早期浏览器记录

窗口显示 GPU051
QEMU 的真实 `published batch` Guest 表面。GPU 在完整发布成功后将原始
1600×1200 RGBA 字节复制到 mmap 单槽 mailbox；后端核验 ABI、稳定序列号
和 SHA256 后转成 PNG，浏览器显示最新完整帧。后续导出间隔至少 200ms，
实际更新率由 Guest 发布节奏决定。

当前后端运行于项目现有 Ubuntu/WSL 环境，依赖 Python 3.11+、Pillow、
Linux 的 flock/Unix socket、已核验原厂输入及 B 独立 GPU051 构建。
跨平台指浏览器界面；尚未验证原生 Windows/macOS 后端。此工作区已有
`_scratch/s1-live/build-001/build.json` 与配套 QEMU，可直接运行上述命令。
新环境缺少该构建时，在恢复并核验项目依赖后运行：

```bash
python3 -B tools/s1_live/build_display.py
```

如需把原厂输入扫描边界保存到本轮 case，可在新的 scratch 目录构建只读
诊断变体，再把它交给服务：

```bash
python3 -B tools/s1_live/build_display.py --input-trace \
  --build-dir _scratch/s1-live/build-005
python3 -m tools.s1_live --port 8761 \
  --build-dir _scratch/s1-live/build-005
```

该变体只在固定程序 PC `0x002e35e4`、`0x002e1b1a`、`0x0049be76`
的指令身份匹配时读取固定 RAM，并写入每轮的 `input-trace.jsonl`。它不写
Guest、不调用 GPU object reader，也不把边界进入当作 dispatch 或消费通过；
重复的扫描状态按事件类型和状态去重，文件仍有 1024 条和 512 KiB 上限。

构建器拒绝覆盖已有构建。每次点击启动都会分配新 case、复制并校验独立
NVMe 盘；请预留约 3.2GB 工作盘空间。VM 锁繁忙时让 Agent A 优先，稍后
再启动。默认单轮最长 600 秒。页面的安全退出停止本轮 VM；终端 Ctrl+C
关闭 Web 服务并回收其拥有的 VM。关闭浏览器页仅触发输入释放。

Enter/CENTER 发送 `/machine:s1-center-key-released` 电平脉冲，方向键发送
`/machine:s1-direction-adc2-sample` 的候选值并恢复 4095。页面可选择
160ms、1s、3s 或 5s 的有限脉冲；长脉冲只用于慢速 Guest 诊断，不等于
固件消费确认。失焦、隐藏、暂停和退出会在等待生命周期锁之前取消当前脉冲，
随后写入释放值；输入不会排队。暂停、继续、截图和安全退出都是 QMP/宿主控制。

`live-002` 实测启动到首帧 43.227 秒，接收 13 帧，有效发布率约 0.394 FPS。
CENTER 和右键（ADC 602）的设置、读回及释放已验证；暂停/继续、截图、
正常退出已验证。画面为原厂 “Please set the time zone”。这些结果仅证明
Guest GPU 发布表面与输入电平控制：LCD ownership unknown，按键的原厂
扫描消费、进入地图及选区变化尚未证明，按键到对应变化帧延迟尚不可计算。

`live-005` 使用一次 5 秒 CENTER，首帧 40.963 秒，接收 19 帧、有效发布率
约 0.549 FPS。5 秒电平的 QOM 读回和物理释放成功；释放前后 SHA 与批次
从 batch 5/seq 8 变为 batch 10/seq 14，最终画面出现 `Set` 和电池图标，
但仍为时区设置页，无法证明 CENTER 已被原厂路由消费或已进入地图。

`live-006` 使用 trace 变体和一次 5 秒 CENTER，首帧 36.023 秒，接收 8 帧，
有效发布率约 0.443 FPS；最终截图显示地区地图，输入 trace 保存了 scan、filter
和 router 边界，但日志在按键窗口前后达到 1024 条，不能把地图变化单独归因于
CENTER dispatch。该轮因既有 GPU fault 日志安全停止，QEMU 返回 0。

`live-007` 在同一诊断变体上执行一次 CENTER 和一次 RIGHT（ADC 602）；首帧
27.679 秒，接收 10 帧，约 0.393 FPS，两个输入都读回并释放成功，但截图仍是
时区提示，RIGHT 后没有确认选区变化。`live-008` 在延迟 10 秒后发送 CENTER，
首帧 48.304 秒，接收 7 帧，约 0.421 FPS；最终截图为地区地图，随后既有 GPU
fault 使控制器停止，RIGHT 没有发出。状态去重后的 trace 已保存到该 case，
但地图到选区的闭环仍未完成。

这是开发探索入口。它不计入正式启动验收，不声明完整相机成像能力，也不
运行第三方固件。`_scratch/s1-live/cases/live-NNN/manifest.json` 保留每轮
输入、来源、帧身份和 QEMU 日志。
