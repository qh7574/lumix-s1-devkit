# GPU-032 / 033：预按自然扫描完整性

状态：EXPLORATORY。未验收真实 HUD、MENU 往返、返回后 128 个不同原始扫描 tick 或第二独立盘。031 构建及 113 现场见 `notes/s1-gpu031-execution.md`。

## GPU-032 与永久封存的 explore-114

032 仅修订探针，使用冻结 GPU-031 binary/receipt，不重建或覆盖产物。首个 prompt release 采样允许原 ScanStops 自然处理图形停点，缓存同一次状态，保留原 route/readiness、64 tick cadence、固定 128 tick anchor、48 event reserve、原 press/held/postrelease 和低边沿复查。宿主测试 15 项通过。原生 `--check-inputs` 通过；早先 wrapper 成功仅有终端证据，旧同名 wrapper 日志保存的是失败尝试，不能冒充成功日志。

114 使用全新工作盘与原绝对路径 wrapper。wrapper exit=2，报告 owned QEMU returncode=-9 为探针收尾。终止原因为 `CENTER predispatch exceeded 128 original wait ticks`。CENTER edges 为空；没有 MENU 输入、HUD 验收或后续执行。114 永不恢复、重跑。

- start event59/tick854 为诊断初值；第二初始 triple 尾 event71/tick1066 才是固定 anchor。
- event71 的最近8个停点均严格 prompt_ready，但 last4 为 scan954、scan996、filter1031、scan1066；真实观察到的 scan 差42、70，原64门拒绝。旧 expected-kind 断点选择可能漏记期间自然 scan/filter，因此不能把已记录的两个 scan 当成一定相邻的扫描。不能据此宣称自然忙已解决。
- extra triple 的 event73/75/77 ticks1102/1127/1182 均 key_mask256，readiness 为假。event79 tick1470，相对 anchor 的 delta404，立即停止；该 stop 尚未加入 ui_stops，但已留在执行及采样审计。guard 在每个已验证 until/step 调用 ui_state，后者自动 record_state，故原实现已经逐停点检查128界限。
- RTC sampled byte16 始终1，modal始终575；modal符合 prompt route，byte16不属于 prompt_ready 谓词。没有证据可把 RTC 差异认定为 key mask 或大 tick 间隔的原因。大间隔是真实观察，不能改成就绪。

| 114 封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 1158105 | f9e6a9fee3fd4ccf42af73199be8aca2dde19919f0c7ff02faf1434990ab1e19 |
| native-manifest.json | 705489 | af13db6d9e19c01fd90e6f55832fb8d2eadbcd0a21323ef8c5f73f909c4ecd85 |
| vm/qemu-trace.log | 1474228 | 9db7aeb486e4542b5e3b4c88d13a110e930d321af2b1fcfecad8c4b62782b47a |
| execution-rsp.jsonl | 8903 | fdfaaf8dafb9837d90b5efe406ce1cc17701e36fd48fc61f1399ddc54718861b |

以上路径位于 `_scratch/s1-explore/explore-114/`，保留原始内容。

## GPU-033 最小修复与边界

033 仅在第一次 prompt 预按上下文内同时启用原 scan/filter 两个自然断点，完整追加中间停点，再匹配原 scan/filter/scan 序列。辅助执行路径沿用冻结 ScanStops 的执行预算、parked step、watch/dispatch、自然 frames/ui_graphics、queue retry 拒绝和原报告写入。未增加 key router 断点；持有与 postrelease 恢复原方法。不能直接调用 `seek_release(None)` 替代，因为 None 是原 held 模式，会改变图形许可。

完整 filter 历史可能使 last4 仅有1个scan。033额外要求至少2个原始scan，使64 tick检查有至少一个实测 scan-to-scan 间隔；不足时继续等待，绝不以 filter 间隔替代。最近8项严格ready、原barrier、event+2、固定128 anchor、预算及原低边沿复查均保留。不会清历史、重置anchor、强行就绪或修改Guest状态。

独立只读审查未发现该限定上下文内遗漏原要求断点。新增11项宿主测试与原032的15项一同通过：使用真实 ScanStops、target-aware 模拟停点、真实 GPUObserver 自然图形处理 body，覆盖遗漏扫描机制、submit/swap、忙状态保留、128含边界与129首停、65tick拒绝、空间隔门、异常恢复和原press/postrelease。输入/状态/QMP/内存捕获仍为mock，不代表Guest执行或显示成功。

033 runner 审计完整032/031冻结输入链，再执行已固定SHA的033flow。loader异常恢复精确保留原 sys.modules 值，包括原值None。14项准入/loader负例由主代理复跑通过。最终原生与wrapper `--check-inputs` 均exit0，1248 pins全部匹配，两份日志SHA均为 `7d373aa55934d2d5482d5d271461e0cc952317f063e578361944e46c1ec46e94`；日志分别为 `_scratch/s1-explore/gpu033-final-input-native.log` 与 `gpu033-final-input-wrapper.log`。flow SHA `766ffc7f7a951e5992128a7c9bb52c3bd4f26fcc7b160a63008a92e9759c7559`，runner SHA `285a79282ceb75de07b6ec42d923b448bc62300c7cda7cd574a1f8c1717d4739`。随后启动全新explore-115；114未恢复。

## 永久封存的 explore-115 与 GPU-034 候选

115 wrapper实际exit=2，owned QEMU returncode=-9，PID481942已不在/proc。首差异为 `swap interrupted before qualified return`。event99为CPU2原厂swap入口，SP0x3902118、LR0xf6b2e1、surface0x5c67560；event100只step入口push，event101自然停在CPU2生产者submit入口0x3d2f4e、SP0x38f7ae8、LR0x3cf781、r0=r5=0x38f7b98、r4=0x38f7b68，代码与身份均验证。既有共用swap谓词的身份条件全部匹配，唯next_submit=27不在历史14/20白名单，因此停止，未step该submit。不能声称27包载荷合法或swap已返回。115永久不恢复、不重跑。

同case event55→57→59及71→73→75以相同身份完成submit14/20交错与result1返回。共同原因是观察器以历史全局提交序号限制自然异栈调度。034候选在新flow复制原swap处理，仅去掉序号条件；每swap仍最多1个交错，沿用capture_submit的当前自然stop、packet/G/producer游标、非重叠跨度和131072字节界验证；原14/20 descriptor pins不变。之后仍必须原CPU/SP返回0xf6b2e0、result1并step到0xf6b2e2。未重建binary。

115停在prompt初始quiet_scans，共用ScanStops处理图形期间；尚未进入033替换的首个CENTER释放观察，无CENTER输入。没有GPU fault记录，且surface模块未安装。不能把115当作033新scan/filter策略通过或失败，更不能当作HUD、MENU、slot轮转通过。

| 115 封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 1257262 | 1ca5f0d4340d5b86b6c1f870bc12fa31d8f0bb5e2717e8231787fb124b887cd6 |
| native-manifest.json | 706047 | ebaf342213f71cb34fa2908ad7c1156332f8ce70c4c29991a18ff0baceccfb1d |
| vm/qemu-trace.log | 1463733 | ee8939e7c6c881fba1ef286487134e48d5f02d0d77198ace3f94faade18e1a45 |
| execution-rsp.jsonl | 11388 | f6ba1503a1a705c43108a859a437f0b4d857a1982c29426445f6df564dfe7cbd |

路径均在 `_scratch/s1-explore/explore-115/`。manifest1248pins、disk_copy_verified=true，原盘初始SHA ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b。

## 独立 surface / MENU 组件

`gpu031_surface.py` 与 `gpu031_menu.py` 尚未接入114或033实际运行。surface的4项、MENU的5项宿主测试均已由主代理复跑通过。前者要求自然submit、完整publication、swap return、槽轮转与RAM整槽SHA相符，最多证明Guest window最后提交槽，不是物理LCD scanout。后者验证独立ADC0.5自然转换至filter/raw/packet/slot/key/dispatch的诊断链；所有菜单打开、返回和128合格标志仍为false，第二次MENU尚未实现。不得把这些测试或旧guest_frames当作HUD/MENU往返证据。

## GPU-034 准入与全新 explore-116

034只删除共用swap中的历史提交序号白名单。独立AST复核确认，其余方法体与原方法相同；从032/033已配置Observer继承，因此保留预按guard与完整scan/filter历史。主代理复跑034 flow 6项、runner 15项，共21项通过；继承032/033 flow 26项通过。测试使用真实capture_submit/producer_snapshot/followup_lanes，但停点、descriptor和RAM读取为宿主模拟，不能替代Guest证据。

034原生和隔离wrapper完整输入准入均exit0；两份日志各691218B，SHA256均为`b3318be29ff797eab4f810a21581684ffe179bce354be3d11444a9c6fc1cc0d2`，路径为`_scratch/s1-explore/gpu034-input-native.log`及`gpu034-input-wrapper.log`。冻结GPU031 binary/receipt未重建。新case 116准入前不存在，共享VM锁可独占；通过原绝对路径wrapper启动，512 events / 600s，wrapper实际exit=2。owned QEMU returncode=-9，PID490931已不在/proc；disk_copy_verified=true。116永久封存，不恢复、不重跑，不读取fault后的图。

surface保存首错修订由主代理复跑7项通过：父swap异常优先于次级save异常，pending始终恢复，正常swap后的save失败仍抛出。资格判定不变，仍未接入本次实际运行。

116进入033首个CENTER释放前的完整scan/filter观察：初始pair为event101/tick940、113/tick1099，额外triple被图形提交打断，未产生CENTER edge。event127为CPU2自然swap，128仅入口step；129为CPU2自然submit27，034保留的身份、G/producer与lane结构检查完成，130仅step提交入口。没有swap exit/result，不能说交错执行成功。131的vCont;c持续20.0034秒后被超时中断为T02thread:04；它不是自然breakpoint。128tick、全局512event与600s预算均未耗尽。

首设备差异在trace22644：`denied R dma=09ea7200 n=15360`，下一条拒绝09eaae00同长度；随后CPU2 doorbell ok=0/pending=0/ack=0，22647记录`fault reject=0 failed=2 skipped=0`。之前的window/lane与submit27一致（09b8d180/704、09bfd600/3200），可关联为本次自然提交。没有batch27发布与成功IRQ。20s超时是该设备拒读之后的现象，不能靠加timeout修复。GPUObserver.execute仅成功返回后检查health，异常路径未运行后置检查，故JSON无gpu_fault键不代表trace健康。CPU1/2在超时快照均PC0x21eb2a，不能据未经反汇编的raw bytes推断WFI或具体等待原因。

| 116 封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 1567492 | f97d76a3badcb666effbcb9a2d0ed926a8ebe1a56bc9e79885c2298f3622866c |
| native-manifest.json | 706605 | 25a1498187636fd576fa572685299992b6aed9473e019824da9b518fbfd1f37e |
| vm/qemu-trace.log | 3475916 | 79adf10e7029f4c23c3fe2d65bb68a50e14df756f1c546cf3e78e30e1e992f21 |
| execution-rsp.jsonl | 14770 | 29172d6104174b07a96a5d9e6246e9379a5ff90af177bdb53e7b93665e107e0c |

以上路径位于`_scratch/s1-explore/explore-116/`。没有HUD/MENU或返回128tick验收。

## GPU-035 构建与全新 explore-117

035仅从冻结031派生` s1_gpu.c ` overlay：完整读取两个live lane之后，普通主帧可按固定地址、几何、alias、RAM原字节及SHA复用已发布tile；12/14/20/21原pin分支、真实prepare nonoverlap、双lane完整dryrun及single-use snapshot约束保留。独立审查无阻断。宿主新增5项tile测试及既有11项空带synthetic测试通过；prepare/RAM页映射为stub，不能代替Guest证明。

原生构建exit0。设备源码SHA256为`48bce81899cb686f77fefb69b42654c3e2de3dce7e75f457be9f7c5aaff25943`，配方`build_gpu035.py`为`11bc639b3b15d2eb2adbb00937279d2b469015972537556c6a51aeedafc66837`；产物`gpu-035/qemu-system-arm`为`a0c5e116877e233a20d23e62e4eeb4be30a2650f63a52fdea1c0bd171ccd0aff`，`gpu-035/build.json`为`fc14291d43834aed6c867b10256020a1ddc3937691238651a11911256c983654`。主代理独立重算全部216 sources、1036 reused link inputs，并以readelf确认669个动态符号的接口属性与031相同。原生及wrapper完整runner输入准入均exit0；日志各849533B，内容相同，SHA256 `fecc0cc9d88d536328f4f00c2d1ccdcda4557164a9af40eb691eb3a747ad6119`。

117为独立fresh disk，disk_copy_verified=true，初始SHA仍为`ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`。wrapper exit2，owned QEMU returncode=0；首异常`CENTER predispatch exceeded 128 original wait ticks`，无CENTER边沿，无GPU denied/fault，但也未走到116的submit27，故普通tile复用尚未得到Guest验收。117永久封存，不恢复或重跑。

初始释放pair为event73/tick759与85/tick904。window85的末四行是scan837/filter870/filter870/scan904，scan间隔67；window97是scan960/filter988/filter993/scan1028，间隔68。两者均超过现有64 cadence上限而拒绝，其他状态到event98仍ready，invalidations为空。anchor904之后event99/tick1054达到150，按原128 wait bound停机；该stop的key_mask也变为0x100，未被当成可输入状态。没有扩大任何tick/event/deadline预算。下一次使用同一已审计产物和原边界的全新case，检验自然时序差异，不从单次近门限超限推断设备修复已成功。

| 117 封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 1288348 | c88e6a4928a1a72ce21056f8bb041ee3f15ed59b7cf456c120d0b09388bde591 |
| native-manifest.json | 867120 | 3ee78f7a8d1b95cfaec5e10c3fac24ce06335fcf6e50cb256e42d54233d918dc |
| vm/qemu-trace.log | 1197114 | fc81ea442b09f0e0135b648e591ac9239756a8e2825fc8107898f25b551a6f6f |
| execution-rsp.jsonl | 11157 | ee69a041380cdbc021b1a75f7833d1976d53147be08cb8a6007cffc7c1356e84 |

以上路径位于`_scratch/s1-explore/explore-117/`，本次未读取图像，无HUD/MENU/128不同tick验收。

117后续只读复核确认还有一个未被检查的合格候选：event85/tick904至91/tick960，间隔56；中间87/89为自然filter，recent8完整就绪，invalidations为空。旧032仅在完整triple尾检查，因此只记录85/97而漏过91。隔离导入冻结032/033、用真实历史调用原window，85/73拒绝、91/85通过、97/91拒绝。67/68窗口的拒绝仍正确；此证据定位的是检查相位漏窗，不支持放宽64 cadence或128 wait bound。尚未安装修复。

## 全新 explore-118：地区状态缓存等待

118使用相同035 runner/产物及512events/600s预算，独立fresh disk且copy_verified=true，初始盘SHA与117相同。原预按window在event115/tick805通过，CENTER边沿115按下、129释放；自然进入route32/handler621e03/selector70db。event153/tick1016在modal4a的原scan，RTC外部线bool属性false→true且读回true。event157/tick1050起modal清0、sampled_byte16清0、五mask/两busy为0、GPIO/raw/logical/ADC均释放，但status=`1225785399`、cached_status=`1225785395`，相差`0x4`，直到event213/tick1628仍未相等。原32次scan等待耗尽，outcome=`gpu_region_ready_wait_limit`；wrapper exit0，owned QEMU returncode0。未发送方向键。

trace无GPU denied/fault，但只发布batch1..10，未到116的submit27，因此仍不构成普通tile复用、HUD、MENU或128tick验收。118永久封存，不恢复/重跑；本次未读取图像。下一fresh case仅接独立strict surface采集，保留所有原输入门；状态差异另按原厂指令只读核实，不据单次trace删门。

| 118 封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 1651327 | cbd8e6118fc797e621f5af05f1c1636f00f0af8bf00bebe6f664989225dd92fb |
| native-manifest.json | 867120 | 0c8558a13151a5bc5b3a403a573755b94928ad39b4a1b04f321a72e95e2fb3fb |
| vm/qemu-trace.log | 1352572 | debd69ffea52ffb8cd770eeda146c3c9b9a358819248354fafe8b2961ad713ce |
| execution-rsp.jsonl | 24016 | ef70b786aaa69317e9d862687bde9f5351b6b6d2b72ca729649589148f99d400 |

以上路径位于`_scratch/s1-explore/explore-118/`。

## 全新 explore-119：普通tile复用通过，旧观察器拒绝

119使用035同一binary及独立strict surface薄runner，wrapper完整输入准入exit0；初始盘copy_verified=true。event127自然submit27已经执行；trace21454/21455各实读15360B tile，SHA分别与11/13固定发布相同，随后followup27 reads2/30720B、published27正常，主帧SHA `ec4195c2f1eb1902f2be3f9b01bf29e1b079abbfd5d540ca7cb6eb1543623ead`。无GPU fault/denied。event129自然swap return处，旧`frames()`仍把除12/14/20以外的tile RAM trace拒为`unverified offscreen RAM snapshot`，wrapper exit2、owned QEMU -9。27已在Guest执行并发布；没有严格窗口采集或HUD验收。119永久冻结，不恢复/重跑，未读取图像。

strict模块另有相关旧假设：所有reads2/30720B followup均标为partial。035 C中只有pin20采用48行span hash；普通分支写回、读验并hash完整7680000B。下一036只改观察适配，不重建设备：metadata-only frames保留health及固定tile/SHA/lanes/消费顺序检查；strict selector仅以20/before-spans拒partial，其他stop/slot/整帧SHA条件不变。

| 119 封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 1834618 | 2749ca254d1fe842101ffc3e3107adb4e317204b2807d7bc3dd6d246bb41bd3c |
| native-manifest.json | 867700 | fabbaf345135cde0de6c6870630afeda2cd76f35661b7c77057ca0e35aced7da |
| vm/qemu-trace.log | 1387394 | 630035f531722c6765bd4ef2f683bda144443aa4cca61093ab9a2555ac384f52 |
| execution-rsp.jsonl | 14532 | 7c4cfa4252a8060ff8e27496546e2e6053a8308db238c970efa6c9fc62c540e8 |

以上路径位于`_scratch/s1-explore/explore-119/`。

118的只读静态追踪记录为`_scratch/s1-explore/gpu036-rtc-static-review.md`：原厂402ab0先以026d1ff8.bit0/1分别过滤source[3:2]，再于402c98写缓存；status/cache并非全镜像。118未采此flag，不声称已证明该分支实际执行。036新增每样本只读flag，例外仅允许cached[3:2]==source[3:2]&~flag[1:0]且所有其他位相等；原整字相等亦保留。另明确两边RTC bit21/28均清零、sampled16为0。原route/modal/masks/busy/GPIO/raw/logical、cadence及所有预算保留，不为其他字段增例外。宿主11组正反例与私有方法binding通过，不等于Guest验收。

## GPU-036 与全新 explore-120：启动身份门拒绝

036最终surface SHA为`a7f2ba8a2df6c93abf6f6fdaf91711f56b1d89729e89dc21b27ac8573dd09960`，region为`e28d6f6656699826774ef5897d3b2eddb2f9c74bb9f8a452d6e5461ff2a66c0b`，runner为`1768ea034853ea187b4f844ce41832264271733478ff0b38d3d53ca638d5695f`。私有RegionCenter子类覆盖原定义期ready绑定，prompt/save_region clone共用该私有类，原模块与类未改；独审确认。最终wrapper输入准入exit0，之后才启动120，设备仍为035。

120的event1自然停在CPU1、PC0x130004，RSP为`T05thread:02;`，代码与program原字节相符、identity_validated=true。原CPU0 loaded-program守卫立即拒绝，wrapper exit2，owned QEMU returncode0，PID508302已退出；没有完整loaded-program采集、UI扫描、按键或图像。disk_copy_verified=true，初始SHA仍为`ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`。这次未进入036适配路径，不构成其通过或失败。保留CPU0准入门；下一独立新case观察自然启动时序，不更改Guest或跳过该门。120永久冻结，不恢复或重跑。

| 120封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 1328 | 7b24482cf30f3c742edc14eb6fcd09db793cad0349568d313e186d443645e56e |
| native-manifest.json | 868250 | 6687ae586c317693b2224d59874b879ab94bb8467fe6901b237e141bf8712962 |
| vm/qemu-trace.log | 52402 | 084acc7d93b777aaffd3e8fbb6e34d2d5fe79d1038f3dc9cbbb9008755e3d81d |
| execution-rsp.jsonl | 111 | adf6c2abe05f8e88f4281ba966874467d36d29e515a5eaf4fd7c262e87489184 |

以上路径位于`_scratch/s1-explore/explore-120/`。仍未验收HUD、MENU或返回128tick。

## 全新 explore-121：CENTER 分发前状态变化

121沿用036及035 binary；disk_copy_verified=true，初始SHA仍为`ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`。预按返回pair为event99/tick893、111/tick1005，原窗口接受；CENTER在111拉低。event115/tick1037为CPU2自然key router停点，r0=0x0f000007/r1=1（unrelated=true），route/selector/modal仍为原prompt，但key_mask=256、route gate第二mask=256、transaction_busy=[1,0]，旧严格sample回调在CENTER dispatch前拒绝。115清理释放输入，wrapper exit2、owned QEMU returncode0；PID509493已退出。没有地区方向输入、严格图像或HUD验收。121永久冻结，不恢复或重跑。该次差异须结合原厂消费链解释，不直接放宽mask/busy门。

| 121封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 1646722 | fca778339d255d9297eebc6c7af0776834ea2b0043c86bf1b797e41c3c59a4c8 |
| native-manifest.json | 868250 | a9ae64650bd9546343cd259f0ced46e571e17d3b4f05f57fda3cbd62c364d18f |
| vm/qemu-trace.log | 1419408 | d076daa59efaefc3081a672acf385cd44e822e61facda3869c2f83dd6b536ecd |
| execution-rsp.jsonl | 12967 | b5584d40061a9d76ad945eb285852dab817e4b1cc8da115313a2813bac88cb9b |

以上路径位于`_scratch/s1-explore/explore-121/`。

121只读原码补核：event113/tick1028 GPIO低但raw/logical均0；115的LR=0x402cbd，对应402cb8调用496922，经49680a/49690a→64622e事务族和4905a2封装0x0f000007通知→49be76。64625a/646262置mask0x100及slot busy，64633c..646366为清slot/mask的completion。现场未采writer/completion，不把该静态可达链当动态因果证明，也不把无关通知当CENTER派发。RTC status在113从49300037变59300037，cache在115从49300033变49300037。121两个triple都是initial，105scan与99scan间隔69超64、107/109的末四项只有一个scan，111才原门接受；下面037仅修extra漏窗，不会改变121此次时序。停止保护保留。

## GPU-037 extra 自然 scan 窗口修复

新增flow仅在extra triple的每个自然scan后、expected-kind过滤前，使用原GPU033 window与上一完整triple尾样本检查窗口。保留原initial两triple、anchor、四extra次数及所有bounds；成功通过私有信号返回同一event，由032原循环再次核验并记录returned_pair。filter stop不能成为提前返回点；partial triple仅留实际prefix和candidate_return，不伪造完成记录。036 prompt私有globals中的CheckedCenter由新runner再私有绑定，region_ready/RegionCenter/save_region/strict surface均保持原身份。父033导入仍为固定SHA模块，未改历史输入。

flow SHA=`25372991868cba16eec009fe4c1e388140de0a440d280faa0a36e2bbb310d7f7`。032/033/036/037宿主联跑45tests通过；117尾序列85scan904→87filter938→89filter938→91scan960在91返回，未消费下一停点；过滤stop可通过quiet窗口的先红后绿反例已覆盖。wrapper check-inputs和真实configure私有binding核对均exit0，1476 pins；独立只读审查未发现待修问题。之后才启动全新122，仍使用035 binary，无设备重建。

## 全新 explore-122：按键前事务未恢复，原 wait bound 拒绝

122独立盘copy verified，初始SHA仍为`ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`。初始triple为95scan887/97filter917/119scan1011及125scan1044/143filter1135/147scan1224；147窗口拒绝，anchor=1224。首个extra seek遇149/PC2e1b1a/tick1376，elapsed152超过原128上限，停止。event101/tick982首次出现自然graphics、mask0x100、busy[1,0]，直到149仍不清；GPIO始终released，无CENTER edges，不存在派发或地区进入。不得重置anchor、放宽busy/mask或预算求通过。

GPU正常发布到batch33（双tile读2/30720，发布2jobs/7680writes），不能据此认定独立UI事务已经completion。未读图。wrapper exit2，owned QEMU returncode=-9，PID514719已退出；总观测约89.6s，并非600s总预算耗尽。122永久冻结，不恢复或重跑。后续先只读查清异步事务和自然输入来源，再选择下一实验。

| 122封存产物 | 字节 | SHA256 |
| --- | ---: | --- |
| native-observation.json | 2115551 | 25910d97ce6ff3d3305d7c4b31c7c1646483ac8fc4d90bf08802f249058d0f06 |
| native-manifest.json | 868808 | 7918debc0541b240868b0b4a24f292fad03c6ad5a4387e3f6aee962786de95e7 |
| vm/qemu-trace.log | 1595675 | 88c31079bddb8f1fc4c03e8ce3518f0e0777fc232272eb6b1a1d2091397466c4 |
| execution-rsp.jsonl | 16801 | 71f0d3fe603f13a9ef6392f6409daa99919a475ffa2e4e0de21c26e23b593c6d |

以上路径位于`_scratch/s1-explore/explore-122/`。尚未验收region/date、HUD、MENU、返回128tick或双盘重复性。

## 122 后只读存储与 MENU 链核查

原码复核将mask0x100/busy[1,0]定位为64622e/6462b4两slot异步存储事务：64625a/646262置mask/busy，经channel275的f0010001交task293，21bd64→3f1ef4→6b38de→2b1b0c为volume/drive路径。3f1fce→6b3b2c→6b3b72→48ee06构造command04 RPC；48ec74→574984等待，返回后才可能经554640向112/113发送f0010014，64631a按payload slot清busy/mask。它不是GPU完成标志。

当前native launcher只有NVMe与UART2 Command14Peer，没有运行历史宿主存储RPC bridge；这不能证明command04无人应答，因为48ee06还存在本地242da0分支及Guest Linux服务路径。122没有task293的同停点frame/request/唤醒观测，不能据mask或日志关键词缺失认定lost reply。149的PC2e1b1a是FILTER；原SCAN为2e35e4，不得将149当scan取证。

下一诊断采用独立GPU038私有scope：仅首次prompt23f的现有自然SCAN、原vCont;c已验证、无CENTER edge/dispatch、GPIO16/raw0/logical0且mask100/busy[1,0]时，读一次task293固定范围并立即终止。历史v1的`timezone-confirm-release`标签不适用于此前置阶段，因此保留原decoder地址/字段/栈边界，另定真实label和schema；原Snapshot与独立audit文件不改。保留032真实bounds及已建立anchor时的128tick检查；anchor尚为None时如实记录原tick等待上限未启用，不另立initial_tick锚。全局512events/600s及所有原local bounds保留。

MENU只读核查进一步撤回先前伪候选：68ad54把worker/RPC状态0x28精确映为ffffd8e2；55ec86再把该状态字送入raw11分支，51bfc4返回key数值4。该链没有scan/ADC/physical identity，不能称作物理MENU按键。另有setter421922，但已确认的确定上层调用写0；自然replacement 0f000003及其到达event124823时的存续未证。两份窄追证据为`_scratch/s1-explore/gpu038-menu-payload.md`与`_scratch/s1-explore/gpu038-menu-replacement.md`。不运行候选adapter，不把raw/key值当作自然MENU返回。

## 全新 explore-123：GPU fault 先于 task293 capture

GPU038固定pin与全链`--check-inputs`通过后，以真实ext4路径普通用户模式启动唯一新case123；初始NVMe SHA=`ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`。保持GPU037默认512 event、600s、bank/mapping/stream/dmp probes和原局部守卫，没有发送UI输入。进程在event183因trace line21617 `S1_GPU fault reject=0 failed=12 skipped=0`终止，owned QEMU returncode=0。该fault先于GPU038 observer的capture；`native-observation.json`不存在GPU038/task293 snapshot或report key，故本case没有task293 RAM读取、没有符合条件的首次busy capture，也不能用fault后的图像/内存作证。

fault前predispatch仍未完成。event103/tick773的同route状态为mask0、busy[0,0]，GPIO16/raw0/logical0；event183 fault记录phase=`dispatcher_join`。本run只证明GPU插件发生设备fault，不能推断command04丢回复或task293根因。case123已停止并冻结，不恢复或重跑。

| 123封存产物 | SHA256 |
| --- | --- |
| native-observation.json | 9550c9a93783621178e015ebccacf60bb036b25c3133003de2f292568eaadbfa |
| native-manifest.json | bea06f45144c20f185b3b33c8a9c486fd0ff143b1183de331266dd856c817738 |
| vm/qemu-trace.log | 0bb570d552269d7e13a291b33bafa7286e1cc2be778b860ec6d6a93fdb1d5166 |
| execution-rsp.jsonl | ed045a28e324b834a3512d85a9cadd14f3825dcd7851b9f5d94740de8583cfaa |

证据位于`_scratch/s1-explore/explore-123/`。目标中的自然region/date、严格HUD、MENU打开/返回128原始scan ticks及第二独立盘复现均未验收。当前需先定位GPU-035 fault前因；不得把失败后的图像/状态用作通过证据。
