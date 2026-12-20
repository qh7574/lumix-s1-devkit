# S1固件安全模拟：主线推进

## 可信验收基础

用户授权继续，用于测试真机刷写安全。当前目标先消除回放假通过、按事务配对状态，再查最初的C201生产者；不把诊断HUD等同物理硬件安全，不写真机。

新增只读StartupEvidence：op29请求按client packet、group、command与两项context配对；缓冲复用产生新事务，未完成旧事务拒绝重叠；早先的op52/其它包/错context/请求哨兵不算响应。只有匹配的0响应和真实原启动端点同时出现，才是completed_success。C201及原错误报告为observed_failure，其它未验证状态与超时为incomplete。始终physical_flash_safety_verified=false。

16项新验收/地址解析用例先红后绿，全部主机55/55通过。对历史实际JSON重新分类：C2=observed_failure；C3与O=incomplete，不能再作初始化成功样本。回执见 [测试](../_scratch/strict-startup-20261204-01/host-tests.json)、[历史重分类](../_scratch/strict-startup-20261204-01/historical-reclassification.json)。旧记录未改写。

已从当前QEMU源码确认HMP gva2gpa支持按当前monitor CPU的真实页表翻译，输出完整PA含页内偏移；下一步在真实响应停点按CPU翻译source VA并核对物理内容，再探CPU3内核别名。不会假定VA就是PA，也不会用未命中单VA写观察点排除其它CPU或DMA。


## 严格回放接入与别名正对照

新增维护入口 s1_strict_startup.py 与仅观测的 s1_startup_trace.py。启动前固定loader/program/NAND/候选二进制及全部实际helper、前5条命令、observer源码摘要；覆盖旧探索wrapper，按实际client包与context配对，记录响应原始envelope与命令号。保留未完成/故障现场供owner检查，进程退出码按完成成功0、客机失败1、未完成2、工具异常3区分。旧replay_cold_boot.py及历史证据保持。

首轮真实运行strict-startup-live-20261204-01执行原001—005及额外120秒有界观测，未出现op29，因此结果为incomplete/target_rpc_not_observed；有真实原端点也不能替代缺失的目标事务证据。只读快照已落盘，再经自身owner优雅关闭。这是实际未完成控制，不是一次绿色冷启动。见 [严格回执](../_scratch/strict-startup-live-20261204-01/strict-result.json)。

独立ARM合成测试不加载相机固件或NAND：真实写TTBR、DACR和SCTLR建立VA800050d0与c00050d0到PA50d0的两条映射；gva2gpa两者均返回50d0。原ARM STRH经c00050d0写入C201，800050d0的Z2不命中而物理内存确实变化；改观察c00050d0则准确停在原store之前。两种对照均通过，见 [真实QEMU正负对照](../_scratch/strict-alias-control-20261204-02/report.json)。首次脚本误用不存在的emu.reg接口，仅为宿主异常，已修为既有regs，失败回执保留在01。

刷写验证另有已确认缺口：s1_nand.c为RAM后端，busy固定空闲；只读模式program/erase被忽略且status_fail保持false，不能把这类ack当作真实写入验证。持久化、断电中途编程/擦除、ECC/坏块、恢复路径均须单独建模和验收。本轮未改变这些设备行为，避免混淆C201根因。

## CPU翻译修正、真实失败与物理跟踪检查点

严格回放02已捕获同一client事务：group12000/op29/context125,8d的pending F11E变为C201，随后原固件到2772b8报告31000002。这是observed_failure；最初op52的0仍不属于op29。现场strict-startup-live-20261204-02保留在owner控制器中，未继续执行故障处理。

发现并修复本轮观察器自身的CPU选择问题：QMP每条human-monitor-command创建临时monitor，先发cpu 3再另发gva2gpa不能保留选择。现在在同一请求中显式传cpu-index，回归测试先红后绿。旧02初始mapping表的CPU0—3标签应废弃，正确记录为checked-cpu-mmu-state.json：CPU0—2的VA800050d0→PA800050d0；CPU3该VA未映射，其c00050d0→PA820050d0，不能当作同一源页的别名。

新增只读ARM MMU寄存器读取器及5项回归，用实际收到的qXfer字节数推进XML偏移，避免短片段损坏XML。CPU3为LPAE，TTBR0带ASID3c，当前页表反查289页只取得kernel正对照c00050d0→820050d0，没有找到PA800050d0别名。RTOS短描述符反查只找到同名映射。这些局部结果均不排除其它进程、临时映射、未覆盖描述符类型或设备DMA。

旧候选未启用插件，已独立离线构建启用插件的诊断QEMU（SHA256 e1337b9b448e7749020dda144ec61d5dcdb0942d3285ae6444231dd36f4ccc89）。原有两个/root构建哈希不变；s5-rtos.c、s1-rtos.c和profile源码与封存候选在LF归一化后完全相同。新构建属于不同二进制，不能并入旧二进制成功率统计。物理插件仅观察CPU store，不更改固件或设备返回，也不覆盖DMA。

实际ARM别名控制两例通过：无论VA800观察点是否漏报，插件都记录CPU0、PC3c、VAc00050d0、PA50d0、2字节C201。新构建机型测试94/94，主机测试64/64，原21个用户文件逐个摘要保持。证据在physical-plugin-alias-20261204-01、physical-plugin-profile-20261204-01与physical-write-build-20261204-01。启动strict-physical-live-20261204-01抓PA800050d0的所有CPU写入，结果待收集；未把负命中当作排除CPU或DMA的证据。

## 已确认共享内存的C201写入者

物理跟踪01为incomplete/target_rpc_not_observed，只读快照007后经owner008优雅关闭；没有计入成功启动。物理跟踪02复现了同一group12000/op29的C201及原2772b8错误报告，现场仍保留。插件第6条记录：CPU3、PC410bd6a4、VAb67740d0、PA800050d0、8字节value=03a63c500000c201；低半字为C201。它对应原libc的vstr d0,[ip,#16]。owner008封存寄存器/代码/栈，原libc LOAD段与客机96字节逐字节一致。见strict-physical-live-20261204-02/confirmed-copy-writer.json。

因此旧结论“该VA无CPU store，所以不存在CPU写入者”已被实际反例推翻。当前确认的是共享响应的拷贝写入者，还没有确认最初形成C201的业务条件；不能据此排除设备模型导致上游错误。

增强插件只在指定原拷贝PC申请寄存器读取，其余写入仍只记录物理信息。实际ARM寄存器控制先失败（GByteArray读取追加内容导致误读），清空每次读取缓冲后，两例均通过，回执physical-plugin-register-alias-20261204-03。内存回调的registers.pc可能是TB起点，准确写指令地址以插件insn_vaddr的顶层pc为准。增强运行strict-physical-register-live-20261204-01正在观察，已见原NWA memcpy返回地址11370，尚不标记为C201根因。

## 原生NAND安全负对照

既有bare-metal ARM NAND探针增加s1-rtos机型选项，在独立1MiB合成镜像执行boot0/boot1可写及boot0只读三例均通过，未使用原固件NAND作为可写输入。新审计s1_flash_safety_audit.py检查真实二进制、输入与内存转储摘要，输出not_qualified/exit2：实测拒绝写入仍ACK成功，且写后VM内镜像已变化、原后端文件未变、后续新VM又得到原内容，无法验证持久化更新与重启恢复。它只判定当前模型缺口，不能签发真机刷写安全结论。

5项新审计测试先红后绿，主机总计69/69。实际错误二进制摘要负对照被拒绝且未生成资格文件。见flash-safety-native-baseline-20261204-01/verification.json及safety-qualification-checked.json。后续仍需要实际更新程序、持久化后端、掉电中断、忙状态/保护错误、ECC/坏块与真实启动链校准。

## 已确认原Linux DFS的7→C201

增强寄存器运行同样捕获匹配op29的C201。共享写入时原libc返回地址11370，源数据r1+10中已含C201，栈保留NWA的11cd8；原NWA在1136c执行488字节memcpy，来自其Unix socket接收循环。它是转发环节，不是最初业务错误。

新增s1_dfs_trace.py：只接受CPU3、ARM用户态及与原DFS ELF32 LOAD段32字节一致的停点，拒绝其它进程复用低VA的碰撞。原DFS SHA256 bd9ac46a70ac37f8e77ef4472cc752a5c6e6c298a5a1fff869a254c33cc2a4d1。4项身份/ELF用例先红后绿，完整主机73/73。驱动--dfs-trace显式启用，记录实际源码与rootfs身份；没有修改客机代码或返回值。

静态独立核对：DFS跳表基址1c3c4，索引cmd-1，op29表项1c464→1c9e8→16cf8→16534→3605c。真实strict-dfs-live-20261204-01取得9条原DFS命中：op29入参r1=0/r2=0/r3=1，请求context125/8d、command29；设备结构检查360f0返回0、同步36104返回0；3607c/1660c实际返回7；1665c走普通错误转换，165c0的r11=C201，1c9fc的r0=C201。随后同一事务经NWA写入PA800050d0，匹配RTOS响应并到原错误报告2772b8。

这确认C201来自原DFS的底层7转换，仍未确定7的底层产生条件，不赋予它猜测性的错误名称。原记录保存于strict-dfs-live-20261204-01/confirmed-dfs-status-origin.json。strict-result的producer_captured仍只表示旧VA写观察器，不包含DFS业务溯源，不能单看该false否认本节独立证据。原故障VM保留。下一轮strict-dfs-live-20261204-02增加24bc0下属原驱动回调调用/返回及35ee0返回观察，继续查7的来源。

## 已确认PCI存储路径缺口

strict-dfs-live02实际回调为74298→740bc，类型2的PCI存储适配器，不能把最初查到的/dev/sdd候选当结论。其open返回2，错误槽7，后续仍为DFS7→C201。

strict-dfs-pci-live-20261204-01进一步观察三次完整原重试：/dev/pvc_pci_power每次打开成功、7040控制返回0；/sys/bus/pci/devices/0000:01:00.0/device每次open返回-1，errno2；/dev/nvmd每次open返回-1，errno6；最终原74250/7426c构造错误7。errno通过实际TPIDRURO和原libc __errno_location动态TLS GOT偏移16只读获取，24字节函数身份逐一核对，未调用或修改客机函数。参考Linux ARM原errno定义可命名为ENOENT/ENXIO；不把后端7直接命名为这两个errno。

owner008只读查询实际QEMU PCI拓扑为空，板级仅有7f0f0010的研究PHY状态，没有链路、端点或IRQ。原DTB明确声明panasonic,pvc03v-pcie/snps,dw-pcie根桥；实际NAND候选逐页还原的28_dtb与stock4096字节完全相同。没有使用旧s1-linux的prepared-DTB作为native证据。

见strict-dfs-pci-live-20261204-01/confirmed-pci-storage-failure.json、pci-model-paused-snapshot.json及原MMIO树。主机74/74。补齐的下一步是原PCI根桥/端点传输与原驱动开机路径，计划在notes/plans/2026-12-04-s1-pcie-storage.md；不会把PHY置位、虚构节点或把C201改0作为修复。仍未完成真机刷写安全资格。

## PCIe首个硬件探针检查点

原内核解压SHA f6a11cac6f92a813cd4fad67488f941b49fb416eccc494e9a4b4b8f698519c1c，恢复31,120符号并验证地址单调、压缩名类型及markers。do_one_initcall、wait_linkup、link_up三项驻留函数各64字节与客机一致；probe处于_sinittext c04992e0至_einittext c04b5290，启动后字节已变化，009失败原记录保留，不当作驻留身份核对。owner010核验PCI平台对象确已分配，原probe没有被跳过。

新增s1_pcie.c/h与ARM探针，S1_PCIE=1显式启用，默认和S5保持；复用DesignWare与通用NVMe核心。原DTB/驱动确定DBI/ELB、MSI GIC352、INTx GIC365、链路ELB464bit8及卡存在494bit4。实验训练/复位延迟10us尚未真机校准，PHY仍使用独立原研究属性；通用RootID与NVMeID也不冒充真机身份。ELB热插拔/控制IRQ、多槽、迁移及真实时序未完成。

探针先在旧候选失败“实际PCI host不存在”。新构建首轮无端点通过，带端点因测试使用错误总线名s1-pcie启动失败，按原QEMU源码校正为dw-pcie后通过。进一步真实ARM越界负测发现通用DesignWare64位基址与32位limit相减回绕：PA400020004的写入错误转为NVMe配置Command写。首版4663df4实际将00100000改为00100006。修正limit上32位继承base并禁用逆序范围后，候选d7ef13f在相同测试触发原ARM data abort，Command保持00100000；正常配置枚举、初始链路0/启用100/关闭0、无端点全FFFFFFFF以及无关高RAM哨兵均通过。对照06/07为同一测试源码90f28411d96aeca238c2510bc5ed07a6ffa8d2b6816b7de0e4d14513711769ad。05的独立高RAM探针原候选本就通过，不把它误写为旧bug破坏RAM。

构建补丁PL022重复插入也先红后绿修正，Kconfig/设备源码/DesignWare重复应用摘要一致。实际独立ext4构建、未覆盖旧候选，原两/root构建摘要和21个用户文件未变。主机75/75，默认机型94/94。新模型尚未验证NVMe DMA、MSI完成或原nvmd/DFS开机，不能把配置空间探针成功当完整启动，更不能当刷写安全。下一节点为实际ARM提交NVMe admin命令，核验设备DMA和中断。
