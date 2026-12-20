# GPU080 282/283 与 strict 证据的组合边界复核

2026-12-20 03:40（Asia/Shanghai）；接手 HEAD `d901f0d`。仅离线读取既有材料，未启动 VM、构建、重跑 case、增加探针或修改冻结来源/B。**结论：`NOT_COMBINABLE`；G2 `INCOMPLETE`，formal PASS=0。**

## 1. 可以合并的是研究说明，不是同轮验收

- 282 与 283 各自在独立 GPU080 探索运行内证明日期提交、HUD→菜单→HALF 自然返回、三个阶段 fresh 帧及返回后的 128 distinct 原始扫描 tick。这些事实继续有效。
- GPU080 strict case-004 在另一运行内证明首笔 op29 零返回、同槽后续复用、第二笔入口服务状态5并返回 `0xA007`；同 owner UI seam 被 G2 gate 阻断，`input_edges=[]`。
- 两类证据可以并列说明“同一 GPU080 构建具有已复现的探索 UI 路径，另一个 strict 运行存在明确 G2 阻塞”，**不能证明“完成 G2 的那次启动随后完成了 UI”**。相同 QEMU/plugin/seed/program 不会把不同 owner、盘或事件时间轴变成同一次运行。
- 较早 G2 成功材料也不能补洞：已复核的 `_scratch/boot-baseline-20261207-g3-task293-command04-v3/case-001/` 使用 G2 QEMU、另一盘及 PID；它不是 GPU080 case-004，更不是 282/283。历史 storage gate 声明与完整 formal PASS 是两回事。

## 2. QEMU、plugin、固件与源码身份

| 项目 | 本轮实际字节 SHA256 |
|---|---|
| GPU080 QEMU | `e620660ee9abab57dac408be4fd01913c87208ff6a8b3f4b3dc2ae49b3e580f6` |
| GPU080 plugin | `220c8e8532b802bea58d2f7c990052029023721d700bff9a480b50518f8b853e` |
| GPU080 build receipt | `5a6a6a106af6abe736d9725fe6d1643fb510eef9a04fdc2eb47557bb854c537e` |
| 三轮实际 loaded-program | `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06` |
| case-004 stock-dfs.elf | `bd9ac46a70ac37f8e77ef4472cc752a5c6e6c298a5a1fff869a254c33cc2a4d1` |
| 三轮初始 seed（启动收据） | `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b` |

- 282/283 的 25,343 项输入记录逐项相同；本轮对每轮记录的当前文件字节复核均匹配（去重为每轮 3,160 个路径）。这不是只相信旧 `expected_sha256`。另核对 case-004 `input-identities.json` 的41项、GPU080 receipt 的17项 staged inputs；无摘要不符。整份评估共哈希3,219个不同文件。
- receipt 提供本地 staged 源码、插件和二进制派生链：如 `sources/s1_gpu.c` 为 `f1eb692c8b76db6f2700bdab252334addca9366b0850056529aada8c99111ed9`，`sources/s1_gpu_objects.h` 为 `e0fcebb1afb0861c310efb626568fc4ba11deb2fe16b5d8b763a266950a7c970`，`sources/s1_gpu_events.c` 为 `05defcf9af49f89c3cb739aecff5e5bb070110ba3b4c861fe87da7e616c59c70`。它们识别本地构建字节，不认证上游 Git revision。
- QEMU source tree `_scratch/s1-explore/device-build-001/source/` 的 `VERSION` 为9.2.4，但无本地 `.git`/`.git_archival.txt` 可供验证来源 commit；282/283 publication 未声明 `qemu.git_commit`，原 intake 均为 `NOT_ADMITTED`，缺项保持。**不把 S1 HEAD、9.2.4、构建目录名或 receipt SHA 填作 QEMU Git commit。**
- `nm -D` 离线核对：GPU080 QEMU 导出 `s1_gpu_natural_event`，plugin 未定义并依赖此符号，且导出 `qemu_plugin_install`。G2 QEMU（SHA `4232f214fda596b26c5c109dfed905add0b81a4d6fa599255fffd1b90610152b`）没有该导出，既有负控拒绝该替换。不能仅以两者都称9.2.4推断可交换。
- 三轮实际 argv 都把零参数 `-plugin .../s1_gpu_events.so` 放在末尾，且均以 `-S` 启动；支持首指令前装载的接线身份。**argv/符号不是逐次 GPU callback 动态证明**，尤其 case-004 的 trace 没有独立 plugin callback 文本记录。

## 3. 相同配置不等于 same-run

| 运行 | controller/探索 owner PID | QEMU PID | 当前独立工作盘 inode | UI / 存储证据边界 |
|---|---:|---:|---:|---|
| explore-282 | 450164 | 450311 | 500248 | 三张 fresh 阶段帧；128 distinct tick 4216–5844；无同轮 strict G2 |
| explore-283 | 450859 | 450980 | 500282 | 三张 fresh 阶段帧；128 distinct tick 4163–5916；无同轮 strict G2 |
| case-004 | 468301（strict owner外层468232） | 468302 | 500619 | strict snapshot009/RPC/DFS绑定；G2 incomplete；无 UI 输入 |

- 工作盘分别为 `_scratch/s1-explore/explore-{282,283}/nvme.raw` 与 `_scratch/s1-baseline-gpu080/case-004/nvme.raw`。当前 inode 仅作补充，历史启动清单、路径、独立复制记录与 PID 才是本轮材料的运行区分；不从当前盘摘要反推初始字节。
- 三轮保留相同 machine 字符串（C4C.bit4=1、HALF=0）、cortex-a7/4核/512M/TCG single、UART peer 及 `s1-original-axi-24` NVMe serial。三轮 argv 都以 `-S` 起机；282/283 在正式启动 guest 前由 QOM startup hook 预置 lens release high。case-004 的 launcher 顺序不同：先 `run_until([0x130004])`、读取并校验 loaded program、再运行 APU 阶段，之后才执行 `qom-set lens-release-input-high=true`。因此 case-004 收据中由 adapter 常量写入的 `guest_instruction_started=false` 不是历史事实证明；它只证明该 QOM setter 执行时 guest 暂停。C4C/HALF 是 machine 启动参数，case-004 另有读回，但 lens 起始输入不具备已证明的同条件。
- 仅归一化历史项目 bind alias、每轮端口、trace路径、独立工作盘路径后三份 argv 完全相同。**归一化不抹去运行身份，不证明完整环境快照或观察/调度历史相同。**探索 owner 与 strict command1–5/native-init/DFS owner 的控制流程和观测集合不同。
- 282/283 的三张图分别通过当轮 GPU publication SHA→RGBA→PNG解码像素核对；本轮重放只读 `publish(include_reset=True)` 与原 publication 全字段相等。严格退出模式仍拒绝两轮。返回帧两轮985像素差异继续保留，不裁剪、不掩码、不将旧图补入004。

## 4. init52 → op29：实际可证与缺口

### case-004

1. `native-init-wait.json: ready=true` 只证明既有 native-init 停点到达；不是 init52 的 request/response/wait 联合完成收据。
2. `startup-evidence.json.trace_events[1]` 记录 CPU2、PC `0x48e850`、packet `0x03a63a10` 的 command `0x52` response-copy/status0；ledger 标为 **`unmatched_response`**（context `[293,141]`）。controller.log第108行亦为 `PAIRED_RESPONSE ... 0x52 0x0 False`。不能把打印前缀或数值0读成已配对完整init52。
3. 当前保存材料没有完整 init52 send-call→send-return→wait-return 的动态原程序样本。`runtime-native-init-and-global-request.json` 的 CPU3 init入口/全局请求边界不是这条 RTOS init52 往返轨迹。不能借历史成功轮补入。
4. 首笔 op29：packet `0x03a63c40`，group `0x12000`，context `[293,141]`。32项DFS事件的前29项覆盖 prepare/入口、device probe、power/sysfs/`/dev/nvmd` open、geometry ioctl、backend/mount/lower返回及dispatcher返回0；每项 `stock_code_matches=true`，CPU3与同轮原ELF绑定。随后controller.log第140行匹配零response。
5. 同一原厂dispatcher串行复用VA `0x8da80`后，第二笔packet `0x034360c0`、context `[30,143]`进入；入口 `record+0xb4=5`，不再执行底层探测，返回 `0xA007`。controller.log第149–152行及原ledger支持该顺序。严格全量事务重放仍为 `INCOMPLETE/matching_transaction_nonzero_status`，不能过滤后笔或缩短窗口。
6. 本轮没有完整 G2 联合核验输出，也没有与004绑定的完整 blockstats/块读收据；首笔设备调用零返回不替代可核对的实际块读链。`adjudicate_g2()` 是必要条件拒绝器，即使RPC全零也保留 `full_storage_chain_not_adjudicated`。
7. status5 的动态首写者仍未知。`d901f0d` 记录的多个静态写5候选不证明谁在本轮最早执行；现存trace只给两次入口状态1→5，不能推断写入发生在第一笔完成通知之前还是之后。缺新动态写点证据时，不做运行时“清状态”修复。

### 282/283 与历史成功对照

- 282/283 的材料是GPU/UI observer，不含同轮 `startup-evidence.json`、DFS严格账本、init52完整链或 G2 联合收据。能进入UI不能反推存储门已按合同完成。
- 具体历史对照 `...g3-task293-command04-v3/case-001/g2-storage-verification.json` 记录 init52_wait_return0、op29_send_edge、精确目标零响应、endpoint、50项DFS和11次/266752字节NVMe读；`complete_baseline_pass=false`。它的runtime argv使用上述 G2 QEMU且无GPU080 plugin/C4C/HALF追加项，PID为765/766/767，介质另起。此对照解释完整链所需证据，**不能迁移到282/283/004，也不能排除其采集截止后出现第二笔**。

## 5. 退出证据逐轮保留

| 运行 | 原始退出事实 | 严格结论 |
|---|---|---|
| 282 | attempts=1，QMP `ConnectionResetError`，ACK=false/clean=false；wait后QEMU returncode=0 | 进程退出有记录，协议ACK未确认；不得准入 |
| 283 | 同上，独立PID和收据 | 同上 |
| 004 | snapshot/result/cleanup PID一致；request010 accepted、processes_gone=true；`qmp_acknowledged="unknown"` | owner队列接受不等于QMP ACK；`INCONCLUSIVE:qmp_quit_ack_missing` |

QAPI关于quit可能先退出再发回复的注释只能解释一种协议允许情况，不能补记这几轮的ACK；也不能用280的有效ACK移植到282/283。当前只读进程核对无QEMU/strict owner残留；没有重发quit。

## 6. 最小缺口与停止条件

没有单个“补一个字段”就能组合的缺口，至少是以下独立项的合取：

1. 可验证且与实际GPU080构建绑定的QEMU上游源码revision身份（原字段缺失，不猜填）。
2. 同一运行内的完整 init52、精确op29及后续全量匹配事务、NVMe/geometry/实际块读、endpoint联合证据；004现有非零结果保留。定位动态首写者是诊断因果缺口，不把它与形式验收条款混为一谈。
3. 同一个case/media/owner里的 G2→真实日期/HUD/菜单/HALF→fresh三阶段帧→128 distinct tick 链。现有 strict seam 尚未实现完整UI状态机；离线补代码也不能生成既往动态证据。
4. 该owner唯一quit的真实QMP ACK与实际进程退出联合收据。

这些是**未来若另获采集授权必须补的证据，不是本轮开机计划**。在“不重复case、不加探针、不触冻结源/B”约束内，无法从现存字节恢复未记录的动态首写者、init52等待样本、004完整UI或退出ACK。当前不制造新case/无差异运行，不强清Guest状态、不移植历史成功、不降合同。到08:00的继续授权不改变这些限制；有界离线复核完成后停在精确阻塞上，不以空转或重复测试伪装进展。

## 7. 本轮离线验证与留存

目录：`_scratch/s1-baseline-gpu080/offline-assessment-20261220-0400/`（目录名仅标签，实际操作03:xx）。只读一次性脚本写新输出，使用create-only，不覆盖旧证据；不是guest探针。工具为标准Python/Pillow、Git、`nm`；没有REA运行结果，不声称REA证据。

| 文件 | SHA256 |
|---|---|
| `assess.py` | `39aa56f5bb64c95ae27ca9b84adeb21bd23332e99b4c3090c8634b3c274aa6ad` |
| `assessment.json` | `274f4358a38d32e60d3deae464b4799b2235222dc0355c2d4d4f62fb1507ae56` |
| `adapter-regression.log` | `08fd6bd8acf70f8c25069ed26f68d9f317f2de8efc123d82bed16841e265f31b` |
| `ui-regression.log` | `e4534d811e90059c47ab1be0411ea66e5d714abfdc8ade0ae9fa0063344346ff` |

- `python3 -B -m unittest -v tools/s1_baseline/test_gpu080_strict_adapter.py`：19项通过（原18项加真实282/283跨case拼接拒绝回归）。QEMU/seed相同且提供004 RPC，依然拒绝 `cross_case_ui_artifact`；004 G2不变。
- `PYTHONPATH=tools/s1_explore python3 -B -m unittest -v test_gpu080_date_delay test_gpu080_owner_exit test_gpu080_ui_record`：17项通过，均为离线host替身/判定器测试。
- `assess.py`：exit0，逐轮现存UI重放、摘要、staged sources、同run身份区分、strict拒绝与退出负控成立；最终值恒为 `NOT_COMBINABLE / formal_pass_count=0`。本轮仅改A侧adapter测试和未冻结文档；未改adapter运行逻辑。
