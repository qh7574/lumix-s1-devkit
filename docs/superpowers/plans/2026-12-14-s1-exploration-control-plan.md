# S1 独立探索控制通道实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 S1 原厂首次设置流程建立独立探索控制通道，并安全推进至真实 HUD 和交互复现。

**Architecture:** launcher 的原厂 startup 001–009 保持冻结请求语义；009 后切换至探索专用结构化请求处理，不经过 formal 010/G2。控制面只以 QMP 发送外部输入，以 RSP 做有界继续和只读观察；Guest 可见输出路径使用历史 bind 别名，host 仍以仓库原生路径管理 case。

**Tech Stack:** Python 3 stdlib、现有 `qarm.QMP`/RSP、冻结 Guest launcher、QEMU 9.2.x、unittest。

**Spec:** `docs/superpowers/specs/2026-12-14-s1-exploration-control-design.md`

## Global Constraints

- 仅在 `/home/qh7574/projects/S1` 的 `main` 工作；保留所有现有未提交更改。
- 冻结固件、NAND、seed、bridge、formal G2/manifest、Agent B 独占文件只读。
- 不执行 formal 010、不重用旧 case；新运行必须使用唯一的新探索 case。
- Guest 不接受调试器注入的按键或人为 PC/成功状态跳转。
- 仅在新请求有明确完成回执且Guest状态确定时继续；状态未知即停止，不重发输入。
- 仅声明经 Guest 原生渲染路径得到的画面为真实渲染证据。

## Review Focus

- Startup 001–009 代码、路径和预算语义是否逐字保持既有约束。
- 独立协议是否有大小/时间/操作白名单，且不会误路由到 formal 010/G2。
- 请求和收据是否原子、唯一，超时是否保留未知状态并禁止重试。
- QMP 事件是否被实际 Guest 消费，而不只是 QMP 接受。
- 图像证据是否来自原生 Guest framebuffer 或真实显示后端。

## 文件变更范围

- `tools/s1_explore/run_explore.py`：alias 路径、startup/探索阶段切换、独立通道注入与 manifest。
- `tools/s1_explore/explore_control.py`：探索操作 schema、request loop、有界 RSP observer、外部 QMP 按键。
- `tools/s1_explore/submit.py`：保持 001–009 exact-payload 流程，新增探索请求 CLI 和独立 receipt。
- `tools/s1_explore/test_explore_control.py` 与 `test_outer_budget_adapter.py`：路径/协议/阶段边界回归。
- `tools/s1_explore/README.md`、Agent A 状态及进度记录：新流程和限制。

## 执行步骤

## Task 1：固定路径和阶段边界

- [ ] 为路径生成与 009 后阶段切换写失败测试；测试不得读取或改写冻结输入。
- [ ] 运行目标测试，确认因 native Guest 路径和固定 sequence-008 设计失败。
- [ ] 将 Guest-visible guest/disk 路径生成为 `/mnt/e/Project/S1/_scratch/s1-explore/<case>/...`，host-side manifest 仍使用 native path。
- [ ] 让探索启动预检/manifest 不再要求正式 command-008 payload；保留 startup 001–009 的 exact-payload 验证。
- [ ] 运行探索离线回归与 v20 workspace 自检。

## Task 2：独立结构化探索控制器

- [ ] 先写协议测试：仅允许 snapshot、有限时长 continue 和有限按键枚举；拒绝任意 Python、超界时长、重复 pending 请求、已存在收据和未知事件。
- [ ] 确认红灯失败后，实现 host/client 可单测的 schema、request atomicity、receipt 和 deadline 管理。
- [ ] 在生成 launcher 的请求循环中，startup 阶段只接受 001–009；完成 009 后进入 exploration-only loop，禁止走 frozen 010/G2。
- [ ] RSP 继续运行必须消费真实 stop packet；超时记录 guest 状态未知并关停当前探索 case，不能重放请求。
- [ ] 快照只读寄存器和设计明确的白名单内存；禁止写寄存器、内存、PC 或改 Guest 调用结果。
- [ ] 运行全部离线回归。

## Task 3：验证正常输入和原生图像观察

- [ ] 对 QMP 外部按键请求写 schema 和 QMP event 参数测试。
- [ ] 在 `explore-007` 确认 QEMU schema/device 存在、QMP 接受事件，并用 Guest 状态变化证明事件被消费；否则留证并停止交互步骤。
- [ ] 只读查明当前 Guest 原生 framebuffer 的地址、像素格式、stride、尺寸及生命周期；加边界/解码测试。
- [ ] 若 framebuffer 不可读，再确认可用 display backend/screendump；软件镜像只作诊断参考，不作为原生渲染验收。
- [ ] 正常键盘完成地区/时区/时钟设置，记录真实 HUD、交互、返回与证据哈希。

## Task 4：新 case 冷启动、交接与本地检查点

- [ ] 对照 v20 输入哈希、离线套件、运行进程、请求队列、锁和 case 不存在性；全部通过后创建 `explore-007`。
- [ ] 逐步提交 startup payload 与探索操作，每一步核对请求/完成收据及 owner 日志。
- [ ] 准备独立新工作盘冷启动复现；仅当启动及设置证据完整后执行。
- [ ] 更新 Agent A 状态和进度记录；确认 Agent B 独占路径无改动。
- [ ] 审阅仅本任务文件的 diff，运行所有已授权检查，并按范围创建本地提交。

## Review Notes

- runner 预检应先于 `out.mkdir()` 和 disk copy。
- path alias 改动必须只作用于新探索 case，不重写 source launcher 或历史 manifest。
- QMP 事件接受并不等同于 Guest 消费；需独立 Guest 观测证明。
- 复现 case 如遇到一次性/状态未知请求，不自动重试或覆盖收据。
