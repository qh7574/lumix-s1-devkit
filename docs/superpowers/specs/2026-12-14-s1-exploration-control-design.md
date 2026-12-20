# S1 独立探索控制通道设计

## 目标

在保留原厂 Guest 启动语义和冻结证据的前提下，给探索 case 提供独立于 formal manifest/G2 的有界输入与观察通道，使首次设置流程能通过真实外部按键推进，并为真实 HUD/交互证据提供可复现的采集入口。

## 已确认的根因与约束

- `tools/s1_explore/run_explore.py` 生成 launcher 时将输出目录和工作盘写成宿主原生路径；冻结启动器的 authenticated loader 依赖 `/mnt/e/Project/S1` 历史路径标签，而 `run-in-ext4.sh` 只在私有命名空间中提供该别名。
- 探索启动链中 001–009 仍需沿用已经验证的冻结 bridge 请求与原厂代码。010 是带 G2/manifest 约束的 formal successor，不能拿来作为任意 UI 探索请求。
- `StartupTrace.run_until` 外层观察预算适配器不能改写 inherited owner 的投递预算。新探索控制器必须独立计时，不 monkeypatch 共享 `run_until` 或 owner `step`。
- `qarm.QMP` 可发送 QMP 命令，`qarm.QemuArm` 可读寄存器/内存并继续 Guest。`StopRunner` 会消费真实 RSP stop packet。探索观察应复用这些边界，并为每个请求设 deadline。
- `_scratch/qemu_harness/s1_cli_key.py` 通过调试器改写栈/寄存器/PC 调用 Guest parser，不是正常输入；不得用于交互结论。正常输入候选为 QMP `input-send-event`，须在运行时确认设备与事件确实到达 Guest。
- software graphics mirror/native-swap 工具会替代 Guest 图形调用，不能作为原厂真实渲染证据。真实图像需从仍执行原生渲染的 Guest framebuffer 或已连接的 QEMU 显示后端获取。

## 方案

探索 runner 在私有 case 中生成 launcher，继续使用原厂冻结启动链完成 001–009。命令 009 完成后，launcher 切换到新的 exploration-only 请求循环；该循环使用独立 schema 和收据，不调用 formal 010/G2 bridge。初版操作限定为：有界 continue/stop、寄存器快照、白名单内存快照，以及通过已协商 QMP 的外部按键事件。每个请求须原子发布并只处理一次；执行结果未知或超时就终止当前 case，禁止重试同一输入。

本地 case 输出仍以原生仓库路径管理，但 Guest 可见的 launcher 与 writable disk 路径固定使用 `/mnt/e/Project/S1/_scratch/s1-explore/<case>/...`。探索协议和来源、配置哈希记录在 `exploration-manifest.json`，不得写入正式 PASS、G2 或 Agent B 独占状态。

## 文件边界

- `tools/s1_explore/run_explore.py`：探索 case 预检、生成路径、启动和 manifest。
- `tools/s1_explore/explore_control.py`：专用请求 schema、一次性处理、有界 continue/快照和 QMP 外部输入。
- `tools/s1_explore/submit.py`：按探索协议提交 startup 001–009 或独立控制操作，并严格区分两类收据。
- `tools/s1_explore/test_explore_control.py`、现有测试：离线验证协议拒绝、deadline、按键 schema、Guest alias 路径和启动阶段切换；不启动 Guest。
- `tools/s1_explore/README.md` 与 Agent A 状态/进度记录：记录协议用法、证据限制和启动核验步骤。

## 验收标准

1. 失败测试证明当前路径、协议切换或边界问题，再实现最小修复并通过完整离线回归。
2. v20 workspace 自检和两套探索预算离线测试通过；冻结输入、正式 bridge、Agent B 文件无改动。
3. 新 case 只在所有输入哈希、并发进程、请求队列和 VM 锁核验后创建；不复用旧 case，不重发 010。
4. 在全新 `explore-007` 中取得原厂时区首帧，独立控制请求有明确回执；正常 QMP 按键被运行时证明确实到达 Guest。
5. 对 HUD 和图像只报告有原生 Guest 渲染路径支持的证据。未验证的输入或 framebuffer 能力明确记录为阻塞，不转写成通过。

## 明确排除

- 不改固件、NAND、seed、冻结 bridge、正式 manifest/G2、正式验收 harness 或 Agent B 文件。
- 不调用 `s1_cli_key.cli_key()`，不通过寄存器/栈/PC 注入按键或成功状态。
- 不替代 Guest OpenVG/EGL 调用；不将 software mirror 图像标作真实 HUD。
- 不把探索收据计入正式 PASS，不重发 010，不复用或清理历史 case。
