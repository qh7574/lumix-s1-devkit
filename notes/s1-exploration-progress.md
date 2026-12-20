## 2026-12-19 · explore-279观测合格但owner QEMU非正常退出

- 使用与278完全相同的GPU080 binary/plugin、receipt、runner variant和固定2048/600秒预算，在独立新盘279上运行。自然日期、fresh menu-open batch360/event1364、真实HALF event1414/1424边沿及自然route1返回、fresh返回batch376/event1430均合格；独立post-return窗口128/128 distinct tick（4036–5721），逐条输入释放且route1/modal0，结构型swap predicate通过，GPU health full_checks795，无fault，object read 287416/4259840。
- 279 runner outcome `gpu077_menu_return_128_observed`、runner exit0，但owner QEMU `-9`；必须单独记录为非正常退出，不声称owner正常退出。固定`_scratch/qarm.py`的`QemuArm.__exit__`发送QMP quit后若proc尚存便立即调用proc.kill；steer要求保留该退出结果，不再修改这条路径或重跑。
- 监督者21:29已目视279 batch316 HUD、360菜单、376返回HUD并确认吻合；其核对278/279输入清单25341项一致、两块不同工作盘且分别重数128个不同tick。279的画面与观测链复现已确认。QEMU owner仍为-9，必须独立注明为非正常退出。
- 279原始图像：HUD `_scratch/s1-explore/explore-279/guest-316-88cbe800.png`，菜单`guest-360-88cbe800.png`，返回HUD`guest-376-89411800.png`。启动命令、程序与receipt身份、runner源码hash、帧及tick逐条证据见协调索引 [_scratch/s1-coordination/pi-dual/a/repro-278-279-evidence.txt](../_scratch/s1-coordination/pi-dual/a/repro-278-279-evidence.txt)。固定qarm清理路径发送QMP quit后立即kill仍存活owner进程；本轮不修改该公共源或冻结文件，也不再开同配置case。

## 2026-12-19 · explore-278完成128 distinct释放tick

- 新独立盘manifest锁定GPU080 QEMU SHA `e620660ee9abab57dac408be4fd01913c87208ff6a8b3f4b3dc2ae49b3e580f6`与receipt SHA `5a6a6a106af6abe736d9725fe6d1643fb510eef9a04fdc2eb47557bb854c537e`。同轮自然日期提交`saved=1 / clock_valid=0100`；menu-open fresh batch360/event1388。HALF event1438置1/readback1，event1446置0/readback0，原厂自然返回route1/handler0x58b7d7/selector0x1001/modal0；fresh menu-return batch376/event1452。
- 独立被动窗口`post_return.scans`共128条，128个不同tick，范围3963–5666；逐条GPIO HALF释放且raw/logical/ADC2为0、route1/modal0。`post_return.qualified=true`、`return128_qualified=true`。GPU health full_checks=802，无GPU fault/poison/slot limit；对象读287416/4259840 bytes。runner outcome `gpu077_menu_return_128_observed`，runner exit0、owner QEMU return0，vm.lock空闲，无残留QEMU。
- 新child的调用点/栈谓词通过：观察到旧frame `sp/r4=0x3902118/0x3902128`与另一frame`0x3902150/0x3902160`，两者同一原厂swap PC/LR/surface及固定固件代码身份，均8-byte对齐且`r4=sp+0x10`；所有已观察swap均qualified并完成自然return和slot rotation。
- 监督者21:18已确认278 batch316/360/376画面，并独立重数128个不同state.tick；HUD `_scratch/s1-explore/explore-278/guest-316-88cbe800.png`，菜单`guest-360-88cbe800.png`，返回HUD`guest-376-89411800.png`。逐条状态和固定输入/source identity见上方证据索引。不扩展为固件正式PASS。
- 278与279两块不同工作盘均达到自然输入闭环、fresh阶段帧及128 distinct释放tick，并已按21:18/21:29 steer完成监督目视/独立重数；279 owner QEMU `-9`作为非正常退出单列。输入、启动命令、源码/二进制身份、帧与逐条tick索引见`_scratch/s1-coordination/pi-dual/a/repro-278-279-evidence.txt`。不再重复开机，正式PASS0，等待监督核验。

## 2026-12-19 · explore-277菜单fresh帧前置条件未满足

- GPU080 identity与2048/600秒receipt实际核对正确；自然日期提交`saved=1 / clock_valid=0100`，随后CENTER down/up QOM edges event516/532。event532已观测route2/selector4098，但GPU047 menu-open fresh capture仍missing，阶段帧额度未验证；原menu-return继承器因此以`gpu077_menu_return_prerequisite_missing`停止，HALF未触发。
- 只有initial frame batch5/event23 verified，区域/date/menu stage均missing；trace中没有`S1_GPU fault`、poison或slot limit，GPU health full_checks=284，对象读8632/4259840。modal transition为575→0→14→0→156→0。owner QEMU=-9，runner0，vm.lock空闲且无残留。
- 本轮不验证HALF自然返回或第二caller白名单。失败目录与trace保持封存。与276的post-return caller-stack拒绝不同；新盘278按相同固定配置一次性验证自然menu-open fresh frame是否出现，保持fresh frame资格前禁止HALF输入；若再缺失，停止同配置动态重试并针对阶段帧证据分析。

## 2026-12-19 · explore-276自然返回及swap caller白名单边界

- GPU080 manifest固定QEMU `e620660ee9abab57dac408be4fd01913c87208ff6a8b3f4b3dc2ae49b3e580f6`、receipt `5a6a6a106af6abe736d9725fe6d1643fb510eef9a04fdc2eb47557bb854c537e`。新盘同轮日期自然保存`saved=1 / clock_valid=0100`，menu-open fresh frame batch354/event1358。HALF event1404按下并读回1，event1414释放并读回0；原厂自然返回route1/handler0x58b7d7/selector0x1001/modal0。fresh menu-return帧batch368/event1420。
- 独立被动窗口取得9个不同全释放ticks：3852/3872/3883/3898/3910/3920/3931/3942/3954。GPU health无拒绝，累计对象读273024/4259840 bytes。event1452出现原厂swap CPU2入口；提交event1454时，帧在(interleaved submit) CPU/LR/PC/寄存器/type1/flags1/surface等与既有受信producer匹配，但entry caller frame为`sp=0x3902150/r4=0x3902160`，GPU077 observer仅接受`sp=0x3902118`，因此runner按 `incremental swap producer identity or count mismatch` fail-closed停止。无GPU fault；128 ticks未完成。owner QEMU=-9，runner=2，vm.lock空闲，无残留。
- explore-248与276的调用点/代码身份已静态比对：两轮完整program SHA均为`1fd2db11...cca0f06`，swap PC `0x38f5e2` 16-byte窗口完全一致，SHA `a2a33e7b58b253232f0b9c9fa5239984967b542072e0df985b7892c8bc33dc0d`；固定postboot1调用点`0xf6b2dc`到`0x38f5e2`、返回`0xf6b2e0`。该函数入口`0xf6b2d0`保存r4/r5/r6/LR，使用r4保存输出槽，并在swap返回后写`[r4]`。两个有效观测布局分别`sp/r4=0x3902118/0x3902128`和`0x3902150/0x3902160`，均满足`SP%8=0`且`r4=SP+0x10`，同CPU2/LR/PC/surface/G窗口。GPU080 child由绝对地址名单改成检查该对齐与输出槽不变量，同时保留packet、interleaved submit、natural return同栈、surface/G/ABI/slot rotation检查。此结构谓词已在278动态通过。
- 276阶段图路径供监督者目视：HUD `explore-276/guest-308-89411800.png`，菜单实际路径`explore-276/guest-354-89411800.png`，返回HUD `explore-276/guest-368-88cbe800.png`。监督者20:58已确认276 HUD→菜单→返回HUD；脚注中的菜单PNG basename已按steer更正。不把画面确认扩展为128 tick通过。
- 下一步只整理/保存证据并按最新steer等待监督核验；不再启动新盘，不修改公共qarm或冻结文件。本轮已完成两盘观察链但279 owner QEMU非正常退出，正式PASS0。

## 2026-12-19 · GPU080有限累计读取预算与边界验证

- steer27 20:16目视275 batch316 HUD、360菜单、376返回HUD，确认1MiB `S1_GPU_OBJECT_BYTE_CAP`命中并poison，要求按实测推算长观察所需的有限累计读取额度，保留来源/范围/单次大小/溢出/到限保护与其它限制，针对性边界测试后直接新盘验证128。
- 275数值：首deny `poison_reason=13`、bytes1048576/1048576、submit186、events795；最终live D=191、W=1。按完整刷新估算，128个后置tick至多按191*40+56=7696 bytes/submit计，128 submit=985088 bytes；叠加已消耗1048576和25%观察余量得2279936，向上取整成3145728（3 MiB）。cap严格有限，达到即poison；下一次实验再检查真实消耗。
- 独立GPU080从诊断父GPU078继承完整40-byte D、56-byte W读取，仅更改header累计hard cap 1048576→3145728。每次读取的单次大小、RAM来源、逐页identity/region/offset/span、溢出检查与到限poison不变，slots4095/event cap4096、对象预算4259840、stream131072、GPU health、原厂输入门、2048 events/600秒、帧与其他fault guard不变；ABI相同。GPU079 prefix读候选不运行，因新steer要求保持单次大小。
- GPU080 binary SHA `e620660ee9abab57dac408be4fd01913c87208ff6a8b3f4b3dc2ae49b3e580f6`，receipt SHA `5a6a6a106af6abe736d9725fe6d1643fb510eef9a04fdc2eb47557bb854c537e`；compile/link0/0、symbols、ABI、输入不变性与runner25341输入预检通过。
- 用GPU080 staged header跑现有离线C对象生命周期/预算harness。首次失败是测试硬编码`submits<30000`，先于3MiB边界触发；记录在 `_scratch/s1-explore/device-build-001/gpu-080/object-budget-boundary-first-failure.txt`。将循环保护改为 `S1_GPU_OBJECT_BYTE_CAP / S1_GPU_OBJECT_D_BYTES + 2`，未删断言/测试。完整重跑通过：页映射/CPU身份/GDB失败闭锁/slot-event上限/精确cap poison/poison后无读取。
- 当前待新盘276检验返回后128个distinct tick和fresh帧。275和前两轮均未达128；第二盘完整闭环未通过，PASS0。

## 2026-12-19 · GPU079保持1MiB上限的降读候选（未运行，后被steer取代）


- explore-275确认 GPU078 bytes_read 精确到1048576后 `poison_reason=13=S1_GPU_OBJECT_BYTE_LIMIT`，首拒绝为job2 texture_range；events=795，submit=186，活跃D对象约191个，slot/event限制并非原因。返回HUD的fresh batch376存在，但GPU fault后不使用RAM作像素证据；只取得5个不同释放ticks，owner QEMU=-9。
- GPU079在相同1MiB总读取上限下减少重复快照：每次submit重新读取所有live D header中参与别名归属/映射/尺寸/stride判定的前20字节，W header仍读全56字节；live匹配alias路径用当前CPU及映射保护重新读取并比较完整40字节D header，现有资格门和完整别名集合不变。精确等于1MiB不再过早poison；之后任何正长度读取在预检时因预算不足而poison，不越界。GPU075 ABI unchanged。
- 新构建继承GPU078诊断日志，输出在`device-build-001/gpu-079`。QEMU SHA `fb73e619780baaea1c1ad08bdd1965c51365319e7f871491624797b0e11eba0c`，receipt SHA `3637b6277384e2be885207fb9580133af54c09ce816ed8e39fac44f7acb279eb`；编译/链接0/0、dynamic symbols、ABI、输入哈希完成，runner预检25342项通过。独立runner固定此binary、plugin、receipt与全部staged输入，2048 event、600秒及对象/stream/输入/GPU保护不变。
- 尚未动态验证GPU079；下一新盘276检查poison与128不同scan tick。仍需第二盘完整复现，PASS0。

## 2026-12-19 · explore-275首次拒绝原因确认

- GPU078 receipt `7b45fedc2133fdde41b321bb9f737431ef0817d5b2e86aa0e05295d2647de10b`与QEMU `8145f7ea953c3a6fbab87688bd2f5e3e17cbd1b42aa2a2d2481d6438fde241a6`被native-manifest实际固定；新独立盘完成自然日期保存、菜单batch360与HALF返回route1，fresh返回frame batch376/event1440。
- 回HUD后5个不同全释放原始扫描tick；event1466/trace52511停止于 `S1_GPU fault reject=0 failed=22 skipped=0`。首deny trace52498为job2/mode2/texture_range，DMA0a0aae00/21504 bytes；新增GPU078字段 `poison_reason=13 object_bytes=1048576/1048576 submit=186 events=795`。固定头文件枚举13=`S1_GPU_OBJECT_BYTE_LIMIT`，所以首因已确认是1MiB生命周期对象读取总预算耗尽后poison，不是4096 event或4095 slots容量。fault后RAM不作为像素证据。
- runner return2，owner QEMU=-9，不记正常退出；vm.lock释放且无残留。菜单和返回图路径 `_scratch/s1-explore/explore-275/guest-360-88cbe800.png`、`guest-376-89411800.png`交监督者目视，尚未记录275视觉结果。
- 后续在保留相同1MiB总读限制与所有访问授权、映射、身份、alias集合、GPU故障保护下，分析/减少重复读取；禁止加预算、充值、忽略poison或放宽DMP/texture范围。暂未修复；128 tick与第二盘完整闭环未完成，正式PASS0。

## 2026-12-19 · GPU078干净诊断构建完成，待新盘275


- 原`gpu-078`编译/链接均0，但Python `binary`未定义使验证中断；保留旧目录、日志和receipt，未将其补写为有效产物。未提交resume尝试还存在源码替换、JSON换行及旧脚本SHA问题，已撤去恢复旧产物逻辑，改为全新`gpu-078-rebuild-001`。
- 修正继承recipe的STAGE/ABI绑定；显式`--check-inputs`提供只读计划核验（替代旧`S1_GPU078_CHECK_INPUTS`入口），两个diag70锚点分别唯一检查，JSON使用真实换行。冻结父项与所有源输入保留；仅追加原4条上限deny日志的poison_reason与object_bytes，不改变任何GPU访问许可、预算或拒绝行为。
- 干净编译/链接0/0、动态符号与构建后输入SHA通过；ABI S1GPU=22646368、S1GPUImage=82016、S1GPUObjects=1572720、ObjectRecord=200、Observation=184。binary SHA `8145f7ea953c3a6fbab87688bd2f5e3e17cbd1b42aa2a2d2481d6438fde241a6`，receipt SHA `7b45fedc2133fdde41b321bb9f737431ef0817d5b2e86aa0e05295d2647de10b`。
- 新独立[gpu078_menu_return_probe.py](../tools/s1_explore/gpu078_menu_return_probe.py)固定上述receipt/QEMU/plugin/staged输入并保留GPU077父身份，继承既有2048-event返回后继和全部输入/像素/故障限制。25355项完整继承输入预检、26项host测试与diff-check通过。早期预检失败原因：GPU076/GPU077父校验接口不匹配、staged局部变量遗漏、系统库不能作为仓库内runtime pins；已修正，库仍以receipt哈希核验。没有删除失败测试来宣称通过。
- steer27 20:06确认274 batch320 HUD、365菜单目视，催进新盘275。现存VM锁空闲、无QEMU；提交此安全点后立即用275取首次poison原因，不再盲跑旧配置或扩展审计。273返回后最高11/128 tick，第二盘完整闭环未完成，PASS0，B/Dot暂停。

## 2026-12-19 · GPU078诊断-only子构建准备

- explore-273/274均真实回到route1；监督者已目视273返回HUD。两轮随后都在GPU对象纹理读取中断：273首见job2 texture_range且failed22；274 job13 texture_read、job14 texture_range且failed2。现有diag70可见registry poisoned但未打印首次`poison_reason`或累计`bytes_read`，总失败计数不同，暂不判断相同根因。
- 新增 [build_gpu078_diag.py](../tools/s1_explore/build_gpu078_diag.py)：以已固定GPU077 receipt/binary/source为父项，构建路径尚未执行。唯一源码改动是在既有4条上限的diag70 deny trace加`poison_reason`和`bytes_read/1MiB`，不更改访问判断、容量、input、tick或GPU fault保护。输入计划只读核验通过。
- 下一步提交此A线安全点后生成隔离GPU078，核对receipt/符号/输入，再用新盘275取得首次拒绝原因；按steer27不再盲跑273/274配置。若证实1MiB累计登记读取上限，寻找不增加上限且保持原始证据/门控的最小降读取方案。B/Dot暂停，正式PASS0。

## 2026-12-19 · explore-274 第二盘自然返回与不同首拒绝

- 第二新盘日期保存、菜单fresh batch365/event1394后，HALF down1444/readback1、原厂回route1 scan1454并finally release0/readback0；再次证明输入可自然返回路由，但尚无fresh返回帧和全释放tick。event1462 GPU fault failed2，owner QEMU -9，不作正常退出。vm.lock释放，无QEMU。
- 对比首拒绝：274 job13/mode2/texture_read，dma0a0a3600/15360；随后job14 dma0a0a7200 texture_range且object registry poisoned。273首可见job2 texture_range，dma0a0aae00/21504，registry已经poisoned，failed22。不能仅按总计数认定同根因。
- 监督者19:25目视273 batch316 HUD、360菜单、376返回HUD；按steer27转查首故障批次/命令和具体拒绝，不再盲重试；允许有证据的隔离A子构建最小修复，原fault/input/boundary guards保留。当前无新构建，下一空号275，正式PASS0。

## 2026-12-19 · explore-273 HALF自然返回与GPU故障

- 新独立盘从GPU077/C4C1/HALF0/lens-release-high/date保存链运行，fresh菜单batch360/event1396已获严格帧验证。HALF event1446设1/readback1，event1454/tick3705（elapsed22）自然返回route1/0x58b7d7/0x1001/modal0，finally释放0/readback0；无Guest状态写入或输入门绕过。
- fresh menu-return batch376/event1460：[_scratch/s1-explore/explore-273/guest-376-89411800.png](../_scratch/s1-explore/explore-273/guest-376-89411800.png)，仅交监督者目视。独立被动窗口先观测3个HALF debounce余留扫描，然后11个不同全释放scan ticks（3759..3878）；尚非128。
- event1498/trace53217出现 `S1_GPU fault reject=0 failed=22 skipped=0`，立即停止；diag70 image-denied poisoned=1/verified=0、diag59 texture_range job2 mode2涉及0a0aae00/21504，随后其它小纹理亦拒绝。不放宽poison或texture保护，不采fault后像素。runner2，owner QEMU0、无QEMU残留、vm.lock空闲。对象仅用278656/4259840。
- 封存273后仅以新盘274做一次同配置独立复现，分开记录自然返回和完整128扫描结论。正式PASS0；B/Dot暂停。

## 2026-12-19 · explore-273 独立后继准备

- 用户仅授权Pi执行A，B和Dot暂停；遵照steer27保留272已验证依赖 `gpu077_menu_tap.py` 原样，新建独立 `gpu077_menu_return_probe.py` 及2048事件receipt。继承C4C=1、HALF基线0、lens-release-high、GPU077和日期保存/真实CENTER输入，原入口可复跑。
- 272菜单fresh frame在event1422、最后释放scan1472，1536上限只剩64事件，无法覆盖菜单返回及128原始扫描；后继仅扩到固定2048 events，600秒/4259840对象bytes/131072 stream bytes/CENTER768 stops与128 tick/8次press-release扫描/8帧/故障保护不变。旧1536 receipt仍单独核验和记录。
- 新后继截获原菜单tap观察完成安全点，仅在fresh菜单帧、原route2/selector4098/modal0及释放/输入门/事务条件合格后发单次HALF GPIO高电平；通过原厂扫描等待回route1，最多8个scan，嵌套原始execute保留128 tick限制；finally释放0并读回。随后新建全释放被动ScanStops窗口，最多原768局部事件及2048总事件，不延长持键；采集128个不同原始scan tick及fresh menu-return帧。
- 输入23998项SHA复核通过；既有菜单/日期回归17项和新增host负控3项通过，compile/diff-check通过。系统没有pytest，改用仓库原生unittest+PYTHONPATH；早期语法/命名错误均在VM启动前修正。尚未启动273，不声称菜单返回、128 ticks或第二盘通过。

## 2026-12-19 · explore-272 C4C high 单变量对照

- explore-272 已在新独立盘运行。专用 observation `gpio_7f081c4c_comparison` 记录 `s1-input-gpio-7f081c4c-bit4` value/expected=1、event0；HALF baseline QOM readback=0。`startup_lens_release_check` 在 Guest 首条指令前 readback=true，lens-release-high owner preload 未重复写入。
- 日期保存 `saved=1 / clock_valid=0100`，原厂 confirm dispatcher 于 event1214 返回 route1/modal0，首个合格释放 scan 为 event1310/tick3435。MENU/CENTER 释放 ready ticks `3446/3460/3475/3486`；真实 QOM down/up edges 为 event1318/1334，readback=false/true。
- CENTER 后 observation 于 event1334 进入 route2/selector4098，随后 batch360/event1422 fresh frame scan 仍 route2/modal0。监督者随后确认该图是原厂 Image Quality 1 拍摄菜单且 Photo Style 高亮；这补足了此前画面语义待审的部分。runner 的限定字段仍为 false，因为本轮没有菜单返回或返回后128 tick证据。截图：[_scratch/s1-explore/explore-272/guest-360-88cbe800.png](../_scratch/s1-explore/explore-272/guest-360-88cbe800.png)；date-return：[_scratch/s1-explore/explore-272/guest-316-88cbe800.png](../_scratch/s1-explore/explore-272/guest-316-88cbe800.png)。
- runner outcome 为 `gpu077_menu_tap_observed`，owner QEMU return -9，安全退出并释放 vm.lock；GPU health `full_checks=667` 未显示违规。该 case 证明 C4C QOM 注入与专用 readback有效，不证明该路是 Lock Lever 输入或真机默认电平。
- 下一步遵照最新监督者 steer26：停止追查其它锁输入，准备独立后继以真实输入观察菜单自然返回 HUD，随后记录至少128个不同原始 scan tick，并在第二块独立盘复现。若1536-event窗口不足，仅给后继有界扩展事件容量，保持600秒及对象/帧/输入/tick限制。

## 2026-12-19 · explore-272 C4C high 单变量对照待运行

- 监督者确认 explore-271 的 batch308 为 HUD，batch406 仍显示橙色 Lock Lever、未开菜单；要求继续 C4C 单变量对照，无效后从 Lock Lever 提示触发分支反查，不盲扫电平。当前负责人状态为 Pi 执行 A、B 与 Dot 暂停。
- 新增 C4C runner `tools/s1_explore/gpu077_gpio_7f081c4c_probe.py`：仅添加 `s1-input-gpio-7f081c4c-bit4=1`，保留 HALF 基线 `s1-input-gpio-7f08103c-bit4=0`，在输入前记录专用 QOM readback 字段 `gpio_7f081c4c_comparison`。runner 同时覆盖 `power.install_startup_qom_hook` 与 `center._ORIGINAL_STARTUP_HOOK`，退出时恢复；不为 GPIO 赋予物理语义。
- 尚未运行 explore-272。运行前仍需按最新监督者指令复查 steer26、编号、vm.lock、QEMU 和输入清单，并确认 hook/readback、单变量配置及 `git diff --check`；随后在 git-write.lock 下按 A 线路径提交并启动新盘 case。

## 2026-12-19 · explore-271 GPIO C2C high 流程与 hook 读回缺口

- 全新 explore-271 日期自然保存为 `saved=1 / clock_valid=0100`，confirm 日期后原 dispatcher 返回 route1/modal0。MENU CENTER adapter 在4个不同 released-ready ticks `3370/3384/3394/3404` 后真实发出按下event1272与释放event1286，GPIO QOM边沿均读回；对应原始scan raw/logical=16。按键后仍为route1/modal0，`menu_open_qualified=false`，没有菜单返回或返回后128 scans结论。QEMU owner return 0，vm.lock已释放。
- case机器配置使用 `s1-input-gpio-7f081c2c-bit4=1`，但 `gpio_7f081c2c_comparison` 字段缺失。原因是 `gpu077_center_menu_probe._ORIGINAL_STARTUP_HOOK` 在模块载入时静态捕获了旧启动hook；wrapper 后续覆盖 `power.install_startup_qom_hook` 未进入最终 Observer。该 case 不能声称专用 QOM readback 通过。下一版需将 wrapper readback hook接入center模块使用的original hook位置，并确保最终tap observer继承它。
- 日期返回图为 batch308/event1238：[_scratch/s1-explore/explore-271/guest-308-89411800.png](../_scratch/s1-explore/explore-271/guest-308-89411800.png)；MENU后图为 batch406/event1482：[_scratch/s1-explore/explore-271/guest-406-89411800.png](../_scratch/s1-explore/explore-271/guest-406-89411800.png)。另有date-edit batch253/event1006。图像供监督者目视，不自行声明LCD或锁输入语义。
- 当前 checkout 的改动仍只有7个冻结B线 `tools/s1_live` 文件；A线进度、源码与状态文件本轮应按显式路径提交，禁止暂存B文件。

## explore-250 启动前状态核正

最初再次调用 `sudo run-in-ext4.sh` 时，sudo因bash无终端且要求密码返回1，runner没有执行。随后挂载与身份核验确认：当前进程已处于私有namespace，`/mnt`是tmpfs，`/mnt/e/Project/S1`是当前仓库的ext4 bind mount，身份为qh7574；这满足 `native_window_probe.require_private_namespace()` 的实际条件，可直接从该工作区运行，不需嵌套sudo。核验时 `_scratch/s1-explore/explore-250`不存在、`vm.lock`空闲且无QEMU残留。下一步按runner内部唯一owner锁直接启动全新250，B保持不动。

- 新增 [`gpu077_adc1ch4_probe.py`](../tools/s1_explore/gpu077_adc1ch4_probe.py)，在GPU077 startup-lens-release-high/date链上仅追加 `s1-input-adc-b1-c4=4095`，并在Guest observe前QOM读回；FULL GPIO、ADC0.5、RTC及其他输入保持原样。该值只被记录为“raw ADC override readback”，不命名物理键。`--help`、py_compile、diff-check和23987项输入pin检查通过；尚未动态运行。

- 新增 [`gpu077_adc1ch4_center_menu_probe.py`](../tools/s1_explore/gpu077_adc1ch4_center_menu_probe.py)，组合ADC1 ch4=4095启动读回与4 distinct released-ready route1 scans后的单次CENTER pulse；不驱动ADC0.5，保持原CenterInputAdapter dispatch/tick/finally释放保护及QOM边沿读回。`--help`、py_compile、diff-check及23989项GPU077 pin检查通过，尚未动态运行。

## 12 月 19 日 · explore-255 ch4实采确认后CENTER日期入口早退

- 新盘上startup ch4 QOM readback=4095；event25 原厂 CENTER sampler停点后的 `adc-state-json` 显示bank1 mask=127、local ch4 sample=4095、conversions=4，证明输入实际进入自然ADC转换。startup `s1-key-inputs-idle=on`及HALF GPIO bit4=0保持基线；无modal4a。
- 即使ch4真实采样为4095，日期入口CENTER down/up event830/914后仍在route32/modal14的原有graphics nested scan tick guard（elapsed143）停止；raw/logical均0，`route_input_gate.allows_input=true`，busy=[0,0]。date-return/menu fresh frames均missing，GPU fault未见，QEMU owner return -9，vm.lock已释放。图片仅有startup `_scratch/s1-explore/explore-255/guest-5-88cbe800.png`，供监督者目视。
- 结合251默认值早退、252完成date-return、253 ch4=4095早退及255自然采样=4095后早退，ADC ch4与流程差异目前不一致，且没有raw mapper/MENU dispatch证据；停止该对照，不给ch4赋予FULL/MENU物理语义。
- 下一步使用无ADC override的原CENTER MENU adapter，在新独立盘从日期保存/自然返回路径继续；若4个不同route1 released-ready scans齐备，才发一次MENU CENTER GPIO pulse。

## 12 月 19 日 · explore-254 loaded-program CPU身份门停止

- 全新独立盘，GPU077 startup lens-release-high与ADC1 ch4=4095 event0 QOM readback均成功。首条原厂checkpoint event1为CPU2、PC `0x130004`（程序身份字节匹配），GPU051 runner既有 CPU0身份保护立即停止；QEMU owner return `-9`、无GPU fault、vm.lock空闲。
- 停止早于自然ADC `adc-state-json` bank1 results[4]采样和任何CENTER边沿；本轮不构成通道实采或快门语义结果。无新PNG。explore-255用同一单变量runner及全新盘做一次 fresh retry，保持启动门与全部预算，不在254上重试。

## 12 月 19 日 · explore-253 ch4=4095后日期入口再次CENTER超时

- 全新独立盘，ADC1 local ch4 `s1-input-adc-b1-c4=4095`在event0 QOM读回匹配，startup lens-release-high preinstruction readback=true；固定预算不变。无modal4a、GPU fault未见，QEMU owner return `-9`，vm.lock空闲。
- 本轮还未到route1菜单。日期入口原厂CENTER down event826、finally release event928；route32/modal0后原始graphics扫描累计elapsed133，触发既有128 tick guard。`date_setup.actions`仅有未完成的open_date；date-return/menu frame stages均missing。没有发送route1 MENU CENTER边沿。
- 与默认ch4的251同样在首次日期入口的CENTER nested graphics tick guard停止；与ch4=4095的252则不同，252通过日期返回并进入旧ADC0.5诊断。当前自然波动/输入变量作用仍未分开，不能将ADC ch4解释为FULL gate。
- 下一轮加入只读 `adc-state-json` 取样：在原厂CENTER sampler自然停点读取bank1 results[4]并核对QOM设定值4095，确认ADC通道实际进入转换结果；不写寄存器/Guest。使用新盘继续同一有界对照，依据真实样本和日期CENTER门结果决定是否停止该变量线。

## 12 月 19 日 · explore-252 ADC1 ch4=4095 单变量对照

- 全新独立盘仅新增 `s1-input-adc-b1-c4=4095`，启动前QOM读回event0为4095；startup lens-release-high仍在Guest前读回true，FULL GPIO=0及其他输入保持原配置。该值只作为raw ADC对照，不声明物理键语义。
- 本轮自然完成地区/日期链并返回route1/modal0：日期 `saved=1 / clock_valid=0100`，GPU047 date-return fresh frame ledger batch322/submit event1190/readback event1192，截图路径 [_scratch/s1-explore/explore-252/guest-322-88cbe800.png](../_scratch/s1-explore/explore-252/guest-322-88cbe800.png)，仅供监督者目视。无modal4a、无GPU fault，QEMU owner return `-9`，vm.lock已释放。
- 返回后仍是既有MENU ADC0.5 diagnostic：press edge event1218写0、cleanup event1260写4095并读回；natural conversion/sample/filter出现，但 filtered source/raw mapper/store均为0，无dispatcher、route变化或MENU资格；以 `MENU raw scan tick budget exhausted` 停止。该单变量没有把ADC ch4变成已证FULL或MENU键。
- 下一步使用新编号253把真实原厂CENTER菜单适配器接到已能完成date-return的同一ADC ch4=4095对照链：保留4个released-ready route1 scan门，复用最后两个释放样本，单次CENTER GPIO按下/释放及QOM读回；不重发ADC0.5，不按键跳过未知提示。保持所有原预算/producer/frame guard。

## 12 月 19 日 · explore-251 原厂 CENTER 日期入口早退

- 全新独立盘、GPU077 startup lens-release-high双读回、固定1536 events/600秒/4,259,840-byte对象预算；无 `modal4a`，GPU fault未见，QEMU owner return `-9`，vm.lock已释放。
- 本轮在首次日期入口前真实发出原厂 CENTER GPIO：按下event115，释放event129；`center_edges` 的 down/up完整存在。原始流程进入route32/modal0，但后续 graphics/transaction busy 扫描从tick740推进至elapsed131，严格触发既有 `CENTER nested graphics scan tick budget exhausted` 并停止，未到地区确认、日期保存或返回后MENU。仅有初始Guest frame `guest-5-88cbe800.png`，不作交互画面结论。
- 静态复核确认 bank1 由原厂 `r0=0x14/r1=7` 采样全局ADC20..26，指针表为 `0x7f031014..0x7f03102c`，因此 `0x7f031024` 是 bank1 local ch4/global ch24；现有反汇编/转换证据没有把该ch4直接命名为FULL或证明其进入FULL raw mask。已证的FULL候选仍是 GPIO `0x7f081038` bit4 active-low→raw0x2→logical0x200；已证的ADC1 ch21范围128..240反而映射KEY_MOVIE。下一步先做ADC1 local ch4=4095的单变量对照，记录自然启动/route/CENTER门变化，不把结果预称快门语义。

## 12 月 19 日 · explore-250 日期返回 fresh frame与CENTER按键前 interleave 停止

- 全新独立盘、GPU077及固定1536 events/600秒/4,259,840-byte预算。上电前 lens-release-high双读回成功，modal `0x4a`为0；日期自然保存 `saved=1 / clock_valid=0100`，confirm dispatcher最终回route1/modal0。QEMU按owner安全停止，返回码记录见报告；GPU fault未见，vm.lock释放。
- GPU047 `date-return` frame ledger verified：batch310，submit event1166，readback event1168，路径 [_scratch/s1-explore/explore-250/guest-310-88cbe800.png](../_scratch/s1-explore/explore-250/guest-310-88cbe800.png)。该图只供监督者目视，不作LCD或菜单通过结论。
- MENU ADC路径未运行。CENTER pulse前观察到route1/modal0四个不同原始released-ready scan tick `3332/3344/3354/3370`，route input gate、GPIO/raw/logical/ADC2、LCD、RTC及事务条件均有效。随后通用CenterInputAdapter又从头等候三段release sample，原始ScanStops在图形 interleave cap停止；错误 `UI graphics interleave cap`，center_edges无菜单按下，QOM电平未被该菜单adapter改变。没有菜单打开/返回或128 post-return tick结论。
- 下一轮新盘新编号251：适配器复用刚记录的最后两个distinct release scan作为原adapter按下前证据，之后仍保留原有有界CENTER dispatch检查、128 tick限制、finally释放，并对按下/释放QOM做读回；释放后的自然scan确认仍由原adapter等待。禁止复跑250。

## 12 月 19 日 · explore-250 原厂 CENTER 菜单键验证适配器

- explore-249 的 MENU ADC0.5 diagnostic 在 route1/modal0、GPIO释放且 input gate ready 时，获得自然滤波 scan bit，但原始 mapper/store为0，无原厂 dispatcher 或 route变化；在原始128 tick窗口耗尽时安全停止。此结果不支持继续用该 ADC 值作为 MENU 键。
- 复核 `notes/s1-body-input-evidence.md` 中原厂对齐键名记录，`KEY_CENTER=0x10`；S5仅作为线索，不移植其地址/参数。新增 [`gpu077_center_menu_probe.py`](../tools/s1_explore/gpu077_center_menu_probe.py)，固定GPU077/启动lens-release-high runner链，静态 pin 23987项全部核验通过。
- 新适配器在确认日期返回后的 route1/modal0、原始 scan停点上要求4个不同tick连续满足GPIO/raw/logical/ADC2释放、route input gate允许输入、LCD4、RTC采样/状态稳定且事务空闲；随后使用该门内最新两个不同原始scan作为原 `CenterInputAdapter` 已完成的release证据，避免重复等候窗口；按下和 finally释放均做QOM读回。按下后的原厂 dispatch与scan窗口仍由原adapter约束。没有ADC0.5输入、Guest写入、队列改写或第二次按键。入口探查修复hook签名/递归问题后，250动态通过四tick门，但在按下前原 `ScanStops` 达graphics interleave cap；新seeded adapter尚未动态验证。
- 运行前确认 explore-250 不存在、`vm.lock`/`git-write.lock`可独占、无遗留QEMU；B未触碰。接下来在全新独立盘运行250；若早退或遇未知界面，保留原始观察和新帧路径，立即释放VM并停止。

## 12 月 19 日 · explore-249 原厂日期返回fresh frame及MENU原始映射边界

- fresh independent disk；GPU077 lens-release high在Guest第一条指令之前双重读回成功，modal `0x4a`计数0。released-ready CENTER gate在日期打开前4个distinct ticks `2153/2165/2186/2210`通过；原始open_date按下event856 raw16、route dispatch858。date_edit frame batch260/event940 verified；日期保存event1057后 `saved=1 / clock_valid=0100`。
- confirm_date按下event1091/raw16、释放1093；原 dispatcher join event1104确认为route1/handler `0x58b7d7`/selector`0x1001`/modal0，GPIO release高、route input gate ready、RTC状态稳定。GPU047 `date-return`在该边界arm；自然主槽publication由submit1172提交，swap frame batch316/event1174获得GPU047 date-return verified。监督者目视文件 [_scratch/s1-explore/explore-249/guest-316-88cbe800.png](../_scratch/s1-explore/explore-249/guest-316-88cbe800.png)，不声明LCD所有权或UI语义PASS。完整frame readback、自然swap、当前UI route/modal、原caller/producer和slot判据均通过。
- 在返回后，MENU ADC0.5探针以GPIO释放、raw/logical/ADC2清零、route1和input gate有效作为入口；独立ADC press/release边界为event1200/1250。filter有scan bit但raw mapper/store是0，无dispatcher调用、无route变化、`menu_open_qualified=false`。原始128 tick window耗尽时observer失效关闭停止，错误 `MENU raw scan tick budget exhausted`，不是GPU fault。QEMU return0、fault计数0、vm.lock空闲。no-lens焦段提示仍需监督者目视本轮batch316图；没有modal4a/自然MENU证明。
- 日期改动适配器及early date-return frame arm在explore-248证据后修改，离线回归6项、23986输入pin、py_compile与diff-check通过；本轮首次动态成功捕获主route新鲜帧。下一轮只在fresh盘继续自然提示/菜单键路径，MENU动作前保留原route、raw/GPIO release、input gate判据。

## 12 月 19 日 · explore-248 释放就绪门动态验证与日期返回

- 全新独立盘使用 GPU077 binary `453dfffd048aa33284621ac19e8407d21c0bb2b69ce9c2557b4b7cddca770843`、QEMU `-S` 首条Guest指令前设置 `/machine/rtc-peer:lens-release-input-high=true` 并双重读回、HALF GPIO bit4仍为0。固定1536 events/600秒/4,259,840对象byte预算；无modal时重复setter、Guest状态写入或图像伪造。
- `date_setup.actions[open_date]`在event624的真实route32/modal `0x0e`开始。新 `ReleasedReadyCenter` 在释放且就绪时观察原始scan event642/660/694/696，ticks 2113/2137/2182/2197，四个均distinct；此后才调用既有CheckedCenter。event892原始scan采到raw16且GPIO bit4低，event894在原router分发。date modal已经开页但此前不视为按下消费。
- date-edit fresh swap frame为batch267/event956，路径 [_scratch/s1-explore/explore-248/guest-267-88cbe800.png](../_scratch/s1-explore/explore-248/guest-267-88cbe800.png)，frame ledger为date-edit verified；仅供监督者目视，不是LCD/HUD通过。原厂 ADC held/idle将date buffer从`e3070101000000`改为`e3070101010000`，event1003经过`submit_date`完成checkpoint；event1071 modal9c状态为`saved=1 / edit_gate=0 / clock_valid=0100`。
- confirm日期的四个distinct released-ready ticks为event1073/1075/1077/1079。原CENTER按下event1091、释放event1105，原路由调用于event1107，dispatcher join event1116回到route1/modal0；无modal4a，路由return已在原厂执行流中发生。GPIO/raw的后续scan debounce仍处收尾阶段，不能把event1116当成post-return 128 scans。
- 在date return之后，最新原厂swap event1204启动了一个CPU2 type-1 DMP worker。当前严格 incremental swap adapter只允许已钉定的`sp=0x3902118/r4=0x3902128` caller frame；本轮实际新caller为`sp=0x3902150/r4=0x3902160`，event1206按既有 `incremental swap producer identity or count mismatch` 停止。没有扩大caller/producer守卫；未报告GPU fault。QEMU=-9、PID退出、vm.lock空闲。观察记录确认route1/modal0到达，但fresh HUD阶段帧尚未捕获，焦段提示和MENU也未确认。
- 为下一轮新增Host层 `record_date_return_dispatch` 观察点：仅在 confirm_date 动作、原CENTER边沿完整down/up、原 ScanStops `dispatcher_join` 与route1/modal0/lcd4/input-ready/RTC稳定同时成立时，记dispatch return边界并提前arm现有GPU047 date-return frame credit。该点明确标为“first released scan still pending”，不伪装 post-return scan。GPU047后续仍要求自然swap、严格caller/producer、publication新鲜度、slot轮换和frame context；原有fail-closed producer guard完全不变。离线新增正/负控，六项回归通过，GPU077 23986输入pin复核通过。尚未动态验证；explore-249新盘执行。

## 12 月 19 日 · GPU077 日期 CENTER 释放就绪门

- 直接对照 explore-233/236 的 `date_setup.actions[open_date]`、原始 `center` 事件、UI stops 和 explore-245 的无日期边沿停止点。233 在 event724 已见 modal `0x0e`，原始采样 raw16 为 event904、路由分发 event908；236 分别为 event702、event916、event918。两者的 press observation 都是 GPIO bit4 低且 raw bit4 高，之后原始释放扫描恢复 GPIO bit4 高，说明 press/release 原边界确实发生。245 在 event664 打开相同日期页后停止在原 CENTER graphics tick guard，没有日期动作或新的 CENTER edge。
- 这三例此前都没有“保持 CENTER 释放，等日期 modal/路由 ready 的连续 distinct original scan tick，再开始按下”的独立门。新增 `gpu077_power_on_rtc_probe.py` 的 `ReleasedReadyCenter`：日期 modal `0x0e/0x9c` 时最多观察16个原始 scan stop，要求连续4个不同 tick 同时满足原 ready predicate、GPIO释放且 raw/logical/ADC2 为零；失败路径从不开始按下。通过后仍调用原 CheckedCenter，原始按下采样、dispatch、finally释放及释放采样逻辑不变，证据写入对应 `date_setup.actions[].released_ready_gate`。
- 新增离线回归 `test_gpu077_date_adapter.py`，覆盖ready streak被按下raw边沿打断、同tick不计数、耗尽时不声称就绪，以及233/236真实按下/dispatch与245仅打开日期页的历史边界。4项通过；runner `--check-inputs` 复核23986个输入，GPU077 binary仍为 `453dfffd…ca770843`，`git diff --check`和py_compile通过。该离线适配器尚未动态验证，也未声称能绕过既有128 tick或graphics guard。
- `explore-248` 首次调用在执行 startup hook 安装时发现 `CheckedCenter` 位于 `gpu_probe` 而非 budget `native_window_probe` 命名空间。异常发生在VM/新case目录创建前，未启动Guest或消耗实验输入；确认 `explore-248` 目录不存在且 `vm.lock` 重新可独占。修正hook目标后离线回归4/4及 py_compile/diff-check 再过，仍使用未消费编号248。

## 12 月 19 日 · GPU077 上电机械释放输入：modal4a 未自然出现

- 新增 [`gpu077_power_on_rtc_probe.py`](../tools/s1_explore/gpu077_power_on_rtc_probe.py)，继承 GPU077 baseline 的 binary、body HALF、aux、RTC shadow、其他机身输入和 1536/600秒/4,259,840-byte 预算。QEMU 的 `-S` 入口使 owner 在首条 Guest 指令前拥有明确暂停窗口；runner 只在这个窗口对 `/machine/rtc-peer:lens-release-input-high` 做 `qom-list`、`qom-get=false`、`qom-set=true`、`qom-get=true`，并写入 [startup-lens-release.json](../_scratch/s1-explore/explore-245/vm/startup-lens-release.json)。
- `explore-245` 的启动证据 SHA 为 `1f98c6e3ad05c86b2d3cf5af9e10b929b59090f98e31a19a8ec20a9a549ff3eb`；完整 observation SHA 为 `420e2ea7b90a9effa979c957b5e5671ee40618182e9710d0c992af84a85b5748`；manifest SHA 为 `0bafd7d5c5b271685323c28d1217b87f0ad76fba0ece57cf442eb1274f4a7ccb`；trace SHA 为 `a3721cc0d1b65dc6efd0fde5550fd3fcfd9fc9fdfc6e0a4c37669715540d46c6`。observer 启动时再次读回 high，`qom_set_repeated=false`，未重复 modal-time setter。
- 自然 modal 摘要为 `modal4a_count=0`，transition `575→0→14`。流程到达 route32，`region_entry` 四个 ready tick 为 `1767,1789,1801,1812`，日期动作在 event664 打开日期页。随后停止于原有 `CENTER nested graphics scan tick budget exhausted`；没有镜头 warning、手动焦距提示、日期返回、fresh HUD、自然 MENU 或 post-return 128 raw tick 证据。
- `explore-247` 是同一有界 date-modal 目标的唯一 fresh retry；启动前 QOM 预置再次完整，但仍在 route32 之前触发 `CENTER predispatch exceeded 128 original wait ticks`。这确认当前上电 high 变体的自然 CENTER cadence guard 是重复可见边界，停止继续动态空转；245 的 route32/date 页结果保留为有效阶段证据，HUD/MENU 仍未通过。



- 新增 [`gpu077_lens_aux_probe.py`](../tools/s1_explore/gpu077_lens_aux_probe.py)，在继承的 GPU051 body input 配置完成后只将 `s1-aux-detect-released=on` 改为 `off`。GPU077 binary `453dfffd048aa33284621ac19e8407d21c0bb2b69ce9c2557b4b7cddca770843`、receipt `9c80f6e23cf005821c822129f941e10e5b6d1bd947813631378ce7e033891b01`、原厂 RTC peer、全按 idle、ADC1 bank1/local ch4 默认 disabled 和 1536/600秒/4,259,840-byte 对象预算均保持不变。输入检查从 23,985 增为 23,986，新增 runner SHA 为 `6c9427ffa1b23f9163e601ba29ff5ec336b8cd6b15034f87350f5673208aaf3a`。
- `explore-237/238/239` 分别在预配置顺序或嵌套参数适配阶段停止，没有启动 VM；`explore-240` 启动后因一次错误替换丢失继承的 HALF GPIO=0，被原有 startup readback guard 停止。它们只作为 runner 配置安全点，不作 Guest 或镜头结论。
- 修正后 `explore-241` 保留完整 machine 字符串并通过 body startup，但在原始 loaded-program checkpoint 遇到非 CPU0 停点；`explore-242` 通过启动并取得 1 张 Guest/predispatch buffer 图，随后在 CENTER 输入前触发 `CENTER predispatch exceeded 128 original wait ticks`；`explore-243` 仅取得 1 张 Guest buffer 图，并在原始 `unexpected swap descriptor 14` 守卫停止。三轮都没有发送 CENTER、RTC、日期或 MENU 输入，也没有到达 event341 后镜头检测窗口。
- 这些结果不证明 `aux-detect=off` 产生或消除原厂“镜头未正确安装”警告、手动焦距设置提示或真实 LCD/HUD 绘制。Guest buffer 图 [_scratch/s1-explore/explore-242/guest-5-88cbe800.png](../_scratch/s1-explore/explore-242/guest-5-88cbe800.png) 及 explore-243 的同类图只交监督者目视，不计为通过。观察报告、manifest、trace 和清理回执仍分别封存在 `_scratch/s1-explore/explore-240` 至 `explore-243`；`vm.lock` 已释放，未留 QEMU。正式 PASS=0。


- 直接复查 233/234 的原始报告和设备日志：两轮均在 `submit_date` 完成保存（`saved=1, clock_valid=0100`）；各有 128 个不同地址记录了成功的 W/D 头。接下来分别在 seq438/429 记录 `SLOT_LIMIT`，随后 GPU fault；无完成确认的证据。
- 交接时已存在的 [235 运行清单](../_scratch/s1-explore/explore-235/native-manifest.json) 标明 GPU077 二进制 SHA-256 `453dfffd048aa33284621ac19e8407d21c0bb2b69ce9c2557b4b7cddca770843`，构建清单 SHA-256 `9c80f6e23cf005821c822129f941e10e5b6d1bd947813631378ce7e033891b01`，新盘初值核验通过。本次独立运行现有 GPU077 工具的 `--check-inputs` 复核 23,985 项运行清单条目；GPU077 构建输入检查也通过。
- 同一宿主 C fixture，分别编入冻结 GPU076/GPU077 头，均通过 free/reuse/rebind、派生释放、身份检查、寄存器与限额正负控。旧版第 129 个不同地址被槽限制拒绝；新版可累积 4095 个，在最后一个事件触发 4096 事件限制。累计和刚好 1 MiB 的读取边界测试均保持失效关闭。
- 构建清单实测 ABI：S1GPU 1,540,912 → 22,646,368 字节；S1GPUObjects 779,320 → 1,572,720；单个 S1GPUImage 2,672 → 82,016。1 MiB 不是宿主驻留内存上限。
- [235 报告](../_scratch/s1-explore/explore-235/native-observation.json)与[设备日志](../_scratch/s1-explore/explore-235/vm/qemu-trace.log)：成功记录 113 个不同 W/D 地址，未触发 SLOT_LIMIT 或 GPU fault。open_date 的 CENTER 时段在 event935→936 从 89 跳到 145 个经过的原始 tick，超过现有 128 上限，按键随即释放。仅初始帧合格；从未完成日期保存，不得据此判定 129 槽、确认返回、HUD、菜单或 post-return 128 tick 通过。正式 PASS=0。
- 保留两线所有未提交改动、冻结输入与历史盘。下一次仅用真正未占用的 case、独立盘、唯一 VM 锁与既定限额测试；不以调宽 128-tick 守卫代替真实按键消费。

## 12月19日 explore-231–233：1536-event runner推进到日期保存，confirm后遇GPU fault

- case231使用固定1536 events/600秒/4,259,840对象字节、CENTER768的独立runner，无GPU fault；首次CENTER在event123/137释放后，route32未取得四个ready tick，于event361以`gpu_region_ready_wait_limit`停止。无日期输入。
- case232是全新盘，event1命中既有CPU0 loaded-program身份守卫的非CPU0拒绝；未发送输入，无GPU fault。
- case233是全新盘，顺利完成地区入口/保存。date form于event724打开；ADC编辑后date buffer在event998从`e3070101000000`变为`e3070101010000`。GPU047 `date-edit` stage在anchor event968 verified，真实新鲜Guest frame batch271/readback event986保存为`_scratch/s1-explore/explore-233/guest-271-89411800.png`；不是LCD/PASS结论。event1093 `submit_date`结束时`saved=1`、`edit_gate=0`、`clock_valid=0100`，说明保存状态已确认。event1095开始confirm_date但未完成返回；trace line41460出现真实GPU fault `reject=0 failed=1 skipped=0`，观察器立即停止输入，fault后RAM不作像素证据。没有date-return/HUD return/MENU/post-return 128 raw tick证据。
- case233 GPU047阶段账本为initial/date-edit verified，region-active/region-changed/date-return/menu-open/menu-return均missing；frame-context拒绝诊断达到既定16条上限。正式PASS仍为0。下一步仅使用新case234重试确认返回、fresh HUD及自然MENU闭环；B意向缺席且vm.lock空闲时才启动，旧盘封存。

## 12月19日 explore-231–234：1536-event runner重复到日期保存，confirm阶段确定GPU fault阻塞

- case231使用固定1536 events/600秒/4,259,840对象字节、CENTER768的独立runner，无GPU fault；首次CENTER在event123/137释放后，route32未取得四个ready tick，于event361以`gpu_region_ready_wait_limit`停止。无日期输入。
- case232是全新盘，event1命中既有CPU0 loaded-program身份守卫的非CPU0拒绝；未发送输入，无GPU fault。
- case233是全新盘，顺利完成地区入口/保存。date form于event724打开；ADC编辑后date buffer在event998从`e3070101000000`变为`e3070101010000`。GPU047 `date-edit` stage在anchor event968 verified，真实新鲜Guest frame batch271/readback event986保存为`_scratch/s1-explore/explore-233/guest-271-89411800.png`；不是LCD/PASS结论。event1093 `submit_date`结束时`saved=1`、`edit_gate=0`、`clock_valid=0100`，说明保存状态已确认。event1095开始confirm_date但未完成返回；trace line41460出现真实GPU fault `reject=0 failed=1 skipped=0`，观察器立即停止输入，fault后RAM不作像素证据。
- case234用全新盘独立复现上述保存状态：event1055 `submit_date`结束时`saved=1`、`edit_gate=0`、`clock_valid=0100`；GPU047 `date-edit` anchor event926 verified，fresh frame batch255/readback event944保存为`_scratch/s1-explore/explore-234/guest-255-88cbe800.png`。confirm_date再次开始但未返回；trace line40944的diag70/diag59给出具体失败上下文：poisoned image `0a0aae00`（112x48/448），`texture_range` job1/mode2，target `08cbe800`，累计`failed=1`。这是冻结GPU076路径在保存之后确认阶段的可重复GPU fault阻塞；没有使用fault后RAM。
- case233/234 GPU047阶段均仅initial/date-edit verified；region-active/region-changed/date-return/menu-open/menu-return均missing，分别达到既定frame-context诊断上限/发生fault。没有date-return/HUD return/MENU/post-return 128 raw tick证据。正式PASS仍为0；避免继续盲重试或逐槽扩容，保留case证据待审查。

## 12月19日 explore-231 预备：GPU076单次有界扩展runner

- 依据已有动态结果，149第三CENTER真实进入0x3d2f4e renderer及0x38f5e2 swap；安全错误发生在event774的自然swap观察期间，记录未显示QUEUE_RETRY_POINT，不能把“graphics while held or queue retry”笼统当作queue retry。155于434返回、227于480返回；230于event1018已有guest date mutation但未完成4个release/idle扫描、保存/确认/返回。
- 新增独立runner `gpu076_ui_probe_budget1536.py`，receipt `gpu076_event_budget_1536.json`。它在每次全新进程中验证GPU076原输入链和预算receipt，临时改用原生runner认可的1536 event cap/600秒；只由CLI调用固定 `--event-cap 1536 --total-seconds 600`。不修改native source或GPU binary。GPU050 one-shot observer initializer仍经唯一MRO层调用，改成固定总对象读取4,259,840 bytes，不随event cap推导、不refill；stream 131,072、CENTER tick 128、CENTER stops 768、MENU press/release最多8、full-frame reads最多8，均由receipt精确校验。新增最多16条GPU047 frame-context拒绝诊断，取值只读、限定字段。
- Negative controls覆盖receipt扩容、CLI覆盖、对象总预算、tick、MENU脉冲和采帧次数。`--check-inputs` pins runner及receipt SHA；配置后的实际Observer实例校验固定4,259,840预算；相关GPU031–076 suites 254项通过、py_compile及diff-check通过。正式执行还需B意向复查及runner内非阻塞`vm.lock`。

## 12月19日 explore-228–230：CENTER stop与阶段帧阻塞

- case228使用GPU076新独立盘，固定1024 events/600秒/原GPIO输入约束。初始frame event23/batch5为唯一fresh strict frame，无GPU fault。日期form event916/cursor2出现；后续CENTER观察在event970触及原256-stop上限。未编辑或保存；CENTER输入边沿均有释放，QEMU退出且vm.lock空闲。
- case229 event1在CPU0、CPU1同时出现loaded-program checkpoint `0x130004`。原CPU0身份守卫按CPU1命中停止。`loaded_program_cpu_diagnostic`记录四核寄存器，CPU0和CPU1读数显示同一PC、初始参数接近；无Guest输入、无GPU fault，QEMU退出且vm.lock空闲。保留该case作为启动并发拒绝证据。
- 为case230新增 `gpu076_ui_probe_center384.py`，记录runner自身SHA，并仅把`CENTER_MAX_STOP_EVENTS`从256设为384；GPU076 inputs仍校验通过，1024 event/600秒总限制、每类最多8个脉冲和原tick/fault保护不变。新盘通过CPU0加载守卫，抵达日期编辑状态（event1010 route31/selector2/mode2/cursor0/edit_gate1）。date ADC0输入后，event1018 checkpoint里的buffer日字段从00变01；当时`edit_gate=1`、`saved=0`，随后`CENTER nested stop event budget exhausted`，所以这是未提交的guest编辑状态。输入边沿最终释放，QEMU退出，VM锁空闲。
- case228/230都没有GPU fault；case230 trace `S1_GPU diag28`末段仍为`fault=0`。唯一qualified PNG为event23/batch5初始时区画面。GPU047 stage ledger其余均missing；case230 region阶段有`current_ui_does_not_match_stage`拒绝，日期stage到event1010才arm、未捕获。大量GPU047 candidates因`stage_credit_unavailable`或非natural swap-return而退役；不能把RAM生成或旧event77 PNG计为日期/HUD截图。
- 384-stop候选在case230让日期日字段从00变成01，但停止前没有等待edit_gate清零、CENTER提交保存或确认返回；总事件已到约1018/1024。GPU050 parent runner把1024/600秒写入输入校验和预算manifest，并按event cap派生object预算，不能只在CLI提高event cap。下一步需离线定位date CENTER慢等待与GPU047 stage context拒绝，再决定新的受控候选；任何动态验证使用全新编号。正式PASS=0。

## 12月19日 explore-223–227：日期保存确认与真实MENU过滤边界

- 223: GPU072首次loaded-program checkpoint停在CPU2，保留CPU0拒绝保护，没有输入或GPU步骤。
- 224/225: GPU072 case224于event942、GPU074 case225于event930分别记录真实GPU fault `reject=0 failed=1 skipped=0`；两盘都在日期保存确认前停止。
- 226: GPU075于event187记录真实GPU fault `reject=0 failed=12 skipped=0`，停止输入；没有日期保存结论。
- 227: GPU076完整运行至日期修改、保存确认和返回：date buffer `e3070101000000→e3070101010000`（event354），`clock_valid=0100`（event401），`saved=1`（event456），event480 route1/modal0。没有GPU fault。
- 227五张日期/HUD PNG SHA相同（`34cbe844…f932f06`），使用的GPU主槽发布event77早于日期/HUD阶段。不得当新帧；GPU047的新stage capture均missing。已修改A截图入口，只走GPU047阶段额度与新自然swap发布。
- 227 MENU ADC0.5按下0读回，event518 scan输入bit置位，event520 filter输出为0，raw mapper/store仍为0，随后触发64 tick host诊断界限。MENU adapter现使用既有128原厂tick上限，8个按下/释放scan最大窗口不变，异常路径继续释放电输入。
- A回归：GPU072 capacity 3项、GPU075 header refresh 2项、GPU076 bitmap freshness 2项、GPU031 MENU 6项、GPU051 UI 9项，py_compile与`git diff --check`通过。原始case/build/seed与旧盘未修改；摘要`_scratch/s1-coordination/pi-dual/a/sealed-223-227.json`。PASS仍为0。

## 12月19日 explore-218–222：元数据容量工程化与日期边界

- GPU065–069逐次增加对象快照槽位的做法不再延续。GPU072在独立构建中一次设定256项固定上限（约512KiB元数据表），不驱逐；像素cache仍为16MiB。原候选大小/减法溢出、物理范围、G别名、generation/退休事件、尺寸/stride、格式和来源判定不变，表满或cache不足均安全拒绝。额外trace诊断限4条，仅用于既有对象texture授权失败，不提供新授权。
- GPU072 build receipt确认固定输入链、构建后输入未变、动态符号合同不变；binary `8c0f37e5290661e63ff95cbff17a4b7818c99d82e1ff8563aaaf2a4de13783b7`。host实际target函数回归接受case218实测第22对象，验证256表容量、16MiB缓存拒绝及alias失败；GPU065/066旧测试通过。
- case218为21槽拒绝`0x0a0a2200`；case221以GPU069发布该对象后，在同对象的`texture_range`（job1，35,840B）触发GPU fault；日期流程到`submit_date`/`0x67064c`，无保存/返回证据。不能把这次故障归因于slot cap，GPU072新增有限`diag70`将在后续自然尝试中辨析。
- case219/220均自然加载点CPU0保护拒绝，未输入。case222 GPU072未到历史对象纹理阶段；首次route32后的32-event region-ready等待未取得4个连续合格tick，末段自然状态为busy/keymask，未发生RTC外部线释放，报告无fault/日期步骤。此为最新具体动态阻塞；不重复同一启动结果，应依149/155已有效的输入路径与原release边界继续。
- 证据/产物均保持独立：case218/221/222、GPU069/072构建目录未覆盖。GPU072仅host容量边界获验证，动态用途尚未到达；正式PASS=0。下一步完成GPU065–069依赖链及GPU072入口/测试的具体A文件本地提交，然后继续新盘动态目标。

## 12月18日 explore-178–206：日期重绘的主帧边界

- 178编辑后的双lane为6080+6208 bytes；GPU054把另一主帧访问收窄到自然mode2、CPU2、相反主槽、精确尺寸/格式与实时G/W/descriptors，并每batch限8次。181实际读取两次成功；此轮原CENTER run/step界限停止，未保存。
- GPU055–057探索行复制优化；动态证据191确认早期mode8小图失败，197/201证明主帧reader可过但后续mode2失败。201日期编辑器图及主帧访问均真实取得。203/204定位GPU057 row proof未覆盖当前scale/band。
- GPU058/059仅增加每进程最多4条DMP failure context/stage日志。197逐job观测为同一batch两个 mode2小纹理；没有归因给主帧reader。GPU061动态明确快速行检查因4x coverage/band条件未满足而拒绝。
- GPU064在row proof不适用时回到原有mode2 rasterizer，写回失败保持硬失败。205再次触发小纹理`texture_range`错误，非主帧拷贝；206则无GPU fault。
- **206**日期图event950可见。ADC键输入后date buffer `e3070101000000→e3070101010000`；batch259两次对另一主槽7680000B读取获严格授权，原rasterizer完成重绘并真实发布，trace `published batch=259 pa=89411800`。原CENTER observation budget随后不足，`submit_date`未完成、saved=0。图是Guest探索buffer，不是LCD/UI PASS。
- 178–206报告/manifest/trace摘要：`_scratch/s1-coordination/pi-dual/a/sealed-178-206.json`。保持1024 events/600s/4,259,840 object bytes和原输入保护；正式PASS=0。下一步仍需日期保存/退出、HUD、自然MENU往返、返回后128不同tick及第二盘复现。

## 12月18日 explore-152 提交级失败位置与诊断缺口

- 只读 trace 与 `gpu051_dmp.c`、`dmp_pair.h`、`s1_gpu.c` 映射：最后成功发布为 batch143，目标对象 `80x56/320`、17,920 bytes、RGBA SHA `28e55d2b…`、`after=78ea04b3…`；下一次 `gpu_prepare` 的 `before` 相同。
- pair20 后的 fault 提交 trace 包含完整的 G/window/lane/before 预处理日志，随后 `0x10e0` 写入返回 `ok=0`（32422–32431）。源码表明 `gpu_prepare` 成功后才会进入 `s1_pair_write`。然而 pair20 时 diag28 的 128 条记录额度已耗尽，后续没有 guard reason；同时当前 fault 未保存逐 job diagnostics。因此只能定位到第二 lane doorbell/提交边界，无法判断 `pair_guard` 的具体失败条件，也无法证明是否已进入 raster jobs。
- `reject=0 failed=2 skipped=0` 是故障时累计摘要；没有依据将其解释为本提交两个失败 job或纹理错误。现有材料不能给出首失败 job、纹理 DMA、尺寸/stride或格式/矩阵/range 检查值。保持未知，不从 trace 的诊断缺口推定纹理问题。
- [audit_gpu152_guard.py](../tools/s1_explore/audit_gpu152_guard.py) 对 149/152/153 做只读摘要，并将 152 分类为 `faulted_submission_job_stage_unresolved`；不再用缺少日志断言某门通过或失败。
- HALF 不作因果解释：149 最远到日期 `modal14` 提示但没有编辑保存；153 在地区 ready wait limit 停止、未到日期提示。两例都无 GPU fault；它们不能判定 152 fault 与 HALF 的关系。


## 12月18日 explore-152 地区确认 HALF 双边沿与 GPU fault

- 152 使用全新独立盘、GPU051 body-input child、固定预算和 runner 内部 VM 锁；QOM 初始 HALF=0 读回一致。首次 CENTER down/up 为 event121/135，并进入 route32；地区选择真实记录为 event459、`region_index=2`、mirror `0200`、option `00`。
- 地区第二次 CENTER 的 HALF A/B 真实触发并完成双边沿读回：down event471/tick2017，CENTER readback=false、HALF set/readback=1；up event515/tick2062，CENTER readback=true、HALF set/readback=0。该记录证明电气输入时序执行，不证明固件消费或保存成功。
- event515 同步遇到真实 `S1_GPU fault reject=0 failed=2 skipped=0`（trace line 32431），观察器安全停止，QEMU=-9、锁已释放。fault 后 RAM 不是新鲜像素证据；没有日期编辑、HUD、MENU 或 post-return 128 raw ticks。object used=97,200，remaining=4,162,640；唯一 strict frame仍为event23/batch5时区首屏。

## 12月18日 explore-153 不带 HALF 对照

- 153 使用全新独立盘、GPU051 body-input child、固定预算和内部 VM 锁，不启用 `--region-confirm-half-high`。首次 CENTER down/up 为 event121/135，after_center event237/tick944 进入 route32；随后自然 busy/keymask/gate 关闭持续，最终以原始 `gpu_region_ready_wait_limit` 返回，QEMU=0，无 GPU fault。
- 该对照没有取得四个合格 region entry ready ticks，`region_entry`、地区保存、日期编辑、HUD、MENU 与 post-return raw ticks 均为空。对象 used=64,944、remaining=4,194,896；它说明不带 HALF 的同类运行也会在地区 ready 门停止，不能据此归因 152 的 GPU fault。

## 下一动作

153 的不带 HALF 对照无 GPU fault，但在地区 ready wait limit 停止；152 的 fault 仍只能作为独立故障记录，不能归因于 HALF。当前动态窗口已完成可用对照，保持所有 case 封存，提交最终证据并在 18:00 前安全交接。正式 PASS=0。



- 151 使用全新独立盘、GPU051 body-input child、固定预算和 runner 内部 VM 锁；启动参数含 `--region-confirm-half-high`，但首次 CENTER 没有消费，`center_edges=[]`，`body_input_region_confirm_edges=[]`。QEMU 返回0，锁已释放。
- 首次 CENTER predispatch 从 event91/tick739 开始；event116/tick996 为 anchor，event121/tick1052 起出现 `transaction_busy=[1,0]`、`key_mask=0x100`、route gate=false；event165/tick1136 wait=140，按原有 128 original tick 保护停止。HALF A/B 只在地区确认 down/up 时安装，因此本轮未触发，不能解释为 HALF 效果。
- 对象读取 `26,744/4,259,840`，无 GPU fault，未取得地区、日期编辑保存、HUD、MENU 或 post-return raw tick 证据。该轮与 150 的自然 busy 时序接近，确认阻塞发生在首个 CENTER 之前。


- 150 使用修正后的入口，报告已写入 `gpu051_ready_cycle`，证明 prompt 函数重绑定生效。全新盘运行由内部 VM 锁完成，QEMU 返回 `-9`，锁已释放，无 GPU fault；没有发送 CENTER，`center_edges` 为空。
- 预观察从 event93 开始，event95–143 的自然 scan 仍为 released/ready；event161 起转为 `transaction_busy=[1,0]`、`key_mask=0x100`、route gate=false，并持续到 event191。固定预观察窗口耗尽，错误为 `released preflight scan bound exhausted`，128 事件内没有恢复到四个连续 ready scan。
- 对象读取 `26,744/4,259,840`，唯一 strict frame 仍是 event23/batch5 时区首屏。该轮只证明 busy 周期在窗口内未恢复，不证明 CENTER 消费或后续 UI。

## 下一动作

explore-151 未进入地区确认，HALF A/B 没有触发。继续使用新 explore-152 做一次 parent/body-input 路径的独立盘动态观察，保留 `--region-confirm-half-high` 与所有原始保护；若首个 CENTER 再次在 128 original tick 前未消费，封存这一阻塞链并在 18:00 前安全交接。正式 PASS=0。



- 149 使用全新独立盘和 runner 内部 `native_window_probe.exclusive_vm_lock()`；B 占锁时一次入口拒绝未创建 case，释放后才启动。运行中取得三组 CENTER 边沿：down/up 为 111/125、465/479、760/774；QEMU 返回 `-9`，锁已释放，无 GPU fault。
- 地区链路真实到达并保存候选：`region_index=2`、mirror `0200`、option `00`，selection event453；随后 event680 进入 modal14 日期提示。日期 `open_date.before` 有记录，但没有编辑/保存；没有 HUD、MENU 或返回后128个不同原始 scan tick。
- event588 后 route32/modal14 的自然 scan 已恢复 raw/logical=0、key_mask=0、transaction_busy=[0,0]，最终在 held/queue retry 保护以 `graphics while held or queue retry` 停止。唯一 strict frame 仍为 event23/batch5 时区首屏；object used=165,392，remaining=4,094,448。
- 新入口第一次动态运行暴露了 prompt 函数在 GPU037 配置时已绑定旧 `CheckedCenter` 全局，后置模块属性替换没有实际生效；报告没有 `gpu051_ready_cycle`，因此 149 不能作为 released-cycle 策略验证。已修正为重绑定 `n.Observer.prompt` 的函数命名空间，保留原始 prompt/center 保护。


- 148 使用 runner 内部 `native_window_probe.exclusive_vm_lock()`，未在外层套 `flock`；全新 case 动态运行结束后锁已释放。GPU051 parent/body input 与固定 1024 events、600 秒、4,259,840 object bytes 预算保持不变。
- 原始报告记录 CENTER down event121、up event135。event133/tick982 仍有 raw CENTER `0x10`，随后 event135/tick982 在 CPU2 `0x49be76` 停止，状态为 `key_mask=0x100`、`transaction_busy=[1,0]`、route gate=false；原保护以 `LCD, key mask or pending changed before CENTER dispatch` 拒绝消费。没有地区、日期、HUD、MENU 或 post-return raw tick 证据。
- 该轮唯一 strict frame 仍为 event23/batch5 的时区首屏；无 GPU fault，QEMU 返回0，内部 VM 锁已释放。它说明按下期间发生了 HALF/事务状态变化，但不能把 raw 位或非 CENTER router 停点计为消费。


## 12月18日 explore-147 原始 predispatch busy 探索帧安全点

- 147 使用受信私有 `/mnt` tmpfs、普通用户 `qh7574`、GPU051-body-input child、全新 NVMe 副本和固定1024 events/600秒/4,259,840 object bytes；实际 seed SHA `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`匹配，manifest 的 `disk_copy_verified=true`。调用链已确认只由 `native_window_probe.exclusive_vm_lock()` 取得共享 VM 锁，未在外层套锁。
- 启动时 `s1-input-gpio-7f08103c-bit4` QOM 初值读回0。首次 CENTER 仍未发送：anchor tick971 后，event143/tick1055 在 `CENTER_SCAN_PC` 命中 `key_mask=0x100`、`transaction_busy=[1,0]`、route input gate关闭且外部 GPIO/raw/logical释放条件满足；一次性 spare 探索帧已保存为 [setup-predispatch-busy.png](../_scratch/s1-explore/explore-147/setup-predispatch-busy.png)，SHA `ec4195c2f1eb1902f2be3f9b01bf29e1b079abbfd5d540ca7cb6eb1543623ead`。该帧仍显示时区提示，来源是 Guest RAM 探索缓冲区，未证明 LCD 选面。
- 继续观察后于原 128 original wait tick 保护安全停止：`ObservationError: CENTER predispatch exceeded 128 original wait ticks`。`center_edges=[]`、`body_input_region_confirm_edges=[]`、无 GPU fault；QEMU=-9，内部 VM 锁已释放。唯一 strict swap 帧仍为 event23/batch5 [guest-5-88cbe800.png](../_scratch/s1-explore/explore-147/guest-5-88cbe800.png)，SHA `f0e3920e80ca603d20edddf27b8222a55111c176769650c3d95ea2bc6fb42015`。
- 对象读取未耗尽固定预算；无地区第二次确认、日期编辑保存返回、HUD、MENU或返回后128个不同原始tick证据。native observation SHA `db6424bee77e8d6792bfc9094f13e3b85445d7e3dcb21831ead02b60d36b5622`，manifest SHA `84f2d9706e0739571c81b025d20996f2938b00e47d97b087c9fd20f811902935`，trace SHA `bb8b928a09dcc33e47bb7210a9c48efc025c7b6a9ec5fb3fb41fdffa908ee642`。正式 PASS=0。

## 12月18日 explore-147 启动入口阻塞

- 已按 Agent A 授权准备全新 `explore-147`，先完成 `gpu051_body_input_probe.py --check-inputs`，固定 child binary、插件、runner 与 seed 输入链校验通过；写入启动前状态后尝试以普通用户原生 shell 持有 `_scratch/s1-coordination/vm.lock` 启动。
- runner 在任何 case 创建、磁盘复制、QEMU 启动或 Guest 输入之前安全拒绝：`NATIVE_PROBE_STOPPED: launch requires run-in-ext4.sh private /mnt tmpfs`。后台任务退出码2，输出保存在 `.pi/tasks/01a2882a-b5ab-7589-8a2e-826a289d2d48-198055/b5b9f20c5.output`；`explore-147` 目录不存在，进程无残留，VM 锁已确认空闲。
- 按 `notes/s1-wsl-workspace.md` 尝试项目受信入口的无密码探测：`sudo -n --preserve-env=WSL_DISTRO_NAME bash tools/s1_baseline/run-in-ext4.sh --as-user true` 返回 `sudo: a password is required`。没有使用普通 shell 绕过私有 `/mnt`，没有重发同一现场。当前动态最远仍为 explore-145 的地区索引2选择与第二 CENTER 的 128-tick 边界；146 的首个 CENTER 前 busy/gate 停点保持封存。截图路径：无新截图。

## 12月18日 explore-146 前置ready窗口停止

- 使用runner `gpu051_body_input_probe.py` SHA `cad0c4bd75a7518e68ca617b1236fc754c5fdb1162d32442f95b265b2b8df34c`、冻结child QEMU SHA `eba81265f7093c49a151adfc5dbdd740dae8b319b0938c9d2188c8e933992d36`，父GPU051/plugin不变；新NVMe副本seed SHA `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`匹配。固定1024 events/600秒/4,259,840 object bytes、原有帧规则与128 tick predispatch/held门不变。
- 启动HALF属性`0x7f08103c.bit4=0` QOM读回一致。命令携带`--region-confirm-half-high`，设计为只在地区确认CENTER按下期间将HALF切为电气高并对CENTER与HALF双边沿读回；但本轮首个CENTER在进入region confirm前就于低层释放/扫描等待以`CENTER predispatch exceeded 128 original wait ticks`停止，`center_edges=[]`且不存在`body_input_region_confirm_edges`，因此该A/B变更没有发生，不能据此判断半按状态对route32的影响。
- 末组自然UI stops event131/tick1145、event149/tick1193、event151/tick1254显示route1/modal575，key_mask=0x100、transaction_busy=[1,0]、route input gate不允许输入；无CENTER边沿。outcome=`stopped_on_bound_or_unknown`，对象读26,744、余4,233,096；唯一strict帧仍是batch5/event23时区首屏`guest-5-88cbe800.png`。QEMU返回0，PID191852已核验消失且实际vm.lock可独占取得。没有地区选择/日期/HUD/MENU/128 distinct raw scan ticks证据，正式PASS=0。
- 与145相比，本轮在更早的initial route gate忙态停止；不能把未触发的HALF实验解释成输入结论，也不应原样重跑。下一步应围绕未按键前ready/busy窗口选择新的有界观测策略，保持各原始安全门与固定总预算。

## 12月18日 explore-145 HALF释放与第二CENTER边界

- 使用冻结 `GPU051-body-inputs-001` child（SHA `eba81265f7093c49a151adfc5dbdd740dae8b319b0938c9d2188c8e933992d36`，receipt `5541c4bd1887cbec9cb181745c81fd884f6f2ef20878f452803131b18810fa72`），父GPU051及plugin不变。主线入口先调用完整父输入校验，保留祖先证据别名，仅active qemu/plugin选择child。新独立盘seed SHA `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`核验通过；固定1024 events/600秒/4,259,840-byte对象预算、原始8次帧尝试/1 spare及128 tick保护，无重置或refill。
- 唯一machine差异为 `s1-input-gpio-7f08103c-bit4=0`；QMP启动读回确为整数0，后续自然scan key_mask=0。CENTER一press event201、release215并真实消费，进入route32地区页；方向ADC2=602后释放4095，event407/tick3275索引为2、mirror0200、option00，busy=[0,0]且gate允许。这只是选择证据，不是地区保存完成。
- CENTER二press419，held边界tick3426/event420，event_limit663。event429 scan_complete及event430单步均tick3508、elapsed82，raw/logical/key_mask=0；下一次continue到event431/CPU2/router `0x49be76`、r0=`0x0f03002d`、r1=0，tick3562/elapsed136，超过原128上限8。该router参数不符CENTER_DISPATCH，不能计消费。`GPUObserver.execute`在底层execute返回后检查累计tick，因此这一次continue已推进54 ticks才报错；具体timer/CPU来源未归因。异常finally在event431释放输入，不延长128或事件上限。
- 最终outcome=`stopped_on_bound_or_unknown`，error=`CENTER nested graphics scan tick budget exhausted`；QEMU=-9，owned PID183079已退出，实际vm.lock的非阻塞独占锁已验证可取得。对象读73,344、余4,186,496；health calls/read2015、full206、identical reuse1809，未记录GPU fault。唯一strict帧仍为batch5/event23时区首屏，spare=1未消费；未确认地区保存/日期/HUD/MENU或菜单返回后128个distinct raw ticks，正式PASS=0。
- 宿主controller完成stop/fault/cleanup并发释放审阅：停止先置位、QMP锁后重检、cleanup期间拒绝非neutral输入、所有碰过且未配置的源恢复UINT32_MAX并读回。输入core/adapter/controller及新旧主线入口55项测试通过，`git diff --check`通过。下一轮优先核对第二次CENTER的实际扫描消费和输入时机，使用新独立case，不扩大静态键位审计。

## 12月18日 全机身输入层与原厂字节审计

- 用户授权继续实现完整原始机身输入面及独立半按；保留不改固件、不写 Guest RAM/寄存器/队列、不伪造执行状态的边界。输入核心覆盖 23 路 ADC（bank 12/7/4）与 27 个 GPIO bit-4 电气点，默认 disabled，提供逐源 set/get/enable/release/clear。GPIO 仅替换目标 bit，其他读值保留原样。
- QOM 适配器注册 50 个独立 `uint32` 属性；显式电平写入并启用覆盖，`UINT32_MAX` 禁用。覆盖只在原有 ADC 转换和 GPIO 自然读取路径生效，不生成 IRQ 或定时器。真实头文件与适配器的宿主 C fixture 已通过；隔离 GPU051 child 在 `_scratch/s1-body-input/build-001` 构建成功，binary SHA `eba81265f7093c49a151adfc5dbdd740dae8b319b0938c9d2188c8e933992d36`。构建仅重编板级对象，保留1038个冻结链接输入及GPU/VIN对象；父 binary/receipt SHA仍为 `6a0aefc…abd52a3` / `7d171e4…afc18b7`。此构建/静态审计阶段未启动VM；后续145动态结果见上。
- 对 SHA `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06` 的目标字节按 `C3AAB4` 对齐记录解析：CENTER=`0x10`、HALF=`0x100`、FULL=`0x200`；`C3AAD0` 是记录内部字段，错位读取才造成键名冲突。静态链支持 GPIO `0x7f081038.bit4` active-low→raw `0x2`→logical `0x200`→`KEY_SHUTTER_FULL`。ADC1 ch21 样值128–240经 `0x02A6ACDE`→helper `0x2e35e4`→raw `0x2000`→`DDCCB8` 的 `0x800`→`C3AB1C` `KEY_MOVIE`；旧 ladder 标签不能据此当 HALF/FULL。上述是静态程序路径，不是物理电平实测。
- 原始半按静态来源已追到 `0x7f08103c.bit4`：同一 GPIO 基址 `0x7f081000`，采样后不反相，贡献 raw `0x1`→logical `0x100`→`KEY_SHUTTER_HALF`；全按则是 `0x7f081038.bit4` 低有效→raw `0x2`→logical `0x200`→`KEY_SHUTTER_FULL`。两条链有不同的固件去抖调用。均为目标字节静态路径，实体机电平和按压行为尚未实测。mode/drive/selector ADC 与 rotary phase 到控件语义仍未确认；仓内 V2.40 其余映射名称继续视为候选，按用户要求回到动态主线。controller审阅已完成，B线工作保留。
- 此静态审计阶段本身没有Guest/QMP属性运行时读回或自然扫描消费证据；后续explore-145补充了HALF读回和CENTER一消费，但仍不是HUD/MENU/128个tick验收，正式PASS=0。

## 12月18日 explore-144 完整文本故障检查复用

- 用户补充真实机身在未安装镜头提示时可能需要半按快门继续；将其作为提示停留的解释假设。没有对应Guest输入/消费证据前，不据此断言固件行为，也不注入或伪造快门事件。
- case144使用独立NVMe副本，初始SHA与固定seed一致；manifest中所有input实际SHA匹配expected，GPU051 binary和原预算不变：1024 events/600秒/4,259,840 bytes。启动仅启用Host health全文相同复用和已存在的continue-after-busy选项。
- ready初始自然窗口之后，event119/tick1164观测busy=[1,0]、key_mask=0x100、gate=false；第二组initial triple以event139/141/145结束，anchor tick1607。event147/tick1693已elapsed86，仍busy；event149/tick1798 elapsed191，仍busy，严格触发既有128-tick保护。anchor后无新的extra scan/filter完成，center_edges为空，没有CENTER dispatch或额外busy采帧。QEMU返回0，VM锁空闲，无gpu_fault。
- 每次默认检查都读取当下完整trace；总701 calls/file_reads中73次进入原fault全文扫描，628次因解码后文本完全相同而复用最近成功结果。统计证实新路径生效；与143相同的自然busy时间线表明不能据此推断guest进展加快。完整trace约1,928,095 bytes。全程对象读取26,744 bytes，报告余额4,233,096与records一致。唯一strict frame仍为batch5/event23时区首屏，GPU047 spare未消费。
- 此轮未到HUD/MENU，也没有原始CENTER消费、MENU return或返回后distinct raw scan ticks证据；正式PASS仍为0。后续评估有界只读preflight稳定尾：它若不能在自然事件上限内获得graphics/busy barrier后的新ready/released scan序列，就只留证并失败退出、press次数为0；满足后才调用原始attempt一次。preflight不可重置anchor、放宽GPU032原始两triples/four-extra/quiet窗口/128 tick或事件/全局预算。

## 12月18日 explore-143 就绪恢复与128-tick边界

- 固定GPU051 binary、seed和PROGRAM与142相同，manifest全部输入SHA符合expected，新NVMe副本核验通过；固定1024 events/600秒/4,259,840-byte对象预算，未refill。启动使用`--continue-after-busy`，adapter pin为`bbc511f17069f70840713112cc9ebaa5e4067a83625439621f60177013a91a61`。
- 初次CENTER前event81/83/85/87均ready；event97/tick1084起观测busy=[1,0]、key_mask=0x100、route gate=false。原两组scan/filter/scan triple尾分别event133/tick1297与event145/tick1641，第二组尾按既有规则成为anchor，没有重置。event149/150 tick1753（elapsed112）仍busy；首次观测恢复为event151/tick1767（126），busy归零、mask0、gate=true。只能确定实际状态转换发生在1753至1767之间。
- 唯一完成的window检查在event145：recent8全busy，最后4为event139/141/143/145，两个scan差181>64，且首event未越过失效barrier，故多项条件不合格。anchor后extra triple的首scan尚未取得，末条UI样本是event149/filter；恢复ready后的151/153/155均为CPU2原厂DMP submit graphics，继续刷新barrier，没有新scan/filter形成quiet窗口。event155/tick1770（129）在ready字段赋值前触发原128保护，不能把缺失字段解释为false。
- 没有`gpu051_busy_frame_stop`或setup_surfaces，未出现anchor后合格busy scan，唯一spare仍为1。因此本轮未执行忙事务采图，也未动态验证采后继续分支。唯一strict initial帧是batch5/event23，SHA`f0e3920e80ca603d20edddf27b8222a55111c176769650c3d95ea2bc6fb42015`，仍为时区提示；无CENTER dispatch/边沿，无HUD/MENU/返回后raw扫描证据。
- QEMU返回0，VM锁独立核验空闲；report无gpu_fault，trace无非零fault字段。对象679条records的size总和为28,256，实际余额4,231,584；原报告gpu044摘要为26,744/4,233,096，落后末批1512 bytes。硬reader仍按剩余额度扣减，差异出在批量save跳过父层摘要同步；历史case封存不改。
- 已补Busy.save每次同步内存预算，完整JSON仍每8-event及critical变化写盘；采后继续的repeat分支现在也在本地调用原bounds/state验证，并拒绝129 ticks，不再在验证前提前返回。离线负例覆盖129、外部输入未释放、预算摘要更新但不写全报告、marker立即持久化。下一轮假设必须区别于143，不能放宽窗口、重置anchor或原样重跑。
- 143的155组RSP command/stop总跨度80.007秒，其中continue/step应答56.718秒，停止间隙23.289秒；不再出现141约499秒间隙，但不能仅据RSP日志把间隙精确归因给Python各阶段。同一冻结trace（1,796,765 bytes/27,630行）只读微测显示逐行fault regex约34.9ms、全文相等比较约0.265ms，故144改用局部Host检查复用：每次仍读最新完整trace，只有decoded全文精确相同才复用成功检查，不同文本仍全量调用原fault检测；既有fault优先报错，surface append/hash验证不动，不缓存Guest状态。新增计数calls/file_reads/full_checks/identical_reuses；不预设它能改变Guest tick结果。
- 相关adapter、GPU051 pin、严格surface、GPU037窗口、GPU039/GPU047采帧回归共87项通过；另GPU037/039/047/049较广回归96项通过。覆盖新增fault追加、未完行补齐、同长度改写、既有fault、非append trace拒绝；实际动态性能及路径由新独立case144验证。

## 12月18日 explore-142 初始忙事务探索采帧

- GPU051 binary `6a0aefc29f5f2cf076548917100a519d7c17bc1b66e3699ab75738271abd52a3`、seed `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`、program `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06` 与运行时input pins均匹配；新NVMe副本通过SHA核验。限额为1024 events/600秒/4,259,840 object bytes，无refill。
- event93/tick1166 在原始 CENTER_SCAN_PC 命中一次性预dispatch采图，anchor tick1046，elapsed=120，key_mask=0x100、transaction_busy=[1,0]、route input gate关闭、外部 GPIO/raw/logical满足释放，center_edges为空。按设计在下一原始scan可能超出128 tick前读7.68MB缓冲区、花费GPU047唯一spare并受控终止；没有发CENTER。
- 两张来源不同的图（strict swap batch5/event23、RAM探索buffer event93）都只呈现时区提示“Please set the time zone / Set”。缓冲区图未证明LCD拥有该surface。对象读取8632/4259840 bytes，没有gpu_fault，QEMU exit=0，VM锁空闲。未进入HUD/MENU，未产生菜单返回后的raw scan ticks。
- 由于本轮在event93按采图策略立即结束，不能用它测量报告分批写入或判断后续CENTER是否能在既有128-tick约束内释放。后续只增添一次性继续观察选项；busy帧stage已存在时禁止再次读图，原gpu032 quiet-window及128-tick检查保持原样。需新盘验证。

## 12月18日 explore-141 一次性安全停点采帧适配器

- 新增 [GPU051 busy-frame adapter](../tools/s1_explore/gpu051_busy_probe.py)：仅在真实 `CENTER_SCAN_PC` 停点、原始寄存器/停点身份匹配、GPIO/raw/logical 均满足释放验证、wait tick 仍在既有128上限内、`key_mask=0x100` 且 route gate 仍关闭时，读一次固定Guest RAM缓冲区并安全终止，不发送输入或继续Guest。该RAM画面只能算探索缓冲区，显示归属未证明。
- explore-141 已按固定GPU051 SHA、独立种子副本、1024 events/600秒/4,259,840-byte对象预算运行；manifest与输入摘要匹配，object budget used=175,536、remaining=4,084,304，未报告GPU fault。运行真实完成第一次CENTER（event129），方向ADC改变地区索引1→2并于event451/tick1928确认；第二次CENTER于event477返回地区选择，event694/tick2341进入modal14日期提示。`date_setup.actions` 只有 `open_date.before`，没有日期编辑扫描；event805因整体600秒限额停止，QEMU返回0，VM锁现已确认空闲。独立盘上的[唯一严格截图](../_scratch/s1-explore/explore-141/guest-5-88cbe800.png)仍是“Please set the time zone / Set”。没有日期/HUD/MENU/菜单返回/返回后128个raw scan tick证据。
- RSP时间线显示continue与单步应答合计约80.75秒，停点之间host间隔约498.71秒。每个事件完整重写增长中的JSON报告、图形停点重复读取state及重复扫描累计GPU trace构成明显观察开销，下一轮需要减少重复工作，不能改变event/time/object与128-tick保护。
- strict frame schedule只验证initial batch5/event23；地区方向fresh swap出现在按键仍按下窗口，阶段筛选拒绝；地区阶段后日期帧阶段未被激活，modal14候选因当前UI不匹配阶段被拒。下一轮须审查阶段生命周期，使真实日期编辑阶段及时arm，同时保留自然swap、mapping、state和input资格条件。
- case141未触发busy-frame adapter，因为这次CENTER阶段最终取得ready且完成，之后已存在CENTER边沿。141结束后新增GPU047八次full-frame readback账本spare预约：7.68MB探索帧在读取前登记为已issued并消费唯一spare；成功标记captured，任何读取/PNG失败保留failed记录且不返还预算。拒绝spare耗尽或不一致schedule，不重试。
- 为降低报告增长导致的重复格式化写盘，新增adapter让内存中的完整观测每8个自然event写一次中间checkpoint；帧尝试的预约/状态变化和CENTER边沿立即写盘，不受分批限制，确保帧读取前持久记录预算。native runner受控结束的finally仍把完整最终报告写出，QEMU/RSP日志保持原路径。该优化只改Host证据落盘频率，不改Guest指令、输入、readiness、tick、event或object预算；硬进程终止时未checkpoint的最多7个event只保留在其他日志，不会伪称已持久化。当前离线adapter+GPU047/GPU039帧测试45项通过，py_compile与`git diff --check`通过；性能与目标路径尚待新独立case实测。

## 12月18日 GPU051 / explore-140 启动前输入重绑定

- be69acc 已在当前 main 的祖先链中；实际 [gpu_probe.py](../tools/s1_explore/gpu_probe.py) 含 bounded forward event/tick cadence guard，并保留 ready、GPIO/raw/logical 释放及停点身份检查。针对性离线测试 `test_gpu_probe`、`test_gpu037_flow`、`test_gpu051_probe` 共38项通过，含间隔、状态、预算及固定事件上限负例。
- 完整 GPU051 `--check-inputs` 先发现 GPU024–026 仍固定校验旧 observer SHA。未改旧运行器、构建收据或 explore-139：GPU051 新入口验证项目内 case139 留存的旧 observer 副本及其历史 SHA，在单次输入链校验期间将共享模块的 source-origin 指向该冻结副本，再以当前 observer SHA `11bb162951e2cffd1e2a738e5a008f42fb19cd28beceb802b261e859cb897691` 生成新轮 pin；退出时恢复 active module 路径。二进制仍为 GPU051 `6a0aefc29f5f2cf076548917100a519d7c17bc1b66e3699ab75738271abd52a3`。
- 激活初期发现父 `configure()` 会再次执行继承输入检查；GPU051 现仅在校验窗口将共享 module 的 source-origin 临时指向 SHA 核验过的 case139 冻结探针，历史摘要常量和收据不变，finally 恢复活动模块路径。完整 `p.configure()` 成功，三组针对性单测38/38通过。该修复已提交于 `7bb9bfa`。
- explore-140 后续实际启动成功：GPU051 固定binary SHA `6a0aefc…`，预算1024 events/600秒/4,259,840-byte对象读，manifest/observation/QEMU日志和 guest-5 PNG/RGBA 均已留存。最大记录 frame schedule batch 33；无 GPU fault 记录。真实 Guest 首屏为“Please set the time zone / Set”。CENTER predispatch anchor tick 998，event153 tick1115时wait=117且key_mask=0x100、route input gate不允许输入；event155 tick1187时wait=189，触发原有128 tick保护并停止，CENTER 未 dispatch。保持保护不变；下一步分析时序停点和帧读取开销，在独立 explore-141 优化观察时序后再发操作。

## 12月18日 GPU051 / explore-139 封存证据完整性复核

- 只读按 [139 review manifest](../_scratch/s1-explore/review-139-gpu051/manifest.json) 的 `sealed_sha256` 逐项核对11个文件，`native-observation.json`、`native-manifest.json`、QEMU trace/stderr、RSP、RGBA/PNG、NVMe、GDB console、cmdline 及启动日志全部匹配。启动日志的实际既有位置是 `../_scratch/s1-explore/gpu051-explore139-launch.log`；其余运行日志位于 `../_scratch/s1-explore/explore-139/vm/`。校验结果 `sealed_evidence_ok=true files=11`，未修改证据、未启动VM、未发送Guest输入。
- 交叉字段审计确认 case、outcome、native_image_claim、1024/600/4259840预算、日期扫描空集、CENTER错误、末四停点及对象预算算术均一致；但 review manifest 的摘要字段 `center_attempt_ui_stop_events` 记录了15项，现场 [native observation](../_scratch/s1-explore/explore-139/native-observation.json) 实际有16项（额外为 `614,632,650`，并非 review 中的 `630,648`）。末四停点 `726,746,766,768` 和停止结论不受影响。封存原文件不改，完整运行停点以 observation SHA `0d57bb6c0f3b205fcec736a3148b4fa0b55a289f8fe85152f6339b034ceb5681` 为准。

## 12月18日 GPU041/GPU043 batch41 证据只读一致性复核

- 只读复核 `explore-129` 的 manifest、observation 与 QEMU trace：manifest 中 QEMU SHA `27795f7ee210a48d1b7a8c7e3d0b02ea9cf5d315994c6848bb17ca5ee9f16532` 和 seed SHA `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b` 均与各自 `expected_sha256` 一致；observation 的 `case=explore-129`、`outcome=stopped_on_bound_or_unknown`、`native_image_claim=false` 保持一致。
- trace 的 batch41 区段确认12个 `bitmap witness-hit`，随后 `published batch=41 pa=88cbe800 jobs=15 writes=2085536`，并有 IRQ `level=1` 后 `level=0`；这确认后继 GPU043 在动态上突破了 GPU041 原始的 batch41 拒绝。它不改变 GPU041 本身仍拒绝12次的历史结论，也不构成日期/HUD/MENU或正式PASS。
- 本次仅读取既有文件并计算哈希，未启动VM、发送输入、修改Guest状态或改变源码。复核后哈希为 observation `3c63b771aad225e60e61f8e6730d3e9096d97a6c28c4eac39155d7fe5df65da3`、manifest `4b9a97c602b299a2b1fdebafc87d904be0c0a92d74bb5ad739df2a80a5973886`、trace `3e76d6b7845964275e43460f0a00f359da221fa81cc5b737eb4e2d5d7f31dd45`。

## 12月18日 GPU051 后继运行静态 pin 安全点

- 对唯一现有后继候选 GPU051 做静态输入审计：`gpu050_probe.py` 父运行器、GPU035 基础 binary/receipt/recipe、GPU051 binary/receipt/recipe、048 device overlay、051 DMP overlay、event plugin 和 dynamic list 共11项路径均存在且逐项匹配入口常量 SHA；GPU051 probe SHA 为 `368191baf765365c7ed8f65aebcf9bec20a956dbc49c248321b6f8033b4d99c2`，当前 [gpu_probe.py](../tools/s1_explore/gpu_probe.py) SHA 为 `11bb162951e2cffd1e2a738e5a008f42fb19cd28beceb802b261e859cb897691`。
- 固定构建 binary SHA `6a0aefc29f5f2cf076548917100a519d7c17bc1b66e3699ab75738271abd52a3`，receipt SHA `7d171e434a6c19e1f12cc28cc41203657a3f1f5c9186744bf1ca1e2a4afc18b7`，DMP overlay SHA `bfd1e6a6e0ab4bdd8cdddce376f8e34055dc058802586e416afc13c54901ea33`；本审计仅为未来新 case 的输入就绪性检查，不授予执行权，139 仍不重跑。
- 本次只读审计未启动 VM、进程或网络，未发送 Guest 输入，也未修改构建输入；若要继续动态 GUI 路径，仍须新的明确独立 case 授权并重新核对预算与锁。
- AST 只读导入图确认 GPU051 入口可达 `gpu050_probe → gpu049_probe → ... → gpu024_probe → gpu_probe`，总计25个本地 GPU 模块；当前 [gpu_probe.py](../tools/s1_explore/gpu_probe.py) SHA 仍为 `11bb162951e2cffd1e2a738e5a008f42fb19cd28beceb802b261e859cb897691`，因此未来候选会继承 be69acc 的 host cadence guard，而不会通过入口导入替换 GPU051 固定设备 binary。该图未执行任何模块。
- 对封存 [139 observation](../_scratch/s1-explore/explore-139/native-observation.json) 的有界摘要显示：`event_cap=1024`，对象读取 `157088/4259840`、剩余 `4102752`，`ui_stops` 共92个且末四个event为`726,746,766,768`；`center_attempt`仍为 `unsafe CENTER pre-press scan cadence or state`，`date_setup`和`region_save`没有完成字段，`native_image_claim=false`，owner收尾退出码为`-9`。该复核确认139在保护门处停止而非事件/对象预算耗尽；只读摘要哈希为 `0d57bb6c0f3b205fcec736a3148b4fa0b55a289f8fe85152f6339b034ceb5681`，不构成新的Guest执行或GUI证据。

## 12月18日GPU051原采样行存储离线候选安全点

- 138实际049回放先复现8192存储拒绝；test-only完整cap模型得到10829全边。独立几何以原dmp_hits及Python枚举证明7300边命中原sample、3529从不命中，全部320sample的有序x double bits/direction相同。全band/clip相交，继续缩band不能解决；未减少曲线细分或删同向winding边。独立manifest SHA `e4df21c8850cd7c392716e815e7e319d96542b04ef11eca117dfbf3d8db54b03`。
- 新051只在原bandgate之后增加有效scale1/2/4采样index lower_bound，原表达式row+(sample+.5)/scale；保留完整parse/allcount/fullbounds/原32Mi全边计费、8192cap及publish/EMPTY/IRQ。每次parser重置sample状态，无band/非法scale或越界band禁用。独立源码审查0blocker/0major；补真实完成桥接消除minor缺证，host证据适用范围保留。
- 根代理最终17sample/render+5completion+12probe=34 tests通过：所有sample nextafter/半开边界、8192/8193、坏尾、reset、stroke/winding/no-x-culling、cost±1/共享预算；stored0仍DRAWN、普通全零写拒绝且无DONE/IRQ，mixed写及strictallEMPTY协议保持。[138完整对照](../_scratch/s1-explore/review-138-gpu051/manifest.json) SHA `7a611e01a3704f015f91d26d330478b9b90753a4f0b9198145c89d31e6ef88d5`：实际051/完整test-only049的全部320sample交点、端点序、回调和7.68MB像素一致，10829全边/7300stored，5251pixels/287writes、cost3773028、余29781404。
- 新目录首次构建成功：DMP `bfd1e6a6e0ab4bdd8cdddce376f8e34055dc058802586e416afc13c54901ea33`，recipe `525b6a293dfb7c6ed284c88395195ac56bf2b7b9987539bd88df0c7d0fa3ad6a`，binary `6a0aefc29f5f2cf076548917100a519d7c17bc1b66e3699ab75738271abd52a3`，receipt `7d171e434a6c19e1f12cc28cc41203657a3f1f5c9186744bf1ca1e2a4afc18b7`。保留233sources/1036links/14路径替换、63defs606imports及冻结048device/plugin，接口相等，仅已有natural-event尺寸变化。
- 真实只读inputs/configure审计ok=true：1538pins/2715独立hash；035原dependencyfactory、唯一047044039、050仅一次budget clone、固定1024/600/4259840无refill、native/private函数及helpdoc、配置不重试均通过。脚本在导入前阻止进程/网络/写文件，无尝试；审计SHA `1e0d809cfbb0faa7b179e50522dcbce1a7602d1ebdd583f38af896048edeba7f`，最终051入口SHA `368191baf765365c7ed8f65aebcf9bec20a956dbc49c248321b6f8033b4d99c2`。
- 详细证据与限制见[051审阅](s1-gpu051-sample-review.md)。GPU051已按用户明确授权完成唯一一次新139运行；139已封存，不重跑、不继续放宽guard。仍无地区保存完成、日期/HUD/MENU、postreturn128不同RAWtick或第二新盘全链，正式PASS=0。

## 12月18日 GPU051 / explore-139 单轮运行与安全停止

- 用户只授权 GPU051 / explore-139 一次：候选提交 `8c1c325`、新独立盘、1024 events/600s、一次性 4,259,840-byte 对象预算且无 refill，全部原 guards 保留。实际 [manifest](../_scratch/s1-explore/explore-139/native-manifest.json) 的 GPU051 SHA、独立盘 copy、预算和 `disk_copy_verified=true` 均匹配；运行结束后 QEMU 94153 与 runner 94085 均不存在，VM 锁独占空闲。
- 139 没有复现138的 `path_edges` GPU fault。地区方向自然路径将 `region_index` 变为2、mirror `0200`；第二次 CENTER 路径进入 `modal=14`，观察到一个 `region_save.waits` 停点（event672/tick2039）。随后在再次 CENTER 前的自然扫描节奏/状态检查处安全停止：`ObservationError: unsafe CENTER pre-press scan cadence or state`。这是 runner 的保护性停止，不是时间或对象预算耗尽。
- [139报告](../_scratch/s1-explore/explore-139/native-observation.json)中对象预算为 used157088、remaining4102752。`date_setup.actions` 只有 `open_date` 的前置记录，`checkpoints=[]`、`scans=[]`；`post_return_scans=[]`、`distinct_raw_scan_ticks=[]`，因此没有取得日期完成、MENU 往返或返回后128个不同RAW tick。
- 唯一严格 PNG [139画面](../_scratch/s1-explore/explore-139/guest-5-88cbe800.png) SHA `da18db0bb1bd1458414a0bdafa255c4dd49a8a8f5be077a640f0eac4e13ecf14`，目视仍为 “Please set the time zone / Set”，不是日期界面或拍摄 HUD。没有在停止后补读 guest RAM 帧。完整封存哈希和限制见[139 review manifest](../_scratch/s1-explore/review-139-gpu051/manifest.json)。
- 离线复核表明保护门的直接触发条件是 `gpu_probe.py` 的 `quiet_scans()`：失败时最后四个候选 UI 停点为 event `726, 746, 766, 768`，kind 为 `scan, scan, scan_complete, scan`，相邻 event 间隔 `20,20,2`。虽然独立 tick 间隔仍在既有 `<=64` 窗口内，前置的“每个 event 必须 +2”检查先拒绝了自然 modal-14 扫描节奏；139没有发送这次被拒绝的CENTER输入。
- host 侧最小候选已在 [gpu_probe.py](../tools/s1_explore/gpu_probe.py) 提交为 be69acc：event 间隔改为正向且不超过64，保留停点类型、ready状态、gpio/raw/logical释放、tick窗口、当前停点身份和CENTER预算门；通过 `py_compile` 语法核对，并用封存139的真实末四停点做只读回放，候选返回 true，scan tick 为 `2091,2118,2139`、间隔 `27,21`，未运行测试或VM。回放文件 [_scratch/s1-explore/review-139-gpu051/sealed-cadence-replay.json](../_scratch/s1-explore/review-139-gpu051/sealed-cadence-replay.json) SHA `3cb079fb01dde6ab7ebfc42154b7d597c1d2a5fcaf2acf664f04a0efe87ba39f`，记录 `guest_input_sent=false`；封存清单 [_scratch/s1-explore/review-139-gpu051/manifest.json](../_scratch/s1-explore/review-139-gpu051/manifest.json) 已同步引用该回放，当前SHA `b4bd132a5423a27accdf296e31ddc0e627a0e90af725ddb41f885051174fb60c`。这只是主机侧回放，不构成新的Guest执行或GUI成功证据。详细边界见[pre-press审阅](s1-gpu051-prepress-review.md)。
- 139 已永久封存；不重跑、不伪造 CENTER/MENU 结果。任何新 VM 或 guard 调整都需要新的明确授权；正式 PASS 仍为0。

## 12月18日explore-138 GPU050授权运行与新路径拒绝

- 用户明确授权仅GPU050 / explore-138固定1024 events/600s、一次性4,259,840-byte读取预算后，复核候选提交`e24bcc0`、源SHA、新case不存在和VM锁空闲，使用新独立盘只启动一次。实际manifest的limits/pins、copy_verified及冻结049 binary均匹配；没有进一步扩大预算。
- 地区entry event433/tick1789，ready ticks1747/1757/1772/1789。方向ADC602于event433按下、4095于477释放、readback一致；最终event493/tick1915索引1→2/mirror0200、raw/logical/ladder均释放。第二CENTER event505按下、519释放，路由call event521/tick2014、地区handler event524/tick2014，明确越过137的512门。
- event550停止于trace line31425的`S1_GPU fault reject=0 failed=0 skipped=1`。首拒绝diag48 record1/pair140/job4/stagepath_edges，stored edge_count8192、raster_budget33554432；完整路径pos34204/end45504/11300B、45chunks、truncated0及412个effective-bank寄存器已保存。最后正常主面发布batch138 SHA `191339ee8009f388c1d7c0f91f5d6f4f0d73f8b9373b57a17dc2cdfbda55d062`。数字batch138不是整轮通过。
- 对象budget初值4259840/used94928/remaining4164912/refillfalse；global尚余474events；当前local event_limit749、第二CENTER held44 guest ticks，未碰256/128约束。记录停止原因是GPU fault，非事件或时间预算。`region_save.waits=[]`、无date_setup、无地区保存完成/日期/HUD。唯一严格PNG仍为已目视的时区提示，SHA `da18db0bb1bd1458414a0bdafa255c4dd49a8a8f5be077a640f0eac4e13ecf14`，无fault后RAM补帧。
- 封存SHA：observation `842ff8cdff1641ede3e8d94b97975041bfbee0eb6c1433767ede22cbca49fac6`；manifest `57ae43c9fe6fdcac8bcff1a4e885e329ce685d55b2c3550fa1337584c7e66cde`；trace `93c3ef2fb2d912b3373c268b09f9d5800079b683ef4648c0ce710b65871e45b7`；RSP `b8aeed52be36e52bfb3eba4357e06fe9c0ec0427e78a2de9ad136abaf071a079`；disk `8fafb07b7a95ba87d7a02f1814205a6a431261086b372d71c180ade79d2ab7be`；stderr `2e1ee09a5737b1db6882b85c95000d6193f75c4c3e0636b83d23af6b3bce59cd`。owner return-9、QEMU90731/runner90703均不存在、07:55:26回prompt、VM锁独占空闲。138永久封存；下一步只用现有路径/banks离线定位，不重跑旧盘或先扩大容量。

## 12月18日GPU049保守带区存储启动安全点

- 136完整独立分析四条path均17440非水平边，bbox y891.7596256786492–940.3522598252457，原scale4像素bounds[891,941)，clip包含几何；实际带区[0,80)/[80,160)/[160,240)/[240,320)均严格不相交。actual049源未改动的draw回放四条均EMPTY_BAND，stored0/full17440、target1/range2/read0/write0、32Mi预算不变；假设880–960带仍在8193相关边拒绝。证据_scratch/s1-explore/review-136-gpu049-actual/manifest.json SHA7276fec8e41e810d949609c15fb371dcac414501bc54d4bd5a4057349737c3e0。
- 新gpu049_dmp.c仅保守y带存储；不x/clip剔边，完整parse/全bounds/全计数，8192原容量、原EMPTY及paint/publish/target/range语义不变，原32Mi预算按全部边计费。源SHAdb22c7dd6781dcdb44b683041cd9bb84437f3485ae98602c417888879a8ce176。全bounds有限端点单调等价获独立审阅。
- 一次构建到新gpu-049及gpu-049-sources：binaryd92313b338a775405a3160805255ed75d1fad11d1fd63039618da373d5dccfed，receipt20a7da8b05dfa2cf84aea764328a24fa273100e1868ace04393aa529ab30310f，recipea4ae9ed1a37ea2453d3aa5c28f9442759817dceac42d1ff6823f19af9a2e0fd8。233sources/1036link/14subs，接口63defs606imports一致。actualinputs/configure审计ok=true、1525pins/2705独立hash；完整继承048输入及047→044→039，不叠新framepolicy、035原dependencyfactory、512/600不变。
- 主进程12带区+7完成真实C回归通过。actual049对test-only冻结047大cap逐像素/回调/预算比较；8192/8193、8602全边计费、实际136后续带拒绝、18nextafter边界、stroke2c33/闭合/跨subpath/变换、x外包围/洞、poison状态重置、空/倒置/越界带；有效252136B双job pair共享预算无refill。actual048发布回调覆盖strictallEMPTY/正常/混合和allDRAWN0writes拒绝，无伪DONE/IRQ。host synthetic不等于真实guest生命周期/硬件等价。
- 新盘137已运行并封存；详见下节。日期、HUD、自然MENU及返回后128不同RAWtick、第二独立新盘全链均未取得。
- 137在512 global event上限前完成地区索引1→2输入观察，但没有发送保存CENTER低沿。独立只读预算复核未发现可安全删除的前置原生停点；不能通过少记日志节省执行事件。下一步仅准备有限cap候选供用户审阅，未经明确同意不运行超过512的配置。
- GPU050有限候选已准备并冻结：入口SHA `acc076477f359b155570dc0623329df2e5f84c13e407de8c8837fa3b7b975c83`，预算适配器SHA `afdf8679f22b3f9e6250a3927357cda46aa5315d3cc906f0c862f2d2c82b39e9`。固定1024 events/600s，一次性对象budget 4,259,840 bytes；保留GPU049 binary、唯一047→044→039链及所有身份/输入/渲染门和local 256/48/held128约束，不承诺HUD。19项离线测试通过；真实只读inputs/configure审计1530 pins、1444 unique hashes通过，未启动VM。独立审阅0 blocker/0 major/2 minor。详细边界、minor和审计SHA见[候选审阅记录](s1-gpu050-budget-review.md)。
- 用户handoff要求HUD证据前不得扩大512全局event cap；137显示此限制导致在日期/HUD前无法继续。候选的 activation switch 本身不构成授权；现等待用户明确决定是否批准仅此有限1024/600候选用于全新138。无回复前不启动>512实验。
- 用户随后在明确选项中授权“GPU050 / explore-138”：1024 events、600秒、一次性4,259,840-byte预算、完整观察门。主进程复核候选提交`e24bcc0`及源SHA、VM锁空闲、新138不存在后只启动一次；实际manifest确认冻结049 binary、1024/600/4259840及独立盘复制已核验。此次授权不包含进一步扩容；138运行中，结果待封存。

## 12月18日explore-137 GPU049新盘观察与预算停止点

- 新盘137启动清单[manifest](_scratch/s1-explore/explore-137/native-manifest.json)：GPU049 binary SHA `d92313b338a775405a3160805255ed75d1fad11d1fd63039618da373d5dccfed`，baseline seed SHA `ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`，GPU049同轮输入/adapter pins通过，512 events/600s。新disk SHA `8fafb07b7a95ba87d7a02f1814205a6a431261086b372d71c180ade79d2ab7be`。
- 最严格guest截图[guest-5-88cbe800.png](_scratch/s1-explore/explore-137/guest-5-88cbe800.png) SHA `da18db0bb1bd1458414a0bdafa255c4dd49a8a8f5be077a640f0eac4e13ecf14`，主进程目视仍是“Please set the time zone / Set”。trace无`S1_GPU fault`；batch126后batch129也正常发布，后者SHA `cd7055a5682edece56d28ff307efc8d7177dbbc999a143e0583cf0a979c46251`。这确认越过136的中途fault点，不表示GPU像素/HUD/地区保存已通过。
- report [native-observation.json](_scratch/s1-explore/explore-137/native-observation.json) SHA `6cf7722b915a17c831ad5072165f62fbd60921af106a5d3681a3ffd832449cf3`：自然region entry event421、ready ticks `1649/1667/1682/1694`；ADC602 event421按下、event469以4095释放且QOM readback匹配；event481 region index由1变2，最终GPIO/raw/logical/ladder已释放。只证明地区选择变化，不证明保存。
- `save_region`创建第二个`RegionCenter`。CENTER低沿前先执行event481–493的6个原生release scan/filter停点；之后`CheckedCenter._set_released(False)`的现有安全预算预检需要至少48个event，但全局cap512只剩19。预算检查先于QOM低沿，因而无Guest CENTER press、dispatch或press_observation；event493仅有finally释放清理。`region_save.waits=[]`，无`date_setup`。本地256 event限制尚有余量，实际第一阻断为global512，而不是局部窗或对象读取预算。
- 121→135的第一次CENTER输入、region entry 421→481的61个原生执行停点（GPU submit/step、scan/filter/router/handler及ADC观察）、以及481→493六个释放验证停点均承载身份、输入或图形门。独立复核认为至少需节省29事件才可越过48-event预检，但无可安全删减证据；改为少存观察行并不节省实际Guest执行事件。追加至少13事件才能完成第二CENTER，后续日期另需多个业务输入/等待，故完整日期HUD不可能在当前全局512窗口内完成。
- owner自然异常停止码 `insufficient CENTER observation budget`，QEMU退出码-9。observation SHA `6cf7722b915a17c831ad5072165f62fbd60921af106a5d3681a3ffd832449cf3`；manifest SHA `4c6ab9225d41dda62533d03007d966b9753f37a150cd69f41b8b4f2ac325249f`；trace SHA `9a6f0baee6cd29b419c560402a36175ff9f31cdba531e7383a7cce4e0a4e177e`；RSP SHA `b0a31cff81e39a1451596d29a33bc4c7c3b20865596ea90ce2f769e6f451b725`。QEMU/runner均已退出，vm.lock现为空闲；永久封存137。
- 新盘138不可复用137，也不能重跑旧盘。在保持GPU049及047→044→039唯一采帧链、本地256/48预检/held128 ticks/4096-byte事件推导等现有门的前提下，若用户授权，下一版可审议有限提高global事件cap并同步提高一次性non-refill header预算。该版本不承诺到达HUD；运行前需提供事件与读取预算证明、完整输入审计、严格新增case与确认。没有用户明确授权不启动cap>512。

## 12月18日explore-136完整路径与首次容量拒绝

- 048独立盘136已退出封存，实际binary与d3784cf启动审计一致。原32样本窗在第28个样本event431满足四连续ready tick1639/1692/1696/1706，602 ADC readback相同；方向after/release未完成，不能计地区保存。event467因trace31967原fault skipped4停止，无日期/HUD/MENU。对象预算86056/2162688，剩2076632，未耗尽。
- 136最后成功发布126（SHA79076b08104ddc5c8db97687ca11d706be2ee2d6c4eb1c46711961bef221f915）；失败pair127/job1..4，与135的128区别记账。完整路径20396/20116/20116/20116B已由host chunks保存，无新增guest读取。初始严格PNG主进程目视仍为“Please set the time zone / Set”，非HUD。
- 新严格提取器tools/s1_explore/replay_gpu048_path.py（SHA f328e3ac0d1f5896aff33e44890207c3ff85152c5576167d5bcbb1fa264e803e）已完整审阅；synthetic边界/拒绝证据与真实136回放分开。实际_scratch/s1-explore/replay-136-path/manifest.json四条均与trace path_edges结果一致；冻结047原8192cap与独立插桩版均unsupported/8192，每条cap_hits1，当前包33000000，相对offset10024/9744/9744/9744，原snapshotoffset10024/30148/50272/70396。此时可确认首拒绝容量，尚不证明后续完整解析有效、最终像素或安全修复。
- 证据SHA：observation39ec2fcd465a4c3fdc05ba6789ad4d1dcaac0a52937ee193fe0f40f96360e1c5；manifest9d8d44a4da82f7f3fb2634069cb84015c4bba5d226663804aac71f36f0222af7；trace68e459343345b54fbe63cacaa0d6035782f24f0a887b6fb914cb364964a4ee3b；RSPc2e91fdfdbd9b6d3fb811472483a1452999d6b0162aa53f5dbb6acc7e547b0a9。QEMU-9，03:32:07prompt、VM锁独占空闲；不重跑136。下一步完整path几何/band/clip验证后最小后继，新盘137；提交不是停止点。

## 12月18日GPU048完整host路径诊断启动安全点

- 135故障为pair128/job1..4，只有64字节前缀，不补读fault后RAM、不猜hash内容。新048设备只改host快照helper，冻结047 DMP及其语义不变；8个不同pair/job生命期记录，每条65536B、256B chunks、最大5360行，core reset不补额度。新增guest callbacks为0。
- 新048独立输出一次构建：binary `e1418f939d13911c0cbb55754b01f4df90cf6ae52a21012c52a3816051dd4648`，receipt `9073c7cdb5761afa9161d240307d8aa6d63e555a5e5b8e393881bab25d75c5f2`，233sources/1036复用/14替换/63defs606imports等接口审计通过。namespace prebuild/check-inputs以及实际inputs/configure只读审计ok（1517runner pins、2698文件hash；main1524pins）。047framepolicy仅继承一次，512events/600s未改。
- 主进程最终29真实C回归通过，冻结047双helper实际draw差分覆盖19unsupported和6其他结果、全部非诊断device/banks/raster/path/guest/callbacks相等；路径0/64/256/257/20396/65536/65537、完整5360行、非连续去重/reset不补，20bitmap回归。均为host synthetic，实际135内容尚不可回放。
- 下一新盘136，启动前case不存在且独占VM锁空闲。保持旧盘封存。后续严格重组真实chunks/effectivebanks后先用冻结8192cap定位拒绝；不先扩cap或绕过clip/empty/publish门。日期、HUD、MENU往返、返回后128个不同raw tick和第二盘全链仍未完成。

## 12 月 15 日接管记录

- 以原始记录纠正旧摘要。006 的 008 记录 op29 pending 后遭遇 NativeReadV3 读取预算拒绝，009 完成，010 未接受。006 已退出，退出原因未证实，不重发。
- `d11da1e` 整合继承修改与独立的 `--ui-probe`。仅探索使用 001–007，之后切换到有界 UI 控制。未验证 G2，不能纳入正式基线。原厂 UI 由 Cairo 镜像重建，显式 IRQ 辅助显示。
- 007 于 09:39 启动，已达 LIVE_READY。工作盘和原始记录在 `_scratch/s1-explore/explore-007/`，提交日志在 `_scratch/s1-explore/monitor-007-01/`。仅允许一个提交者，检查 driver 与回执后再决定下一轮。B 暂停。
- 组合回归使用模拟停点、真实 CENTER helper 和 press/release，不等价于真实页面处理。

- 007 的 001 在 Cairo 依赖 NumPy 导入时触发 R2 路径校验错误。未发送按键。身份核验后通过 pidfd SIGTERM 停止 67310 和 67316，owner exit -15。保留 007，不重试。008 只在探索入口提前加载发行版 NumPy，项目源码校验不变。

## 历史记录（以最近一次接管记录为准）

## 已取得的证据

- `explore-001` 使用独立 NVMe 副本和独立 QEMU 端口完成原厂冷启动，`owner.log` 记录 `LIVE_READY`、`ORIGINAL_SWAP_RENDERED`、LCD 同步和输入采样。
- [`frame-0000.png`](../_scratch/s1-explore/explore-001/guest/rendered/frame-0000.png) 是真实 1600×1200 原厂图形帧，显示 “Please set the time zone” 和 “Set”。命令 001–004 有成功回执。
- 请求 005 的 JSON envelope 字节可以正常解析；源文件、`command-005.json` 与 `005.accepted` 的 code 相同。生命周期拒绝的原因是该 code 不等于 composer 当时要求的固定第 5 条启动命令，属于错序提交，不是 JSON 空白或编码问题。controller 退出前没有执行该 code，也没有完成回执或 CENTER 路径结果。

## 提交协议修正与运行记录

- `tools/s1_explore/submit.py` 现在在写入前校验 expected payload；序号 001–009 默认比对已保存的 actual43 命令，序号 010 及之后必须显式给出 expected 请求。
- `tools/s1_explore/README.md` 说明 composer 请求顺序和 JSON envelope 的解析语义。
- 全新 `explore-002` 的 001–004 成功；005 使用了匹配 composer 的 payload，但执行时尝试读取 `/mnt/e/Project/S1/...` 兼容路径失败。没有提交 006–009。失败日志和回执原样保留，没有改写请求或补造成功结果。
- 已按进程 boot ID、PID、父子链、启动 ticks 和 case 路径核验并定向终止 `explore-002` 的 controller 与 QEMU；所有相关进程已退出，`vm.lock` 空闲。运行 manifest 已补记实际 QMP/GDB/AUX 端口（46017/48503/46677）。
- `run_explore.py` 已改为从实际 QEMU 命令行记录端口，并在观察期限结束时收尾隔离进程组。新的运行需经 `tools/s1_baseline/run-in-ext4.sh` 建立项目内历史路径别名；免交互 sudo 检查因缺少密码返回失败，尚未启动下一案例。
- sudo 入口可用后，下一步在全新案例按 001–009 正序推进；010 保存 G2 快照并重新计算门控；门控允许时再发 011 原厂 UI 诊断请求，观察首次设置流程和后续界面。每条命令保存请求、回执、截图和原厂状态。

## explore-005 命令 001–008 检查点

- 全新 `explore-005` 使用独立 NVMe 副本启动。命令 001–007 均有成功回执；首帧为真实 1600×1200 原厂“Please set the time zone / Set”界面，记录了 LCD sync `196→2, 232→3, 232→4` 和原厂 CENTER sampler。
- 命令 008 已 accepted，但 `completed-008.json` 为 `ok: false`。`owner.log` 显示 `inherited_watch_v12.checked_step` 在 `StartupTrace.run_until` 的 `emu.step()` 前抛出 `TimeoutError: original startup step lacks its fixed 5s remaining budget`；计时记录中该次 10 秒调用运行约 5.09 秒，最后一次 guard 只剩 4.93 秒，故执行器按原保护拒绝继续单步。
- 同轮 G2 快照仍为 `outcome=incomplete`、`reason=target_rpc_not_observed`、`endpoint_hit=true` 且 `transactions=[]`；008 计时回执为 `complete_baseline_pass=false`。未提交 009，也未进入 010/G2 后续门控或 UI 分支。该结果只证明观察预算保护触发，不能据此认定原厂 guest 失败。
- 将 008 与 actual43 固定请求对照后确认，失败命令中的 `run_until(..., 10)` 是被 `submit.py` 校验的原始 payload；在当前请求顺序与门控下，不能只把 timeout 改长后重交，也不能从新 case 绕过同一固定请求。继续需要新的明确授权以调整探索协议或冻结预算策略；否则保留失败证据并停止推进该命令链。
- 收尾核对时 launcher PID 172477 仍在 pty-2 运行；按既有约束保留现场，未中断 runner、未启动第二台 VM。后续命令需先解决本轮失败后的安全处置与新鲜 case 策略。

## 独立控制器与能力门槛复核

- 探索控制器现显式选择 CPU 0 取快照；执行期异常写入 `unknown` 回执后停止该 case。启动器只有在成功发布序号 009 的完成状态后才进入探索循环；提前退出会终止，不消费探索请求。
- 离线回归：探索控制器 12 项、启动器/预算适配 21 项、v13 预算回归 16 项；`python3 -B tools/s1_baseline/check_workspace.py` 报告 v20 OK。`submit.py` 的原始启动命令校验和实际启动器改写均仍在仓库内，未运行真实 case。
- 信任的 QEMU 9.2.4 编译有 `usb-kbd`、`usb-mouse` 与 QMP `input-send-event` schema；探索 owner 使用 `-nodefaults`，未附加输入设备，且没有 `query-input-devices` 命令，故尚无证据证明按键能抵达 Guest。`-display help` 仅列出 `none`；原生 S1 scanout/framebuffer 未识别。
- 空机型只读 QMP 探针未载入固件/NAND、未执行 Guest，也未创建 case。`query-input-devices` 返回 `CommandNotFound`；向 `-S` 的 prelaunch 状态发送 `input-send-event` 返回 `VM not running`，该错误不能推断运行中 Guest 的消费能力。当前显示与输入能力门槛未满足，`explore-007` 仍未创建或启动；必须先取得目标运行配置中的输入路径与可用图形输出证据。
- runner 已增加一个 workspace-local `s1-explore-capabilities-v1` 证据包的格式与哈希 sanity check，并在创建探索目录、复制 NVMe 或启动 owner 前执行。检查包含目标 QEMU 与生成 launcher 哈希、QMP 记录形状、同尺寸变化的 PNG-like 字节和 bundle 内附件哈希；缺少或结构不符时会拒绝，失败路径不创建 case、不复制磁盘、不调用 `Popen`。
- 独立 review 确认该 bundle 仍不是可信能力证明：当前 PNG 校验不解码完整 PNG，QMP 记录不证明运行中 Guest 收到按键，证据和 subject 哈希由调用者自述且没有签名或独立来源。测试 fixture 甚至是截断 PNG；因此不能把该参数当作真实能力门槛，也不能据此启动真实 case。runner 外层预算适配测试现为 23 项。
- 请求若已 claim 为 `.processing` 而未写出回执，结果保持未知；已补测试证明重启不会重放，也不会伪造回执。交接要求保留该文件和 case，调查后用新 case。

## 边界

仅运行 Linux 工作区中的探索性 QEMU。未触碰正式验收实现、冻结源码、原始镜像、既有 actual case 或 Agent B 文件；不做实体机操作、外部依赖或 push。当前尚未证明首次设置已完成、CENTER 输入交互、可交互拍摄 HUD 或独立工作盘二次冷启动。

### explore-008

001–007 通过，进入新探索控制器，首帧摘要与 006 相同。快照 tick 2862、scene 0x1001 / modal 0x23f、clock_valid 0000、route 1、handler 5814231。请求 explore-000002 在按下前的释放采样遇到 0x49be76，未取得释放序列，回执 unknown，不重发。退出校验另报 bootstrap module globals changed。后继仅在按下阶段布置 dispatcher 断点，且将预算函数替换限制在单次调用内部并在 finally 恢复。未确认页面消费，未做 G2。

### explore-009

001–007 已完成。CPU0 释放扫描完成后 GPIO 从 16 变为 0。tick 2733 在扫描点 raw=0，同 tick CPU2 的 0x49be76 停点 raw=16。控制器在核对参数前提前拒绝，未确认分发或页面消费。退出未再见 bootstrap globals 异常。后继同时检查按下电平、同 tick 扫描和 raw 位、CPU 和分发参数，并只读观测后续过滤与路由。
- 010 的 CPU2 首个 dispatcher 实参是 (0x0f03002d, 0)，非 CENTER。CPU0 tick 2855 GPIO 低，CPU2 tick 2856 raw=16。后继只在校验完整停点身份后继续非目标事件，保留 16 tick 和 256 停点上限。低电平扫描与原始位允许同 tick 或紧接的下一 tick，但分发仍必须匹配 (0x0f000002,7)。

## 011 交接安全点

首次 Set 后 route 1 → 32，scene 0x70db / modal 0，clock_valid 0000。输入前后和释放已核实，地区新图与 HUD 尚缺。见 [A 线任务书](s1-agent-a-handoff-2026-12-15.md)。

随后在 011 误提交一次裸 `continue`（explore-000007）。`vCont;c:1;c:2;c:3;c:4` 超时并返回 T02；回执为 `unknown=true`，owner 以 exit 1 退出。按协议将此 case 终止，不重放、不再请求；操作偏差已确认并记录。

地区采帧方案核查：参考 `s1_graphics_run_native_swap.py` 在 `draw_calls` 分支调用 `mirror.return_to_caller`，跳过原厂 API 并改写 Guest 返回状态，违反本任务禁止改写 Guest PC 的约束。故未添加包装该 helper 的新操作，也未创建后续 case。现有 `_center_next_stop` 在遇到图形停点时同样会调用 `next_swap`，须先查明可保持原厂指令流的有限绘制观察路径；在此之前不再推进图形停点或注入输入。

## 原厂图形采集能力探测

- 用户允许合理的运行探索后，重新审阅已批准的探索设计：HUD 证据须来自原生 Guest framebuffer 或连接的 QEMU 显示后端；软件 mirror 仅是宿主重建输出，不能作为原厂屏幕证据。因此不采用“Cairo mirror 保存帧”作为地区/HUD 验收路径。
- 固定 QEMU 的 `-display help` 仅列出 `none`。再用同一 binary 启动 `-machine s5-rtos -display none -S -nodefaults -qmp stdio` 空机型，不加载固件、NAND 或工作盘；QMP `human-monitor-command` 执行 `screendump /dev/null` 返回 `unknown command: 'screendump'`。随后执行 QMP `quit`，终端返回 shell；进程核对只命中核对命令自身。
- 仓库 `graphics_hle.py` 明确将 surface 实现为线性 host bitmap，并记载 Guest native pixel buffer 不同步；`eglCreateContext` 记录的资源请求也不包含 framebuffer/pixel-format/rendering state。故现有 Cairo surface 和该 QEMU build 均未提供原厂 scanout 采集通路。另以同一空机型验证 HMP `pmemsave 0x70028000 4 "/dev/null"` 成功；这只证明已知 Guest RAM/SRAM 区域可只读导出，不提供相机 framebuffer 的地址、尺寸、stride、像素格式或同步/生命周期合同。现有 `native-surface-abi.json` 属于 S5 程序哈希 `fc496d62…`，其 DWD/descriptor ABI 不作为 S1 地址或布局证据；S1 只读确认到 EGL surface 的宽高字段。
- 此次空机探测没有创建 case、改动 launcher、运行固件或触碰 011；也没有把任何镜像帧当作新原厂画面。像素面与布局尚不能验收，但不要求先掌握全部动态地址才允许独立观察：可在新实例的原厂创建或交换停点，有界只读采集对象和描述符，再核对地址域与布局。
- 更正上一条审计：S1 主程序基址并非未验证。隔离候选 QEMU 的 `candidate-compat/verification.json` 与 `notes/s1-qemu-fidelity-2026-12-03.md` 记录 loader1 自然装载后，在 PC `0x130004` 对 `[0x130000,0xf50000)` 的 14,811,136 字节逐字节校验成功，RAM 和 `03_program.bin` SHA-256 均为 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`。这是历史隔离运行证据，不代表本轮固定 QEMU 的新运行。
- S1 的 postboot1 基址/长度另有模块表证据：`original-task275-module-proof.json` 记录 `05_postboot1.bin` 位于 `0xf50000`，长度 `0x480000`。对其 `0xf6adbc` 窗口创建调用者的 Thumb 指令追踪显示，它先调用主程序 `0x3cdf6a` 构造窗口对象，再将返回值作为 `eglCreateWindowSurface` 的 native-window 参数；历史 native API 记录给出 `0x5c63310`、1600×1200，CreateWindowSurface 返回 EGL surface `0x5c67560`，后续 attrib 与 swap 记录沿用该 surface。`explore-005` 启动时另有相同程序 RAM 的独立全量哈希校验。不同历史记录只能各自证明其事件，不能拼成同一时刻的像素帧。
- 上述运行参数证实此前“没有 runtime window 参数”的说法错误，但它们仍是对象/句柄，不能直接解释为像素指针。本轮另将 explore-005 的 loaded-program.bin 与当前 03_program.bin 全量比较，14,811,136 字节一致；主程序与 postboot1 的 SHA-256 分别为 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`、`c1878db5c769bb21db449193d1758815fd21f050e253386ec5e33c1af68bcfe7`。

### S1 窗口布局和下一次原生观察

- 静态审计找到 S1 自身的对象链。创建路径 `0x3cdf6a → 0x3ce0ae → 0x3bf026 → 0x3bf11a → 0x3bed6a` 分配 0x38 字节窗口 W。lead 已独立反汇编核对：magic 为 `DWD\0`；`+0xa/+0xc` 为可见宽高 u16，`+0xe` 为字节行距 u16，`+0x10` 为内部格式，`+0x2c` 为主面长度，`+0x30/+0x32` 为存储宽高。分配路径将尺寸向上对齐且最小为 32，行距乘存储高度得主面长度。`0x3bed84` 的 TBB 原始表是 `03 09 06 06 06 00`：内部格式 0 为 32bpp，1 为 8bpp，2/3/4 为 16bpp，5/6/7 的主面为 8bpp。仅知道位深尚不能命名颜色通道顺序、packing 或 tiling。
- 子代理进一步追踪：W 的 `+0x18/+0x1c` 是两个主面描述符指针，内部格式 6/7 另有 `+0x20/+0x24` 副面；`+0x34/+0x36` 为槽数和当前索引。下一槽索引取 `(索引+1)%槽数`。这些字段需在新实例中检查，不把历史句柄当固定地址。
- lead 已独立核对 create 的 `0x38d598 → 0x3ceb22`：分配 0x18 字节 B，`B+0xc=W`，surface `S+0x6c=B`。地址查询 `0x3d544a` 优先取 `D+4`，为零时经 `0x3bc12e` 转换 `D+8`；该转换依赖全局区域表，不能据名字或数值直接认作物理地址。新观察保留 D 原始字段及 G=`0x26e963c`，先证实地址域再采像素。
- lead 已独立核对 OpenVG 交换分支 `0x38f6f4 → 0x3b8660`、`0x38f708 → 0x3cea22`，以及 `0x3ce9bc/0x3ce9c8 → 0x3d517e` 的描述符更新实参。`0x38f70c` 未检查后一次调用结果便跳转，`0x38f732` 设返回值为 1；因此旧 eglSwapBuffers 返回 1 不足以证明 GPU 已渲染或 LCD 已提交。此前关注的 `0x38f67e` 不是这条 OpenVG 窗口主分支。
- 下一实现采用独立的新实例原生观察入口，在首次未经过 HLE 的 create/swap 边界记录 CPU、真实停止包、原厂代码身份、W/S/B/D 和区域表；读取前验证范围与大小，限制总时长和停点数，未知停止立即终止。现有固定 001 请求第一步就调用 mirror，不能拿它充当原生观察入口。不得用 return_to_caller、改 PC/寄存器或替换 API 来获得结果，也不向 011 注入代码。
- 工作区自检通过。普通 bash 的免交互 sudo 检查返回“需要密码”；随后用户确认已在侧边栏授权，读取终端并在其已授权环境内完成私有挂载下的 v20 自检，仍以普通用户运行。此刻无 QEMU 实例，尚未创建 012；新工具准备和测试完成后才能启动。地区新图、日期时间、HUD、128 tick 刷新和独立新盘复现均未完成。

本文件早期把 Cairo 重建的时区 PNG 称为“真实原厂图形帧”，措辞不准确。它证明原厂绘图调用所重建的内容，不是已验证的 Guest 像素面或 scanout；当前验收以本节及原生内存证据为准。

### explore-012：首次未经过镜像的窗口对象

- 新增 `tools/s1_explore/native_window_probe.py` 与 fake transport 回归；lead 独立执行 16 项测试和输入身份检查通过。工具使用统一 VM 锁、独立 NVMe 副本、真实 RSP 停止包、CPU/CPSR 和原厂代码字节校验，设 300 秒总体期限、85 秒单次 continue、128 个执行事件上限。核心检查不依赖 assert。新增实现限定路径提交为 `557e383`，调查笔记安全点为 `f234e6e`。
- 在用户已授权的侧边栏私有挂载环境中运行全新 012。自然 loader 到 `0x130004` 后导出的 14,811,136 字节程序 SHA-256 与固定输入一致。此后自然执行 APU 并经过 `eglGetDisplay`（`0x38c698`）；`eglInitialize` 入口实际为 `0x38c6b2`，原工具名称已更正。没有调用 mirror、HLE、旧 bridge，也没有写 Guest PC、寄存器或 API 返回值。
- `native-observation.json` 的事件 5 在 CPU2、`0x38d5ee` 停止，真实包为 `T05thread:03;`。同一时刻 r2 指向 W=`0x5c63310`，原始 56 字节和 SHA 均已保存。W 实测宽高 1600×1200、pitch 6400、内部格式 **0**（32bpp）、存储宽高相同、长度 7,680,000、槽数 2、当前索引 0。此运行实值不等于先前 postboot 调用者静态推断的内部格式 3；不能据相同历史句柄把两者混为同一调用。
- 同一停点读取两个 D：`W+0x18 → 0x5c56988`，其前三字为 `(0x09411800, 0x89411800, 0x09411800)`；`W+0x1c → 0x5c56960`，前三字为 `(0x08cbe800, 0x88cbe800, 0x08cbe800)`。G=`0x26e963c` 的前 16 字节为 `1301000000e8cb0800e8cb8800007001`。这些只是同次运行中的地址域线索；没有把其中任何值直接当作 PA 或读取像素。
- 事件 6 等待首次 `0x38f5e2`，85 秒上限到达后 QMP stop 返回 `T02thread:04;`，报告为 `stopped_on_bound_or_unknown`。此后未重试执行；只关闭该工具自己创建的 QEMU，保存的退出码为 0。不声称 GPU 已提交、surface 创建完成或已取得新图。下一新实例应先捕获创建返回和早期 VG/等待边界，避免仅等待末端 swap。
- 证据目录为 `_scratch/s1-explore/explore-012/`，原始 manifest、执行收发、窗口字节和超时回执保留。012 不再使用；地区新图、日期时间保存、HUD 和完整冷启动复现仍待完成。

### explore-013：原厂创建返回与早期绘图阶段

- 创建/绘图阶段观察扩展提交为 `f034270`；主代理核对冻结哈希、独立反汇编停点并执行 24 项回归及 8 项输入身份检查通过。新实例使用独立工作盘；自然装载的全程序 SHA-256 再次匹配固定输入。
- 事件 6 在 CPU2、`0x38d5fc` 取得真实原厂创建返回 `r0=0x5c67560`。同次只读链为 `S=0x5c67560 → B=0x5c569b0 → W=0x5c63310`，B 的衍生 D 为 `0x5c569d8`，另一槽为零。W 仍为 1600×1200、pitch6400、内部格式0（32bpp）、两槽、index0；衍生 D 前三字为 `(0,0x88cbe800,0x08cbe800)`。保留原始字节，不将其解释为物理像素地址。
- 八次 render 观察依次为 makeCurrent、command_dispatch、drawPath 三次、makeCurrent 两次、clear；全部 CPU2、真实 T05 且主程序代码身份匹配。最终 clear 参数为 `(0,518,1024,682)`。21 个 run/step 事件后按阶段上限正常结束，outcome=`render_stage_event_cap_reached`，不是超时或队满判定。没有到达 swap，也未取得 GPU 完成或像素证据。
- 自有 QEMU 退出码为0，后续进程核对为空；完整证据在 `_scratch/s1-explore/explore-013/`，不继续或重用。下一独立实例将普通绘图入口各观察一次，保留队列重试和swap，以免重复入口消耗全部阶段额度；总期限和事件上限不增加。

### explore-014：去重后仍在clear之后等待

- 普通阶段入口各观察一次的扩展提交 `b4a95e3`，主代理亲跑26项测试通过。全新014重复取得原厂创建返回S及早期makeCurrent、command_dispatch、drawPath、clear；自然装载主程序完整SHA再次匹配固定输入。
- 第15次执行等待下一阶段20秒超时，真实包 `T02thread:04;`；未见flush、finish、swap或queue_retry。依照同一deadline只采一次四核只读快照，CPU0–2均为 `PC=0x21eb2a`，代码匹配固定主程序（`0x21eb28`为WFI）；CPU3的PC=0x3a0仅记数字，不跨域读指令。空闲核快照不能定位已睡眠的consumer。
- 自有QEMU退出码0，终端已回prompt，进程核对为空。证据 `_scratch/s1-explore/explore-014/` 永久保留，不继续或重用。静态审计另见 `notes/s1-native-command-queue-audit.md`：固定QEMU缺失0x7c168000图形块，但014实际是否阻塞于该完成等待，须由下一独立015的消费路径停点证实。

### explore-015：自然到达消费与硬件完成等待

- 可选 `--consumer-probe` 提交 `06fa140`；主代理亲跑普通与-O各32项通过，八项输入pin匹配。默认render路径不变，新增模式仍受300秒总期限、128次执行、每阶段20秒和8个consumer事件限制。
- 全新015再次自然装载相同完整程序并取得S=5c67560。CPU2事件7在3cf7ec取得0x78B弹出命令，事件9到达3cf7f2；随后事件11在3d319c记录r4=8、RAM中的base=7c168000/status=0。第一条pop命令kind=12，不能与后续kind8混为同一命令。
- 同次MMIO日志记录双路地址09b64800/09be4800和长度寄存器2020/670、门铃10001/1，固定QEMU全部ignored。事件13等待后续consumer位置20秒超时；未见三个状态处理入口、swap、GPU完成或真实像素。一次只读四核快照后停止，自有QEMU退出0、prompt恢复、进程核对为空。证据 `_scratch/s1-explore/explore-015/` 保留且不可复用。
- 部分GPU模型已在嵌套仓找到，可读取guest命令并写回guest RAM；但存在未支持/失败/拒绝也交付完成及首路早完成的夹具语义，不能直接接入作为验收。详见 [队列动态审计](s1-native-command-queue-audit.md) 和 [模型复用审计](s1-native-gpu-model-reuse-audit.md)。下一步在全新实例只读取得实际提交描述符与地址域证据，先离线核对真实流。
- 继续披露现有machine/APU/PHY fixtures及synthetic UART2 command14回复；本轮未取得地区新图、日期时间保存、HUD或128 tick刷新证据，不计正式验收。
- 同轮只读workspace自检再次通过：v20的923项输入、514项源、45项archive-external，共930个不同本地文件及s1-rtos机型可用。该宿主结果不等于原厂启动或显示验收。

### explore-016：首次取得当前类型8的真实提交描述符

- 工具提交 `ebf0ca4` 增加独立可选 `--dmp-submit-probe`；主代理完整审阅该次production差异、亲跑普通与-O各41项通过，两个工具SHA与worker冻结值一致，八项输入pin匹配。旧06fa140的完整差异审阅断言过强，已在Timeline纠正；不能把工具输出裁剪部分算作亲读完成。
- 全新016在CPU2事件11自然到达3d2f4e，live `lr=3cf781`、`r0=r5=038f7b98=r4+30`；packet=038f7b68、sp=038f7ae8，packet=sp+80。当前8B头明确为flags=0、kind=8，与早先一次性pop的kind12分开归属。
- 64B描述符SHA256 `a52220e4e519f6572a799e7636f6b32c4c079a534c858da753c8d667f02d8c02`；前四word为 `09b64800,4040,09be4800,ce0`，其余12word为0。右移1得到硬件长度2020/670；按8B单位为65792/13184B，合计78976B。内部地址仅记录opaque，没有用作CPU VA或读取命令流。
- 事件13仍到3d319c、kind8、base=7c168000/status0，后续20秒等待T02thread:04超时，无状态处理入口或swap。报告outcome=`stopped_on_bound_or_unknown`，**owned_qemu_returncode=-9**；不能沿用015的退出0说法。主代理已收集终端job、确认prompt恢复，并以pgrep返回1且stdout空核对无QEMU进程。016封存，不续跑或重用；证据 `_scratch/s1-explore/explore-016/`。
- 固定板的高PA不是低RAM别名，独立主代理静态核对见模型审计后续节。下一采流必须在全新case验证当前CPU VA→PA与明确独立DMA预算；原ObjectReader的64KiB不足两路，不能静默扩大。尚无地区新图、GPU像素、HUD或刷新验收；machine/APU/PHY及synthetic UART2 command14的真实性边界仍适用。

### 017–022 与离线回放收尾

- 017 超时。018 在 `0x89b64800` 的地址转换回执校验处停止。019 将地址检查绑定当前 CPU，核实两路候选范围。020 与 022 在真实提交停点各导出两路命令，长度分别为 65,792 和 13,184 字节。两次采集逐字节一致。017、019、022 的 QEMU 退出码为 -9，018、020 为 0。022 探针本身退出 0。所有退出码与采集结果分别记录。
- 021 走旧 UI 启动链，002 在 35 秒期限内未完成，owner 退出 124。未取得新快照或按键回执。旧链会经图形镜像改写返回状态，此后不再通过它推进 UI。011 首次 Set 后的记录仍是最远页面状态。
- `7a2cca8` 的 022 在 CPU2、`0x3d2f4e` 取得类型 8 的提交。高地址 `0x89b64800`、`0x89be4800` 有命令，两处对应低地址 `0x09b64800`、`0x09be4800` 各读 32 字节全零。合计 79,040 字节，预算 131,072 字节。该结果排除了在本机型直接用这两个低地址读取首批命令的方案。设备地址转换通则及目标像素区仍需独立验证。
- 按 016 的 `vm/qemu-trace.log` 第 4084–4096、4186–4201 行修正 `dmp_pair.h` 和 `replay_pair.c`。首次空闲 `+1800=0` 不计应答，`+1214=0100ffff` 用于空闲配置。两路应答且完成位置位后才允许 `+1214=01000000` 和完整 4 字节读取 `+1200` 清除完成位。拒绝重复清零、提前应答、提前清除、重复清除和短读。应答及清除在离线测试中模拟，尚无该固件实际返回的动态证据。
- `_scratch/s1-explore/replay-022/` 仅用已有数据。GCC `-O2 -Wall -Wextra -Werror` 编译成功。`draw` 首批 61 个作业，783,203 次像素写入，目标 `08cbe800`。同一批再回放一次共 122 个作业，两次完成通知均已撤销。7,680,000 字节结果与 `replay-021/draw5.rgba` 逐字节一致，SHA-256 `001f31d8bbb576d27e47b3f0ce1f6f6146f2220d71add72694240a61d20e16d1`。`bad` 拒绝一批，`deny` 有 12 个作业失败，两者均零像素写入、零完成通知。探针普通与 `-OB` 各通过 48 项。
- 用户要求在本安全点收尾。未新开 023，未构建或启动接入该模型的新 QEMU。当前仅验证宿主离线绘制，未写回 Guest 帧，未验证换帧或 LCD 输出。待核实提交时的目标槽与整帧高 RAM 映射、成功后写回以及原厂应答过程。地区图、日期时间、拍摄 HUD、菜单返回、128 个不同扫描 tick 和独立工作盘复现均未验收。

### 023–032 首次在原厂 swap 入口读回时区提示和 Set

EXPLORATORY，G2 NOT_EVALUATED。独立 QEMU 9.2.4 仅在 S1 profile 和 `S1_EXPLORE_DMP=1` 下挂载设备。沿用原有启动 fixtures 和 UART2 command14 测试回复。未使用图形 API 镜像或手发 IRQ。设备读取运行时 G、两个槽、绑定对象及两路 producer，核对页翻译和 RAM backing。模型在暂存帧绘制，整帧写入 Guest 并逐字节读回通过后才发 IRQ 256。该映射仅在此窗口验证，不能外推为通用 DMA 别名。

- 023/024 碰到高地址符号扩展，004 改为先转 uint32_t。025 首批 61 个作业和 783203 次像素写入，CPU2 应答并发起下一次提交。026 和 027 的跟踪器分别误用了 bytes 的索引和 JSON 序列化。027 报告只到事件 13，记录的 PID 已不存在，退出码未知。026 和 029 的记录已离线重放，整份 JSON 往返一致。
- 028 首批清除后 CPU2 对 +1214 写 0000ffff，005 仅在已完成批次且清除后的空闲状态接纳该值。029 已得第二批文字，随后遇到类型 10。030 验证该类型的 producer 与两路地址和长度，绘制第三批时 3 个作业失败。031 的日志 4854–4858 显示连续三次 3584 字节位图读取被拒绝，失败批未发布。007 允许读 G 内相对偏移 11e6000 起的三块，逐页核对，禁止与显示槽和命令流重叠。
- `_scratch/s1-explore/explore-032/vm/qemu-trace.log` 4040–4390 行及同目录上级 `native-observation.json` 记录 5 批，依次完成 61、8、3、13、16 个作业。五次 IRQ 高低和双路应答。每批由 QMP 从 88cbe800 读回 7680000 字节，SHA 与设备一致。`guest-5-88cbe800.png` 可读 Please set the time zone 和 Set，原始 RGBA SHA256 `f0e3920e80ca603d20edddf27b8222a55111c176769650c3d95ea2bc6fb42015`。事件 21 CPU2 进入 38f5e2，r1=05c67560，LR=00f6b2e1。未执行到返回，LCD 输出、地区选择及后续设置待证。032 探针退出 0。023–032 的 QEMU 回收码依次为 0、0、0、-9、未知、-9、-9、0、-9、-9。
- `_scratch/s1-explore/gpu-regression-M0V7NE` 用 GCC `-std=c11 -O2 -Wall -Wextra -Werror` 编译回放。029 首批输入重复两次共 122 作业，2 次上升、2 次下降并清除。bad 拒绝一批，deny 失败 12 作业，均无像素写入或中断。三项退出 0。
- 普通用户 `python3 -B tools/s1_explore/build_gpu.py NNN` 使用新编号，新二进制和源文件摘要见各自 build.json。032 使用 gpu-007，SHA256 `64dcec38172d32f46f72d75424ca41d117ff1a0ebd63d4d76a62168cc30bba09`。复验使用新的 case，经 run-in-ext4.sh 执行 `python3 -B tools/s1_explore/gpu_probe.py --case explore-NNN`。

### 033–034 原厂换帧返回和第一次按键扫描

EXPLORATORY，G2 NOT_EVALUATED。033 事件 23 的返回 PC 超出主程序，探针拒绝继续，退出 2，QEMU 回收码 -9。GPU 探针追加受限的 postboot1 身份校验，基址 f50000、长度 480000、SHA256 `c1878db5c769bb21db449193d1758815fd21f050e253386ec5e33c1af68bcfe7`，只接纳 f6b2dc 调用 38f5e2 后的 f6b2e0、f6b2e2，逐停点比对 16 字节。基础探针仍只接纳主程序。

034 的 `native-observation.json` 显示事件 21–24 在 CPU2 同 SP 返回 1。W 的 slot_index 从 0 变 1，W+18/+1c 两个描述符不变，B+10 对应 D 的 +4 从 88cbe800 切到 89411800，+8 从 08cbe800 切到 09411800。五批原始帧逐一复核摘要，末帧与 032 相同。事件 25–28 为 CPU0 的 2e35e4、2e1b1a 及单步，tick 25、GPIO 10h、raw/logical 均为 0、route 0、clock_valid 0000。探针、QEMU 均退出 0。尚未证明 LCD 扫出或按键交互。

### explore-035–047：原厂 UI 等待与有界 CENTER 扫描

- 035、036、039、040 是全新探索实例，记录 `gpu_prompt_route_wait_limit`；QEMU 回收码均为 0。035 的末态仍为 route 0、selector `0xffff`、GPIO 释放、raw/logical 为 0；039、040 的场景记录到 route 1 / selector `0x1001` 的 scene write，但等待探针仍未完成 CENTER 交互。
- 036、037 的有限等待停止记录及 038 的 CENTER 超时分别保存；036 QEMU 回收码 0，037 为 -9，038 为 0。037 的 swap 返回 1 和时区提示双槽证据与其等待结果分开解释；该批没有设置完成或 HUD 证据。不据停止状态推断 Guest 的最终可交互状态。038 首次有界 CENTER 探针在 UI scene write 后以旧 16 tick 按住界限停止；039、040 没有证明按键处理。
- 041 在预按键连续 UI 停点校验时拒绝输入，原因是 scan tick cadence/state 不满足保护条件；只留下 released 边沿，QEMU 回收码 0。审查发现过滤 `scan_complete` 会人为造成停点序号跳号，已调整为保留完整连续停点，并把 wrap-safe tick 间隔上限由 48 提到 64。
- 042 实际记录 CENTER 按下及释放边沿，GPIO 拉低，但 raw/logical 未置位；按下后首次停点 tick 间隔为 24，旧 16 tick 硬限触发，finally 释放按键。QEMU 回收码 0，探针退出 2。
- 043 使用新实例及 64 tick 硬限。CENTER 按下边沿记于 event 81，释放边沿记于 event 89；GPIO 低电平从 tick 641 的 event 83 可见，但 raw/logical 仍为 0，UI route/scene/modal 与按键前相同。按住从 tick 616 到 tick 697，跨 81 tick，超过 64 tick 上限后有界停止并释放。探针退出 2，QEMU 回收码 -9。该结果说明调度扫描等待可能长于 64 tick；不得据此取消硬限或声称原厂按键已消费。
- 043 证明实际按键处理窗口已跨过 64 tick 上限；随后将按键硬上限提高到 128 tick，pre-press scan cadence 仍限 64，stop-event 上限仍为 256，整体 wall deadline 与 finally-release 保持有效。边界回归覆盖 128 tick 上限和异常释放；106 项离线回归通过。本验证只覆盖探针保护逻辑，不代表 Guest UI 响应。
- 044 使用 128 tick 硬限：CENTER 释放沿于 event 97；event 95/tick 693 的 router state 已有 GPIO 低及 raw `0x10`，但该证据距最近 scan_complete tick 681 为 12 tick，旧关联容差 1 tick 造成探针拒绝，QEMU 回收码 0。不能把该错误表述成 Guest 未采到按键。随后将 raw/GPIO 与低电平扫描的关联窗口改为最多 64 tick，并把 CPU、PC、CPSR、r0、r1 写入后续 UI 停点证据；精确 CENTER dispatcher 参数校验未放宽。045 用新实例验证此修正。
- 045（新实例）event 81/tick 577 按下；event 91/tick 643 的低电平 `scan_complete` 仍为 raw/logical 0。event 93/tick 654 首次观察到 router raw `0x10`、logical 0，但这是 CPU2 的非目标参数 `(0x0f03002d)`；event 95/tick 654 才出现精确 `(0x0f000002, 7)`，随后释放，按住 77 tick。event 97/tick 672 转到 route 32、selector `0x70db`、modal 0，候选 PC 列表虽含 `0x58b7d6`，实际 PC 是 CPU0 `0x2e35e4`，并未命中 handler。旧控制流仍走到 event 177/tick 1378、modal `0x4a`、key_mask `0x100`，不能作为 handler 后 32 次扫描验收。结果 `gpu_center_released`；数字探针退出码未记录，QEMU 回收码 -9。此后已加 fail-closed 门槛，未实际记录 handler 不再进行后续循环。
- 045 的 10 个已发布帧均为 7,680,000 字节，独立 SHA256 与设备日志匹配。第 11 次提交在按键前的 event 61/tick 395 到达 CPU2 `0x3d2f4e`，kind 10/flags 1、descriptor SHA256 `2a6dc3e4438add897ad38625f34f6ee16f8b03058406591c75e31ba6fd2e2711`；显示槽仍为 `0x89411800`。两路 producer 分别为 DMA `0x09b7a0c0`/704 字节和 `0x09bf0440`/2624 字节。设备日志拒绝写 `0x09ea7200` 长 15,360 字节；QEMU 解码器在写入前对整目标做范围预检，失败计数变为 1，pending/ack 均为 0。该目标不在已验证显示槽内，不能据此开放写范围。帧导出证明 Guest RAM 内容，不证明物理 LCD 扫出。
- 046 使用默认 128 个总事件预算，event 83 时余下 45 个事件，低于按下所需的 48 个。仅记录 finally 释放边沿，探针退出 2，QEMU 回收码 0。event 63/tick 389 捕获与 045 相同 descriptor SHA 的第 11 次提交。设备日志同样记录两路 producer 摘要及 `0x09ea7200`/15,360 字节的整目标拒写、`failed=1`、pending=0、ack=0。
- 047 使用新实例及 512 个总事件上限。第 11 次提交在 event 63、按键前发生，descriptor 与 045/046 相同。event 83/tick 607 按下，event 91、93/tick 680 为 GPIO 低的 `scan_complete`；event 95/tick 692 首个 router raw `0x10`/logical 0 仍是 CPU2 非目标参数 `(0x0f03002d)`；event 97/tick 692 的 CPU2 才是精确 `(0x0f000002, 7)`，随后释放，按住 85 tick。event 99/tick 707 转到 route 32、selector `0x70db`、modal 0，但没有命中 `0x58b7d6`，fail-closed 后不进入额外 32 次扫描。释放样本 event 109/tick 766 与 115/tick 816 均 GPIO 高、raw/logical 0、handler `0x621e03`、clock_valid `0000`。数字探针和 QEMU 均退出 0，结果 `gpu_center_handler_not_observed`，不是按键流程验收成功。
- 64 tick 的 router raw/GPIO 关联窗口已有 045、047 的具体运行证据，但该修订尚未重跑离线回归；128 tick 有界策略在 047 获得一次无预算拒绝的按下/释放运行证据，仍不能替代边界回归。查明 scan tick 稀疏的运行调度/负载原因，不得放宽无界输入。日期/地区设置、拍摄 HUD、菜单往返、128 个不同 scan tick 和独立工作盘复现均未验收；G2 仍为 NOT_EVALUATED，`native_image_claim=false`。

### explore-048–049：第 11 批双路命令

- 补记 045：event 97 GPIO 已高，raw/logical 均为 `0x10`；event 107/tick 732 与 113/tick 771 均清零。第 1–5 帧在 `0x88cbe800`，第 6–10 帧在 `0x89411800`。
- 048 在第 2 批之后误将早期 kind 10 送入只接受 kind 8 的首批校验器，因 `unknown kind or G conversion window` 停止。探针退出 2，QEMU 回收码 0。修订后，后续采集仅接受第 11 批 CPU2、kind 10/flags 1 及与 045 相同的 descriptor SHA256；复核自然停点、每页映射、采样前后对象及 kind 10 的 producer 游标。
- 049 在私有挂载入口运行 `python3 -B tools/s1_explore/gpu_probe.py --case explore-049 --center --event-cap 512`。event 61 通过二次采集校验。首批含低 RAM 对照共取 79,040 字节，二次共取 3,328 字节，同一预算余 48,704 字节。`followup-11-0.bin` 704 字节，SHA256 `2cc251cf0ab367ffc2324f78040e409d3efe7a21315eacfd3cbd80e3d9a599ad`；`followup-11-1.bin` 2,624 字节，SHA256 `ed4e9ea7270e09b9516dd4d8ae9674149d6aa8a3f495d3386c1d67f6b539846f`。独立摘要与同次设备日志第 13905–13912 行匹配。探针和 QEMU 均退出 0，结果 `gpu_center_handler_not_observed`。
- 按模型的小端包长、寄存器字节掩码和 launch 位解码，两路各一次 launch，包结束偏移为 `0x284` 与 `0xa08`。几何起始依赖 `0xffff`，路径由 `0x28/0x29` 包组成；像素流偏移 `0x68` 设置 `p[0x1a3]=0x00300050`，`0x900` 设置 `p[0x1a4]=0x09ea7200`。模式 8、纯色 `0xffdcdcdc`，无纹理采样，`p[0xa6]=0x10001`。按模型 selector 0 得 80×48 RGBA、stride 320、DMA 半开区间 `[0x09ea7200,0x09eaae00)`。设备在此范围的整目标预检中拒绝写入；只证明原厂作业请求，未证明写回、后续采样或显示。

### explore-050–051：离屏帧缓冲采样与时区提示页电池图标

- 050 使用 GPU-010 冷启动；离屏 tile 写回 Guest PA `0x89ea7200` 后，设备、停止态 QMP `pmemsave` 与报告三方摘要一致，15,360 字节 SHA256 `a5b6bc9411122b5071cd7b627032986d8534798ecac996419a898764d9b2584e`。紧随的第 12 批访问被拒绝，因为 010 只准第 11 批的目标写入，不提供后续读取授权。
- 独立构建 GPU-012，仅扩展第 11 批发布后、已逐字节比对的 `[0x09ea7200,0x09eaae00)` 离屏缓冲只读许可，并统计实际 load 次数和字节数；非离屏目标写入许可不变。构建器锚点均要求唯一匹配。二进制 SHA256 `5e22b257ad15b4da29bae26cd83fe653dcb5c12ef4f2f0c0459fcd5808840cb3`。010 未改。
- 051 全新冷启动 `python3 -B tools/s1_explore/gpu_probe.py --case explore-051 --offscreen-followup --center --event-cap 512`。第 11 批相同的 tile 读取、QMP 和报告 SHA 再次吻合；第 12 批实际整纹理快照恰为 1 次、15,360 字节读取，随后同批在 guest 显示槽 `0x89411800` 发布并确认设备写后 SHA256 `203022131d21ce285031f0250c22a0f0fb635cc5156abe81be0b667ab7a90e10`。停止态 QMP 的整帧摘要与该值相等。与第 10 批帧比对恰有 992 个像素改变，位置 x=926..986、y=26..60；像素差异形状和离屏源图的图标一致，帧中可见相机“Please set the time zone”提示及电池图标。因此这是固件 GPU 后续纹理读取参与渲染并写回 Guest 帧缓冲的证据，不等同于 LCD 物理显示证据。
- 051 `vm/qemu-trace.log` 13573–13585 行显示第 12 批 IRQ 256 拉高，CPU2 写 `1020` 后 pending=2、ack=1，写 `1800` 时 IRQ 下降、pending=0、ack=3。写 `1214=01000000` 时 ack 仍为 3，读 `1200` 后 ack 才归零。第 13 批请求写 `DMA 0x09eaae00, 15360`，完全在已授权 tile 之外。012 拒绝该作业，QEMU 回收码 0。总体结果 `gpu_center_handler_not_observed`，日期时区状态未设置。
- GPU-012 在第 12 批读取设备保存的副本，未复核当时 Guest RAM。051 原始 tile 的 3,840 个像素经模型 `dmp_unpack_bitmap` 后与帧中偏移 (924,15) 的区域逐点相符。992 个非零像素从 `(220,220,220,A)` 变成 `(255,255,min(255,(A*255+110)//220),220)`，其中 310 个偏黄。模型将自产 RGBA 按零售位图的首字节 alpha 反预乘，能精确解释偏色。硬件真实格式和原厂预期颜色仍待验证。

### explore-052：第二张离屏表面请求

- 在 051 的命令上改用全新 `--case explore-052` 并加 `--capture-offscreen-next`。CPU2 在 event 65、67、69 通过第 11–13 批的 descriptor、双路 producer、逐页映射和停点前后对象校验。后两批额外读取 6,656 字节，共用预算余 42,048 字节。以下 `followup-{批次}-{路}.bin` 摘要与本次 `vm/qemu-trace.log` 14251–14254、14288–14292 行和 051 一致。
- 第 12 批几何路 `09b7a380` 448 字节 `63b710beeaa0717a5830dee6f717b3fd2c898c06dcd76747fb237bdc982afb46`，像素路 `09bf0e80` 2,752 字节 `d19201fd8359f524cda83fa183dfab416f37c4602ee440b63070a3d4192ff520`。各一次 launch，结束偏移 `184/a80`（十六进制）。模式 2，`p[152]=p[158]=00500030`，`p[155]=09ea7200`，`p[156]=001b0020`，`p[1a5]=1`。目标 `09411800`，1600×1200。
- 第 13 批几何路 `09b7a540` 832 字节 `c112b2e20ca6b2b0434a378f7ecb1f76e1d19f51da838e9e5c1c4c5193316a3e`，像素路 `09bf1940` 2,624 字节 `9bc68b156aa9070e67cbc008bf34c63a7d69e74f109c10b323ffcdcd5112b306`。各一次 launch，结束偏移 `2fc/a08`。模式 8，纯色 `ff010101`，`p[1a3]=00300050`，`p[1a4]=09eaae00`。第二个 80×48 目标区间 `[09eaae00,09eaea00)` 在整块写预检被拒，未发布。
- event 103 命中 CPU2 CENTER 分发，event 115/121 为 route 32、selector `70db`、modal 0、raw/logical 0、clock_valid `0000`。未记录提示页回调或地区新帧。探针与 QEMU 均退出 0，结果 `gpu_center_handler_not_observed`。G2 NOT_EVALUATED，`native_image_claim=false`。

### explore-053–058：双离屏表面、换帧穿插提交与第二表面写回

- 053 在同一自然运行中观测到 UI 换帧期间 CPU2 进入新的 `0x3d2f4e` 提交，调用者 SP、submit packet/descriptor 与 Thumb 调用链经原始寄存器核验。frame 12 相对 frame 10 改变 992 像素（x=926–986、y=26–60），离屏 batch 11/13 写回证据和 batch 12 的像素读回均保留。该轮尚未接受穿插提交，因未到达合格换帧返回而停止；探针退出 2、QEMU 回收 0。
- 054 捕获下一条 kind 1、flags 1 提交及两条 producer；descriptor SHA256 `283a7a6b0a86f4b425414145912f0140456c8f14ab7bf0974ae8494c42213000`，raw words `09b7a880,70,09bf2380,2b0,05c51bd0`，G 为 `1301000000e8cb0800e8cb8800007001`。producer SHA256 `32b4a0308ea8526a856f3a98edb15a92378fbcb215507faa58f562b330ad721a`。因该提交类型并非已验证的 kind 10，探针拒绝把它当作已有批次；未授予读取或写入。
- 055 进一步证明该 kind 1 请求以 DMA `09eaae00`、长度 15,360 请求第二纹理，但当时模型拒读，作业失败且未完成换帧。仅观测到明确读请求，不表示设备或原厂 GPU 故障。离线比较把 lane 1 中一个 word 的来源变化定位到 offset `0x98c`，据此单独构建 GPU-014。
- GPU-014 固定放行 batch 14 的两路 DMA 地址、长度与输入摘要；探针另行固定该批 descriptor 摘要。设备只准读取 batch 13 写出的 `[09eaae00,09eaea00)`；每次纹理读取要求 Guest RAM 与保存快照相符，发布显示帧前要求仅 1 次 15,360 字节读取、1 个作业及 3,840 像素写回。053–056 原始探针报告及 QEMU trace 保留在各自 case 目录。GPU-014 二进制 SHA256 `20993e7dd8c1843cad263ff0e2990e48bd124f1afc17248aba8fd1997b6e42a0`。
- 056 冷启动中 batch 12 和 14 分别从 Guest RAM 实读一次 15,360 字节，SHA256 为 `a5b6bc9411122b5071cd7b627032986d8534798ecac996419a898764d9b2584e` 和 `13a5c377e87ce1884b5c81ca1e24192f424bfdc9e2dc86dd54427acc81210eb4`。batch 14 写回 PA `89411800`，3,840 像素；新 guest frame SHA256 `ec4195c2f1eb1902f2be3f9b01bf29e1b079abbfd5d540ca7cb6eb1543623ead`，相对前一帧改变 1,873 像素，范围 x=924–989、y=23–62。逐点复算设备整数 alpha 合成公式，目标 80×48 区域 3,840 点全部匹配，包含两张纹理重叠的 310 点。设备记录 IRQ 拉高后被 CPU2 应答、清除至 pending=0/ack=3；UI 换帧返回 1。随后自然完成 batch 15–19。第二次换帧遇 batch 20 穿插提交时停下；无 CENTER handler、地区设置或 HUD 验收。
- 057/058 使用全新 case 验证同一边界。两者都在 UI 换帧中通过 CPU2/SP/caller 校验，并捕获 sequence 20。058 的 descriptor SHA256 为 `3a6b71d3fc963add1f5ba98d8613f6adc6a88c1cb4894bd6effb978d8dd8dc5b`，两路地址/长度分别 `09bbc580/704` 和 `09bf7bc0/3200`，producer SHA256 `7e662981965a5b08ddf80022e181ac9adc3b293c5797de541635b50272a1bffc`。batch 20 在显示槽 `08cbe800` 请求读取两张纹理 `09ea7200`、`09eaae00`，均被 GPU-014 按其未授权批次拒绝；探针超时并有界退出 2，QEMU 回收 0。该批不能沿用 batch 14 的权限；尚需独立核验 batch 20 的完整输入、输出和帧后再决定是否做专用变体。057 同样停在未授权纹理读请求并以 QEMU 回收码 -9 结束，不能作为自然返回证据。
- 053–058 没有命中经 BL/BX 与 callback 指针确认的 CENTER 提示页 handler。日期/地区写入和保存、拍摄 HUD、菜单返回、128 个不同 scan tick、独立盘复现均未验收；G2 保持 NOT_EVALUATED，`native_image_claim=false`。
- 提交前只读复核：GPU-014 的生成适配器/decoder 和二进制摘要与其收据一致。复核后将生成器中双 tile 与普通 bitmap、显示槽及 producer 区域的不重叠预检限定到已 pin 批次，避免对未知批次引入提前拒绝；两张固定 tile 自身的不重叠约束仍保留。此生成器调整尚未重新构建，013/014 收据均只能证明各自历史产物，不能证明当前生成器已经实跑。GPU-014 的单次读取与像素数限制在 publish 前检查，不是 load 前次数门槛，失败不会发布完成 IRQ。

### explore-061：batch20 首张纹理采样后失败

- 从冻结 GPU-014 派生的 GPU-015 二进制 SHA256 为 `be8bac09f858dc58f99b6aa062090f2dd677924e924a1cba80b9b24124db7c61`。私有隔离入口确认新 case 不存在且 VM 锁空闲后，运行 `explore-061`。batch 11–14 的历史纹理与发布结果重现；batch 20 的 descriptor、两路 producer 和输入摘要均匹配固定值，设备 `before-spans` 记录 96 行 span、30336 字节摘要 `d852f47d3d9c8087684bfa551d5bd625acbfbe5a2382e0c0df30a53ca6428567`。
- 首张纹理 `09ea7200` 已从 PA `89ea7200` 读回15360字节并通过历史 SHA256 `a5b6bc9411122b5071cd7b627032986d8534798ecac996419a898764d9b2584e` 验证。首个 lane-0 几何 launch（offset `0x17c`）与 lane-1 pixel launch（offset `0xa78`）配对后，`gpu_pixel` 的失败实参尚未打印，不能把首跨度地址/长度称作实测。
- 独立只读复核及原栅格审阅者纠错：两个几何 launch 最终矩阵均为 identity + `(924.4453125,1137.484375)`；较早的缩放/平移被后续 masked register 写覆盖，不累乘。两条路径都是80×48矩形；pixel bank 两次 `p[0x115]=0x01000000`，bit0=0，因此现解码器禁用 clip，不能用 c0/c1 寄存器裁成78像素。正确静态推导均为 x924..1003/y1137..1184，每行320字节，首行 DMA `08d20470`；两作业共7680次像素写，唯一覆盖3840像素（15360字节），第二张完全覆盖第一张。撤回此前“两区域/7584px”和“仅tile/span序位反转”的错误结论。GPU-015 的首张 tile 授权区域不符，第二张 tile 的行数前置条件随后也失败；此定位基于源码/原始命令，不是 callback 实参直接观测。后继变体应使用精确重叠区域、每tile各48行/一次读取，并按48个唯一span读回；不改 Guest 输入。
- 随后设备 trace 记录 `W 10e0/4=00000001 ok=0`、`failed=2`；没有第二张纹理 RAM 采样、span 发布摘要或 batch20 `published` 记录。探针在 event 93 以 `T02thread:04;` 有界停止，报告 outcome=`stopped_on_bound_or_unknown`，owned QEMU 回收码 `-9`。该 case 已消耗，不重跑，也不作为双纹理成功证据。加入 callback 参数诊断的首次 GPU-016 隔离构建因生成 C 字符串的换行转义错误失败，尚未生成二进制或运行新 case；已修正生成器，不影响 GPU-015 或其证据。
- G2 仍为 `NOT_EVALUATED`，`native_image_claim=false`。地区/日期设置、HUD、菜单返回、128 个不同 scan tick 和独立工作盘复现均未验收。

### GPU-016 构建与 explore-062 前置观察中止

- 首次编译失败的 `gpu-016-sources` 已核对四文件摘要后保留式重命名为 `gpu-016-compile-failed-sources`，未编辑失败产物。修正生成器后通过私有隔离入口以普通用户独立构建 GPU-016，`BUILD_EXIT=0`；二进制 SHA256 `28a7e34865de2a4fabfd1906c003dd8e3b1f3f05b9eb55a7f2994fab741b2869`，`build.json` 的二进制和全部源文件摘要均复核匹配。未改冻结 GPU-014、Guest 输入、PC 或返回状态。
- GPU-016 对两张纹理分别限制一次15360字节读取和48个精确320字节行，二者均为 x924..1003/y1137..1184；第二张读取前须满足第一张48行。publish 要求2作业、7680次像素写与各48行，只向 Guest RAM 写回48个唯一span并读回比较（15360字节）；探针把唯一span摘要和完整7680000字节帧摘要分开记录。此处是已构建实现约束，不是实跑成功证据。
- `explore-062` 使用独立且初始摘要一致的工作盘。首事件 `T05thread:03;` 对应 CPU2、PC `0x130004`，16字节代码匹配固定程序且 ARM 状态/停点身份验证通过；通用观察器随后按原有“首入口必须CPU0”保护拒绝，未读取完整 loaded program、未到达 GPU 阶段。报告 outcome=`stopped_on_bound_or_unknown`、错误 `natural loaded-program checkpoint is not CPU0`，探针退出2，owned QEMU 回收码-9；PID204868已不存在且共享VM锁空闲。原始报告 SHA256 `650b577f3825e8b4308389f8d88838789355c200529ecf7189d25d4ac08fabc9`。不把此case作为GPU-016成功或失败的证据，不复用此case。
- 相邻056/058/060/061首停点均为CPU0。本轮保持CPU0保护不变，以全新 `explore-063`、同一二进制和同一探针继续观察；尚无新GPU写回结论。没有新增或运行测试、回归或门禁。

### explore-063：batch20 双 tile 写回并进入地区提示路由

- `explore-063` 通过首停 CPU0 检查，完整 loaded program 在 `0x130000` 读取 `14811136` 字节，SHA256 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`，与 pin 一致。此项补齐062缺少的全程序身份验证。
- batch20 两张纹理各从 Guest PA 读15360字节，rgba和SHA256分别匹配固定 tile0 `a5b6bc...b2584e`、tile1 `13a5c3...12eb4`。在发布前先保存唯一区域48行15360字节，摘要 `0299f757...f24537`；两个80×48作业共7680像素写，按序混合写同一目标。设备发布读回48个唯一span得到 `074cb319...e57b3fa8`，与 event93导出的 Guest 完整1600×1200 RGBA帧中同一48行15360字节重算一致。完整帧7680000字节SHA256 `031e52dbc6ebeb4fb2e21b02c483f55988defc604f6da96e3d900b92364e7073`，独立PNG SHA256 `b86a6ae8e3ca2c22a7c65facc8dc1302bf385fffad4c016befaf30e6849abc04`。此证据支持两 tile RAM读、原厂目标RAM范围内真实 Guest 像素写回与独立读回，不宣称native image/UI验收。
- trace 15727–15734 记录发布前span摘要、输入摘要、两次纹理RAM摘要及 `published batch=20 pa=88cbe800 jobs=2 writes=7680 after=...`，随后GPU IRQ256拉高/拉低；原厂从0x38f5e2 swap调用进入event89并于event93以r0=1返回。frame上可见原厂“Please set the time zone / Set”。因此批次成功及一次原厂换帧返回成立；case稍后因后续批次未授权读取在event149观测结束，owned QEMU回收码-9不是batch20失败。
- 离线逐像素汇总event89前一帧batch19与event93帧batch20：两帧均7680000字节，2555个像素值实际变化，全部位于授权80×48区域内，区域外变化0。该区域前后摘要分别与设备before/after一致；3840是唯一覆盖像素数、7680是两作业写次数，均不等同于2555个实际改变值的像素数。
- 在LCD4、prompt route1/handler `0x58b7d7`、selector `0x1001`、modal `0x23f`、GPIO释放和连续安静扫描门槛后，CENTER真实按下/释放被分发。CPU2路径event129在 `0x49beec` 被捕获，状态已切换到route32/handler `0x621e03`、selector `0x70db`、modal0；随后event131再命中原厂GPU submit。探针预期的专用landing `0x58b7d7`未观测到，故outcome为`gpu_center_handler_not_observed`。只能报告输入后的原厂状态已切换到route32及继续发生GPU提交，不能报告日期/地区选定、写入或保存。
- `center_readiness`中 scan tick记录为515、532、557、578（后续多处重复值），目前未满足128个不同scan tick。日期保存、菜单返回、拍摄HUD、独立盘复现均未验收。`native_image_claim=false`、`G2=NOT_EVALUATED`。完整报告SHA256 `cff59af7c209eb4fd3a973cb39bd732b198043f3d5cfa5b96f04a15c50b8c79f`；完整设备trace SHA256 `ab615cdf7363076126fb022b493320c82c424039f3e929732e8bd80967f4dd5a`。

### CENTER modal 路径观察器修正

- 只读核对固定 `03_program.bin`（基址 `0x130000`）及独立静态审阅：原 `0x49beaa` 查询 modal，非零时 `0x49beb6 BL 0x5564be`；返回点 `0x49beba` 的非零判断可直接跳 `0x49beec`。只有 modal 为零或该分发器返回零，才可能继续 `0x49bee8 → 0x49b878 → 0x49b8d2 BX r3` 页面路径。故063的 event128实际单步 `0x49be76 → 0x49be7a`、event129继续到 `0x49beec`，不支持“该次单步漏过49bee8 BL”的解释；modal 快返仍须新动态记录确认。
- 新增显式 `--center-modal`（同时要求 `--center --offscreen-batch20`），在原页面停点之外观察 query返回 `49beae`、call `49beb6`、entry `5564be`、return `49beba` 和 join `49beec`；逐点记录同CPU、Thumb及 dispatcher 24字节栈帧，调用入口核对原参数及 Thumb LR=`49bebb`。返回时不固定 caller-saved 寄存器或LR；返回零仍跟踪原页面分支，只有完整非零返回与join才记录 modal dispatcher reported handled。此记录不证明内部最终leaf handler、地区/日期选择、持久化、HUD或G2。
- 现在保留并先派发 scan observer 每次 step 的实际返回落点，覆盖 BL单步到callee入口以及条件分支单步到join，避免等下次 continue 才推断。保留原CPU0启动保护、设备二进制及所有读回授权；batch21及以后只记录既有submit元数据和设备成功/拒绝trace，不扩大被拒的DMA/PA范围。没有新增或运行测试、回归或门禁；独立静态审阅及AST语法解析不等于运行成功。

### explore-064：CENTER 通用 modal 分发器返回 handled

- 全新 `explore-064` 沿用固定 GPU-016 和 `03_program.bin`（`0x130000`，14811136字节，SHA256 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`，pin匹配）。按压前 batch20发布：两张纹理各读取15360字节，SHA256 `a5b6bc9411122b5071cd7b627032986d8534798ecac996419a898764d9b2584e`、`13a5c377e87ce1884b5c81ca1e24192f424bfdc9e2dc86dd54427acc81210eb4`；followup合计2次/30720字节，发布2作业、7680次像素写，设备读回区域摘要 `074cb3192f1054437f3a0dfa3f2fd2653bda16ba3ea52ee4fc1e19e4e57b3fa8`。完整帧摘要 `031e52dbc6ebeb4fb2e21b02c483f55988defc604f6da96e3d900b92364e7073` 与唯一授权span摘要是不同范围，不能互换解释。
- CENTER边沿记录event117按下、event131释放，按压观察tick623→673共50 tick；623→798的175 tick还包含释放确认，不能当作按住时长。modal query event133在CPU2、`0x49beae`返回selector `0x23f`；调用event135到`0x49beb6`，原参数`r0/r1/r2=(0x0f000002,7,0)`；event136进入`0x5564be`，Thumb返回LR=`0x49bebb`；event138返回`0x49beba`且`r0=1`；event139抵达`0x49beec`。各停点CPU2、同一dispatcher SP、Thumb状态及调用边界原参数均经交叉核对；step落点记录也捕获136到callee入口和139到join。返回与join时route32、selector `0x70db`、modal0，后续释放样本event153/tick755和event159/tick798均为GPIO16/raw0/logical0。独立离线复核未发现动态链不一致。
- 证据仅表明原厂通用modal分发器对本次输入返回handled并到达join；未捕获内部最终leaf handler，不能据此宣称选择或保存了地区/日期，也不能宣称菜单返回、拍摄HUD或G2成功。event141的后续submit在trace中伴随28次既有授权范围外DMA读取被拒、`ok=0`、`failed=28`；本窗口在event131之后未观察到成功swap/publish。event159之后仅有32条不同scan tick（815–1395），未达到128个不同tick；整段UI扫描也仅61个不同scan tick。日期保存、HUD、菜单返回、128 tick稳定性和独立盘验收仍未完成。结果`outcome=gpu_center_released`、`native_image_claim=false`、`G2=NOT_EVALUATED`；探针打印`PROBE_EXIT=0`，owned QEMU回收码`-9`只记录清理结果，不代表Guest启动或固件成功/崩溃。收尾核对owned PID206179已不存在、共享VM锁空闲。
- 原始报告SHA256 `f565efb4325f9ea461d43354fcda5c689694394ced4b69adf8d0fbc9eff3357c`；设备trace SHA256 `1f0bb83a9130c9eefa0ed45c7480c5ed77a653171b3c7c0f86a175bfe1a0a080`。本次独立复核只读已有报告和trace并离线计算摘要，没有Guest读、改文件、启动VM或运行测试/门禁。

### modal 0x23f / key7 叶调用静态定位与观察准备

- 继续核对固定程序（基址`0x130000`、14811136字节、SHA256 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`）：`0x5564be`对事件`0x0f000002`在`0x5564da`调用`0x555bac(key)`；后者在`0x555bb4`调用`0x54f850`重新查询modal，保存key到r5、modal到r6。selector `0x23f`到`0x555e8e TBB [pc,r0]`时，索引为`0x23f-0x1d9-3=0x63`；表基址`0x555e92`、对应byte `0x6d`，因此静态目标为`0x555e92+2*0x6d=0x555f6c`。`0x555f6c mov r0,r5`、`0x555f6e BL 0x556806`将key传给具体叶函数；不是沿页面route callback的BX路径。
- 该叶函数的key7静态分支依次到`0x556828 BL 0x4bd72c`（r0=4）、`0x55682e BL 0x621818`（r0=2）。后者包含`0x62181e BL 0x49bd26`（r0=0x20），与064观察到route32的变化相符，但不能由此反推064已经捕获这些内部调用。`0x621818`恢复本栈后尾调用`0x58421c`，故观察点`0x556832`是整个调用/尾调用链返回，不固定其caller-saved返回值。叶函数最终`0x55689e movs r0,1`、`0x5568a0 pop {r4,r5,r6,pc}`回`0x555f72`；这些只是固定bin的静态可达路径，不是新执行证据。
- 新增显式`--center-modal-leaf`，要求已有`--center-modal`（及其`--center --offscreen-batch20`依赖）。仅在已匹配CENTER的dispatcher活动窗口观察有序六点：call `555f6e`、entry `556806`、call `556828`、call `55682e`、return `556832`、return `555f72`。以`5564be`入口SP为参照，前两点/末点SP−40（push16+24），三个body点SP−56（再push16）；核对同CPU、Thumb SVC、key7/selector0x23f、leaf入口LR=`555f73`、调用参数4/2、末点r0=1及r4–r11保留。任何缺失、乱序或身份不符均保留部分观察后停止；完整叶返回仍须后续通用modal返回和join，不能替代地区选择/日期保存、HUD或G2证明。
- 六点继续使用既有stop代码16字节pin验证和`ui_state()`的原地址/宽度，不增加纹理/帧或batch21读取权限；未修改GPU-016或冻结GPU-014、Guest输入、PC/返回值、按住128 tick/256事件限制、整体最多512事件/600秒保护。两个独立只读静态审阅未发现阻断，限定补丁`diff --check`及Python AST解析通过；没有运行测试、回归或门禁，没有新Guest读取或新case执行。`sudo -n true`提示需要密码，尚未取得本轮私有挂载授权；未创建065或改用普通宿主入口。G2继续`NOT_EVALUATED`，长期目标未完成。
- 延长扫描只作为后续诊断设计保留，未实现或执行：064的post-CENTER窗口确为32个distinct scan tick，不是Guest停止扫描；若未来在HUD/菜单返回后采集128个不同scan tick，必须使用独立有界窗口且覆盖嵌套graphics run/step，不能只把`range(32)`改为128，不能计入重复tick或将地区路由的扫描冒充M7稳定验收。

### 064后续只读审阅：route32状态及batch21新纹理范围

- route32 handler固定bin/独立反汇编的入口指针为Thumb `0x621e03`，实际指令地址为`0x621e02`。该处理器保存事件/键/上下文到r6/r4/r5，并按事件值进入子状态路径；CENTER `r0=0x0f000002`静态进入`0x4bb3a0`子状态分派。只有相应子状态才会走如`0x621f00`、`0x621cc0`、`0x6222e6`或`0x622194`等路径；这些是静态候选，064没有捕获route32键事件到该handler的动态调用链。后续若启动新观察，应只在自然到达时核对入口CPU/Thumb/SP/r0-r2，优先记录入口`0x621e02`，再按实际事件和入口状态决定是否追`0x621e34`调用返回或对应子状态入口；不注入事件或改寄存器。
- 064按键掩码须按event/tick而不是JSON字段顺序解释：`ui_state()`从`0x2918044`取五字表第二word。`after_center`虽排在报告末尾，却是较早的event159/tick798、`key_mask=0`；scan177/tick936仍为0，随后route32/selector`0x70db`/modal0的scan从event179到223、tick953到1395记录`key_mask=0x100`。首次采样到置位的区间为`(tick936,tick953]`，最后实际scan223仍置位，不能由较早快照推断后来清除。固定bin有静态候选完成路径`0x64631a→0x64635e BIC #0x100 / 0x646362 store`；较早独立case曾动态观察此完成分支和mask归零，另一个更早case观察到写入`0x100`。历史运行互不拼接，未证明064到达清除函数，也未证明mask导致GPU拒绝或route32不可按。原始时间轴见[scan177/179](../_scratch/s1-explore/explore-064/native-observation.json#L33254-L33304)、[scan223](../_scratch/s1-explore/explore-064/native-observation.json#L33967-L33986)及[较早after_center](../_scratch/s1-explore/explore-064/native-observation.json#L40310-L40327)。
- 064 event141 / sequence21的原始descriptor为command kind10、flags1，两lane candidate长度9600/15680字节，device trace对应`0x09bbc840`和`0x09bf8840`。GPU执行在采样纹理前检查texture backing-store完整范围：28次纹理DMA读范围请求均在授权检查处拒绝，未实际读取相应纹理字节，`failed=28 skipped=0`；首地址`0x09eaea00`，单项通常45056字节、一项22528字节，前27项首尾相接，末项重复首项。按去重统计为27个请求，去重请求字节数合计1,193,984，全部请求字节数合计1,239,040，覆盖`[0x09eaea00,0x09fd2200)`；这些是被拒的范围请求，并非成功读取的payload，也不是旧GPU-016的两张15,360字节tile读回范围。拒绝源自新backing-store地址/范围不在现有精确allowlist中，证据不支持unsupported command或逐像素采样坐标越界归因；[冻结GPU-016解码器](../_scratch/s1-explore/device-build-001/gpu-016-sources/mc892_osd_gpu.c#L805-L821)在采样前进行读范围授权检查，失败即返回；实际纹理读取在837，采样循环在856之后。它不能证明应用纹理布局或内容正确，当前其他贡献者修改中的tools源码也不能替代冻结构建源码作为归因依据。依据为[原始trace](../_scratch/s1-explore/explore-064/vm/qemu-trace.log#L17699-L17735)、[精确范围门槛](../_scratch/s1-explore/device-build-001/gpu-016-sources/s1_gpu.c#L310-L348)；离线重新计算两份冻结源码SHA256与[构建清单](../_scratch/s1-explore/device-build-001/gpu-016/build.json#L1297-L1303)完全一致。
- 保存的064报告/stream没有capture sequence21对应的两lane完整payload；只保存了早先producer窗口及sequence20等既有限定capture。故现有材料不能把这28个读请求逐项映射回纹理数据/应用语义。当前不扩allowlist、不读取拒绝范围、不借已有全局stream预算视为新授权；如要做该映射，需先为sequence21自然停点的精确producer payload采集范围/额度单独确认授权，再实现有界capture。保留失败作为真实证据。
- 下一全新case仍待私有隔离sudo授权；授权终端尚停在密码提示，本轮没有启动065。`explore-064`最后实存的Guest图仍为“Please set the time zone”，`clock_valid=0000`，没有地区地图/日期保存/HUD/菜单返回/独立盘证据；128不同tick也未达成。该段为冻结报告、trace、源码和固定bin的只读分析，没有Guest/device新读取、测试/回归/门禁或VM运行；G2保持`NOT_EVALUATED`。

### GPU-017：复用host命令流快照的有界诊断构建

- 新增[独立构建器](../tools/s1_explore/build_gpu017.py)和[诊断变换](../tools/s1_explore/batch21_trace_transform.py)。直接以冻结GPU-016收据及全部收据源SHA256为输入，在全新的`gpu-017`/`gpu-017-sources`构建；不修改GPU-016、公共构建树中的源码或其他贡献者的tools源码。GPU-016收据SHA256为`3dfb144792aeea918243bc973f620b44278a28b7f7701cf9c43171a2673c3f51`，其binary SHA256为`28a7e34865de2a4fabfd1906c003dd8e3b1f3f05b9eb55a7f2994fab741b2869`；新[GPU-017构建收据](../_scratch/s1-explore/device-build-001/gpu-017/build.json)对应binary SHA256为`e680f3797b39376f9433137c879762bfee8c8dae4f318c5f2f3ce9f3136f9702`。
- 诊断仅在实际raster执行、CPU2、下一pair序号21及两lane地址/字节数匹配时，对`dmp_submit`已经读入host的两份快照计算SHA256；只有与064原input SHA完全一致才输出job字段。每pair最多1条identity记录和64条job记录，dry-run不输出。每个job在原`dmp_draw`返回后记录pair/job编号、原结果以及已解码bank中的`p152/p155/p156/p158/p184/p1a3/p1a4/g085/p1a6`，其中`written`位表示累计bank状态，可能继承前job，不能当作该job重新写入的标志。结果0/1/2分别是DRAWN/UNSUPPORTED/FAILED；原stats分派保持。构建收据`diagnostics.fields`列的是payload字段，pair/job编号在日志行中另外提供。
- 这些记录没有调用Guest/device读回调，不导出完整payload，也不改变纹理allowlist、范围检查、draw返回值或Guest写回政策。job行在`dmp_draw`返回后输出，能和其间紧邻的逐job拒绝范围trace按顺序对应；提交级最终fault/reject摘要本身仍不含job编号。只有真实raster阶段开始后才产生identity/job记录，因此在解码、干跑或更早的提交检查阶段失败时不会有该诊断。上一节关于额外producer payload导出的范围/额度说明仍适用于新增payload采集，不适用于这里复用已有host快照的有限字段记录。字段值本身不证明纹理被读出、像素发布或地区/日期设置成功。
- 两个新Python脚本AST解析通过；独立编译链接退出0，收据所列新输入、冻结输入及binary SHA256复核一致；静态审阅确认TU include可见性、host快照复用、pair/job门限和原stats分派。尚无GPU-017动态命中，没有启动065或改变G2状态；本节点只交付后续自然执行时的诊断能力。

### GPU-017新case观察入口准备

- 为现有有界观察器增加显式`--offscreen-batch21-diagnostics`模式，继续使用既有batch20的安全观察/读回计划，但将QEMU固定到GPU-017；启动前同时核对binary SHA256`e680f3797b39376f9433137c879762bfee8c8dae4f318c5f2f3ce9f3136f9702`、变体名及收据SHA256`9d42059961d86abb7509b28584715c84e896db0968c1f0941fd6b7dd681d3ea6`，并把收据纳入probe输入pin。可与`--center --center-modal --center-modal-leaf`组合，三项仍沿用原有停点/输入状态机，不自动伪造按键或菜单操作。
- 现存运行证据仍止于explore-064；没有explore-065。该入口只为用户授权后显式指定全新case作准备，本轮未调用probe、未创建case或启动VM、未增加任何Guest/device读回范围。未运行测试/回归/门禁；G2仍为`NOT_EVALUATED`。

### 新case启动前离线预检

- 本轮HEAD为`e51d804008f7db3b7c9e7a9534508a9072fa5418`。按工作区说明执行只读`tools/s1_baseline/check_workspace.py`，结果`v20 OK`：923个启动输入、514个冻结源、45个恢复包外置文件，930个不同本地文件，`s1-rtos`机型可用；预期在私有挂载外执行，报告`isolated=False`。
- 只读检查显示共享VM锁可获取、无QEMU进程、`explore-065`不存在；未改写任何现存case。由于私有隔离sudo会话仍等待交互授权，本轮没有启动run-in-ext4、probe或新case，也未运行回归/测试/门禁。授权后仍须以当时HEAD、进程、锁及全新case目录重新做启动前核对。

### pair21纹理拒绝请求的离线约束

- 仅从`explore-064/vm/qemu-trace.log`的28条`denied R`行和GPU-017既有解码器核对：27个不同请求起点中，26个请求长度为45,056字节（RGBA像素数面积约束为11,264），1个为22,528字节（5,632）；另一个45,056字节请求重复首地址。全部读请求被range allowlist拒绝，不能推断纹理字节、解码结果或像素效果。
- 对应当前支持的bitmap路径，读取字节数为`image.width * 4 * image.height`；精确宽、高、采样宽高及像素编码须看`p152/p155/p156/p158`等bank字段。GPU-017仅在身份摘要匹配的pair21记录每job这些host bank字段和结果，未来记录可区分28个失败job与多个纹理布局；本次旧case没有这些GPU-017动态记录，因此没有唯一尺寸/格式结论，也没有扩张授权范围。

### GPU-017 pair21 trace只读解析器

- 新增`tools/s1_explore/parse_gpu017_trace.py`，按GPU-017 trace中的pair身份、job、bank和fault行输出JSON；仅把身份匹配后、各job记录前出现的拒绝读请求关联到该job。报告bank字段、bitmap路径条件下的尺寸字节数推算、结果码、逐job拒绝请求，以及拒绝总数、长度分布、重复DMA起点和地址包络。
- 解析器明确标注被拒绝请求读取字节数为0；地址包络不代表其中每个字节都被请求。无identity时返回`NOT_OBSERVED`，identity不符和无job分别标识。静态调用链确认匹配identity只在raster pass输出，且它之前的paired dry-run已成功；因此identity后无job属于缺失或异常的raster-pass证据，但无法只凭缺行断言是trace截断。成功路径不发出failure-triggered fault摘要，缺fault行也不是截断证据。解析器明确标注无法由现有标记证明trace完整性，fault摘要不伪造job号。尺寸字节数只是既有bitmap路径条件推算，不是格式或像素内容证据。
- 对既存`explore-064/vm/qemu-trace.log`只读运行，输出`NOT_OBSERVED`、无GPU-017 job和无GPU-017 fault摘要，符合该case使用GPU-016且缺少诊断行的事实；另将28条`denied R`作为未关联到GPU-017 pair21的独立统计，显示27组不同DMA/长度、重复起点`0x09eaea00`、请求字节合计1,239,040、地址包络`[0x09eaea00,0x09fd2200)`。该复核交叉确认此前静态日志统计，不把历史拒绝读记作GPU-017动态命中或已读取payload。未启动VM、未运行测试/回归/门禁，未读Guest/device数据；G2与M1–M7状态不变。
- 后续解析器审阅补充：`fault reject/failed/skipped`取自设备累计DMP统计且由doorbell写失败触发，没有job号；输出保留该事实、提供诊断job结果数与累计计数的下界校验，并标记job序号、64条上限和格式错误行。它不把累计计数冒充pair21专属计数，也不按时间位置给fault虚构job归属。

### GPU-017启动前只读复核

- 当前`main` HEAD为`990663a`。按`--offscreen-batch21-diagnostics --center --center-modal --center-modal-leaf --event-cap 512 --total-seconds 600 --check-inputs`执行只读输入核验，12项SHA256均与pin一致；`--check-inputs`不会创建case、持有VM锁或启动QEMU。此前遗漏CENTER/modal会令观察窗口在首个换帧与扫描后结束；本参数组合沿用064已验证的原厂按键和modal停点状态机，并开启GPU-017诊断。
- 再对`explore-064/vm/qemu-trace.log`运行GPU-017解析器，仍为`NOT_OBSERVED`、零pair21 job。28条拒绝读请求合计1,239,040字节请求，均未读取payload，且与GPU-017 pair21无关；不得把它们解释为纹理数据或GPU-017动态结果。
- 当前没有`explore-065`。交互终端`pty-2`仍停在Ubuntu sudo密码提示；启动器要求通过`run-in-ext4.sh`创建私有挂载命名空间，普通shell不满足观察器的强制检查。需用户在该终端完成密码输入后，才可重新检查VM/Git锁、QEMU进程和全新case路径，再启动065。此轮未运行VM或新增Guest/device读取，M1–M7仍未完成，G2为`NOT_EVALUATED`。

### explore-064 batch20 帧差异复核

- 只读比较已保存的同一Guest显示缓冲区帧：batch19→20（`88cbe800`）有2,555个变化像素，包围框为`[924,23,990,63)`；这些变化均落在batch20设备读回所覆盖区域的显示方向投影内。另batch10→12（`89411800`）记录992个变化像素，batch12→14记录1,873个，作为同一电量图标动态更新的对照。
- batch20设备目标的48个授权行跨度合计15,360字节，Guest帧对应跨度摘要与GPU读回摘要`074cb3192f1054437f3a0dfa3f2fd2653bda16ba3ea52ee4fc1e19e4e57b3fa8`相等；同批GPU日志记录2个作业、7,680次像素写。该证据支持本地目标区域确有GPU结果进入Guest可见缓冲区，不外推至全部画面、通用纹理读取、时区选择或原厂应答。帧仍显示“Please set the time zone”，`clock_valid=0000`，M1–M7未验收，G2为`NOT_EVALUATED`。
- 该执行前节点仅对既有064报告、trace和帧文件做离线只读复核；当时GPU-017新case尚待私有sudo授权，认证后安排重新核对并发状态。后续实际执行结果见本节。

### explore-065：GPU-017 batch21 原生动态诊断

- 用户完成私有隔离 sudo 授权后，重新核验 `main` HEAD=`1740c02`、工作区状态、VM/Git 非阻塞锁、无 QEMU 进程且 `explore-065` 不存在；随后通过 `run-in-ext4.sh` 启动既有授权命令 `gpu_probe.py --case explore-065 --offscreen-batch21-diagnostics --center --center-modal --center-modal-leaf --event-cap 512 --total-seconds 600`。进程退出0，结果 `gpu_center_released`，完整原始记录及 trace 保存在新 case。没有扩大 Guest/device 读取范围或写 Guest 状态。
- GPU-017 pair21 身份在trace第17888行命中，两条输入DMA、长度和SHA256均与固定pin一致。后续31条job记录含3条`drawn`及28条`failed`。失败job的`p152`为27个`32×352`和job18一个`16×352`，格式均为`0x001b0020`；对应`p158`采样尺寸为27个`22×346`和一个`16×346`。28条纹理backing范围请求均在读取payload前被拒，27个唯一范围、总请求字节1,239,040，长度为27×45,056和1×22,528，job31重复job4的首地址`0x09eaea00`。这不是纹理内容或成功读取证据。pair随后在`10e0`完成写入返回`ok=0`，`fault reject=0 failed=28 skipped=0`；batch21未发布，不能把三个成功绘制的job解释为整批成功。trace来源：`explore-065/vm/qemu-trace.log` 17882–17949行。
- CENTER/modal路径记录原厂dispatcher将modal `575`报告为handled（event125调用、126进入、139返回、140 join），明确没有setup-save含义。释放后route32/modal0样本tick788–832；`clock_valid`在记录中仍为`0000`，未完成地区/时间设置、日期保存或拍摄HUD。Guest完整帧文件均为7,680,000字节；此case没有batch21发布后的帧证据。与064 batch20已证实的帧复算相同，不能拿它代替batch21输出验证。
- 本轮另以GPU-017冻结源码和064中已核验的batch20输入、图块及batch19帧完成独立离线回放：所得7.68MB帧SHA256为`031e52dbc6ebeb4fb2e21b02c483f55988defc604f6da96e3d900b92364e7073`，与064 Guest batch20完整帧逐字节一致。该验证只说明064 batch20冻结路径的复现，不改变065的纹理拒绝结论。
- 本节点确认了pair21真实到达并定位新纹理范围拒绝，但M1–M7未验收，G2仍为`NOT_EVALUATED`；地区日期、实际拍摄HUD、菜单返回、独立盘复现和128个不同tick仍待证。

### 065失败路径与GPU读取边界的离线对照

- 将GPU-017冻结的`s1_gpu.c`范围门与065 trace逐job对照：`gpu_texture()`只允许`n=3584`且位于相对live G的三个相邻小范围（`texture_dma=low+0x11e6000`）；其间紧邻的tile区另有GPU-015至017固定tile门。065的28个失败job请求从`0x09eaea00`开始，恰为tile1 `0x09eaae00`加`TILE_BYTES=15360`的独占末端，并非已允许的小纹理或tile范围；请求长45,056字节（`p152=32×352×4`）或22,528字节（`p152=16×352×4`）。27个32×352图像的`p158`采样窗实际为22×346；job18的采样窗为16×346。由此证据支持“新bitmap读取布局不在当前allowlist内，按设计拒绝”，不支持“Guest没有纹理数据”或“放开读取后即可成功”。
- 全部请求在live G区间`[0x08cbe800,0x0a3be800)`内，最高请求末端为`0x09fd2200`；但落在总RAM窗口内不等于有权读取，也不能替代逐对象证明、排除重叠检查或内容验证。当前范围拒绝确实阻断job4–31，batch21仍未发布。未尝试读取这些范围、修改allowlist或重跑case。
- 后续若继续验证GPU像素写回，须先为独立新构建/新case取得明确授权，仅对匹配pair21身份后实际发出的、逐条地址与长度固定的范围作最小读取，并继续排除与显示面、命令流和既有tile重叠；先静态审查/离线测试安全门，再执行。无需也不应把G2或M1–M7状态前推。当前目标下一块仍包括真正HUD/日期/菜单路径和128个不同tick验收。
- 新增`tools/s1_explore/audit_gpu017_pair21.py`，以GPU-017冻结收据、源码和宿主binary SHA256固定输入，仅解析既有065 trace。离线运行通过：身份和31条job顺序有效；28个失败各关联一条符合`p152/p155`长度的拒绝请求；27个唯一范围连续覆盖`[0x09eaea00,0x09fd2200)`，job31重复job4；范围均在live G内，但不与三个3584-byte小纹理范围或两块15360-byte tile相交，所有拒绝payload读取字节数为0。该审查不证明内容、绘制成功或超出保存trace的设备行为，也没有启动QEMU或读取新Guest/device数据。
- 继续离线检查065的CENTER输入内部路径：route 1、scene `01100000000200003f020000`、modal 575、selector `0x1001`期间保持raw/logical为0；event119记录raw `0x10`输入，event121为原key分发参数`r0=0x0f000002,r1=7`。modal查询event123返回575，原dispatcher event125/126进入；`modal_leaf`捕获key 7并带入`r1=473`（event128/129），随后event131调用`0x4bd72c`，event133调用`0x621818`并清除scene尾部字段，event135从该调用返回时route已变32、selector=`0x70db`、modal=0。event139原modal dispatcher返回1，event140 join仍在route32/modal0。证据证明该输入到达并处理了原modal leaf且发生页面状态切换；不证明地区/日期选择或保存、拍摄HUD、菜单返回语义，也不代表自然拍摄交互或G2通过。后续released scan样本tick788、832仍为GPIO高、raw/logical 0、clock_valid `0000`；该case仍未达到128个不同scan tick。
- 新增`tools/s1_explore/audit_explore065_modal.py`，只读取已存在的`native-observation.json`，断言key dispatch、modal query、leaf参数与调用序列、route/modal切换及释放样本；离线执行通过，记录输入SHA256 `811cf3d8d15b635b1cea8f219d75da72ab8ee56d3353ba11a603963273988a70`。审计器不启动QEMU、不读取Guest/device内存，也明确列出它不能证明的地区/日期保存、拍摄HUD、菜单返回、128 tick、独立盘或G2事项。

### GPU-020：pair21纹理读取与发布时序修正（explore-067）

- 新增`tools/s1_explore/build_gpu020.py`，只以冻结GPU-017 receipt/binary/trace及receipt列出的源哈希为输入，在全新`gpu-020`、`gpu-020-sources`路径构建。GPU-020 binary SHA256为`b8d276564b476e49dcf5354bbb87b9275a0192a6afbdae231a688c979560d34f`，build receipt SHA256为`9c0a7029055e1a7fbc2d36fdf95b2790805f56fa2b4755bfbcc120784412780a`。相比保留原状的GPU-019，当前bitmap transformer在匹配pair21两lane冻结trace哈希后才置位身份门槛，并用`pairs==20`匹配`gpu_publish()`位于pair计数递增之前的真实调用时序。新增GPU-020探针分支在启动前校验binary、receipt及GPU-017 trace pin。
- 在共享锁空闲、无旧QEMU/probe进程、`explore-067`路径不存在且HEAD为`fa9e27a6ed07f6d3a74635f3514f7e039b2be676`时，经项目私有wrapper以新3GiB盘启动；参数为`--offscreen-batch21-gpu020 --center --center-modal --center-modal-leaf --event-cap 512 --total-seconds 600`。`--check-inputs`的923项检查先通过，记录的GPU-020 receipt及probe SHA与运行时pin相符。运行正常返回（`owned_qemu_returncode=0`），无遗留QEMU/probe进程，保留盘和所有运行材料。
- event对应的pair21两lane身份hash均与冻结trace一致；trace记录job4–31的28次精确bitmap DMA读取，单次22528或45056字节，总计1,239,040字节。所有31 job返回DRAWN；Guest帧写出2,327,600像素，published batch21日志SHA256为`3dc5174c2ed9fb042246f0249415a19b1f0a4795a46c89e9986be1438d922773`。原厂swap探针event21进入、event23退出、result=1；event144取得`0x89411800`的7,680,000字节Guest帧，帧SHA与发布日志一致，图像为已渲染地图界面。[pair21 trace](../_scratch/s1-explore/explore-067/vm/qemu-trace.log#L18242-L18316)、[帧图](../_scratch/s1-explore/explore-067/guest-21-89411800.png)及[完整报告](../_scratch/s1-explore/explore-067/native-observation.json#L1-L16)。
- 帧发布后后续新提交仍有一次独立写请求`0x09fd2200/33792`被GPU范围门拒绝，日志`failed=1 skipped=0`；这不撤销此前batch21成功发布与swap，但说明当前观察不等于之后所有提交均成功。key7到达原modal leaf，dispatcher返回handled并从route1/modal575转到route32/modal0；这是页面状态切换证据，不证明地区或日期已保存、HUD或菜单返回。最后released scan tick为865，`clock_valid=0000`；本case没有证明128个不同scan tick，完整后续设置和菜单往返仍待探索。G2仍为`NOT_EVALUATED`。

### GPU-020 写入范围与原方向键电平路径

- 复核GPU-020冻结源码 `device-build-001/gpu-020-sources/s1_gpu.c` 的通用 `gpu_pixel()` 只允许当前帧目标窗口 `[0x09411800, 0x09b64800)`。trace中的拒绝范围 `[0x09fd2200, 0x09fda500)` 超出窗口 `0x475a00` 字节；Guest RAM映射不构成GPU写授权。该后续submit缺少已验证descriptor及surface来源，不能扩大allowlist或范围门。
- `device-build-001/source/hw/arm/s5-rtos.c` 的 `s1-key-inputs-idle` 将七个键盘ADC通道（包含ADC2.0）固定成4095；源码注释说明该数值只是避开固件按下范围的测试空闲值，不是实测电压。GPU-020探针的CENTER则经独立machine属性供原扫描器读取。通用QMP `input-send-event` 不属于已验证的S1键盘扫描输入；方向梯形键的已确认ADC输入路径是ADC2.0。
- 对已pin原厂程序 `_scratch/s1_plain/03_program.bin` 作只读Thumb反汇编并核对literal/data bytes：`0x2e2810`读取ADC group20–26的七路样本；方向梯形键由`0x2e2854`开始准备group27读取，实际BL在`0x2e285c`，返回`0x2e2860`，将四个ADC2通道结果存入`0x02a6acea`起的半字数组，其中通道0送入`0x2e2794`。该decoder从固件表`0x001c9000`的四个半字`0x001c91ae/0x001c91b0/0x001c91b2/0x001c91b4`读取镜像默认中心0/184/387/602；代码比较顺序为0/387/602/184，对应`0x08/0x10/0x20/0x40`，容差±56。匹配且r1为0才写入对应逻辑位；无匹配则清零。它把结果写到`0x026d725c+0x64`状态字段。运行时是否重写中心、四个逻辑位的物理方向名称仍未知。后续应以单通道QOM电平输入观察原scanner/dispatcher确认；不得将debugger直接调用CLI、QMP键事件或Guest状态写入记作原方向键输入。

### GPU-021：ADC2.0 输入初次扫描与时序诊断（explore-069）

- GPU-021在独立构建中仅新增12-bit QOM属性`s1-direction-adc2-sample`，默认4095，在ADC bank2/channel0转换时采样；其余按键空闲和GPU范围门保持既有规则。binary SHA256为`429260c03434713bb33bd1f728c95c739b24d9f3faac66245d924f0fa88e5b28`，receipt SHA256为`9a623eff198ee22104d31f9e64e8bd2d3eb5d69f31e440ca638b9a10e475388c`。
- 069以新盘执行四个候选0/184/387/602：旧协议在`0x2e35e4`停点改变QOM、等一次`0x2e1b1a`即读状态并释放。四组before/sampled/idle_after的`adc2_ladder_logic`、raw、logical均为0；route1/modal575、clock_valid `0000`。`direction_adc2_sweep_completed`仅表示流程执行完毕，没有输入到达decoder、地区/日期保存或HUD含义。owned QEMU退出码为-9，现场保留。
- 报告保存18个完整Guest帧条目（batch1–10、12、14–20），其中5个SHA重复早期帧，共13个不同SHA。已目检batch6的空白提示框、batch10的“Please set the time zone / Set”、batch20同提示加电池图标。报告tick字段63处、34个不同值；其中ui_stops共27条、23个不同tick，加first_scan的41共24个不同扫描观察tick；其余GPU/UI回调tick不计入128扫描验收。batch21 bitmap reads为0，published=false、complete=false，不能复用067的地图帧作为本case结果。
- 原设备trace的`raw11=936`始终打印machine的ADC11启动输入，不是当前通道结果。bank2的`mask=0x0f`包含channel0；这只能确认该通道参与转换，不能确认QOM候选在转换前生效。只读反汇编确认旧scan位于另一解码路径、旧scan_complete为位图过滤入口，两者尚未证明包围方向转换。下一独立case改为只读观察自然group27转换前/后、decoder入口`0x2e2794`及调用者返回`0x2e28d4`，核对固定RAM样本、运行表与r0/r1；QOM电平仍仅在原scan停点改变，跨方向调用后才在下一scan释放。未扩大GPU读取/写入授权，未运行测试或回归。

### GPU-021：自然方向decoder输入/释放确认（explore-070）

- 070启动前核对HEAD `79f9269`、无既有QEMU/probe进程、共享VM锁空闲、case路径不存在、项目盘剩余912,080,744,448字节；通过私有wrapper及同一GPU-021固定binary用新盘启动。参数为`--offscreen-batch21-gpu021 --center --direction-adc2-sweep --case explore-070 --event-cap 512 --total-seconds 600`，未重跑历史case或执行测试/回归/工作区门禁。
- 每个候选在旧scan停点设电平并QOM读回，依次观察自然`0x2e2854`、`0x2e2860`、`0x2e2794`、`0x2e28d4`；下个旧scan停点才设4095，再观察同样四个边界。所有停点CPU为0、调用者SP一致，decoder入口LR=`0x2e28d5`，运行时中心表为0/184/387/602。RAM `0x02a6acea`与decoder入口r0按候选得到0/184/387/602，r1均为0；held decoder返回及`0x026d72c0`分别为8/64/16/32（event115/135/155/175）。四次idle decoder入口均为4095、r1=0，返回及状态均清零（event125/145/165/185）。由此动态证明QOM→ADC2.0转换→原厂RAM样本→方向decoder及空闲释放链路，不涉及Guest RAM写入、IRQ或队列注入。
- 探针结果`direction_adc2_decoder_observed`、`decoder_inputs_match=true`，结束后owned QEMU返回-9且终端回到shell。20个完整Guest帧条目为batch1–10、12、14–22；batch21/22分别重复batch6/7图像SHA。bitmap诊断`published=true, complete=false`、reads为空，不应将其解释为GPU-020冻结pair21 bitmap路径已完整执行。方向观察阶段route1/modal575、clock_valid `0000`，raw/logical观察仍为0；070在CENTER动作之前结束，未证明UI方向分发或地区/日期/HUD。128不同raw scan tick与全新盘完整复现仍待完成。
- 下一节点应在CENTER进入route32/selector70db后观察按住/去抖、原厂key router及地区字段变化，确认方向逻辑位到UI key的映射后再进行地区确认和日期设置；不能把本次电平到decoder的成功当作M1–M7或G2通过。

### explore-071：首次 CENTER 遇到图形交错，尚未执行地区方向

- 新case、新工作盘运行GPU-021及`--center --direction-adc2-region`，总上限512事件/600秒。18个完整Guest帧条目，`ui_stops`含16个不同scan tick；没有key router记录，也没有`region_direction`段，不能算作方向或地区操作成功。
- CENTER在event105的原scan停点按下，event106单步，event107由CPU2自然命中已验证的submit入口`0x3d2f4e`。现有held graphics保护在处理该提交前抛出`ObservationError: graphics while held or queue retry`；finally在同一event107释放CENTER。报告`stopped_on_bound_or_unknown`、owned QEMU返回0，终端已回shell。保留现场，不重跑071。
- 后续观察器仅在地区方向模式下允许held期间的既有submit处理；queue retry和held swap继续拒绝。新增CENTER逐次execute前的局部事件额度与执行停点后的128 tick检查，并记录停点elapsed；检查不能证明单次continue的中间时刻从未超限，超限后按原finally释放并停止。submit仍走原CPU/寄存器/代码身份和GPU范围检查，不新增设备读写范围。
- 只读原厂静态路径定位：地区route32/selector`0x70db`的key3向下扫描上一可用槽、key4向上扫描下一可用槽，均更新`0x2903502`和镜像`0x2905156`；key5切换地区flag，key7进入`0x62198c`提交。时钟无效时请求modal`0x0e`，确认回调经`0x66f78e`进入日期route31/selector2/modal0。日期key5有历史实际编辑记录；新case仍须动态证明编辑令`0x28ff9a4`保存门由1变0，随后key7进入`0x670600`并绕过`0x670612`早退。静态结论及历史记录均不替代071或后续case证据。

### explore-072：首入口 CPU 保护停止

- 使用相同GPU-021、修订后的地区观察器和全新工作盘。首事件为`T05thread:03;`、CPU2、PC`0x130004`；固定程序代码匹配且停点身份已验证，但按原CPU0首入口保护停止。报告错误`natural loaded-program checkpoint is not CPU0`，owned QEMU返回0，终端回到shell。没有GPU、scan或方向观察，不将其计为图形交错修订的动态验证。保持CPU0保护，不重跑072。
- 只读审阅确认CENTER逐次execute guard不改变原停点event/CPU/寄存器/代码身份，submit仍恢复真实停点CPU。若嵌套执行后检查失败，必须向外传播、释放并结束case，不能捕获后恢复运行，因为until可能尚未移除断点。未运行测试、回归或门禁。

### explore-073：CENTER 自然进入地区页，观察器旧 handler 条件提前结束

- GPU-021和全新工作盘通过CPU0首入口。CENTER在event113/tick800按下，event127/tick903由CPU2在原router`0x49be76`收到`(0x0f000002,7)`后释放；逐次执行记录最大elapsed103，小于128。未出现held graphics，本case不能证明held submit分支已动态执行。
- 释放后的event145/tick1051与event151/tick1266均为GPIO16、raw/logical0；地区状态route32、handler`0x621e03`、selector`0x70db`、modal0、LCD4、poll/pending0、key_mask`0x100`。报告含19个完整帧条目、14个不同图像SHA，以及27个不同scan观察tick。没有保存地区/日期，clock_valid仍`0000`。
- 观察器在读取`after_center`后因没有`prompt_handler`记录返回`gpu_center_handler_not_observed`，owned QEMU返回-9且终端回shell。该handler观察点在dual模式没有启用，因此此结尾不否定已记录的地区路由。后续地区方向入口要求实际CENTER分发、完成释放，以及上述完整地区状态匹配；仅在这些证据成立时进入方向观察，不使用缺失的旧handler标记代替当前状态判断。保留073，不重跑。

### explore-074：地区路由已到，释放时 modal 尚未清零

- 全新case/盘完成CENTER自然分发与释放，event125为CPU2 router`(0x0f000002,7)`；event143/tick1052和event149/tick1108确认GPIO16、raw/logical0。此时route32、handler`0x621e03`、selector`0x70db`，但modal仍`0x4a`、key_mask0，未达到允许方向输入的地区就绪条件。观察器以`gpu_center_handler_not_observed`结束、owned QEMU返回-9；没有方向边沿，clock_valid仍`0000`。
- 19个完整帧条目、26个不同scan观察tick；最后保存的Guest帧可见地区地图，画面本身不能证明modal已清或输入可消费。后续观察器在CENTER完整释放后最多等待32个原scan停点，记录每次状态，仅当modal0、key_mask`0x100`及完整地区门成立才开始方向输入，否则有界结束。保持现有图形身份、队列拒绝及地址窗；未执行测试/回归/门禁。

### explore-075：四路 ADC2 到原厂 key router 的动态映射

- 新case/新盘使用GPU-021，按512事件/600秒原上限运行；首次就绪记录为event145、route32/handler`0x621e03`/selector`0x70db`/modal0/key_mask`0x100`。每个候选在原scan停点设QOM电平并读回一致，保持8个自然scan，再在scan停点设4095，观察4个自然scan。结果`direction_adc2_region_observed`，末event377，owned QEMU返回-9；未跑测试、回归或门禁。
- 候选0/184/387/602分别在event155/219/275/331由原router`0x49be76`收到`r0=0x0f000002`、`r1=5/3/6/4`；对应scan状态的ADC2方向值为8/64/16/32，raw位为4/1/8/2，随后logical成为相同位。4095释放分别在event197/253/309/365产生`r1=0x20005/0x20003/0x20006/0x20004`，各idle结束方向值/raw/logical全为0。按下与释放必须区分，不能把带`0x20000`的释放当作一次地区动作。
- 方向阶段48个原scan、48个不同tick；方向前`ui_stops`有24个不同scan tick。19个完整帧条目、14个不同图像SHA。尚未达到128个不同raw scan tick目标。
- 地区索引全过程为1、镜像`0100`、option`00`，没有保存。首个key5的router停点仍为modal0/key_mask`0x100`，但没有命中地区handler；event173与177出现其他原厂事件时key_mask已为0，event187起modal为`0x4a`。后三个候选按下均处于modal`0x4a`，没有命中地区handler；相应释放却命中`0x621e02`及`0x622194`。最终clock_valid`0000`。本case证明自然输入到router及释放链路，不能声称地区consumer执行、索引改变、日期保存或HUD完成。
- 后续须观察router内部原厂门及modal生命周期，解释key5为何未进入地区handler；modal0/key_mask`0x100`当前仅为观察入口条件，075已经证明它不足以保证地区key消费。不得以直接调用handler、改Guest状态或伪造应答绕过该门。

### explore-076：首方向按下的 router 外层门全部通过

- 新case/新盘在首方向按下event157后，CPU/栈/原参数绑定的外层返回点event159/161/163（`0x49be88/0x49be9c/0x49beae`）均为r0=0，分别通过`0x57b27c`、`0x591d70`及modal查询。event165在`0x49bee8`调用普通route dispatcher，参数仍`(0x0f000002,5,0)`；event167在`0x49beec`返回r0=0，仍未命中地区handler。门记录期间modal0/key_mask`0x100`。
- 最终`direction_adc2_region_observed`、event389、owned QEMU返回-9，无error；48个不同方向scan tick、19个完整帧条目/14个不同图像SHA。地区idx1/mirror`0100`/option`00`、modal`0x4a`、clock_valid`0000`，没有地区消费或保存证据。
- 固定原厂反汇编表明route32表项halfword+2为0，因此`0x49b8aa`调用`0x4906d0`，非零时经`0x49b8b4`跳过地区handler；`0x4906d0`末端`0x5d5e9a→0x559f18`检查`0x02918040`起5个u32，任意非零返回1。已观察的`0x02918044=0x100`足以解释吞键。后续自然等待时要求mask清零，补观察dispatcher谓词返回；保留外层CPU/栈/参数绑定。未执行测试、回归或门禁。

### explore-077：CENTER 前的释放观察期间 mask 改变

- 全新case/盘在CENTER adapter的前置释放观察中停止：event109/tick1026、route1/selector`0x1001`/modal`0x23f`、GPIO16/raw0/logical0，但key_mask从0变为`0x100`，触发`LCD, key mask or pending changed before CENTER dispatch`。`center_attempt.edges=[]`，尚未发生CENTER按下边沿，也没有进入地区等待或方向输入；不能将此描述为按住期间失败。outcome为`stopped_on_bound_or_unknown`，owned QEMU返回-9、终端回shell，保留现场。
- 地区入口现要求modal0和key_mask0连续4次观察；补齐`0x4906d0`的只读快照：`0x026d17a0`、`0x026d5cd0`、`0x029009d5/d6`、`0x026d222c/2228`及`0x02918040`起5个u32，并按原静态条件求`allows_input`。该字段不写Guest状态，仍由原router自然执行谓词决定消费。未执行测试、回归或门禁。
- modal`0x4a`的ROM descriptor位图为64位全1，默认handler阻断press/repeat、允许release；不能用CENTER dismiss解释其生命周期。显式控制器`0x4a836e(bool)`由`0x40d9ae`比较输入和缓存结构`+0x30`的bit28来激活/清除；缓存地址为`0x028e8fc8`，bit28在`0x028e8ff8`。bit28硬件语义尚待核对。
- 原定时恢复路径已静态闭合：descriptor的timerID为41、delay参数为2000；`0x54fa0e..16→0x4a738e→0x5c479a`注册回调`0x4a7384`，回调发送`(0x0f000006,41)`。原router经`0x49be18→0x552308`及`0x49be20→0x5520fa→0x54fb78`，在`0x54fbae`匹配当前descriptor timerID，`0x54fbb6`清active低3bit，`0x54fbc8`清modal后重算mask。参数2000的时间单位未证实；应观察自然超时后的modal0与五mask全0，不直接调用或改写这些字段。

### explore-078：完整输入门快照与自然等待上限

- 新case/新盘使用GPU-021及新增只读输入门快照，预检无QEMU/probe、锁可独占、剩余910,836,228,096字节。CENTER在event109按下、123释放，实际到达地区route32/handler`0x621e03`/selector`0x70db`；event147/tick1335的GPIO16/raw0/logical0，modal0，但五mask为`[0,256,0,0,0]`。其它谓词全放行：mode1/state0/d5=0/d6=0/owner255/phase0。
- 地区等待32条记录、32个不同tick，涵盖1335–1986；event159/tick1682起modal变`0x4a`、五mask全0，其它门仍放行。始终没有连续4次modal0且全门放行，所以没有方向边沿。结果`gpu_region_ready_wait_limit`、末event211、owned QEMU返回-9、终端回shell；`ui_stops`共57个不同scan tick，clock_valid仍`0000`。未达到地区保存、日期或HUD目标。审阅发现首条是after_center初始快照，之后仅评估31次新scan，末尾第32次新scan执行后没有评估；不能将此写成32次新scan均已检查。
- 32scan仅跨651个记录tick，不能据此否定原timer41超时路径。静态`0x5c47ce..d0`将delay参数除以10，2000对应200个`0x563928`时基单位，真实毫秒单位仍未知。bit28由`0x2e1dfa`在bit21保持1、`0x298da0()`与timestamp差超过1000时派生，bit21变化即清bit28；下一步追其来源并观察原定时器，不直接修改Guest输入结构、modal或mask。未执行测试/回归/门禁。

### 079 前只读复核与原输入恢复方案

- 就绪采样改为每轮先等待原scan，再评估；连续4条就绪记录的tick增量均须在1–64内，报告保存4个tick。32次与原全局512事件/600秒上限不变。router gate的CPU、SP−24及保存参数绑定，route dispatcher的SP−48及参数绑定均与原厂序言一致。
- 更正`0x4906d0`第二项允许条件为`state==0 OR (d5!=0 && d6==0)`：`0x4906dc CBZ`跳过检查，state非零时`0x4906e0`调用`0x4c076e(2)`，`0x4906e4 CBZ`返回阻塞1。此前只读表达式反读此CBZ，现修正；078 state始终0，结果不受影响。
- modal4a的原输入链闭合：SPI044e.bit0→half[026d183a].bit8取反→byte[02a6ab0a]→status[02a6ab80].bit21，持续后bit28→`0x40d9e4→0x4a836e(1)`。既有记录`notes/s1-qemu-progress-2026-12-04.md:64–66`曾动态验证释放这条外部线后原SPI shadow与原扫描自然更新、`0x40d9f2`清modal。该历史链不是本次动态结果。
- GPU021通过`gpu-021/s5-rtos.c:1675–1677`创建`/machine/rtc-peer`。公共实现`source/hw/arm/s5-rtc-peer.c:95–98`仅在`lens-release-input-high`为true时对044e线读结果OR1，保留原latch其它位；setter只改宿主bool。079新增显式`--rtc-input-release`，仅在地区modal4a、最新idle自然scan停点核对QOM属性为bool且当前false，设置true并get核对；后续仍须4个全门就绪scan才允许ADC2方向。新增SPI shadow、输入byte、status/cache的只读记录，不声称镜头存在或应答。
- 自然timer41备用观察点为`0x54fb78`入口与`0x54fbca`清modal后，绑定同CPU、SP−40、fp41及r5/r8基址；该清除后还需回scan等mask重算。graphics内部swap-return窗口可能漏过timer停点，未命中仅代表未观察到，不能宣称timer未运行；079优先使用上述RTC输入释放路径。

### explore-079：提前就绪，RTC 释放分支未执行

- 新case/新盘及原512事件/600秒上限；就绪扫描tick891/905/921/933均modal0、五mask全0，event155开始ADC2方向；但此时byte16仍1、SPI shadow为`0x2218f700`，并未发生RTC释放。报告无`rtc_input_release`记录，不能称QOM属性已核验或已改变。
- 首按key5在event169/tick1006进入原router时modal已为`0x4a`；外门返回记录显示modal handler返回1，按下没有地区消费。四路候选/释放均完成，最终地区idx1/mirror`0100`/option`00`，modal4a、clock_valid`0000`。结果`direction_adc2_region_observed`、末event397、owned QEMU返回-9、终端回shell，19帧；方向前29个不同scan tick，方向阶段48个不同scan tick。该case展示4个瞬时就绪scan不能替代持续外部线释放。
- 下一case在显式RTC模式下还要求`rtc_input_release.readback is True`才累计方向就绪scan。这样先等modal4a并在原scan释放外部线，再等原扫描清byte/status/modal及完整输入门；没有扩大原等待次数、时间、事件或图形窗口。未执行测试/回归/门禁。

### explore-080：RTC 外部线恢复与地区方向实际消费

- 新case/新盘沿用GPU-021和512事件/600秒上限。event195/tick1549在最新idle原scan停点核对`/machine/rtc-peer`的`lens-release-input-high`为bool，get false、set true、get true。后续原SPI shadow从`0x2218f700`变为`0x2318f700`，sampled byte16从1变0，status/cache自然更新，modal4a清0、五mask全0；就绪tick1586/1596/1606/1616后，event207开始方向输入。这是冻结binary现有外部输入属性的动态验证，不声称真实镜头存在或应答。
- 四路候选0/184/387/602的按下/释放边沿分别为207/263、285/325、347/385、407/447。自然地区消费PC分别观察到`0x621b5c`(event237)、`0x621b2e`(301)、`0x621ab6`(423)；候选184使idx1→0，候选602使idx0→1。前3组各12个scan，末组在10个scan后触及局部256停点边界。未使用Guest字段写入或直接调用handler。
- 结果`stopped_on_bound_or_unknown`，错误`region direction observation budget exhausted`，末event463，owned QEMU返回-9、终端回shell。报告有19个完整Guest帧条目、14个不同SHA，合并方向前及方向阶段共101个不同raw scan tick。末组没有`after`、整个方向段没有`final`，不能沿用079的最终modal4a或称完整sweep成功。地区与日期尚未保存，HUD及128tick目标仍未完成。
- 下一全新081采用显式`--region-save`：只在同一原scan/QOM路径尝试候选602，保持3次scan、释放2次scan；仅在实际idx+1且输入已释放、地区门就绪后，以原GPIO adapter发送第二次CENTER，再等待最多16次原scan观察modal0e。减少重复decoder/router详查，不扩大总窗；modal0e只证明到达原厂日期提示路径，持久化须另证。

### explore-081：602 短按递增已证实，释放去抖尚未完成

- 新盘在event203设602、217设4095，两次QOM读回均一致；地区idx1→2、mirror`0100→0200`。末event221/tick1705的ADC方向值已为0，但raw/logical仍为2；modal0、五mask全0，RTC sampled byte16为0。保护以`region selection did not advance once and release`停止，没有第二次CENTER边沿或日期确认。owned QEMU返回0、终端回shell。
- 下一case沿用现有sweep最多4次idle scan额度，在至少2次且ADC/raw/logical全清零时提前结束，超出仍拒绝；不增加局部/全局事件或时间上限。原厂`0x4bd700`已静态纠正为上下文setter，非持久化函数。modal0e的key7只进入日期编辑，后续日期确认另有自然编辑门。对应成功outcome改称`gpu_region_confirm_date_modal_observed`，避免把到达提示误写为已持久化。

### explore-082：状态缓存未同步，原厂临时 mask 阻断方向

- 602按下/释放后ADC/raw/logical最终全部清零，但idx仍1。方向前4个就绪tick1040/1053/1070/1082的status为1225785399，cached_status却为1225785395；旧就绪条件没有检查这一差异。event167/tick1108出现key7/r1=1，第二mask变为256；方向key4在event173/tick1128经过router时该mask仍在，未到地区方向消费叶。末event183/tick1230仍mask256、modal0、RTC sampled byte16=0。保护停止，无第二次CENTER，owned QEMU返回-9、终端回shell。
- 下一case仅收紧原32次scan等待内的就绪条件，要求RTC status与cache相同，并复用完整`region_ready`而非重复子集；持续4个新tick、GPIO释放、ADC/raw/logical全零仍必需。不据此猜测mask的物理含义，原厂来源另做只读追踪；不修改输入门或扩大原预算。

### explore-083：地区自然确认到日期提示

- 新盘RTC release在event183/tick1548原scan set/get成功；就绪tick1579/1590/1607/1620。602边沿event193/207，原地区叶消费后idx1→2；event219/tick1698 ADC/raw/logical全清零、五mask全0、status/cache一致。第二CENTER原GPIO脉冲后，event272/tick1896观察route32/selector70db/modal0e、镜像0200。outcome为`gpu_region_confirm_date_modal_observed`；owned QEMU返回-9、终端回shell。19帧/14个不同SHA，ui_stops含60个不同原scan tick（方向段另记）。没有日期编辑/提交或HUD声明。
- 静态补齐：mask100来自原异步slot事务，64625a/6462da置位并设busy[slot]（base026d1da4）；原completion经64631a清当前slot，仅两busy均0才646362清mask，646366是清后边界。f000007/key1是事务通知的一种来源，不能仅凭通知归属本次writer。新就绪快照加两busy，只读等原completion。
- 新增可选`--date-save`（依赖region-save）：modal0e用原CENTER打开日期；检查route31/handler670ca3/selector低16=2、mode2/cursor0/saved0/gate1。ADC候选0对应key5，自然编辑28ff950起7字节普通整数buffer，要求实际变化及gate1→0；原CENTER提交，观察67064c（61432a返回）以及saved1/modal9c，再CENTER观察671138清9c和40e880分发。五mask全0仍为route31输入门必要条件；modal9c还检查全局lo mask的bit7。所有边沿在既有scan停点，原512事件/600秒、GPU窗、局部256事件界限不变；到40e880不称HUD或物理持久化。

### explore-084：日期自然编辑、提交并离开确认页

- 全新case/盘，512事件/600秒；event318/320原modal消费555b16→66f78e打开日期。初始route31/handler670ca3/selector2、mode2/cursor0/saved0/gate1。候选0/4095在event342/352原scan set/get一致；命中event348/350的670724/670744，buffer从`e3070101000000`变为`e3070101010000`、edit_gate变0。普通年月日时分秒布局下是hour+4由0→1，不是秒变化；以实际buffer偏移为准。
- 提交CENTER后event395/397命中670600/67064c，随后saved1/modal9c、clock_valid由0000变0100；地区两个当前pair为0200，两份flag bit23均置1。确认CENTER后event452/454命中671138/40e880，event476/tick2766为route1/handler58b7d7/selector1001/modal0、mode1/phase0、五mask及两busy均0、GPIO16/raw/logical/ADC方向全0。outcome=`gpu_date_confirmation_left_observed`，owned QEMU返回-9、终端回shell。
- 合并ui_stops与地区方向段的原scan PC快照，共119个不同raw scan tick；19帧/14个不同SHA仍来自早期GPU批次。此处仅闭合原厂日期提交与返回状态，不据selector或旧帧宣称HUD完成、菜单往返或物理持久化。
- 只读review修正后续判据：confirm_date动作自身event区间必须同时出现671138和40e880，避免仅凭modal!=9c认定确认链；setup_state原`region_backup`实为16082a/b当前pair镜像，原`region_backup_flag`实为第二份flag，084报告保留原字段。后续改名region_pair_mirror/region_flag_mirror，另读真实backup2905154/5与160828/9。新增在原scan读取既定允许面89411800/753000的三状态图，并在512事件内最多16次scan补128个distinct tick；不从单一面推断当前显示归属。

### explore-085：新盘复现日期链；固定面仍为地区地图

- 独立新盘复现，原厂checkpoint event296/298为555b16/66f78e、326/328为670724/670744、373/375为670600/67064c、430/432为671138/40e880。确认区间出口判据通过，末event486/tick2855仍route1/selector1001/modal0、clock_valid0100、saved1、buffer`e3070101010000`、两当前pair0200、两flag bit23置1、五mask/两busy全0、原输入释放。owned QEMU返回-9、终端回shell。
- event320/397/454在原scan只读保存既定面89411800/753000，setup-date-edit/submitted/return三个RGBA SHA相同：`3dc5174c2ed9fb042246f0249415a19b1f0a4795a46c89e9986be1438d922773`。亲自读取return PNG，仍为地区地图，不能证明HUD或日期UI已可见；GPU绘制/显示归属仍需只读定位，不扩大窗。
- outcome=`gpu_date_confirmation_scan_wait_limit`。实际合并原scan快照124个distinct tick；报告distinct列表123是旧循环末次scan后未重算的一次滞后。新增的本地16次补扫上限先到，原全局512尚余26事件。后续每次scan即更新distinct列表，在原512事件/局部256事件预算剩余内继续补扫，不增加任何既有执行上限。尚无128 tick或菜单往返完成声明。

### GPU-021 后续绘制与显示归属的只读核查

- GPU021冻结binary SHA仍为`429260c03434713bb33bd1f728c95c739b24d9f3faac66245d924f0fa88e5b28`，实际编译输入为`device-build-001/gpu-021-sources`。079–085的19帧/14个不同SHA来自成功batch1–10、12、14–21：11/13仅输出80×48 tile，15–19复现1–5。`frames()`遍历全部publish，没有19帧上限。
- 085 `vm/qemu-trace.log:20793–20808`：batch21成功publish到PA89411800，SHA为上述固定面SHA；下一paired submit的两lane为09bbedc0/384与09bfc580/2624，输入SHA分别为`9c1da396316c62f5212dcb57d0c5cfc60ec90b0e8eb88698766f2fbad0b70775`、`32a22ae78522140b54cc72c6d5465b9382c69f01b07769d30849240dad52c6e7`。随后`denied W dma=09fd2200 n=33792`、`W 10e0/4=1 ok=0`、`fault reject=0 failed=1 skipped=0`。084对应19492–19517，079–085均同一拒绝地址/长度。
- 冻结`gpu-021-sources/s1_gpu.c:430–450`的可写范围不包含该新offscreen目标；`mc892_osd_gpu.c:735–742,826–827`在绘制前检查target写范围，失败记failed_jobs；`dmp_pair.h:121–129`要求全部job成功。`s1_gpu.c:709–735`锁存fault，后续GPU MMIO写被跳过、读返回0。因此固定面的日期三态相同可由GPU fault解释，不能据此判原厂日期UI未提交；更多scan或再次导出frames不会恢复绘制。本轮保持既有窗，不添加新target或重建GPU。
- `s1_gpu.c:228–242`的index/render/dest只证明渲染目标派生，batch21及22准备时为index1/render09411800/PA89411800。`dmp_pair.h:6`定义MC892_STANDALONE，使`mc892_osd_gpu.c:1237–1744`的display/QOM包装不参加该构建；板级仅建GPU与独立fields，后者提供LCD寄存器及48ms field/VD节拍，没有实际scanout buffer选择/合成证据。固定89411800/753000可证明最后成功batch21内容，不能证明当前LCD显示归属或HUD可见。
- 后续若推进GPU覆盖，须单独围绕已观察的新offscreen输出身份、后续原厂消费链和显示归属建立新范围；本轮不松地址、预算或Guest控制边界。现有日期自然链、原scan计数与GPU可见性分别报告。

### explore-086：日期链与128个不同原scan tick

- 全新case/盘，512事件/600秒原上限。日期checkpoint依次为event276/278的555b16/66f78e、306/308的670724/670744、353/355的670600/67064c、410/412的671138/40e880；后两PC均位于confirm_date自身event377–432区间。日期buffer仍从`e3070101000000`自然改为`e3070101010000`，随后saved1、clock_valid0100并离开9c。
- 终点event494/tick3489/PC2e35e4，outcome=`gpu_date_confirmation_128_scan_ticks_observed`。独立从ui_stops(kind=scan)及region_direction held/idle(PC2e35e4)重新合并：128条、128个不同tick，范围171–3489，所有PC均2e35e4，与报告列表逐项相同。这是全程累计128个原scan tick，不是日期确认后额外128次。末route1/handler58b7d7/selector1001/modal0、GPIO16、ADC/raw/logical全0、五mask/两busy0、status/cache一致。owned QEMU返回-9，终端回shell，087预检进一步确认无残留进程且vm.lock可独占。
- 三次固定面读回SHA仍为`3dc5174c2ed9fb042246f0249415a19b1f0a4795a46c89e9986be1438d922773`，不宣称HUD或菜单完成。086成功只验证计数修复及完整日期自然链；未运行tests/回归/门禁。
- 086后只读review指出释放后seek_release的嵌套graphics可能连续execute越过局部256，原全局512始终逐次硬挡；086末confirm停点所有者从377至494仅117事件，没有实际触及该风险。后续把seek_release的min(global cap,start+256)作为临时执行上下文，在GPUObserver.execute逐次c/s前硬挡，finally恢复前值，继承更窄嵌套上限；不改变既有CENTER按住128tick约束。088已使用该防护完成完整自然流程，未触及限额，不称触限验证。
- 独立只读复核逐event关联原stops：上述128条均identity_validated、CPU0–2、CPSR低6位33，来源event无重复，ui_stops有122条、方向段有6条。初始化前另有event25原scan未纳入这两个集合，所以128是可重算的保守子集，不是本case全部scan总数；确认动作前有86条、之后42条，确认动作结束后31条，不能写成日期确认后或HUD稳定128次。新增逐次局部硬限静态review通过，无新边界扩大。

### explore-087：首CENTER后的图形等待超时

- 全新case/盘使用新增逐次局部硬限。event125在CPU2原router收到CENTER `(0f000002,7)`，但event137的原图形边界等待超时，以`T02thread:04;`停止；outcome=`stopped_on_bound_or_unknown`，错误`TimeoutError: vCont;c timed out`，owned QEMU返回-9并回shell。仅有19个已记录不同scan tick，尚未进入地区方向或日期链，不能计为128tick独立复现。
- 原只读failure_snapshot保存CPU0 PC266078、CPU1/2 PC21eb2a（均匹配固定program），CPU3 PCc003dbe0在program范围外，不猜测其代码身份。088预检确认无遗留QEMU/probe进程，vm.lock可独占；保留087，不重跑该case、不延长原等待或预算。

### 菜单输入层与业务动作层的静态边界

- route1/handler58b7d6中，业务event`0f000003`经58b8ae/58b918→58b1b2处理action；action4经58b42a→58be14将route设40、selector设5022，handler58cd31。该动作编号4不等于ADC逻辑key4，当前不能把ADC602命名为菜单键。
- 原厂生产器490224(raw key,flags)在490226组合`(flags<<16)|key`，49022a加载event`0f000002`、49022c尾调49be76。已读方向fresh分支3ffdc6–3fff06/3fff54、release分支3ff6b2–3ff6be、held/repeat分支3ffde8–3ffe0e及3ffe5a–3ffe80对bit1/key4均调用490224，flags分别0/2/1，所以这三类仍是event2；router49be76→49b878不转换event。延长按住不能据此推断event3。
- 业务event3的确切生产器为490250(action,arg)→490478加载literal[490604]=0f000002→490482加1→490484尾调49be76；尚未找到上述ADC分支到490250(action4)的可达链。后续若原预算允许，可被动观察490224、490250及490484入参；不可调用或伪造这些PC/event来补菜单证据。
- 仅在自然event3/action4已打开菜单、入口byte26c7a38=4时，CENTER逻辑7的event2可经58cd94→58bfc4→58c0be→58c146→58ce6e→58af0c，在returnmode1且无modal171条件下经58af86/58af8a返回selector1001。菜单中的ADC key3/4分别走58cec8/58ce82改值重绘，非退出。此处均为静态路径，不替代动态菜单往返证据。

### explore-088：独立盘复现日期链与128 tick

- 全新case/盘、512事件/600秒原上限，使用逐次局部执行硬限后的探针。原厂checkpoint为event294/296的555b16/66f78e、324/326的670724/670744、371/373的670600/67064c、428/430的671138/40e880；确认出口均在本次confirm_date区间(395,450]。buffer从`e3070101000000`到`e3070101010000`，saved0→1、clock_valid0100并自然返回route1/selector1001/modal0。
- 末event494/tick3134/PC2e35e4，outcome=`gpu_date_confirmation_128_scan_ticks_observed`，无error，owned QEMU返回-9、终端回shell。独立按086相同口径重算128条/128不同tick，范围183–3134，与报告列表完全一致；逐event关联stops全部identity_validated、PC2e35e4、CPU0–2、CPSR低6位33。末GPIO16、ADC/raw/logical0、五mask/两busy0、RTC status/cache一致。086与088是日期自然链加累计128 tick的两份独立盘证据，不是HUD、菜单或物理持久化证明。
- 本次完整自然流程未触及新增局部执行硬限，也未扩大GPU窗、512事件/600秒或CENTER约束。已观察的GPU fault与显示归属缺口不因128 tick达标而消除；继续目标仍为HUD可见与菜单自然往返。没有运行tests、回归、check_workspace或门禁。

### 菜单生产路径追加核查：原始键与配置值均未证明 action4

- 主路由58b7d6的event2进入58b880，只有完整r1值ca继续至4aada0；其他值直接58b8c6返回。已知ADC2的5/3/6/4及其重复、释放编码均不命中此分支。这里只限定该route handler，不推断系统所有原始键处理均不存在菜单路径。
- 全program按Thumb BL/B.W解码得到490250的46个直接调用点、49048e的24个直接调用点，并有限追踪共享块前驱；目前没有已确认的r0=4调用。490250入口490254保留r4=r0，49047c原样输出r1=r4；49048e只清r1再跳490250。该扫描不覆盖间接调用、运行时构造地址、其他模块或消息转换，不能据此宣称action4不存在。
- 已核的配置例子406468–406558读取0290433e/0290433d，406516把值放arg/r1、406552固定action/r0=53；3fd886从029003be读取配置后作TBB索引，3fd8e6调用前各分支把r0重设为07/5f/4d/15/1f/48，输入留在r1。配置值或raw值等于4均不足以证明event3/action4。405bd2、4074c8、40c0d0及4b101a扩大窗口后也分别是固定其他action，不能记录成动态r0证据。
- 其他直接event2生产器3732c8、377586、3777ac、377872虽可传r1=4，event仍为0f000002；4a7384则固定event0f000006，490492固定event0f000004且r1=0。这些都不能代替event3/action4。继续只读核查498524消息转换及其上游结构来源；未据此启动新case或尝试未知输入。

### 菜单消息转换与动态 replacement 的有限静态核查

- 498524对event0f000002和0f000003均走4989c2 default；type0只经41f182清全局，不改预复制payload，不调用4213ae/50527a，因此这两项不发生event2→event3转换。输入已经是event3/action4时可以透传，但该条件本身不是自然可达证明。41cf64虽经mapper，41cf94却从原input读取code/arg，入口二者初始化为0，所以也没有action4生成证据。
- 2bd6c4仅在message+4=3006时，于2bd7aa复制16B payload；type0经2bd7e4→498524，输出event/code/arg经谓词后由2bd80e→490220→49be76转发。已见物理envelope `[13,18,124001,payload,0]` 的message+4=18，不走这条队列转换；其58fb58分支也未证产生event3。41ceb4/41cf22以queue112/msg3006发送16B结构；41f060保留入口id/code/arg，经41f06e→41cf22发送type0、byte1=1、byte2=0。
- 4213ae普通出口经42283a保留input.id，code来自41f308。当input.id有符号小于124900且字段026c9464非0时，421596/421546→42284c可把output.id替换为该字段、byte2设1；这证明动态替换机制存在，尚不证明字段自然取0f000003。setter为421922；50个直接call点及部分wrapper caller的有限核查见到明确清0及其他事件值，例如49925e接收0f03002a、4992f4接收0f020016，未见具体event3写入。497eac的字段来源是第5栈arg（497eb8取r8），并非入口r0；入口小常数不能误记为replacement值。间接调用与未展开的动态参数仍未排除。
- **raw code4不等于最终action4。** 41f308普通tail经4213a2→51bfc4；raw4映射为0，raw11(hex)才映射为4。41f060的三个code4 caller中，505b3e的id124846经4211e0→505b62→4212e4，505d24/505d5e的id124848经41f6f4→41fee0→4206c4→420dba→4212e4，均未改input.code，普通tail最终为action0；须保留4213ae上层特殊改写或早退出的条件，不能把这三个caller作为action4证据。
- 55ec86把入口r1=ffffd8e2映射为input.code=11(hex)，再55ed02→498524；55ef9a/55f0e2固定id124823，r1来自payload，普通转换条件下可产action4。尚未证明payload自然取该值，更未证明与replacement=0f000003同步。55ec86其他直接caller给id124825/124828/124833，其中124833走早退出保留原id，未形成event3。
- 本轮结论仍是event3/action4的自然来源未证；不把动态覆盖能力、raw编号相同或静态菜单返回路径当作自然菜单往返。可用被动停点为498524入口读input/output、421596/421546读替换event与转换code、4989da读最终payload，以及49be76观察event3/action4；421596/421546执行前event在r0、转换code在[sp+8]，若按r1/r2检查42284c的最终参数，应停在42159e/42154e的BL之前。不修改Guest寄存器、RAM、队列或调用handler。本轮没有新case、VM、build或输入尝试。

### 局部256事件预算的追加静态修复

- 独立审阅确认modal timer观察、direction_cycle及地区next_scan还有同类缺口：外层预检通过后，step/until可恰好到达局部上限，嵌套ui_graphics的下一次execute仍可能越过该上限；原全局512和已有held128约束没有因此被扩大。该静态路径不证明086/088实际越界，也不改变两份独立128 tick证据。
- 将seek_release原有临时limit提取为ScanStops.execution_bound上下文；上述三个观察体共用min(global cap,start+256,已存在更窄limit)，由GPUObserver.execute在每次c/s前检查，finally恢复前值。next_scan仅包装自身扫描体，作用域不跨stops.start重置、save_region或日期新owner转接。保留既有外层预检、循环上限及held128约束。
- 提交该追加修复时仅作静态审阅；后续089、091已运行完整地区/日期流程但均未触限，见下方新盘记录。没有运行tests、回归、check_workspace或门禁。冻结GPU窗及全部既有执行上限保持原值，HUD可见与菜单自然往返仍未完成。

### 菜单特殊键与生产器间接引用的有限收束

- 固定program长度14811136、SHA256仍为`1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`。全文件逐字节查LE32地址490250/490251/49048e/49048f均0命中，主代理独立重算相同；半字对齐枚举Thumb16 ADR及Thumb32 PC相对ADDW/SUBW，按Align(PC+4,4)与编码imm12解算到上述四个精确地址，亦0候选。因此本次没有绝对literal表或直接PC相对取址候选可继续追消费者。
- 上述结果只覆盖本program中的指定编码，不排除MOVW/MOVT拆分常量、基址/偏移表或相对表、多指令算术构址、复制/解码生成指针、其他模块/RAM回调，或先取其他地址再调整；不把0候选写成490250不可达。入口490252保留arg/r1、490254保留action/r0，49047a/49047c恢复二者，490482从literal event2加1、490484转49be76；49048e只清arg再跳入口，既有生产器结论不变。
- 主代理另核58b880要求完整raw键ca，58b888尾调4aada0；其已读路径检查4025da/4c0328及原字段，部分分支调用54f932(20f/20e/195)，满足条件时4aadf4写026c6a84=1，最后4aade2尾调58421c。58421c的直接路径或经584206更新状态byte，或584254写026d22d8=1；这组局部路径尚未证明触发菜单event3/action4，不为已知ADC2键或CENTER增加任何物理含义，也不据此尝试未知输入。
- 本次仅做静态二进制解析和原文复核，没有新case、VM、build、tests、回归或门禁。菜单自然来源仍未证，HUD可见与菜单往返仍未完成。

### 新盘089：预算修复后的日期自然流程

- 用户重新授权sudo及继续新case实跑后，以冻结GPU-021和全新盘explore-089运行原地区/日期输入序列；仍为512events/600seconds、局部256events、held128scan ticks，没有运行tests、回归、check_workspace或门禁。先前execution_bound追加修复随本case实际运行，未触限，因此不声称验证了触限分支。
- native-observation.json的outcome为`gpu_date_confirmation_128_scan_ticks_observed`、无error，末event494。原handler checkpoints分别为open 298/300（555b16/66f78e）、edit 328/330（670724/670744）、submit 375/377（670600/67064c）、confirm 432/434（671138/40e880）。date_buffer由`e3070101000000`变为`e3070101010000`，saved由0变1、clock_valid=0100；确认后回route1/58b7d7/selector1001/modal0。
- report的distinct_raw_scan_ticks共128项且互异，范围173..2917，ui_stops中的scan共122条，加地区held/idle中PC2e35e4的6条共128条；独立重算的sorted unique tick逐项匹配报告，各原stop identity_validated且CPSR低6位33。确认动作区间为(399,454]。保持“日期确认观察完成后，本轮累计128不同原raw scan tick”的口径，不称确认后额外/连续稳定128。末GPIO16、raw/logical/ADC2逻辑0、五mask与两busy均0、RTC status==cache。自有QEMU清理返回-9；未据日期字段宣称物理持久化、HUD或菜单完成。

### 085既存batch22的捕获缺口与090只读补抓

- 既存085的sequence22/event127只有descriptor、producer与lane地址/长度。四份已存producer/followup-11二进制未覆盖本pair的位置：lane0需producer0偏移5a5c0..5a740、lane1需producer1偏移17d80..187c0，均超出现存文件；已存followup-11是80×48旧tile，不能借作本target尺寸。
- trace20806仅能确认DMA09fd2200的完整目标写请求33792字节。冻结解码器mc892_osd_gpu.c:742/750/780–781/826在此前检查selector低8位0，按紧密RGBA8888和stride=width*4计算，因此只约束width*height=8448；没有本pair原始P1A2/P1A3/P1A4字节，不能唯一恢复宽高，亦不能把模型规则当作原厂独立格式或pitch证明。后续消费者未捕获，故障后GPU MMIO跳过也不能推出原厂没有准备消费者。
- 新增独立`--capture-batch22`选项：只在GPU-021、自然CPU2/PC3d2f4e/command10/flags1、原descriptor SHA及两lane精确地址/长度/基址全部匹配时，复用verify_mapping与共享131072字节stream预算读取384+2624=3008字节的producer RAM；再次核对原trace两lane SHA。当前snapshot及verify_mapping新解析的snapshot均核精确lane tuple；失败即退出，不换地址、不重试。不会读取09fd2200目标，不改GPU窗或设备。
- 全新盘explore-090在event127成功捕获，report.batch22_stream_capture的verified、stream_captured、matches_pinned_device_trace均true；stream余量48704→45696。followup-22-0.bin为384字节/SHA256 `9c1da396316c62f5212dcb57d0c5cfc60ec90b0e8eb88698766f2fbad0b70775`，followup-22-1.bin为2624字节/SHA256 `32a22ae78522140b54cc72c6d5465b9382c69f01b07769d30849240dad52c6e7`，分别对应DMA09bbedc0/09bfc580、CPU VA89bbedc0/89bfc580，hash均与085 trace一致。CPU映射、当前自然停点、descriptor/producer/G/regs前后稳定性均经原verify_mapping核对。
- 主代理与审阅代理独立按冻结decoder解析该新pair，以下offset相对各lane文件、单位字节：lane1在60与8f8写P1A2低字节0（head400101a2、byte mask1，仅低字节有效），不能据此把其余24位当0；68的P1A3全写00580060，900的P1A4全写09fd2200，因此目标**96×88**。selector低8位0在当前模型解释为紧密RGBA8888，stride384、全目标33792字节，与既有denied请求吻合；这不是独立原厂格式/pitch或scanout证明。
- lane1在980写P184低字节8，a00唯一P1A6 launch；P0A6在880先全写0、9f8全写00010001。lane0在0写G085=0000ffff、15c唯一G07C launch，164在launch后写G085=00010001，没有第二launch；首job reset例外适用，不能把初始ffff写成与本job 10001匹配的前序依赖。lane0从16c起20字节、lane1从a20起32字节为零padding。
- 本pair唯一job为模型solid mode8；两lane均无P155写入，target09fd2200只作为P1A4目标地址出现。结论限于“本pair未见target纹理消费者”，未来/未捕获pair和scanout归属仍未证。维持GPU-021原拒绝与白名单窗，不渲染新target，不把此96×88目标当HUD。
- 090后续在地区就绪等待上限正常结束：outcome=`gpu_region_ready_wait_limit`、无error、末event209/PC2e35e4、QEMU returncode0；末route32/selector70db/modal0，RTC sampled_byte16=1且status!=cache，mask100、transaction_busy=[1,0]，没有执行RTC release、地区方向或日期序列。本case不能计作日期或128 tick成功。报告SHA256 `bd57f0ba2a25b05b03e3249693a070a3eff74b15cded9d4d128440db82a1c767`。

### 新盘091：同一捕获选项下的自然提交差异

- 不改探针，以全新盘explore-091和同样512events/600seconds及原局部约束再运行一次。outcome=`gpu_date_confirmation_128_scan_ticks_observed`、无error、末event462；完整日期checkpoints为open284/286、edit314/316、submit361/363、confirm418/420，PC分别与089相同，确认区间(385,440]。date_buffer仍由e3070101000000变e3070101010000、saved0→1、clock_valid0100，回route1/58b7d7/selector1001/modal0。
- 独立从ui_stops原scan及地区held/idle的PC2e35e4子集重算共128条/128不同tick，范围158..2750，与distinct_raw_scan_ticks逐项一致，全部原stop identity_validated且CPSR低6位33。末GPIO16、raw/logical/ADC2逻辑0、五mask/两busy0、RTC status==cache；自有QEMU清理返回-9，仍不称确认后额外/连续稳定128或物理持久化。
- 本次ui_graphics仅记录sequence6..10、guest_frames10，未观察到sequence22，报告无batch22_stream_capture，故**091没有第二份batch22捕获**，不能把带了选项当作实际捕获成功。090的有效命令捕获与091的日期结果分开保留；没有为了触发更多提交写Guest状态或追加case内重试。报告SHA256 `f3dea08291c6783f6b134fd934ab9c11874fee9101d95c92d55fe187a79e4612`。

### 新盘092：日期返回后的被动菜单来源短窗

- 在42114a6之后新增独立`--menu-origin-probe`，要求既有`--date-save`链；日期确认完成、当前自然scan为route1/58b7d7/selector1001/modal0且输入released、gate/busy/RTC idle时，替换原累计128tick补扫尾段。窗口不产生新输入，不重设owner.start；每次step/continue（含嵌套graphics）共用min(全局512、原owner.start+256、窗口start+16)，并沿用每次execute后最多128tick检查及600seconds总deadline。没有运行tests、回归、check_workspace或门禁。
- 独立观察分支挂自然scan、49be76及replacement真正BL前42154e/42159e；最多取两个498524入口，存在未完成入口时另挂4989da。入口按r0/r1读各16B，replacement按r4=input/r0=r7=output读prewrite并核r1/global、r2/stack+8、r3=0和r6=026c9400；join按r5/r6读payload并保留r4=status。动态payload与stack读沿用ObjectReader的对齐/范围/共享65536字节上限，不追arg指针。每条记录绑定当前自然stop/CPU/regs/program身份，读动态指针前显式选停止CPU；配对须同CPU、SP差与in/out指针一致，不以时间相邻拼链。
- 全新explore-092以冻结GPU-021、原地区/日期序列及512events/600seconds运行。outcome=`gpu_menu_origin_window_observed`、无error、末event468，自有QEMU清理返回-9。日期checkpoints为open294/296、edit324/326、submit371/373、confirm428/430，PC组与089相同，确认区间(395,450]；date_buffer仍由e3070101000000变e3070101010000、saved0→1、clock_valid0100，event452返回route1/58b7d7/selector1001/modal0。本case不计作累计128tick成功。
- 窗口start452、limit468、end468，共16执行events；8条自然scan在454/456/458/460/462/464/466/468，tick为3105/3117/3128/3139/3150/3161/3171/3186，初始tick3088，elapsed98。主代理独立核对每条与report.stops当前event/cpu/regs一致、identity_validated且CPSR低6位33、PC2e35e4。stop_reason=scan_limit，unfinished_entries=[]；没有命中mapper、replacement或dispatcher，不把本窗无命中写成菜单来源不存在。
- 初末均route1/selector1001/modal0、GPIO16、raw/logical/ADC2逻辑0、五mask/两busy0、RTC status==cache。此短窗只覆盖实际停点；既有ui_graphics内部仅挂原graphics/return点，菜单停点在该嵌套期间不常驻，不能概括所有CPU全时段无event3。HUD可见与菜单自然开/返仍未完成。报告SHA256 `db11c7a0516afe4b73d527ddf108185f0d7bca371e7f0e03b84e22717d8a5a9b`；退出后确认无VM/probe、共享锁可取，保留sudo侧栏终端。
- 独立只读复核逐序配对report.steps：奇数453..467均CPU0单步2e35e4→2e35e6，偶数454..468均自然continue回scan，8份steps.after与对应stop.regs一致、other_cpus_unchanged=true。center_execution_bounds覆盖全部16events、event_limit均468、最大elapsed98；本窗无GPU停点，嵌套graphics与真正超限拒绝分支仍仅静态审阅，不称本case动态验证了这些分支。

### 菜单来源静态收窄：栈参数、扫描表与消息类型

- 仍使用固定program SHA256 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`。主代理与独立审阅逐半字解Thumb BL/B.W，497eac的直接编码候选恰16个且均为BL：49cf18/49d1b4/49d2a4/582f68/5f7914/683a2e/683bd4/69a8b6/69bd4e/6a77b6/6a7886/6a8dd0/6b1c46/6b209e/6b982c/6b9860。497eb8从push32B后的SP+20h取入口第5参数至r8，497ee0/ee2交421922；所有上述调用已读局部路径的[sp]参数均为0。跨call的r4–r8按普通ABI解释；不把入口r0小常数当replacement，不排除间接入口、其他模块或未展开路径，不称497eac不可达。
- ROM初始化copy描述符1300fc的src=db50c4、dst=026b0000、len=40f3c，RAM扫描转换表026d7b84对应ROM ddcc48，共27项8B的{scan,raw}。独立核原字节包括scan8/40/10/20→raw4/1/8/2、scan1000→raw10、scan100→raw20；它们是位映射，不赋实体按键名称。
- 新追的样本路径为2e291a从scan state+18读取halfword、2e291c→2e32ba：unsigned(sample−14bh)<=70h时scan100，即331..443（中心387±56），或026d1814的override byte非0时同样返回scan100；另两分支为sample在0..56内返回scan4000、128..240返回scan200000。group14h的7样本由2e2818→27660c写02a6acdc；bank1指针表026d6eb4（ROM ddbf78）七项依次为7f031014..7f03102c、步长4，无null孔洞；2e2860/62令r5=02a6acdc−18h，故[r5+18]确为ADC1.0，[r5+1a]为ADC1.1。scan100经表为raw20，3ffd7e检查packet+4的bit20且4a7496返回0时，3ffd9e/3ffda0置arg0/key8，3fff54→490224仍派发event0f000002。不能把这条分支写成菜单event3或据此尝试新输入；3ffd8c→3fd3cc是另一key5d分支。
- 55ed28在55ee72返回；其中55ee64→55ec86处理id124825/124828，与目标id124823不同。目标的两个handler为55ee76与55efaa，分别在55eec8/55f002取message+0c指针，55ef98/55f0e0从其首word装r1，55ef9a/55f0e2交55ec86(id124823,r2=0)，均有439c8c非0前置门。55f0f4按message+8索引：table55f160，idx2/typef0020003→55f43a/55efaa，idx69/typef002006a及idx98/typef0020099→55f440/55ee76。f0020003与菜单event0f000003精确不同；仍未证payload首word自然为ffffd8e2及replacement同步0f000003。
- 已核的sender使用P=0290fdc8及Q=P+c0=0290fe88：437c30/437ce2→29325c的type=f0020003；437dfc从同literal取值后加67h，437e04实际发送f002006a；437e82取literal438224，437e88发送f0020099。Thumb literal按Align(PC+4,4)核地址：437c26取437e18=P，不能误读相邻437e1c。29325c将type/P/Q移至r1/r2/r3并r0=113交288906；仅凭sender参数不能判定最终payload，下面另核实际封装/分发桥。
- 本段只有静态解析及独立复核；未增加case、VM、build、Guest读写刺激或未知按键尝试，未跑tests/回归/门禁。菜单自然来源与HUD仍未完成。

### 三个候选消息的pair解包、重发与状态码来源

- 288906把P/Q写入新pair，288942完成两个word；28894c/950/954给554640的实际参数为(r0,r1,r2,r3)=(113,112,124,0)，栈上为[type,pair,0,-1]，以上数值按十六进制。554650读栈得fp=type/sl=pair，55469e/6a2/6a6构造20字节包，按+0/+4/+8/+c/+10顺序为[112,124,type,pair,0]；原r0=113保存后传3e89c2作为队列号。不能将队列号写成包+0，也不能将包+4的124误写为+10。
- 队列113消费者21c4b6经21c4ce→288998→554762取20字节包。5547ac调用ARM memcpy 4cb624，方向r1队列包→r0局部包；2889bc/c0另以LDRD/STRD仅复制pair两word至scratch026d5c7c，2889c8释放pair。P/Q所指对象没有在此整体复制；局部包+c仍是已释放pair的旧地址，不能继续按payload解引用。21c4da→21c492检查旧包+10=0后进入21ba80，下面三个已核类型使用scratch而非旧pair。此链要求正常发送/接收成功及非空pair；288998对空pair会跳过拷贝并可能留下旧scratch，不能概括所有队列113消息均具同一P/Q。
- 三个有限TBB路径为f0020003→21bca4→21bf00/3f2b82，f002006a→21bd34→21bf0a/3f2c88，f0020099→21bdd2→21bf14/3f2d56；worker入口均从scratch装r0=P/r1=Q，直接就地填Q。各自返回公共21bd7c，r1=[scratch+4]=Q、r0=[旧包+8]=原type，再21c44a→288976；后者调用554640送队列112新包[113,125,type,Q,1]。这是pair解包、处理后重发；Q指针得到静态闭合，不是原包字段124变为1。
- 队列112经2bd838→554762取包、2bd86a→2bd6c4；这三个type在2bd320前置分类未被处理，包+4=125经2bd70e/712/714到2bd798/79a→560a44，新包+10=1再560a70/90/96→55f0f4与上述handler相接。此处要求worker正常返回及队列操作成功，worker的r0返回值本身不决定公共尾分支是否转发。桥只证明同一Q被填充并提交，不证明完整所有权/生命周期协议、交接间没有其他生产者覆盖Q，或本轮实际触发这些type。
- 令a=292230最终返回、b=29233a最终返回、g=3f5742返回。f0020003的3f2b82在g==0且[P+54]!=1时直接[Q]=0；否则取a，[P+54]==1时只用a，否则取a非0优先、a==0时用b；3f2c84写[Q]。f002006a的3f2c88在g==0时写0，工作路径3f2d18取b、3f2d36写[Q]；f0020099的3f2d56在[026ce400]==0时写0，否则3f2e0c取b、3f2e46写[Q]。三worker未见直接写ffffd8e2常量；需要对应gate及返回值条件成立，不能据这些静态分支称自然码已出现。
- 292230的直接链为293a3e(r3=0)→68ad54；29233a把原r1四word包装成[2,word0..3]后调用5ae804→68ad54，两个wrapper都没有目标常量。共同68ad54按输入无符号小于6ch查TBB：base68ad60，index28h→68ae0c，LDR取literal68af44=ffffd8ee，再减ch得到ffffd8e2。同表仅index28h直达这个target，未将其推广为所有不同target返回值的唯一性证明。该已核映射对应的下一未解来源为293a3e或5ae804自然返回28h；仍未证明这些返回发生，更未闭合replacement=0f000003同步条件。
- 本段仅静态读冻结程序及复核，没有新case或额外输入，也没有扩大GPU窗、读取Guest大payload、改Guest状态或运行tests。菜单自然开/返与HUD仍未完成。

### 返回码与原厂 postboot 映射的追加收窄

- 补核497f18余下三个直接caller：49c016前49c014明确r0=0；4bc5ee前4bc5e6调用497d80，4bc5ea/ec仅在返回0时继续，途中未改r0；4bc632前4bc630明确r0=0。连同此前4f10a8/64153c/6a7c14，六个直接候选的已读局部均传0。497f18在41f21e返回0时才恢复原r0并于497f30调用421922；不把入口条件通过当作非零replacement写入证据。descriptor1300fc的原ROM copy下，026c9464对应dce528，原四字节为00000000，只证初值0。
- program的c7d948起五个16B scatter条目分别绑定原厂05_postboot1至f50000/480000、06_postboot2至13d0000/20000、07_postboot3至13f0000/7e0000、08_postboot4至1bd0000/20000、09_postboot5至1bf0000/e0000；这些是静态映射依据，不是本轮运行时内容比对。主独立核05的SHA256为c1878db5c769bb21db449193d1758815fd21f050e253386ec5e33c1af68bcfe7，07为ab09130916a852fd88667911c69bf794d2d13929ff67ab8c19104224c99096b8。fa9e08/faa65e在05内、164044e在07内，不能因越出program末f50000就停止为不可解析。
- 在05/07各自上述基址逐半字有限枚举Thumb BL/B.W到421922、490250、49048e、497eac、497f18，五项目标在两个模块均无直接编码候选；独立单条Capstone解码复核同样无命中。另逐字节查LE32地址常量421923/421922、490251/490250、49048f/49048e、497ead/497eac、497f19/497f18及event literal 0f000003，两镜像均为0命中。该阴性分别只覆盖所查直接Thumb编码与完整LE32字节常量，不排除BLX、拆分/计算地址、相对表、其他模块或不同映射，也不证明replacement/event3自然不可达。55ec86的目标分支另核literal55ef20=ffffd8dc，加6得ffffd8e2，55ecd4正好跳55ed18设置raw11(hex)，并非相邻raw9分支；该函数仍未写replacement。
- 余下06/08/09按scatter基址补同样有限扫描，上述五目标直接Thumb BL/B.W与十个完整LE32地址常量均0命中。SHA256依次为17e0410137d228d5f072d748b79ca1bce68e281910dbb4935f8ba6572fad80fa、2a2fe4bd02ad0b58a3643e252b6e3eec513447be1f37178c5a09c51049a50c91、8d54c74c4eaf5551aad10aa341bca756e1818899ae431e6ccde194d50c09b063。event完整字节在06/08无命中，09仅1c9c67d一处未对齐跨表项命中：1c9c67c的word为3e8、1c9c680为f，邻近pair为e/3e8、f/4e2、10/640、11/7d0；不能据跨项字节0300000f称event值被使用。有限Thumb PC-relative LDR枚举对精确67d及相邻对齐67c/680亦无候选，但不排计算或间接引用。主独立核模块SHA、十个LE32常量及这些表字；全部结论仍只属静态编码/完整常量边界，不排其他编码、RAM、间接或不同映射。
- 293990的入口非法条件才在2939b0置返回2：r1/r2为空，或r0==0且[r1+54]!=1。正常路径293a2c经2a7be0将[1,context]提交至[c74028]所指队列；293a30/34却从另一[c7407c]队列收消息指针，293a38/3a读其首word，293a3c跳2939b2的POP原样返回。不能把非零状态误记为改2，也不能把提交时context首字段的queue handle初值当作接收状态。
- 提交队列消费者为21af6c：literal21afd8=c74028，21af74/76接收，TBB base21af86的idx1字节9到21af98，取消息+4交293ae4；context+8为0时尾293200创建worker293192（传入Thumb指针293193）。创建前错误可经293168发送2/3/5；正常worker在原r3=0路径2931ec/ee调用293772，2931f2将返回码交293168。293168以STRD把status和0写入026ce500，再以[c7407c]为handle发送026ce500指针，闭合到接收首word。该链要求自然queue/worker成功返回，不证明本轮实际执行或共享槽未被覆盖。
- 293772在29378a调用29372a，其29376c→56209a→fa9e08的返回保存于r6；293544返回1会覆盖为55，后续等待/清理亦有提前返回门，故下级返回28并非无条件充分。fa9e08按描述符mode分三路，选定的下级callee返回状态保存到r7，faa23e恢复该值，长度立即数0x28仅用于内存拷贝而不是状态来源。令P=r1、T=[P+24]；T==1时强制mode=b，否则mode=[P+1c]。mode=b时前置检查失败固定3，成功经fbd08a（固定2或fbcfc0的0/1），正常返回包含于{0,1,2,3}，已排除28。mode!=b且T==2时经fa56b2→1020628→1011e4e，fa56b2另有固定3早退；其余经fb70be，r6仅本地0/3/20或四个算法1011154/10116ce/1011596/101105e的返回、fb5842结果buffer首word。后两类仍需追实际状态生产，不能把模块边界当作opaque终点或已证自然28。
- 另一支29233a包装P=[2,w0,w1,w2,w3]后调用5ae804。type2在H/P/O非空且w2|w3非0时，5ae8f4调用5620d4(H,w0,w1,w2,w3,&local)，此六参是值而非P字段地址；其下级faa65e返回0才于5ae918调用68a6f0(H,0,&local)，非零状态经5ae91c保存并可走5aeb36/5aeb3a公共尾原样返回。这只说明传播结构，下级必须确实能产生目标状态。
- 对这一最短候选继续跨模块核查：68a6f0尾164044e；固定实参下164044e首查1638c76，内部ffb158尾2b2d38（仅可能0/b），命中后ffb170尾2b2cbc（仅可能0/8），故c76完整集合{0,8,b}，无28。随后kind分支可返0或2；kind=0调用1638a60，其1638dcc检查资源链、140d09c→140d2f2→140dd72，完整集合{0,2}。正常返回下68a6f0集合包含于{0,2,8,b}，这条候选已排除；未把这一排除推广到5ae804所有其他下级状态入口。
- 另一有限候选5ffdbe→68a6e4→163ff5c也已跨模块核完：163ff5c参数空固定返2；调用1638c76的返回集{0,8,b}中，非零8/b会直接传播；成功后kind/input分支固定返0/2，input==1才经163b10c并必须调用1638e18映射原始状态。该映射完整有限返回集合不含28，且raw28映为38。5ffdbe另有faa70a==1时返0、w2/w3皆0时返23；调用5ffd4c可在原返回0时覆盖状态，但该函数会把68a6e8非零状态归0，成功TBB合法项保留0、越界置1，正常仅{0,1}。因此完整5ffdbe候选不产28；不把对单个下级的排除代替公共尾覆盖检查。
- 561fd8的R0返回仅{0,1}：561ff8调用faa560后POP保r0；faa560在fb5134非0时调用fb5de8后固定返1；否则102aef2返回0时保留0，非0时调用102af4e后也固定返1。但主完整复核5ae804发现其5ae9f8把r7=&sp494，5aea1c将该指针放在第7实参，5aea22交561fd8；R0仅保存为后续分支flag，不能按R0集合排除结果槽被改成28。5aeabc/ac2先把494复制至498，5aeb0a/b10再以r2=&sp498调用5ff538，随后5aeb2e/b32把498原样拷回494。主与代理独立复核5ff538没有直接写sl=r2所指槽，也未将sl或sl+8的地址作为指针传出；5ff672从sl+8加载三word后，复制成栈上descriptor交68a6ec，输出另在sp+30。因此本函数没有已见的直接状态写源或归一化；加载的数据若自身含可别名指针，下级间接改写边界未全部排除，不能据此断言槽绝无副作用。
- 561fd8的第7参具体写源已定位：faa560在fb5134非零路径将arg7继续传fb5de8；后者在1034f54返回1时从record+14取指针，再读该对象+160并写入arg7所指槽。故sp494可由`[[record+14]+160]`写入，而faa560返回1只是boolean。保留该状态还要求5aea2c所读kind不为4/9，或kind为4/9但5aea36所读global+ac字节非0；否则强置flag=0、改走68a6ec并覆盖494。字段值为28与这些门同时成立且后续正常完成，才可沿494→498→494返回28；record、字段和这些门的自然来源仍未闭合。faa560的另一gate=0路径调用102af4e但未传arg7；未据此假设其能写该槽。
- 该record表基址由1035264 literal确定为048e2d38，8槽，record=base+8+i*13a0；1034f54要求四输入word精确匹配且record+10为1或2才成功。挂接点fbaf0a把对象X写入record+14；其字段fbae4a先由第11参单字写X+160，随即fbae56从第12参复制a4字节覆盖同一字段，不能用先前STR的标量值当最终状态。fbc23a的该第12参为固定RAM0481b14c；另有已核写入fba4ec从其第12参复制a4字节到该blob，而调用链fb514c→fba458把输入结构I+78作为此指针。主独立核两函数序言栈偏移、literal及两次memcpy方向，故在这条初始化/拷贝链中，X+160取自I+78首word，而I+74的先前标量被覆盖。I+78实际取28、blob在交接间的其他更新及既述record/保留门仍未闭合，不称自然28已构造。
- 再核该输入入口：fb749e取literal fb7788=04817850，加28后经fb74a6尾调fb514c，故I=04817878、I+78=048178f0。已定位setter fb74e0在fb7518把其第9参数fp所指a4字节复制到04817850+a0（同一048178f0）；主独立核push十寄存器与栈上第五个word到fp、第9参数的对应及目标literal。该setter仅复制blob，无状态映射或28常量生产；精确缺口再转为此参数首word的构造、交接更新及上述初始化/保留门，不把这个已见setter称唯一写源。
- 5ae804的其他已定位函数返回源：type2的68a6fc→16409f2，错误c76状态、成功后161f77c→161d01e→161cfdc→140a474；其R0完整包含于{0,2,8,b,22}，140a474把底层返回归一为0/22，且caller 5ae994将该R0写sp494。type2的68a6ec→16402d2，c76错误状态直返，成功时input首字为0固定返6，否则必经1638e18映射，其有限返回集不含28；caller 5aea56/82将其R0写sp494。这些只排除对应函数R0来源，不排除它们未检查的指针写或其他候选。
- fa9e08的T==2分支细化至1011e4e的结果槽：fa56b2→1020628以输出指针作1011e4e的r3，入口将其存r6；1011fd0调用1011a24后在fd8写`[r6]=r0`。本地只有r8=0或在1011f9e设为20，非零时1011fdc覆盖状态为20；合流后的helper仍可能改该buffer，故当前只将1011a24记为首个已核状态写点，不称唯一来源或28充分条件。1012204重新加载[r6]并返回，1020628把返回存其out槽，fa56b2再保存、fa9e08合流到r7返回。缺口转为1011a24的具体producer及该槽其他后续helper是否改写。
- 1011a24本体未见直接构造状态28，令C为入口r1：1011abc调用10130de、ac4存r7；[C+b0]==a且局部descriptor的byte78（sp+a0）!=1时，1011af2优先固定返20。越过该门后，初始r7非0在1011be4原样返回；初始r7==0且[C+b8]==0才于1011b92调用1012d1e并同样保存、返回非零状态。r7==0进入尾路径后，1011c7c调用102becc；其返回非0在c88/8a直接保留，几何调整只在该返回0等条件成立时执行。102becc经102bb20的Q首word加载、保存r8后透传；102bb20在Q首word非0时跳过生产，否则可由1012d1e、102b57a或103bbee的R0写Q，不能用有限常量集合排除28。主已核上述call、STR、返回与几何调整不改r0的局部；Q的前置状态与持指针helper副作用仍未全核，不能将任何一个producer返回28写成充分条件。
- 10130de入口的G/C/U/Q/D分别为r0/r1/r2/r3/第5参，普通出口1013544返回sb（初始0），不等于每次写入Q的值。[C+16c]==a时1013188调用fba15e、318c只写Q，3192跳清理后返回sb=0；[C+16c]==b且[G+38]==1也复制缓存后返回0。其他模式的已定位状态来源为fb9fc4（10132b0首次、1013338条件重试覆盖Q；3392读Q非零后存sb，但[C+b0]==a且byte[D+78]==0会优先强制25）、fb9b5e（10134c2后非零存sb/写Q）。mode=b且非上述缓存命中时，101350a调用1039a30、非零直接保留R0返回；为0才调用1012574、写Q并读回，非零也直接返回。1013506的1c07f28返回被覆盖，不能当状态。主独立核关键call、写Q与分离返回门；本体没有已见直接构造28，不称自然28已经发生。
- 上述mode=b的两个producer又经主和独立代理闭合：1039a30的TBB输入0..7映为0/1/2/3/21/1/1/23，unsigned>=8映1，完整集合{0,1,2,3,21,23}无28；1012574空尺寸/描述指针固定2，正常调用1c07eb8后也必经该mapper，25be保存映射status、25ca恢复返回，D+88/+90的输出指针不是返回状态。因此10130de的[C+16c]==a/b两类R0皆排除28；普通模式fb9fc4/fb9b5e及指针副作用尚未全核。这里只排10130de作为producer，不能推广为整个T2路径无28，1012d1e及尾部Q其他producer仍开放。
- 对1011e4e后续helper另窄核10121b0调用的1011894：r8保存输出buffer，10118c2只把首word作为值读出交1039cd4；条件派生指针r8+3d0交100fda4，其直接读改写点100fdb4位于buffer+3f4。100fd2c从派生指针读取两组word构成本地descriptor交2d55ec，未见把原buffer基址或首word地址传出。主与独立代理均核本体及这段派生路径，未见直接覆盖状态首word；仍保留其他callee经全局/数据别名访问的边界，不推广到1011e4e全部后续helper。
- 主重新查看092的setup-date-return.png：灰色世界地图、青蓝区域及蓝点，其余画面大部黑色，没有可据此确认的HUD；PNG SHA256为520e55f4a628311b1650bde69a21c3d8a3da5ebca8e9b0b3b6373daddf9a0edc。该图像口径不改变日期链与被动短窗的既有记录。本段仍只有静态读与既有图像复看，没有新case/VM/build、Guest RAM/队列/IRQ写入或未知输入，没有运行tests/回归/check_workspace/门禁。HUD与菜单自然开/返继续未完成。

### 普通模式返回源与blob恢复回环的追加收窄

- 上述普通模式fb9b5e的R0又有限排除28：10134b6以C+15c为r1、[C+138]为r0、内部栈槽L的地址为r2调用；fb9b60将r3清0，9b62/64/66又清三个栈参，故fb9b12在9b3e必跳过5ffd4c后处理。输入+8/+c皆0时9b50返23，否则9b34调用163ff5c、9b38保存R0，9b3a/3c另把其本地输出首word写L，9b5a恢复R0返回。163ff5c的既有有限返回证明适用，其中正常算法分支必经1638e18；主与独立代理再核wrapper、跨07本体及两张TBB的全部落点，raw28仍映38。故fb9b5e R0不含28；caller非0将其写入口Q；R0为0时，fba1c2返回==1或L==1均会强置sb=25，两门皆不成立则sb仍0，不会把L任意值直接作为返回状态。此处只排该R0路径；L与入口Q不同，0且未强置25时没有该尾部写Q，仍保留Q原值/别名副作用及其他writer边界。
- fb9fc4等待门fba012固定返20；正常fba00a调用fb9e22后只清锁，经fb9fbc恢复栈、保R0返回。fb9e22在descriptor首word==1时，global selector==2可于fb9e92调用16239d8；selector==0且下一字段==a可于fb9eb0调用163ff06，两者非0都在fb9e96/ea0直接保留返回。主与独立代理按07映射核这两个新producer：共同1638c76返回集为{0,8,b}；16239d8输出空返2，成功调用140ce8c，后者140cdc6仅返0/2，正常尾140cf46必置0（140cf00的1638922 R0被丢弃）；163ff06输出空或kind不符返2，否则经既有1638a60→140d09c的0/2链。因此两新producer R0均包含于{0,2,8,b}，排28。不能据此排完整fb9fc4：fb9e22正常尾fb9f18调用fb9b6e、或fb9f2c调用fb9cb4，结果存r7，长度门可覆盖25，fb9f72恢复r7返回；两builder及其输出/别名副作用尚未闭合。本次fb9fc4分支的剩余函数返回缺口据此进一步转到这两个builder，不把下级返回等同自然执行或整个T2排除。
- fb74e0的已见直接caller又闭合为既有blob的恢复回环：fb5490内，103490a返回1后，fb55f6把内部sp+24地址作第5参交1034f54；55fc调用成功后fb5604取返回record P，要求[P+18]非0，fb560c取X=[P+14]；fb563c构造X+160，fb5642将其写[sp+10]，即fb5658调用fb74e0的第9参。setter fb74f0从入口栈第五word取fp，fb7518仍只是将fp所指a4字节复制回048178f0。配合前述048178f0→0481b14c→X+160及record挂接，这条已见调用是从匹配record对象恢复blob，未找到新的首word生产者；不能用这个循环自证初始28，也不能据05内唯一直接caller候选排除间接调用、镜像外调用或其他写源。主独立核lookup输出、caller寄存器/栈槽和setter参数；首次状态来源、交接间更新及自然匹配/保留门仍未闭合。
- 本轮仅静态读同一冻结05/07与更新笔记，无新case/VM/build/输入、Guest写入、tests/回归/check_workspace/门禁；HUD可见、菜单自然开/返及后续128 tick与独立盘复现仍未完成。

### 晚班显示恢复：回归修复与对象证据入口

- 按晚班任务书先修两处测试模拟对象，未改生产代码。CENTER owner 现在提供数值执行边界及含 tick 的真实形状状态；保留异常时按下后释放、禁止重放以及 handler 仅由目标 dispatch 启用的断言。新增恰剩 47/48 事件、局部/全局/嵌套界限及异常恢复、执行恰到界/下一次拒绝、tick 回绕后 128/129 的边界覆盖。
- 根代理复核限定 diff 并执行 `python3 -B -m unittest discover -s tools/s1_explore`：121 项，0.685 秒，OK，进程退出 0；现有 runner fixture 的临时 owner.log 仍有 ResourceWarning，不是真实 VM。源码节点提交 `4c5cb60`，仅含 test_gpu_probe.py。
- 独立只读审计重新核对 GPU-021 binary、receipt 和全部十项编译来源摘要，均匹配。090 的 verify_mapping 只证明两条 producer span，未读取目标 09fd2200 的 W/D；现有全部 W 样本均为主面。新对象授权证据仍不足，不据 arena 或目标命令推定 backing。下一轮从自然 W/D 创建及 D 释放观察到提交，再核对完整 0x28 D、对象 generation、每页目标翻译、原 G 和 producer 完整已用前缀冲突。保留冻结构建及全部旧 case；093/GPU-022 路径尚空、共享 VM 锁可独占。
- 091/092 的独立逐批比较将停画分为两条证据链：前十批 input0/input1/after SHA 完全一致、首次 swap 都为 entry21/exit23/result1；091 在所记录窗口只有十批，既无 seq11、也无设备拒绝，不能将其停画归为 batch22。092 首个额外提交为首次 CENTER 之前的 seq11/event61/tick473（CPU2、PC3d2f4e、route1/modal23f），两 lane 为 704/2624 字节、SHA 2cc251cf… / ed4e9ea7…，成功写离屏 tile0；随后继续到 seq21/event133/tick980 的地图成功发布，再于 seq22/event135/tick980 遇到 09fd2200/33792 写拒绝。日期后三张地图来自 batch21，不称 batch22 成功。
- 两例 first_scan 虽同 event28，tick/lcd 已分别为 15/1 与 41/4；seq6–10 的事件和 tick 也已不同。manifest 对应 gpu_probe.py 历史提交 42114a6 与 64c30cf，其间仅增加 menu-origin 后段及 CLI，未更改 prompt/readiness/submit/swap；新增后段不是已证实的早期 seq11 分叉原因。当前四次 quiet scan 只判输入可用，尚不证明渲染完成；保留该早期执行时序缺口，后续新 case 分别记录 last-submit 与自然 scan，不重跑旧 case。
- 新建独立盘 explore-093，冻结 GPU-021 来源及全部输入 pin 核对通过；新增只读对象入口沿用原 64 KiB headers、128 KiB streams、512 stop/step、600 秒及按键局部预算，离线七项检查通过。实际在 event141 的 CPU2/PC3d2f4e 捕获第22批后、执行该提交前结束，outcome=object_surface_submit22_before_execution，剩余 headers 57136 字节；进程和 VM 已清理。两条 lane 仍为已固定 batch22 producer，全部已观察头及 G 前后稳定。
- 093 只自然命中两个主面 D（05c56960、05c56988，各 7680000 字节/pitch6400）及一个主 W05c63310，没有覆盖目标 09fd2200 的 D/W；另见两个未知代次的 D 释放 05c56c30、05c56ca8。target_covering_D 与 mapped_D 都为空、目标逐页翻译端点数为0，因此该轮仍没有目标 mapping/所有权证明；空候选报告标记已改为 verified=false（原093保留不改，不能将其 verified=true 空循环称成功）。下一新case须先窄核 alternate/derived D 创建返回点，不能据本轮放宽 GPU。
- explore-094 沿用冻结 GPU-021 与原 600 秒/512 stop+step、64 KiB headers/128 KiB streams、128 次创建或 rebind 读取预算，补 derived/import2D/rebind 入口及出口后，9 项离线检查与全部输入 pin 通过。新盘于 event335/CPU2/PC3d2f4e 第22批执行前结束；73 次创建、18 次 rebind 入口、9 次出口、2 次 free，headers 余48536字节，终端已返回且无遗留 VM。
- 094 的 constructors[70..72] 分别在 event327/329 的 3d5166 捕到 D05c57518/05c57540，再于 event331 的 3d4f9e 捕到 D05c57568（明确 r5=05c57540/r6=0、source generation1）。三者均 generation1，raw words 为 `0 89fd2200 09fd2200 8400 180 01008201 0 0 0 0`，SHA256=e6144f29ea119b663db8df458d01c49f64d9893e75bac6bb43ea2f4d34fae419；两个 import 的 r9=0，不能把最终 DMA 当作显式 DMA 输入。证据 native-observation.json:51479/51542/51605。
- submit22 显式命令在 followup-22-1.bin offset2560 指定 09fd2200、96×88、33792字节；三个 D 全部覆盖它，headers/G 前后稳定。DMA/CPU区间分别为 [09fd2200,09fda600)/[89fd2200,89fda600)，9页双端点双alias去重共36次翻译、逐页 identity，mapping.verified=true 且非空（JSON:64849/64868/64987/65232/65259/67195）。这补齐 import/view 来源及 RAM mapping；唯一 W 仍是1600×1200主面，未观察 DPM typed owner，不据此宣称 GPU 授权、RGBA 或 HUD 成功。
- 094 还补齐093两个未知 free 的前代：05c56c30 在 event103 创建g1、119释放、121以import重用为g2；05c56ca8 在125创建g1、143释放、219以import重用为g2。目标三个D直到22无free/rebind。实现须以代次和新鲜头验证撤销发布快照，不能只按地址永久准入；GPU022将从冻结021完整源恢复并加入自然事件只读metadata及一致的有界输出/纹理验证。

### GPU022 构建审计与 095 的首个真实对象写回

- GPU022 正式构建位于 `_scratch/s1-explore/device-build-001/gpu-022/`，独立审计及根代理审计通过：44 项来源及 1036 项复用链接输入逐项匹配；相对 GPU021 的新增动态定义仅 `s1_gpu_natural_event`，没有删除导出。binary SHA256 `bcb34922da4456ff60b3b666c5dc679132544dd91446483df9d52735fece5181`，plugin `220c8e8532b802bea58d2f7c990052029023721d700bff9a480b50518f8b853e`，receipt `36a993c569fd00ad840719ac63b6daf0873026bd4adce8b332d413c63cc859b6`，已固定到 runner。保存的 precheck、receipt、lead-audit.json 为审计入口，不覆盖已有构建目录。
- 自然只读生命周期插件以 8 个固定指令点采集寄存器/代码身份，registry 限 128 对象、4096 事件、1 MiB 读取，失败使授权失效。对象输出限 16 快照/16 MiB 缓存；每个被发布目标须有新鲜完整 D 头、CPU/DMA/长度/stride 及全部 alias generation 证据，写回前后重核 G 和 D，真实 RAM 读回及 SHA 一致后才发布 RGBA。没有新推断小对象的 W owner。运行使用 `tcg,thread=single`，不声称对任意其他 vCPU RAM store 提供原子事务。
- 正式构建后全部 Python 回归 138 项 OK；严格 C registry 行为测试、object_surface_probe 的 11 项离线自检及输入校验、GPU022 runner 输入校验通过。这些检查不替代真实显示验收。
- 全新独立盘 explore-095 运行普通日期链，未复用 094、未 halt-submit22。设备 trace:18457–18460 表明 batch22 的 09fd2200/89fd2200、96×88/384、33792 字节自然渲染，1 job/441 writes，写回 SHA `f644374b89c728784b6671ec607f160ad938fd11660a204e43d83a73801feaf9`；runner 在 event125 的停止读回验证相同 SHA。该证据证明对象发布，不证明屏幕合成或 HUD。
- 紧接 batch23，trace:18471–18479 已记录两条输入 lane 摘要，但提交 `ok=0`、`failed=1/skipped=0/reject=0`，GPU 进入 fault；本轮没有清 fault、伪 IRQ 或注入画面。既有 runner 未在此停下，继续完成日期状态链并错误给出 `gpu_date_confirmation_128_scan_ticks_observed`。该 outcome 不作为成功验收，原始报告保留，SHA256 `fc3aef12c6eb685fa260b91f3a6639dfb027f366ddc906e76d84394482675d62`。
- 根代理查看三份实际 PNG：edit/submitted/return 在 event338/415/472 读取，但 RGBA SHA 全为 `3dc5174c2ed9fb042246f0249415a19b1f0a4795a46c89e9986be1438d922773`，PNG SHA 全为 `520e55f4a628311b1650bde69a21c3d8a3da5ebca8e9b0b3b6373daddf9a0edc`，均为旧地图，无可确认 HUD。日期返回 event472 后仅 12 条不同原始 scan ticks，既有汇总错误纳入历史 tick，不能称 128 完成；本轮也未打开/返回菜单。自有 QEMU 已清理、终端返回 prompt，旧 case 不续跑。
- 下一步先让 runner 在已观察 GPU fault 后立即拒绝并修正返回后计数，再用全新 case 只读截获 batch23 自然提交及有界 producer spans，定位实际拒绝；不凭 arena/对象发布推定 HUD，也不以三份旧图或被动菜单短窗验收晚班目标。

### GPU023 只读诊断与 098 的 batch23 拒绝定位

- 已修正 GPU022 runner：每次执行前后核对设备 fault，故障后禁止继续执行或读图；返回后的计数仅接纳严格晚于返回边界、当前身份验证 scan 的不同 raw tick。143 项 Python 回归通过。独立 capture runner 在全新 097 的自然 submit23 入口保存 448/2752 字节 producer，未执行该提交，自有 QEMU 正常退出；两条 SHA 与 095 一致。离线解码排除已用字段缺失、路径/矩阵/布局及预算问题，尚不能据此认定 runtime 成功。
- 独立 GPU023 沿用冻结 GPU022 的三条 compile 和 link 配方，只加入 batch23 首次失败及缓存对象 metadata 日志，不改变授权、generation、IRQ 或发布条件。构建与独立构建后审计通过：63 source SHA、44 parent provenance/archive、13 production inputs、1036 reused link inputs；全部 669 项动态符号与父构建一致。binary SHA256 `b60a5bd19a810d4289819fc3fe89a4e54c407a733fecfcc0948946a5a51da0bf`，receipt `6f4b28118b59ce9b575ce55c4cfd0ed5414be9f102a1daa5bc59d15a904113bd`，plugin 仍为 `220c8e8532b802bea58d2f7c990052029023721d700bff9a480b50518f8b853e`。该审计固定父配方和明确生产输入，不宣称所有系统/间接 header 都已 hermetic 封存。
- 全新独立盘 098 沿普通 CENTER/ADC2/RTC/region/date 流程，在 event131 捕获相同 submit23 后实际执行；event133 发现 GPU fault，立即保存并退出，没有后续图像/日期/MENU 成功声明。owned QEMU returncode=-9，终端已回到 prompt；旧 case 不续跑。诊断报告 `batch23_execution.complete=false/health=failed/published=false`，实际 trace SHA256 `4730e814c5e10e27d589a5f5c4da8595610b55150eb77a4eb415c069b83aea20`。
- 098 trace:19511 再次确认 batch22 对 09fd2200 的真实写回，SHA `f644374b89c728784b6671ec607f160ad938fd11660a204e43d83a73801feaf9`。trace:19520–19523 表明发布时 D05c57568/gen82 已自然 release，再以 import2D/gen85 复用为相邻 DMA09fda600；原 D05c57518/gen80 与 D05c57540/gen81 仍 live、submit fresh、完整40字节头一致且指向09fd2200。trace:19531–19538 精确定位首拒绝为 `texture_range`：缓存 valid=0、poisoned=0，随后 job result=2/fault。这证明描述符代次变化触发失效；尚不能单凭剩余两个 D 推断底层存储拥有权或放宽生命周期规则。下一步解析 release/import/derived 的真实 storage/free 语义后选择最小修复。

### GPU024 非持有 derived 视图退休修复（099 已越过 batch23，首停 batch26）

- 两次独立静态核对确认原厂 `3d5288` release 在 flags=`01008201` 时，bit25=0 跳过引用链、bit24=1 跳过 backing-storage free，只释放描述符；derived 复制 CPU/DMA/bytes/stride，设置 bit24，并清零 D+0/+18/+1c/+20/+24。098 现场对应指令字节与固定原厂 program 一致。这只证明该特定视图的释放语义，不证明 import 是 allocation owner，也不把 D+20 解释为 parent。
- GPU024 对符合上述精确布局、零 offset、已知同代 source 的 derived release 在执行前重读完整 D40；设备再重读另一个原始 active source 的 D40，沿用身份映射与累计预算并要求 raw/submit/layout 相同。描述符仍失效，缓存只记录退休事件与原 source 依赖，原 generation 不刷新；依赖 source 不能再退休，slot 重用重叠、新 alias、重复 release/rebind、未知或预算 poison 均拒绝，不恢复已失效缓存。
- 冻结生产 SHA256：`s1_gpu.c`=`b695e7f20f9636cf6c3cf54b22865ff1fc049ea8fc041a0bb202e4092549e8b7`，`s1_gpu_objects.h`=`239238579d6093a63eda50df2632a34d5453360d9be5de8e8d7b1a09acb2cb2e`。严格实际 C 函数测试与独立设备审查通过；lead 复验全部 Python 回归 147 tests OK。图像单元测试的 span gate 是 stub，不能替代生产 range/VM 验收。
- GPU024 配方 SHA256 `88ff3a2bf090458cff59111ced7bf9a5ec0035572566e9757b9422ff63ede6f8`；只读输入审计与真实构建 exit0。binary SHA256 `91e8e0feeb9b065e77893576866453c7dab4f6788070a72e56ea4f8b041f4093`，receipt `24bdb5563f0a263e5c85288d61d22b92e2ce759fd39e354f3d3518f8a3c4e9ad`。lead 重算 82 source pins 与 1036 reused inputs，plugin/dynamic-list 沿用 GPU023，669 动态符号名称及接口属性相同；唯一自然事件函数代码长度随实现变化。parser 保留 1776 CRLF、无 bare LF。尚未运行 GPU024，不能声称 batch23、日期、HUD 或 MENU 通过。
- runner 修复将 consumer 与 trace 中更早且 batch 更小的最新同 DMA publication 匹配，要求 bytes/layout/SHA 全等；任何中间重叠 target 写入即拒绝，包括未成功发布的写入。固定 `gpu_probe.py` SHA256=`b61cde48efa59e41a046d12b04d05394df3761e1b5cab7080d70224e4d1421c9`。旧 GPU023 诊断脚本及其历史 pins 保持不变。
- MENU 仍无自然硬件到 `0f000003/action4` 的闭合证据。重核 Thumb literal 对齐后更正：CENTER 的 `49053e` 读取 `49060c`，系统 event 是 `0f03002d`；`490610=0f01000d` 属于另一条加载，不能混用。
- GPU024 全新 case `explore-099` 真实运行已越过 GPU023/098 的 batch23 range 拒绝：batch22 09fd2200、96×88、stride384、33792B 纹理发布SHA=`f644374b89c728784b6671ec607f160ad938fd11660a204e43d83a73801feaf9`；derived gen82 在 seq109 以精确 non-owning view 规则退休；batch23 于 trace event131 消费 batch22 同 SHA，写8448、设备 denials=0/object_rejected=0 并发布主面，guest-23 全屏摘要=`59dd5a961432673df6f41de68b9b9b3431fc262973f0f44aac06c90bcafc46b0`。batch24 发布离屏 DMA09fda600、同布局，432 writes，SHA=`849bc25eee3c572d167b633e515f4e90c9e544c3d7254b2b0e56dd01c1d3b1ac`；batch25 消费该新发布并写26664，发布主面，guest-25摘要=`73766699c415cd50f40ce97db4ec3a6cb7e34594ae59f265bd9798f1d0343112`。这证明生产对象回收修复和跨批消费者恢复工作，但纹理消费不等于合成画面/菜单/HUD验收。
- 099 在 batch26 目标 DMA09fe2a00、CPU89fe2a00、48×32、stride192、6144B 时 trace line18506/event137 出现 `S1_GPU fault reject=0 failed=0 skipped=1`；观察器立即停止，未继续取故障后的 RAM。此前只有 batch22/24 surface PNG 和 batch21/23/25主面帧，未进入自然日期编辑、提交、确认；099 不能算完整通过。disk 初始SHA=`ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`，trace SHA=`76b3febd264167a583a6f72677a72d14d48960ee755145d5dca5228e4655c05f`。完整离线回归 156 tests PASS。
- MENU 硬件静态追踪新找到 GPIO 输入包候选：7f081c4c、7f082c3c、7f081000 bit4 和 7f081808/7f080410 bit4 可通过固定 scan dispatcher 变为 message 字段；扫描包到 message 的若干位复制已闭合。但尚无这些字段进入 MENU 的业务消费者证据，亦无自然 event `0f000003`/action4 链，不能据此施加输入或宣称菜单路径。
- 099 完整复现入口：通过受信任的私有命名空间运行 `sudo --preserve-env=WSL_DISTRO_NAME bash tools/s1_baseline/run-in-ext4.sh --as-user python3 -B tools/s1_explore/gpu024_probe.py --case explore-099`；该旧号仅作记录，后续必须选下一个空号。默认 event-cap512/total-seconds600，输入检查使用普通用户 `python3 -B tools/s1_explore/gpu024_probe.py --check-inputs`，156项回归命令 `python3 -B -m unittest discover -s tools/s1_explore -p 'test*.py'`。源代码提交不等于裸 checkout 可独立重建：022→024 配方及 pin 测试依赖现场忽略目录中的冻结 receipts/stage、SDK/QEMU 与1036复用链接输入；未封装所有间接系统 headers。
- 后续 MENU 只读审计收束：026d1818 的已证来源是通信回调2e9d6c对首字节15、len2/3回复的缓存026d9ef4，经2ea348复制；接口实体身份/对端采样未证，不可命名本地 MENU 矩阵。转换后的物理消息00124001从2bd320直达403c12；src+1b→message+38.bit4的消费者401e38做配置同步并可能发event2/keye3，仍未证明event3/action4。2e1990在调用554640后无条件返回1，调用者success不能证明消息已成功转发。两审计均未VM或试加GPIO/通信输入。

### 100 的 batch26 执行前双 lane 捕获

- 独立 `batch26_probe.py` 继承冻结 GPU024 普通 flow，在自然 CPU2/event137 的 submit26 入口一次性保存 geometry704B 与 pixel2944B，共3648B；共享 stream 预算从48704减到45056。完整 descriptor/G/producer、当前停止/寄存器及逐页 mapping 前后核对通过。捕获前设置禁止执行 latch，成功/失败均不再 step/continue，未执行 batch26。13 项专用测试通过，与 GPU024 runner 合跑22项通过，170项实际输入 pins 全匹配。
- 新盘 `explore-100` 的 manifest 明确 disk_copy_verified=true，初始 SHA256=`ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`。`followup-26-0.bin` SHA256=`de945a55ccf1e1a76b2cc0c6ab1f0e40c7deba9b19743ffc216fe32666b90579`，`followup-26-1.bin`=`40b8bf30297378c05f461064f1f86261dfc413ef86a1f2e24362da861a499530`，两者均匹配099设备trace。observation SHA256=`442791f0593d27e9a8a801a5e6a19cf0515dd1b6a98066ae3dc3d8b82f8a756f`，trace=`9a84d2d507dd8ef5066f0a23951dab087a2afeafd1f9c252ec4d1af6a7c9f4a1`；outcome=batch26_streams_captured_before_execution，无顶层error。
- owned_qemu_returncode=-9 保留。静态核对 `_scratch/qarm.py` 的 `QemuArm.__exit__`：QMP quit 异常被吞，随后若 poll 仍空则立即 kill；没有正常退出等待，因此本次返回码不能单独证明QMP超时或guest崩溃。未保存quit应答，具体分支未知。根代理已核对manifest记录PID395329不存在、vm.lock可独占、终端返回prompt；不改100原始报告，也不续跑旧号。下个新号101。
- 独立双lane解码找到2个geometry/2个pixel launches，job1 launch offsets456/2560；首个明确不支持路径包位于geometry offset444，head=`2b0d0000`，结构层接受3words，当前 `dmp_path_edges` allowlist不包含它。此前job1 flags/selector/paint/target/clip与stroke radius/affine条件均由本batch字节满足；后续runtime range/work gates尚未到达，不据离线解码宣称渲染成功。正在独立核对该opcode原厂语义后确定最小生产修复；GPU024冻结不变，日期/HUD/MENU/返回后128tick及第二独立盘仍待完成。
- MENU审计补充：4036e4只由packet+4.bit4触发，49053c清r1/r2后以event0f03002d尾跳49be76，预期LR4036e9，不能记为MENU。物理消费者可进入490250的若干路径已确认，但action为12/6/7/4d/55等，不能据直接xref否定间接生产者。4213a2→51bfc4中raw11转换为4，42154e/42159e仅在global026c9464非零时经42284c构造replacement事件；自然物理消息到该转换及global事件的因果链仍未闭合。后续优先被动观察49be76的(event0f000003,action4)与490250(action4)，不凭候选名字尝试输入。

### GPU025：原厂退化 join 的精确方向提示与隔离构建

- 使用同一固定 program SHA256 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06` 静态核实：4d2844正常退出返回0，失败/退化join返回8；4d30ca与5作OR，因而产生05或0d。GPU025只增加精确head `2b0d0000` 作为不推进centerline的辅助方向提示，不扩展其他flag组合。现有bevel近似仍保留，未建立硬件像素等价；100中先行的2c不是0d之后的fallback。
- 生产parser从冻结024 SHA `a244b26846a731b1c8ff5283ecff57fae52ea3a04a53878bf14f58b95729d4ce` 变为 `a406d05a115e8ecf7dead539a84c8aaa4c0da0da60adf168c687ba2b383dd63a`。`gpu025-parser-overlay.json` 保存精确两处字节替换，含CRLF（1776→1781行）；nested仓库含其他历史修改，未合并提交它们。真实生产C连续parser前缀及真实header编译的9项测试通过，覆盖100真实fixture、输出边、centerline不推进，以及未知组合/fill/非有限值/缺move/截断拒绝；不将这些测试称为整批设备渲染验证。
- `build_gpu025.py` 从冻结024精确派生，保留插件与链接输入。attempt001编译/链接后因把669个全部命名动态符号误当definition而拒绝，原产物及失败recipe归档为 `gpu-025-failed-001/` 与对应sources，无成功receipt。修正审计后attempt002成功：新binary SHA `885d22aa5dd108a49757d838fba3efd397250ebb9bb30a32bf92f52d2c0b7a15`，receipt SHA `1c7dd6b60da0cc4fb5203a82c9f87a45baeb86177428ce7b49f018115c226bf8`，recipe SHA `562beb096d20f37b9d0ddf143deb5b7164ef2b94df8c620dcab53efc2b65bc92`。
- 独立只读审计重新哈希1223个独立文件：98个精确source、82个冻结parent输入、13个production输入中仅parser变化、1036个复用链接输入与parent一致。14处argv路径重命名分布3/3/3/5，三次compile与一次link的cwd/env一致。动态符号63个definition与606个UNDimport均与parent的名字/size/type/bind/visibility/sectionkind/版本一致，仅忽略地址及数字section编号；未新增导出或改插件。
- 普通 `gpu025_probe.py` 固定上述3个最终SHA并验证parent链；保留512events/600seconds及既有CENTER/ADC2/日期门禁，关闭menu-origin短窗。path9、build20、probe11及其他探索回归合计209项通过（无skip），日志 `_scratch/s1-explore/gpu025-explore-tests.log`。旧Standalone HostCoreTests的编译失败不计PASS。全仓旧HEAD 1f27ead门禁仍FAIL（599 ran、481 pass、8 fail、103 error、48 skip），不能用探索测试替代全仓结果。

### explore-101：按下前扫描节奏门禁自然停止

- 使用GPU025和全新盘执行普通日期链，最终outcome=`stopped_on_bound_or_unknown`，error=`unsafe CENTER pre-press scan cadence or state`，末event107，自有QEMU返回0。边沿只有event107 `released=true`，没有产生CENTER按下。trace未见GPU fault，已发布前5批，尚未到batch26；读回图仍为原厂时区提示，不能宣称025已修复实机型batch26或日期/HUD。
- 初始readiness events89/91/93/95的scan ticks540/575/615/646通过；随后保持released的两组三元为97S716/99C744/101S775和103S803/105C847/107S877。末4按当前 `quiet_scans` 只抽scan计算：775→803=28，803→877=74>64。末4页面prompt_ready均true，GPIO16/raw0/logical0，recent8全scan/complete，events连续+2且最新event107匹配；独立复核确认仅cadence拒绝。不以C847→S877=30替代真正scan跨度，也不沿用初始readiness。
- 报告SHA `8f0f7977dcc3bd25ec14e795c608b297328639a6a76ca19036fcbcc5411f1d21`，manifest SHA `f249a95e4ba787040d43b0fbc0e995e9a4e983f3540bc535b4a394b8f6226420`，trace SHA `ab1ec6be0718376831d33bbad9aafa2938f60640aa01ff46f5bdef58c8b3afdc`。旧case不续跑、不改记录。已核manifest PID不存在、共享锁可独占，102不存在后，以相同未改代码/未放宽64上限启动全新explore-102；其结果待归档。MENU静态自然来源仍在独立追踪，不尝试无证据按键。

### explore-102：batch26通过，下一拒绝为batch28

- 相同GPU025普通runner/未变更输入门禁，以全新盘启动；CENTER真实边沿event107按下、121释放。最终event141的GPU health检查报告trace行20926 `fault reject=0 failed=0 skipped=1`，outcome=`stopped_on_bound_or_unknown`，自有QEMU正常退出0。没有clear fault或续跑；后续RAM不作新鲜像素证据。
- trace20855–20865的batch26 geometry704B/pixel2944B，两个input SHA与100冻结流完全一致（de945a55…、40b8bf30…）。成功发布target09fe2a00/cpu89fe2a00、48×32/stride192、6144B，jobs2/writes480，object SHA `d1f85ada42f1b373ab4e2987a13ad68fb4faa75ea41e1dea9183dacea64515a8`，正常IRQ。batch27自然读取该对象并发布窗口，writes578，窗口SHA `5c31e435f92573c2cc91428e1f8c38bf8bdb34b0369411cabb69bbc663a9ea33`；实际读取guest-27 PNG为欧洲时区地图及箭头。
- 下一处故障为batch28：geometry5056B、pixel2944B，input SHA `7a691dc5e6571786bd5024b5f1d6167a0da78525addac7cded297cefc26d0fdf` / `780e872d1613ac5951f1b2592894b10ec4f9e2c2399ceb2c6a8ef72556fccbba`；target09fe4200/cpu89fe4200、112×72/stride448、32256B，before SHA `47a22accc6fb0aedaf4a5cf8014bdd569ead0efad399fdb8de134235e7c9bb10` 后skipped=1。此case没有预执行捕获该流，不能凭skipped推断具体opcode；需要全新case的只读submit28捕获，保留现有界限。
- 102报告SHA `eb4b64008bf0738e0202a75f1d8208e2bc70bc49d607a34f5dad08b76e80c55b`，manifest SHA `d9920a54e5f4ec8348fb8f17e69233cb772184d596255ca6abb592e7131c8c44`，trace SHA `14f169329095bb8d6dd3b88c8158d1e1c2276458abea9811700008842286fbc5`。025跨过26的结论限定为相同输入流在当前模型的这一次自然执行；日期编辑/提交/确认、HUD、自然MENU往返及第二新盘复现仍未完成。

### d26b794 提交后检查与下一取证边界

- GPU025工具/覆盖层/测试及101–102记录共7文件已本地提交 `d26b794`，未push，未提交nested混合修改。提交后执行 `python3 -B lumix-s1-mod/s1_verify_repo.py --all --json --luminol /home/qh7574/projects/S1/_scratch/upstream/Luminol --key-file /home/qh7574/projects/S1/_scratch/s1-explore/no-key-provided`，原始输出为 `_scratch/s1-explore/repo-gate-d26b794.json`，exit1/FAIL：45 suites，599 ran/481 passed/8 failed/103 errors/48 skipped。该key参数特意指向不存在文件，密钥扫描明确SKIPPED_NO_KEY_FILE，不能计PASS。Luminol实际9a2fce7不等于门禁要求626d372；nested工作树diff-check、27个已跟踪firmware路径、文档链接及registry检查另有失败。测试失败的具体原因需独立诊断，不以汇总数字断言均为路径问题，也不以209项探索测试覆盖这些失败。
- 独立只读审计 `_scratch/s1-explore/batch28-analysis/report.md`：skipped只由实际C的DMP_UNSUPPORTED分支累计，pair在publish之前拒绝；不能从一条target日志确定具体路径head或排除其他job的前置失败。102中已有payload均不覆盖batch28所需区间；下个新盘必须在自然CPU2 submit28入口捕获两lane，共8000B。若离线重放，须考虑masked bank write及跨batch状态，不能默认全零bank就能复现skip。102 PID411645已不存在、vm.lock已可独占释放，检查时explore-103不存在。
- MENU补充仅为静态证据，详见 `_scratch/s1-explore/menu-physical-101-static/HANDOFF.md`：默认packet bit13经slot14可发event2/arg52、10052、20052（有状态门控及key2e覆盖）；另有动态资格门控旁路，经3ff934将r4覆写常量178后，490250(55,14)自然构造event0f000003/action55/arg14。不能把此旁路写作action4/raw11。403c12复制长度为0x54字节；事件路由有预消费者及precheck分流。尚无完整MENU到目标action4或可用宿主物理输入来源证明，不据此试加输入。
- 门禁代表诊断已完成于 `_scratch/s1-explore/gate-diagnosis-d26b794/diagnosis.md`，SHA `66008c32995b573ccd058a58e5a483fc51a9fc577646ad314b9388927ec0a02b`。仅复跑两个纯生成fixture离线suite：test_audio_budget 13/10pass/3errors及test_calib_analysis 13/12pass/1failure，均明确缺少ffmpeg，和原gate计数一致。五个SDK pinned JSON的HEAD原始字节匹配固定摘要，当前均CRLF；仅在内存CRLF→LF后逐字节等于HEAD，未改注册表/摘要/换行。剩余7 failures+100 errors未复现定因，capstone4/要求5、旧默认路径、Luminol版本仅保留静态线索。

### explore-103：batch28捕获器验证与CENTER前安全停止

- 新增独立 `batch28_probe.py`（SHA `317ebdd086d55d6b999e87bcc7bd609f8477960af3e99c60eb355f853208bae3`）及15项离线测试，继承GPU025、固定102的packet/descriptor/G/link/producer与两lane输入摘要。仅在自然CPU2 submit28入口使用原verify_mapping保存5056+2944=8000B；任何捕获尝试后禁止执行/重复捕获，成功也在submit前退出。原128KiB预算、512 events/600s不变。测试与input-check通过，完整探索回归224 PASS/6.633s，日志 `_scratch/s1-explore/batch28-explore-tests.log`；没有把synthetic fixture称为真实payload回放。
- 独立新盘103复制SHA核验通过，PID418417，原CENTER门禁自然拒绝，未到submit28、没有保存payload。初始四scan `(83,503),(85,528),(87,554),(89,581)` 合格；释放完整序列 `(91,S,606),(93,C,634),(95,S,662),(97,S,697),(99,C,747),(101,S,778)` 后，末四scan间隔697→778为81，超过原64。只有event101 released=true，未按下。不得用C747补作scan或放宽阈值。
- 103 observation SHA `592e631f7b94e1acd783bb61220d11e3c9fddf8c54d6335f97ef2c923289ec11`，manifest `25851080a7b93815ff6e1d50f1f1a47b2c6c8a32d4696dabb5e0d0640f25bf63`，trace `97c3a7d468a5a224d764ca16686491220d941a58b482241267f1f427127e666a`。清理记录owned_qemu_returncode=-9，不能解释为guest崩溃；原PID已消失、锁可独占释放。103永久停止，不复用；检查时104尚不存在。后续仅考虑低电平前有界完整三元组重采样，保留原pair/拒绝窗口、原Stop.start及事件/时间预算，不重置或抹去失败样本。

### 12月17日：追加采样设计审查与MENU输入缺口

- decoder 9项、batch28捕获器15项及其 `--check-inputs` 串联后台检查已完成exit0；当时尚无新盘的真实batch28 payload（explore-104后续捕获详见下文）。再次只读运行v20自检通过（923 inputs、514 sources、45 archive-external、930 distinct files）。全仓gate的FAIL结论不变。
- 独立审查发现旧 `ScanStops._seek_release(expected)` 会在graphics停点调用frames/ui_graphics后继续，graphics并不加入ui_stops。新增wrapper已在真实 `until`/`step` 返回后、调用frames/ui_graphics/继续执行前拒绝该graphics首停；首个其他未知`until` PC同样拒绝。
- 新静态汇总 `_scratch/s1-explore/menu-physical-101-static/HOST-INPUT-STATIC.md` 指出GPU025冻结板级模型的ADC0.5结果寄存器为 `0x7f030028`，共享 `s1-key-inputs-idle` 的4095/0同时影响其他ADC/GPIO，不能作为独立MENU按键。后续只读补证 `_scratch/s1-explore/menu-physical-101-static/MENU-CHAIN-SUPPLEMENT.md` 闭合原ROM copy descriptor→RAM ADC指针表→channel5 scan buffer偏移→scan `0x200`→raw bit13 (`0x2000`) 链，独立代理复核通过。此为静态初始化/代码链，不证明运行时UI打开；GPU025仍无独立ADC0.5 property，Escape也无MENU映射证据。文档中的Thumb返回LR算术已核正为`0x13009f`→CMP `0x13009e`。
- 完成独立 `batch28_resample_probe.py`（SHA `d83ceedc73d8ffdf57cec93831c9b019bff255271b4e1fef7a4448dd7f90c2d9`）及19项测试（test SHA `c20bb24eaf5cca8c5e0bd8b3441345ed6402cb5236ed65630692cc3d94ebf26c`）。仅prompt按低前首次调用可追加，最多4完整三元组，原失败pair尾tick锚定128上限；原start/cap/deadline不变，事件界取既有更紧限制，逐停ready/released检查，任何graphics首停在frames/ui_graphics之前拒绝。保留原pair/窗口/拒绝，释放pair滚动更新且锚点固定；最终仍经原CheckedCenter的64tick/末8事件/低边门禁。独立最终代码审查GO，根代理集成复跑128项probe测试及 `--check-inputs` 均exit0，日志 `_scratch/s1-explore/batch28-resample-final-checks.log`。未放宽冻结文件或生产。
- MENU后续补充 `_scratch/s1-explore/menu-physical-101-static/MENU-CHAIN-SUPPLEMENT.md` 静态闭合上述两张表：copy descriptor `1300fc={db50c4,026b0000,40f3c,1300c4}` 将ROM表复制至RAM；ADC0.5表项 `026d6e98→7f030028`，12项非空使第6半字落入scanner buffer `02a6acce`；raw映射entry11 `026d7bdc={200,2000}`。根代理独立核固定image SHA及descriptor/表项字节，独立复核确认handler/scanner/raw-store全链，无静态阻断。此为静态初始化链，尚未测得运行时MENU打开，也未实现独立输入property；共享idle及Escape限制不变。
- 本地提交 `8d411fc`（在 `d26b794` 上）仅含新batch28捕获与安全重采样工具/测试及进度更新，未push。独立复核菜单静态补充的descriptor dispatch/copy handler/scanner/raw-store全链，无静态阻断，仅修正文档LR算术。

### explore-104：自然batch28捕获并离线识别首拒绝

- 104全新盘seed复制验证通过；修复后新增wrapper的128项探索probe测试及`--check-inputs`均exit0。使用冻结GPU025自然运行，prompt释放重采样首窗口通过（anchor tick687、无追加triples），自然CENTER低边event107、released event121。自然到submit28时在执行前保存两个lane 5056+2944=8000B，hash分别`7a691dc5e6571786bd5024b5f1d6167a0da78525addac7cded297cefc26d0fdf`与`780e872d1613ac5951f1b2592894b10ec4f9e2c2399ceb2c6a8ef72556fccbba`，匹配已知102设备trace pins；`stopped_before_execution=true`，预算余40704。未执行GPU batch28、无像素/产物结论。case outcome=`batch28_streams_captured_before_execution`，observation SHA `a37436383cd8856d13d3d1d0e24ae4b101f7e888d62920a37be3786c1b24ee61`，manifest SHA `ad51d7817cc9cec329d43d82034a1a6cb2558599b6cf3017758776c8c6953741`，trace SHA `33924de4090f9706a16e9fcb9e8adbadbc4b274d33e79925761d87e0144790a8`。owned PID425361已消失，VM锁可独占，case永久封存。
- 仅离线、匹配reference28的decoder在job1确认首个可证返回为GPU025 parser `path_edges` unsupported（parser line387），geometry offset396，opcode head `310c0000`；前置packet与两条edges通过。不能被job2后续拒绝覆盖。两job raster初始bank/写入状态仍为`inherited_unknown`，不得据此称dry-run最终可通过、raster成功或像素等价。解码产物 `_scratch/s1-explore/batch28-analysis/explore-104-decoded.json`；待静态核原厂opcode语义，再决定是否设计最小GPU026改动，不能再执行104。

### GPU026：精确 cubic 扩展与构建前核验

- 原厂静态证据 `_scratch/s1-explore/batch28-analysis/explore-104-cubic-proof.txt`（SHA `80c31f1e0b7afc36340e8054f3c695f1b95d8faae11d473d8831a6cc0482a21f`）闭合 `4d301e/4d302c→4d15e6→42e4b6`：semantic `0xc`选择六个坐标word，token `0x11`与flags `0xc`经writer生成精确`310c0000`。104捕获42个此head均为7 words。根代理独立核原program SHA及三个相关指令窗口；这是支持现有16段曲线/bevel近似的依据，不是硬件像素等价证明。
- live parser仅增加两行说明及精确`310c0000`→points=3，CRLF1781→1783、SHA `a406d05a115e8ecf7dead539a84c8aaa4c0da0da60adf168c687ba2b383dd63a`→`800759b01741c214ec8420e13757972c86c7d738b18185e53338cab4a54096f1`。`gpu026-parser-overlay.json`保存可重放的精确字节改动；冻结025源/二进制/回执未改，不提交nested混合修改。未知flags及fill拒绝保持；历史025测试改为核冻结025源。
- 新增GPU026真实C解析测试及独立构建配方/测试。根代理和独立review分别运行39项（17 C路径+22 builder），全部PASS，无skip；已使用实际捕获float24 matrix `406c17/ c06bbc/4510cd/3f0000`。覆盖六坐标、endpoint与后续line、初始move、非有限数、28字节arity/所有非空截断、未知flags/fill拒绝、104真实路径及父readelf库存。独立review GO，无范围内阻断。真实C prefix SHA `7d85d475ea444da32ff4db984c31ea2f96487cdb528f7b085546a9aafc79a375`。
- 根代理只读`build_gpu026.py --check-inputs` exit0（`_scratch/s1-explore/gpu026-check-inputs.json`）：98父输入、13 production源、1036 reused link inputs、4条命令/14个路径改名均通过；唯一overlay为parser。父025 binary/receipt固定`885d22aa…`/`1c7dd6b6…`，board/VIN/device/plugin/dynamic-list保持；实际构建还需验证完整63 definitions+606 imports属性相等。此节点尚未构建026、无新VM、无整批或渲染成功结论。全仓gate此前FAIL仍有效，提交后另行重跑记录。
- 六文件范围已本地提交`9ffeafa`。提交后全仓门禁`repo-gate-9ffeafa.json`仍exit1/FAIL：45 suites，599 ran/481 passed/8 failed/103 errors/48 skipped，与上次计数相同；hygiene、links、registries仍FAIL，key扫描SKIPPED_NO_KEY_FILE，不能写作全仓回归通过。
- 非TTY的`sudo -n`入口在执行构建前报需密码，未创建输出。已核026配方及输入全为原生路径、无`/mnt`或`/root`引用，随后以普通用户直接构建成功，日志`_scratch/s1-explore/gpu026-build-native.log`。独立审计实际产物GO：114源、98父冻结源及98归档副本、13 production copies、1036 reused link inputs、4条编译链接+2次readelf均一致；63 definitions+606 imports的size/type/binding/visibility/section kind/version全部相等。根代理另重算114源/1036link及binary摘要通过。GPU026 binary SHA `44190ff18179b47035eb4067b8ec214eb255ae6fe5c934c5078090468f0e5d67`，receipt SHA `42272b72494e44c08d7fe7986139d0ff201c44eca77c2c8bea1652158d2d1f3a`，recipe SHA `f82895818ce3df5fb279e72f4f7936c1711a7cbb33ab92a3a3447d5d5ae9ab1a`。冻结025完整性未变。可见终端既有sudo凭据仍有效，后续VM仍通过私有挂载入口；尚未启动026新盘。
- 新增独立`gpu026_probe.py`普通日期运行器及18项测试：直接包装冻结026，保留025完整输入审计和普通GPUObserver，仅复用首提示ResampledCenter类，不调用捕获runner configure。实际输入检查389 pins通过，64tick cadence/512events/600secs及fault-before-execute/pixels门禁保持；原有RTC外部lens-release fixture保持，无新MENU输入。runner SHA `648230315896726e0ff19823ae8324ff429de049259a3818f4f13a775ee2c967`，test SHA `2cdd2422f491836618d4eb4d6d1c5d711c09b82e09ed0f1f64fe2886876f7e8c`。根代理合并102项全PASS（无skip，6.047s），独立review另37/37 PASS并实际check-inputs，结论GO。105尚未分配；测试通过不等于自然submit28/日期/HUD/MENU通过。
- MENU候选接口只读设计保存在`_scratch/s1-explore/menu-physical-101-static/MENU-INPUT-GPU027-DESIGN.md`（SHA `accc5bd9c68fea7965a46725c84e1bbd63069f02429cf99f59215868fa3096f3`）。026无独立ADC0.5输入；下一代候选仅在既有idle profile/自然转换中采新12bit pin，默认4095、idle=false保持兼容，以conversion→guest halfword→debounce accepted→raw→自然UI逐层观测。尚未实施或证明MENU；需先看026新盘结果。
- 三文件运行器节点已提交`b0c3a77`。提交后全仓gate仍FAIL，599 ran/481 passed/8 failed/103 errors/48 skipped，hygiene/links/registries仍FAIL（`repo-gate-b0c3a77.json`）；定向102测试通过不能代替此结论。
- 全新`explore-105`以冻结026经私有挂载入口运行，fresh disk摘要核验通过，151 events后在trace19449触发`S1_GPU fault reject=0 failed=0 skipped=0`并停止，永久封存不恢复。PID435098已不存在、VM锁空闲。29条ui_graphics对应当前可见submit序列至32；精确trace19396/19435证明batch30/31发布，19441–19449是batch32输入后失败，尚未证明具体拒绝门。只读图`guest-27-89411800.png`到`guest-31-89411800.png`显示地图自然增加日光/时钟图标及Set按钮；没有日期阶段、HUD、MENU或故障后新帧结论。
- 105核心证据SHA：`native-observation.json`（1546786B）`de9f8857161e55f6ee9cf91477164af94f108397028c18da0ad27f621e4a0915`；`native-manifest.json`（176702B）`7bcd211d143e6a2f8cdd19319a5e811e40dbb34cdf1651765b4512c3c0c97efc`；`vm/qemu-trace.log`（1211401B）`8141e59fbb6c0e71ff1a0813a6cdd7d5aeb5b9f1c8fa4397190db466231426ce`。启动日志`gpu026-case105-launch.log`记NATIVE_PROBE_STOPPED。下一步只读定位batch32首失败，必要时另开全新case捕获提交前输入；不清fault、不恢复105。MENU候选实现后移。
- 105只读诊断 `_scratch/s1-explore/batch28-analysis/explore-105-fault-diagnosis.md`（SHA `b4ce0a444d1c90ae35a0c070b23999ee7a9e26b463de0bc0e4efa2c65d781bd3`）确认28对象发布112×72、2 jobs/8425 writes，29以同SHA `0593b6e136538208862ea3abafdf736d849964ec6b27ea8ae2414806ee7a7a80`消费。32是command8/flags0、两lane71232+3136=74368B；reject0/failed0/skipped0仍不能区分零jobs、全DRAWN但零像素、对象拒绝锁存或发布readback失败。DRAWN在空clip/edge/yband可提前返回，不能据零计数排除alias/cache/object gate。105没有32 payload；不据此放宽任何渲染或发布门禁。
- 新增独立 `batch32_probe.py`（SHA `05e3cc0d2f444cfbc3a8284eb7dcf0a29ac3bbd6674afd181aa6c24c358a47df`）及18项测试（SHA `79aa5151f276df38088eec385bf3dbced24ff1b4f09f9a1fee9823957d054a96`），仅用冻结026 configure与105参考pins。首提交保留全span映射并以两次provenance校验夹住真实两producer32B prefix和两low-RAM32B control，共128B；不生成/宣称首full payload。原11捕获3328B，目标32捕获74368B，统一128KiB预算合计77824B、剩53248B，不扩额/重置/虚扣。完整首mapping/prefix/continuation异常均锁execution_failed；32捕获尝试后永禁执行，成功sentinel在调用者step前退栈。原512 events/600s与64tick门禁不变。根代理六模块131 tests全部PASS/4.466s，日志`batch32-integration-tests.log`；真实`--check-inputs`392 pins PASS，v20再次PASS。独立终审GO，另行55/55 PASS/3.943s及392pins真实检查通过，报告`_scratch/s1-explore/batch32-analysis/review.md`；该GO仅允许新盘执行前捕获尝试，不代表32执行或发布成功。106启动前不存在。
- 捕获器已本地提交`dae80f6`。全新106/107均在首停PC130004、live code匹配后被原CPU0门禁拒绝：106为CPU1/T05thread02，107实际为CPU2/T05thread03；没有prefix/32捕获。两case永久封存，owned returncode均0，PID437115/437212已消失、锁已释放。106 report/manifest/trace SHA依次`4a2a44cd34bbfb3d5d54e9bd87466c3741035a15bb883358fc6b90ec14a0ffb8`/`ffce734267d42016e9a118887ae852552cf7d5d2a1ee84f67821116f69775f73`/`084acc7d93b777aaffd3e8fbb6e34d2d5fe79d1038f3dc9cbbb9008755e3d81d`；107依次`1d332312f90ba0fd9d127f3f07099c260053e0531801ab60bab9fb9d6ee9c261`/`d6db0393603dae68baec7a34398008dca428c5fdd4d624af53df4b78b2d99cdf`/同106 trace。没有放宽CPU0或执行身份门禁；只读核查未发现新runner在首停前改变guest执行或调用旧configure，抢先停止CPU不同的原因未证明。
- 全新108在原配置下自然通过CPU0入口并到32，在CPU2/PC3d2f4e/event149捕获`followup-32-0.bin`71232B SHA`b3e9960c0d40e023e1a5bff0a8303d7b611d7b5989c67daa9a99893befa42b0c`与`followup-32-1.bin`3136B SHA`8818ff73b6d0dc0ff756e1bf63ae6b7a9e100f6773ffcedb951d415742db9243`，均等于105设备输入witness。outcome为`batch32_streams_captured_before_execution`，complete/stopped_before_execution为true、batch32_executed为false、剩53248B；trace无S1_GPU fault或32发布。PID437350已消失、锁空闲，清理记录owned returncode=-9；108永久封存不恢复。108 report1589879B SHA`3661fa4279af8685ccebddd9c30a0b7f3b4faa3e1e2262fe15769d798d5d7389`、manifest177612B SHA`4182e59e9af13274dcb521cf8e6187f107757ad4378a1233a651050d4a153791`、trace1153811B SHA`24f20d4c718b8e2c0427f60472f59bebbef5389d57dc97d3ee7f71435be5ee2f`。该捕获证明提交前CPU producer内容，不声称32已执行/渲染/发布；下一步仅离线解码真实payload。
- 108独立证据审计PASS，记录`_scratch/s1-explore/batch32-analysis/explore-108-capture-review.md`：392pins逐项重新hash、310次monitor回复共77824B且与三组保存bin逐字节一致，RSP149sent/149received与全部report stops一致，末149后无step/continue，trace只含1..31输入和发布。`execution-rsp.jsonl` SHA`06ce9293b0b74360bb328761f2f7758c7e682c954b5fce5afd8fefaec7ec7f85`。独立审阅明确区分成功捕获与owned退出-9，没有graceful0或32渲染成功结论。

### submit32离线归因与band构造的证据边界

- 新的离线清单为`_scratch/s1-explore/batch32-analysis/explore-108-submit32-decoded.json`（4072012B，SHA`299feb2f249181d908e6e37718a6955190dc69b482454b6db62373515297365c`）及`explore-108-submit32-analysis.md`（12723B，SHA`7f8cf6417ecbc8ff338a5200c7ad0b35cc2fd050089e980c7836e61cb4162ee6`）。独立审阅未调用该decoder，自行按冻结C逐packet恢复两bank，核对九组launch的所有已写value/byte-known-mask及依赖，结果一致。每job369条path且path内容相同；真实几何raw y为[0,32.183998107910156]，stroke半径1.9799957275390625，变换后的保守edge y为[1050.5835197451524,1101.9382519861683]；保守边数6589低于8192。hint点先通过finite/range门但不参与边包络。九个band为[0,80)…[640,720)，因此按GPU026当前实现全部为空，不能由clip非空推出有写入。
- 结合105同输入摘要、上一批同main target成功发布及冻结源码，32应有completed/rendered各+9、pixels+0、ready0，pair计数门通过后，主publish的零pixel条件拒绝；这是静态归因，105未直接打印这组delta/reason，108没有执行32。零band分支先于本job后续raster target range及row/read/write，不表示整个提交完全没有RAM读取：prepare已读frame、submit已读command RAM。
- `band-coordinate-comparison.md`（11880B，SHA`1bfc0368b13a8c65b93210fe026171cb8b5a620c2bccc251c6dad0bedcc185fb`）复核105初始producer两stream与实际submit1 trace输入摘要一致，61个job聚合783203writes不能确定末7job的贡献。末7job与32同clip y518..1200、相同80高band却分别只有7/9个，故`ceil(clipHeight/80)=9`的数值吻合不能证明clip-relative原点。submit11的单band覆盖整target，也不能区分这些坐标解释。
- 修正版`band-origin-analysis.md`只读追踪guest：42db52构造rows=`min(C/(2P),4096)&~7`、a3低位=W<<q、a4=i*(rows>>q)，084=(-i*rows)&0x1ffff；未发现把clip y加到a4。108九个084值恰为0,1fec0,1fd80,1fc40,1fb00,1f9c0,1f880,1f740,1f600。42db0e按同一rows算ceil((H<<q)/rows)，同descriptor/slot/config保持稳定时，捕获H1200、q2、i0首band rows320推出计划15band；稳定性与为何在第9个band提交仍缺运行时证据。4d3b0c存在capacity/return3通道，42d05c存在flush，但不能据此声称剩余6个已在33提交。初版反汇编归属表曾有错误，须以修正版为准，不引用旧行号。
- 候选设计仅准备审查：逐job明确证明band-disjoint、完整目标范围及adapter验证成功，单独记录command-pair consumed/no_publication；保持gpu_publish零pixel拒绝及readback门不变。普通DRAWN、仅pixels delta0、空clip/noedge、未知寄存器字节、对象拒绝、混合不完整witness均不能通过该路径。此处尚未构建或运行新模型，也未改变band原点。日期三阶段、HUD、MENU自然往返/返回后128不同scan tick及第二独立盘复现目标仍未达成。

### explore-109：自然构造前缀与提交边界

- 全新109盘使用冻结GPU026及独立`band_constructor_probe.py`，保持512events/600s、共享131072B读预算，在submit32执行前封存。submit31自然CPU2入口event145，LR=3cf781；自然return3cf780 event147后，count入口42db0e event149、constructor42db52连续i0..8 event151..167均为CPU2，随后submit32入口3d2f4e event169。构造探针额外89笔读取396B（36+9×40），无预算重置。count和9次constructor实读同ctx026ea070/B05ca4420/D05c67560、W1600/H1200、P2048、q2、forced0、C1310720、rows320；slot0/1交替、scratch09c24800/09d64800。由count入口实读参数结合固定固件公式重算planned15；**未在count返回采r0，不能表述为实测返回值15**。
- 169个RSP发送/回复与169个报告stop逐条对应；87continue、54CPU2step、28CPU0step，82次step均有other_cpus_unchanged=true，全部stop有代码身份核验。最后命令停于submit32，之后无执行命令。elapsed44.9362s，事件169；constructor读预算127616→127220，parent32载荷读取74368B后余52852B。已观察到计划15band与首个9band提交相接，不再仅凭clip高度猜测；仍未直接捕获reserve返回3/容量flush分支，也未观察后6band或空提交硬件ACK合同。
- 两lane71232/3136B，SHA分别`b3e9960c0d40e023e1a5bff0a8303d7b611d7b5989c67daa9a99893befa42b0c`、`8818ff73b6d0dc0ff756e1bf63ae6b7a9e100f6773ffcedb951d415742db9243`，与108完全一致。outcome=batch32_streams_captured_before_execution、stopped_before_execution=true、batch32_executed=false；不是32执行或画面推进证明。
- observation1674493B SHA`7d8882477c56c4d5708ccd6d6b64934ce593bc014615859016b1dde2882ebd07`，manifest177911B SHA`d213dbf6ac5eec7bf6ad4c2f1c1823859570467cb2152968fd674cc951b50729`，trace1179040B SHA`dbaadcba5b2007bdc2bbdd1364192911752a2c564991f04dd56d26c5f4a583fd`，execution-rsp19055B SHA`6c542ff00bf8f54580df98118369dcaba36bb424668bb98b0086ad507ae09174`。ownedPID440966已不存在，returncode=-9为探针收尾；锁已独占核验释放。109永久封存，不恢复运行。
- 空band候选生产代码及模型回放测试已通过独审：仅支持有完整寄存器字节/真实edge/非空clip/合法目标范围/adapter认可的mode8 solid band-disjoint，整pair全部EMPTY且pixels delta0时走独立complete_empty，无frame发布；混合、普通零像素和错误仍拒绝。gpu_publish保持冻结026字节。回放不证明真实硬件合同或UI成功。GPU027构建脚本独审修复copy后重新采纳hash缺口：133项sources直接来自准入expected，在首个compiler前和编译后复用检查，4类漂移均compiler0/receipt0；此段记录时尚未真实构建027。

### GPU027：独立构建与准入准备

- `build_gpu027.py --check-inputs`通过（PTY wrapper内普通用户，日志`gpu027-build-input-audit-pty.log`）；随后在原本不存在的027 OUT/STAGE只构建一次，EXIT=0。非PTY尝试的只读检查因sudo无TTY缓存退出1，空日志`gpu027-build-input-audit.log`保留，不作为成功证据。
- 最终binary SHA`01fb319374a469bf028517fce6196374745cb27c626f47574b85ff27e1530a53`，receipt`94e6bded0369ed614ccaca98568642500000a8527c53d0f7739872838619f223`，recipe`fcec3c55dbe3f47dc517ad13fbffcb1f50556f2d99c9c112e6c8a7446dc9156c`。根代理独立逐文件复核133sources/1036reused；第二审阅重建精确sources=13production+114archives+parentreceipt+recipe+4origins，全部实际SHA及overlay/parent provenance一致。独立实际readelf得到669named=63defs+606imports，names/size/type/bind/visibility/section-kind/version与026完全相等；执行argv为3compile+link+2readelf，14路径替换、长度73/73/73/1057、无依赖文件写入。记录env仅证明TMPDIR/PATH覆盖值，不证明未记录的继承环境。
- 被忽略的parser C/header变更已保存为`gpu027-parser-overlay.json`的6+2个上下文字节替换；固定parent/result SHA及CRLF行数，测试从冻结026内存重建并逐字节比当前candidate，根代理3tests PASS/零skip。此前组合测试package入口因两个探针使用sibling imports报2个ModuleNotFoundError；补正确PYTHONPATH后79tests PASS，非模型测试失败。旧全仓门禁失败记录仍有效，不能称全仓通过。GPU027自然日期流程runner准备中，尚未运行新盘或证明日期/HUD/MENU目标。
- 新增`gpu027_probe.py`及15项离线测试，根代理与独立审阅均PASS；runner SHA`c6ef55813fde4ae2c5e03b2c53134d93b437d56b11e4aeaf771541f08abbd487`，test SHA`99a2d2f64bb7e4f07d72ee421094d23b064ec1c5fe945abe3c59cef2aa614df3`。真实wrapper `--check-inputs` EXIT=0，日志`gpu027-probe-input-audit-pty.log`。固定最终三个pin及父runner SHA，完整核验祖链、133sources/1036reused、14argv、plugin/symbol metadata；旧mutable origin由父映射冻结026，027四origin实际文件和stage均核验。直接普通GPUObserver+ResampledCenter，仅自然region/date flags，未调用capture config或增加constructor停点，MENU flag仍关闭；默认512events/600s且CLI不能放宽。候选/109/构建材料已以明确11路径本地提交`accc000baa6dbd353d2f741ddfe44547d3f5b781`。
- 全新`explore-110`使用GPU027普通流程启动；固定产物输入准入通过，前3个双lane批次正常published（jobs分别61/8/3）。event19第4个双lane配对的CPU2提交在`S1_GPU fault reject=0 failed=0 skipped=0`处停止，owned QEMU returncode=0、进程已退出、VM锁独占核验可得。故障后没有读图/继续执行/清fault；case永久保留。第四批解析/渲染时哪些job为空、pair是混合还是全空、或complete_empty callback哪道guard拒绝，现有trace没有统计，不能做确定归因，也不能声称新分支通过。report 770415B SHA`6c4667ba118d2289ba44a69af01f5521c00c3721ad37e429baf98b223b7a35c1`；manifest249469B SHA`465d7358a24db3cfb4af7e338a10119342cc3574c1052d2c949d46e5aba48be3`；trace3802840B SHA`c6197f649c6e1bc4c3b40dfc56e5a93400f622fbdea90c18c0256d63c58e19ec`；execution-RSP2134B SHA`7071dcf8392c719d2324411cee0c428958586eb78be6054a7b638a2255209aa9`。需新建后续隔离case和只读事件/模型观测提高失败定位能力，不能复用110。
- 独立只读故障审阅与根代理重算四项封存摘要一致。trace4537–4545确认第四pair在CPU2的`W10e0=1`以`ok=0`拒绝，设备已记录lane0 `09b83f80/66496B`与lane1 `09be8c00/3392B`的输入摘要；这只证明hash层观测，不证明GPU core解码或消费成功。保存的`producer-0/1.bin`属于event11的早期CPU producer snapshot，不能充作第四批payload，也不能据此离线重放第四批。零reject/failed/skipped没有包含jobs/empty/pixels或callback门禁，现有材料不足以区分mixed-empty、complete_empty、普通publish或其它整pair接受条件。
- 下一版编号GPU028用于**纯诊断**：从冻结027派生，仅device/pair两源增加有界分支原因与统计记录，保持全部接受条件、发布、guest transfer、DONE/pending/IRQ/ACK/drain行为。先独立审阅及新case定位故障；MENU board ADC0.5属性与独立输入类仍待后续版本，不能把此前静态GPU028命名建议误当成已实现功能。027冻结构建和110永久不改、不恢复。此节点v20只读自检再次exit0（923inputs/514sources/45external/930distinct）。

### GPU028：只读诊断候选

- 仅device/pair新增optional observer，production每device最多128条含失败日志；prepare/pair guard/core stats/empty-route/complete-empty/publish分别记录首失败码。jobs/completed/rendered/empty/pixel记录delta，target计数因prepare原有清零而为per-pair delta，另有target_deltas_valid区分有效窗口。NULL core/device安全返回，无额外Guest读取/写入。device SHA`ef87eac4cb1499d8451dfee35901ffb04d028a8a3304dcb64f7111134a7e97f1`，pair SHA`adc582a9368ed91a14289188ca6dc1c59d2e7cb9f4900472da746f165d94036d`，新diagnostic test SHA`80ac21e4afe85c84ddca88456299bfd9a0fbeda27d33541113dbdaca4447b7e7`。
- 根代理post-stable真实C诊断6项+旧empty-band12项PASS；冻结027/observer-off/on的10种场景比较renderer/protocol/statistics/IRQ/ACK/DONE/drain/回调次数及Guest/frame/verify字节一致，prepare/publisher/target/range/load/store/irq函数逐字节保持。构建器25项+runner22项共47项PASS，继承observer/control/native组合119项PASS；这些离线验证不证明新盘或UI目标。诊断实现最末一次format参数修正前启动的失败测试不作最终证据。
- 新builder严格冻结133个027来源、13production、1036复用link inputs，2overlay后sources150（加reused共1186不同路径）、14argv路径替换；独审发现未记录CPATH/GCC_EXEC_PREFIX继承风险后已修为仅TMPDIR/PATH/LANG/LC_ALL四个固定环境并将effective_environment全量写入收据。recipe SHA`d92a9138e2ffc4c7447d833fb6c88ab398dac0d0ffdacf4c88f47b123d7318fa`。新runner独立核验冻结027四origin映射，028新origin与stage分别实际哈希，普通GPUObserver+ResampledCenter/512events/600s、MENU关闭。
- 原本不存在的028 OUT/STAGE经既有ext4 wrapper普通用户只构建一次，PTY `GPU028_BUILD_EXIT=0`。实际binary SHA`bc33f19a54ddabadde34e40bdd2f2de261c1d9a329a259f20c932de1de335fae`，receipt SHA`40df5ec1e747a3bef07b521a3f1590d96bafb2173de79861988e267da203936d`。根代理与独立构建审阅分别核验全部150sources/1036reused、133冻结父源及祖链、14argv替换；独立readelf确认669named=63defs+606imports及全部保留属性相等，四项固定环境与收据一致，无阻碍。两个辅助审计首次均因检查脚本自身路径表达错误失败（根代理observation文件名、独审绝对/相对key比较）；修正后审计exit0，无输入变更。
- 最终三pins已固定，runner SHA`eb4087c39d67418bc8adf561259bd59a1d00d6af6562008965c2ef34ccc4fec4`，test SHA`ad842806e1b5047479faaf02fd8df3a91b835fea6fe7a20510c2402271f43db5`；根代理最终构建/runner/诊断53tests PASS。wrapper只读`--check-inputs` PTY exit0，日志`_scratch/s1-explore/gpu028-probe-input-audit-pty.log` SHA`cdddd3469f1cb15809d4a35bf555cf92b079dbf49714bf6c063f3f824c223aae`含680项（完整028祖链672pins加既有基础/自身输入）。准入后确认explore-111尚不存在且VM锁独占可得；110 observation/trace冻结摘要保持不变。此节点尚未启动111，以下运行结果另记。
- 全新`explore-111`以固定GPU028和普通自然流程runner启动，UART command14测试回复至少到20。随后trace行5142触发`S1_GPU fault reject=0 failed=0 skipped=0`，runner报告`stopped_on_bound_or_unknown`、错误为`GPU fault in trace line 5142`，owned QEMU returncode=-9；case目录及新nvme副本保留，VM锁随后确认空闲。fault后没有读取或分析帧图、没有继续/重试或清错。仅封存摘要：manifest337532B SHA`843c62f3818aa1cfc94740775a3463a68ef27bec9e174577e443d3bbf9460ea0`；observation770511B SHA`6c0de71ddb5d569ee50d1fd3e8e2718c3ef23ff5af39dd5197b266d2c51d6fdf`；trace3822105B SHA`c51bb32e5a3100f1d5e1b209f8100a1f18a210d68460a6682ef55dd7cd0eb877`。这是GPU028再次观察到fault的封存结果，不据此归因pair内部拒绝条件；MENU往返、返回后128个不同scan tick和第二独立盘复现仍未达成。

### GPU029/030与explore-112：混合批恢复

- 按新任务书修复整批分类，GPU029冻结后补入empty_jobs>jobs防御，独立GPU030保持所有完成/发布/IRQ门；13项主机回归通过。两份构建已独审实际sources、1036复用链接输入及669个动态符号，未扩大导出。030完整1031pins准入通过。详见[执行记录](s1-gpu029-gpu030-execution.md)。
- 112全新盘实际batch4的13jobs/11empty/2129pixels成功发布一次，SHA=`a2d5c71f17f994144668609f2c586c0ad66d2e6bad789a45f7b58d432231ad72`；自然IRQ/ACK清空并继续至batch10。未到31/32，未验收HUD。
- 112在event67 CENTER预按release阶段因LCD/keymask/pending门变化停止，尚无输入边沿；GPU未fault。保留并封存该case，补首次拒绝state观测后继续新盘。MENU独立ADC0.5输入仍待实现；HUD/MENU往返及独立盘目标继续。

### GPU031–038与explore-114–123：探索进展与未完成项

- GPU-031增加独立外部 ADC0.5 MENU 输入；GPU-032/033/034/036/037依次修订有界自然 scan/filter、swap 交错资格、帧观察器、RTC 缓存状态观察及额外 scan 窗口。GPU-035 从冻结 GPU-031 派生普通 tile 复用设备模型。GPU-038 是运行器编号，实际使用的 QEMU 仍为冻结 `device-build-001/gpu-035`；GPU-038 首次 task293 capture 未发生。构建/runner 输入 pins、离线回归及实际构建收据见 [GPU-032 至 GPU-038 执行记录](s1-gpu032-execution.md) 与 [GPU-031 执行记录](s1-gpu031-execution.md)。离线测试不代替 Guest/UI 验收。
- explore-114：CENTER 预按等待超过既有 128 原始 tick 上限；未产生边沿。
- explore-115：自然 swap 交错的提交序号不在历史白名单，停止时没有 swap 返回；GPU-034 删除该序号条件后仍须实际验证。
- explore-116：自然 submit27 后 GPU 拒绝两次 15360B tile 读取，未发布 batch27；未读取故障后 RAM。
- explore-117：035 普通 tile 复用尚未抵达；CENTER 预按原 cadence/wait 门停止。
- explore-118：自然进入 region handler 前后，status/cache 有 `0x4` 差异且未在原等待窗收敛；未发送方向键。
- explore-119：自然 submit27 两次读取 15360B tile 并发布成功，无 GPU 拒绝；旧 surface 观察器在 swap 返回处拒绝该离屏 tile 轨迹，未保存严格窗口或 HUD 图。
- explore-120：首停在 CPU1 loaded-program identity 门；未进入 UI 扫描、按键或 surface 适配。
- explore-121：CENTER dispatch 前 key mask 与 transaction busy 为活动值，观察器停止；没有地区方向输入。
- explore-122：GPU 发布至 batch33；CENTER 尚无边沿，预按等待超出原 128 tick 上限。
- explore-123：使用 GPU-035 / GPU-038 runner，batch40 在目标 `0x89411800` 发布 45 jobs、2784 writes，摘要 `6af89f7f25ecb3bf522d0f1d26af5557ae79d2bf0f7d3ce7cb63452de8cd4333`。event183 / sequence41 有12次纹理读取拒绝后 fault，未取得 batch41 发布；不得用故障后的 RAM/图像补证。
- 114–123 均保留为不可重跑的独立现场。当前没有合格的新 Guest framebuffer 截图，未验收完整地区/日期设置、拍摄 HUD、MENU 往返、返回后128个不同原始 scan tick或第二新盘复现。完整 case 证据摘要、文件哈希及准入边界见两份上述执行记录。

### GPU031与explore-113：独立 MENU 电平及预按首差异

- GPU031独立board只增加外部12-bit ADC0.5 MENU sample（4095释放/0按下），由Guest自然conversion采样，保留ADC2/CENTER/GPU路径。200 sources、184 frozen、13 production、1036复用输入及63 definitions/606 imports均经独审；真实产物冻结。宿主conversion/accessor/independence 4tests通过，不等于菜单或QOM runtime验收。
- 固定runner完整1236 pins及9负例、flow同次state记录9tests通过。全新113实际在event89 CPU2自然submit `0x3d2f4e`处停止：预按原release pair尚未完成，resampler guard先于图形处理拒绝；此前event88仍为prompt route、LCD4/keymask0/pending0。无CENTER低边沿、无GPU fault。已自然发布batch20，但未证明显示/HUD。113永久封存，PID466334已退出；详见[s1-gpu031-execution.md](s1-gpu031-execution.md)。
- 后继032仅计划修复预按有界等待：允许原ScanStops处理合法自然图形，临时忙只使候选窗口失效，route/未知stop/fault仍即停，原按下/held/release门保持继承。MENU与主窗口选面模块仍独立审阅未接入；自然MENU往返、返回后128个不同scan tick和第二独立盘均待完成。

### GPU039与explore-124：首个严格主窗口帧及未验证后续读回

- GPU-039帧适配器以GPU-036已配置的`select_publication`选择完整帧，只在本事件自然swap-return、活动swap证据/CPU/SP/r0/槽轮换/G映射/trace前缀均核对后尝试读回；partial batch独立记账，拒绝读回计入8次预算，同槽后续发布不回溯读取。10项专用测试及GPU-031/036/037继承合计36项通过，v20基线通过，普通用户wrapper `--check-inputs --case explore-124`通过。源码提交`b2c0ae4`。
- 全新explore-124固定GPU-035及v20种子正常启动，trace自然发布batch1–10、12、14，未见`S1_GPU fault`。batch5在event23自然swap-return处保存7680000字节RGBA和无损PNG，发布摘要/读回SHA均为`f0e3920e80ca603d20edddf27b8222a55111c176769650c3d95ea2bc6fb42015`，报告status=verified；图像只显示“Please set the time zone”设置页，不是拍摄HUD。batch14在event75有界读取同尺寸RGBA，raw SHA与该发布摘要一致（`ec4195c2…`），但后续Guest状态核验遇GDB RSP E14，故只保留status=read，不生成PNG或晋升为verified帧。整体outcome=`stopped_on_bound_or_unknown`，error=`RuntimeError: GDB RSP error: E14`，owned QEMU returncode=-9；未重试/续跑。VM与runner均退出，vm.lock可独占取得。
- 主要封存摘要SHA：observation `05a84751d72c8b4cd2ffb92526c2571bf78534fac4bff7c5993bd6c49e63d89a`，manifest `5d754282fcff934dfeb33e1e2c7842a4773190f947a97fcd5e34ad57947783aa`，trace `75e5d3799a52ba06f148efa5c026b3a966941e37ca50cf86c93adb0d4c5de674`；batch5 PNG `da18db0bb1bd1458414a0bdafa255c4dd49a8f5be077a640f0eac4e13ecf14`（以文件实际SHA为准：`da18db0bb1bd1458414a0bdafa255c4dd49a8f5be077a640f0eac4e13ecf14`）。新帧证明仅限Guest主窗口发布槽，不能声称LCD扫描选面或实机画面。日期/HUD、MENU往返、返回后128个不同scan tick与独立新盘复现仍未完成。
- 只读追踪确认batch14的E14发生于raw readback长度和SHA已核对后、帧晋升前的`_surface_window`复核：`objects`末条为无`raw_hex`的`strict_G`，CPU VA `0x26e963c`、16字节，随后记录`RuntimeError: GDB RSP error: E14`。此前物理映射检查遍历CPU0–3并把RSP线程留在CPU3；Guest G 映射只在停点CPU地址空间下读取。未修改explore-124或重试。GPU039现于复核窗口前显式恢复本事件已验证停点CPU；专测10项、GPU031/036/037/039联合50项均通过，v20 workspace baseline通过，普通用户wrapper对空`explore-125`的`--check-inputs`通过。修复待提交，下一步在提交后以全新`explore-125`动态验证。
- 提交`9804c2b`后以固定GPU-035、v20种子和普通用户wrapper新建`explore-125`。batch14 event67和batch40 event177均完成readback及停点状态/映射复核并记为`verified`，RGBA摘要分别为`ec4195c2f1eb1902f2be3f9b01bf29e1b079abbfd5d540ca7cb6eb1543623ead`和`6af89f7f25ecb3bf522d0f1d26af5557ae79d2bf0f7d3ce7cb63452de8cd4333`。图像分别显示时区提示页和时区选择图，未到拍摄HUD。sequence41 / event179的submit后，event181检测到`S1_GPU fault reject=0 failed=12 skipped=0`；整体`stopped_on_bound_or_unknown`，不从故障后Guest状态取帧、不重试。owned QEMU退出码`-9`，vm.lock已空闲。observation SHA `6e85b21cc9801dbe8b2c7f13a5850962d6f059fedd6ed06cece60805601688ca`，manifest SHA `bd2a9b5eb17cffb103a669f70cd0a8446d73cea917d5ec053e5e1c3758087118`，trace SHA `ba54ad7d31bef9926da4f4d29fd7ffc045bac342345891707749dcdef888eefe`。GPU039 E14修复已动态验证；batch41故障是当前首个未解决边界。

### GPU040与explore-126：pair41有界诊断复现同一拒绝

- GPU-040 是 GPU-035 的隔离诊断副本，固定 binary `607a2616e4ca389f8a5c185de36139071c1914698aad8575de1904313a7f896f`、receipt `18cd95fe86ad7dad0aaef88956313471a71270cb6606f14875806220c5cc7e6c`、recipe `f9dc295fc07a4b8ecf4115b6de990272f102baf4f6ac939ccdbcaf80ad78c5e5`，父 GPU-035 binary `a0c5e116877e233a20d23e62e4eeb4be30a2650f63a52fdea1c0bd171ccd0aff` 保持冻结。终审核对父链216项、GPU040 232项 sources、1036项复用输入、63 definitions/606 imports及runner pins均通过；离线诊断测试2项通过。观察器最多记录31个pair41 job和31个范围拒绝，只记录effective bank/累积读取计数，不读RAM、不加bitmap权限、不声称对象来源或代次。
- 全新`explore-126`仅运行一次，使用GPU040 QEMU和同一v20种子；manifest标明QEMU SHA `607a2616e4ca389f8a5c185de36139071c1914698aad8575de1904313a7f896f`。在fault前自然发布batch40到`0x89411800`，45 jobs/2784 writes，RGBA SHA `6af89f7f25ecb3bf522d0f1d26af5557ae79d2bf0f7d3ce7cb63452de8cd4333`；此前batch5和batch14也分别保存`f0e3920e80ca603d20edddf27b8222a55111c176769650c3d95ea2bc6fb42015`与`ec4195c2f1eb1902f2be3f9b01bf29e1b079abbfd5d540ca7cb6eb1543623ead`。这些图像仍是时区设置页面/时区选择图，不是拍摄HUD。
- sequence41 / event185前，pair41 job1–3结果为0，随后12次读请求均为45056字节，地址从`0x09eaea00`递增至`0x09f27a00`；GPU040逐条记录`stage=range_allowlist_miss`并保持`denied R`，随后job4–15结果为2，fault为`S1_GPU fault reject=0 failed=12 skipped=0`。diag40记录的有效字段为`p152=00100038→00200160`、`p155=09ea6400→09eaea00`、`p156=001b0020`、`p158=000a0038→0016015a`、`p184=00000008→00000002`、`G=08cbe800,88cbe800,01700000`；pair41 `reads=0 bytes=0`，所以没有证明bitmap DMA由哪个对象代次或来源产生。故障后不读取Guest RAM、不重试、不扩大准入。
- `explore-126` outcome=`stopped_on_bound_or_unknown`。observation SHA `189415ee0de33514a35f5fce4f868ed05560f997e4c8d91abe3f1a20bb4347bd`，manifest SHA `509dffec00e31b4a1c7045b2cd075bde0c2392054044f0d0ad132accebe034ce`，trace SHA `9c0574025ea8d0d1f3a07936116b5c2cacabddc068df38c3ab8e03307429a74f`，execution RSP SHA `6fa839607c3d2fee99c971216b9b674bc5959e5eaf2d07e2e4525ce28dd0669a`。QEMU已退出且`vm.lock`可独占；该case永久保留，不重跑。HUD、MENU往返、返回后128个不同原始scan tick和第二独立盘复现仍未完成。

### GPU041与explore-127：实时位图凭据与双D别名首差异

- GPU041 在自然 mode-2 draw 的完整 written/known-lane bank、目标、G 映射、RAM alias、格式尺寸、预算和重叠检查后才允许一次性 lease；每load前后重读 G/D并核内容SHA，拒绝后不复用旧像素。batch21固定seed之外需要原D代次和header/submit raw一致。真实helper提取及实际DMP/IRQ/ACK/空作业回归14项通过，GPU039 10项和GPU040 2项继承回归通过，v20核验通过。
- 首构建 `gpu-041` 编译链接成功，但原符号校验因 `s1_gpu_natural_event` body size 6972→7212停止。该目录保留无正式收据。正式 `gpu-041-b002` 新目录构建仅允许该函数size变化，其他接口和所有imports属性一致；独立9项/31负例验证。binary SHA `e7b8efae8f3a7e309a1b21af01566061ccb976a1003f58a54dffe187e4d2ddbe`，receipt `2783ea11399f2d0a7b8f40d6efde0ec12ecd297d648c3df982e981c861fe3353`，recipe `a569841c00d15662b0c7ce402c597472a17cff703f62bf0550e5b20c63017fea`；233 sources、双overlay、1036复用输入、63 definitions/606 imports。功能标志不等于动态复用通过。
- 通过已授权sudo终端和既有私有WSL入口，以普通用户启动全新127独立盘。batch21确有28次seed load、27个不同范围；trace 19156–19209记录54次自然event6 import-2D，每资源两个同DMA/CPU/bytes/stride的live D，非G地址推测。第一对slot对应地址 `05c56ca8` generation26与`05c56cd0` generation27；旧gen21已释放不能混代。候选raw与submit raw一致，但唯一性要求 matches!=1 拒绝捕获；seed允许保持严格旧pin读取，alias_valid仍false。
- batch22 的第一个begin尝试在真实mode2 draw之前将seq1置invalid；后继应消除这种非当前位图请求导致的过早失效副作用。batch41 job4无matching witness，其余job5–15因无unchanged D alias拒绝；没有witness-hit，未执行新通道内容SHA验证。event185 / trace20146报 `S1_GPU fault reject=0 failed=12 skipped=0`。最远batch40严格帧仍为地图，非拍摄HUD，RGBA SHA `6af89f7f25ecb3bf522d0f1d26af5557ae79d2bf0f7d3ce7cb63452de8cd4333`，PNG SHA `131b56f742a55e78bb185b174a281fdb04c69836b9c9528434e8544d32e59520`。
- 127 observation SHA `11e94ad2c60a03cc92a58520ae6d9adfbd488dd162924f9ff838051227e31033`，manifest `d524f5d8f7448acafa70fa3bbff6e3b604de89c5fe672cfe4a91ce06fc08a69a`，trace `621015462904baa10038cd8a464fff7fdda73d16744f7563d361aa5018735fe4`。owned QEMU returncode=-9；运行器和QEMU已退出，vm.lock可独占。127不重跑，不读故障后RAM补图。下一步GPU042以整个有界别名集合为凭据，完整实时核验全部成员并保持失效与预算约束，再新盘128推进。HUD/MENU/返回128tick/第二独立盘仍未完成。

### GPU042与explore-128：完整别名集合及seed begin提前拒绝

- GPU042 使用最多8个自然 D 的规范slot顺序集合，保存各自generation/raw/submit raw，capture逐一实时读取成功后原子发布；成员增删、释放、重绑、代次或头变化拒绝。自然事件仅核对已有metadata，真实mode2 context与load前后重读G及全部D，内容SHA、1239040字节预算与one-shot均保留。seed/nonseed begin均不读G/D，也不使witness永久失效。span中同资源重叠豁免收紧为精确CPU/DMA/bytes/stride。18项实际C提取及完整DMP/IRQ/ACK/空作业回归通过。
- 新目录 `gpu-042` / `gpu-042-sources` 实际编译链接通过，233 sources、1036 reused inputs，63 definitions/606 imports；仅原有natural event函数body size6972→7100获准，其他接口完全一致。binary SHA `5e073706626c51ec872d2adbf6150577e4d239ecd8c62651feffeb158f5bccd8`，receipt `1ebdffaaf33400a9ffa4d2e8d014ee257092267da670f366764d096d24465afe`，recipe `3f166f4b3a9c018a94fc8b62931e9a82111c2ed86706df2a4a286c2141dc4002`；device `6148c7bae51755d92a8912d16c82436dfff01de09f0a74d8b9a9a700a0790c33`，DMP `ec269cd80ae0596264107cf2849421ffd250ec88e34ddaa9ddd029e069342974`。构建及probe --check-inputs审计分别存于 `_scratch/s1-explore/gpu042-input-audit.json` 和 `gpu042-probe-input-audit.json`。
- 通过现有sudo终端/WSL --as-user入口运行新盘128。batch21 lane输入SHA、G、target与127一致，job1–3成功；job4 begin在candidate日志之前拒绝，trace19237/event137为`fault reject=1 failed=0 skipped=0`。无seed/capture/hit，不声称推进41。127第一对D tuple满足新精确布局关系，因此仅能定位到begin/span首差异，根因待进一步最小观测。128严格PNG仅batch5、14，最远batch14时区提示；不读取故障后RAM补图。
- 128 observation SHA `a99788b1b6ce3bc6d32084fa0755d685270620da88712d3ee8a4ba8c7f15dce0`，manifest `696c3998a17810d452944e3e7a1995254e8303bc1fc6812b09babb5bbc166325`，trace `7836968e7810f13f53665fd2df5c923d0edc56b84e3de108b7b21693ee89b5c7`。owned QEMU exit=-9，终端已回prompt，无QEMU进程且vm.lock可独占。128永久保留；下一空号129。继续修首差异并推进原任务，HUD/MENU/返回128tick/第二盘仍未完成。
- 归因更正：真实QEMU `source/include/qemu/bswap.h:309` 的 `ldl_le_p` 返回int，042 layout将CPU `0x89eaea00` 直接与uint64映射比较，左值符号扩展为`0xffffffff89eaea00`，两个合法D均返回false，span继而拒绝、diag21 begin失败形成reject=1。041旧alias中同类比较同样存在，因此先前“仅唯一性matches!=1”解释不完整；双D自然关系仍真实，但未cast也足以令matches=0。042 helper测试的uint32替身漏检此问题，后继改真实int签名后对冻结042成功重现指定assert失败。GPU043仅将CPU decode显式转uint32后再与完整uint64期望比较，避免对期望值截断；新真实127 tuple及不重叠D/W fixture与保留18项共19项通过。未取得batch21完整命令payload，未声称已做该批完整parser与位图helper联合重放。

### GPU043与explore-129：跨批位图实际通过，观察器总预算耗尽

- GPU043仅修CPU字段的无符号解码；真实C helper/DMP含IRQ/ACK/空批回归19项通过。新构建binary `27795f7ee210a48d1b7a8c7e3d0b02ea9cf5d315994c6848bb17ca5ee9f16532`，receipt `aac1f892d0ac6fbd8b1c6a99f0bab462c37aaf8363d1b34a1f1c255f5509a73e`，recipe `ccfd40aa239cce8de35218fdc9a2a869c73b4cbc06f5aea75c1268e3f37650b2`；device `87cb488038f6dedb65e9130f35dd43fa8f62411574e23653321ae6f424a69dc7`，DMP `351593ba7f090f91b6ea12034c3f246e21e536ce23bdad7bebde4c8b59730499`。233源/1036复用输入/63defs+606imports和最终runner准入通过。
- 新盘129经既有WSL --as-user入口仅运行一次。batch21共28次seed读取、27凭据，各资源完整2个自然live D均捕获。batch41 job4–15真实witness-hit、pre/post live header/content SHA核验通过；trace21916发布15jobs/2085536writes，21917–21918 IRQ置位/清除，后续提交继续。未改旧盘/原始输入，不清fault、不注入中断。
- 严格帧batch5/14/40/57/69/82均verified；新batch69 RGBA `608b6884fe7641b1c0f11d3e77b523a116eb45962f7027b4e7e25b4189660104`，PNG `31d9e75541022d253fd66817c63b635324507c04fbb3f8371168bd9c2c6c3653`。视觉仍为地区设置地图，文字对比异常；不计HUD/物理LCD选面。event331时keymask与transaction busy自然清空，RTC peer外线释放readback=true。
- event351停止于 `unsafe strict_S pointer/size: 96892256/112`。原始S地址`05c67560`已118次正常读取，4字节对齐且在既有范围内；objects1586条累计65488字节，65536总预算剩48，小于下一S头112。该拒绝在读取前发生，是观察器全程共享预算耗尽，不是S/W大小或Guest新对象异常；GPU没有fault。QEMU exit=-9、终端回prompt、vm.lock空闲，129永久保留不续跑。
- 封存SHA：observation `3c63b771aad225e60e61f8e6730d3e9096d97a6c28c4eac39155d7fe5df65da3`，manifest `4b9a97c602b299a2b1fdebafc87d904be0c0a92d74bb5ad739df2a80a5973886`，trace `3e76d6b7845964275e43460f0a00f359da221fa81cc5b737eb4e2d5d7f31dd45`，execution-RSP `3529294e15eacbad6e945cbb774581da6b65a4f0c3016e3f6d7cd4c2abea2503`。下一空号130；下一runner保持真实GPU043、有限单次地址/尺寸/总量准入及事件上限，只为完整既有观察流程明定足够总预算。地区/日期/HUD、MENU往返、返回128不同tick、第二独立盘全链仍需完成。

### GPU044与explore-130：扩大有限 reader 总预算

- GPU044 不重建、不改动 GPU043 QEMU、插件、客机模型或输入。独立 [runner](../tools/s1_explore/gpu044_probe.py) 对 [预算适配器](../tools/s1_explore/gpu044_budget.py) 和父 runner 做 SHA 固定，继承完整 GPU043/GPU039 配置；唯一运行差异是在 Observer 初始化且 reader 尚未读取时，将同一个 ObjectReader 的总余额设为 `65536 + 4096 * event_cap`。event_cap 最大512，因此总额最大2,162,688 bytes (`0x210000`)；reader 不替换、不重置、不按事件续杯，保存完整 initial/used/remaining。4096 为保守预算推导 allowance，不是 per-event gate；已审核的最重自然 swap-return 路径为1504 bytes，常规submit568、含verify_mapping880，swap entry592；stream/frame和其它既有预算独立保留。
- 新增离线回归12项通过，并重新运行原 [native ObjectReader 回归](../tools/s1_explore/test_native_window_probe.py) 48项通过。测试使用真实 ObjectReader 和合成只读 transport，覆盖旧剩余48拒绝S112、新总预算下超出旧65536的累计读取、预算耗尽前拒绝、记录扣减与保存审计，以及地址/对齐/范围/单次最大256/短读约束和重复初始化不可续杯。它们验证 reader 契约，不替代 live object 语义证据。
- explore-130 经独立输入审计，以 `gpu044_probe.py --case explore-130` 通过既有 `run-in-ext4.sh --as-user` wrapper 仅运行一次。最终总预算2162688、已用85240、剩余2077448，确认越过旧351停止点。event427 region_entry连续ready ticks1660/1676/1686/1698，modal/keymask/transaction busy全清、输入门允许、RTC release实测；ADC2=602边沿readback成功。尚未完成地区保存/日期。严格帧5/14/40/57/69/82/94/104；目视94和104为 “The lens is not attached properly. Do not push lens release button while lens is attached.”，不是HUD，PNG SHA分别 `e7754d3119afc0bb3218ee0f4f9a0fe5ac26f2eec939a150178a9cdd4f7cbef8` / `106dbf12ad3f8f42579764371200e83b86d3a911e4bca423ac97de6d39b013fb`。
- event443 / trace29061–29064首差异：已有15个位图凭据命中后，DMA0a004000/45056因`no_matching_witness`拒绝，GPU failed=1；未把故障后RAM当新帧。trace29037–38两次自然D import不含raw，不能仅凭相邻次序将它们认作该DMA别名。QEMU exit=-9、运行器返回prompt、VM锁实测空闲，130永久封存。SHA observation `6fd5d1f769003ae3ef9daac8f94b384d196b260c80ae65f7ca26a87b0a0a43ef`，manifest `c7476e7f98d96843ff9f7fabc5bb561586b7974f49bc87d5a9e78160a701b618`，trace `cdf93d947ea9dcda6e84bf0749e2c8b65b6c7ff77d14e04b3512f0c6ee39d493`，RSP `bd043015ae64aaf0694ab96930fca408aedfd755402952fea0b2368a53801c6e`。
- 下一GPU045仅为真实mode2下从未见证的nonoverlap位图建立完整live D首次凭据，复核实时G/D、代次与submit raw、原格式/主目标/范围/预算，读取前消费lease、attempt计费、postcheck后发布SHA。拒绝与任何occupied历史记录（含invalid）相交，不驱逐或复活旧SHA。保持aliascap8、witnesscap28、每prepare的bitmap1239040和metadata lifetime1MiB；27seed后仅余1槽，超过则安全停止。首次SHA仅为当前有效快照基线；单次像素读加header复核不能证明像素中途未变。
- 流程审计：继承031的menu_origin_probe=True但未安装MENU电气适配；日期确认后只被动观察最多8scan/2mapper，然后结束。取得严格新帧视觉HUD后须另接自然MENU打开、可见菜单、返回HUD及返回边界后128个不同raw tick，不能复用日期累计数。无必要提前做菜单静态反编译。

### GPU045：完整live D首用快照，131首用发布通过、下批触及容量

- 新增 [设备](../tools/s1_explore/s1_gpu045.c) SHA `7eb8f22bfb6a65e1776bec2059d1240e7e3495a30b0fcd1a61261c872659c847`，显式first_use经begin stage/真实mode2 context/live G+非空完整cap8 D集合/consume load/pre-post/成功原子提交；first_use_available检查所有历史含invalid及cap28，禁止重叠再建证、复活、驱逐。保留seed optionalD、bitmap预算1239040每prepare与metadata lifetime1MiB。沿用冻结gpu043_dmp.c，真实位图仍走dmp_unpack_bitmap，不转RGBA路径。
- [回归](../tools/s1_explore/test_gpu045_bitmap.py)23项与039采帧10项root复跑通过；独立第二人只读审阅未见阻断。新增覆盖完整1..8alias首用/reuse/hash变化失效、signed8a004000映射、24种context门、0/9alias拒绝、pre/post G/D/generation/registry变化、准确attempt预算、invalid历史与27→28末槽再候选拒绝。helper RAM/metadata为stub，bitmap parser联动只静态约束，因此不能将测试算作guest live生命周期或画面证明。单次pixels+header sandwich只证明经检查的当前baseline；既有27witness后只剩1新范围容量。
- 独立构建 [recipe](../tools/s1_explore/build_gpu045.py) SHA `1a171fb24608eb5d67855e0bba77887b1c547e5071ab3944bec502cd11779fb2`；binary `a4b61c9c05b8995472a49464904ad4e594aec6df443cd4c61a5f7ddb923e2f06`；receipt `d2514e35c88cbacdb3216ef792b394cd423f8a48e62bd38174fe88b38bb7b6d7`。233sources/1036 reused inputs/63defs606imports核验通过，仅继承natural-event导出body尺寸变化获准。[runner](../tools/s1_explore/gpu045_probe.py)继承GPU044预算和完整输入链，7492行check-inputs通过。单VM锁空闲且131不存在后，以既有wrapper执行 `gpu045_probe.py --case explore-131`，日志保存在 `_scratch/s1-explore/gpu045-explore-131-run.log`。
- 实测batch117job18（trace28842–46）首次完整2D捕获DMA0a004000/CPU8a004000/45056bytes，witness28 SHA `c85d62bf3d1199f4759c72c44a52adb3433d379161af414a354a6730050bced2`；原DMP真实解包后published batch117/jobs18/writes2127356/after `1e6be85fb20a5d1625844b28bcb3df6d0f71cd120ff688ebb1f5bcb1e152801f`与IRQ。但无新的verified PNG，不能计HUD或方向最终完成。下一batch118在count28后连续五个新范围0a00f000/0a01a000/0a025000/0a030000/0a03b000，各45056bytes，被history_overlap_or_capacity拒绝，failed5。event443停；metadata reader85808、remaining2076880。VM锁已检查空闲，不重跑131。
- 131封存SHA：observation `358b1e6ebaff330f8e79818828fb07995697321aade624f8258223fca371fddd`，manifest `fda055fa9547242cec10ccd905694c49840ffc28ac25e743b0f4878fe14e90d0`，trace `7f9a9be4382cee575825f9bcf4e1f2c927d2dc5dabe16e9be8efd9a345c6bc6f`，RSP `45f8056778b67e3eab8e4bd26cd96f89f9e1be5264c899ab79241601aab7a652`。实现启动安全点a5d21d1。后继046仅按实测27+6将历史容量28→33，不回收/驱逐，不改首用门或其余caps；第34继续安全拒绝。
- 130时间线独立核对：警告PNG94/104分别361/387、modal4a；RTC release363，393已modal0，116在419自然swap返回并发布与已验证地图69完全相同SHA608b6884fe7641b1c0f11d3e77b523a116eb45962f7027b4e7e25b4189660104。421/423/425/427四tick全ready才602方向；没有证据表明warning在ready时持续。039全轮8次readback在104已耗尽，419明确因预算拒采。另旧031 capture_setup_surface有直接pmemsave旁路，下一采帧adapter须统一总attempt ledger或将其降为request-only，保留8次总限与严格当前swap校验，避免把旧pub延后补成新阶段图。

### GPU046：实测33个历史范围容量与分阶段严格采帧

- 新设备逐字节只改045的BITMAP_WITNESS_CAP 28u→33u，SHA `7e18592ebb2756d73498605b917f170ff2983f2b4071ba73375f804bcb52fae0`。host真实C helper/DMP回归24项通过，保留原23项并覆盖真27seed→同批6个131范围、seq28..33、满槽复用及第34在metadata/pixel读之前拒绝、invalid历史不释放不复活。没有改aliascap8、读取预算、格式/目标/context准入或冻结DMP043。
- 独立recipe SHA `fa713cddb1903d32e81d07ebd801ed95079b6e26fc68b79e7f6546782591eb19`；新gpu-046及gpu-046-sources此前不存在。wrapper --as-user构建binary SHA `8b0ac6bfbe8c7012b3e14a2c27936a886719a735bcca42570efbec5310891682`、receipt `3b4ed4bfd5af0f5377ac0ad27543adbf903f43b918ac6af99f9e6307f6a581d8`。233源码逐项复核，1036复用链接输入和63defs/606imports一致，natural-event尺寸6972→7100仍为唯一许可差异。
- 新gpu046_frames SHA `fdf512256463dcc79ceec482e25ecf1dfb7f704e27c500c14e66acb7938d69f1`，20项阶段测试及原039的10项均root复跑通过。initial/region-active/region-changed/date-edit/date-return/显式menu-open/menu-return七阶段各single-use，spare未分配，总issued≤8，失败不退attempt。direct setup/window两个入口都只登记request，不做pmemsave。每个旧pub永久独立retired，仅全局最新、当前slot、submit_event>anchor且submit_sequence可核对才委托原039完整停点/selector/G/mapping/SHA/PNG/CPU恢复守卫。先delegate便消费阶段，strict拒绝可耗阶段但无实际读取则不虚增issued。没有增加flow wait，缺新swap须记missing；region-active仅方向期间候选，不是边沿前ready画面，date-return也不自动计HUD。
- 新gpu046_probe固定045完整输入链，继承044对象总预算和039严格reader，再装046外层。完整check-inputs的1507身份相符（7537行输出）；512event/600s保持。新case132已核无目录且VM锁空闲。后续仍需实际地区保存、日期、新HUD、自然MENU往返、MENU返回后128个不同raw tick及第二独立新盘。
- 实现及启动安全点提交9999b22。132仅event1自然vCont;c→T05thread:03，实际CPU2 PC130004、指令身份匹配；原自然装载全量hash检查要求CPU0，遂在任何loaded-program导出、对象、图形或输入前安全停止。没有修改guard或客机CPU。owned QEMU exit0，终端prompt、VM锁空闲。保留132而不复跑；下新盘133保持相同已核验046输入，以区分早期自然调度停止与046图形行为。
- 132封存SHA observation `0e89f8d20ad75855d25581738ba8b5bdac80fdf9f392fd8e0678ffea81c9e5dc`，manifest `30058a5d4d40e6a9fdbd259e0be753020ada90291d68eb107c7ddb5e5e2650f2`，trace `084acc7d93b777aaffd3e8fbb6e34d2d5fe79d1038f3dc9cbbb9008755e3d81d`，RSP `ebaed987d36243e4e388bc4bc016cbffe35c908e7dcb7ae2ff1f86bbf4f3fc14`。独立只读审阅真实inputs/configure全部通过，闭包确认使用035的_ORIGINAL_DEPENDENCIES及046binary/plugin，实际MRO046FrameObserver→044Budget→039Frame，未改冻结父文件。

### explore-133：容量33通过，新unsupported边界与采帧生命周期缺陷

- 132早停封存7720ead后，相同046输入在独立133新盘仅运行一次。自然装载CPU0通过；ready413，held602方向，自然router/leaf进入后batch117..118建立实测六个新范围（seq28..33），122/124/126继续真实发布/IRQ。最后126 SHA `79076b08104ddc5c8db97687ca11d706be2ee2d6c4eb1c46711961bef221f915`。batch127输入lane SHA `6c10d432d2eb40be087bcacc8bfaba7dfd30775002fc7cb82a639ca65144cb2a` / `d4bbaf61d64182cf0770d5532d4eee4b0c917d5e7b8aa9e9033b66a0f02918a6`，trace29488首次fault reject0/failed0/skipped4，未发布。此为未支持图元新边界，不是容量或metadata预算；未取得127全命令payload，不从摘要猜具体语义。
- event449 scan处check_gpu_health停止，方向仍held、没有idle/after/final/地区保存；reader used85448/remaining2077240。QEMU exit-9，终端回prompt，独立VM锁空闲核验，133永久封存。没有读取故障后RAM补图、清fault、伪造IRQ或修改guest。
- 本轮零PNG。root发现046生命周期误判：gpu_probe.observe_consumer_stages先调用父DMP流程，父finish('dmp_producer_streams_captured')只是中间完成，再继续GPU；046 finish却将全部pending阶段标missing，initial无法采集并retire旧pub。region-active在413后可以重新armed，但117–126只见scan/submit停点、无合格swap-return，所以严格拒采。047新adapter仅机械重命名并把收尾移到observe finally，保留全部policy方法；23host用例包括中间finish后仍能初始采帧、正常/异常观察退出才missing。
- 封存SHA observation `18e023382fee8b53c29bc968a2f3b3d910db4fe13b59faee5d5304eeef602d23`，manifest `147f208aabadcc098fd738ef2f2c3eac9dbfbc4f898bf351895f252bea1abe7b`，trace `20f2a9488ea2dff598c03117154c42e15d8534eae321db484c9a618aac7ee30d`，RSP `47510bc949ce60b45cee5046d14dc6f265fef59e03f48930b7b25a7e55124742`。下一候选134，047只加有界unsupported诊断和上述采帧生命周期修复，event512/600s及device读取/拒绝语义不变。
- 后续预算只读预审（尚不实施）：128个post-MENU distinct scan最低需要256执行events，不能沿用日期边界或单个已用ScanStops256额度；双MENU自然输入理论最低另104events，且需视觉HUD/菜单谓词及新swap，故当前512难承载全链。全局event上限另受native main和044 Budget双门；仅改runner参数无效。必须先取得实际HUD/预算边界，再以新有限adapter/入口及新pins处理，保持每次held按键128elapsedtick/256events，不把去重128扫描数当同一限制。

### GPU047：有界unsupported诊断和真正观察退出收尾

- 新device SHA `80581ef198ec1b36b3e9c1e08339dae2c4983e9a33eb055a5ee509935fbbdb65`、DMP `be16c347690864047097eb25e800b3060044d5d43b5b6edaf1d4bd40612e3dab`。去除新增诊断后device与046逐字节一致，DMP与043 token一致；只给draw传入现有job并在原unsupported返回前记录。每VM最多8个去重(pair,job)，每条412个effective寄存器（value/written/known）+header/path共414行，总3312行；path最多64个host snapshot bytes，不额外guest读取。core reset不refill，FAILED不改分类，渲染预算/回调/IRQ保持。
- root与独立review各31/31 host测试通过：19种unsupported及6种非unsupported真实draw与冻结实现比较result/raster/banks/device非diag字段/guest字节/全部回调计数；20项继承bitmap以047device提取运行，另4项empty integration仍043parser。新047frames SHA `eaee2d5cb389d865482a71615d856f13c1e0af7035763fca7b36b18d28355fb6`，23项回归通过，observe finally才标missing，中间finish不消费initial；其余方法/8次上限/strict039保持。
- 新输出及staging此前不存在，recipe `340682d1e87d29b46d40fdf04d8f2992258919f712a5e0c8cd5e4bd22253d4ed` 经wrapper只构建一次。binary `56da06a420bfa764d43cae042e0f8f70666c36721ea3ae52c6d36b9948db2dd4`、receipt `471ccf2adc01d1d8d0ded6d4640f57e3eac888379a88fe1a0f01109b01859c92`。233sources/1036reused/14路径替换/63defs606imports实际核验，完整runner check-inputs1516项全部相符。下一独立盘134，不复跑133；默认512events/600s不变，仍需真实渲染/日期/HUD/MENU/独立128tail和第二新盘。
- 独立实际post-build审计v2通过，验证2691个不同文件SHA；真实inputs返回1509pins（main check-inputs含基础项1516），configure依赖闭包的035 ORIGINAL对象身份及047 QEMU/plugin，MRO047→044→039无046，严格selector仍原staticmethod。实际recipe重建216父审计/冻结copy、双overlay、13production及233source全等，14路径替换及1036reused set/hash相符；audit禁止全部process入口及写文件。首轮审计仅误拒冻结系统libz在workspace外，root仅对经父清单set/hash核实的reused loop修正路径限制后v2通过，原失败JSON保留。未启动VM或改变构建输入。

### explore-134：047初始严格帧恢复，地区等待窗口安全结束

- 实现及启动安全点67e8612后新盘134只运行一次。event23/submit19/batch5真实严格PNG issued1、SHA `da18db0bb1bd1458414a0bdafa255c4dd49a8a8f5be077a640f0eac4e13ecf14`，root目视为“Please set the time zone / Set”，不是HUD。047生命周期修复生效，未达后继阶段在真实observe退出才missing；无旧publication补读。
- outcome `gpu_region_ready_wait_limit`，32条region_entry_wait，event441。RTC外线release379/readback true，modal在437才回0，437/439/441 ticks1726/1741/1761连续全ready仅3个，原4个门保持，所以没有602方向/地区保存/日期/127提交。最后发布116 after `608b6884fe7641b1c0f11d3e77b523a116eb45962f7027b4e7e25b4189660104`；trace无S1_GPU fault及diag47。不能从无诊断排除133的unsupported。reader79808/2162688、remaining2082880；不是eventcap或对象预算失败。
- owned QEMU returncode=-9，PID56635已不存在，终端prompt、VM锁独占空闲。封存SHA observation `5a0007ead699562175e011ddda322a3f0c7bfca7c420c961e804133ee6b2c79f`、manifest `3b1f13fbce3fa954916b404620a617e3ee5135ffe9167fc65a2b7d64cfdb35fe`、trace `0a4d492bdc1681af21d30a9df50799c266fdbb6af618258e60ee18801c4066aa`、RSP `f1f6a18199a7800db49bd418cef55a9772687a53d01646ded8be8e5438251a6f`。134永久不复跑。135已核目录不存在，保持同一冻结047配置开独立盘观察自然调度差异，并继续实际unsupported定位/HUD目标。

### explore-135：自然地区ready，path_edges实际诊断已取得

- 同冻结047，独立新盘仅运行一次；32样本上限内24个样本就绪，最后四tick1704/1734/1751/1762、event429。RTC release/readback、全部ready/electrical门保持；无需改变等待。602方向边429/readback602，随后因GPU fault停止，方向未完整release/after，不计地区改变。初始严格batch5 PNG issued1、SHA同134，root目视仍为时区提示，无日期/HUD。
- trace29979真实发布batch127，SHA `2181a57c5df3a1ba36d0090e6804a09ebc993eac0cd455f2ad0633a0d929f93c`。随后batch128 lane0 DMA09b89280/80832B SHA `740bd6583c963548dc142fbf9a7ee444b60bac4c17af1f85553ceef89e032135`，lane1 DMA09be8f00/2816B SHA `39514bbb30dfe94fbbcfca1ae2f6deba51ff2eea29401304a6d0877546805067`。diag47四条均pair128/jobs1..4/path_edges/edge_count8192/valid1，预算33554432尚未计cost；fullpath各20396/20116/20116/20116B，仅留64B且truncated。日志足以定位路径阶段达到边上限，不足证明首个失败分支；不能盲扩cap或忽略路径。trace31647 fault reject0/failed0/skipped4，未发布128；event463原health守卫停止。
- reader used87808、remaining2074880，event512未耗尽。QEMU exit-9、终端prompt、VM锁独占核验空闲。封存SHA observation `8abbe291baf69be2540d024b896242e8f88954e83879272e356c3d1e8c279e1b`；manifest `7ea78a7cd39364fd7e223713ad78749794d4cc5d562a2eeec299f165ce2333fa`；trace `632bf0a599c8c0031c6629e9cee6445d888e0a4b8ed3b5a598d273507fc23343`；RSP `190dc20c9916065275838e4bebf327bbabe07af0bb3db9cb5ec82f3109155784`。135永久封存；下一048先增加有限host fullpath diagnostics、零额外guest reads、不改render，再推进新盘136。

## 2026-12-18 explore-154/155 日期状态链恢复

154 event1 CPU2触发原CPU0 checkpoint保护，无输入，QEMU=-9。155 新独立盘使用 gpu051_body_input_probe.py --activate-reviewed-budget --case explore-155，等效149实际未激活released-cycle的配置；固定1024/600/4259840，未改旧盘。149 event774实际为swap入口0x38f5e2，并非queue retry；宿主仅将其交给原swap校验，队列/tick/事件/fault保护保留，12+66项测试及输入pins通过。155没有held graphics，不能宣称覆盖该修复动态分支。

155 event248 modal14；300初始化编辑；真实ADC后320 date_buffer=e3070101010000（初始e3070101000000）；377 modal9c/saved1/clock_valid0100；410/412原clear/return checkpoint；434/tick2988 route1/modal0/saved1。CENTER边沿97/111、207/221、260/274、332/346、389/403，均释放。未记GPU fault，outcome=gpu_menu_origin_window_observed，QEMU=-9；随后被动8 scan窗口不是MENU输入。证据目录 `_scratch/s1-explore/explore-155/`。只有guest-5-88cbe800.png初始截图，日期截图请求未读像素；HUD/MENU/返回128及第二盘完整复现仍缺，PASS=0。继续有界新盘补映射探索截图及自然MENU。

## 2026-12-18 explore-156–161 clock提示图与增量swap观察

156/157（gpu051_ui_probe）地区32次被动窗口结束，157只有最后3个ready tick；无fault。UI入口对已读回、位于后半窗口的晚RTC释放最多追加8次released scan，仍4个ready tick，旧入口默认32次；不延长任何按键hold或总预算。

158 event746/modal14、第三CENTER844/942，多个原swap成功后942在swap内continue超时，QEMU0；159 event728/modal14、第三CENTER838/936，同样超时，QEMU-9。两轮无GPU fault，原held128tick/256event/全局1024/600/4259840保护保留；不是queue retry，没有日期编辑。同步swap等待只监听graphics/return会隐藏原scan/router，因此下一版改为增量停点观察，未修改固件或输入消费状态。

160 event708/batch195新图 `_scratch/s1-explore/explore-160/exploration-date-prompt-event708.png`，目视“Please set the clock”；来自当轮live window/strict publication选择和physical mapping、pmemsave SHA/长度、trace/window/暂停/四核稳定、PNG回读校验，只标探索buffer像素，不宣称LCD/编辑器。随后event910/line36733真实GPU fault reject0/failed1/skipped0，输入清理退出、QEMU-9，没有fault后RAM读图。

161用增量swap：816入口后818确实保留scan/router及return断点，但当轮type1 worker submit被原followup_lanes(swap=False)保护拒绝，未放宽后执行。实际surface_submits224 packet type1/flag1、CPU2、入口SP3902118、worker SP38f7ae8/LR3cf781/R0=38f7b98/R4=38f7b68，符合既有双栈swap worker身份。最新修正仅在当前pending swap和自然stop/packet全匹配时、每swap至多一次传interleaved=True，沿用原G/producer span/descriptor guards；陌生packet/栈/重复submit仍拒绝。原caller/surface/SP/return1/slot轮换及GPU fault检查保持，尚待新盘动态验证。161QEMU-9无fault，date-prompt新探索图已封存，日期编辑仍未到。

统一frame_readbacks最多8attempt；快照publication若早于当前UI事件显式记录，不当作新UI绘制证明。自然MENU adapter本身没有已证明open/return谓词、不会发第二MENU，接入不等于通过。75 GPU051 +12 flow +5 menu宿主测试通过；pins包含新adapter。156–161 observation/manifest/trace SHA清单 `_scratch/s1-coordination/pi-dual/a/sealed-156-161.json`；161 observation=1fb694808f2a6ef025f6da33f5dd19081224a7a91168c89f1306d5232dd3a6d8，manifest=a40a18527cf109ee72c626cd3b6af0a8c461ab58155fc1ef8a7801419d209215，trace=0cd7c653c4503fe8213b59ce21d32d7ed6ad88973946ea70c5e73716aad29c11。日期状态链最佳仍155，PASS=0。B意向出现时已延后一次启动；继续遵守B优先及runner内唯一VM锁。

## 2026-12-18 explore-162–170 第三CENTER已消费，日期绘制新fault

162/163每轮5次增量held swap及自然type1 worker/return/slot轮换全通过，保留scan/router可见性。第三CENTER scan包含1000但raw/logical尚未出现10，129/136 elapsed tick原保护触发后释放；无fault。164地区32窗口耗尽/QEMU0；165同类held保护/QEMU-9。紧凑JSON仅省完整检查点空白，继承原字段/频率/预算及清理最终报告，163数据host测pretty0.178s、compact0.027s，不把host优化宣称guest修复。166一次converter诊断被首CENTER消费（1000→10），随后地区ready不足；下一版限open_date一次。167第二CENTER释放后等待date modal的原256stop-owner预算耗尽，QEMU0无fault；不延长hold。被动region仅UI opt-in为RTC外线release读回后最多8额外无键scan，仍4ready tick，非旧入口默认改变。

168第三CENTER真实转换entry862/return864 r0=10；870/872真实raw10/路由消费，874 checkpoint555b16，876 66f78e/modal0。906 trace35469真实GPUfault reject0/failed1/skipped0，QEMU0；无编辑合格图，fault后无RAM补图。169第三CENTER converter return926 r0=10、936/938同checkpoint；released旧同步swap entry952内continue956超时，QEMU0无fault，非PC/flags修补。170将所有UI swap包括released复用同严格增量观察，不影响启动首次同步swap；return880 r0=10、890/892日期打开checkpoint；event928 trace36582 GPUfault failed1，QEMU0。三轮全有clock提示探索图、没有日期编辑器/HUD图。

168/170 fault前自然submit均flagged type10、双lane384+2624bytes（rawcounts60/290），分别DMA09bc8cc0/09c0f900和09bc08c0/09be6a00；这是本轮日期绘制的新失败边界，不从已耗尽diag28推断具体job/guard，也不扩写152。后继拟只捕获一次该类当轮fault前producer流，沿用原mapping+131072共享流预算、对象/执行/fault保护。79项GPU051与12flow测试通过。162–170报告/manifest/trace的SHA、owned pid消失/返回码保存在 `_scratch/s1-coordination/pi-dual/a/sealed-162-170.json`。正式PASS0，日期保存返回状态最佳仍155；继续新盘，不阶段交接。

## 2026-12-18 explore-171–177 Clock Set编辑器探索图与小时真实修改

171第三CENTER原128tick保护，QEMU0无fault；172真实进入date，fault前完整mapping/stream capture384+2624B（followup-255-0/1），SHA7aedbddf…/aa3a1f0b…与170相同；remaining45696，共享131072 stream cap不refill。172trace35718 failed1/QEMU0、无fault后图。交叉原target函数和17条object target/16个unique，推断第17新96×88目标受历史槽16限制。新build_gpu052不改冻结source：读取父body-child与源/复用1036输入，复制生产源，仅编译GPU对象/重链，独立输出gpu-052；唯一接受差异OBJECT_SNAPSHOTS16→17，新增一次host metadata capacity诊断，未增16MiB缓存字节、不驱逐、不改别名/代次/范围/IRQ/绘制预算。host实函父16拒第17/子17允许且第18拒，坏alias/stride/尺寸/overlap/cache不足仍拒；3测试通过。052binary6878d7574fcfa4c670473a190a8db50f8711515461b762712d210eafaf8acbef，receipt84eaf11b5ec6c2a978b3a639bcf9f13c79ae63cd46866387f85a3bc5e6910d44。

173入场路径检查拒绝、无盘无VM/无case目录，不复用编号；随后check-inputs发现native inventory只允许workspace，3个父清单精确system link lib保持receipt哈希并入场重验、不混入native executable pins。174到date modal14，原run/step预算停（第三CENTER未按），QEMU0。175第17目标0a07d000真实object绘制与RGBA消费，batch256主发布after e8763764ff3ffc50db4b3ef680d226b29b56d502f9c5d34afe00591d03d3a0b3；下一0a085400明确diag52 occupied17/cap17/cache463360/cachecap16777216/slot_missing1，trace36189 failed1/QEMU0，故容量根因已动态证明。

新build_gpu053复用同配方，仅为已测第18目标再增加一槽、不改052证据；实函测试新增第18成功/第19仍拒及所有既有拒绝通过。binary bfc88fc805125642261653d95c9527d32b1834923b402a5666089e1cfd524f61，receipt65a8802945e9f98f0e8092516664a0e435ba25d547402c18a1512494a396a9c3；两版readelf仍63defs/606imports、仅原natural-event允许size改变，无新符号。176event1 loaded checkpoint非CPU0，原保护停、无输入/QEMU0。

177event898/900日期打开，960取得`exploration-date-edit-event960.png`，目视“Clock Set / 0:00:00 1.JAN.2019 / Style”，小时高亮。publication/mapping/长度SHA/停止四核/PNG回读校验在fault前完成，但只是Guest探索buffer，不证明LCD/UI PASS。真实方向ADC5后event966/968、PC670724/670744，date buffer e3070101000000→e3070101010000，实际小时修改。随后event972/trace37061 GPUfault reject0/failed2/skipped0，两次明确denied R 08cbe800 n7680000，current target09411800；这是编辑重绘要求另一主缓冲区原mode2拷贝的新边界，不等于两个纹理损坏。停止输入、QEMU0，无保存/退出，无fault后RAM补图。后继先只捕获一次当轮编辑重绘双lane及mode2上下文，再建立严格published-main拷贝条件，不大开frame RAM allowlist。81 GPU051+12flow+5menu、3+1容量tests通过，完整pins通过。171/172/174–177报告/manifest/trace SHA和pid gone清单`_scratch/s1-coordination/pi-dual/a/sealed-171-177.json`。PASS0；保存返回状态最佳仍155，继续授权不阶段交接。

## 2026-12-19 explore-178–181：编辑器、主槽mode-2复制与原步进预算

178在date-edit checkpoint后捕获完整6080+6208B双lane，stream cap由45696减到33408；CPU2自然submit `(kind,flags)=(10,1)`，trace两次拒绝DMA08cbe800/7680000、活动target09411800。逐packet解析为mode2 `RGBA 0x001b0020`、1600×1200源另一主buffer，导入另一双buffer，解释GPU051拒绝来自缺少严格main-buffer copy上下文。

GPU054 build独立孩子严格要求CPU2/双live lane/无pin或小图/全程target jobs同一活动主槽、mode2所有关键寄存器 written+known、源严格为另一实时主槽、G/W/descriptor原字节稳定且低高物理别名重验；copy必须整帧精确源地址和7680000B，每batch最多8次，每次permission先消费、attempt含失败计数。未放开一般frame RAM。179/180无fault，但原region ready窗口耗尽，未到UI。181编辑器探索图event944；date buffer事件952变`e3070101000000→e3070101010000`。GPU054 trace验证两个真实mode2 source transfer (`09411800→08cbe800`，7680000B, attempt1/2)，无fault，预算检查后因CENTER run/step原保护耗尽，未开始submit_date，无saved证据。

## 2026-12-19 explore-236：GPU077 越过旧128槽并完成确认返回，镜头触点与MENU仍未闭合

- explore-236 使用 GPU077 binary `453dfffd048aa33284621ac19e8407d21c0bb2b69ce9c2557b4b7cddca770843`、receipt `9c80f6e23cf005821c822129f941e10e5b6d1bd947813631378ce7e033891b01`、全新独立盘和固定 `1536 events / 600 seconds / 4,259,840 object bytes`。manifest 的 seed、QEMU、runner、stage 输入均保持 pin，`disk_copy_verified=true`；QEMU 返回0，运行后 `vm.lock` 可独占，未留活体进程。
- 地区真实选择为 event491 的 `region_index=2 / mirror=0200 / option=00`。date-edit 在 event962 arm，event980 取得当轮新鲜 Guest buffer 图 [_scratch/s1-explore/explore-236/guest-271-89411800.png](../_scratch/s1-explore/explore-236/guest-271-89411800.png)，目视材料只证明 Guest buffer，不证明 LCD/HUD。date buffer 在 event970 从 `e3070101000000` 变为 `e3070101010000`；event1089 提交后 `saved=1 / edit_gate=0 / clock_valid=0100`，确认 modal9c 随后实际返回 event1226 的 `route=1 / modal=0`。
- 这轮没有 GPU fault，没有使用 fault 后 RAM；`date_setup.post_return_scans=[]`，event1226 只是确认后的首个合格扫描。GPU047 stage ledger 的 `date-return`、`menu-open`、`menu-return` 都是 missing，不能把 date-return 当 HUD 或 MENU 证据。
- GPU077 trace 在确认后继续记录对象生命周期至 `object event=8 seq=341`，没有旧 GPU076 的 `SLOT_LIMIT`，也没有 `S1_GPU fault`。对象观察预算为 `235836/4259840`；GPU077 的 4095 地址/4096 event 设计已在该真实轮次越过旧128地址边界。其余 GPU 结构读取仍受1MiB累计预算约束，不驱逐、不伪造 Guest 状态。
- event341 的实际操作已单独核对：runner 对 `/machine/rtc-peer` 写入属性 `lens-release-input-high=true`，写前 state 为 `modal=0x4a`、`route=32`、`raw=0`、`logical=0`、`key_mask=0`、`transaction_busy=[0,0]`、`spi_shadow=0x2218f780`、`sampled_byte16=1`、`dedicated_rtc_released=false`。SPI044e wire bit0 读回为高，但 `meaning` 明确为“original latch and guest fields unchanged”。这是触点通信/检测对照，不是机械释放按键，也不是真正无镜头流程；不能把它解释成跳过镜头警告。
- event1226 之后的自然 MENU ADC0.5 观察只改变了该外部输入：按下值0读回0，event1256 的自然转换也读到0；event1264 过滤器出现 scan bit，但 event1268 mapper 的 raw source 仍为0，event1226 的 route1 没有改变。最终 `menu_open_qualified=false`、`menu_return_qualified=false`、`return128_qualified=false`，错误为 `ObservationError: MENU raw scan tick budget exhausted`。真实菜单打开、返回和返回后128个不同原始 tick仍缺证。
- 封存摘要：`native-observation.json` SHA `af628fd7fb571dea222caf94c9c478937b3d71bc74688ac1cccc8b8bf124b1d4`，`native-manifest.json` SHA `b0548dec4f4f071fad3a49d2c0c640a578b414e68a2317789162c1eb16effe39`，trace SHA `eeeeda32d77fae04749e07a884a19a8b2cacf76f3e8335587479eb0804665505`，execution-RSP SHA `19408a56d6da365a6259c70146b20f742b9ca5bbd69ea8dbe0d831a6c6468c31`，date-edit PNG SHA `f2d5a6387880133dbc394f2eae24a8693fd87b382f34c3910b2e21a8b76941da`；原始文件均保存在 `_scratch/s1-explore/explore-236/`。正式 PASS=0。

## 下一动作

先固定 GPU077 A 源码、更新 CURRENT 和本记录并本地提交；随后以新编号、新独立盘和唯一 A owner 做单变量镜头对照。保持原厂 SPI shadow、机身全按 idle 与 ADC1 ch4 默认值不变，只改变经证的镜头触点/机械检测输入来源，分别记录是否出现未正确安装镜头警告、真正无镜头焦段设置提示及后续绘制；不以任何按键跳过警告。主界面自然返回后，再推进新鲜 HUD、自然 MENU 打开返回和post-return 128 raw ticks，保持探索与正式验收分账。

## 2026-12-19 16:28 · A 线手动接管，GPU077 HUD 按键

- Pi 已在 explore-256 之后停止，B 线暂停。250 与 256 的 HUD 输入均在 48 次绘图交错后停下。256 在 event 1278 的 router 是无关事件，但 1280 的实际提交停点已经同时读到 raw/logical 0x10。不能据此认定 MENU 已分发。
- 新 gpu077_menu_tap.py 沿用原四个 distinct ready tick 门、128 tick 按下上限和 1536/600s 全局约束。在原生扫描或已验证绘制执行停点联合采样后立即松开，保留 QOM 回读。只允许已释放的连续有效提交进入后续有界被动窗口。新画面仅在页面改变后申请 menu-open 原有严格信用，须复核。--remote-idle 为单独 ADC1 ch4 对照。
- 257 核对 23988 项，首次时区 CENTER 时 key_mask=256 停止，没有触达新逻辑。gpu077_menu_entry.py 仅复用本进程同路径、同设备/inode/大小/权限/时间戳的大文件配方摘要，正式 verify_inputs 前丢弃并恢复原 digest，原全部准入检查保留。主机 30 项测试通过（菜单、配方、原 explore_control）。

## 2026-12-19 接管 A 线，explore-257 至 261

- 257、260 首次 CENTER 前后出现 key_mask=0x100 和 transaction_busy=[1,0]。258 在首次按下前达到等待上限。259 使用 --remote-idle，走到日期提示，持键 elapsed=137 触发原 128 tick 保护，已释放。各轮为独立盘，不能用这些差异给 ADC1.4 定因。
- 261 原厂日期提交并确认返回。GPU047 date-return 在 event1192 后验证 submit1260 / swap1262 / batch353。目视 `_scratch/s1-explore/explore-261/guest-353-89411800.png` 有拍摄参数、ISO 和电池。clock_valid=0100，route=1，selector=0x1001，modal=0。
- event1296 按下，1310 的 raw/logical=16/16 且 GPIO 低，同停点执行释放并读回。两段释放后的连续图形工作跨过旧的 48 次限制，分别是 1308–1405、1405–1501。1522 raw/logical=0/0。未观察到菜单选择器切换或预期 event2/key7。batch452 有 739487 次像素写入，未采到对应图，不能确认菜单。1536 事件结束，runner exit 0 只说明观察完成。
- 261 的首屏私有 prompt 仍绑定旧 CheckedCenter，两个初始三元组实际为 95/97/101、107/109/113。后继通过原 gpu037.bind_prompt 绑定相邻扫描窗口，沿用原窗口放行条件。另在采键释放后申请一次自然换帧，不依赖 selector 先变化。menu-open 是采集槽名称，不能据此判定图像内容。34 项离线测试通过。G2 未评估，正式 PASS 0。

## 2026-12-19 16:49 UTC+8 首屏接线与日期按键时序

262 初始三元组 107/109/131、131/133/137。共用的扫描真实存在，没有重复执行。原输入门仍忙，未施加按键，等待到界。263 初始三元组 97/99/103、103/105/109，首个 CENTER 109–123 成功进入地区路由，第二次 411–425 后到日期提示。open_date 在 event862 按下，940 才出现下一次 scan，已过 121 tick。950 达到 129 tick，释放，未进入日期编辑。两轮均未到 HUD，1846847 的新采图触发路径尚待动态验证。

对照原始 ui_stops 中按下时及之前的最后四次 kind=scan，计算末次减首次 tick。此窗口在实际边沿处结束，区别于更早的 released_ready_gate。第二列为这四次的跨度，第三列为持键至下一次 scan 耗时，末列是到释放为止的 elapsed。

| explore | 按下前跨度 | 下一次 scan | 持键 | 结果 |
|---|---:|---:|---:|---|
| 249 | 112 | 53 | 108 | 进入日期 |
| 250 | 101 | 32 | 79 | 进入日期 |
| 256 | 126 | 61 | 97 | 进入日期 |
| 259 | 163 | 94 | 137 | 超时 |
| 261 | 116 | 62 | 96 | 进入日期 |
| 263 | 143 | 121 | 129 | 超时 |

这六轮属于事后挑出的对照，无法推断因果或通过率。下一次可在 open_date 最终低电平之前检查上述窗口，若跨度超过 128 则保持释放，有限等待全新合格窗口并复验原门，禁止重发已施加的边沿。不要延长持键时限。首要目标仍是获得拍摄 HUD 之后的新画面并目视确认内容。

257–263 各自 vm/qemu-trace.log 未找到 S1_GPU fault。259 与 263 的 owned_qemu_returncode 为 -9，均有 CENTER 释放记录，退出不能计作正常。其余五轮为 0。261 的 native-observation.json SHA256 为 1fc91fe8233fdefa8d948d1c2312c45001d57d0275d557cff3eef2662b7f210d，263 为 c1ec9910333cfde8457937262fc77621575eb64ec923e9f455ee3779ec4b8718。

## 2026-12-19 16:59 UTC+8 释放期间选择按下时机

新增 gpu077_menu_paced.py，原日期按下前的 release pair 完成后读取最后四次 scan 跨度。超过 128 tick 时保持释放，最多再观察四次 filter + scan，复查原始状态及释放条件，不重新施加已发出的按键。gpu077_menu_prompt.py 另将时区首屏最后一次已验证的就绪 scan 用作首个三元组起点，必须匹配现场停点、CPU、PC、输入及 UI 状态。原始上限不变。44 项离线测试通过。

264 首屏在 event121 等待分发时被门控停止。265 首屏 event111–123，低电平经过 140 tick 后保护退出。266 首屏共用真实 event93，形成 93/95/99、99/101/105。因 99 至 105 的扫描跨度为 104，继续观察到 117 才按下，129 已出现 mask=256、raw=16、logical=0。三轮无日期时序验证。

## 2026-12-19 17:07 UTC+8 首屏事务恢复与日期窗口

- 267 临时使用 taskset -c 4,6，首次按下后 146 tick 超时。后续恢复默认 CPU 调度，不能据此断言宿主影响大小。
- 268 用 gpu077_menu_settled.py 在 tick >=1000 等待四个合格扫描，1064 尚可用，1097 已转忙，未按下。固定时间不能保证避开忙状态。
- 269 改用 gpu077_menu_cycle.py。在时区 modal 0x23f 先实际观察 key_mask 的 0x100 位与 transaction_busy，再等四个已恢复的就绪扫描。event139 tick1008 观察到忙，181/201/203/205 就绪，217–231 按键完成，随后到达地区及日期提示。
- 269 的日期采样 [2746,2792,2815,2852] 跨度 106，按下 event790、释放 888，仍在 elapsed=134 时停止。推翻仅凭前四次跨度 <=128 就能保证按键在限时内分发的假设。264–267 QEMU 返回 0，268/269 返回 -9，六轮 trace 均无 S1_GPU fault。
- 后继 gpu077_menu_defer.py 仅要求日期提示先观察六个释放扫描，保持原 16 次就绪检查上限、四次被动窗口上限及持键上限。以 released_ready_gate.required_distinct_released_scans 和 qualified 数组为准，继承的 meaning 文字固定写 four。49 项离线测试通过。

## 2026-12-19 · explore-270 Lock Lever 提示后的原厂输入追查

- 监督者目视确认 explore-270 batch316 为拍摄 HUD；MENU/SET 按下/释放后自然 swap 的 batch414 明确显示橙色 `Lock Lever`，没有打开菜单。`native-observation.json` 记 MENU/SET edges event1258/1272；date 保存成功，runner 正常完成并释放 `vm.lock`。新鲜图片路径：`_scratch/s1-explore/explore-270/guest-414-88cbe800.png`。
- 核对原厂 V2.40 `03_program.bin`（SHA `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`）与仓内字节审计：快门全按 `0x7f081038.bit4` active-low→raw `0x2`；半按 `0x7f08103c.bit4` active-high→raw `0x1`。它们分别属于 shutter GPIO 路径，不能解释 Lock Lever。镜头释放由 `/machine/rtc-peer:lens-release-input-high` 独立承载，也不是机身操作锁。
- 原厂 scanner `0x2e2a30` 从 GPIO `0x7f081c2c` 读取 bit4 并写入临时扫描记录 `+0x28`；另一原厂路径 `0x2e2b60` 从 `0x7f081c4c` 读取 bit4、反相后写入记录 `+0x1b`。`C10840` 端口表分别标记 C2C/C4C 为 pin ID `0x169/0x171`。这两处是操作锁候选的原始采样来源，但消费者用途与真实机身默认电平仍未确认。
- 反汇编 `0x2e1c54` 的 Q274 组包路径后发现，已有笔记把这两路直接说成 Q274 `+0x34.bit11` 的说法证据不足：该函数从记录 `+0x11` 取值，反相后写入消息 `+0x34.bit10`，并清除 bit11；尚未证明该记录字节来自 C2C/C4C。按此原厂路径纠正假设，不再用 `+0x34.bit11` 作为已闭合链路。
- `0x7f081000` 走 `0x3816f0` 主电源拨杆路径，因此排除为操作锁首选。当前 GPU077 已有 QOM 输入模型允许单独驱动 `s1-input-gpio-7f081c2c-bit4` 与 `s1-input-gpio-7f081c4c-bit4`，无需先改构建。项目现有材料未把 169/171 命名为 Lock Lever，也没有记载其真实机身默认电平或对应的 Q274 消费者。S5 的 `7f08040c` 是 AF/AE Lock 线索；explore-270 的 `s1-key-inputs-idle=on` 下仍见 Lock Lever，因此不足以作为该锁输入结论。
- 接管时下一个空号为 explore-271。`_scratch/s1-coordination/pi-dual/a/status.txt` 当时仍写 explore-256 RUNNING，`steer26.txt` 不存在；已以本轮授权更新状态，保留此不一致记录。当前不从名称猜值；下一步继续追踪 169/171 的原厂消息消费者与硬件读回默认值，再选有原厂证据的单变量 QOM 对照。没有写 Guest 状态、改 dispatcher 或放宽按键保护。

- explore-271 的 A 线单变量 wrapper [`gpu077_gpio_7f081c2c_probe.py`](../tools/s1_explore/gpu077_gpio_7f081c2c_probe.py) 仅追加现有 QOM `s1-input-gpio-7f081c2c-bit4=1`；保留 C4C 未配置、GPU077 lens-release-high、busy-cycle、日期六扫描和 `gpu077_menu_defer` 的自然 HUD/MENU 流程、所有固定预算与输入守卫。Guest 开始前读取 QOM 并要求为 1，记录只声明 raw level，不命名物理控制。
- 运行器 `--check-inputs` 通过 23,995 项输入与 GPU077 binary/receipt SHA 核验。既有菜单嵌套在帮助初始化时暴露 Tap 类未继承 prompt 方法；wrapper 在内存中补回原 `GPUObserver.prompt` 后仍交给原 `bind_prompt` 重绑定，不改 Guest 路由/分发和任何按键边界。尚未创建 case 或启动 VM；下一空号 explore-271。启动前仍须查看 `a/steer26.txt` 并核对 vm.lock、case 目录与 owner。

## 当前实验状态

2026-12-19 17:00 后由 Codex 接管 A 线，Pi、B 线仍暂停。原厂探索，G2 未评估，正式 PASS 为 0。最新入口 [gpu077_menu_defer.py](tools/s1_explore/gpu077_menu_defer.py)，使用既有 run-in-ext4.sh --as-user 和下方历史记录中的参数，不复用旧盘。

- 264–267 首屏输入分发未完成，268 证明固定等到 tick 1000 仍会遇到忙状态。269、270 改为观察真实忙状态和连续四次就绪扫描，两块新盘均已完成第一次按键并进入地区和日期提示页。
- 269 日期按下前四扫描跨度 106，按下后 134 tick 触发保护。270 将日期初始释放就绪条件由四次改为六次，保留 128 tick 持键保护。
- 270 日期六次就绪生效。按下前四次扫描跨度 61，event842–926 经过 102 tick。日期提交 saved=1，确认后[拍摄 HUD](_scratch/s1-explore/explore-270/guest-316-88cbe800.png) 已目视核对。MENU/SET 在 1258 按下，1272 释放。自然 swap event1468 对应 [batch414](_scratch/s1-explore/explore-270/guest-414-88cbe800.png)，画面明确出现橙色 Lock Lever，未见菜单。runner exit 0，QEMU -9，锁已释放。

## 下一步

先查机身 Lock Lever 的原厂输入和默认电平，再通过外部输入复验解锁与 MENU。不要写 Guest 状态或绕过原厂门控。

## 2026-12-19 21:42 UTC+8 A 线单次 quit 的有界等待

Pi 已在 3b560a2 退出，保留 B 线七项原有改动。公共 qarm.QemuArm.__exit__ 在 quit 应答后直接 poll，进程仍在便 kill。以固定 qarm.py 的真实退出函数配合延迟退出的进程替身，可复现旧逻辑 -9。独立子入口 tools/s1_explore/gpu080_owner_exit.py 仅在原有 quit 同步调用返回之前给该子进程最多 5 秒退出时间；不添加连接、不重发 quit，到限仍交原 owner 清理。新 native-observation.json 字段 gpu080_owner_exit 记录 PID、应答、即时 poll、等待时间及返回码。仅在正常退出时允许成功的 runner 维持零退出码。55 项离线测试通过。

explore-280 的 25342 项输入包含新增入口。日期提示持键保护 elapsed=142，runner exit 1，未完成 UI 流程。单次 quit 应答 1.148 ms，after_request=null 表示当时仍在运行，wait 63.847 ms 后 QEMU 正常退出 0。足以证明竞态存在，279 没有该字段，不能倒推其实际退出时序。

## 2026-12-19 21:58 UTC+8 A 线 UI 复核及协议应答分列

281 使用 gpu080_owner_exit.py 和原六次释放就绪。原厂日期按键 127 tick，完成地区、日期、HUD、MENU/SET 与 HALF 返回。目视 batch308/354/368，返回后原始 128 ticks (3885–5449)。QMP 单次 quit 发生 ConnectionResetError，QEMU 在 wait 约 64 ms 后以 0 退出。严格入口返回 3，经受信包装脚本外层为 1。QEMU 9.2.4 源码 _scratch/s1-explore/device-build-001/source/qapi/control.json 的 quit 注释指出进程可能在发出回复之前终止。无法据此补记 ACK。

282 在新 gpu080_date_delay.py 中等待 12 次日期提示释放扫描，保留原就绪上限 16 和持键 128。日期按下前四扫描跨度 94，低电平到释放 119 tick。已目视 batch375/419/436，HUD→Image Quality 1→HUD。返回后原始 tick 4216–5844，共128个。QEMU 返回0，仍缺少 quit ACK。两轮均有实际进程退出证据，缺少严格收尾联合证据。

新增 gpu080_ui_record.py，严格模式只接受有应答且 QEMU 自然返回 0 的完整界面流程。显式 --include-reset 仅允许单次 quit 后 ConnectionResetError 且实际退出码 0 的界面证据，保留原 receipt、异常和限制，不修改旧记录或提升退出结论。核对原始 stop 身份、扫描、输入、swap、trace、RGBA、PNG 像素和关键输入 SHA。66 项离线测试通过。

## 2026-12-19 22:05 UTC+8 GPU080 独立盘复现

283 沿用 282 的 gpu080_date_delay.py。实测日期打开的释放就绪扫描为 12 次，按键前四扫描跨度 73，按下到释放 88 tick，已自然提交。目视 batch350 HUD、394 原厂 Image Quality 1、411 返回 HUD。HALF 释放后的 128 个不同原始扫描 tick 位于 4163–5916。QEMU 正常返回 0，单次 quit 遇到 ConnectionResetError，严格入口未确认协议应答。281–283 的 UI outcome 均为 gpu077_menu_return_128_observed，不能将其当作严格收尾结论。

逐项比较两块盘的 native-manifest，282/283 同种子、不同工作盘 inode，25,343 个输入一致，机型、环境、启动和观测设置相同。三张图各自在同轮满足 GPU 发布 SHA、RGBA、PNG 像素相符。两盘的首张 HUD 和菜单相同，返回后仅电池左侧横线区域 [852,952) × [651,661) 有 985 个不同像素。差异来源未判定。不得掩码或补画。

已将 281–283 的界面材料以保留连接重置的显式模式写到 _scratch/s1-explore/ui-records-20261219。分别通过 exploration_intake.py --publication 只读解析，每份核对 20 个文件，状态为 NOT_ADMITTED，缺 qemu.git_commit。无上游 Git 身份时保留缺项，不用 S1 仓库 HEAD 替代。附[精简证据索引](s1-gpu080-ui-pair-20261219.json)。操作见 [A 线 README](../tools/s1_explore/README.md)。B 线暂停，未发起正式系列、第三方启动或实机操作。
