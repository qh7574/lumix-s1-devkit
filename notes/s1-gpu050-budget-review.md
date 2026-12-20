# GPU050 有限事件预算候选审阅记录

日期：2026-12-18。状态：**用户已通过明确选项授权 GPU050 / explore-138 使用固定1024 events / 600秒、一次性4,259,840-byte读取预算；该授权不扩展到进一步增加预算。** 原候选准备提交为 `e24bcc0`，获授权后按同一入口 SHA 启动新盘138。

## 目的与已知阻塞

GPU049 的全新盘 `explore-137` 使用原 512-event/600s 配置，自然将地区索引从 1 推进到 2。保存地区所需的第二次 CENTER 按下沿尚未发送。`CheckedCenter._set_released(False)` 在发边沿前要求至少 48 个事件；event 493 时全局上限只剩 19 个，因此安全预检以 `insufficient CENTER observation budget` 停止。局部 256-event 窗口仍有空间。更早的 scan/filter、router/handler、GPU submit/step 和身份/输入/渲染检查都有实际用途。独立预算审阅没有发现可以删除而不削弱已有门的停点。

137 严格 PNG 仍为时区设置提示，没有地区保存、日期或拍摄 HUD。预算停止不是 GPU fault 或 600 秒 timeout。即使扩大到 1024 events，也不保证进入日期/HUD/MENU，更不保证在 600 秒内完成。

## 候选固定边界

- 探测器使用冻结的 GPU049 binary，SHA256 `d92313b338a775405a3160805255ed75d1fad11d1fd63039618da373d5dccfed`；不产生新 GPU binary。
- GPU049 runner SHA256 `04e2788a01b87d6770298f1a320309670ece8f1ad0c0d53be285592582b87b3b`；native window runner SHA256 `5b3938d2687bbe2bae81e09eea11f3bce94146f5522bc421e1718815e04e0c90`。
- 候选入口 [gpu050_probe.py](../tools/s1_explore/gpu050_probe.py) SHA256 `acc076477f359b155570dc0623329df2e5f84c13e407de8c8837fa3b7b975c83`；一次性 budget adapter [gpu050_budget.py](../tools/s1_explore/gpu050_budget.py) SHA256 `afdf8679f22b3f9e6250a3927357cda46aa5315d3cc906f0c862f2d2c82b39e9`。
- 固定 global limit 为 1024 events 与 600 seconds。600 秒计时沿用原生 runner 时序，在 configure 和父输入摘要完成后开始；不能描述成整个 Python 进程的 wall-clock 上限。
- 保留既有 local CENTER 256 stop-event 窗口、48-event press preflight、128 scan-tick held bound、原输入释放/readback、GPU 渲染、039 帧读取及 identity gates。047→044→039 observer 链只各出现一次，不增加第二个观察层。
- 单个既有 GPU044 `ObjectReader` 仅在未读取前初始化一次：`65,536 + 4,096 × 1,024 = 4,259,840` bytes。4,096 是总量推导，不是每 event 新配额。读取仍递减同一预算，保留地址、对齐、范围、单次最大 256 bytes 和 short-read 检查；save 不 refill，重初始化、二次 configure 和失败后 retry 均拒绝。
- 不修改原生 `main`、`run`、GPU049 二进制、Guest 状态或历史 case。私有 main 只替换一个顶层 512 cap 常量及对应帮助文本；私有 run 保留原代码，只在独立 globals 中包裹 `save_json` 记录预算。候选入口默认拒绝执行；`--activate-reviewed-budget` 只是执行开关，**不代表用户授权**，事件和时间上限也不可由 CLI 覆盖。
- 使用新编号 `explore-138` 和独立新盘；该目录在本候选准备时不存在。只在收到明确用户授权后才可执行。

## 验证记录

离线回归 [test_gpu050_budget.py](../tools/s1_explore/test_gpu050_budget.py) SHA256 `0a12de53f2b423b93ae88d47e99fcf13a9724ae9c5193a6a4747cd16b9701828`，根进程复跑 19 项，全部通过（0.071 秒）。覆盖精确对象预算耗尽且 save 不 refill、原 GPU044 512 全局值不变、所有原 reader 准入门、真实 044 initializer code/closure 保留、1024/600 私有 main 合法边界、禁止 CLI 扩容、失败 configure 不可 retry，以及 manifest 预算字段。测试 fail-fast 拦截外部进程、父 configure、dependencies 和 verify_inputs；私有 main 用 synthetic run 与 signal，不会调用真实 runner。

只读实际配置审计结果：[gpu050-actual-audit.json](../_scratch/s1-explore/gpu050-actual-audit.json)，SHA256 `fe39d5c534f2c6bbf6384438d65a6536abbf537efaf1df7f35b65fb849347a64`。以真实 `inputs()`、`configure()` 审计 1530 pins 和 1444 个去重文件 SHA，结果 `ok=true`、退出码 0、blocked process attempts 0、未启动 VM。确认冻结 QEMU/plugin 与真实 035 dependency closure、唯一 047→044→039 MRO、原 initializer code 和 `__class__`/native closure、只有副本 `MAX_EVENTS` 从 512 变为 1024（原模块仍为 512）、原 reader 类型、native `main/run` 身份及代码不变、私有函数边界和 second configure 拒绝。审计脚本 [audit_gpu050_actual.py](../_scratch/s1-explore/audit_gpu050_actual.py) 只存在于忽略的 scratch 中，不属于提交源文件。

独立只读审阅为 **0 blocker / 0 major / 2 minor**。第一，候选 `self` digest 是当前运行时 pin，不是独立审批摘要；本记录冻结并提交实际入口 SHA，供用户明确批准。第二，中间 `Observer.save` 仍由原始 native `save_json` 输出，不一定带 GPU050 标记；manifest 和实际 GPU044 budget ledger 数值始终准确，final report 会加入候选摘要。不要只凭中间行缺少 GPU050 标记推断 cap 未扩展。

## 授权后的下一动作

只有用户明确同意例外后，才可在空闲 `vm.lock` 下以新鲜盘运行 `explore-138`，使用本记录中冻结的 GPU050 入口 SHA、1024 events、600 秒和一次性 4,259,840-byte reader budget。运行前再次检查 HEAD、干净候选 SHA、case 不存在、VM lock 空闲并通过 inputs/configure；保留完整身份、输入、渲染、预算和帧门。启动命令需含 `--activate-reviewed-budget`，该开关本身不是授权。不可复用137或在 HUD 前继续提高 cap，也不可宣称此配置必达 HUD。

HUD、自然 MENU 打开/返回、返回后的 128 个不同 RAW ticks、第二块独立新盘完整复现仍未取得。物理 MENU 的输入映射也尚未闭合；本候选不尝试菜单键。

## 获授权后的实际138结果

本候选只启动一次，实际清单SHA `57ae43c9fe6fdcac8bcff1a4e885e329ce685d55b2c3550fa1337584c7e66cde`。第二CENTER已自然到地区handler（event524），event550因新pair140/job4的GPU path_edges/8192拒绝停止。报告SHA `842ff8cdff1641ede3e8d94b97975041bfbee0eb6c1433767ede22cbca49fac6`，实际对象budget used94928/remaining4164912/refillfalse，全局余474events。失败原因不是1024/600预算。未取得地区保存完成、日期或HUD；QEMU已退出、盘和证据封存。详细记录在当前进度与探索笔记中。原授权不扩展为进一步提高预算。
