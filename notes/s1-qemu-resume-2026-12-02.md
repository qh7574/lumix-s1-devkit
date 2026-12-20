# S1 QEMU 续接进展（2026-12-02）

目标：原厂 S1 固件从 NAND loader1→loader2→loader3 自然加载 program 并持续运行，用于验证自定义固件。NAND 永久底座 + SD 插件仍是最终移植方向。当前没有完成完整固件启动。

## 本轮起点与安全约束

- 承接 `s1-qemu-handoff-2026-12-02.md` 的最终安全点，原始 PHY header 为 592 行，SHA256 `1cd3d705655ee7fe7e62c3a799eeafe35f951a2e788a6109b558e39e4272f696`。旧失败日志、未封存快照均保留。
- 用户本轮已明确授权继续。新建自动目标；QEMU 仍只由根 agent 串行运行。
- 原厂 loader/program、标准及既有实验 NAND 不改写。临时脚本和运行证据都在 `_scratch/`。未提交、未推送、未重置既有修改。

## 已完成：RSP 自测修复与 18 点模型正式验收

- 证实 `_scratch/qarm.py` 的连接继承 1 秒 socket 超时，RSP 构造函数声明的 10 秒仅保存在成员中。未改通用 qarm 协议。
- 原始自测使用 `Hg1` 选择寄存器线程、`Hc-1` 配合裸 `s` 执行单步。对照 100 条跨 bank 真实 STR：原路径 14.064 秒，单步平均 137.332 毫秒；仅改为显式 `vCont;s:1` 后共 0.280 秒，单步平均 0.653 毫秒。
- 完整原断言仪器化重跑：9,062 条真实 STR、56,732 个 RSP 请求、12 组 PASS，13.094 秒；保持 1 秒 socket 超时。
- 维护源修复仅限自测：显式 CPU0 单步、查询 vCont 支持、允许独立输出目录；保留真实 STR、停止信号和 PC 检查以及全部 PHY 断言。
- **旧超时的精确原因仍未唯一证明**：历史没有包级日志，不能断言那次一定只是迟到包或主机调度。已证明旧执行选择有明显延迟，且修复后的完整回归通过。
- 正式验收 label：`phy-round308-loop-rspfix-01`。build、native 18 点扫描、suite 6/6、regression 4/4、STR 12 组、三份 NAND CRC/payload 校验全部 exit0。正式归档：`_scratch/qemu-rtos/nand/model-phy-round308-loop-rspfix-01/`。
- Receipt：`_scratch/qemu-rtos/nand/validation-phy-round308-loop-rspfix-01/receipt.json`。PHY header 未改；修复后自测 SHA256 `37993836b419065bf43d28b89c0cb94018dd66a31bee5103c08f329b70ce6c29`。

## 进行中：独立 4D14/309

- 新增独立 `cal_scan_terminal_step`，只从第 25 点真实完成建立来源，必须依次匹配末轮两个结果 selector、最终 0/115/7/115 写回、4BE0 的 12C0/1C8115/D0DC81/0/D0E001/0。
- 仅捕获的零结果路径可响应首次 4D14；检查 1AC/1D4/1A0=0，不设置旧 4780 token，不生成采样。
- 新增真实 STR 负例覆盖手写底板、提前结束、缺失/错值/额外写、附近命令、污染、跨 bank、重复与恢复。
- Native 新证据：`bootlayout/run-phy-scan-first309-01-native/verification.json`。首次 `7B104D2C/r0=0`、100=20900000；自然进入第二轮 `r5=1/r10=22`，12C=6，继而 4D2C/AAEEC，因为当前阶段尚未授权第二轮。
- 完整验收已通过：`validation-phy-scan-first309-01/receipt.json`，build、native、suite6/6、regression4/4、STR13组、默认关闭fixture自测和NAND checks全部exit0；正式归档 `model-phy-scan-first309-01`。

## 已完成：4BE0 的 22 次独立309扫描

- 第二轮原始trace5209..5216证明三写80A0脉冲、12C0/6、D0=0960E011/0再309，r5=1/r10=22。依照同一原厂有限循环扩展索引1..21。
- 新状态 `cal_scan309_index/step` 不借用旧4780 token。每轮必须有全新脉冲、selector写来源和对应index的新D0；错值/缺失/多写/恢复/跨bank/旧token/越界均拒绝；每轮继续要求捕获的零结果，不生成1AC/1D4/1A0采样。
- Native已自然执行22次309→209，并在 `7B104E3C` 捕获 **FF000B0E**（r5=r10=22）；旧模型故意在4E54返回AAEEC，作为新增命令的独立边界证据。
- 完整验收label `phy-scan-loop309-01`：suite6/6、regression4/4、STR14组、默认fixture关闭及三份NAND校验全通过。归档 `model-phy-scan-loop309-01`；header669行，SHA256 `d2ebdb79303348ae8abc0c6a11e6a0ea041965dd46db01c97f142aef8da2c6ce`。

## 已完成：精确 FF000B0E 与 4BE0 整函数返回

仅当独立22轮全部完成及最后三段80A0脉冲、selector0/6都到齐，才为精确FF000B0E生成8364.bit0。保持device-owned/W1C，邻近命令、手工底板、提前命令、多写、错bank与重放均拒绝；没有放宽所有0E。另补齐first309的1A0预污染和terminal错误写后恢复的直接负例。

`phy-scan-cmd0e-01` 已通过完整 build/native/suite6/6/regression4/4/STR15/defaultoff/NAND 验收并归档。真实 `4E54/r0=0`，随后8364 W1C、两lane1C8由115变114，4BE0以 `7B102B0C/r0=0` 返回。已抓 `2B44` 写前r2=30800000、旧100=20900000、1C8=114。动态trace5383..5391为W1C、12C0/1C8114、12C7/1C8114、12C0、D0=03C0DC01/0、188=03E0FFFF。

独立review指出该版尚有ready新鲜度边界：若其它旧白名单命令事先留下8364.bit0=1，即使scan0e门限拒绝，也可能被guest当作成功。该native路径没有观察到预污染；不能据旧版15PASS声称已排除这一问题。

## 已完成：ready新鲜度与独立外层2B44

`phy-outer308-fresh-01` 完整验收已通过：精确fixture FF000B0E请求先清旧ready，只有合法prewrite来源且旧bit0=0才产生新ready。预污染ready贯穿22轮、terminal插入旧命令、错bank stale及terminal数据污染后恢复负例均通过，不能通过清旧位重放恢复来源。默认fixture-off及旧命令语义不改。

`cal_scan_exit_step` 仅从合法新0E生成，严格匹配上述9条真实cleanup/188写后，才为2B44的独立308清bit28；没有复用旧4750/49CC来源。该封存header720行，SHA256 `6af6ebd2c7e10cb48ae01582c4aac3d5af7f931c4916d08e1104d7e1de6968d0`。Receipt：`_scratch/qemu-rtos/nand/validation-phy-outer308-fresh-01/receipt.json`，suite6/6、regression4/4、STR16组及NAND检查全通过。

## 本次续接：独立外层2B74已完整验收（2026-12-02）

- 已确认开始时无QEMU残留，维护源与上述封存hash一致。没有重置既有修改、提交或推送。
- 独立`cal_outer308_done`只由合法2B44完成建立，任意本bank额外写均消耗；只为紧接的2B74精确309清bit28，不产生旧4780/pulse或late110来源。
- 首轮`phy-outer309-20261202-01`的build、STR17组通过，但native在QMP capabilities握手socket超时，尚未运行guest；receipt保留失败，不作验收成功。
- `_scratch/qarm.py`的QMP/RSP构造函数虽然声明默认10秒，实际socket继承_connect的1秒。现按构造参数设置socket timeout，且__enter__握手失败时kill/reap子进程。真实socket延迟1.2秒对照：旧QMP/RSP均超时，新均成功，partial-enter清理通过。证据`_scratch/qarm-timeout-20261202/verification.json`；未改变报文格式，不能据此唯一归因历史某次超时。
- `phy-outer309-20261202-02`完整通过build、native、suite6/6、regression4/4、STR17组、fixture-off和三份NAND检查，已正式归档。header SHA256 `643f38478c85652ff473e32a5537a67702e6fa1ab6fa3220a68381d89ea2f7cd`，test `ae6d36f7da3cdb70059ec5bfa787e3f55e4bd31dc8fd40d682c65b87ba7e119b`。
- native真实2B8C/r0=0，100=20900000；随后七写1B8=1、140=10、104/108/D8/DC=AA00AA00、188=03F0FFFF，2C40写11000000，2C58故意AAEEC。
- `phy-outer110-first-20261202-01`完整验收已通过（STR18组、suite6/6、regression4/4等）；只为独立七写来源的2C40清bit28。随后按新五写来源继续了2CD0和独立2D00，详见本文件末尾安全点。

## 新参考项目与L3后续风险

- 已克隆`https://github.com/wynnmod/s5m2-emulator`到`_scratch/upstream/s5m2-emulator`；本次固定commit `ff6f8f521f414ae70c88115d0c6d4950cfc8fb6e`。对照报告`_scratch/phy-round-review/s5m2-reference-20261202.md`。
- 该项目是A53/sc2006平台、宿主装载Linux/RTOS的运行参考，不含可直接替代S1 loader DDR/PHY训练的实现。借鉴NAND搬运/完成分离、metadata审计和大块pmemsave验证；不复制其S5M2地址、OOB或RAM补丁。
- 只读审查新增风险：S1 NAND模型在S1_NAND_BOOT下始终对READ PAGE的row清bit6；L3已见原指令直接传physical page，可能导致奇数block/BBT192映射到前一偶数block/128。尚未动态到达L3，不据此立即修改控制器。首次L3需同时记录raw row、命令、实际page、OOB与目标RAM，区分row处理、FIFO和metadata问题。
- 原厂loader/program与现有三份NAND均保持不变；没有创建新NAND。

## 后续

1. 通过命令后观察W1C、两lane1C8清bit0及2B44的下一308，按新的动态来源独立处理，不能借用旧请求token。
2. DDR整体返回应优先核对**body7B100124调用7B1010B8→7B100128**，不要混淆prefix18C。L2 body170的NAND加载返回174、1A8→23C→264→PC0为待动态核实的L3交接链。
3. loader2真正返回并到达loader3后，在新副本修正C9/BBT/program OOB；program装载成功须在L3装载调用返回（映射后ARM base+210，释放次核前）全量RAM字节/哈希匹配03_program.bin，再确认自然交接130004，不能只凭PC到达。
4. L3最小metadata只读审查见 `_scratch/phy-round-review/l3-metadata-review-rsp-review-20261202.md` 和审计JSON；仍未创建新NAND。


## 本次完整安全点：bank C 整个29EC成功，停在bank D首500

- 四阶段正式归档依次为`phy-outer309-20261202-02`、`phy-outer110-first-20261202-01`、`phy-outer110-second-20261202-01`、`phy-outer340-20261202-01`。各自build/native/suite6/6/regression4/4/default-off/NAND checks全exit0，STR总结依次17/18/19/20组。首轮失败-01仍保留，不计成功。
- 第二110仅由first2C40成功及真实五写188=03E0FFFF、104=789A3CE0、108=710E4A56、D8=0E71B1A9、DC=8764C232授权；旧46B0/47F8来源、缺失/重复/错序/污染/恢复/跨bank/重放均拒绝。
- 新2D00仅由合法第二2CD0 one-shot产生；任意本bank额外写耗尽。仅此新340清bit28并生成fixture low2=3，不借旧4828来源。真实2D18/r0=0、2D30的100=24000003。
- **bank C整个29EC已自然成功**：真实7B102D90/r0=0、7B1036F0/r0=0；guest自己写1C0=010483E0、1AC=3270。没有把此前零采样不变外推到这些guest配置写。
- 接着自然进入bank D，7B102A38写前r0=7C3D/r2=50000000；7B102A50/r0=AAEEC，D bank100=50000000。尚未授权bank D后半段，不能据C bank成功宣称DDR整体返回或L3已到达。
- native observer修正了新旧两次相同340完成的锚点歧义：显式要求outer340阶段恰有两次匹配，其它旧阶段一次，并从第一个旧4828继续核对18+22扫描及新请求尾部；不能用max误选新2D00之后的空序列。
- 最新模型、维护源、实际构建header已逐字节一致；qarm/driver/probe从second110阶段起一并记录源码hash并冻结，完整观测器文件另存checkpoint。
- 原厂L2/L3/program SHA复核通过，现有三NAND的每阶段CRC/payload检查通过，没有新NAND，没有guest指令改写、host写ready/PC/mailbox或预载program。实验仍依赖显式PHY fixture和既有QEMU CPU适配，不代表物理DDR训练。
- 收尾QEMU进程0、所有本轮验收结束、未提交或推送。自动总目标仍未完成；可继续授权范围内的下一bank。汇总回执：`_scratch/qemu-rtos/nand/checkpoint-resume2-20261202/receipt.json`。

### 最小下一步（优先于旧“后续”列表）

1. 先读最新checkpoint/native和`model-phy-outer340-20261202-01`；无需重做旧18点、22轮和GUI探索。
2. 对照C/D的真实2A38写前dump、param、selector及此前来源。D的mode0 selector是51、C是54；不要全局删除bankC门限或一次授权D/F/E。先为实际D500独立来源做最窄扩展及真实STR负例，再捕获它的后继请求。
3. bank调用顺序是C→D→F→E；4bank29EC之后还有3040及尾部。整体DDR完成点仍是body7B100128，而不是单bank返回。
4. 自然到L3时优先核实NAND raw row清bit6的阶段冲突；不要直接全局关闭boot flag，它还控制FIFO/flush/prefetch。详见最新s5m2-reference报告末尾L3原指令补充。
5. 之后才创建独立metadata-only NAND副本；program加载必须在L3实际ARM base+210、释放次核前全量RAM匹配03_program.bin，再观察自然130004交接。

## 续接第三安全点：D500→D340六阶段封存，下一阻塞D49CC首轮

- 本次从上面的C完整返回安全点继续，正式封存`phy-d500-20261202-01`、`phy-d110-20261202-02`、`phy-d308-20261202-01`、`phy-d309-20261202-01`、`phy-dlate110-20261202-01`、`phy-d340-20261202-01`。六阶段build/selftest/native/suite6/6/regression4/4/default-off/三NAND检查全exit0，STR总结依次21/22/23/24/25/26组。
- D500来源独立：原生C/D2A38写前仅104的54/51不同，high/param相同；合法D4454后准确十写（包括第二次11C=41000601）形成D专属FSM，不复用C post-mode0 token。D500自然2A50/r0=0，100=40000000、148.low2=3。
- D首110只由D500成功与实际16写形成独立来源；D308只由该D110与实际11写形成来源；D309为成功D308后的独立一次性token；晚期D110只由D309与80A0=bit28/0/bit28三写；D340只由晚期D110的一次性token。任意本bank额外写耗尽对应来源；未放宽F/E或D后续扫描。
- D110首轮`phy-d110-20261202-01`在旧测试的完整16写负例处失败：此前C跨bank负例已留下D8C30=80000002，新增D110后那条来源实际合法。根agent将缺配置负例在live链前显式写D8C30=0，成功helper在新D500链前显式80000002；新label-02完整通过，失败-01日志保留、不算成功。不是PHY来源放宽或构建失败。
- 所有D新请求写前都与对应旧C main/high/param全量比较相同（D500除selector）；各`analysis-*`回执保存差异与原始写序。没有从相似终值直接授权后继。
- 最新D340已自然`7B104840/r0=0`返回，`7B10485C`处100=24000003，guest通过low2检查。
- **当前明确阻塞是D首个round308：7B1049CC写前r0=7C3D/r2=30800000/r5=8，100=24000003、12C=7、1C8=85、148=0、1A0/1AC/1D4=0、1C0=000483E0；7B1049E4/r0=AAEEC，100保持30800000。** D340→该请求正好29写，主/高/参数与旧C round308写前全量一致；尚未授权此D49CC请求或后面17轮。
- `model-phy-d340-20261202-01`与维护源、实际构建header逐字节一致。header SHA=`911988b01f05906b55a56ae514bcb63eaa8202447527911c5256f61fe439fa31`；test SHA=`12f535efb70c2979629d4742fbb9de0d377eba7f55b75f76f501f697e6ab9e91`；probe SHA=`17cd368ef4a3884e3cc28d32905a54fcae6434dce6989ca5027876af66e08a4e`。qarm实际10秒timeout及driver hash保持上轮值。
- 原19个C/mode0完成谓词与上一轮outer340逐字不变，五个mode0 helper不变；专门源码审计通过，native无write_reg/write_mem调用、仅loader1预载、NAND写禁用。证据`_scratch/qemu-rtos/nand/source-audit-phy-d340-20261202-01/verification.json`。
- 汇总安全回执`_scratch/qemu-rtos/nand/checkpoint-resume3-20261202/receipt.json`已校验；原L2/L3/program SHA、六阶段归档/源hash通过，QEMU进程0。没有新NAND，没有commit/push/reset，旧修改全部保留。两项只读子agent已结束，报告在`_scratch/phy-round-review/d500-*-review-20261202.md`。
- 仍是显式PHY软件fixture，physical_training_proven=false；bank C完整成功，bank D29EC尚未完整返回，DDR整体/L3/program均未完成。原上游L3 rawrow bit6风险仍待自然到L3动态核实，不能全局关bootflag。

### 下一最小单元（优先于前面旧“最小下一步”）

1. 先读上述checkpoint与`_scratch/qemu-rtos/nand/analysis-phy-d340-20261202-01-round308/verification.json`，再读`_scratch/phy-round-review/d-round308-next-20261202.md`；不重做C或旧六阶段。
2. 为**第一个D49CC**建立独立D340→29写FSM，匹配已捕获表与tuple；不能借C的cal_post340_step，不能一次放开D余下17轮或F/E。真实STR补手写/缺失/重复/错值/错序/额外写/恢复/跨bank/重放及直接后继负例。当前D340测试中立即D308负例仍应拒绝，因为它没有29写。
3. 新stage native先验证D49CC首轮自然成功，再实测第二个D49CC写前/返回并保持拒绝，按实际tap/index来源再继续；不要预先假定整个扫描或bank D成功。唯一新label调用`verify_phy_stage_recorded.py ... --stage NEWSTAGE --summaries 27`全验收并归档。
4. 本轮各prepare、analysis固定输出与checkpoint脚本均已执行，不能重放覆盖证据。通用只读`analyze_d_next_20261202.py`可用新label/capture输出；相同成功码多次出现时必须显式`--from-count/--from-index`（D340来源用了两个成功110中的第二个），不可用max含糊选锚点。
5. 总目标继续有效。本次系统handoff不是用户停机；继续D→F→E与3040/尾部直到真正7B100128，再按既定L3/program全量字节与自然交接验收。新会话若自动goal为空应按用户明确继续重新建立，不能因旧goal未继承停止工作。

## 续接第四安全点：D首round308成功、point9真实输入已捕获

- 新增正式阶段`phy-dround308-first-20261202-01`，只授权bank D自有D340成功后精确29笔写入形成的第一个D49CC。没有借C的`cal_post340_step`，没有产生低两位、1A0/1AC/1D4样本或下一点令牌。准确正例是D round308 index8/tap85成功后`100=20800000`。
- 完整验收归档`_scratch/qemu-rtos/nand/validation-phy-dround308-first-20261202-01/receipt.json`：build/selftest/native/suite/default-selftest/NAND-check/archive均exit0；STR 27 summaries，suite6/6，regression4/4；source SHA为header `57a9417bfdfe3c3ef189781786baa6592c9cde38202ac5f3aee9c9ce00cbd0f9`、test `b5ab858fe7f37b755a160bbbb6b4e4f99ab303e6e73005dd752a38685c9c747a`，probe `b803952621ab65ee2b7e1c81a7fa8cbe3b6bb749736496bbd15358a6712b501a`。审计`source-audit-phy-dround308-first-20261202-01/verification.json`确认原19个C谓词与五helper不变、observer仅loader1预载且无guest写、NAND写禁用。checkpoint`_scratch/qemu-rtos/nand/checkpoint-resume4-20261202/receipt.json`验证通过：六旧阶段及新阶段全在、原loader2/3/program SHA不变、QEMU 0、未新建NAND，bank C complete但DDR overall/full firmware/L3仍未完成。
- D第一round自然成功，随后同函数第二次D49CC确认为index9/tap=`0x95`：写前`100=20800000`，`12C=7`,`1C8=95`,`1C0=000483E0`,`148=0`,`1A0/1AC/1D4=0`；仅间隔六写`12C=0,6,0; 1C8=95; 12C=7;1C8=95`；第二请求当前自然拒绝`r0=AAEEC`,`100=30800000`。`analysis-phy-dround308-first-20261202-01-round308next/verification.json`通过，main与真实C第二点快照一致，high/param与保存的C快照一致，差异全空。源固件listing静态循环index8..25，不能据此一次授权后续17轮；新准备脚本`_scratch/prepare_dround308_point9_20261202.py`只对第二请求六写单独授权，point10仍设计为拒绝。
- 只读静态review`_scratch/phy-round-review/dround308-first-review-20261202.md`未见状态机阻断性缺陷；指出第一阶段probe未对第二请求校验index/tap。第一阶段归档因此按实际观测可读但采集断言有缺口；拟议point9阶段observer已补`r5==9`及tap95断言，需新阶段验收独立证明。审查未运行构建/QEMU；其报告不是动态证据。
- point9阶段首次验收label`phy-dround308-point9-20261202-01`保留为失败证据：build通过，但selftest命中上一阶段遗留的point9拒绝断言；该状态机扩展后point9应成功。经静态复核修正真实STR正例/跨bank后D正例，唯一正式label`phy-dround308-point9-20261202-02`完整验收通过，STR28、suite6/6、regression4/4、NAND/archive全exit0。只读review`_scratch/phy-round-review/dround308-point9-review-20261202.md`认为最新版本无静态阻断，建议point10拒绝例用完整tap序列，native显式断言样本寄存器零；这些P3覆盖改进可并入后续阶段。新audit与checkpoint通过；point9点位实测成功，point10 (r5=10/tapA5)已在当前stage实测拒绝。
- 当前下一点证据在`_scratch/qemu-rtos/nand/analysis-phy-dround308-point9-20261202-02-round308third/verification.json`：point10六写为`12C=0,6,0;1C8=A5;12C=7;1C8=A5`，前后状态为100=`20800000`/拒绝后=`30800000`；显式`from-count=3/from-index=2`选D成功D308锚点，完整C point9 main仅tap 1C8 从95到A5变化，样本0148/01A0/01AC/01D4均为0。listing扫描静态上界25不授权其余点。下一步只基于`model-phy-dround308-point9-20261202-02`为point10建立D独立六写令牌和真实STR测试，point11必须拒绝；stage应增加observer检查index10/tapA5成功与index11下一次拒绝，同时明确断言样本寄存器为0。唯一新label、完整验收STR29组、归档后再审计/checkpoint。
- point10实现脚本`_scratch/prepare_dround308_point10_20261202.py`已基于本checkpoint与point10 analysis写好，但尚未执行/验收。只包含point10准确6写的D专属令牌，并新增point11完整tapB5 negative与样本零断言；目标唯一label建议`phy-dround308-point10-20261202-01`，stage `dround308point10`，summary29。当前改过但未验收的源SHA：header `ba04d7fd9276fd9fb7c592bb51adac69795398b776ca44b9d643cc2bbcaed31f`，test `7bf2fc3bf0a3639469bbddbc509327769fc8725414328bc54c4f1d64825d9627`，probe `b8d8da89fa48266659f1fb203378c55403ac50d0dd131f229da0adf4eaeaa28d`。正式point10 stage需从point9模型单元验收其code/test/native/SHA后归档，任何失败用新label并保留原失败记录。
