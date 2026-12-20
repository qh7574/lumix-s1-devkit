# S1 工作区索引

[当前进度](../CURRENT.md) · [路线图](../ROADMAP.md) · [WSL 操作说明](s1-wsl-workspace.md)

## 按任务查找

| 主题 | 查阅入口 |
| --- | --- |
| 图形、输入与原厂启动 | [探索记录](s1-exploration-progress.md) · [显示与输入核查](s1-display-input-audit-2026-12-15.md) · [GPU 来源](s1-native-gpu-model-reuse-audit.md) |
| GPU 版本追溯 | [029–030](s1-gpu029-gpu030-execution.md) · [031–038](s1-gpu031-038-source-checkpoint-2026-12-17.md) · [040 构建](../tools/s1_explore/build_gpu040.py) |
| RTOS 板级模型 | [拆分设计](s1-rtos-split-design-2026-12-04.md) · [机型配置](s1-rtos-profile-2026-12-04.md) |
| 存储与 PCIe | [AXI 修复](s1-pcie-axi-repair-2026-12-05.md) · [配置窗口](s1-pcie-config-window-2026-12-05.md) |
| 正式验收与历史问题 | [正式记录](s1-boot-baseline-results-2026-12-06.md) · [B 线进度](s1-acceptance-progress.md) · [预算诊断](s1-budget-rpc-offline-2026-12-09.md) |

## 代表性现场

路径相对工作区根的 `_scratch/s1-explore/`。只读查看 `native-manifest.json`、`native-observation.json`、`vm/qemu-trace.log` 和原图。早期采集格式可能不同。相同序号的批次在不同运行中不一定对应同一画面。

| 现场 | 可回答的问题 |
| --- | --- |
| 005、051、063–065 | 时区参考帧、离屏纹理与原厂 CENTER 分发 |
| 067、070、075 | [地图帧](../_scratch/s1-explore/explore-067/guest-21-89411800.png)、方向电平、原厂路由 |
| 084、086、088、089、091、092 | 日期编辑、累计扫描与固定面停画，不能当作菜单返回后稳定证据 |
| 109、111、112 | [地区控件](../_scratch/s1-explore/explore-109/guest-31-89411800.png)、第 4 批混合空作业回归与恢复 |
| 123、124 | 第 40 批发布、41 拒绝与帧回读 E14 |
| 125、126 | [125 画面](../_scratch/s1-explore/explore-125/guest-40-89411800.png) · [126 画面](../_scratch/s1-explore/explore-126/guest-40-89411800.png) · [126 日志](../_scratch/s1-explore/explore-126/vm/qemu-trace.log) |

## 旧任务与保留策略

历史指令按阶段查阅：[首次交接](s1-agent-a-handoff-2026-12-15.md)、[输入与首次设置](s1-agent-a-next-2026-12-16.md)、[连续显示](s1-agent-a-display-2026-12-16.md)、[混合批次](s1-agent-a-gpu029-2026-12-17.md)、[帧采集与资源复用](s1-agent-a-batch41-hud-2026-12-17.md)。这些文件保留原文，不应按日期逐份重新执行。旧 GUI、framebuffer 示例、cleanup 和早期构建器仅用于追溯，不代替当前入口。

2026-12-17 整理前基点为 b3e8ac9。原始改动、旧分支引用和关联信息保存在本地 `_scratch/s1-coordination/organize-20261217/`。其中 main-before.bundle 为整理前 Git 分支包，before.tar.gz 与 inventory.json 记录工作区前像，worktree-meta.tar.gz 和 old-worktree-files.json 用于核对旧树。它们不含全部运行环境，不可替代整机备份。

旧 `_scratch/worktrees/s1-rtos-split/` 现为原地历史目录，原提交 68d58c9。不要在其中运行 Git 写操作，Git 会向上发现主仓库。旧分支 s1-explore-preflight-fixture 和 s1-v22-agentb-integration 的提交已经进入 main。未移动冻结依赖、清理原始输入或回收历史盘。任何后续清理应先检查路径及哈希依赖并验证恢复。
