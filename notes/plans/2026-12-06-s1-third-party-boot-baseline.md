# S1 第三方固件启动测试：原厂基线路线表

> **2026-12-12 协作更新**　主线已迁至 Ubuntu-24.04 的 `/home/qh7574/projects/S1`，E 盘旧副本已清理。请先读[当前工作区、启动命令和逐轮结果](../s1-boot-baseline-results-2026-12-06.md)。下文的旧路径只在私有挂载入口内有效，旧 case 不可重跑。

> **For agentic workers:** 使用 `superpowers:executing-plans` 在 main 逐项执行；本计划的编写agent仅负责后续核验，不执行测试。用户已选择交给其他agent实施，不再询问执行方式。步骤中的复核材料经用户交回。

**Goal:** 建立固定虚拟机配置下可重复、能识别失败与观测不足的原厂启动基线，供第三方固件做同条件启动对照。

**Architecture:** 复用现有严格启动、唯一owner和原始图形/输入工具；补充一个基线判定器及薄运行包装器。存储初始化、UI主界面和完整基线分别验收，所有结果绑定本轮镜像、事务、输入与图像；不把脚本正常退出当成成功。

**Tech Stack:** Windows PowerShell；WSL Ubuntu-24.04/root；QEMU9.2.4 native s1-rtos；Python unittest/JSON/SHA256；原厂ARM固件及独立合成NVMe。

**Spec:** 用户用途是“评估第三方固件是否能正确启动”，不是完整相机或真机刷写认证。已核验基础见 [进度复核](../s1-startup-progress-review-2026-12-06.md)；详细历史见 [PCIe续接](../s1-pcie-axi-repair-2026-12-05.md)。本文件是**未执行的路线表**，下述新模块与CLI均为待实施，不能当作已经存在的工具。

## 范围与最终门槛

**最小可用基线**：同一冻结配置下，从冷启动经原厂存储初始化、首次设置流程到拍摄HUD，至少完成一组可见操作与返回，稳定观察，并连续10轮完整通过；配套负向控制可正确拒绝假成功。最终由本agent核验交回证据后确认。

无需先完成：真实DSP/GPU指令集、全部镜头/传感器、全相机功能、NAND永久底座+SD插件、掉电安全或真机刷写认证。现有合成夹具允许保留，但必须固定并公开；第三方固件修改这些夹具替代的路径时，不在已验证覆盖范围内。

当前前沿：original24存储严格联合成功，GPIO原链可到selector70db/modal0/route32，clock_valid0000、swap1、无新帧；保存图像为时区设置提示。original23仍是无目标事务的incomplete；没有可直接恢复的活体VM。

| 关卡 | 工作 | 通过条件 | 未通过时 |
|---|---|---|---|
| G0 | 工作区、身份与配置冻结 | manifest、原文件保护清单、无冲突owner | 不开VM |
| G1 | 判定器与owner包装 | RED→GREEN；超时/错事务/缺图像不误判 | 先修工具 |
| G2 | 恢复严格存储启动 | 同轮op52完成、匹配op29=0、原端点 | 留失败或incomplete，停止UI输入 |
| G3 | 地区/时钟/新帧/拍摄HUD | 原状态路径、新图像、clock_valid及输入证据 | 聚焦首个未完成边界，不强写状态 |
| G4 | 交互、稳定窗口、完整单轮 | 原输入导致可见变化并返回；无错误/退出 | 不进入批量 |
| G5 | 负向控制 | 旧错误、错配、pending、假HUD被拒绝 | 基线不可用 |
| G6 | 冻结后连续10轮 | 10轮同条件、首次尝试全部完整PASS | 首个非PASS即停，保留全部历史 |
| G7 | 第三方接入契约与交回 | 镜像/观测点可独立描述、证据包完整 | 不宣称第三方测试验收就绪 |

## 全局约束

- 只在 `E:/Project/S1` 的 main 工作，不创建分支/工作树，不push，不写真机。开始先保存git状态、暂存区状态和既有dirty文件摘要；禁止reset、clean、git add -A。每个关卡提交本轮明确文件；若已有他人暂存内容，使用显式路径的 `git commit --only ... -- <本轮文件>`。
- 所有新场景使用不存在的目录和新NVMe副本；保留原场景、种子、NAND、旧构建和失败回执。严禁覆盖original24或重跑其一次性prepare/finish脚本。
- 一次只运行一个本任务VM。若发现其它VM/owner，先记录归属并停止预检；不要全局pkill。只有本轮owner控制本轮VM，不另连GDB/QMP。
- VM内操作只能用其owner requests。注入路径用WSL POSIX格式；按实际request序号绑定依赖，禁止沿用旧completed编号或改写失败回执。
- 禁止RSP `?`；显式CPU单步，按命中CPU读寄存器/VA，翻译必须指定cpu-index。Unmapped、E14、取证超时均不得解释为固件成功或必然wedge。
- 不清掩码/事件/TCB/错误、不强制guest函数成功、不改guest PC跳过启动。GPIO输入和已声明frame/LCD输入可用；如需已验证原CLI输入，只能在独立profile中声明，并逐项证明上下文恢复。
- 深层诊断观察点每点限额8–12，错误身份样本同样消耗预算；额度用尽退休或结束当前诊断。不能同阶段反复重置计数。正式重复测试采用冻结的最小观测集，禁止每轮改hook。
- 每个owner请求默认600秒host上限，图形阶段可事先在manifest声明1200秒；完整单轮默认30分钟上限。沿用现有guest侧有界扫描/帧预算，不把guest扫描计数当成已知毫秒。截止未完成记INCONCLUSIVE，不自动重试或临时延长预算求绿。
- 旧 `s1_owner_command.py --quit` 会等待不存在的completed退出回执，**不得直接用于自动收尾**。退出应检查quit请求.accepted、该owner/controller/QEMU确实消失；快照失败时先保留现场与失败报告，不盲发quit。

## Review Focus

- 迟到、错packet/context或init52的响应被错当op29完成：由G1事务阴性测试和G2同轮配对覆盖。
- 端点已到但UI/新帧/原输入尚未完成：由G1假HUD测试与G3/G4联合门覆盖。
- 旧图像、旧工作盘或不同版本的成功被拼接：由G0身份冻结、G5跨case拒绝及G6系列判定覆盖。
- owner超时重复发请求、quit等待不存在回执或失败快照后丢现场：由G1生命周期测试与G4退出记录覆盖。
- 第三方地址/指令变化导致借用错误原厂调用，或夹具掩盖目标改动：由G7 profile拒绝测试和覆盖表覆盖。

## 冻结输入与可复用文件

以WSL根 `/mnt/e/Project/S1` 为前缀。下表是已核验候选，不是每次改成“当前文件哈希”就能继续的占位符。

| 输入 | 相对路径 | SHA256 |
|---|---|---|
| QEMU | `_scratch/pcie-axi-repair-20261205-01/artifacts-dbi-root/qemu-system-arm` | `6a9b8d24a7286763e0b9b398153f447639a72a2f05d72a5648222a7f53b629d4` |
| NVMe只读种子 | `_scratch/pcie-axi-repair-20261205-01/fixture/s1-empty-fat32-3g-v1.raw` | `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b` |
| loader1 | `_scratch/s1_plain/00_loader1.bin` | `4913f493636ed435d185ca3e5bea7a49eec28195606c99845d38ec68d91ccc5b` |
| program | `_scratch/s1_plain/03_program.bin` | `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06` |
| NAND | `_scratch/qemu-rtos/nand/analysis-phy-full53-image-20261203-01/candidate.bin` | `2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905` |

种子为3GiB、512字节扇区、4KiB簇、LBA0 FAT32、无分区表。每轮复制新工作盘并验初始摘要；退出后只记录实际工作盘摘要，不要求它等于种子，因为guest可正常写盘。不复用前轮工作盘做“新冷启动”。检查存储空间与稀疏文件实际分配，不删除旧失败来腾空间。

配置必须从 original24 的实际launcher与input-identities逐项提取并冻结：`s1-rtos`、4核A7、512M、单线程TCG、同一NVMe serial（正式系列固定，不能随run号变化）、`x-msi=on`、PCIe/CFG窗口、只读NAND、所有实际S1环境/机器属性、UART应答、RTC初值、图形镜像和frame/LCD输入方案。只允许run输出路径、owner/PID及网络端口变化；规范化这些字段后保存完整argv/环境及配置摘要。

**现有文件（复用或只读参考）：**

- `_scratch/qemu_harness/s1_strict_startup.py`、`s1_startup_trace.py`、`s1_boot_evidence.py`：严格事务及端点门禁。
- `_scratch/qemu_harness/s1_checkpoint_contract.py`、`s1_key_route.py`、`s1_cli_key.py`：原UI门禁、输入就绪与受保护CLI。CLI目前只核对UP/DOWN/LEFT/RIGHT/CENTER，不假定已有MENU/BACK。
- `_scratch/pcie-axi-repair-20261205-01/launch-original-task275-chain.py`：最新原厂诊断入口模板。它还依赖同目录多个observer；先读代码/参数，不直接用旧tag运行。
- 同目录 `original-24-input-boundary-diagnostic-inputs.json`、`original24-preparation.json`、`owner-original24-input-boundary.py`：41项继承身份和自然输入模板。
- 同目录 `strict-original-24-input-boundary/`：现有封存，不可写。original18/19的startup-evidence为联合成功参考；original10 B00E等旧证据为负控制，不改判。

**拟新增文件（当前未实现）：**

| 文件 | 职责 |
|---|---|
| `_scratch/qemu_harness/s1_baseline_contract.py` | 无guest副作用的profile/单轮/系列判定 |
| `_scratch/qemu_harness/test_s1_baseline_contract.py` | 三态、同轮绑定、负控制、10轮门禁 |
| `_scratch/qemu_harness/s1_baseline_runner.py` | 薄包装现有strict+owner、单轮生命周期及输出，不重写QEMU/消息协议 |
| `_scratch/qemu_harness/test_s1_baseline_runner.py` | 唯一请求、退出、超时、路径和不重用介质等行为测试 |
| `notes/s1-boot-baseline-results-2026-12-06.md` | 每关卡结果、变更和失败记录 |
| `_scratch/boot-baseline-20261206-v1/` | 新manifest、每轮case目录及核验材料；若路径已存在使用新v号 |

## G0：预检与版本冻结

**交付：** `baseline-manifest.json`、`preflight.json`、原dirty文件/暂存区保护清单。

- [ ] 读本路线和两个spec；保存HEAD、git status、暂存diff、已修改与未跟踪文件清单/摘要，不自动提交继承成果。
- [ ] 核对上述5份输入及original24的41项继承输入；复制其依赖清单，不把不匹配通过“重新记当前哈希”消掉。任何预期身份变化，先明确来源和新版本。
- [ ] 枚举进程与requests，确认无owner冲突；保存本轮预检。当前没有活体VM仅是此前复核结果，执行时必须重查。
- [ ] 确定profile：优先自然GPIO；日期编辑方向键若当前只支持受保护CLI，单独命名 `stock-cli-assisted-v1`，明确该限制，不能记为全物理按键。
- [ ] 冻结同一serial、RTC初值、固定原厂日期设置脚本、S1环境、镜像、hook集合和预算。后续改任何这些条件都新建baseline版本。
- [ ] 提交本轮manifest生成/保护机制与结果note。manifest含本路线文件摘要，交回G0摘要供核验。

可立即执行的只读/宿主命令（不启动VM）：

```powershell
Set-Location -LiteralPath 'E:/Project/S1'
git -c safe.directory=E:/Project/S1 status --short --branch
git -c safe.directory=E:/Project/S1 diff --cached --stat
wsl.exe -d Ubuntu-24.04 -u root --exec python3 -m unittest discover -s /mnt/e/Project/S1/_scratch/qemu_harness -p "test_*.py" -v
```

目前宿主参考为87/87；新增测试后应增加，不能靠保持数字87判断通过。实际退出码、失败/跳过和日志均保存。

## G1：判定器与单owner生命周期（先RED后GREEN）

**接口（待实现）：**

- `evaluate_case(record: dict, manifest: dict) -> dict`：返回 `verdict`、`reason_codes`、各gate状态和证据引用。
- `evaluate_series(records: list[dict], manifest: dict) -> dict`：只接受同一manifest、10个不同fresh case、顺序连续、无遗漏的全PASS系列。
- runner提供 `preflight --manifest PATH`、`run-case --manifest PATH --out NEW_PATH`、`verify-series --manifest PATH --root PATH`。这些CLI必须实现后才可运行；路径/符号未对接前不得拼一条“看起来能跑”的启动命令。

**三态定义：**

| verdict | 必要含义 |
|---|---|
| PASS | 同一轮身份、原厂存储联合门、UI/HUD、新图像、交互与稳定门全部满足；scope仅为当前虚拟配置 |
| FAIL_CONFIRMED | 记录到身份可信的原guest异常/错误报告或语义已确认的失败响应；只确认该虚拟配置发生失败，不自动归因第三方固件或实体机 |
| INCONCLUSIVE | 超时、缺事务、F11E、未分类状态、输入未接受、无新帧、未支持路径、工具/E14/翻译失败、身份或取证不足 |

`completed-NNN.ok=true`、strict存储exit0、selector1001、swap增加都不能单独得出完整PASS。未知非零状态不凭数值猜含义。已观察原guest明确失败时保留该失败；后续工具异常另列，不改成成功。

- [ ] 先编写并实际运行失败测试：`test_timeout_is_inconclusive`、`test_endpoint_without_rpc_is_inconclusive`、`test_init52_zero_does_not_complete_op29`、`test_wrong_context_or_packet_cannot_pass`、`test_f11e_is_pending`、`test_known_guest_error_preserved`。
- [ ] 加入 `test_old_frame_or_selector_only_cannot_pass`、`test_cli_not_restored_cannot_pass`、`test_unclassified_status_not_guessed`、`test_profile_hash_change_invalidates_series`。使用旧C3/O假通过及真实B00E证据作为离线负例，不改旧JSON。
- [ ] 生命周期先测：已有requests不重发；host超时不补发第二条；quit只有.accepted且进程消失即可完成；无completed退出回执不超时；快照失败不盲关；POSIX注入路径；新case拒绝旧目录/旧可写盘。
- [ ] 实现最小判定与薄runner，复用现有严格ledger和owner；不重构无关模块。所有阴性先看RED，再看GREEN，跑完整宿主回归。
- [ ] 保存G1测试和diff，提交检查点。未过G1禁止批量冷启动。

## G2：恢复一轮严格原厂存储成功

**交付：** 一个新case的原始strict、事务、DFS、输入身份及退出/暂停记录。这是storage gate，不是完整baseline PASS。

- [ ] 从最新入口模板生成新tag/新盘配置，只改明确列出的路径与case标识；声明固定serial，保存生成前后差异。不要执行旧original24一次性脚本，也不要复用它的盘。
- [ ] 启动唯一owner，完成封存引导、CPU3 User模式11aa0就绪等待、DFS observer与原frame序列；guard依赖实际新成功序号。
- [ ] 必须在**同一轮**证明原NVMe打开、几何/块读/DFS链以及精确op29终态0与原启动端点；参考已知packet61226048/context[293,141]，但实际身份需由本轮请求捕获，不能靠硬写这些数字制造配对。
- [ ] init52=0仅是初始化完成；只在真正op29发送后登记新事务。按packet/group/op/context配对响应，过滤F11E与其它事务，不以同一copy地址的早期0当作29成功。
- [ ] 缺事务或pending记录INCONCLUSIVE并保留快照；不发UI按键。在尝试改观察预算/调度前先给出哪个原边界尚未出现。
- [ ] 成功后记录UI原始基线，不因为selector1001或第一帧认定HUD。提交G2结果与必要工具修复；不能把全局baseline标成PASS。

## G3：原UI完整流程与主界面（当前主要缺口）

**交付：** 原输入→原处理→场景→新图像的逐阶段记录，首次HUD和对应图像。

- [ ] 先读original24的route32后状态及当前图形/显示helper，找出第一项未满足的原就绪条件。只在新VM中继续，不重启已封存场景。
- [ ] 每次按下前检查原route handler已安装，并观察至少两次不同原扫描tick的GPIO/raw/logical释放；每次按下最多16扫描，未接受则停止该阶段。入口命中不等于consumer或页面接受。
- [ ] 时区提示→地区页：确认70db/modal0/route32后，推进实际新帧。无新帧时观察原source/LCD完成链、路由和同步条件；只允许已有明确的host测试输入，不写回调、事件或页状态。记录脉冲及原完成证据，冻结以后每轮相同。
- [ ] 地区Set→时钟提示：原场景门为70db/modal0e；提示确认→日期编辑：scene2/modal0。每个门同时保存原事件及新页面；旧helper偶然走过不算本候选验收。
- [ ] 日期编辑：用原方向输入自然改变字段，观察保存门28ff9a4自然清零；**不能直接写该门或clock_valid**。默认用已知2019-01-01 01:00:00作为可重复输入值；若初始条件不符，先查证并新建profile，不能盲按。
- [ ] 若使用原CLI helper，验证原键表/指令/正常UI任务，按下和释放均需原消费者完成，保存整数/VFP/临时栈逐项恢复证据；失败即停止，禁止伪恢复成功。自然GPIO与CLI辅助必须在manifest分开，不切换profile求绿。
- [ ] 保存后允许已观察过的完成确认modal9c（scene2），再用原确认键继续；不要把9c当错误，也不要跳过确认强求一键到HUD。参考 `clock-save-ack` 与 `clock-saved` 两个门禁。
- [ ] 最终要求scene1001/modal0、clock_valid0100、exit_reason0、flag1e00、新拍摄HUD图像及对应原swap/绘制记录。HUD应包含原拍摄信息控件；黑背景允许，因为本profile无真实传感器像素。不能复用旧png、只验图片大小或只验scene。 不同冷启动可合法生成相同HUD摘要；按本轮产物路径、创建过程和原swap/绘制记录核对来源，不强求所有图片哈希互异。
- [ ] 对该新case实际看图，保存图像检查结论；执行agent无图像能力时写待核验并把原图交回，不能宣称视觉通过。
- [ ] 提交G3检查点；若修改QEMU/永久helper/关键hook或fixture，则升级baseline版本，重新做G0/G1/G2。该版本不混入旧候选的成功轮次。

## G4：交互与稳定窗口

**交付：** 一轮完整运行的 `case-result.json`，包含HUD前后交互帧和停止条件。

- [ ] 选择并证实一组原UI的可见导航/返回操作。先核对原键表和处理器：现有白名单只有五键，不假定CENTER就是MENU；若需扩展MENU/BACK，先按原表/名字/入口身份建RED→GREEN验证，再固定具体键序列。
- [ ] 由这组原输入产生可见UI变化，再返回拍摄HUD；保存至少“HUD→变更页面→返回HUD”三份本轮图像、输入消费记录和scene/modal。单次按键进分发器不算交互成功。
- [ ] 返回后观察至少128个不同原扫描tick，无退出/新错误；这是扫描窗口，**不是128毫秒**。静态画面可不重绘，不要求空闲期间强造swap。总预算不足则INCONCLUSIVE。
- [ ] 检查原错误报告、guest Oops/abort、fixture未知访问、harness_error及owner失败，区分有意negative probe与本轮启动的新异常；不得靠忽略日志通过。
- [ ] RTC仅要求原流程自然接受并能到HUD。分别记录寄存器写入、clock_valid、走时/持久化是否真的验证；本最小基线不要求先实现完整RTC芯片或跨关机保存。
- [ ] 结束前通过owner只读封存；核对清单及日志前缀后单次quit，验.accepted和所属进程消失，保存介质前后摘要。失败取证无法封存时保留owner并交代归属，不自动杀掉。
- [ ] G4仅宣布“单轮完整基线候选通过”，提交并给出三张图与结果摘要，再准备重复性验证。

## G5：证明基线能拒绝假成功

**交付：** `negative-controls.json` 与对应宿主测试/原证据引用；不用修改原厂固件来造成功或破坏真机。

- [ ] 喂给判定器历史C3/O：只有早期0、端点缺失或请求未完成，必须INCONCLUSIVE。
- [ ] 喂给判定器original10的匹配B00E和原guest错误：不得PASS。保留实际状态名，不把B00E改称C201。
- [ ] 合成host证据测试错context、错packet、缺图像、旧图像跨case、CLI恢复失败、原请求ok=false、harness超时，均不可PASS。
- [ ] 同一case的存储数据和另一个case的HUD不能拼成一次PASS；证据路径、SHA和case_id必须绑定。镜像或hook身份不符应拒绝而非刷新预期哈希。
- [ ] 阴性控制能失败且完整正例能通过后，提交G5。若发现通过判据bug，原通过报告保持并另记已失效；修复后重新冻结版本。

## G6：固定配置的连续10轮冷启动

**交付：** 原样保存的10轮case及一份series结果，不挑选通过的子集。

- [ ] 先冻结G0—G5所有实现、输入、图形与按键脚本、RTC初态、预算及最小hook，保存git commit与manifest摘要；正在开发的深层诊断不能一边改一边统计。
- [ ] 每轮新进程、新目录、新种子副本，从loader/NAND冷启动，重复完整G2—G4；不能靠上轮已设置时钟的内存、qemu快照或工作盘绕过设置。
- [ ] 每轮首次尝试均需完整机器门槛PASS；遇FAIL_CONFIRMED或INCONCLUSIVE立即停止系列，保留本轮及前轮，不无限后台重跑到凑满10个。
- [ ] 查明后修改任何冻结条件，建立新v号重新计数，旧失败/未完成必须在累计尝试表中可见。若只是停止并无任何变化，恢复同系列仍须记录中断原因，不能把失败从顺序中去掉。
- [ ] 保存1…10连续case_id、实际开始/结束顺序、每轮运行时间、事务/UI/图像摘要、退出/磁盘摘要及总尝试数。10/10是工程准入门槛，不代表统计上证明永不失败。
- [ ] 至少保留一份最小hook与原深层hook的对照诊断用于说明观察开销；若对照未完成或结果不一致，记为覆盖限制，不宣称断点对时序无影响。正式10轮只允许同一hook版本。
- [ ] 执行 `verify-series`，确认来源同一manifest、10个独立cold case、所有门满足。提交G6结果，输出 `candidate_ready_for_review`，由本agent做最终独立核验；未复核前不写“基线已正式验收”。

## G7：第三方镜像接入契约（准备，不实际测试第三方）

**交付：** `firmware-profile.schema.json` 或等价已测试结构、一个stock profile和一份接入说明。

- [ ] 记录firmware角色/每份镜像SHA、装载范围、入口、符号/源映射及预期启动流程。第三方镜像是新profile，不覆盖stock文件、旧seal或把原厂预期SHA直接换成“当前文件”。
- [ ] 观测点必须绑定该构建实际指令/符号。地址变化要重定位；代码身份不符不执行原CLI借用、原TCB假设或强制沿旧断点走。未变模块可经独立身份核对复用原观察。
- [ ] 测试stock profile可通过验证，未知镜像、错装载范围、重定位不完整或输入接口不兼容不能开guest调用，结果INCONCLUSIVE。
- [ ] 形成覆盖表：哪些启动/应用路径受本模型支持；哪些依赖APU/PHY/UART/图形等替代夹具；修改被替代路径时仅能做有限冒烟，不能把PASS当实体机结论。
- [ ] 给出后续第三方对照协议：固定同一虚拟配置、每个第三方build用新profile/工作盘；原厂和第三方按交错顺序A→B→A运行；两端都异常时先查环境；先保留结果，不自动归因固件。其具体运行留待本agent核验基线后再安排。
- [ ] 提交G7，交回完整核验包。本路线到此结束，不扩展成镜头/传感器/烧写工程。

## 结果文件与交回清单

推荐目录：

```text
_scratch/boot-baseline-20261206-v1/
  baseline-manifest.json
  preflight.json
  host-tests.log
  negative-controls.json
  series-result.json
  evidence-index.json
  case-001/ ... case-010/
    input-identities.json
    strict-result.json
    startup-evidence.json
    ui-evidence.json
    interaction-evidence.json
    case-result.json
    controller.log
    rendered/             # 本轮原始PNG
    shutdown-evidence.json
    media-sha256.json
```

单轮结果至少包含：`schema_version, case_id, manifest_sha256, firmware_profile_sha256, git_commit, verdict, reason_codes, stage_results, strict_rpc, startup_endpoint, ui_state, clock_valid, frames, interaction, stable_scan_ticks, errors, harness_errors, observer_budget, artifact_hashes, owner_exit, review_status`。不要只存passed布尔值。`review_status=pending`必须保留到图像和证据被独立核验；机器观察通过与基线最终批准分开记录。

交给本agent时必须附：

1. main起止commit、所有本轮提交与未提交清单；原用户文件/暂存区是否完整保留。
2. manifest和完整候选/固件/夹具/工具摘要；从G0起所有失败和INCONCLUSIVE的总尝试表。
3. G1/G5的RED/GREEN及新鲜完整宿主结果，实际执行命令、退出码和测试计数。
4. 10轮逐项门槛表及原始RPC配对、输入/场景/新帧/交互/稳定窗口证据。不得只交总结JSON或截图。
5. 可点击的原PNG索引；每轮HUD、变化页面和返回HUD；未实际看图的项目明确标注待核验。
6. 日志、工作盘初始/结束摘要及证据SHA清单；说明工作盘是否由guest写入，不擅自宣称只有某个字段改变。
7. 当前全部VM/owner/request归属。理想状态全部经owner退出；若保留失败现场，必须列PID、目录、最后序号和禁止自动续跑的状态。
8. 尚未覆盖的夹具/硬件路径、第三方接入限制和待查问题。不要写“真机刷写安全”。

本agent复核顺序：身份与回执完整性→三态负控制→同轮存储/事务/UI联合→图像和交互→连续10轮与遗漏检查→适用范围。若任一关键门不足，退回具体关卡；不以87项宿主测试或曾经出现HUD代替原厂基线验收。

## 给执行agent的简短任务文本

> 在E:/Project/S1的main执行本路线。目标是固定虚拟配置下的原厂固件完整启动基线，供后续第三方固件对照；暂不测试第三方，不写真机、不push、不复用旧场景。按G0→G7推进，先修假通过与owner生命周期，再打通地区/时钟/新帧/HUD和交互，冻结后连续10轮。每关卡本地commit并更新结果note，失败和未完成如实保留。完成后把本文件的交回清单经用户交给原agent核验；原agent仅负责核验，执行agent不要自宣称最终验收。
