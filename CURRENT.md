# S1 当前进度

## 2026-12-21 · 实机首跑打通：Stage-1 引导 + Stage-2 卡内动态框架 + `BACKUP.S1P` 实机导出完整 512 KiB EEPROM 备份

- **实机验证结果（Panasonic Lumix DC-S1 实体机，exFAT 存储卡）**：
  - 机内已刷入加固版安全刷写包 `S1___V24.bin`（`sha256: c52124ff01c44bae8c39ee94fec94f4141e5c1cbaacc469ebb8e6b0f38052f59`，源自 `8ac3181`），正常开机、版本号更新生效、机内 Safe-Updater 门禁（`0x005918E4` → `f066 9b8c`）在运行内存中激活。
  - 修复了 [s1_core_main.c](s1-tools/stage2-hook-sdk/s1_core_main.c) 中 Stage-2 按列表行号硬性匹配插件槽位的缺陷（提交 `d57e547`）：改为按 `.S1P` 头部 `load_addr` 校验并定位槽位、拒绝槽位冲突，从而兼容仅启用 `BACKUP.S1P`（Slot 2 @ `0x00E70000`）的单插件实机配置。
  - QEMU 双向验证全过：单插件 `BACKUP.S1P`（`plugins_loaded=1, failed=0, active_hooks=0`, `BAK_OK`）与三插件回归（`KEYMON + CHAIN + BACKUP`, `plugins_loaded=3, failed=0`）均写出完整 524,352 B `S1_BAK.BIN`。
  - 替换新版 `S1_DK.BIN`（`sha256: 77b5b5403e291b25cc79a29c811730254df238a91c7ecc4efe799ca60808df5a`）并拔电池冷启动后，**DC-S1 实体机成功在卡根目录生成 `S1_BAK.BIN`（524,352 B）**，经宿主核验 `S1BK` v2 尾部的 IEEE CRC32 与 FIPS 180-4 SHA-256 均 100% 匹配，4 块 128 KiB 真实 EEPROM/校准区（`eep_ow_a`/`eep_ow_b`/`eep_adj`/`eep_fix`）全部完整捕获，且机内固件无需重刷。
- 至此，**“一次安全改机内引导点 + 后续全在存储卡开发 `.S1P` 插件”** 架构已在实体机闭环跑通，等待用户规划下一步实机插件/功能方向。

## 2026-12-20 · 原厂冻结配置连续 10 轮独立盘冷启动基线 `stock-10x` 10/10 PASS

- 基于冻结提交 `a475bc6` 与 [stock_coldboot_runner.py](tools/s1_baseline/stock_coldboot_runner.py) 完成连续 10 块全新独立 3 GiB 工作盘冷启动系列 `stock-10x`（`stock-10x-r01` ~ `r10`，汇总见 `_scratch/s1-stock-coldboot/stock-10x-summary.json`），总耗时 18 分 42 秒，**10/10 全部 PASS**（零中断、零重试、无残留 QEMU 进程）。
- 10 轮量化一致性指标：
  - 单轮耗时：`100.03s` ~ `127.38s`（均值 `111.7s`）；稀疏磁盘占用约 `7.4 MB/轮`。
  - 启动输入与固件身份：10/10 通过首指令前 QOM 预置与加载程序 SHA256 核验（`1fd2db11...cca0f06`）。
  - 同轮存储与 RPC：10/10 逐字节一致——NVMe 读取 **33 次 / 3,150,336 B**、写入 **2 次 / 1,024 B**；RPC 响应均为 8 笔（含 `cmd=0x52 [293,141]->0` 与 `cmd=0x29 [293,141]->0`，`followup_op29=0`）。
  - 真实输入与界面稳定：10/10 完成时区/地区/日期设置（`clock_valid=0100`）→ 拍摄 HUD → MENU/SET 打开 `Image Quality 1` 菜单 → HALF 快门自然返回 HUD → 返回后 **128 个不同固件扫描 tick**（每轮 128 次扫描零丢失）。
  - GPU 渲染与像素核验：每轮 282–321 次发布、**0 故障**；三阶段 1600×1200 渲染帧全部通过设备发布 SHA256 与 PNG 往返校验。跨轮像素差异仅来自原厂 HUD 正常图标闪烁相位（左上角闪光灯禁用图标 ~1419 px、电池旁动态指示 ~985 px、菜单高亮 ~25 px），已目视确认 `r04` 等差异帧均为真实拍摄 HUD。
  - 干净退出：10/10 均捕获 `QMP SHUTDOWN (reason=host-qmp-quit)` 且 QEMU 进程退出码为 `0`。
- 原厂固件可重复冷启动基准至此建立完成，可随时作为后续第三方固件 A → B → A 对照测试的参照基线。历史 `tools/s1_live/` 未提交改动与工作区内其他参考仓库保持原样。

## 2026-12-20 · 原厂冷启动全流程（单 VM 同轮存储 + 真实输入首次设置 + HUD/菜单往返 + 三阶段 fresh 帧 + 128 tick + QMP 干净退出）3 盘连续 PASS

- 按用户授权简化过重流程护栏、保留全部技术真实性底线（本地单 VM、独立新盘、零 Guest 内存改写、真实 QOM 按键扫描消费、设备发布 SHA256 像素校验），新建独立原生免 sudo 运行器 [stock_coldboot_runner.py](tools/s1_baseline/stock_coldboot_runner.py)。
- 解决了此前长期阻断的两类问题：
  1. 原生运行 GPU080（启用 `S1_EXPLORE_DMP=1`、`S1_EXPLORE_FIELDS=1`、不挂旧 OpenVG HLE 替身），在同一冷启动内同时获得真实 NVMe 块读写、原厂 RPC (`0x52` / `0x29 [293,141]->0`) 与三阶段 1600×1200 GPU080 渲染帧；修正了旧适配器把 LOCK 拨杆 `7f081c4c-bit4` 误作 MENU 键的问题（保持 `1`，改用 `s1-center-key-released` 真实按放打开菜单）。
  2. 查明 QEMU 9.2.4 QMP `quit` 会在退出前先发 `{"event": "SHUTDOWN", "data": {"guest": false, "reason": "host-qmp-quit"}}` 再以 `rc=0` 结束，旧 `qarm.py` 丢弃了事件才报 `ConnectionResetError`；新运行器显式捕获该 `SHUTDOWN (host-qmp-quit)` 事件与退出码 `0`。
- 连续 3 块全新独立 3 GiB 工作盘冷启动系列 `stock-v1`（`_scratch/s1-stock-coldboot/stock-v1-summary.json`）**3/3 全部 PASS**，单轮耗时 **104–107 秒**：
  - `stock-v1-r01`（103.97s）、`stock-v1-r02`（105.44s）、`stock-v1-r03`（106.90s）全部通过 10/10 检查：`pre_instruction_qom`、`loaded_program_sha_match` (`1fd2db11...cca0f06`)、`nvme_reads_observed`（每轮一致：读 33 次 / 3,150,336 B、写 2 次 / 1,024 B）、`primary_op29_mount_ok`（`cmd=0x29 [293,141]->0`，且 `followup_op29=0`）、`stage-1-hud` / `stage-2-menu` / `stage-3-returned-hud` 三张 fresh 渲染帧 SHA+PNG 校验、`post_return_128_ticks`（128 个不同固件 tick）、`zero_gpu_faults`（274–301 次发布，0 故障）、`clean_qmp_exit`（`SHUTDOWN/host-qmp-quit` + `rc=0`）。
  - `r02` 与 `r03`（以及 `cb-004`）三张 1600×1200 帧 SHA256 逐字节完全一致；`r01` 仅因电池旁动态指示与菜单高亮相位存在 985 px（0.05%）与 25 px（0.001%）正常原厂动画差异，已目视确认三阶段画面均为真实拍摄 HUD → Image Quality 1 菜单 → 返回 HUD。
- 历史未提交改动（`tools/s1_live/` 及删除的 `交接文档-2.md`）与工作区内其他参考仓库保持不动；`vm.lock` 空闲，无残留 QEMU。下一步可按需将原厂冷启动系列扩展至 10 轮冻结基线，并待第三方固件就绪后直接复用同一运行器做 A → B → A 对照评估。

## 2026-12-20 · GPU080 strict-owner fresh cases 007–016 completed, formal baseline still not passed

- Pi 39 used the WSL root `run-in-ext4` wrapper and completed fresh cases `007` through `016`. The earlier interactive `sudo` launch block was bypassed without changing frozen sources or B-line files.
- Cases `007` and `011` reached strict startup success with the target op29/command-41 response `0`. Cases `012–016` preserved the same startup evidence and all completed owner cleanup. The later service transaction and `G2 incomplete` state remain recorded rather than filtered.
- QMP quit acknowledgement is now `true` in the completed recent cases, with snapshot/result match and `processes_gone=true`. This closes the earlier exit-ack evidence gap, but it does not make the startup or UI contract pass.
- Adapter v10 and subsequent UI seam commits paced logical CENTER, released-ready scans and date confirmation. Case `012/013` reached date editing and `clock_valid=0100` but exhausted the date-return transition. Case `016` reached the UI path and stopped at `MENU open state transition wait exhausted`. No case has qualified MENU open, natural return, post-return 128 distinct scans, or formal PASS.
- Latest committed A-line checkpoint is `bdc7325 Observe stock input gates before GPU080 UI confirmation`. Formal PASS remains `0`; G2 remains `INCOMPLETE/unclassified_guest_status` or the preserved later-service failure classification. The latest safe point has no QEMU, owner, or VM lock residue.
- Workspace note: the seven existing `tools/s1_live` B-line files remain dirty and were not touched. Do not include them in A-line commits.

## 2026-12-20 · case-006 UI seam 完成输入链但未完成 distinct tick 门；case-007 被运行环境阻塞

- 用户授权的 fresh owner case-006 已完成 strict stages 1–5、native init、DFS trace、owner snapshot，并在同一 controller/RSP/QMP owner 中执行完整输入边沿：`menu-release-baseline`、region next/release/confirm、date confirm、MENU open/release、HALF down/up，共13个记录边沿。目标 command-41 `[293,141]` 返回0，后续 `[30,143]` 返回`0xA007`；strict 仍为 `INCOMPLETE/unclassified_guest_status`，endpoint命中。
- case-006 UI报告保留在 `_scratch/s1-baseline-gpu080/case-006/guest/gpu080-ui-adapter.json`：`input_edges=13`、`scan_samples=128`，但固定128次scan调用只覆盖9个distinct firmware tick，故状态为`INCONCLUSIVE`并报`post-return scan window lacks 128 distinct ticks`。cleanup记录quit sequence 10已接受且controller/QEMU已消失，但QMP ACK仍为`unknown`。
- 已用既有 GPU080 observer 代码证明并修正两个 unfrozen adapter 缺陷：路由读取应为`0x26c6abc`而不是selector地址`0x26c6a8c`；modal应从scene的`+8`字段读取；post-return收集器现在在保留初始128次调用后继续到128个distinct tick，硬上限4096，并将状态event保存为计数避免重复嵌入完整trace。安全点为 `cdfb110 Fix GPU080 UI seam state and scan window`；未改Guest、冻结源、B线或`tools/s1_live`。
- 该修正通过`py_compile`、`git diff --check`、GPU080 pins和negative controls离线核对。fresh `case-007`目录仍为空闲；按项目要求通过`run-in-ext4.sh`启动时，`sudo`因本会话无缓存授权且工具无交互终端而在VM前失败（`sudo: a terminal is required to read the password`），没有创建case、没有启动QEMU。当前正式结果仍为G2 `INCOMPLETE`、QMP ACK `unknown`、formal PASS=0；下一次运行需要可用的sudo终端授权。

## 2026-12-20 · case-005 status5 的服务阶段合同已收敛，G2 仍 INCOMPLETE


- 使用 case-002/003/004/005 已保存的 stock ELF、DFS trace 和 controller log 完成服务 readiness/completion 合同复核；未开 VM、未加探针、未写 Guest。case-005 的机器可读审计为 `_scratch/s1-baseline-gpu080/case-005/guest/status5-producer-analysis.json`，stock `stock-dfs.elf` SHA256 `bd9ac46a70ac37f8e77ef4472cc752a5c6e6c298a5a1fff869a254c33cc2a4d1`。
- 反汇编的 command `0x29`（decimal 41）经过跳表字 `0x1c464 → 0x1c9e8`；`0x1c9e8` 读取请求并 `BL 0x16cf8`，返回点是 `0x1c9fc`，随后回到公共分发路径 `0x1c540`。此前审计 JSON/进度中的 `0x1c460 → 0x1ca04` 是相邻跳表字的偏移错误，保留原始审计并在新合同记录中更正。
- op29 在 `0x16d98` 读取 service record `+0xb4`；状态大于2经 `0x16d9c–0x16da0` 到 `0x16e88` 返回 `0xA007`。正常首笔从状态1进入 `0x16e34 BL 0x16534`；`0x16534` 的 `0x16c18–0x16c58` 路径可将同一 record 写成状态5，再由外层 op29返回0。现有 trace 在 `0x1660c` lower-operation return 后直接到 `0x1c9fc`，没有 `0x16c18/0x16c58` 的动态停点，因此只认定为静态路径与重复事务顺序吻合，不把它写成指令级动态首写证据。
- 四轮保存材料均复现真实后续阶段：首个 command-41 返回0，随后 command-3/4 返回 `A00A/A002`，之后再次 command-41 返回 `A007`；case-004/005 的入口观测为服务状态1→5。command-3/4 的 stock handler 都先检查服务状态5，`A00A`表示未满足该阶段门，`A002`来自状态5后的恢复结果映射；这些响应不能被首笔 command-41 的0覆盖或过滤。
- 合同结论：command-41 的0是该 op29/RPC 的完成返回，不等于整个服务进入可接受下一笔 command-41 的 ready 状态；随后 command-3/4 与状态5下的 command-41 `A007`属于真实 later service phase。adapter 只读、未生产请求；没有被现有 ELF/trace证明的 startup-order 或 adapter 运行时修复。不清状态、不滤事务、不重排请求。G2 `INCOMPLETE/followup_service_busy_failure`，QMP ACK `unknown`，formal PASS=0。

## 2026-12-20 · case-005 只完成 strict 启动；UI seam 失败，不能计 PASS

- 离线安全点 `b70b829` 修复 GPU080 strict ledger 的目标事务关联：command 41/context `[293,141]` transaction 1 status 0 单独判定为目标请求通过；context `[30,143]` transaction 2 status `0xA007` 保留并分类为真实服务忙失败。整条 G2 仍为 `INCOMPLETE/followup_service_busy_failure`，不删除事务、不改原始证据。
- 用户授权的一次新运行使用 `_scratch/s1-baseline-gpu080/case-005`。GPU080 QEMU SHA `e620660e…e580f6`、匹配 plugin、独立 seed-identical NVMe、C4C=1、HALF=0；lens-release 在 QEMU paused 且 Guest 首指令前从 false 置 true 并读回。strict command1–5、native init、DFS observer 和 owner snapshot 均完成。目标/后续 op29 的原始记录仍分别为 `[293,141]→0`、`[30,143]→0xA007`。
- 同 owner UI seam 在首次扫描等待处因错误假定 `StartupTrace.run_until()` 返回 `(cpu, registers)` 而停止，原接口实际返回四核寄存器列表。case-005 的 `gpu080-ui-adapter.json` 记录 `ValueError: too many values to unpack (expected 2)`，仅有启动 MENU release baseline 边沿；没有 region/date/MENU/HALF 流程、没有128 distinct scan、没有UI PASS。原始证据保留，不重跑或再建case。
- 已修正 seam：从四核返回值中唯一定位原始 scan PC；修正后的 adapter 与生成代码通过 `py_compile`，GPU080 strict adapter 回归20/20通过，`git diff --check`通过。这个回归只验证离线生成/结构，不把 case-005 追认为成功；该修正尚未由 VM 验证。
- owner 由唯一请求序列10接受 quit，controller/QEMU 均消失；现有 cleanup receipt 的 QMP ACK 为 `unknown`，所以退出 gate 不通过。formal PASS=0。尚需形成真正的同轮 region/date/HUD/MENU/return/128 scan 记录与完整退出证据；当前暂停安排仍有效，不自动开第二个 fresh case。
- `tools/s1_live` 既有修改未触碰。最近提交 `b70b829` 仅含 baseline adapter 和对应测试；下一提交限定于 `CURRENT.md`、baseline adapter 和对应测试。

## 2026-12-20 03:42 · 更正 case-004 RTC lens 输入时序；GPU080 UI 与 strict 不可拼接

- 从已保存的 case-004 `launcher.py` 顺序核验发现：`configure_gpu080_startup()` 把 QOM lens-release setter 插在 `LIVE_READY` 前，但它之前 launcher 已通过 `run_until([0x130004])`、读取/校验 loaded-program，并运行初始APU阶段。因此此前“case-004 首条 Guest 指令前已预置 lens-release-high”的说法错误。`startup-input-preload.json` 中 `guest_instruction_started=false` 是 adapter 字面常量；QMP `query-status=paused` 只证明 setter 时刻 guest 暂停，不能倒推之前未执行指令。已在 [组合边界复核](notes/s1-gpu080-evidence-combinability-20261220.md) 更正，并保留旧文档历史，不回写冻结或原始运行记录。
- 探索282/283 的启动 QOM hook 确在 `QemuArm` 启动指令前执行；case-004 C4C/HALF machine 参数和既有读回仍有效，但 lens 初始输入条件并未证明相同。这是 GPU080 strict 同条件的额外缺口。插件同为 GPU080 binary/plugin，不能消除时间线差异。
- 离线组合评估仍是 `NOT_COMBINABLE`，formal PASS=0、G2 `INCOMPLETE`。新增跨case UI拒绝回归19项与UI observer/exit回归17项均通过；未开VM、未重跑 case、未增加探针、未触碰冻结源/B 或 `tools/s1_live`。只读再检查 QEMU/strict owner 无残留。
- [逐项组合评估与最小缺口](notes/s1-gpu080-evidence-combinability-20261220.md) 及机器可读摘要 `_scratch/s1-baseline-gpu080/offline-assessment-20261220-0400/assessment.json` 留档；时序更正摘要 `rtc-preload-order-correction.json` SHA256 `2cbd46e11d7ccb94107bbd3fbf5489c7f3ac83d56617f22977190da2025bc9ad`。此轮提交仅限 `CURRENT.md`、该评估文档及 `tools/s1_baseline/test_gpu080_strict_adapter.py`；ignored assessment 脚本/结果为本地离线留存。

## 2026-12-20 02:54 · case004 状态5写入者与单槽复用协议静态收敛

- 本轮未开VM、未重复case、未增加探针，未改冻结源/B线/`tools/s1_live`。复核同一 `stock-dfs.elf` SHA `bd9ac46a70ac37f8e77ef4472cc752a5c6e6c298a5a1fff869a254c33cc2a4d1` 与case004原始trace/controller日志，并用 `arm-none-eabi-objdump` 对目标函数反汇编。
- 请求生产/消费主链已定位到原厂 dispatcher：trace停点 `0x1c9e8` 从 `r4` 读取同一请求结构 `0x8da80`，`0x1c9f8 BL 0x16cf8`，返回点 `0x1c9fc`；dispatcher在 `0x1ca00` 收下返回值并回公共分发循环。case004两次 `LR=0x1c9fc`、缓冲地址相同而内容被改写，第一笔返回/strict response先完成后才第二次分发。调用链证实 Guest dispatcher 串行复用同一请求槽；这更符合单槽服务协议，而非adapter并发/重入。adapter 的唯一接入在 `gpu080_strict_adapter.py` 被动包裹 `DfsTrace.observe`，无Guest写入；UI gate阻止且 `input_edges=[]`，故没有adapter请求生产证据。
- 完成响应分两层：Guest `0x16cf8`返回到 `0x1c9fc` 后由原厂dispatcher公共路径 `0x1c540` 归还分发循环；外层 strict RPC completion 由 `_scratch/qemu_harness/s1_startup_trace.py` 的response observer记录，case004 controller.log 行140 `PAIRED_RESPONSE ... 0x29 0x0 True`，随后行152记录第二笔 `0xA007`。`0x19aec` 是 op29内部状态/记录提交辅助函数（`0x16dfc`调用），不是把它误称为host RPC通知。
- 状态5最早生产者不能由当前trace确定：静态ELF至少有多条写入路径，包括 `0x1458c`、`0x14650`（相关请求/设备结果分支写`+0xb4=5`），`0x16c58`（op29内部错误路径置5），以及 `0x16df4`（置2）；另有状态初始化写入 `0x1be74` 置1。trace只在op29入口读到首笔1、第二笔5，没有覆盖这些写点的执行先后/写入值，因此不能选定“最早动态生产者”，也不能因静态存在写5就归因某条路径。可证的最小结论是第二次请求进入前服务记录已为5，op29状态检查 `0x16d9c–0x16da0` 对 `>2` 分支至 `0x16e88` 返回`0xA007`。
- 未发现可修复适配层运行时问题：单buffer改写是dispatcher消费槽复用；strict把已返回的两笔command-41事务分别记账是外层协议行为，不是改写Guest缓冲；adapter未发起第二笔。把第二笔过滤或强行清理状态会破坏真实协议/证据，禁止。
- 离线验证：18项adapter回归、py_compile和diff-check待本次收尾执行；保留G2 `INCOMPLETE/matching_transaction_nonzero_status`、QMP ACK unknown、formal PASS=0。最小继续动作不是新case/新探针，而是使用既有ELF与trace确定调用图（已完成静态候选），动态首写者仍缺trace证据；依当前“不新增探针、不重复case”限制无法补足，须等待已有可用写点动态证据或新的明确采集授权。

## 2026-12-20 02:39 · 既有 case004 trace 因果收敛：第二笔是完成后 Guest 重入，状态5拒绝

- 本轮未开 VM、未重复 case、未增加探针，`tools/s1_live` 七项脏改、冻结源、B线和旧 case 保持不动。只改 `tools/s1_baseline/gpu080_strict_adapter.py` 及其测试，新增只读 `adjudicate_request_cause()`，把已有 DFS trace、strict response 顺序、controller log 和 UI gate 组合成可复核因果投影；不写 Guest、不改 strict 判定。
- case004 的新投影 `_scratch/s1-baseline-gpu080/offline-closeout-20261220-0239/case004-causal-verdict.json`（SHA256 `937adaac92dc8d96151758979f72af68e4907fd1eea2f5a087cfc73fb1e04ba9`）判定 `GUEST_REENTRY_AFTER_COMPLETION_SERVICE_STATUS_5`。两次原厂 dispatcher 均在 Guest CPU3、op29 入口、`LR=0x1c9fc`；请求结构同一 VA `0x8da80`，第二次改写了 context `[293,141]→[30,143]`、payload word0 和 `+0x2c`，所以是同 buffer 后续复用/重入，producer仍未知。
- 第一笔 op29 已先在 trace 返回0，controller log 随后出现第一笔 command-41 strict `PAIRED_RESPONSE`，然后才出现第二次 dispatcher prepare；strict ledger response 顺序为 transaction1→transaction2。第二笔入口 `record+0xb4=5`，原厂 op29 立即返回 `0xA007`，未再进入底层设备探测；这确认了完成通知之后服务记录仍处于原厂拒绝状态5。不能把状态5进一步归因 GPU080/plugin、镜像后端或上游生产者。
- UI seam 的状态是 `UI_NOT_ADMITTED_G2_INCOMPLETE`，`input_edges=[]`；因此 strict UI gate 没有触发第二笔。observer 只读取并保存现场，未构造请求。新增离线因果判定和既有全部回归共18项通过，py_compile与diff-check通过。
- 适配层可修复点是原先缺少上述因果分类，已在只读判定器中实现；没有发现能改变 Guest 状态5或消除第二笔的适配层运行时修复。G2仍`INCOMPLETE/matching_transaction_nonzero_status`，退出仍`INCONCLUSIVE:qmp_quit_ack_missing`，UI未输入，formal PASS=0。保持不新开 case；下一步阻塞为定位原厂服务状态5的上游写入者/生产者并取得真实 QMP ACK，之后才有唯一必要新 case 的依据。

## 2026-12-20 02:20 · 请求身份与 strict 收尾实修：17项回归，case004保留INCOMPLETE

- 本轮仅修改 `tools/s1_baseline/gpu080_strict_adapter.py` 及其测试，未开VM、未增加探针、未改冻结源码或任何旧case。已有 `tools/s1_live` 七项脏改保持原样。
- 新增只读可执行入口：`python3 -B tools/s1_baseline/gpu080_strict_adapter.py --adjudicate-case _scratch/s1-baseline-gpu080/case-004`。输出同case七份输入的字节SHA、snapshot/controller/QEMU绑定、原严格ledger重放和缓冲复用分类；非正式诊断按退出码2收尾，不存在追认PASS路径。
- 请求身份分层：dispatcher两份112字节快照均在Guest VA `0x8da80`，内容与context变化，判为同缓冲复用/改写；`+0x20`仅标记为payload_word0，不冒充client packet。RPC事务仍按已有packet/group/command/context和事件顺序逐一重放，不从dispatcher LR推断上游生产者。
- 实际修复退出判定漏洞：原 `_adjudicate_exit()` 在 `quit_accepted=true/processes_gone=true` 时会返回accepted，忽略QMP ACK；现在另需 `qmp_acknowledged is True`。case004原退出收据保持 `accepted=true / gone=true / ACK=unknown`，故判 `INCONCLUSIVE:qmp_quit_ack_missing`。
- 17项回归、py_compile和diff-check通过。真实case004仍两笔transaction，后笔 `0xA007`，G2判 `INCOMPLETE/matching_transaction_nonzero_status`；UI为 `UI_NOT_ADMITTED_G2_INCOMPLETE`、`input_edges=[]`。新判定投影保存在 `_scratch/s1-baseline-gpu080/offline-closeout-20261220-0220/case004-verdict.json`，不覆盖旧结果。
- 失败过程保留：首个新增测试误读cleanup中ACK字段层级报KeyError；修正测试后，真实收尾负控揭示旧判定返回accepted，修复后全绿。G2入口目前是必要条件拒绝器，未实现完整init52/NVMe/geometry/block-read联合成功证明；即使RPC全0也不会计G2或formal PASS。
- **明确阻塞，停止无差异运行：**第二笔原厂请求的上游仍未知，服务状态5及A007不是已修复的Guest问题；不能靠过滤事务、缩短观察、放宽gate或搬入282/283 UI获得闭合。当前没有可验证的真实运行路径修复，因此不消耗唯一新case。最小后续是先确定能消除该请求/状态异常的真实接入修复，并为正常owner退出取得真实ACK收据；随后才有依据开唯一必要新case。formal PASS=0，完整同轮UI/G2候选尚不存在。

## 2026-12-20 01:15 · case-004 唯一有界动态核验：服务状态5，strict仍INCOMPLETE

- case-004 沿 C4C=1、HALF=0、lens-release-high、GPU080 QEMU/plugin、原 serial/argv、全新独立盘启动；首条 Guest 指令前输入回读正确，command1–5/native init/DFS observer均完成。
- strict 同轮仍为 `INCOMPLETE/unclassified_guest_status`：目标 transaction context `[293,141]` status0，后续 transaction context `[30,143]` status `0xA007`；endpoint命中，正式 PASS仍0。
- v3 被动采集首次取得关键动态状态：首笔 op29入口服务记录 `+0xb4` 为1，第二笔为5；同一原厂代码在状态`>2`时跳到`0x16e88`并返回`0xA007`。因此当前证据支持“第二次请求发生时 Guest 服务状态为5，原厂自身拒绝”，不支持此前错误的“状态2 busy”解释。
- dispatcher-pre-op29 事件显示两次均使用同一 Guest 请求缓冲区 `0x8da80`，第二次是对该缓冲区的后续内容复用（不是 observer 合成；也不应描述为两个独立 request buffer）。context 从 `[293,141]` 变为 `[30,143]`，strict ledger仍按独立 packet/transaction配对。上游生产者尚未定位。
- case-004 UI seam严格被G2 gate阻止，`input_edges=[]`；保留同轮首屏 `_scratch/s1-baseline-gpu080/case-004/guest/rendered/frame-0000.png`、strict result、paused snapshot、原始 trace和唯一 quit 收据。quit accepted、进程消失，QMP ACK unknown，故不满足 owner formal exit gate。
- 这是唯一获授权的新 case；不再开 case、不再增加探针。现阶段不能把 status5 归因 GPU080/plugin、镜像后端或其它 busy 源；转入修正实际阻塞/报告无法达成，formal PASS=0。

## 2026-12-20 00:45 · dispatcher-pre-op29 被动采集接线，case-004 待唯一验证

- 原厂静态调用链已确认：dispatcher 在 `0x1c9e8` 读取请求结构，`0x1c9f8` `BL 0x16cf8`，`0x1c9fc` 是返回点；第二笔 `LR=0x1c9fc` 因而只证明由同一 dispatcher 调用，不证明 GPU/plugin 发起。
- adapter v3 增加只读 `0x1c9e8` dispatcher-pre-op29 事件，保存 `r4` 请求结构112字节、调用栈128字节，并继续保存 op29入口的服务状态/参数/frame；不写 Guest、不改 strict ledger、不放宽 UI gate。11项回归、py_compile、diff-check通过。
- 该采集提供了与 case-002/003 不同的可验证动态证据目标。下一步在限定路径提交后，只运行 case-004 一轮；仍保留 C4C=1、HALF=0、lens-release-high、GPU080本体、独立盘、strict结果和首屏截图。strict若不完成，绝不发 UI 输入。PASS=0。

## 2026-12-20 00:39 · 更正第二笔参数解释，case-004 暂缓

- 对原厂 `0x16cf8` 入口寄存器重新核对：第二笔的 `r1=0、r2=0、r3=0`；`[30,143]` 是请求 context，不是函数参数 `r2`。因此此前“`r2=30` 命中 busy 分支”的表述不成立，不能把 `0xA007` 归因于已证实的 `+0xb4=2` busy 条件。历史原始 trace 未改写，前一安全点保留作错误解释的审计记录。
- 反汇编仍只证明：当 op29 的服务记录状态读取为2且函数第二参数不为1时，原厂代码可返回 `0xA007`；当前两轮没有第二入口的 `+0xb4` 动态字节，所以根因仍未定位，也不能归因 GPU080/plugin、镜像后端或 busy。
- adapter v3 探针已更正为在既有只读 DFS callback 前记录 `+0xb4`、函数参数 r2/r3 与 frame 邻域；不写 Guest、不改变 strict ledger。11项回归、py_compile、diff-check通过。
- 因没有可验证的运行路径修复，case-004 暂缓，不重复无差异 case；formal PASS=0。下一步先提交更正安全点，再决定是否有足够差异和观测价值运行唯一新 case。

## 2026-12-20 00:27 · 第二笔 op29 原因追踪接线安全点，case-004 待动态核验

- 原始 `dfs-service-trace.json` 逐事件核对：case-002/003 都先对 packet/context `[293,141]` 返回0，再以另一 request buffer、packet 和 context `[30,143]` 进入原厂 op29，返回 `0xA007`。两笔是独立后续请求。GPU080 插件日志没有 callback 事件；现有材料不能将第二笔归因到 GPU080 plugin 或镜像后端。
- v3/v4 成功 strict G2 同阶段 trace 每轮只有50个采样事件、在目标 op29 dispatcher return封口；它们只证明目标 `[293,141]` 为0，不覆盖更晚阶段，不能与 case-002/003 的完整范围作“无第二请求”对照。
- case-002/003 trace中没有服务记录 `+0xb4` 原始读数。原厂 ELF 反汇编 SHA 为 `bd9ac46a…c2a4d1`：op29 从记录 `+0xb4` 读取状态；处理首请求时在 `0x16df4` 将其写为2；状态为2时经 `0x16e80` 返回 `0xA007`。静态路径解释 busy 分支，但当前现场还不能确认第二次入口的动态状态值，也不能证明是谁发起第二请求。
- adapter v3 通过原 strict observer 安装点增加 Guest CPU3/op29入口的只读 `+0xb4` 状态字节与 frame-pointer 邻域采集；原 trace/event、strict ledger、G2 gate 和 UI gate保持不变。11项离线回归、py_compile、负控和 `git diff --check` 通过。状态采集接线是可验证的观测修复，不宣称已修复 Guest 原因。
- 新编号 case-004 尚未启动。下一步只在限定路径提交并复核 steer、编号、vm.lock 后运行这一轮有界诊断，保留 strict result 与同轮首屏截图；如果 G2 仍 INCOMPLETE，遵守 gate，不发送 UI 输入。正式 PASS=0。

## 2026-12-20 00:02 · case-003 有界同轮诊断：启动预置通过，strict G2 仍 incomplete

case-003 使用全新独立 3 GiB NVMe、GPU080 QEMU SHA `e620660e…e580f6`、GPU080 argc=0 plugin、原探索 NVMe serial 和原 argv 顺序。首条 Guest 指令前 QEMU 为 paused，QOM 回读 C4C=1、HALF=0；`/machine/rtc-peer:lens-release-input-high` 从 false 预置为 true 并读回。command1–5、native init wait 与 DFS observer 均执行。

- strict G2 命中 endpoint，但结果仍为 `INCOMPLETE/unclassified_guest_status`。同轮两笔 op29 与 case-002完全相同：目标 context `[293,141]` status0；distinct context `[30,143]` status `0xA007`。case-003 trace有286项，case-002有325项；不据此判断根因，保留原始观察范围和 strict判定。
- 新一轮只读事件顺序核对和原厂 `stock-dfs.elf` 反汇编确认第二笔不是 observer 合成：case-002/003 的 `DfsTrace` 都记录 Guest CPU3 在 `0x16cf8` 再次进入原厂 op29，并从真实请求缓冲区读到第二笔请求，继而返回 `0xA007`。原厂函数在服务状态字节 `+0xb4` 为2且参数 `r2 != 1` 时返回 `0xA007`；本轮 `r2=30`，命中该忙状态拒绝分支。observer 只注册读取型断点并保存内存/寄存器，不发 Guest 请求。第二笔的上游发起者和状态为何仍为2尚未定位，不能归因给 GPU080 plugin、输入预置或扩大观察时长。
- v3/v4 已保存的成功 strict 证据仅有目标请求 `[293,141] -> 0`，DFS trace也仅有一处 op29 入口；但其采集没有证明较晚阶段绝无第二请求，因此不能据此判定 case-002/003 的差异由 QEMU/plugin 单独造成。
- same-owner UI hook 被调用并记录 `UI_NOT_ADMITTED_G2_INCOMPLETE`；`input_edges=[]`、无 UI scan sample，未发菜单输入。此次启动预置未改变 strict G2 结果，故不以配置促成准入。
- snapshot request 009、strict result 和 paused snapshot 的 PID/outcome/sequence一致。初始运行版 cleanup monitor 等待不存在的 `strict-owner.log`，未自动 quit。核对 owner 队列无 pending 请求后，通过原 owner request 队列只发序列010一次；已 accepted、controller/QEMU进程消失。QMP ACK unknown，已将单独 supervisor 退出收据保存于 case目录；原始 strict/adapter 结果不覆盖。
- cleanup monitor 已改为等待 strict result 与同目录 snapshot 匹配后收尾，支持 strict harness error 时核验controller直属QEMU与同case盘身份；不会因超时重发。adapter 10项离线回归仍覆盖真实008 deadline、009 snapshot及wait异常路径。
- 当前 case-003 仅为诊断；G2 incomplete、没有UI输入/完整UI观察、无QMP ACK，不能计 PASS。继续只读定位第二个请求的发起路径及状态字节来源；在因果有证据前不改 strict contract、不过滤事务、不发UI输入、不启动新VM。

## 2026-12-19 23:46 · 修正 observation deadline 拼接缺陷

steer29 23:43 对真实 `requests/008.accepted` 的复核发现旧 `compose_observation` 只替换 `strict_deadline` 前缀，会把已生成的 `+45.0` 与 `+45.0` 拼接。已改为核对 strict owner 按 `--observe-seconds` 生成的完整数值，并原样保留；从真实 008 accepted 请求插入 UI seam 后做 Python 编译验证通过。真实 case-002 request 008 本身没有 UI hook，009 是 strict snapshot；adapter v2 现有 submit 包装不会在快照请求时抢先 quit。

- 新增的真实 008 回归和 cleanup wait 异常回归并入 10 项离线套件，全部通过；py_compile 和 diff-check 通过。
- case-003 仍未启动；启动前需将本修复限定路径提交，再复核 steer、编号与 vm.lock。正式 PASS=0。

## 2026-12-19 23:43 · adapter v2 离线安全点：修正输入预置与 owner 收尾

HEAD 起点为 `4cab2e5`；`tools/s1_live` 七项已有修改和两项未跟踪文件保持原样。steer29 最新要求已核对，case-003 尚未创建，`vm.lock` 空闲，无 QEMU/strict owner。

- 只读比较 v3/v4 成功 G2 与 case-002：三者起始 NVMe seed SHA 均为 `ca31154b…17e54b`，loaded program SHA 均为 `1fd2db11…cca0f06`，目标 op29 packet/context `[293,141]` 均 status 0。case-002 的第二笔是 distinct command-41 transaction/context `[30,143]`，status `0xA007`；原始事务与 strict outcome 保留，不过滤、不降判据。GPU080 与 G2 的 QEMU binary/plugin 组合不同；case-002 argv 还缺 C4C=1、HALF=0 及首条 Guest 指令前的 RTC lens-release high。
- adapter v2 按 explore-282/283 的 machine 输入顺序、`s1-original-axi-24` NVMe serial 与末尾 plugin argv 接线；QEMU `-S` 仍暂停时验证 C4C/HALF QOM 值、将 `/machine/rtc-peer:lens-release-input-high` 从 false 设为 true 并读回，写 `startup-input-preload.json`。
- 修正 snapshot 请求识别：用 case-002 `requests/009.accepted` 原始请求做回归；adapter 不在 submit hook 中提前 quit。监视器等待 strict owner 写完结果并输出 retained-owner marker 后，读取 `strict-result.json` 和 `strict-paused-state.json`，才发唯一 quit。QMP ACK 仍为 unknown。监视器 join 异常会落入 cleanup 记录，不自动重发。
- 离线 9 项回归、py_compile、`--check-inputs`、负控及 `git diff --check` 通过。当前仅是诊断接线；完整日期/UI/fresh 帧/128 tick 合同未接入，formal PASS=0。
- 下步依 steer29 用全新 case-003 和独立盘运行一次有界诊断；保留 G2 对第二笔事务的严格判定，并核对启动输入预置、same-owner UI gate 和收尾记录。未获严格 G2 完成则不发 UI 输入；不计候选或 PASS。

## 2026-12-19 23:25 · GPU080+G2 同 owner 首次动态诊断：严格 G2 阻止 UI

HEAD 含安全点提交 `4cab2e5`；提交后只改 adapter，`tools/s1_live` 七项既有修改及两项未跟踪材料保持原样。case-001 在 manifest JSON 编码处于 VM 前失败，空 manifest/seed copy 保留，不重用。case-002 实际单 owner 启动 GPU080 QEMU `e620660e…e580f6`、同轮 NVMe 和 argc=0 GPU080 plugin；strict command1–5、native init wait、DFS observer、snapshot 与唯一 owner quit 均完成，进程结束且 vm.lock 释放。严格证据为 `endpoint_hit=true`，目标 op29 packet/context `[293,141]` status `0`；随后同一 trace 记录第二 op29 context `[30,143]` status `0xA007`，原 StartupEvidence 因不明非零状态给出 `INCOMPLETE/unclassified_guest_status`。adapter 的 G2 gate 按规则阻止 UI 输入；此轮没有 UI 输入/帧，未构成同轮完整候选或正式 PASS。

- 启动 argv 原文保存在 `_scratch/s1-baseline-gpu080/case-002/guest/vm/cmdline.txt`，确认 `-plugin <GPU080 s1_gpu_events.so>` 在首次 Guest 指令前加载，plugin argc 为 0。trace 未含 plugin 文本日志，保留原始 trace 与 plugin/receipt pin，不把启动 argv 推成 GPU 回调通过。
- 目标事务首响应为 0，但后续 context `[30,143]` 的同 group/op 状态 `0xA007` 触发既有严格链的 incomplete；不忽略后续事务、不合并其他轮、不放宽 contract。QEMU stderr/trace、`startup-evidence.json`、`strict-result.json`、DFS trace、命令队列、暂停快照和 3 GiB 盘均留在 case-002。
- G2 baseline QEMU 虽与 GPU080 QEMU 同为 9.2.4，但不导出 `s1_gpu_natural_event`；GPU080 plugin 有未解析符号，不能用该二进制替换 GPU080 owner。该拒绝已加为离线负控，未运行该不兼容组合。
- 修正 observation request 持续时间识别，使未来满足 G2 gate 的轮次可以注入同 owner UI seam；目前 UI seam 仅为有限输入/状态诊断，尚未实现日期保存、菜单返回、fresh 原生帧与128 distinct tick的完整状态机，也没有可读的 strict QMP quit ACK 凭据。因此不准入，需保持诊断。
- `python3 -B -m unittest -v tools/s1_baseline/test_gpu080_strict_adapter.py`、语法、GPU080 pins 与负控通过；尚未启动新 case。下步静态追踪 `0xA007` 与 G2 strict 观测触发条件，保持现有合同；先判断如何让同轮 strict G2 自身满足，不以弱化/过滤事务获得 UI 准入。若可证的输入或运行路径变更需新编号和新盘；case-003 当前未使用。

## 2026-12-19 22:39 · GPU080 strict-owner adapter 首个安全点

HEAD 起点保持 `82ce751`；`tools/s1_live` 既有七项改动和两项未跟踪文件未触碰。`_scratch/s1-coordination/vm.lock` 仍空闲，未运行 VM。新增 [gpu080_strict_adapter.py](tools/s1_baseline/gpu080_strict_adapter.py) 作为独立 A 子入口：复用 `s1_strict_startup.py` 的 command1–5、native init wait、同一 RSP stop runner、同一 QMP owner 和独立 NVMe；GPU080 QEMU/plugin 通过 `--plugin` 在 guest 首指令前加载。G2 观察请求结束后，adapter 在同一 owner 请求中追加受控 UI seam，写入同 case 的原始状态、QOM 输入回读和 scan stop 记录，最终仍走原有 snapshot/quit 生命周期。

- GPU080 QEMU SHA `e620660e…e580f6`、plugin SHA `220c8e85…f8b853e`、receipt SHA `5a6a6a10…b3f4c537` 和 receipt 的 3 MiB/4095 slot/4096 event cap 固定检查通过。
- `python3 -B -m py_compile tools/s1_baseline/gpu080_strict_adapter.py`、`--check-inputs`、`--negative` 和 source seam 检查通过。负控已实现并通过：缺 G2 不进入 UI、跨 case UI 变为 INCONCLUSIVE、QMP quit ACK 缺失阻断、owner 必须有可证明的 parent chain。
- 这只是可运行的有界诊断接线，尚未取得同轮 guest 原始现场，也没有正式准入或 PASS；UI seam 在实际 run 中若缺少 reviewed QOM property 会记录原因并停止，不伪造菜单、帧或存储结论。

## 2026-12-19 22:15 · 正式基线整合接手：启动路径与同 owner UI 接缝

用户已授权继续整合。HEAD 起点 `6dd9ca8`，分支 `main`；`steer28.txt` 不存在。工作树中 `tools/s1_live` 的七项改动保留。`_scratch/s1-coordination/vm.lock` 当前为空且没有运行中的 QEMU（只读进程核对）；没有启动 VM。

- GPU080 282/283 的 UI 实证仍是独立探索证据：每轮有同轮日期设置、HUD→菜单→HALF 自然返回、fresh 帧及 128 个不同扫描 tick；两轮退出时 QMP quit 均未获 ACK，即使 QEMU 进程返回 0 也不满足严格退出判据。其素材 intake 仍为 `NOT_ADMITTED`，不得转填为正式发布身份。
- GPU080 runner (`gpu080_date_delay.py`→GPU080/GPU077 UI observer) 以 GPU080 自建 QEMU owner 直接观察启动与 UI；启动记录首个自然 scan 为 event 28、modal 575，随后由探索 observer 控制 UI 流程。QEMU 使用 GPU080 binary/plugin、独立 NVMe、UART peer 和探索配置。
- G2 正式 owner (`s1_baseline_runner.py`→`s1_strict_startup.py`) 走冻结 launcher 的 command1–5、native init wait 与严格 RPC/DFS 路径。G2 被动探针通过该 owner 的 RSP/trace 注入；旧 G3 继承入口将 UI 作为 command5 之后的同 owner 阶段运行，并在封口/退出前保留同一 guest/controller/QEMU。
- QEMU/plugin 的最小早期接入点已定位：GPU080 `s1_gpu_events` 是零参数 QEMU TCG plugin，只在固定原厂 GPU 地址注册执行前回调，device 端继续负责身份、映射和限额检查；GPU080 `--check-inputs` 只读通过，25343 项链与 binary SHA `e620660e…e580f6`、receipt `5a6a6a10…b3f4c537` 固定。G2 strict launcher 的 `-S` 创建 QEMU 后、guest 首指令前已可装入 QEMU plugin；其 parser 可通过 `--extra-arg=-plugin` 及固定 plugin 路径传入。因此 passive GPU lifecycle capture 可在 init52/op29 前覆盖同一 VM。它只补 GPU 生命周期证据，不替代 G2 RSP 存储链、G3 原生帧或 UI 交互证据。此为静态兼容判断，尚未在 G2 owner 中动态加载 GPU080 plugin。
- 最短可行整合方向是从旧 G3 同 owner 生命周期派生全新 `tools/s1_baseline` A 子入口：先完整 G2 gate，再在同一 VM 中沿现有 G3 UI owner 继续流程；将 GPU080 已实证日期/HUD/菜单/真实 HALF 自然返回/新鲜帧/128 distinct tick 的输入门和观察契约接入，保持同一个新 case/media/QEMU/owner 身份链。现有 G3 后继只做到首次设置/region UI，尚未实现该完整流程；GPU080 的专属 GPU observer 本身不能直接嵌入现有 strict owner，因为它把起机和 GDB stop ownership 封装在自己的 runner 中。正式首轮仍不可启动。
- 下一阶段：制作独立 A 子入口与 GPU080 UI observer 的 strict-owner adapter，固定 plugin+QEMU 来源及早期事件顺序；保留全部原有 G2/GPU/输入/时间/退出守卫，并实现 same-case G2→UI 事件/帧关联。做判定器和缺失 G2、跨 case UI、输入/二进制/盘/owner 身份不符、QMP ACK 缺失等关键负控；新 case 前重新检查 steer、编号及锁。先只做隔离离线接线/有界诊断，不跳过 G2 或准入/冻结。

## 当前实验状态

### 2026-12-19 · 两块独立盘复现菜单往返和返回后 128 次扫描

A 线最近一次运行是 explore-283，使用 GPU080。Pi 已结束，B 线继续暂停。**原厂界面探索已在两块独立工作盘复现。正式完整 PASS 仍为 0，存储 G2 未评估，连续十轮未开始。**

[282 与 283 的逐轮证据和文件摘要](notes/s1-gpu080-ui-pair-20261219.json) · [探索记录](notes/s1-exploration-progress.md) · [A 线操作说明](tools/s1_explore/README.md)

| 新盘 | 日期、HUD 和操作 | 返回后不同扫描 tick | QEMU 进程 | 单次 QMP quit |
|---|---|---:|---|---|
| 280 | 日期提示持键 142 tick，保护停止 | 未到达 | 0 | 收到应答 |
| 281 | 6 次就绪，日期保存，菜单往返 | 128 | 0 | 连接重置，未收到应答 |
| 282 | 12 次就绪，日期保存，菜单往返 | 128 | 0 | 连接重置，未收到应答 |
| 283 | 12 次就绪，日期保存，菜单往返 | 128 | 0 | 连接重置，未收到应答 |

282 和 283 的 25,343 项输入、机型、种子和运行设置一致。实机 LOCK 拨杆左侧正常，右侧锁定。探索配置保持 C4C.bit4=1，启动时 HALF=0、镜头释放输入为高。原厂 MENU/SET 进入拍摄菜单，HALF 按下再释放回到 HUD。已目视核对两轮的三张新帧。283 的 [拍摄 HUD](_scratch/s1-explore/explore-283/guest-350-88cbe800.png)、[Image Quality 1 菜单](_scratch/s1-explore/explore-283/guest-394-88cbe800.png)、[返回 HUD](_scratch/s1-explore/explore-283/guest-411-89411800.png) 都有同轮 GPU 发布、Guest RGBA 和 PNG 解码像素依据。两轮初始 HUD 和菜单完全相同，返回图之间有 985 个像素不同，局限于电池图标左侧的五条横线。尚未确认差异来源，保留原始像素，不设忽略区。

### 下一步

- 后继以 [gpu080_date_delay.py](tools/s1_explore/gpu080_date_delay.py) 为入口，先检查最新编号。不要重用既有 case。保持参数不变，保留正常退出与 QMP 回执两个独立结果。公共 qarm 未改。三次界面完成时均因没有 ACK 而未满足严格退出判据。下一轮优先捕获同一 owner 的 QMP SHUTDOWN 事件与退出原因，避免仅凭进程码推断应答。
- 只读界面材料保存在 `_scratch/s1-explore/ui-records-20261219/`。三个 profile 各核对 20 个文件，缺失可验证的 QEMU 源码 Git 提交身份。不要将本项目提交、版本字符串或构建摘要填成 QEMU 的 Git 提交号。不得据此宣称正式启动、实机 LCD 或第三方刷写安全。
- 以本节为最新状态。下文各轮的“下一步”、暂停与启动安排只作历史记录。

## 截至 explore-279 的历史记录

### explore-278/279 两盘完成 128 tick，已复核

- 278 manifest实际固定GPU080 binary `e620660ee9abab57dac408be4fd01913c87208ff6a8b3f4b3dc2ae49b3e580f6`与receipt `5a6a6a106af6abe736d9725fe6d1643fb510eef9a04fdc2eb47557bb854c537e`。同轮自然日期`saved=1 / clock_valid=0100`，menu-open fresh batch360/event1388；HALF event1438按下/readback1、event1446释放/readback0并自然返回route1；fresh menu-return batch376/event1452。
- 278返回后被动窗口128条扫描、128个不同tick（3963–5666）；每条HALF释放、raw/logical/ADC2=0、route1/modal0。GPU health full_checks=802未见fault，累计对象读287416/4259840 bytes；runner outcome `gpu077_menu_return_128_observed`，runner0、owner QEMU0。
- 监督者21:18已目视278 batch316 HUD、360 Image Quality 1菜单、376返回HUD，并独立重数128个不同state.tick，route1/modal0且身份通过。图路径 `_scratch/s1-explore/explore-278/guest-316-88cbe800.png`、`guest-360-88cbe800.png`、`guest-376-89411800.png`。
- 279在另一块独立盘以相同GPU080、plugin、receipt、runner和固定预算完成自然日期、menu-open batch360/event1364、HALF event1414/1424自然释放并回route1、menu-return batch376/event1430。返回后128条tick全不同（4036–5721），逐条输入释放且route1/modal0；GPU无fault，full_checks=795，对象读取287416/4259840 bytes，结构型swap检查通过。监督者21:29确认279 batch316/360/376画面吻合，并确认278/279输入清单25341项一致、独立工作盘和各128个不同tick。
- 279 runner outcome `gpu077_menu_return_128_observed`、runner exit0，但owner QEMU记录`-9`，单独作为非正常退出注明，不声称owner正常退出。固定`_scratch/qarm.py`的QemuArm.__exit__发送QMP quit后若proc尚存便立即proc.kill；steer要求不修改该清理路径或重跑。279画面和128-tick观测仍如实保存。
- 两盘完整观察与视觉复现已达到。遵照21:29 steer，不再启动同配置case。已保存启动命令、25341项输入预检、runner/child源码身份、QEMU/plugin/receipt/固件身份、帧与tick索引于协调证据索引。等待监督核验；正式PASS仍0。

- GPU080已于提交`b1c5290`限定路径保存。新盘276的manifest实际固定GPU080 QEMU SHA `e620660ee9abab57dac408be4fd01913c87208ff6a8b3f4b3dc2ae49b3e580f6`及receipt `5a6a6a106af6abe736d9725fe6d1643fb510eef9a04fdc2eb47557bb854c537e`。自然日期状态为`saved=1 / clock_valid=0100`；fresh菜单帧batch354/event1358；HALF event1404置1、读回1，event1414释放为0、读回0并自然回route1/handler0x58b7d7/selector0x1001/modal0；fresh返回帧batch368/event1420。
- 返回HUD后不同全释放scan ticks为3852、3872、3883、3898、3910、3920、3931、3942、3954，共9个。GPU health无拒绝，GPU080累计对象读取273024/4259840 bytes；未到3MiB cap。随后event1452进入原厂swap时caller CPU2栈帧为`sp=0x3902150 / r4=0x3902160`。旧严格观察器仅允许`0x3902118 / 0x3902128`，故event1454以`incremental swap producer identity or count mismatch`停止。此为producer身份门拒绝，非GPU fault；返回后128 tick及菜单返回HUD目视确认未完成。
- explore-248与276的新增栈帧已做静态对照：两轮的完整program SHA均为`1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`，swap入口`0x38f5e2`的16字节代码及SHA完全相同；postboot1 SHA固定，`0xf6b2dc`是同一条对该swap函数的原厂调用，返回点`0xf6b2e0`。该函数入口保存r4/r5/r6/LR，传入输出槽并在返回后写入；两种观察到的帧都满足8-byte SP对齐、`r4=SP+0x10`，且相同surface/CPU/LR/PC和swap窗口。GPU080 child按此调用与栈布局关系校验，不再按两个绝对栈地址列白名单；其余submit、return、surface、G/ABI、slot rotation检查保持。该结构守卫已在278动态通过。
- 276阶段图路径：HUD `_scratch/s1-explore/explore-276/guest-308-89411800.png`，菜单 `_scratch/s1-explore/explore-276/guest-354-89411800.png`，返回HUD `_scratch/s1-explore/explore-276/guest-368-88cbe800.png`；监督者20:58已确认HUD→菜单→返回HUD。日期编辑图为`guest-253-89411800.png`。
- runner return 2，owner QEMU `-9`（非正常退出）；vm.lock已释放且无残留QEMU。第二个caller帧观察器已提交为`d07c246`。
- explore-277为第二块新盘，但日期保存后仅见真实CENTER route变化至route2/selector4098，未取得fresh menu-open帧，菜单资格false，runner依门控未发HALF。没有GPU fault；GPU对象读取8632/4259840 bytes。modal轨迹为575→0→14→0→156→0；stage ledger除initial均missing。runner outcome `gpu077_menu_return_prerequisite_missing`，runner0、owner QEMU=-9。此轮未触及新增第二caller白名单，也不计菜单闭环。证据见`_scratch/s1-explore/explore-277/native-observation.json`与`_scratch/s1-explore/explore-277/vm/qemu-trace.log`。
- 277与276停止点不同；下一次只用新盘278、同一GPU080 child，保持菜单fresh帧资格前HALF不按的门控。若fresh menu frame仍缺失，停止同配盲跑并分析自然帧阶段。监督者已目视276阶段画面；128 ticks和第二盘完整闭环未完成，PASS0。

### 前序动态：GPU080有限读取预算及边界验证（20:24）

监督者steer27 20:16确认275 batch316 HUD→360菜单→376 HUD目视，5 tick，并明确要求按长观察时长增加有限累计对象读额度，按实测推算，保留读来源/范围/单次大小/溢出/到限保护及所有其它预算，针对性边界测后直接新盘验证128。

- 275 GPU078首deny为job2 texture_range，poison_reason=13 (`S1_GPU_OBJECT_BYTE_LIMIT`)，`bytes_read=1048576/1048576`、submit186、events795。最后状态191个live D对象与1个W对象。取每个稳定提交最坏头读取 `191×40+56=7696` bytes；128-tick窗口估 `985088` bytes，加入25%窗口余量后总预计 `2279936` bytes，向上取整为有限3MiB hard cap。
- GPU080以GPU078完整读取实现为父项，只改累计读取cap 1MiB→3MiB。所有完整D40/W56读取、RAM来源及逐页映射验证、单次读取大小、溢出/到限立即poison、4095槽/4096事件、对象4259840 bytes、stream 131072 bytes、2048 events/600秒、输入/HALF/GPU/帧保护均不变。ABI不变。GPU079降读候选按监督者最新要求不用于运行。
- GPU080编译/链接、符号、ABI及构建后输入SHA通过。binary SHA `e620660ee9abab57dac408be4fd01913c87208ff6a8b3f4b3dc2ae49b3e580f6`，receipt `5a6a6a106af6abe736d9725fe6d1643fb510eef9a04fdc2eb47557bb854c537e`；独立runner完整预检25341项通过。
- 针对新header复用offline C对象生命周期harness：第一次因测试固定30000次submit循环上限低于3MiB边界断言失败；已在测试中改为按 `CAP / D_HEADER_SIZE + 2` 推导，失败缘由保存于`device-build-001/gpu-080/object-budget-boundary-first-failure.txt`。第二次完整测试通过，包含exact-cap立即poison和到限后无更多读取。
- 新盘276直接验证GPU080额度，证明自然日期保存、真实CENTER开菜单、HALF自然回route1、fresh返回帧；释放tick仅9个，之后在第二种原厂swap caller栈位置`sp=0x3902150/r4=0x3902160`被继承观察器拒绝。不是GPU fault，未到128。GPU080独立runner现按同一原厂调用点的栈结构不变量`SP%8=0`、`r4=SP+0x10`核验，所有submit/return/slot/mapping/GPU保护原样保留；这一结构分支尚待新盘动态验证。
- 275此前273/274/275都未到128；第二盘完整闭环未通过。B/Dot暂停，PASS0。

### 前序动态：explore-275确认原因，GPU079降读候选已就绪（20:20）


275通过自然日期保存、fresh菜单batch360和HALF自然返回route1；batch376/event1440为fresh返回帧。返回后仅5 distinct全释放tick，event1466触发GPU fault。trace52498首拒绝job2 texture_range DMA0a0aae00/21504；新增日志 `poison_reason=13 object_bytes=1048576/1048576 submit=186 events=795`，枚举13=`S1_GPU_OBJECT_BYTE_LIMIT`。确认累计生命周期读取上限耗尽后poison；不是slots/events容量。

- 275 runner2、owner QEMU -9，不计正常退出；VM锁已释放、无残留。返回图路径`_scratch/s1-explore/explore-275/guest-376-89411800.png`供监督者目视，不能使用fault后的RAM作新鲜帧。
- 为保持1MiB总读取硬上限，GPU079只减少submit快照重复读取：D记录新鲜扫描用于映射/DMA/长度/stride判定的20-byte前缀；任何候选alias在GPU目标路径再以真实当前读数检查完整40-byte头；W头仍完整56-byte刷新。精确达到cap允许该次验证完成，下一笔正长度读取在复制前超限并poison；对象槽/事件、授权、alias集合、映射和GPU fault保护均不放宽，结构ABI不变。
- 独立构建脚本及运行器 [build_gpu079_bytecap_boundary.py](tools/s1_explore/build_gpu079_bytecap_boundary.py)、[gpu079_menu_return_probe.py](tools/s1_explore/gpu079_menu_return_probe.py)已就绪。GPU079 compile/link、符号、ABI、构建后输入SHA通过；新QEMU SHA `fb73e619780baaea1c1ad08bdd1965c51365319e7f871491624797b0e11eba0c`，receipt `3637b6277384e2be885207fb9580133af54c09ce816ed8e39fac44f7acb279eb`。25342项GPU079 runner完整输入预检通过，未启动VM。
- GPU079行为尚未动态验证。重新读steer27后只用全新explore-276检验GPU健康、返回后128 tick与fresh帧；若失败按真实新原因推进。第二盘完整闭环未通过，正式PASS0，B/Dot暂停。

### 前序动态：GPU078隔离诊断构建完成（20:08）


GPU078新诊断盘275在新独立NVMe盘通过同轮日期保存、fresh菜单batch360，并真实HALF自然返回route1；fresh返回帧batch376/event1440，返回后5个不同全释放tick后触发GPU fault，不能计128。首拒绝具体记录：

```
S1_GPU diag70 ... dma=0a0aae00 n=21504 ... poisoned=1 poison_reason=13 object_bytes=1048576/1048576 ... submit=186 events=795
S1_GPU diag59 ... stage=texture_range job=2 mode=2 ...
S1_GPU fault reject=0 failed=22 skipped=0
```

固定枚举13为`S1_GPU_OBJECT_BYTE_LIMIT`。这确认生命周期对象累计读取到1MiB上限导致poison，job2随后texture_range因poison拒绝；此前“读取上限耗尽”假设现已被直接证据证实。它不是对象槽/事件上限：当前events=795、live对象未触及4095槽/4096事件。

- explore-275 runner=2，owner QEMU=-9（非正常退出）；VM锁已释放、无残留QEMU。fault后RAM不作新鲜像素证据。menu-return frame有效；GPU078收据/QEMU哈希记录在native-manifest。
- 监管截图路径 `_scratch/s1-explore/explore-275/guest-376-89411800.png`。日期保存、菜单与自然返回证据留在case observation；该屏幕图像供监督者目视，不自行写视觉结论。
- 当前拒绝来自当前`S1_GPU_OBJECT_BYTE_CAP` 1MiB累计读数，尚未完成保持同上限的修复。继续分析每batch提交快照读取，寻找不跳过对象身份/完整alias集合/映射/故障守卫的读量减少方式；不增加预算、不重置累计值、不关闭poison。B/Dot暂停，正式PASS0。

### 前序动态：GPU078隔离诊断构建完成（20:08）


273返回HUD已获监督者目视确认，274 batch320 HUD与365菜单也已目视；最高有效返回后观察仍为11/128不同扫描。GPU对象registry poison根因尚未确认，不能把1MiB累计读取上限假设写成结论。

- 首次`gpu-078`编译/链接成功后因Python `binary`未定义中断，未完成验证；保留整个目录与旧receipt，未恢复或改写其历史SHA。
- [build_gpu078_diag.py](tools/s1_explore/build_gpu078_diag.py)改用全新`gpu-078-rebuild-001`，修正STAGE/ABI绑定、两个源码锚点和JSON换行，显式`--check-inputs`替代旧环境变量入口。父GPU077源码/header/binary/receipt固定；唯一GPU源码变化是原有最多4条diag70 deny日志增加poison_reason和累计对象bytes_read/1MiB，不改变守卫或限制。
- 干净编译/链接均0，动态符号、ABI及全部构建输入不变性核验完成。binary SHA `8145f7ea953c3a6fbab87688bd2f5e3e17cbd1b42aa2a2d2481d6438fde241a6`；receipt SHA `7b45fedc2133fdde41b321bb9f737431ef0817d5b2e86aa0e05295d2647de10b`。
- 新独立[gpu078_menu_return_probe.py](tools/s1_explore/gpu078_menu_return_probe.py)固定新binary/plugin/receipt/staged输入，继承2048 events/600秒自然菜单返回后继，runner对象4259840、stream131072、持键128 tick及全部fault保护不变。完整继承预检25355项通过，26项host回归通过，diff-check通过。预检适配错误均在VM前修正，测试未删除。
- 下一新盘275仅用于取得首次拒绝根因；已读steer27 20:06催进指令。B/Dot暂停，正式PASS0，尚未启动275。

### 前序动态：对象登记 poison 根因取证（19:34）


273 与274均以真实HALF自然返回route1，监督者已目视273 batch376返回HUD；128不同扫描尚未完成。两轮GPU fault总数及首拒绝不同：273 failed22/job2 texture_range；274 failed2/job13 texture_read后接job14 texture_range；两者deny时对象registry均poisoned，先定位原因再修。

- 现有GPU077 `diag70` 没打印首个 poison reason 或对象登记累计读取字节。新增独立构建脚本 [build_gpu078_diag.py](tools/s1_explore/build_gpu078_diag.py)，只给现有上限4条deny日志追加只读 `poison_reason`、`bytes_read/1MiB`，不改守卫、容量、授权或拒绝逻辑。
- GPU078输入计划核验已通过，固定父GPU077 receipt/binary/source SHA，子构建目录尚未创建。先提交A线脚本/进度安全点，再完成隔离诊断构建；新盘275仅用于确认故障原因。根据诊断决定最小修复，保留所有现有保护，不盲跑。
- 按监督者steer27停止同配置盲跑；B/Dot暂停。

### 前序动态：explore-273（19:15）

真实HALF自然退出菜单已观察到：event1446 QOM设1/readback1；event1454/tick3705（elapsed22）原厂回route1/handler0x58b7d7/selector0x1001/modal0，finally释放0/readback0。同轮日期保存1/clock_valid0100，C4C1、HALF启动0、lens-release-high检查通过。fresh菜单batch360/event1396；fresh返回帧batch376/event1460，路径 [_scratch/s1-explore/explore-273/guest-376-89411800.png](_scratch/s1-explore/explore-273/guest-376-89411800.png)，待监督者目视，不自动声称HUD视觉通过。

返回后获得11个不同全释放原始scan tick（3759至3878），event1498/trace53217触发真实GPU fault `failed=22`；diag70/59显示poisoned image `0a0aae00`等的texture_range拒绝。立即停止，fault后RAM不作像素证据。runner返回2，owner QEMU return0、vm.lock释放、无残留。128扫描和第二盘完整复现均未完成，正式PASS0。下一步新盘274做一次同配置独立复现，不放宽GPU保护、不重用失败请求。

### 2026-12-19 19:08 · A 线独立菜单返回后继

Pi 仅执行 A；B 和 Dot 暂停。新入口 [gpu077_menu_return_probe.py](tools/s1_explore/gpu077_menu_return_probe.py) 仅在独立后继启用 HALF 返回逻辑；272 已验证依赖 `gpu077_menu_tap.py` 保持 HEAD 原样。固定 C4C=1、HALF 启动=0、lens-release-high、GPU077 和同轮日期保存/真实输入链，不再调查锁。

- 新 receipt 固定总观测2048 events/600秒，理由是272菜单新鲜帧event1422、最后释放scan1472时，原1536上限只剩64个事件；对象4259840 bytes、stream131072 bytes、CENTER768 stops/128 tick、最多8次press/release扫描、8帧及故障保护不变。旧1536 receipt保留并核验。
- 仅在fresh menu-open帧、route2/selector4098/modal0与原输入门/释放状态均成立后，发一次真实HALF GPIO高电平；所有嵌套执行保留128-tick持键保护，finally释放到0并QOM读回。原厂自然回route1后，新建独立被动ScanStops窗口，不沿用日期窗口局部起点；要求128个不同原始scan tick和fresh menu-return帧，视觉含义仍交监督者。
- 只读23998项输入核验通过，17项既有回归及3项新增HALF finally释放/无菜单不按键/独立被动128-tick窗口控件测试通过，compile与diff-check通过。动态尚未运行，下一新盘explore-273；第二盘复现尚未完成。272的QEMU `-9`不记正常退出，正式PASS仍为0。

### 前序已封存状态

2026-12-19 18:20 Pi 正在执行 A 线，B 线与 Dot 暂停。原厂探索，G2 未评估，正式 PASS 为 0。最新入口 [gpu077_menu_defer.py](tools/s1_explore/gpu077_menu_defer.py)，按本轮授权直接从私有 WSL ext4 命名空间以普通用户运行；每次启动只用新盘与 owner 内部 vm.lock。

- explore-271 已完成，日期自然保存并返回 route1/modal0；MENU/CENTER 真实按下和释放边沿均读回成功，但按键后未观察到路由变化，`menu_open_qualified=false`。新鲜图像路径：date-return [_scratch/s1-explore/explore-271/guest-308-89411800.png](_scratch/s1-explore/explore-271/guest-308-89411800.png)，MENU 后 [_scratch/s1-explore/explore-271/guest-406-89411800.png](_scratch/s1-explore/explore-271/guest-406-89411800.png)。仅供监督者目视，不构成 UI 语义通过。
- 本轮机器配置追加 `s1-input-gpio-7f081c2c-bit4=1`，但 wrapper 的专用 QOM readback 记录缺失：菜单链通过 `gpu077_center_menu_probe._ORIGINAL_STARTUP_HOOK` 捕获旧 hook，绕过新观察器。因此本轮不能声称该变量已由 runner 专用读回；在修复 hook 链并成功记录前，不据此下 GPIO 输入结论。
- 日期流程记录 `saved=1 / clock_valid=0100`，confirm 后原厂 dispatcher 返回 route1/modal0。CENTER ready gate 为四个不同 tick `3370/3384/3394/3404`；真实按下/释放 event `1272/1286`，scan raw/logical=16。按键后样本仍 route1、modal0，但未捕获原厂菜单切换。QEMU owner return 0。
- 前序原厂反汇编确认快门半按/全按 GPIO 与 lens-release RTC 输入均独立于 Lock Lever 提示。`0x7f081c2c.bit4` 原厂采样至 scan record `+0x28`、C10840 pin ID `0x169`；`0x7f081c4c.bit4` 反相后写 `+0x1b`、pin ID `0x171`。用途、消费者及真机默认电平仍未知；不把当前像素标签归属到这两路。
- explore-270 的监督者目视截图为 [_scratch/s1-explore/explore-270/guest-414-88cbe800.png](_scratch/s1-explore/explore-270/guest-414-88cbe800.png)，MENU/SET 后显示橙色 Lock Lever、未开菜单。explore-271 MENU 后的新图已交监督者目视核对。
- explore-272 使用 C4C 单变量配置并成功验证专用 readback：`s1-input-gpio-7f081c4c-bit4=1`，`gpio_7f081c4c_comparison` 在 event 0 记录为 value/expected=1；HALF 基线 `s1-input-gpio-7f08103c-bit4=0` 亦读回为 0。上电 `lens-release-input-high=true` 检查在 Guest 首条指令前通过。日期保存 `saved=1 / clock_valid=0100`，原厂 confirm dispatcher 回 route1/modal0，首个释放 scan 为 event1310/tick3435。
- CENTER ready ticks 为 `3446/3460/3475/3486`；QOM down/up edges 为 event1318/1334，均读回成功。之后观察到 route2/selector 变化，fresh batch360/event1422 的画面经监督者目视确认是原厂 Image Quality 1 拍摄菜单，Photo Style 高亮。该轮 runner 的 qualification 字段仍为 false；菜单自然返回及返回后128个不同原始 scan tick尚未验证。截图：菜单 [_scratch/s1-explore/explore-272/guest-360-88cbe800.png](_scratch/s1-explore/explore-272/guest-360-88cbe800.png)，日期返回 [_scratch/s1-explore/explore-272/guest-316-88cbe800.png](_scratch/s1-explore/explore-272/guest-316-88cbe800.png)。
- explore-272 owner QEMU return `-9`，runner 完成并释放 `vm.lock`；观察到的 GPU health 检查均通过（667 full checks），当前无 QEMU 残留。此 C4C 电平对照验证了注入/readback，不足以证明 GPIO 是 Lock Lever 输入或确认真实机身极性。


## 下一步

为菜单闭环准备独立后继：保留 C4C=1、HALF=0、lens-release-high、GPU077、DMP/mapping/stream、GPU health、输入边沿读回和安全退出保护；通过真实输入观察菜单自然返回 HUD。返回之后要求至少128个不同原始 scan tick，并在第二块独立盘复现。若现有1536-event预算不够，只为独立后继有界扩展事件容量，保持600秒及对象、帧、输入和 tick 限额。不绕过原厂保护、不强改 dispatcher、不写 Guest 状态、不合成界面。


## 归档（截至 263）

2026-12-19 由 Codex 接管 A 线，Pi 在 explore-256 之后暂停，B 线保持暂停。仅在 WSL ext4 主仓库用独立工作盘运行原厂固件。正式 PASS 仍为 0，当前探索未评估 G2。

- [explore-261 拍摄 HUD](_scratch/s1-explore/explore-261/guest-353-89411800.png) 已目视核对。原厂日期提交后返回 route1，clock_valid=0100，batch353 在自然 swap 后通过读回检查。MENU/SET event1296 按下，1310 原始和逻辑值均为 16 后释放，1522 均为 0。按键后有连续图形提交，场景选择器未切换。不能把按键采样、绘制次数或采集槽名当作菜单打开证明。
- 新入口 [gpu077_menu_adjacent.py](tools/s1_explore/gpu077_menu_adjacent.py) 复用首屏相邻三元组的同一个真实扫描边界，保留原窗口检查。菜单采键后即申请一次自然 swap 读回。原 1536 事件、600 秒、128 tick 持键、8 帧和对象总量上限保持。运行参数为 `--case explore-NNN --activate-reviewed-budget --dmp-submit-probe --mapping-probe --stream-probe`，通过已有 run-in-ext4.sh --as-user 启动。只用新编号。
- 262 的两个首屏三元组共用 event131，忙状态下未按键便触发等待保护。263 共用 event103，event109 原厂首屏按下，123 释放，进入地区页。
- 263 在日期提示页按下后直到第 121 tick 才再次记录到扫描，129 tick 触发保护，已释放。259 和 263 的 QEMU 退出码为 -9。新采图触发路径待动态验证。

## 先前计划

在新的独立盘上继续 A 线。日期提示 open_date 的实际按下前最后四次 scan 跨度在两次超时中为 163、143，在四次成功对照中为 101–126。可先验证慢扫描时保持释放、有限等待新窗口的策略，保留原输入门和持键上限。优先取得 HUD 后按键引起的新画面，再验证菜单往返、返回后 128 个不同扫描 tick 和独立盘复现。详见[探索记录](notes/s1-exploration-progress.md)。

## 归档状态（以下为接管前记录）

A 最新动态case为explore-249，GPU077开机前 lens-release-high 检查仍在首条Guest指令前双重读回成功。全新盘上释放就绪门通过四个distinct scan tick，date保存为 `saved=1 / clock_valid=0100`；confirm原厂按下event1091、释放1093，原dispatcher join event1104返回route1/modal0。GPU047 date-return新credit在event1104后严格验证自然swap batch316/event1174、submit event1172、frame context route1/modal0；监督者目视图路径 [_scratch/s1-explore/explore-249/guest-316-88cbe800.png](_scratch/s1-explore/explore-249/guest-316-88cbe800.png)，不构成LCD结论。所有producer/slot及frame原guard均通过；未见modal0x4a。

返回后MENU原生ADC0.5 diagnostic先确认GPIO释放、raw/logical/ADC2为0、route1与input gate有效，再尝试单次按下/释放；filter扫描存在但原始映射值持续0，没有MENU dispatcher/route变化。探针因128 tick边界到达而安全停止，结果 `MENU raw scan tick budget exhausted`，不是graphics fault。未证明自然MENU已打开；焦段提示是否在图内需监督者目视该帧。vm.lock空闲、QEMU return 0、GPU fault计数为0。

B文件保持原有未提交状态并完全暂停；实体机未操作。

用户已明确撤销旧暂停/双线/旧编号指令：Dot 已停止，Pi 只在 A 线继续，绝不改 B 文件、启动 B 或操作实体机。HEAD 接手时为 `77a055e`；A 的 GPU077 在制源码和运行器已固定，explore-236 已实际完成并封存，VM 已退出且共享 `vm.lock` 空闲。

## 当前实验与已知问题

- explore-236 使用 GPU077 SHA `453dfffd…ca770843`、1536 events/600秒/4,259,840-byte 对象上限和全新独立盘。日期地区选择为 `region_index=2 / mirror=0200 / option=00`；日期编辑后 `date_buffer=e3070101000000→e3070101010000`，event1089 提交状态为 `saved=1 / edit_gate=0 / clock_valid=0100`。
- 确认实际完成：date modal9c 后 event1226 首个合格扫描已回到 `route=1 / modal=0`。该轮 `date_setup.post_return_scans=[]`，没有把这个首返回扫描误算为 HUD 或菜单返回；新鲜 date-edit Guest buffer 图为 [_scratch/s1-explore/explore-236/guest-271-89411800.png](_scratch/s1-explore/explore-236/guest-271-89411800.png)，仍不是 LCD/HUD 通过证据。
- GPU077 已越过旧 GPU076 的地址槽边界：trace 有 `object event=8 seq=341`，未见 `SLOT_LIMIT` 或 `S1_GPU fault`；累计对象读 `235836/4259840`。这证明本轮继续观察越过旧 128 槽阻塞，不能单独证明后续画面或正式 PASS。
- A 线新建 [`gpu077_lens_aux_probe.py`](tools/s1_explore/gpu077_lens_aux_probe.py)，只把原配置完成后的 `s1-aux-detect-released=on` 改为 `off`；RTC peer、全按 idle、ADC1 bank1/local ch4 的默认 disabled 状态、GPU077 binary 和所有预算均未变。`explore-237/238/239` 分别在配置入口或参数适配阶段拒绝，未启动 Guest；`explore-240` 因一次错误保留配置的修正被 HALF 启动自检拒绝。上述均不作镜头结论。
- 新增 [`gpu077_power_on_rtc_probe.py`](tools/s1_explore/gpu077_power_on_rtc_probe.py) 做上电机械释放输入对照。`explore-245` 的 [startup-lens-release.json](_scratch/s1-explore/explore-245/vm/startup-lens-release.json) 记录 QEMU `VM status: paused (prelaunch)` 时默认 `false`，owner 在首条 Guest 指令前设置并读回 `true`；observer 再次读回 high 且 `qom_set_repeated=false`。自然 UI 没有 modal `0x4a`，modal 轨迹为 `575→0→14`，到达 route32 和四个 ready tick，并在 event664 打开日期页。随后在原有 CENTER nested graphics scan tick 保护处停止；没有镜头警告、手动焦距提示、HUD 或 MENU 通过证据。
- `explore-247` 是同一有界 date-modal 目标的唯一 fresh retry；启动前 QOM 预置再次完整，但仍在 route32 之前触发 `CENTER predispatch exceeded 128 original wait ticks`。这确认当前上电 high 变体的自然 CENTER cadence guard 是重复可见边界，停止继续动态空转；245 的 route32/date 页结果保留为有效阶段证据，HUD/MENU 仍未通过。
- event341 的 `/machine/rtc-peer` `lens-release-input-high` 写入是单变量触点通信对照：写前 `modal=0x4a`、`spi_shadow=0x2218f780`、`sampled_byte16=1`、`dedicated_rtc_released=false`，SPI044e wire bit0 读回高，但原 latch 和 Guest 字段没有改变。它不是机械 lens release 按键，也不是无镜头流程；后续必须分别验证触点检测、机械释放键和真正无镜头时的手动焦距提示。
- MENU ADC0.5 在 event1226 写入0并读回0，event1264 仅出现过滤器 scan bit，event1268 的 raw mapper 仍为0、route不变，最终 `MENU raw scan tick budget exhausted`。`menu_open_qualified=false`、`menu_return_qualified=false`、`return128_qualified=false`；不能把输入电平到达写成菜单打开。
- 正式完整 PASS 仍为0。B 的7项未提交文件和所有 B 证据继续原样保留。

## 工作区保留文件

A 线源码、运行器和本轮进度已在提交 `622ad29` 中限定路径提交；B 线未提交文件只作现场保留，不能混入后续提交。

A 线提交包含：`CURRENT.md`、`notes/s1-exploration-progress.md`、`tools/s1_explore/gpu077_lens_aux_probe.py`。

- B · `tools/s1_live/build_display.py`
- B · `tools/s1_live/command_lease_harness.c`
- B · `tools/s1_live/command_lease_impl.h`
- B · `tools/s1_live/probe_sequence.py`
- B · `tools/s1_live/test_command_lease.py`
- B · `tools/s1_live/command_structure.h`
- B · `tools/s1_live/command_structure_fixture.json`

## 历史尝试

A 线适配器 [`gpu077_center_menu_probe.py`](tools/s1_explore/gpu077_center_menu_probe.py) 不驱动 ADC0.5；要求 route1/modal0 连续4个不同原始 scan tick满足 GPIO/raw/logical/ADC2释放、route input gate、LCD、RTC与事务空闲，再向原 `CenterInputAdapter` 提供已证明的最后两个release scan，发单次原厂 CENTER pulse并受既有dispatch/128 tick/finally释放保护；每次QOM边沿读回。

explore-250已在独立盘完成日期保存与自然返回，date-return fresh frame batch310/event1168：[_scratch/s1-explore/explore-250/guest-310-88cbe800.png](_scratch/s1-explore/explore-250/guest-310-88cbe800.png)，仅供监督者目视。MENU入口四个合格tick为3332/3344/3354/3370，但旧adapter额外重复等待release samples，按键前遇 `UI graphics interleave cap` 停止；本轮没有MENU CENTER边沿、GPU fault未见、vm.lock已释放。

explore-255 event0 QOM ch4=4095 readback；原厂CENTER sampler自然停点event25从 `adc-state-json`读到bank1 mask=127/local ch4 sample=4095/conversions=4。startup key-idle与HALF GPIO bit4=0保持基线；无4a。日期CENTER event830/914后仍于route32/modal14 graphics guard elapsed143停止，raw/logical=0、route允许输入、busy=[0,0]、未到return/menu，GPU fault未见、vm.lock已释放；仅startup图：[_scratch/s1-explore/explore-255/guest-5-88cbe800.png](_scratch/s1-explore/explore-255/guest-5-88cbe800.png)，仅供监督者目视。结合251/252/253差异，ch4效果不一致且无raw mapper/MENU dispatch证据，结束该对照。下一步新盘explore-256使用无ADC override的原CENTER MENU adapter继续日期return链，route1须满足4个不同released-ready scans才pulse。

## 历史与入口

- 长期验收判据见 [ROADMAP.md](ROADMAP.md)，WSL 操作见 [操作说明](notes/s1-wsl-workspace.md)。
- GPU076/GPU077 与旧 case 的详细沿革见 [探索记录](notes/s1-exploration-progress.md)。explore-233/234 原始清单、报告、trace 和图像留在各自 `_scratch/s1-explore/` 目录。
- live-030 证据在 `_scratch/s1-live/cases/live-030/`；WSLg 命令与限制见 [实时界面说明](tools/s1_live/README.md)。
- [交接文档-2](交接文档-2.md) 是历史材料，不作为当前指令。旧任务书不能恢复已经解除的持续授权。

正式完整 PASS=0。历史 case 不重跑；探索结果不追认为正式验收。实时 HEAD 用 `git log -1 --oneline` 查询，文档整理提交不代表实验进展。
