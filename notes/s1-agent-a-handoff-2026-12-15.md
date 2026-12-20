# S1 原厂启动探索 A 线交接任务书 · 2026-12-15

## 任务与权限

唯一工作区为 Ubuntu-24.04 的 /home/qh7574/projects/S1，用户 qh7574，main。B 线暂停。首要交付是用原厂逻辑从时区提示进入地区、日期和时钟设置，再进入可交互的拍摄 HUD。先争取一张同轮的地区地图新图和输入消费证据。只读参考正式验收，不启动 actual45、不改 B 或冻结文件、不碰实体机、不跑第三方固件、不 push。保留继承 dirty。每个实质安全点用 flock _scratch/s1-coordination/git-write.lock git commit --only -m "..." -- 明确路径，提交后继续。普通技术方案、测试、创建新探索 case、操作自己已确认归属的 VM 均已获授权。

## 接手顺序

1. 读 AGENTS.md、notes/s1-wsl-workspace.md、此文结尾的本轮结果。检查 git log、git --no-optional-locks status、pgrep -a -x qemu-system-arm、lslocks、_scratch/s1-coordination/agent-a-status.json。先看最新 case 回执，旧状态文件可能滞后。不得并发控制同一 VM、重放旧请求或覆盖历史目录。若 011 仍在，先核对 /proc 内 boot ID、启动 tick、父子关系、完整 argv 及对应 case。旧脚本中 PID 不得拿来直接发信号。
2. 打开 _scratch/s1-explore/monitor-011-01/ 的 driver.log、center.log、run.log 和同目录 driver.py、center_once.py、start.sh。再看 _scratch/s1-explore/explore-011/ 下的 exploration-manifest.json、owner.log、guest/completed-*.json、guest/exploration-control/receipts/ 与 guest/rendered/。按 UI_STOP、UI_ROUTE、时钟和画面判断。未知结果保留，不重发。
3. 下一轮只在旧现场结束、无冲突后创建全新编号。011 的脚本仅作模板，将 driver、center_once 和 start 三个文件复制到新 monitor 目录，逐项更新 case、日志目录、boot ID 和身份校验，保留历史 actual43 的 001–007 来源及哈希比对。不要复制 claim 或回执。核对本轮实际 QEMU、镜像和 seed 摘要与上轮相符。用已有私有挂载包装器 sudo --preserve-env=WSL_DISTRO_NAME bash tools/s1_baseline/run-in-ext4.sh --as-user bash _scratch/s1-explore/monitor-新编号-01/start.sh。私有历史挂载是 ext4 别名，不访问宿主盘。start.sh 的 driver 持有 vm.lock，owner 3600 秒。先检查脚本中各上限和实际 PID，不单独再跑一份 runner。
4. 探索入口 tools/s1_explore/run_explore.py --ui-probe。普通启动仍有能力证明门槛，探索不需要事先证明按键有效。001–007 逐条等成功后进入探索通道，不发 008–010 正式请求。早期重型存储跟踪和 UI 已隔离。控制器只允许类型化请求，Enter down 已自带 finally 释放，不额外重复按。不得另连 GDB/QMP 或向客机注入任意代码。驱动成功后可能仍持有 VM 直至期限。不要清理其他进程。
5. 禁止写 guest PC、成功标记、时间有效位、按键队列、filter 或 RPC 结果。显示依赖旧 Cairo 镜像和显式测试 IRQ，画面不是原生 scanout。正式存储 G2 未评估，探索不计 PASS。遇到内置图形辅助边界应显式记录。不要为跑 UI 伪造正式 manifest 或能力包。

## 本轮已提交实现

- d11da1e、9d70a27 整合 A 的未提交修改，007 后独立 UI 探索、真实停点 helper 组合回归。修改前的补丁保存在 _scratch/s1-explore/pre007-inherited.patch。
- e11f89a 提前加载系统 NumPy。007 的 001 因 R2 路径变化拒绝，已按身份清理。008 以后多次成功。不要在加载期间大范围改动目录。
- 5776781 仅按住时观察 dispatcher，释放期间只找原厂扫描点，临时 guard 在 finally 恢复。
- f8b9b7f、0b7258b 关联低电平、raw 及分发。009 首次观察 raw=16；010 首个分发 (0x0f03002d,0) 非 CENTER。CPU0 的采样与 CPU2 的 raw 变化可相隔一个 tick。仅匹配 (0x0f000002,7) 才记 CENTER。保留 16 tick 和 256 事件上限。测试命令为 python3 -B tools/s1_explore/test_explore_control.py 和 python3 -B tools/s1_explore/test_outer_budget_adapter.py。不要把模拟测试当真实输入消费。

## 安全点 · 011 完成首次 Set，下一步从地区选择开始

北京时间 2026-12-15 10:17 核验。运行源码 main@0b7258b。001–007 全部成功。三个独立 JSON 回执均为 ok，队列为空。已停止自动按键，未提交第 4 条，未启动 012。

| 请求 | 同一 VM 的原始证据 |
|---|---|
| explore-000001 | tick 2765，scene 0x1001 / modal 0x23f，route 1，clock_valid 0000 |
| explore-000002 | 按下前 tick 2791。CPU2 tick 2796 收到非目标 (0x0f03002d,0)，tick 2797 命中 0x49be76 (0x0f000002,7)。日志有 0x2bd8b0。tick 2808 和 2812 GPIO=16、raw=logical=0，route 32 |
| explore-000003 | tick 2812，scene 0x70db / modal 0，route 32，handler 6430211，clock_valid 0000 |

场景与历史地区选择一致，尚无地区地图新帧。只有原时区 frame-0000.png。未单独观测到 0x49b8d2 和 handler 入口，不声称完整 handler 跟踪。未完成时间保存、HUD、交互返回或正式 PASS。

### 现场优先

owner 的 3600 秒上限预计北京时间 11:09 左右到期，届时 runner 会终止自己进程组。现场可能已过期，必须重查。交接时 flock 70038 → driver 70041 → runner 70042 → launcher 70114 → QEMU 70115。出生 tick 及匹配项见 monitor-011-01/center.log 开头，boot ID 见同目录 center_once.py。一次性监控 70039 已退出。不要重跑 start.sh 或 center_once.py。WSL 查询偶有 0x8007274c，只重查状态，勿复发请求。

若原链、boot ID、进程出生 tick、路径、锁、回执和空队列均符合，可以先通过已运行 owner 的类型化接口读取一次新快照。仅在 000004 未使用且无其他提交者时执行：

    python3 -B tools/s1_explore/submit.py --case explore-011 --timeout 60 --request-id explore-000004 --explore-op snapshot

核对之后若仍为 0x70db / route 32 且释放完毕，研究已有地区 Set 路径。已授权在此探索 VM 用未用过的新请求号进行一次正常确认，随后另取新快照，禁止盲发连按。检查默认地区，记录本次探索选择。命令格式为 --explore-op key --key enter --down。不能把通用 QMP 方向键当已验证的相机输入。不要用裸 continue 跑过图形停点。现有控制器不能热更新。

### 后续验收顺序

1. 优先补原厂地区画面。参考 _scratch/boot-baseline-20261206-v1/g3_setup_runtime.py 的 frame_cycle、LCD 消费及 next_swap。若现有操作无法产出新图，在新 case 增加有界的类型化采帧操作，保留真实绘制和测试 IRQ 记录，不向旧 VM 注入脚本。
2. 确认地区后追踪 modal 0x0e、时钟 scene 2、日期编辑、保存确认 0x9c。以现场为准。若输入被过滤，先对照同一次 router、filter、route、handler 和 mask 写入。不要因历史阻塞就假定本次相同。
3. HUD 要求同轮 scene 0x1001 / modal 0、clock_valid 0100、exit_reason 0、flag1e 00 和新画面。再验证菜单、返回、128 个不同扫描 tick、新工作盘复现。完成后交原审核者决定 B 线恢复时机。

### 交接时证据 SHA256

- explore-000001.json b0e1313c6ef03687d2c6fe9994af1d3df086533cfdd71228059126e25f0215c0
- explore-000002.json f1709b4995324f952e90203f46ed57ef34e5a557e16cd22598150646bc156076
- explore-000003.json 9b491253c1dc39e8afd2b5cf7933f7c0e433bcd989c5be0a677f7ddf584977cc
- frame-0000.png 3af92d84dacbdd1280910d28608a8a7493f61332242bfcb7338dbc58f5e8eead
- exploration-manifest.json 56b96e3099c97afcbac47367de9663bb5caf2ddc37f5547644aab1871b9065a4
