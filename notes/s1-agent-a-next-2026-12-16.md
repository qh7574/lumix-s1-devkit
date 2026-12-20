# Agent A 接管任务 · 2026-12-16

你负责 S1 原厂冷启动探索。第一目标是在一块全新工作盘上，通过原厂设置进入可交互拍摄 HUD，取得同轮、可复查的帧与输入证据。后续目标是建立能评价第三方固件的原厂对照。Agent B 和正式验收暂缓。

## 从这里出发

仅使用 WSL Ubuntu-24.04 的 /home/qh7574/projects/S1，普通用户 qh7574、main。先读 AGENTS.md、notes/s1-wsl-workspace.md、notes/s1-exploration-progress.md 末尾及当前 git status，核实最新 case 和 VM 锁。2026-12-16 源码检查点 c4c4b76，测试修正 0fdab2d。备份已完成，无需访问外部磁盘、同步或推送。不要回退 HEAD。更新 _scratch/s1-coordination/agent-a-status.json 前先核实其归属和实时状态。

explore-065 使用 _scratch/s1-explore/device-build-001/gpu-017 和 gpu-017-sources，实际来源看 build.json。不要误用 tools/s1_explore/s1_gpu.c 代替该冻结版本。原入口 gpu_probe.py 的参数为 --offscreen-batch21-diagnostics --center --center-modal --center-modal-leaf --event-cap 512 --total-seconds 600。新版本用独立变体、收据、摘要和参数，不沿用旧二进制认证。

已观察到 batch20 的时区页、CENTER key 7 到达 modal leaf 473，dispatcher handled，route 32、modal 0，clock_valid 0000，释放 tick 788 和 832。batch21 共 31 个 job，仅 3 drawn，28 个 backing 读取在 payload 前被模型拒绝，27 个唯一范围。未发布该批，尚不清楚下一画面。G2 未评估。

## 立即执行

1. 以现有 trace、描述符和模型读路径定位 batch21。优先实现适用于同类纹理的受限读取。核实对象归属、活跃映射、格式、宽高、步幅、溢出、实际可读 RAM、源目标重叠及资源上限。排除 MMIO、越界和不明映射。观察到的 [0x09eaea00,0x09fd2200) 只是线索，禁止整段放行。若缺证据，做一次针对缺口的最小动态观测。不得硬编码 job 成功或强发 IRQ。
2. 用少量正负例验证后立即构建 GPU-018 或下一个未占用编号，在新 case explore-066 或下一空号实跑。检查首个失败 job、实际读取、完成条件、写回读回、原厂 swap 和按键后新帧。若仍阻塞，保留失败现场并针对首个实际差异继续下一轮。若 batch21 与页面进展无因果关系，转查原厂路由、扫描和后续提交，不追求无关 GPU 功能全覆盖。
3. 用原厂输入路径逐步完成地区、日期时间和确认，记录按下、消费、释放、状态变化及画面。确认 clock_valid、实际 HUD、菜单变化和返回三帧，返回后收集至少 128 个不同原始 scan tick。在独立新盘复现，记录来源 SHA、运行参数、结果和差异。区分 Guest 帧缓冲与物理 LCD。探索不计正式 PASS，不能拼接不同 case 或替代 G2。

## 已授权与边界

授权在项目内安全读写、自行选择实现、受限设备读取、正常 guest 执行与单步、离线测试、隔离构建、独立盘连续新 case、唯一 owner 控制、本人进程正常收尾和按路径本地提交。依赖兼容别名时使用项目既有 run-in-ext4.sh。每个有效节点记录证据路径、提交、简报后继续，不为常规实现、预算选择和下一轮询问，不用文档或审计轮次代替实际启动。仅在需要凭据、不可逆操作、证据归属冲突或确无安全可行路径时暂停并说明原因。

单 VM，检查锁及 PID 身份，异常未知不重发。保留旧 case、冻结源、原始输入和他人修改。禁止改 guest PC、标志、事件队列或保存状态来伪造进度。无实体操作、第三方固件、正式 actual、推送、分支或 worktree。按项目锁协议只提交本人路径。最终报告给出最远实机型 guest 状态、关键帧、尚未验证项、提交和现场状态。
