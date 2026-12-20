# S1 QEMU 续接验证（2026-12-04）

当前 main 基线 e2f8078。用户要求核对另一 agent 推进后的状态并继续完整启动，每个安全检查点提交本地 commit。接手时实际完成至042，043是未执行草稿。控制器PID2241和QEMU2242存活，仅经scene22原requests接口串行提交；没有新连GDB/QMP、重启或覆盖运行二进制。

## 接手检查

重新运行verify_takeover_scene22.py（指定新输出continuation-offline-acceptance-20261204-43.json），8组原证据约束全部通过：原init身份、5次模块返回、91组有限原元数据帧、原模式完成、原物理key7链、modal1e实际消费、软件时钟与无活动timer41、program/NAND身份。它不证明主界面、真实DSP/GPU或传感器像素。另一个agent记录的RSP修正必须保留：不能用?查询停止原因；该版本QEMU会因此移除当前c_cpu断点/观察点。执行需使用已验证的StopRunner与实际vCont停止包，单步显式指定核心。

## 043/044只读现场验证

从草稿AST提取043并语法检查后提交。结果ok，QMP始终paused，4核整数状态与041及读取前后完全一致。原配置half[1bae7a]=0、half[19a002]=0，故当前注册predicate为false；不据此推断历史值。G=026e0e38：ready+4=0、request key+38=1、+3c=0、callback+40=2d62e5。modal flag1e=1、selector1e、1swap/15draw保持。program/NAND/build重新计算SHA均与既有记录一致。

原4c5640就绪判定：软件latch026cea18=0，运行门026cea48=1，间接指针026cea2c=7b0154f0。核对当前QEMU源码确认该指针在7b000000..7b02ffff既有coprocessor-upload-sram RAM内，044才读取该地址。原就绪半字=0，周围128字节全0；实际上传code区域7b020000长10000的SHA=14320a9f0d89a641788055d6bdbdc2a944561f96219ba02fa6e6b9cb99a6ea99。bootstrap mailbox读取为000000ff0000000000000000，原样保留，尚未解释其运行期语义。044未执行guest、未修改固件、共享状态、事件或TCB。

独立原字节核对4c4836..4846：原驱动用shared base +54f0建立上述指针；4c486e调用4c3b64后4c4872置运行门。2d6eee中2d6f50经2d92b6→4c5640持续等待，超出原500次比较且2c203c未通过时报告201，最后形成modal1e。正在继续核对原APU运行请求与现有bootstrap fixture边界，不将直接设置共享就绪半字当作解决。

## 当前边界

仍未进入相机主界面、未确认时区。原按键已经路由到UI key7，当前被modal1e消费，继续重复按键没有根因依据。既有PHY/APU bootstrap、UART2 command14及有限帧均属显式测试夹具。未跑会pkill现场的旧回归脚本，历史IRQ park失败未宣称修复。其它已有未提交修改保持原样。此检查点提交后继续工作。


## 独立APU运行响应夹具候选

原4c3b7c确实向shared+31ee写halfword1，而原4c5640轮询shared+54f0。现有bootstrap仅发布ABI和签名，不执行APU微码，不能自产生后续状态。新增显式环境S1_APU_RUNTIME_FIXTURE=1，默认关闭；它是对缺失运行响应的合成bench fixture，不是DSP ISA或算法实现，不将其称作完整硬件仿真。夹具捕获原共享请求，经原微码SHA、APU控制条件、参数shared指针和六处共享签名核对后，按未测量的1ms虚拟延迟发布状态半字1；复位取消待处理响应并清其自产生状态，不操作RTOS事件/TCB/UI标志。该状态值是为验证原bool判定而选的合成值，没有声称来自真机测量。

实际ARM red基线在旧构建保持status0。独立候选8项检查通过（apu-runtime-green-20261204-03）：未启动、缺ABI、未知请求、请求改变、正常请求、复位、损坏微码、恢复身份；默认关闭的同8项检查通过（apu-runtime-default-off-20261204-02）。请求改变测试最初错误假定两个调试器单步必在异步期限前完成，改为同一次guest运行执行两条ARM store后验证，避免把宿主操作耗时当硬件时序。32项机器补丁从上游重建并重复全部skip（apu-runtime-patch-recreate-20261204-02）；运行补丁明确放在既有APU bootstrap扩展之后。

候选单独构建于/root/s1/qemu-src/build-runtime-fixture-20261204，SHA=c751ac2f7d9033b86e8498a18f3a214e4adabd9fafa856a35b2c1d267db21bc5；scene22原build仍为7407a6aaba47fc9512a7d8d98ea43771a667681996c3fa653fc9c164408fa28d，保留暂停、未覆盖或重启。新独立自然现场live-apu-runtime-20261204-01使用只读原NAND及原loader1和既有显式测试输入，且以StopRunner实际vCont包执行，单步指定CPU。

候选实际命中原2d6f58，r0=1、APU状态0100，证明原等待成功走出，未用debugger改ready或跳过超时分支。随后重现原时区首帧和有限LCD同步；flag1e=00，活动selector为23f，监控半字1、逻辑键current=0。证据native-apu-runtime-first-progress.json与runtime-after-first-frame.json。当前正在继续原Linux服务和模式完成；尚未证明时区确认或相机主界面。这个结果只证明显式合成APU响应下原路径能继续，原APU运行机制仍为缺失硬件模型。


## 后续复现：相同modal1e来自不同错误

候选live-apu-runtime-20261204-01继续原Linux init与全局请求后，以91组有限frame IRQ推进到原primary stage0。物理CENTER未到556806；后续只读状态显示APU共享status=1、原软件latch026cea18=1、运行门026cea48=1仍保持，但modal1e已置位。因此不能把首次等待成功描述为已解决全部modal1e。command004..006曾因复制脚本保留旧完成文件guard而在宿主断言失败，修正后007/008完成；009记录未接受key7，010依赖断言失败，未发生时区确认。

相同候选二进制及参数独立复现live-apu-runtime-20261204-02，原启动脚本001..005全部完成。捕获原54f868(r0=1e)，LR=2bda91，调用者保存r4=28800080；区别于scene22的3e800201。此时APUstatus仍为1。原2772b8按运行条件为错误码加00800000标记；静态核对2eed44..54：3baa8e返回4时，原监控首次置026cfb38+16的bit2，并以28000050+30上报28000080。该getter经4c57f6读取APU状态块+4c4/+4c8/+4cc三项32位运行数据，同时读取026cfaf0三项halfword；两者为0持续超过原阈值时返回对应通道错误。尚待新现场断点直接确认getter分支与报告入口，不能把字段称作已知物理传感器、心跳或算法输出。

证据保存在两现场runtime-recurrent-modal-observation.json、error6f-registrations.json及runtime-next-error-state.json。scene22仍保留暂停，候选01/02经各自controller quit清理；进一步独立复现03已启动，增加原2772b8、2eed0c与3bab56断点以取生产者数据。此检查点仅记录经核对的进展及新阻塞，不增加未知字段的合成值，不宣称时区确认或主界面。


## 三路输出监控的动态确认与后续实验设计

第三个独立自然现场live-apu-runtime-20261204-03实际捕获完整链：3bab56各通道耗时已超过原threshold4000（首次r0=4034/r1=4000、r4=0；后续r4=1/2），原栈前三项u32输出为0、+14三项u16软件样本为0，+c三项错误映射halfword为1/2/4。2eed0c实际r0=4；2772b8实际r0=28000080、LR=2eed43；54f868实际r0=1e、调用者r4=28800080。证据runtime-telemetry-root-cause-confirmed.json。它与2d6eee超时路径不同，并非再次卡在首次APU就绪等待。该现场完成原001..005后经自身controller退出，原scene22未动。

下一步实验另设S1_APU_OUTPUT_PRESENT_FIXTURE=1，默认关闭且仅在运行响应夹具初始化时生效。经相同原微码/控制/ABI验证和原共享请求后，在原APUstatus+4c4/+4c8/+4cc三个槽发布合成u32值1，供原固件的非零输出检查继续执行；复位清理自产生的三个槽。字段实际物理意义、正常采样值和真实算法尚未确认，故名称为output-present bench stimulus，不声称真实遥测、传感器数据或DSP算法，也不作为高保真启动通过依据。不修改原固件、UI标志、错误flag、事件或TCB。

变更前实际ARM测试已在旧候选red：原请求可得到status1，但输出实际[0,0,0]，测试期望[1,1,1]。新测试同时覆盖默认关闭、仅输出开关而运行夹具关闭、无ABI/错误请求/复位/损坏微码，额外检查输出12字节前后两个邻接word未变化。候选另建build-output-fixture-20261204；两个已有二进制SHA重新核对未变。待构建与回归通过后才启动该候选，不把测试夹具实验描述成完整APU实现。

构建完成，新候选SHA=f65d550ed5e5b409d85ff6fa45edac98d21e60082995def91b4f99d9adc2be81。四组实际ARM回归各16项全部通过，共64项：apu-output-green-20261204-01、apu-output-default-off-20261204-01、apu-output-runtime-off-20261204-01、apu-output-both-off-20261204-01。三个邻接输出槽及两侧sentinel在各阶段核对。此通过只验证显式合成夹具生命周期，不证明原生UI已越过新阻塞；下一步live-apu-output-20261204-01自然启动验证。


## 原生时区确认链首次走通

live-apu-output-20261204-01原Linux init与全局请求完成，91组有限原元数据帧推进至primary stage0。首次物理按键观察在556806遇到r0=cc的其它原事件便返回，未将其算作key7；随后保持实际CENTER电平，放行原handler的cc/d5/e0事件，原逻辑输入current=10，真正556806(r0=7)被命中。原执行继续依次捕获621818(r0=2)、621fba、4bb3ca(r0=70db)，没有修改PC强制进入这些函数、没有写UI状态或事件。runtime-native-center-retry.json与runtime-native-timezone-confirm-chain.json的实际寄存器已离线重新断言通过。

原APU三路合成输出仍为1/1/1，原就绪latch1，flag1e=0，exit_reason0。时区确认链成立，但next_swap返回None：仍只有最初1次swap；活动selector已变4a，后续场景及显示等待需继续定位，不能描述为已显示日期页或已进主界面。证据output-fixture-post-confirm-state.json。此结果依赖已明确列出的外设测试夹具，仍不证明真实DSP/传感器/GPU实现。提交后继续。


## 原交换调用与RTC输入链检查点

单变量现场live-apu-native-swap-20261204-01保留原eglSwapBuffers执行，实际返回1，原Linux/global/91帧/物理key7/时区确认链均重现；仍只有首帧、selector4a。因此遗漏eglSwap副作用的假设没有解释本次停滞，但现有helper已改为保留原交换调用、采用实际返回并在未返回时报错，缩小镜像替代范围。两项回归在旧helper红、修改后绿；绘制/finish仍明确使用软件镜像，不宣称真实GPU。

4a已动态追到实际外部输入：原2e1d24将raw+16非零转为控制bit21，原2e1dbe..1dfe持续超过1000的比较形成bit28；40d9e4→4a836e(1)登记modal4a。raw地址02a6ab0a的写观察点实际命中2e2bd6，r0=1；其来源是half[026d183a].bit8取反。第二个观察点实际命中3bc6e4，将原SPI读取0448/044a/044c/044e的四个字节合成2218f700存入026d1838，故该位对应044e.bit0。原SPI读取经26e5e0与真实SPI3传输，未用debugger改共享输入。

现有rtc-peer已有独立lens-release-input-high属性（上游注释基于S5，此处S1只确认相同线读/输入链，不据名称声称镜头存在）。经只读qom-list核对后仅在该设备启用：原3bc6e4实际r0变2318f700；原2e2bd6实际r0=0；原40d9f2走清除分支；selector4a自然清为0。证据native-modal4a-raw-switch.json、native-modal4a-switch-writer.json、native-modal4a-shared-flags-writer.json、native-rtc-input-release-chain.json。该属性只OR线读bit0，保留guest寄存器latch及其它bits；没有写modal或逻辑键。清除后仍未出第二帧，重绘gate还需继续。单组有限帧已通过原5b19ea复制及3b0024消费，同样未产生新绘制。

原重绘状态026d22a8显示dirty+30=1、+28=0，实际5846a8得到selector0而走58478a早退；没有强置这些字段。下一独立现场从上电即启用现有RTC输入属性，保持原EGL交换，以排除上电长按对后续状态的影响。仍未进主界面。


## 有限LCD完成信号推进第二帧

运行现场确认IRQ196/230/232已由原固件使能，路由026e6de8=0。独立静态核对注册21545a..215480：IRQ230→29d826、IRQ232→29d84e，原232在该路由下调用29ce7c→2d2426。保持此前RTC输入已释放的live-apu-native-swap-20261204-01，经已有显式display-test-mode/status_mask3只输入一次IRQ232，实际捕获2d2426，随后命中原图形API并经保留原eglSwapBuffers生成第二帧frame-0001.png，swaps=2。输入后关闭测试模式；未改UI、事件、TCB或绘制许可字段。

实际查看图片为Berlin/Paris/Rome/Madrid、GMT+1:00、左右箭头与Set的地区选择页。此前556806确认的是初始时区提示，621fba/70db进入地区选择；不能把此步骤称作地区已保存或日期已确认。第二帧证据native-post-timezone-lcd-single-pulse.json及rendered/frame-0001.png，显示图像仍是原OpenVG调用的软件镜像，真实GPU与显示扫描未证明。原LCD持续完成信号不能由前面的有限源帧192/193替代；下一步通过原按键和有限LCD完成信号继续设置向导。

另一个从上电RTC释放的对照live-apu-rtc-release-20261204-01未再出现4a，但捕获新的31000002报告（LR56088f）与modal81，尚未定位；未把它强行清除。保留原vgFinish的独立图形对照也已排入，尚未得出结果。


## 地区确认与原Clock Set编辑页

同一live-apu-native-swap现场通过原物理CENTER→49be76(f000002,7)消费地区Set，随后modal0e。完整有限源帧IRQ192/193经原5b19ea复制、3b0024有数据消费并再次到消费者空循环，再输入按路由选择的LCD IRQ232，实际生成frame-0002.png（swaps3），已查看为Please set the clock / Clock Set。没有把单次LCD或源帧单独就绪等同于整帧完成。

再通过原物理CENTER消费Clock Set，原scene变2、modal0；LCD状态仍4、主stage0，无须重做初始LCD初始化。第一次有限源帧/LCD周期未新绘制，第二次同样周期生成frame-0003.png（swaps4），实际查看为Clock Set编辑页：默认2019-01-01 00:00:00。证据native-region-set-center.json、native-region-set-source-lcd-cycle.json、native-clock-set-center.json、native-clock-set-transition-state.json、native-clock-set-display-cycle2.json。新页绘制涉及更多原图形API，不能仅凭宿主等待期间未见完成文件判断卡住。下一步以固件默认日期通过原确认键，观察原RTC写入与向导退出；还不是拍摄主界面。

保留原vgFinish的独立现场live-native-vgfinish-20261204-01完成原首帧与LCD初始同步，completed001为true；该对照证明在当前软件绘制替代边界内原vgFinish可正常返回，但没有证明GPU算法执行或解决当前输入/显示时序。


## 日期编辑的原保存前置条件与方向键CLI

日期页中的CENTER确实进入原factory1f回调670ca2→670b4c→670600，但028ff950+54为1时670612直接早退，实际RTC时间寄存器未变，不能把RTC通用写计数增加当作已保存。原66f7ca初始化该字段1；方向编辑670714/670744才将其置0。这是原UI要求实际编辑的条件，不由debugger改flag解决。

受保护的原CLI helper扩展为五个已核对的原按键名（UP/DOWN/LEFT/RIGHT/CENTER），逐一校验原c3aab4表mask、指针、原ASCII名字，再沿用原CLI解析和队列；保留CENTER兼容入口。原任务栈、TCB、整数/VFP全上下文保护不变。新增身份校验与拒绝未知/损坏键测试红→绿，连同原上下文边界共5项通过。此接口是明确的debugger借用原CLI调用，不记作物理方向GPIO成功。

现场实际UP press/release原CLI及队列均返回0、整数/VFP/临时栈完整恢复核验通过。原日期页实际收到UIkey5（物理/CLI命名key与UI方向枚举不能混用），命中原编辑分支，时间hour从0变1，保存禁用字段自然变0。证据native-clock-edit-up-press/release.json与native-clock-edit-up.json。下一步原DOWN恢复默认hour0再由物理CENTER保存，未强写日期或门控字段。

## 027检查点收尾与独立机型候选

原native-swap现场后续026完成DOWN方向编辑但CENTER尝试失败，027经原输入释放重新采样后再用原CENTER，scene2转0x1001并输出frame-0005.png，累计swaps6、clock_valid1。RTC时间寄存器没有变化，不能声称持久保存；本次图片视觉核验受服务限流影响，仍留明确边界。

用户同意先收尾再拆分机型。本轮在隔离分支s1-rtos-split封存85份证据/依赖及3项身份，原main修改、scene22和native-swap现场保留。使用原二进制独立重放时，005已报告31000002/LR56088f，013后modal81而原成功现场为0，025等待原编辑入口670b4c失败。该结果说明当前原流程还缺少稳定重复验收；旧脚本无异常即记ok，不能代表每次场景转换成功。新增只读scene/modal语义门防止继续误判，详见s1-qemu-closeout-2026-12-04.md。

独立s1-rtos候选已注册，共享设备后端而使S1高低RAM分离及DTB高内存成为固有默认；原S5默认和显式兼容开关保留。隔离构建和补丁重复应用通过，审阅前4组实际QEMU测试复跑86/86、主机单元测试24/24。新机型原厂loader链已在program入口读回完整程序并核对原始SHA一致；native重放001..025执行完成，13/16/18严格语义门通过，026已知CENTER失败、027释放重采样断言仍失败（raw/logical0x10、scene2/save_gate0）。这不是完整GUI复现。

两机型NAND实际MMIO回归6/6案例、102/102检查通过；boot FIFO的12-quarter顺序和显式flush在两机型通过；已有输出、缺少二进制、启动失败三种拒绝检查通过。原四进程命令行与program/NAND/原两build身份保持，测试均为私有VM。契约、候选hash及可重现命令见 [profile验证记录](<s1-rtos-profile-2026-12-04.md>)。

后续已取得一次全新上下文只读整分支独立审阅，范围 `9a3b0e9..4db7473`，真实报告0 Critical、3 Important、1 Minor，见 [审阅报告](<../_scratch/s1-rtos-split/review-referenced-final.md>)。三项Important已用单次RED→GREEN修复并核验：相对二进制路径不得被PATH同名程序替代；任何026异常都保存失败并停止，不再凭release文件存在继续027；实际辅助源与补记loader1在启动和每条请求前核对身份。修复后主机套件25/25、临时配方4/4、实际QEMU profile4/4案例86/86通过。Minor及全部11项未判断边界已逐条记录。未重跑完整GUI，旧027失败与视觉/RTC未验收保持；默认入口不切换，NAND永久底座与SD插件仍为后续任务。
