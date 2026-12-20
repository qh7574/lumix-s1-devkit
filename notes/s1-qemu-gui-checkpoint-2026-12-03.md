# S1 QEMU 图形调用检查点

原厂固件已在 APU 引导 fixture 下执行 EGL 初始化、创建上下文和窗口表面，并进入 OpenVG 绘图。APU fixture 提供启动握手与共享 ABI，尚无 DSP 指令执行。ADC11=768、SPI 开放总线 mask=65 和 PHY fixture 仍是显式仿真假设。

恢复现场位于 _scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-02。原厂 vgDrawPath 在 CPU2 以 handle=0x10000000、mode=3 调用。调用记录保存在 egl-vg-native-events.json，软件栅格化、完整 swap 返回及相机主界面像素仍待验证。

S1 OpenVG wrapper 入口由 S5 参考代码的指令字节比较生成候选，并用实际调用的枚举、句柄与参数继续核对。已见 vgCreatePaint、vgSetPaint、vgSetParameterfv、vgCreatePath、vgAppendPathData 和 vgDrawPath。唯一入口候选与多候选均保留在 vg-wrapper-byte-candidates.json，映射推导不等同于全部 API 已验证。

NAND 修正工作见 s1-qemu-fidelity-2026-12-03.md。共享安装与隔离候选分别保留，当前图形现场仍使用共享安装。源码中的 64 位读页偏移追加改动超过文档原先的收尾范围，高 row 结果需单独核对，不能用低 row 通过结果替代。

## Cairo 首帧检查点

现场 `live-phy-apu-gui-20261203-03` 已完成 272 次原厂图形 API 调用并返回首个 `eglSwapBuffers`。`rendered/frame-0000.png` 实际包含 “Please set the time zone” 和 Set 按钮，已人工查看。它是原厂启动设置提示，主界面仍待验证。原厂窗口表面为 1600×1200，宽高来自 `eglQuerySurface` 读取的表面 +0x30 / +0x2c 字段。软件渲染的按钮边缘仍有裁切，需要继续核对原厂后续绘制与剪裁状态。

新增 `s1_cairo_backend.py` 为既有 OpenVG 后端提供 Linux Cairo 实现，`test_s1_cairo_backend.py` 覆盖九项实际像素测试。`s1_graphics_mirror.py` 在 API 入口捕获实时参数，保留原厂对象分配与查询，显式替换 draw/clear/finish/flush/swap。句柄映射保留原厂返回值。`s1_graphics_run.py` 可在已有暂停现场继续到下一 swap。

图形驱动属于显式软件替代，尚无 GPU 指令执行、guest 双缓冲同步或真实 scanout。Cairo 抗锯齿与原 GPU 不保证像素一致；不支持的图形操作会停止。模块仍依赖本地 `_scratch/upstream/s5-emulator/display` 参考实现及 GUI ABI 候选表，这些依赖未收入本次提交，尚不能据此认定全新 checkout 可独立复现。

继续步骤是通过原厂输入和设置流程进入主界面，保留实际渲染记录，避免将启动提示视作主界面。

## S1 独立 Linux RAM 检查点

首帧后的重复故障定位到原厂加载 rootfs1 的过程。原 S5 机器将 0x80000000 设为低地址 RAM 的别名，0x80400000 的 SquashFS 数据因此覆盖 RTOS 的 0x00400000..0x005b7xxx 程序区，随后执行异常。覆盖起点的 64 字节精确匹配原厂 `30_rootfs1.bin` 开头。仓库 `notes/s1-memory-layout.md` 的 S1 实机记录已确认这两个地址独立。

`patch_qemu.py` 新增显式 `S1_SPLIT_HIGH_RAM=1`，为高地址区提供独立 RAM backing，默认 S5 行为保留。容量沿用实验配置，不代表实机容量。`s1_split_ram_test.py` 用实际 ARM STR 在三个低/高地址对验证隔离，并验证默认别名兼容。修改前 split 三项失败，修改后两个 profile 六项通过。

重编译后的原厂现场 `live-phy-apu-gui-20261203-06` 再次完成时区提示首帧。继续运行后，0x00400000..0x005b8000 的 1,802,240 字节仍逐字节匹配原程序，0x80400000 为原厂 SquashFS 开头，CPU3 已到 Linux 内核地址 0xc00ad96c。完整 4 MiB rootfs 比对此时仍为 false，不能将局部读入视为组件完整装载。

本次完整检查为 5/6 suites、回归 3/4。baseline、gdbstub、Linux、NAND 和 boot 检查通过；IRQ 场景未在 45 秒内到达其原有 0x2733c8 停点，未执行后续 IRQ 计数断言。失败记录为 `_scratch/qemu-rtos/forensics/20261203_131124_regression`，仍需单独定位，不能报告全部通过。

下一原厂输入门读数为 primary stage2、secondary stage2，尚未允许确认键。只读核对的 S1 CENTER 原厂映射为 raw0x1000→logical0x10，运行时表项 0x026d7bc4 的八字节精确为 `0010000010000000`。时区设置仍待推进。

## 原厂 LCD 同步及配置回调检查点

S1 原厂注册指令 0x2151f6 的 IRQ196 对应入口 0x29d7a4，literal 为 0x215588；0x21547e 的 IRQ232 对应 0x29d84e，literal 为 0x215618。LCD 控制块为 0x026e9a7c，状态字段 +0x28、回调 +0x2c。实际初值为 state1、callback0x55309d，选择器 0x026e6de8=0。S1 的字段偏移不同于 S5，已独立核对原厂指令。

在现场 06 显式开启 QOM `display-test-mode`、提供 `display-test-status-mask=3`，仅发出一次 IRQ196、两次 IRQ232。断点实际命中 0x29d7a4、0x29eac2、0x29eadc、0x29eae2，原厂代码依次将 LCD state 写为 2、3、4。随后实际命中原厂配置完成回调 0x578ed8，LR0x2a72db，r5=0x578ed9，task15 原工作函数正常调用了回调。

此后关闭 display-test-mode，脉冲记录为 `live-phy-apu-gui-20261203-06/lcd-first-sync-test.json`。这是三个有限外部测试信号，尚无自动显示时钟或已核实的物理相位。没有直接调用完成回调、修改 GUI stage 或写入 GUI ACK。下一步仍需观察回调原指令清除 pending、输入门自然解除及后续界面。

新增只读工具 `_scratch/s1_input_evidence.py --report` 核对 S1 原厂 hash、CENTER 名称表、异步按键队列 ABI、输入门与时区确认处理器。原厂 CENTER 软件事件为 queue0x112、group0x124、code0x124002、payload[7,1]按下/[7,0]释放；此检查点尚未发送按键。S1 时区 modal 为 0x23f，后续 scene 为 0x70db，均不能沿用 S5 常量。

## 原厂输入循环和首条帧元数据检查点

现场 `live-phy-apu-gui-20261203-07` 使用显式 CENTER 释放电平启动，再次完成首帧与三次有限 LCD 同步。实际命中原厂采样器 0x2e35e4，timer0 MMIO 表首项运行时确认为 0x7f020000，扫描使能026d6e28=1，计数026d6e2c由151到152。GPIO 按下/释放电平已经切换，原 UI 消费返回0x2bd86e、secondary更新和primary更新均实际命中。secondary stage 原代码变为1；primary从3b0经3e0推进到3f9，确认byte026d21fc=0x0d、要求0x0f。尚未观察时区确认处理器接受CENTER，不能将物理电平测试视作已确认时区。

S1 IRQ192 原注册为2151ae→29d755，IRQ193为2151c0→29d77f。有限 QOM frame-test 输入实际命中原 ISR 及192的六条调用链。第二次192时原配置 gate=1，原程序自然进入帧构建2ce8a8，再调用2ce6c4(0,0x028983d8,1)投递原队列0x75。宿主未构造队列消息或帧payload。

原消费者先处理其已有code0x26消息，随后收到原帧envelope `[0,0x2001,0,0x028983d8,0]`，实际进入5b19ea。其原始0x288字节复制结果03eb0d48与入口捕获payload逐字节一致，并到达原分发3afcee。记录为 first-native-frame-sender.json、first-native-frame-copy.json 和对应两个payload文件。这个 ABI 与 S5 的queue0x77、32-slot ring、0x220复制长度不同；S1 ring为16项。

这里只证明原厂帧元数据的生成、排队与复制，不证明传感器像素、ISP输出、DSP算法、拍照或主界面。下一步继续观察645628原帧处理及缺失mask2确认的产生条件。静态合同见 `_scratch/s1_frame_source_evidence.py`。

## 有界原帧处理及全局初始化屏障

原帧处理645628正常返回。接着每次发送有限192/193外部测试信号，并等待原消费者完成再发送下一次，原轮询33b502的计数026dc5ac由1递增到91。原程序执行自身的超时诊断0x1113与回退，进入34d5f4(1)→33b850；控制块026dc61c状态由2变3，pending WORD026dc630由1变0。测试输入随后关闭。原程序没有满足真实DSP算法就绪条件，本节点依赖其原有回退分支。

S1的33b850通过原530114向UI队列0x112投递event0x3b201，并非S5的直接code35 ACK。实际primary byte仍为0x0d，step仍为0x3f9，不能将控制器pending清除称作UI模式确认完成。逐次原计数记录为现场07的 paced-original-frame-progress.json，外部输入次数为 paced-original-frame-inputs.json。

只读TCB与保存栈定位到UI任务292（TCB02a5f44c）阻塞在event100，保存调用链为2bd894→49be80→49be1a→552308→4bd2bc→293cac→4fddc8。主任务1和启动任务122也在等待event100。初始化worker226（entry2e9a82）已完成前四组，等待event99的mask0x1f；event99现为0x0f，event100为0x0fff，第五组未启动。没有写这些事件或TCB。继续核对原厂Linux启动及全局初始化请求的来源。

## 原厂 Linux PCIe PHY 等待检查点

从现场07物理0x82000000起32 MiB快照恢复S1内核自己的31120个kallsyms符号，不使用S5 System.map。地址表偏移3a5ac0、num_syms偏移3c4100、压缩名3c4110..41c847、token表41ca40、index表41cdd0。原log_buf_addr_get在c004f920，指令literal指向c04e4918，当前log_buf=c04fd984、长度0x4000。只读工具 `_scratch/s1_linux_memory_evidence.py` 对计数、边界、首符号和getter原指令设防，现场解码通过，短文件、错误计数、错误getter三种输入均被拒绝。

缓冲区物理槽中141条有效记录全部为 `pvc03v-pcie 7c30c000.pcie0: PLL Locked: 0x1003ff`。这些是实际printk记录，含时间戳、长度及设备字典；不将槽顺序当作时间顺序。之前启发式导出的 native-linux-kernel.log 误命中了rodata格式串，属于无效启动日志，不作为证据。

CPU3实际PC=c01b0184、LR=c01b01a8，均在原pvc03v_pcie_host_init内。原循环c01b017c..1a8读取[r4-0x1c]+0x10，为零则打印另一寄存器并回跳；r4=c1606630。当前PHY指针c2888000、BLK指针c2882000。CPU3专用gva2gpa验证PHY状态物理7f0f0010、BLK状态物理7c015010；实际读数分别0、0x1003ff，与原厂DTB的phy/blk资源完全一致。PCIe设备名虽为7c30c000，真正等待的是PHY资源，不能给ELB地址随意补状态。当前通用未知MMIO默认返回0且忽略写入，未建模PHY就绪。

此节点仅定位阻塞，无固件补丁、寄存器/事件强写或主界面完成声明。Linux尚未退出PCIe初始化；这与RTOS全局初始化请求缺失是否存在因果关系仍需下一步验证。当前虚拟机暂停保留，display/frame测试模式均关闭；未重编译或中断原现场。

## PCIe PHY 外部测试输入

新增显式QOM uint32输入 `s1-pcie-phy-status`，仅提供7f0f0010的读值及其字节通道，默认仍为0；不模拟PCIe链路训练、不产生IRQ、不宣称status=1是实机位定义。原厂驱动仅判断该寄存器是否非零，因此选择1作为受控实验信号。未知相邻寄存器不变。实际ARM LDR/LDRB/LDRH共16项通过；旧安装二进制因缺少属性而失败，red证据pcie-phy-red-20261203-01，green为pcie-phy-green-20261203-02。首轮green测试因测试环境变量被清理而误选旧二进制，修正选择顺序后通过。

仅直接应用四个新补丁到源码并编译build/qemu-system-arm；四个补丁重复应用均skip。没有运行安装步骤，现场07仍使用原安装版本SHA256 78738774d64b8015b2607db12c71bf889a1688ebbd22111abf6ade61d7d84b12。下一步在独立新现场验证原驱动退出等待，再观察Linux与RTOS初始化，而不是把单元MMIO检查当作启动成功。

## 原厂 PCIe PHY 等待实际退出

现场08使用build/qemu-system-arm重新从原NAND自然启动，复现原时区首帧、196/232/232有限LCD同步和配置回调，未开启frame测试。PHY状态初始0；实际到达CPU3的c01b0184原轮询停点。此时仅设置QOM s1-pcie-phy-status=1，随后实际命中原c01b01ac，r2=1，再到c01b01d0收尾路径。两份保存寄存器经离线断言复核，文件pcie-phy-wait-exit.json与pcie-host-init-tail.json。

该路径来自原厂PCIe启动失败后的诊断轮询，经过并不代表链路建立。这里只证明缺失PHY输入造成的无限循环已解除；PCIe设备/链路/传输仍未模拟。继续观察Linux根挂载与init边界，尚未宣称RTOS全局初始化屏障解除或主界面完成。构建二进制SHA256：1f046058ce3555eaa02391fe53677838793c48381127438ed903de68303eb64f。

## Linux 原生 highmem 分配故障

现场08离开PCIe等待后，在根挂载/exec init边界之前进入panic，格式为Attempted to kill init! exitcode=0x%08x，r1=11；此处的init是PID1内核初始化线程，不能据此声称用户态init已执行。真实printk显示NET family2初始化后，pcpu_alloc→__memzero在虚址fedf7000发生同步外部中止a10，PC=c017cec4，PID1 swapper/0。CPU3专用gva2gpa确认该页物理1f7c00000，info mtree无对应RAM。原厂DTB另声明memory@1F0000000大小08000000；Linux日志也确认32768 highmem页、128MiB，而当前机器只映射低位及80000000实验bank。

首轮32MiB HMP导出触及QMP默认超时，但文件完整且已独立解码出107条有效记录；后续重新连接QMP、超时25秒完成故障映射检查。保存native-linux-panic-entry.json、native-linux-abort-mapping.json、native-linux-memory-evidence.json。现场正常退出后再重编译，避免覆盖运行中的构建二进制。

新增显式S1_LINUX_HIGHMEM=1，为原DTB所声明的1f0000000..1f7ffffff提供独立128MiB RAM，默认S5不变。原实际ARM LPAE测试在启用profile后仍中止，构成red；修复后验证默认缺失仍中止、起/中/末地址读写、三地址互不覆盖、bank末端之外中止。green现场linux-highmem-green-20261203-02六项通过；原split/default六项和PCIe PHY十六项回归均通过。两个新补丁重复应用均skip。此时仅定向测试通过，完整回归中旧IRQ超时尚未解决。下一步原厂新现场验证故障不再发生及后续根挂载。

## 原厂根挂载与 init 尝试

现场09启用原stock DTB对应的highmem bank及显式PHY状态1，重新完成原时区首帧、有限LCD同步。CPU3实际到达prepare_namespace(c049a32c)，随后到run_init_process(c0008788)，r0指向原/sbin/init。真实内核记录确认VFS: Mounted root (squashfs filesystem) readonly on device31:0，并释放148K内核init区域。没有改rootfs、DTB或init入口。此时证明原厂根挂载及exec尝试，尚无成功用户态指令证据。

继续后CPU3在ffff0018出现首条UNDEF，随后ffff0004自陷；ERET启发式在本次stderr无触发记录。CPU3 gva2gpa确认ffff0004映射83ffc004；该物理页在现场07/08是正常ARM向量分支，而现场09已变成内核栈形态数据，相邻83ffd000也变化。不能用清零或重写向量页掩盖原因，下一步在重现时监视该页第一次写入，定位真正覆盖者。native-linux-init-exception.json保存寄存器、向量内容和地址翻译。

另有静态纠正：21dc29并非仅凭表项可判定的Linux回调。原213c10..16把它作为task126入口传给21f5b0，旧TCB02a52234也验证entry21dc29；293c14读取ROM c73ab4=126后调用54f34a恢复该任务。其与Linux初始化的因果关系仍未成立，不可据此宣称根挂载会自动解除RTOS屏障。

## 异常返回启发式干扰 Linux 的最小复现

现场10在PCIe收尾确认ffff0000页仍为原ARM分支，再对CPU虚址c1ffc000..c1ffdfff设写观察。首次停点CPU3=c00157cc(do_translation_fault+8)，SP=c1ffdf90，尚未真正改掉向量首字。保存的原c1ffe000..c1ffffff区显示连续嵌套do_page_fault(c0015510)对空current指针+1a4/1a8取mm字段；最外层原故障PC=4101804c、PSR=a00001d3(SVC)，位于用户动态加载器地址。向量覆盖是异常栈向下溢出的结果。不能直接重写向量修复。

最小真实ARM测试启用S1_ERET_T及LPAE，设置SPSR=USR、LR指向尚未映射的用户指令页，再MOVS pc,lr。旧版本在CPSR尚未恢复时，启发式cpu_lduw_code/cpu_ldl_code提前取目标页并触发异常，直接到pc0x0c/ABT，未完成USR切换。red=eret-scope-red-20261203-01。修复将该固件启发式限制在MMU关闭环境，Linux MMU开启时完整走原QEMU异常返回逻辑。green先得到pc40000000、CPSR10，再在下一次真正取指发生预期prefetch abort；独立MMU-off返回测试仍把原Thumb prologue正确恢复为T=1。两个行为均通过，补丁重复应用skip。下一步仍须原厂完整启动验证，不能仅凭合成测试宣称用户态启动成功。

## 原厂用户态 init 首次验证

现场11使用异常返回作用域修复，仍从原NAND和loader1自然启动、使用原DTB及两个原SquashFS组件。实际命中/sbin/init ELF入口11aa0，CPSR=600b0010（USR、ARM），SP=0xbefb9f10，异常向量仍以ff0300ea650400ea开头。捕获64字节入口代码与直接unsquashfs -cat从原30_rootfs1.bin读取的init在文件偏移1aa0..1ae0逐字节相同，init文件SHA256=fcbbbf012f45da595d0e397cfdbd3598acfc41e634592deb3dc8b522457e3312。没有修改原init或注入用户态脚本。

注意/root/s1/rootfs1旧解包树含此前实验添加的s1脚本与修改版inittab/rcS，不能作为原厂配置参照。本次直接只读原SquashFS确认inittab为791字节、runlevel3、原sysinit挂载proc并调用rcS与pcistart；实际init ELF仍与旧树相同，但配置不得沿用旧树。后续继续观测原厂exec/mount/module调用及RTOS事件，尚未到相机主界面。当前build二进制SHA256=891599eb875bdc5e53937cd535e3c9d89141eb297352a5f8b6426083f1c0fff9；安装目录仍为旧版本，当前原厂现场使用build路径。

## 原厂 rcS 与 ICC 驱动初始化

现场11原厂init自然exec /bin/mount、/bin/mkdir、/bin/hostname、/etc/init.d/rcS及S02-mount、S03-modules。实际捕获proc、sysfs、tmpfs的原sys_mount调用；入口观察本身不等于所有挂载都成功。随后原/sbin/modprobe调用finit_module(fd3)，自然进入原cpu_iccdrv模块初始化。

原do_one_initcall入口c00087e8给出目标bf006000，实际命中模块入口并返回原调用者c00088e4，返回r0=0。原共享页80001000前128字节只有offset7由0变2，符合模块在MPIDR核心3对应ready字节写入的原指令；宿主未写共享页。证据native-icc-module-init-result.json经离线断言复核。RTOS事件此时仍未完成，继续加载cpu_icsmdrv并观察原厂跨核通信。

原第二个modprobe也通过finit_module自然加载cpu_icsmdrv，do_one_initcall给出bf00a000，实际入口及原c00088e4返回均捕获、返回r0=0（native-icsm-module-init-result.json）。两项原厂跨核驱动初始化均成功，但这不等于ICC应用命令已往返。继续原厂runlevel3/pcictrl进程及RTOS侧就绪任务。

## 原厂全局初始化屏障实际解除

现场11任务126在21dc28自然执行，其60f880链包含原NAND装载，先前15秒未到下一停点并非已证明死锁。继续后实际命中21dc3e，r0=7fffffff，再由原293d4c设置event99；原21dc42返回时event99已为7fffffff。没有写事件或修改调度状态。

第五组初始化继续后，实际在CPU2命中UI原4bd2c0（从293cac返回），r0=0，event100也为7fffffff，event100等待链为空。native-ui-global-init-return.json离线断言确认原UI全局初始化等待成功返回。不能再将event99/100视为当前阻塞。UI任务可迁移CPU，后续观察按实际停点核对核心。下一步继续原界面模式确认及输入处理，首帧仍为时区提示，主界面尚未证明。

## 屏障后原厂模式确认完成

全局屏障解除后，UI仍停primary stage2/step3f9、确认byte0d，原模式控制器pending=1、poll0。复用已核实的有限192/193外部测试输入，一次warm-up 192，再逐帧等原5b19ea复制和3b0024消费完成。91次原轮询后原控制器走自身回退，pending清0；这仍是无DSP算法输出条件下的原超时回退，不是传感器像素成功。输入模式随即关闭。

此次UI已解除全局等待，能处理原模式事件：实际在CPU2命中primary最终4bc8cc，r0=454，原primary stage=0、step=454，完成后确认byte重置ff。此值不能与等待阶段要求的0f混淆。证据post-barrier-paced-original-frames.json、post-barrier-frame-test-inputs.json、post-barrier-original-primary-transition.json。下一步仅切换已建模CENTER物理电平，观察原时区handler是否接受UIkey7。

## 按键链与恢复启动的新增检查

现场11的真实GPIO按下/释放采样返回值分别为100000/101000，差异仅1000；这修正了把采样器入口旧r0当作返回值的读法。原硬件键生产者2e1990的0x54字节状态中，CENTER按下时current逻辑键位由b06744变b06754、press字段为10。原2e19c8返回0，UI2bd83c实际收到[13,18,124001,payload,0]并完成2bd6c4。57121e原硬件输入门返回1。尚未到556806的原因不能再归为GPIO没采到或消息没送达；状态中多个其它按键持续按下，ADC模型除bank0 channel11外默认返回0，需继续核对物理输入空闲电平。

中断后现场11进程已退出。现场12用相同构建自动重现首帧、全局屏障与91次原帧处理，但UI在4bd2cf→299dd4→2961bc等待event115的mask30（当前flags6），未完成原primary转换。源码296a50为从42e00000向80700000装载10MiB的原rootfs2路径；当前该区从头即与原SquashFS不同（原filesystem bytes_used=9775976），不可宣称rootfs2已装载。任务1/126/226均已结束，故该等待不是简单的全局屏障或仍在NAND读。全部TCB和栈保存在现场12。未写入event115或强制回调。接下来按现场11已经成功的原厂服务边界精确重放，对比启动时序。

## 原厂 CLI 按键测试及上下文保存

现场13按现场11的服务边界重新启动，又实际命中4bc8cc、primary stage0/step454；期间第12号仅用于观测后续服务的请求出现失败，其它启动/模块/屏障/模式返回证据分别保存，不能称全部重放检查通过。进入下一UI循环时已又有模式转换，stage不再为0，说明可输入状态还未稳定。

新增s1_cli_key.py在原UI正常调用点2bd8a4执行原CLI解析器40cf12，argv为KEY_CENTER及按下/释放值；它调用原5d5eb2队列接口，不修改UI flag、事件或固件指令。仅允许SVC/Thumb、queue112、明确UI TCB和有充足栈空间的上下文，拒绝IRQ/idle/错误队列等情况。调用前保存17项整数状态、D0..D31、FPSCR/FPEXC和128字节临时栈；原调用返回后逐项恢复并核验。CLI本身总返回0，另在40cf8a读取底层队列返回值，避免虚假成功。

上下文安全边界3项测试通过；无固件独立ARM实例验证完整G包和34项VFP寄存器读写恢复。现场13的CENTER按下/释放均实际经过原CLI与队列、队列返回0、上下文和临时栈恢复核验通过（native-cli-center-press/release.json）。原CLI允许在模式转换中排队，helper只记录当时stage并由原消费者决定是否接受；未强改busy状态。尚未观察时区556806接受7，不能把入队称作界面确认。继续检查后续模式所需的有限帧信号与新绘制帧。


## 按键空闲输入模型与用户要求的暂停安全点

原硬件键状态b06744包含多个持续按下的键（包括全按快门），而CENTER自身的GPIO及原消息队列投递已证实正常。新增默认关闭、显式启用的QOM属性s1-key-inputs-idle：将原键盘采样路径使用的ADC0.3/0.5、ADC1.0/1.1/1.3/1.6、ADC2.0设置为4095；将7f081038（全按快门）、7f08040c（AF/AE锁）、7f08106c（ISO回退输入）的bit4设置为高。4095是避开原固件按下范围的测试输入，不是真机实测电压。保留bank0/channel11=768，CENTER仍由独立属性控制。模型没有自动按键序列或额外IRQ。

新增s1_key_inputs_idle_test.py：实际执行ARM STR/LDR/LDRB/LDRH，覆盖全部23个ADC通道、三处GPIO的字节通道、相邻寄存器保持及CENTER独立性，默认关闭→启用→关闭共108项。先前ISO回退GPIO检查出现预期失败（期望16实际0），补充第三处引脚后通过；本安全点再次独立运行108项全部通过，证据_scratch/qemu-rtos/nand/key-inputs-idle-safe-point-20261203-01/verification.json。

前两GPIO版本已通过独立高低RAM六项、Linux highmem六项和ERET作用域两种实际ARM回归；第三GPIO加入后重跑了上述108项输入检查，未声称重跑全部回归。历史完整套件还有IRQ park超时，不能称完整回归全绿。本轮也未执行新模型下的原厂完整启动，原逻辑held-key掩码是否归零仍待现场验证。

另修复patch_qemu.py中两处已有补丁的skip标记与实际替换文本不一致的问题（common-code include、SSP0 peer），不改变生成C代码语义。从原上游s5-rtos.c重建全部25项机器补丁成功，再次应用全部skip；证据key-idle-patch-recreate-20261203-03/verification.json。

当前build/qemu-system-arm SHA256=9b3f5ebbb4945ea77c8f5498189a094a0eb961ce0f67142138e0659b67fb4c2d；安装目录仍保留旧二进制。现场13已正常退出，本安全点没有运行中的QEMU，未开启现场14，NAND仍按只读配置使用。按用户最新要求在完成本地提交后暂停。

恢复时：用新场景14和显式s1-key-inputs-idle=on启动，先观测原生产者02a6ab50及扫描计数，确认真实逻辑键状态；复核原Linux服务、event115及全局屏障，完成原模式转换后再尝试CENTER和时区handler556806。仍未观察到时区确认链或原主界面。已渲染的仍为原时区Set提示首帧；DSP算法和真实传感器像素输出尚未实现。保留其它agent的未提交工作，本提交仅包含本轮模型、测试、忽略规则及本记录。


## 恢复现场14：空闲输入配置下原厂初始化再验证

用户恢复继续后，以新build和s1-key-inputs-idle=on、其余既有只读NAND及PHY/APU配置启动现场14。原时区首帧和有限LCD同步重现；原/sbin/init入口11aa0为USR ARM，ICC与ICSM原initcall均返回0。本次模块地址分别bf005000/bf009000，按实际入口记录，不硬编码以前现场地址。

原任务126自然到21dc3e/request7fffffff，随后CPU2在4bd2c0从全局等待返回r0=0，event99/100都为7fffffff。证据现场14 native-ui-global-init-return.json。剩余键状态由旧b06744降为400；ADC1.6实际4095，原2e274c采样函数读GPIO7f08040c为16，返回0，因此不能再把剩余400简单归为这条AF电平采样未释放。原映射还将raw400000映射到逻辑400，需继续追踪另一来源。未宣称所有键空闲已验证。

现场14请求1..13全部完成，下一步正在原模式控制器的有限帧处理。主界面和时区确认仍未证明，继续工作，不在此提交后暂停。


## 关键修正：全局等待位于错误触发的退出流程内

现场15对4bd254/4bd268/4bd290/4bd188只读记录实际入口、整数状态、栈和primary区域。首次启动请求4bd188(mode1)来自403b01；随后在原厂用户态init观察之前，CPU2已经进入4bd290(r0=10,LR=49be1f)。原栈含事件f000006、参数6f、原定时回调4a7385及5c476d。证据original-mode-requests.json保存完整上下文。

静态原字节交叉核实：49bdf4处理事件f000006，49be1a调用552308(6f)，该函数跳表6f分支552768经552776调用55220c，再以r0=10转到4bd290。4bd290先累计退出原因026d2238、等event99/100及event115，随后开始退出。因此先前全局屏障成功返回和primary stage0/step454虽为真实执行，却不能解释为无错误的稳定开机；UI当时已在错误触发的退出调用栈中。scene14/15随后stage5→4/step595是退出状态机，595在4bcb0a等待上一ACK=0f，当前0d。继续重复CENTER或初始模式帧不是针对根因的修复。

现场14/15均重现原init、两驱动、全局等待和初始模式完成，原主界面仍未到。下一步现场16从program入口额外观察原错误定时器注册4a738e，捕获6f最初产生位置；不跳过错误处理，不写UI/事件/调度状态。此前报告中“全局初始化屏障解除”的执行事实保留，但其开机阶段含义按本节修正。


## 错误4f生产者、ADC单变量失败与辅助检测电平模型

现场16捕获4a738e(6f,1388)，调用者551f0d，原错误表索引4f/记录7c75a0。现场17捕获真正置位54f9ac(4f)的LR=2bd4a9，原UI消息124304经2bd4a4→54ceba→54f9ac。原生产者224f20在24b2d2返回0且026d6f1c未锁存时发送124315-11=124304（头13/18）。该函数读取1592a0、026d6b8c和原298520。

初始24b28c读取ADC11，并将其与原校准1c90ea=910、1c90ec=963以及159218=512比较。768会清1592a0；将唯一输入改为936的现场18仍捕获同样的54f9ac(4f)和6f定时通知，因此ADC单变量修正不是完整解决。周期24b2f2还会调用2d2972，读取026ce868的300位并累计到原阈值100后清1592a0。2d29fa产生这些位，其检测门2d29d0读取7f082004 bit4反相；相关2d358a还读取7f082000 bit4反相。这两处GPIO当前默认0。物理引脚名称和真实电平尚未确认，不能将其直接命名为电池/盖板。

新增默认关闭的QOM布尔s1-aux-detect-released，只在显式启用时将7f082000/004的bit4读为16，支持字节与半字通道，不注入协议应答、IRQ、回调或固件状态。s1_aux_detect_test.py在旧模型得到缺少属性的预期失败；新build51项实际ARM检查通过，既有键盘108项回归通过。新build SHA256=7407a6aaba47fc9512a7d8d98ea43771a667681996c3fa653fc9c164408fa28d，安装二进制未替换。现场19已开始单变量比较该GPIO选项（相对于ADC936现场18），原厂启动效果仍待验证。

补丁完整重建审计暴露已有apply_replace_all不幂等：旧锚点CPU_INTERRUPT_DEBUG)也匹配已替换的S1_CPU_INTERRUPT_DEBUG)，重跑会重复加S1_。新增2项红绿回归（混合原始/已替换文本、异常匹配数不写文件），修复为保护已经替换的完整文本段后只处理剩余锚点。29项机器补丁和REPLACE_ALL从上游重建成功，重复全部skip，证据aux-detect-patch-recreate-20261203-03/verification.json。早期01验证脚本误用tuple字段、02复测暴露实际幂等问题，均不作为成功证据；03为纠正后的完整验证。此脚本修正不改变当前已构建C代码。
