# S1 QEMU 接管与原厂启动验证（2026-12-04）

## 目标与接管现场

继续构建可用于自定义功能固件验证的 S1 QEMU，最终方向仍为 NAND 常驻底座 + SD 卡插件。启动提示、宿主 GUI 和静态分析均不是项目完成标准。

接管基线为 main / e2f8078。保留了接管前全部未提交成果。最新已写入版本管理的记录为[图形检查点](s1-qemu-gui-checkpoint-2026-12-03.md)；实际现场已到22，不能只按该记录最后的现场19重启实验。

现存控制器为 WSL Ubuntu-24.04 root 下 PID2241，QEMU PID2242；现场目录为[_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22)。运行二进制为 `/root/s1/qemu-src/build/qemu-system-arm`，安装目录仍是旧版。QMP39797、GDB41227、UART2 socket51097。通过现有控制器的 requests 目录串行提交观察请求，不另连 GDB/QMP，不并发操作现场。

## 已完成的本轮观察

- 接管时确认暂停、1次 swap / 15次 draw、原键生产者 current=0、监控半字1592a0=1、辅助缓存26d9f30=0x19001900、已记录错误列表为空，见[接管快照](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-paused-state.json)。
- 现场已使用默认关闭的两路辅助 GPIO 测试输入和显式 UART2 command14 fixture。该 fixture 对原查询14000000返回合成字节1419001900；两个0x1900字段的物理语义未知，不能称作真实外设协议。只改 ADC936 或辅助 GPIO 的现场18/19此前均仍触发错误4f。
- request004仅得到24次高频原UART状态更新边界，不能作为完整启动推进。request005随后自然命中CPU3原init入口11aa0，USR/ARM，监控为1且未记录4f，见[原启动观察](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-services-02.json)。
- request006的入口核对工具在Linux CPU3地址空间中读取RTOS监控地址，生成报告前失败。request007/008只读确认现场仍停在init、入口能读取；随后修正采样核心选择。没有通过改固件、PC、事件或TCB处理该工具错误。
- request009独立读取原SquashFS中的sbin/init，解析ELF LOAD段并计算入口文件偏移0x1aa0；原入口64字节与guest逐字节匹配。ELF SHA256为fcbbbf012f45da595d0e397cfdbd3598acfc41e634592deb3dc8b522457e3312，见[入口身份核对](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-init-03.json)。
- 随后五次原do_one_initcall的动态目标bf005000、bf009000、bf00d000、bf011000、bf016000均在原c00088e4返回0；未给后三个模块臆定名称。原任务126自然到21dc3e，r0=7fffffff，监控保持1、错误列表为空，见[模块与任务观察](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-drivers-04.json)。
- request010到原21dc42返回，event99结构中的flags为7fffffff，event100仍0fff；primary stage2、ACK0d，模式控制器pending1、原轮询0，见[原请求返回](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-task126-return-05.json)。不要求重现旧错误退出调用栈中的4bd2c0/454作为健康开机条件。

## 正在执行的下一步

request011已完成有限192 warm-up与91组192/193，原轮询0→91、pending1→0，每组均实际等到原5b19ea复制和3b0024消费。QOM输入统计为192共92次、193共91次、reject0，测试模式最终关闭；监控保持1、未记录4f，见[有限原帧观察](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-paced-native-frames-06.json)。此路径仍是元数据及原超时回退，不证明传感器像素或DSP算法。

request012随后在CPU2实际命中原4bc8cc，r0=454，primary stage0、pending mode ff、secondary stage1，原键生产者current=0。与旧现场不同，本轮一直未记录错误4f，也未命中受监视的4bd290退出请求；栈保存在[模式完成观察](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-primary-completion-07.json)，不能把它解释成沿用旧错误退出栈的结果。此时仅显示过1帧时区Set提示，主界面和实际时区确认仍待验证。下一步仅切换已有CENTER物理测试电平，观察原handler及后续绘制。

## 原物理按键链与当前活动弹窗

request013只切换CENTER物理测试电平，原生产者采到logical current=10，但未命中时区处理器。测试结束释放引脚。request014的UI292 TCB明确是queue112普通接收等待，event100后来已7fffffff、event115为3e；不是旧退出路径的event115阻塞。

request015/016实际捕获原发送返回0，以及UI接收envelope `[13,18,124001,payload,0]`；释放payload的bank0为`[0,0,0,10]`。request017记录原物理路由403c12及其内联门：硬件enable返回1（放行），early-return谓词与primary/secondary门均为0。CENTER触发位经3fffd0原分支实际到490224(r0=7,r1=0)。物理输入124001不经过404048；后者是direct/CLI路由。

request019进一步实际捕获49be76(event=f000002,param=7)。两个前置interceptor均未启用，但54f850返回当前活动编号**1e**，5564be调用原555bac后返回1、消费按键，没有进入时区编号23f的556806。原记录中首帧对应的时区提示不能等同于当前活动弹窗。见[物理链记录](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-key-route-12.json)、[原GUI事件分发](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-gui-event-route-14.json)及[活动弹窗快照](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-active-modal-15.json)。

原factory表7c7290的1e记录为`1e004100b80b0001ffffffffffffffff`，含事件字段41、期限字段3000；物理或文案含义尚未知，未将其命名为某个外设故障。运行时02706848状态数组和026c6a90选择器已保存。当前仅1 swap / 15 draw，没有新帧，不能称已确认时区或进入主界面。此前`error_registrations=[]`仅证明脚本所筛选的4f/6f未被记录，不代表不存在其它活动错误；1e是本次新发现。

下一步核对原1e选择/清除路径和显示任务，不写状态或跳过原分支。原始任务快照工具request021因HMP导出文件名未加引号而未生成文件，022按前序成功断言停止；没有把这两次工具失败归为固件故障。request023改为带引号的HMP文件名后成功导出256KiB、解析294个TCB，并完成时钟与全部24项软件期限采样。

本次3秒有界原执行中，RAM raw tick026e6a20由64858到66678，输入扫描由6213到6395；UI时钟读取同一IRQ36软件tick并取ceil(raw/10)。两次样本都没有活动timer ID41。期限表0291c3e0共24项、stride0x20，interval是注册duration除10后的值；不能用ROM记录中的3000当作已实际注册的期限。[调度与时钟观察](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-scheduler-18.json)和[紧凑任务列表](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-task-list.txt)已保存。

原静态选择路径为551dd6→5522e6→54fd1e产生候选、55227c映射、551f0c写026c6a90+4。request024只用既有CENTER GPIO唤醒原UI，在CPU2实际停于551dd6，r0=0；候选或写回尚未执行观察，不能认定这次1e的具体来源。引脚在finally恢复released=true，但原逻辑current可能仍为10，待下一次原采样处理释放。现场证据为[原选择器输入](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-selector-input-20.json)。

## 本轮验收与恢复

[离线验收脚本](../_scratch/verify_takeover_scene22.py)本轮exit0，8组实际报告约束全部通过，回执为[验收结果](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-offline-acceptance-19.json)。它核验init身份、五次模块返回、91组原帧/IRQ计数、原模式完成、物理message触发及UI key7、实际modal1e消费、软件tick推进/无活动41、原program/NAND身份；并非全项目回归或完整硬件仿真通过。

当前build SHA256为7407a6aaba47fc9512a7d8d98ea43771a667681996c3fa653fc9c164408fa28d；原program为1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06；只读candidate NAND为2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905，均本轮重新核对。未构建、替换二进制、修改固件或提交Git。本轮仅新增本记录及被忽略的临时观察/验证脚本和报告。

request025只读核对暂停状态、已释放CENTER、display/frame test均关闭，保存[干净检查点](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-clean-checkpoint-21.json)。request026继续原551dd6路径后，实际仅命中551e6c，r0=0、r5=0，modal仍1e；本次没有触发候选重算或写回，不能据此归因1e。当前CPU2停于551e6c，完整记录为[原选择器分支观察](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-22/takeover-native-selector-computation-22.json)。026已完成、requests没有待处理json，虚拟机暂停，CENTER物理引脚仍释放、逻辑current可能尚待原采样释放。下一请求编号从027起。

原控制器namespace内已有emu、peer、cores、run_until、mirror、next_swap、scratch、out；run_until保留针对4f/6f的筛选记录，并不记录所有其它modal的来源。勿重跑硬编码scene22的启动器。下一步优先定位1e最初的原flag/候选来源；若当前原路径保持无重算，可用新唯一场景从program入口130004对byte02706866（02706848+1e）设置原生写观察，配合54f9ac/54f868及551f0c上下文捕获最初生产者，保留现有scene22。不要仅追加CENTER尝试、把1e臆定为某外设错误、写UI位或重做已经完成的loader/首帧验证。

## 测试入口与保护事项

- 完整旧回归尚有IRQ park 2733c8超时（5/6 suites、3/4 regression）；本轮没有重跑或宣称全绿。
- 现有[verify_gdb.sh](../_scratch/qemu_harness/verify_gdb.sh)强制旧安装二进制，且按s5-rtos进程名执行pkill，会终止其它同机器现场。现场存活时不可运行旧完整/回归入口。该风险不是已定位的IRQ park根因。
- Linux回归另用S1_LINUX_QEMU，PCIe定向测试另用S1_TEST_QEMU；只设置S1_QEMU不足以统一测试二进制。[构建脚本](../_scratch/qemu_harness/build.sh)最终会安装，当前运行构建不得覆盖重编译。
- 图形继续依赖未入Git的本地上游display模块、S1 ABI候选表及Cairo；UART2新fixture文件也尚未入Git。当前不能宣称干净checkout可独立复现。
- 全部新增临时脚本、请求和原始证据在工作区_scratch中；不纳入版本管理。原厂组件、现有NAND、guest指令和就绪状态均保留。
