# GPU051 modal-14 CENTER pre-press 离线候选审阅

更新时间：2026-12-18。来源为已封存的 GPU051 / explore-139，不能据此重跑旧 case。

## 事实

139 在地区索引变为2、mirror `0200` 后进入 `modal=14`。第二次 CENTER 前，保护器保存的最后四个候选 UI 停点为：

| event | kind | tick |
| ---: | --- | ---: |
| 726 | scan | 2091 |
| 746 | scan | 2118 |
| 766 | scan_complete | 2135 |
| 768 | scan | 2139 |

相邻 event 间隔为 `20,20,2`，只统计 `scan` 停点时 tick 为 `2091,2118,2139`、间隔为 `27,21`。各停点的 route 为32、handler为 `0x621e03`、selector为 `0x70db`、modal为14、lcd为4、pending为0；gpio释放位存在，raw/logical/ADC ladder 均为0，输入 gate 允许，事务空闲。

`gpu_probe.CheckedCenter._set_released(False)` 在 `quiet_scans()` 返回 false 后抛出 `unsafe CENTER pre-press scan cadence or state`，因此没有发送 CENTER 按下沿。

## 最小候选方向

将 `quiet_scans()` 中相邻 event 必须严格 `+2` 改为正向且不超过64的 event 窗口，保留以下所有门：

1. 每个停点仍必须是允许的 `scan` 或 `scan_complete` 类型，并与调用方的 kind 序列一致。
2. 每个停点仍必须通过对应的 `ready()`，且 gpio 释放位存在、raw/logical 均为0。
3. 至少保留两个 scan tick，并保持相邻 scan tick 为正向且不超过64的窗口；event 也必须正向且不超过64。
4. `_set_released()` 仍要求最后一个 UI 停点的 event 等于当前 owner event。
5. 现有 CENTER 48-event 预算门、held bound、nested tick/event 上限和 GPU fault 拒绝保持不变。

这会把 139 的 `20,20,2` event 间隔纳入有限窗口，同时保留 tick 和状态门，不会发送 guest 状态或伪造输入。当前候选已落到 [gpu_probe.py](../tools/s1_explore/gpu_probe.py) 的 `quiet_scans()`；没有运行测试或 VM。随后用封存139的真实四个停点做只读回放核对，候选返回 true，状态门全部通过，scan tick 间隔为 `27,21`。回放证据已保存为 [_scratch/s1-explore/review-139-gpu051/sealed-cadence-replay.json](../_scratch/s1-explore/review-139-gpu051/sealed-cadence-replay.json)，SHA `3cb079fb01dde6ab7ebfc42154b7d597c1d2a5fcaf2acf664f04a0efe87ba39f`；对应封存清单已更新为 [_scratch/s1-explore/review-139-gpu051/manifest.json](../_scratch/s1-explore/review-139-gpu051/manifest.json)，当前文件SHA `b4bd132a5423a27accdf296e31ddc0e627a0e90af725ddb41f885051174fb60c`。该回放只调用主机侧保护器，`guest_input_sent=false`，不构成新的 Guest 执行或 GUI 成功证据。

## 需要的新授权

若要把该方向实现为新的运行入口，需要先审阅测试语义，再由用户明确授权新的独立 case。139 已封存，不重跑；任何新 VM、预算变化、guard 调整或生产源修改均不由本文件授权。
