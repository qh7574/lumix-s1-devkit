# S1 PCIe AXI 孔径续修（2026-12-05）

用户于2026-12-05要求继续推进、保存检查点commit并及时更新note。主线仍为main；不push、不写真机。本文记录本轮新证据，原运行失败回执不改写。

## 审计后的状态修正

原配置窗口提交b88a68c为两个4KiB CFG区。后续owner原始记录已证明原内核执行资源分配：`pci_bus_size_bridges=1`、`pci_bus_assign_resources=1`、`pci_bus_add_devices=2`；桥窗口分配`0x400000000–0x4000fffff`，端点BAR0分配`0x400000000–0x400003fff`。见[owner-wait-samples](../_scratch/strict-cfgwin-live-20261205-02/owner-wait-samples.json)。BAR分配不等于PCI Command memory-enable、原NVMe probe或`/dev/nvmd`可用。

原`E14`也不能作为客机wedge证明：[owner-diag-02](../_scratch/strict-cfgwin-live-20261205-02/owner-diag-02.json)记录了CPU3下相关内核VA为Unmapped。旧stage3首次失败回执保持；后来相同封存代码以新请求010成功，见[原失败003](../_scratch/strict-cfgwin-live-20261205-02/completed-003.json)与[新成功010](../_scratch/strict-cfgwin-live-20261205-02/completed-010.json)。不能把owner诊断后的运行重新算作干净严格启动。

封存004的owner重放014/018还有独立宿主前置条件错误：其首行仍检查旧`completed-003.json`的`ok`，而旧值为false；因此没有执行后面的frame IRQ测试。见[重放代码](../_scratch/strict-cfgwin-live-20261205-02/owner-sealed-004.py)。这与严格驱动自动snapshot命令不是同一件事；保留各自失败，后续用明确的新依赖方案处理，不能把旧失败改成成功。

## 新孔径源码与测试前提

接手时工作树已有未提交512MiB AXI aperture尝试，覆盖CPU `0x400000000 + 0x20000000`。其读写wrapper都传非空指针，但共用函数以指针是否为空判方向，导致读进入写分支；`MemoryRegionOps`还误用单数`*_with_attr`。原候选二进制不包含这份半成品的可验证构建身份。

本轮按真实ARM先红后绿推进，构建产物和原文件备份统一放在`_scratch/pcie-axi-repair-20261205-01/`。原脏源码、旧ignored探针、原git状态及完整tracked diff已保留在其中`before/`。无关未提交成果和旧现场保持。

继承的探针前提同时需要修正：BAR `0x10000000`在原MEM limit `0x01fffffe`之外；PCI Command读回包含上半字Status；未写CC.EN时不能要求CSTS ready；64位memory BAR还保留低位类型4。修订探针选用范围内BAR `0x01000000`，检查CAP、INTMS写置位/重复读不改值/INTMC清位、CFG往返身份与BAR保持、非零base/target翻译、CFG1及越界/禁用/不支持类型。它只加载合成ARM和64MiB合成NVMe，不加载相机固件或NAND。

## 已运行的红灯与当前构建

- `red-old-candidate/`首轮先揭示探针自身遗漏BAR类型位，按独立PCI语义校正断言；该失败保留，不计模型红灯。
- 同一旧候选SHA256 `ee0c5db997307b9a91efe8348bbe83e1e33af707de4078d19f71f5a34e49eab5`在`red-old-candidate-v2/`真正失败于NVMe CAP读取。PCI身份`0x00101b36`、class、Command `0x00100006`、BAR `0x01000004`均正确；MMIO发生data abort，共12个，非目标4个。这是旧CFG-only孔径不能承载MEM流量的实际反例。见[原始回执](../_scratch/pcie-axi-repair-20261205-01/red-old-candidate-v2/report.json)。
- 本轮源码已改为显式读写方向、little-endian缓冲读写、MEM与CFG0/CFG1区分、完整访问跨度检查、不支持类型返回decode error，并纠正attrs API；尚未宣称通过。
- 独立构建脚本为[build-candidate.sh](../_scratch/pcie-axi-repair-20261205-01/build-candidate.sh)，计划使用新的私有ext4镜像和未安装候选，重复应用patch核对摘要，不覆盖/root原构建或旧artifacts。首个`green`作业已收集，exit1：默认WSL用户无权只读校验`/root/s1/qemu-src`内两个原构建；失败发生在创建镜像/复制源码/编译之前，见[构建日志](../_scratch/pcie-axi-repair-20261205-01/build-green.log)。后续应按既有构建环境显式使用`wsl -d Ubuntu-24.04 -u root -- bash .../build-candidate.sh green-root`，保留本次失败日志，不修改全局权限或覆盖旧构建。当前没有新binary或绿灯结果。

## 2026-12-05续接：真实ARM与回归绿灯

上述“当前没有新binary”是首轮权限失败时的历史状态。显式WSL root的`green-root`已构建成功，但ARM测试先暴露探针漏配根桥MEM范围；仅补根桥`MEM[0x01000000,0x010fffff]`和Command=6后，同一binary的CAP/INTMS/INTMC断言通过。原失败回执保留，不放宽寄存器断言。

进一步加入未映射PCI读写及根桥decode关闭测试，发现新adapter误用DesignWare的DMA地址空间：它含默认入站RAM回退，因此CPU出站访问会改CPU物理RAM。`red-dma-fallback-v2/report.json`在撤去原生低地址viewport别名后，证明两个RAM快照+0x0c从0变为`0x5a5a0006`，仅4次异常而非7次。修复为独立AddressSpace，根仅为`host.pci.memory`，不改端点DMA/iATU入站行为。

最终独立候选`artifacts-outbound-root/qemu-system-arm`：SHA256 `388cfab7de6be4add4bebb57dbdac43fdb589304c42139cce2fc088b34d713a4`；C源码`86b8758631d847eb45a3a88106b63f2fcc44fa990b6b320fee9de28c142974a1`。重复应用补丁摘要一致；两个`/root`旧构建前后SHA256一致，无覆盖安装。实际执行`run-candidate-regressions.sh outbound-root` exit0，包含：

- ARM孔径正例：CAP=`0x0f0107ff`、INTMS `[0,0x5a,0x5a,0x48]`、非零base/target与CFG往返；精确7个异常PC；两处CPU物理RAM不变；合成介质哈希不变。
- 孔径关闭控制、既有PCI配置端点有/无、NVMe Identify DMA和MSI-X→DesignWare→GIC及ack均通过。
- 默认机型/profile矩阵通过；宿主完整discover为79/79（2.652s、exit0）。结果与报告哈希保存在[检查点核验](../_scratch/pcie-axi-repair-20261205-01/checkpoint-verification.json)。

## 严格重放的宿主修正与新场景

检查点为`63785b4`。随后先运行四个失败行为测试，再实现CPU3 User模式`0x11aa0`的条件等待（封存命令2之后、命令3之前）；等待不会把内核初始化PC、其他CPU或超时视为成功。封存命令内的`completed-NNN.json`依赖按本轮成功请求号绑定，缺失依赖拒绝执行，旧失败回执不修改。测试实际执行保留guard的新代码，验证成功请求能通过、同一新请求改为失败会阻止后续代码。

高频内核探针在每个PC采集12次后移出观察点集，避免停止记录后仍无限trap；计数明确标为采样数。翻译通过明确`cpu-index`及既有`gpa:`解析器，实际寄存器读取也先选择命中CPU。新增物理内核日志工具只在CPU3翻译成功后`pmemsave`，Unmapped明确保留，禁止猜PA或用其他CPU的RSP虚拟内存失败推断wedge。新增宿主测试与完整结果见执行ledger；真实ARM硬件绿灯不因此等于原厂启动验收。

新原厂场景为`_scratch/pcie-axi-repair-20261205-01/strict-original-01`，固定候选`388cfab7...`与全新64MiB合成NVMe；沿用只读NAND及原有显式PHY/APU/UART/Cairo夹具。初始身份检查和原厂程序加载通过，封存1/2和入口检查成功（CPU3 pc=`0x11aa0`、cpsr=`0x600b0010`），命令3在后续RTOS虚拟内存取证遇到E14，snapshot也失败，保留原始失败4/5，不宣称启动成功。新增宿主完整discover为87/87（2.163s、exit0）。旧三个owner/VM未连接、未控制。

新场景只经其已有owner诊断：CPU0相关VA全部Unmapped，CPU1/2仍identity，CPU3内核日志VA映射到`0x824fd984`（因此不得猜`0x804fd984`）；内存树显示原生`PCI Outbound Viewport0 MEM[0,0x01fffffe]`仍与CPU低RAM重叠。新ARM最小RED `red-low-ram-alias/report.json`固定同候选，CFG活跃时向CPU RAM `0x02010000`写`0xa5a55a5a`却读回`0xffffffff`。当前确认的是原始viewport别名造成低地址遮蔽，不能靠CPU选择掩盖；下一步只在平台孔径启用时撤掉上游原始出站MEM/CFG系统映射，再构建并重跑。

## 低RAM遮蔽修复的第二检查点

宿主修正提交`7999c0c`。上述低RAM RED之后，仅在`S1_PCIE_CFG_WINDOW=1`时将上游4个outbound viewport的MEM/CFG MemoryRegion从system中移除，保留寄存器及更新逻辑，平台孔径为唯一CPU出站入口；入站DMA和默认关闭路径不变。QEMU本地API确认无container的region地址更新不会重新映射。

新独立候选SHA256 `7d7d2b24bf9f2b892c0dce2cb072c97b6f611e2b5888e216d1c04a04c4344d69`，源码`801c91b25e0c562672da6a597c94f2a98e556dbb0e1ad72ec2ae0edece506765`。`run-candidate-regressions.sh relative-root` exit0：原先低RAM反例现CFG读回`0xa5a55a5a`、MEM读回`0x5a5aa5a5`；原CAP/INTMS/CFG/翻译、精确7个异常PC、RAM保护、介质不变全部通过，关闭控制、PCI、NVMe DMA/MSI与profile94/94均通过。完整宿主discover87/87（2.264s）。补丁重复摘要和旧构建前后摘要一致，报告身份见[第二检查点核验](../_scratch/pcie-axi-repair-20261205-01/relative-checkpoint-verification.json)。

接着启动`strict-original-02`，使用这份新固定候选和全新独立NVMe；原失败01的所有证据保留，完成诊断后只通过其owner请求009 quit关闭该新VM，原owner作业最终exit3（原始harness失败）已收集。2026-12-05本轮只读ps复核：交接列出的旧九个PID均不存在，按三个历史场景名也无进程匹配；本轮未向其发请求或信号，不能继续把交接时的存活状态当作当前状态。两个原构建SHA仍为`7407a6aa...`/`f65d550e...`。

低RAM修复检查点为`fc91e99`。新场景02现已通过封存1/2、入口就绪、封存3（新请求004）、DFS observer安装（005）、封存4（006），进入命令5原始帧推进；guard实际依赖新成功请求004。仍未观察目标事务和原端点，不能用合成测试绿灯替代。

## 第二轮原厂运行的最终回执

`strict-original-02`自动观测现已结束：全部5条封存命令、插入等待和DFS observer安装均成功，自动snapshot为请求009；最终`incomplete/target_rpc_not_observed`，原启动端点已命中但目标事务为空，DFS events=0，没有harness_error。保留该原始结果，不改写为成功。自动运行结束后仅通过其owner请求010保存PCI、CPU、实际CPU3页表翻译后的物理内核日志及内存树；随后请求011 quit关闭本轮自建VM，owner作业以原始incomplete的exit2结束并收集。未向历史现场发控制。

## 原始分配地址0的新增反例

新场景02已通过全部5条封存命令，原启动端点已命中，但当前`transactions=[]`、DFS events=0，仍为`incomplete/target_rpc_not_observed`，不能把端点单独作为存储启动通过。

独立合成ARM特征用例`probe-zero-bar.py`仅将既有孔径用例的BAR基址和根桥MEM范围改为0（对应原内核资源分配的PCI bus address0），固定`7d7d2b24...`实际失败于CAP：config身份、Command6与BAR读回4正确，但NVMe MMIO共多出10次abort，总17次，低RAM保护仍通过。回执[地址0特征测试](../_scratch/pcie-axi-repair-20261205-01/characterize-zero-bar/report.json)保留，尚未修改机型或硬件策略。

本地QEMU9.2.4 `hw/pci/pci.c`的`pci_bar_address()`（1470–1510行）以`MachineClass.pci_allow_0_address`决定是否拒绝BAR0地址0；当前native S1 class未设置此字段。下一步应独立核对并以该真实ARM RED驱动最小S1策略/永久回归修复，然后重新构建、跑完整矩阵和全新原厂场景；不能改客机BAR分配或强制返回成功。该差异尚未证明是当前缺少op29的唯一原因。

## 原始零地址 BAR 的修复检查点

永久真实ARM回归新增`--bar 0`，保留默认`0x01000000`、完整寄存器与7个异常PC断言、低RAM/物理RAM保护和默认关闭控制。旧`7d7d2b24...`上该永久用例再次在CAP失败，config身份、Command6及BAR4正确，17个异常；见[永久零地址RED](../_scratch/pcie-axi-repair-20261205-01/red-zero-bar-permanent/report.json)。核对S5父类未设置策略，而本地QEMU ARM virt/sbsa-ref使用`pci_allow_0_address=true`。仅native S1 class启用同一QEMU策略，允许原客机分配的PCI bus address0；未改客机分配器、Command或返回值。

新隔离`zero-bar-root`构建exit0，候选SHA256 `d7f6682c86aeadc8f20ab7435b1923c12d4482769db0e32097970cb53ddc5dd1`，永久探针SHA256 `464c847b996a8cd6710af50e0ad1a36cca05868e67e4be0b6d9287c6aad624df`。重复patch一致，两个原构建前后摘要不变。实际矩阵全部通过：零/非零BAR均CAP与INTMS正确、精确7个异常且RAM保护通过；关闭控制28异常；既有PCI有/无端点、NVMe Identify DMA/MSI-X→DW→GIC/ack、profile94/94通过。完整宿主87/87（3.047s）。见[零地址检查点核验](../_scratch/pcie-axi-repair-20261205-01/zero-bar-checkpoint-verification.json)。

随后启动全新`strict-original-03`，使用该固定候选与全新独立64MiB合成NVMe、原只读NAND及既有显式夹具。该场景尚待原厂NVMe/DFS/op29与端点联合验收；合成零地址绿灯不证明它是旧场景唯一故障。

## 原厂第三轮：MSI 能力差异

零地址检查点提交`341ee25`。全新original03全部封存命令、等待和DFS安装成功，原端点已命中；目标packet `61226048`、context `[293,141]` 的group0x12000/op0x29却得到匹配`C201`，因此是`observed_failure`。43个原ELF身份核对的DFS事件中，三次sysfs打开均返回fd17，三次`/dev/nvmd`打开均errno22（实际libc/TLS核验）。owner请求010读到BAR0已映射到PCI地址0，并通过CPU3真实翻译PA `0x824fd984`保存内核日志。日志明确原`XQD_CFexpress_DD`在`nvm_init_pci`的`PCI_enable_msi`返回-22。见[第三轮失败](../_scratch/pcie-axi-repair-20261205-01/strict-original-03/strict-result.json)、[DFS摘要](../_scratch/pcie-axi-repair-20261205-01/original-03-dfs-summary.json)及[物理日志解码](../_scratch/pcie-axi-repair-20261205-01/strict-original-03/kernel-log-decoded.txt)。证据保存后仅经该owner请求011退出，作业以原始失败exit1收集。

从原只读rootfs提取的`nvmd.ko`重定位反汇编确认它调用`pci_enable_msi_range(dev,1,1)`；当前通用QEMU NVMe只有MSI-X，原驱动没有MSI-X回退。新永久ARM admin模式先在`d7f6682...`验证RED：Identify DMA/CQ和保护区正确，但capability walk找不到MSI，DesignWare MSI状态0、GIC IAR1023。该失败保留在[MSI RED](../_scratch/pcie-axi-repair-20261205-01/red-nvme-msi/report.json)。

随后以幂等源码patch增加默认false的实验`nvme,x-msi=on`选项：QEMU标准`msi_init/notify`提供单个64位消息；NVMe CQ完成及INTMS/INTMC控制发送，MSI-X优先路径保留，SR-IOV组合明确拒绝。未修改原驱动或强制返回值。新隔离`msi-root`候选SHA256 `41f75b4e5a35555cd9cae0960d139c8742f60e0b005954a3b67bfa9e37f6a31c`，构建及重复patchexit0，原二进制不变；完整实际矩阵10项通过，包含零/非零BAR、默认关闭孔径、PCI、MSI-X、单MSI、MSI可用时MSI-X、NVMe mask/unmask、MSI默认关闭及profile94/94；宿主87/87（2.909s）。报告身份见[MSI检查点核验](../_scratch/pcie-axi-repair-20261205-01/msi-checkpoint-verification.json)。这是实验端点能力扩展，仍非CFexpress等价性证明。

全新original04已用该固定候选、新独立64MiB介质和显式MSI选项启动，原厂事务联合验收仍待其实际结果。最终整体现审查尚未派发。

## 原厂第四轮：成功打开后的重新枚举故障

MSI检查点`cdd7059`。original04全部封存命令通过，首轮sysfs及`/dev/nvmd`均fd17，原几何ioctl、底层和mount-backend返回0；随后原成功分支再次执行设备流程。第二次open时Linux在`ioREAD32+0x38`读取VA `0xc2a98000`发生同步external abort，进程为dfs。最终仍为`incomplete/target_rpc_pending`，不是零响应验收。见[第四轮回执](../_scratch/pcie-axi-repair-20261205-01/strict-original-04/strict-result.json)与[原物理日志](../_scratch/pcie-axi-repair-20261205-01/strict-original-04/kernel-log-decoded.txt)。

owner只读请求011确认该VA实际仍映射PA `0x400000000`；当前iATU MEM启用、BAR0保持映射，但根桥Command低16已为0、MEM转发alias被禁用，CAP物理读取失败，见[故障上下文](../_scratch/pcie-axi-repair-20261205-01/strict-original-04/owner-abort-context-01.json)。当前hypothesis是上游DesignWare DBI强制4字节实现宽度导致16位PCI_STATUS写入清掉相邻Command；需真实ARM窄写RED后再决定生产修复，不能强制客机Command来继续。

图像独立读取也未完成：当前模型不支持图像输入，modlens没有配置视觉provider；保留原始帧，不作视觉验收结论。

## DBI 窄写的可重复反例与修复

上述PCI_STATUS假设在同一`41f75b4...`的ARM用例中被排除：16位STATUS写后Command保持6、CAP可读，结果保留在`red-dbi-subword`（目录名不代表该结果为RED）。继续核对原内核可见重新初始化会在`c01b0104`以`dw_pcie_cfg_write`窄写root Device ID（offset2、size2、0xabcd）。上游DBI的`impl.min_access_size=4`保留offset2却将访问长度升为4，覆盖Command字节4/5。

永久ARM probe增加该精确访问后，旧候选真实RED：STATUS前后均`0x00100006`，Device ID窄写后变`0x00100000`，后续CAP多一次abort、总8个，RAM保持不变。见[Device ID半字RED](../_scratch/pcie-axi-repair-20261205-01/red-dbi-deviceid-halfword/report.json)。生产修复仅把DBI实现最小访问宽度改为1，继续使用PCI配置原生长度/写掩码处理，max4与不支持非对齐访问保持；没有在客机现场写Command或跳过错误。

新`dbi-root`构建exit0，候选SHA256 `6a9b8d24a7286763e0b9b398153f447639a72a2f05d72a5648222a7f53b629d4`，DesignWare源码`f727ef05727172da1b42706dfca44c5a52d9f160d3c393b7bcf08482f84e4b78`。完整10项实际矩阵exit0，零/非零BAR下STATUS及Device ID窄写后Command均6，CAP正常、精确7个负测异常；单MSI/屏蔽/MSI-X/关闭控制与profile94/94保持。完整宿主87/87（2.603s），重复patch及原构建前后摘要一致。见[DBI检查点核验](../_scratch/pcie-axi-repair-20261205-01/dbi-checkpoint-verification.json)。

original04保存自动结果、物理Oops、页表与DBI只读上下文后，仅经owner请求012退出，原incomplete作业exit2已收集。接下来全新original05固定本候选、新介质与显式MSI选项，验证原重新枚举和RPC终态；原第四轮结果保持不变。

## 第五轮最终状态：原厂路径进到 C202

DBI检查点为`5c9b736`。全新original05固定`6a9b8d24...`、新独立64MiB介质和`x-msi=on`，全部封存命令/等待/DFS安装成功。56个原ELF身份核对的DFS事件证明两轮sysfs及`/dev/nvmd`均fd17、driver open返回0、geometry ioctl与底层初始化/mount-backend返回0；原重新枚举后的第二次open也已返回。已解码物理内核日志143条未见前轮external abort、NVMe MSI初始化失败或probe失败。根桥Command只读回读为`0x00100107`，iATU MEM保持启用。

目标packet `61226048`、context `[293,141]` 的group0x12000/op0x29现得到匹配`0xC202`，端点已命中。原自动回执保留为`incomplete/unclassified_guest_status`，不是零响应成功。见[第五轮原回执](../_scratch/pcie-axi-repair-20261205-01/strict-original-05/strict-result.json)、[事务证据](../_scratch/pcie-axi-repair-20261205-01/strict-original-05/startup-evidence.json)、[DFS摘要](../_scratch/pcie-axi-repair-20261205-01/original-05-dfs-summary.json)及[最终身份核验](../_scratch/pcie-axi-repair-20261205-01/final-original-05-verification.json)。

原DFS静态代码`0x1676c`会构造C202；可由`0x16764`的字段乘积与`0x80000`比较或`0x16808`后的其他错误分支进入。当前仅在`0x165c0`记录到原fp=C202，尚缺`0x16708`处后端返回值、`sp+0x14`更新后的指针和`+0x20/+0x24`实际字段，不能据静态条件把C202直接命名为“未格式化”或改介质来绕过。后续应在新的原厂诊断运行，以原代码身份核对的有界只读观察取得这些值，再沿实际首个错误继续。

owner请求010保存自动结果后的物理日志与PCI；请求011尝试读取旧DFS用户VA时CPU3页表已Unmapped，E14仅作为取证失败保留，不作为guest wedge或过去数据的证据。随后仅经owner请求012退出本轮自建VM。所有原厂场景03/04/05证据保持，各自原始exit1/2/2已收集；未执行客机函数或写寄存器来制造成功。最终整体现审查仍未派发，重复成功冷启动、UI流程和原厂零响应仍待完成。

## 第六轮：C202 来自后端 A602，不是几何乘积

original06 固定同一 `6a9b8d24...` 候选及新的 64 MiB 全零虚拟介质。临时观察器在 CPU3 用户态命中时逐个比对 32 字节原 ELF 指令，再只读保存数据；新增点每点最多 12 次有效样本，不组合 KernelProbe、不改原回执逻辑。诊断宿主测试 4/4、完整宿主套件 87/87。五条封存命令、等待、安装、观测与快照 001–009 均成功。

两次实际次序都是 `0x16704 → 0x3d754 → 0x3d954 → 0x16708 → 0x16808 → 0x1676c`：`0x3d568` 返回 A602，外层保留 A602、恢复 `[sp+0x14]` 的旧指针；`0x16808` 后按 `r8 & 0xff00 = 0xa600` 与 `0xa000` 比较走入 C202 构造。`0x16754/0x16764` 的几何字段加载及乘积比较两次都未命中，不能用未被采用的字段解释失败。见 [原 DFS 轨迹](../_scratch/pcie-axi-repair-20261205-01/strict-original-06/dfs-service-trace.json#L2098-L2269) 和 [68 事件及输入身份封存](../_scratch/pcie-axi-repair-20261205-01/final-original-06-verification.json)。

原端点命中、匹配 packet `61226048` / context `[293,141]` 的 op29 仍为 C202，原判定仍为 `incomplete/unclassified_guest_status`（exit 2）。介质哈希与两个旧候选均保持；仅由该场景的请求 010 关闭。下一步使用新的 original07 空白盘对照：抓取块读返回及实际 LBA0 数据、媒体解析校验和首个 A602，区分读链路异常与介质内容拒绝。在取得证据前不格式化或改硬件模型。

## 第七轮：原厂 DFS 读到全零扇区后拒绝介质内容

新的全零盘对照 original07 两次都请求 LBA0 单扇区；原 `0x3c184` 和候选分区读 `0x3c034` 均返回 0，实际各读到 512 字节全零。原格式检查 `0x3c04c/0x3c078/0x3c0bc/0x3c0e8` 返回 A602，`0x3c0fc → 0x3d5cc → 0x16708 → 0x16808 → 0x1676c` 延续到 DFS 分派返回 C202。`0x3bedc` 的第二种校验读取 stock ELF 原字面 `EXFAT   `；之前的实际读取及校验返回已排除这次失败是块读取返回非零或几何乘积超限。92 个 CPU3 用户态事件独立复核原指令、扇区内容和顺序，见 [DFS 解析反例](../_scratch/pcie-axi-repair-20261205-01/original-07-dfs-parser-red.json) 与 [块读轨迹](../_scratch/pcie-axi-repair-20261205-01/strict-original-07/controller.log#L175-L187)。

这次**只有 DFS 直接观察到 C202**；虽然原端点与目标请求都已命中，RTOS 并未在预算内观察到匹配的终态，原严格回执仍为 `incomplete/target_rpc_pending`。要求再现匹配 C202 的验证器据实退出 1；原先 original06 的匹配 C202 证据保持。original07 所有自动回执成功、全零盘哈希不变，且仅经该 owner 的请求 010 退出（exit 2）；见 [最终回执封存](../_scratch/pcie-axi-repair-20261205-01/final-original-07-verification.json)。

因此下一对照只使用一份新建的常规 exFAT 文件作为合成卡：64 MiB、512 字节扇区、4 KiB 簇、卷从 LBA0 开始。未改原空白盘、NAND、固件、QEMU 或严格判定。隔离复制的 `exfatprogs 1.2.2` 生成，`fsck.exfat -n` 检查干净，主/备引导扇区及介质摘要复核，见 [合成镜像身份](../_scratch/pcie-axi-repair-20261205-01/fixture/s1-empty-exfat-64m-v1.json)。新 original07-exfat 用同一候选及虚拟设备序列号，以从种子复制的独立可写文件启动，恢复基线 DFS 观察器以减少额外停点的调度干扰。当前只验证了文件系统夹具本身，原厂零返回仍待实际结果。

## exFAT 对照的实际结果：匹配 B00E，仍未通过

original07-exfat 使用上述新种子的独立副本、固定候选与基线 DFS 观察器。原 NVMe/sysfs 打开均 fd17，driver open、geometry 与 lower/mount-backend 均返回 0；目标 packet/context 的 group0x12000/op0x29 却匹配返回 `0xB00E`，随后 RTOS 原错误报告值 `0x31000002`。封存命令 5 因该原错误停止（请求 007 为 false），snapshot 请求 008 成功；原 verdict 为 `observed_failure/guest_error_report_or_matched_c201`。此 reason 是既有判定器的通用标签，**实际匹配状态是 B00E，不能改称 C201**。见 [原严格结果](../_scratch/pcie-axi-repair-20261205-01/strict-original-07-exfat/strict-result.json) 和 [原 DFS/事务输出](../_scratch/pcie-axi-repair-20261205-01/strict-original-07-exfat/controller.log#L139-L179)。联合验收脚本据实失败 exit 1；不把 C202 消失视为完成。

仅经该 owner 的只读请求 009 保存 root Command=`0x00100507`、PCI 与经真实 CPU3 翻译的物理日志。135 条解码 printk 没有匹配之前的 abort/Oops/MSI 初始化失败。种子仍保持原哈希；工作副本仅 LBA0 的偏移 112 从 0 变 255（exFAT PercentInUse 字段），没有宿主改旧盘。随后请求 010 quit 关闭本轮 VM，原作业 exit 1；见 [B00E 后置证据](../_scratch/pcie-axi-repair-20261205-01/b00e-post-result-verification.json)。

原静态代码还存在多处 A606/B00E 转换，尚不能根据错误码直接更改容量或簇大小。新的 original08-exfat 仍从同一 64 MiB 种子复制，仅新增有界、核对原指令的只读观测：`0x16708/0x167b8`、各后端返回、容量比较操作数及候选 A606 构造点。该诊断的退休测试先失败（第 9 个样本），实现后 1/1 通过；硬件模型、固件与原始回执均未改。

## original08 的最终回执与下一取证点

original08-exfat 全部封存步骤、等待、observer 安装、自动观测和 snapshot 001–009 均成功；原端点命中，但目标事务为空、DFS events 为 0。原回执为 `incomplete/target_rpc_not_observed`，不是 B00E 再现或零返回验收。这次没有提供实际容量比较操作数，不能拿静态 A606 分支推断应扩大介质或调整簇。见 [original08 封存](../_scratch/pcie-axi-repair-20261205-01/final-original-08-exfat-verification.json) 和 [零样本摘要](../_scratch/pcie-axi-repair-20261205-01/original-08-b00e-summary.json)。

只经 owner 请求 010 读取 PCI、root Command=`0x00100507` 和实际 CPU3 翻译后的物理内核日志，解码 134 条记录；未用旧用户 VA 或猜测 PA。介质工作副本和 exFAT 种子摘要仍完全相同；两个旧 QEMU 二进制重新核验不变。最终仅经本 owner 请求 011 quit 关闭，原作业 exit 2。后置检查首次因 controller log 追加 owner 输出而拒绝继续；随后核对原封存字节仍为当前日志的精确前缀后才关闭，严格结果、事务与 DFS 回执摘要保持不变。见 [后置核验](../_scratch/pcie-axi-repair-20261205-01/original08-final-post-verification.json)。所有本轮任务 VM 均已通过各自 owner 退出，临时脚本、介质与失败回执均保留。

下一步重新以同一固定候选、同一种子的新副本，取得 `0x16708` 的真实返回值及 `0x167b8` 的进入条件，再沿实际 A606 首个产生点取值。已有候选观测代码和静态路径保留于临时区域；original08 未取得样本，应先恢复可重复的原厂请求路径，不能改旧回执或制造请求。仍需原 NVMe/DFS 零返回与启动端点联合验收，随后重复成功冷启动、原 UI 流程和唯一一次最终整体现审查。

## original09/10：已实证 A606 进入 B00E 分支

original09 在相同候选与同一种子的新副本上重复广泛观测，仍为 `incomplete/target_rpc_not_observed`：自动 001–009 全部成功、端点命中，但目标事务与 DFS 样本均为空。91 帧原始推进已完成，不能据此判断容量条件。原回执封存后仅经自己的请求 010 退出，见 [original09 封存](../_scratch/pcie-axi-repair-20261205-01/final-original-09-exfat-verification.json)。

随后 original10 将新增停点从 28 个缩减为 `0x16708`、`0x167b8` 两个，保留基线 DFS、原指令身份核对及有界采样；注册行为测试先红后绿，完整宿主 87/87。该轮重新捕获目标 packet/context 的 op29 B00E、原错误报告与端点，严格结果仍为 `observed_failure`。31 个 CPU3 用户态事件独立逐个比对 32 字节原 ELF：`0x16708` 的实际 `r0=0xa606`，随后 `0x167b8` 的 `r8=r3=0xa606`，DFS 分派最终 `r0=0xb00e`。这证明实际选择了 A606→B00E 分支，但尚未定位 A606 首个产生点，不能据此改容量、簇大小或硬件。见 [实际分支证明](../_scratch/pcie-axi-repair-20261205-01/original10-a606-branch-proof.json) 和 [original10 原回执](../_scratch/pcie-axi-repair-20261205-01/final-original-10-exfat-verification.json)。仅经自己的请求 009 退出。

新的 original11 仍固定同一候选和种子新副本，仅在确认进入原 DFS `0x16cf8` 后才添加深层有界停点，以减少请求产生前的额外停顿。错误 CPU、模式或原指令不匹配均不激活；该行为先红后绿，临时观察器 8/8、完整宿主 87/87（3.095s）。下一证据仍是首个实际 A606 产生点及操作数；本轮没有修改永久生产源码、QEMU 二进制或原严格判定。

## original11：首个实际 A606 来自容量下界比较

original11 已取得 45 个 CPU3 用户态、逐个匹配 32 字节原 ELF 的事件。原容量后端 `0x3b9bc` 返回 0；上界比较 `0x3b9e8` 为 `4294705152 >= 131072`，随后 `0x3ba9c` 的真实操作数为 `r1=131072 < r0=4211712`，两处除数 `r2=1`。接着实际命中 `0x3b9f4` 的 A606 构造点（carry clear），经 `0x3d330 → 0x3d5f8 → 0x3d754 → 0x16708 → 0x167b8` 传到 DFS B00E；此前没有观察到其他候选 A606 构造点。131072 与原 64 MiB 种子的 exFAT 卷长度和文件扇区数相符。这次可以将该首个 A606 归因于实际容量下界拒绝，而不是从静态代码或错误码猜测。见 [容量 RED 独立证明](../_scratch/pcie-axi-repair-20261205-01/original11-capacity-red-proof.json) 与 [原始严格回执封存](../_scratch/pcie-axi-repair-20261205-01/final-original-11-exfat-verification.json)。匹配终态仍为 B00E，严格结果保持 `observed_failure`。

仅在该真实 RED 后，新建独立 3 GiB exFAT 种子作为容量对照，保持 512 字节扇区、4 KiB 簇、LBA0 卷及原格式化选项；没有扩大或重格式化任何旧文件。新种子 SHA256=`6e0ba148cba8c732d8b29582240b9374db50f6c2d485e28f218272374d5ec5d8`，只读 fsck 干净，主备引导区与布局核验通过，64 MiB 旧种子摘要保持。见 [3 GiB 合成夹具身份](../_scratch/pcie-axi-repair-20261205-01/fixture/s1-empty-exfat-3g-v1.json)。original12 使用该种子的独立副本和同一固定候选继续对照；夹具自身合格仍不代表原厂事务零返回。

## original12：容量对照越过 A606，仍有 A608→C202

original12 使用 3 GiB 种子的新副本，同一候选与延后激活观察器。独立复核的 90 个原指令匹配事件显示，两次容量下界比较均为 `6291456 >= 4211712`（除数 1），并进入下一容量区间比较 `6291456 <= 66945024`；先前的 `0x3b9f4` A606 构造点未再命中。随后 `0x3d330/0x3d5f8/0x3d754/0x16708` 却返回 A608，经 `0x16808 → 0x1676c` 变为 C202。这验证了前一容量拒绝的原因已被对照移除，但没有达到零返回。见 [容量对照证明](../_scratch/pcie-axi-repair-20261205-01/original12-capacity-control-proof.json) 与 [original12 严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-12-exfat3g-verification.json)。

目标 op29 匹配终态 C202、端点命中、全部自动 001–009 成功，原判定仍为 `incomplete/unclassified_guest_status`；仅经自己的请求 010 退出。新的 original13 保持同一 3 GiB exFAT 种子，仅延后增加实际 A608 构造点与字段比较点，最多每点 8 次有效样本。临时观察器 9/9、完整宿主 87/87（3.393s）；没有据静态比较更改簇或文件系统。后续必须先确认实际 A608 条件，再决定新的独立夹具对照。

## original13：A608 的实际条件是当前容量区间的格式标签不匹配

original13 的 104 个事件独立通过 CPU3 用户态和 32 字节原 ELF 核验。两次实际路径均为 `0x3ba2c(r0=1) → 0x3ba68 → 0x3baf4 → 0x3bb14 → 0x3bb1c(r3=8) → 0x3ba50 → 0x3ba54`，随后返回 A608，再转换为 C202。当前卷为 6291456 扇区，除数 1，已通过前轮容量下界；`0x3bb14` 加载上下文 `+0x4c`，原下一条指令与常数 4 比较，`0x3bb1c` 实际按不相等进入 A608 构造。见 [实际 A608 全字段摘要](../_scratch/pcie-axi-repair-20261205-01/original13-a608-summary.json) 和 [original13 严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-13-exfat3g-verification.json)。原回执仍为匹配 C202、端点命中、`incomplete/unclassified_guest_status`，没有零响应。

原 ELF 的独立静态核验进一步区分了格式标签与簇大小：`0x39c78..0x39ca8` 比较原字面量 `0x76d58 = FAT32` 加三个空格，匹配后向上下文 `+0x4c` 写入 4；exFAT 解析器 `0x3c66c..0x3c67c` 固定写入 8，簇相关计算在不同字段。见 [原字节静态映射](../_scratch/pcie-axi-repair-20261205-01/original-format-static-map.json)。结合实际字段 8 与期望 4 的失败路径，下一合理对照是**另建同为 3 GiB、512 字节扇区、4 KiB 簇的 FAT32 文件**，保持旧 exFAT 种子、副本和全部回执，不继续猜测簇大小或扩大介质。该新 FAT32 夹具尚未创建，也未宣称原厂验收通过。

本轮最后仅经 original13 自己的请求 010 退出，owner/controller/QEMU 均已消失；全部 11 个后台作业结束并收集。封存 controller log 的 30032 字节精确前缀及其他回执摘要保持，两个旧 QEMU 二进制、64 MiB 与 3 GiB 种子重新核验不变，见 [退出后核验](../_scratch/pcie-axi-repair-20261205-01/original13-post-verification.json)。本轮只有任务 note 检查点，永久生产源码与固定候选未改；联合零返回、重复成功冷启动、UI 和唯一一次最终整体现审查仍未完成。

## 同容量 FAT32 对照夹具已独立验证

续接先重新核对 original13 的 104 个 CPU3 用户态事件、每点 32 字节原 ELF、两次实际 `8 != 4 → A608` 分支，以及原 FAT32 字面量与标签写入指令；封存回执和 controller log 的 30032 字节精确前缀保持。仅在这些检查通过后，使用既有固定摘要的 dosfstools 4.2 另建 3 GiB FAT32 常规文件，保留 512 字节扇区、4 KiB 簇、LBA0 卷与无分区表布局，没有重格式化旧文件。只读 `fsck.fat -n -v`、主备引导扇区、主备 FSInfo、两份 FAT 及精确 6291456 扇区验证均通过；新种子 SHA256=`ca31154b86731251a04411755ed2ca1005dce4a6f3f1bad321d90ca87317e54b`，见 [FAT32 夹具身份](../_scratch/pcie-axi-repair-20261205-01/fixture/s1-empty-fat32-3g-v1.json)。两个原 exFAT 种子和两个旧二进制重新核验不变，没有安装工具。

original14 从新 FAT32 种子复制独立可写介质，固定候选 `6a9b8d24...`、显式 MSI 和原有 native 夹具，继续使用实际进入 DFS 后才激活的有界观察器。启动门禁的临时观察器测试 9/9（2.437s）及完整宿主测试 87/87（3.664s）通过。新的私有联合验证包装器只变更 tag 白名单，原 sysfs/nvmd/DFS、精确 packet/context、零响应与原端点断言均保留，旧 original10 的 B00E 负对照仍退出 1。后续 original14 的完整自动观测已结束：001–009 全部成功、原端点命中，目标事务仍为空且 DFS events=0，严格结果为 `incomplete/target_rpc_not_observed`。工作副本与 FAT32 种子摘要相同，未取得格式分支样本，不能据此判断 FAT32 已通过或另改介质。见 [original14 严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-14-fat3g-verification.json)。随后仅经自己的请求 010 退出，原作业 exit 2 已收集；25738 字节原日志精确前缀、其他封存摘要及工作盘摘要均保持，见 [退出后核验](../_scratch/pcie-axi-repair-20261205-01/original14-post-verification.json)。下一轮 original15 重复同一固定候选、相同种子的新副本和相同延后激活观察器，先恢复实际目标请求，不改容量、簇或格式。


## original15：首次原厂 NVMe/DFS 零返回与启动端点联合通过

original15 使用相同 FAT32 种子的新副本、同一固定候选和相同观察器，全部自动 001–009 成功。精确 packet `61226048` / context `[293,141]` 的 group `0x12000` / op `0x29` 匹配终态为 0，原启动端点同时命中，严格结果为 `completed_success/matched_zero_response_and_startup_endpoint`。独立联合验证脚本 exit 0，按序核对原 PCI sysfs、`/dev/nvmd`、driver open、geometry、lower operation 与 DFS dispatch 零返回，50 个 CPU3 用户态事件均逐个匹配 32 字节原 ELF。见 [严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-15-fat3g-verification.json) 与 [联合验收](../_scratch/pcie-axi-repair-20261205-01/strict-original-15-fat3g/joint-nvme-dfs-rpc-acceptance.json)。original14 的无目标事务失败保持，未算作成功冷启动。

实际 `0x3bb1c` 的 `r3=4` 且 Z 置位，未再命中 `0x3ba54` A608；`0x16708` 返回 A001，经原允许的状态类别分支进入几何检查，`0x16764` 实际乘积为 `0x1000`，DFS 分派 `0x1c9fc` 返回 0。此前 original13 的实际标签 8 拒绝，至此有同容量 FAT32 标签 4 通过的对照。该成功没有修改 QEMU、固件或严格断言；工作盘因客机写入变为 `8fafb07b...`，未进行全盘字节差分，不能声称仅某一字段变化。下一步为相同夹具的进一步成功冷启动、只读 UI 基线及原始 UI 流程；首轮存储联合通过不等于视觉或真机验收。

只读 UI 基线经 original15 自己的请求 010 采集：selector=`0x1001`、bookkeeping=`0x200`、modal=`0x23f`、route index=1/handler=`0x58b7d7`，`clock_valid=0000`，raw/logical keys 均为 0，swap=1；这些数值尚未用于断言某一可见页面或 HUD。随后仅经自己的请求 011 退出，原作业 exit 0 已收集；14790 字节封存日志精确前缀、其他原回执摘要、工作盘与种子身份保持，见 [原格式对照证明](../_scratch/pcie-axi-repair-20261205-01/original15-fat32-control-proof.json)、[UI 基线](../_scratch/pcie-axi-repair-20261205-01/strict-original-15-fat3g/owner-ui-baseline.json) 与 [退出后核验](../_scratch/pcie-axi-repair-20261205-01/original15-post-verification.json)。临时宿主后置脚本曾将 512 与 8 两个几何字段的期望写反，在发 owner 请求前失败；原指令与实际数据独立核对后仅在新包装器修正该断言，旧脚本/日志保留，原严格成功回执未改。

## original16：重复性尚未通过，当前栈指向 op52 初始化等待

original16 再次使用同一固定候选与 FAT32 种子的新副本，自动 001–009 全部成功、端点命中，但目标事务和 DFS 样本为空，严格结果保持 `incomplete/target_rpc_not_observed`；工作副本摘要与种子相同。见 [original16 严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-16-fat3g-verification.json)。因此本轮三次 FAT32 场景中，只有 original15 得到严格联合零响应，original14/16 均为无目标事务；成功冷启动重复性尚未验收。依赖 original16 成功的第三次冷启动脚本已准备但未执行。

自动运行结束后，分别经本 owner 的 010–012 只读请求核对原程序字节、当前包、任务与保存栈，没有推进客机。原程序 SHA256=`1fd2db11...`、加载基址 `0x130000`，八处生产路径指令均与当前客机 32 字节匹配。任务 293 的当前保存栈完整包含两个同 context `[293,141]` 的包：地址 `61225488` 的 op52 与地址 `61226048` 的 op29，状态均为 `f11e`；当前初始化标志 `0x26d1770=0`，保存栈还有 `0x574a13/0x48ebcd/0x48ec55/0x48f811/0x2b1b7f` 等代码地址。原静态代码确认 `0x48eaaa` 构造 op52，`0x48ebc8` 等待，返回后才到 op29 的 `0x48ec62` 发送边界。见 [当前栈与包记录](../_scratch/pcie-axi-repair-20261205-01/original16-current-init52-packets.json)。这些是**当前保存内容与静态映射**，不代替完整动态调用轨迹；下一轮应捕获初始化发送、返回与 op29 边界，不能直接改初始化标志、服务状态或介质。

为下一轮准备了临时 `NativeInitTap`：六个原 RTOS 点、每点最多 8 个指令匹配样本，独立包装 `StartupTrace.base_run`，保留 DFS 的 callback 注册和原有 RPC 点。实际测试先在缺失发送点注册处失败，再通过原模式/CPU/32 字节身份、字段捕获、DFS callback 替换后仍可观察及退休行为测试。新 tap 测试 1/1（0.290s）、现有 DFS 观察器套件和完整宿主 87/87（1.312s）通过。一次更广的 scratch discover 共 18 项仍有一个历史测试错误：`test_physical_kernel_spec.KernelPhysicalLogSpec.test_cpu_specific_translation_precedes_physical_log_read` 的 mock 写入 21 字节却请求 20 字节；旧测试和失败日志保留，未把该次 discover 宣称为全绿。

original16 最后仅经本 owner 请求 013 退出，25599 字节原日志精确前缀、其他封存摘要、三份种子及两个旧二进制均重新核验保持，见 [退出后核验](../_scratch/pcie-axi-repair-20261205-01/original16-post-verification.json)。本轮生产源码、永久 helper 与 QEMU 候选未修改，没有新硬件构建。UI 原始流程、成功冷启动重复性和唯一一次最终整体现审查仍待完成。

## original17：初始化实际完成，op29 仍待 RTOS 响应

全新 `original-17-init52` 使用同一候选 `6a9b8d24...` 与 FAT32 种子的新副本，自动 001–009 全部成功、原端点命中。独立核验了六个 CPU2 Thumb/SVC 样本，每处 32 字节均匹配原程序：`0x48ec1c` 时标志为 0；`0x48ebbc` 发送 packet `61225488` / context `[293,141]` 的 op52；`0x48ebc0` 的发送返回值为 0、包状态仍 F11E；`0x48ebcc` 等待返回值为 0、包状态已为 0；`0x48ec54` 初始化包装器返回 0；到 `0x48ec62` 时标志为 1，精确 op29 包尚为 F11E。此次取得的是实际动态初始化链，不能反推 original16 的未记录历史。见 [动态链证明](../_scratch/pcie-axi-repair-20261205-01/original17-init52-proof.json)。

50 个 DFS 事件也独立通过 CPU3 用户态及原 ELF 指令核验，原 NVMe 打开、几何、下层操作与 `0x1c9fc` 分派返回均为 0。但精确 packet `61226048` / context `[293,141]` 的 op29 终态仍为 null，严格结果保持 `incomplete/target_rpc_pending`，没有第二次联合成功。旧 original10 的 B00E 负对照仍被拒绝。见 [原始严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-17-init52-verification.json)。DFS 返回 0 不代替服务发送、跨核传输和 RTOS 响应复制的实际完成。

自动结束后，只经本 owner 的请求 010 读取当前包和六处返回路径指令，没有推进客机；CPU0–2 的代码均匹配原程序，当前初始化标志为 1，精确 op29 包仍为 F11E。原 DFS 工作线程的静态路径在分派返回 `0x1cf1c` 后，将状态写入发送缓冲 `+0xc8`，再于 `0x1cf50` 调用原 `send`、`0x1cf54` 检查返回；目前尚未动态观察这些点，不能认定传输模型或客机线程已有某一故障。见 [当前只读记录](../_scratch/pcie-axi-repair-20261205-01/strict-original-17-init52/owner-op29-return-current.json)。

为下一轮准备了临时 `ResponseTap`，沿用独立 `base_run` 包装，保存原指令匹配的有界只读样本；新增 Linux 工作线程点只在实际 CPU3 用户态命中原 `0x1c9fc` 后启用，另观察 RTOS 发送与等待返回，每点上限 8。测试先因缺失发送返回点注册失败，再通过 CPU/模式/原指令门禁、缓冲捕获、回调替换和退休检查（1/1，0.474s）；原观察器套件 9/9（2.932s）、完整宿主 87/87（4.108s）通过。历史 scratch discover 的 21/20 字节 fixture 错误保持，未宣称该广域套件全绿。新 `launch-original-response.py` 仅完成编译与注册顺序预检，下一未用标签为 `original-18-response`，没有创建该场景或介质。

original17 最后仅经自己的请求 011 退出，原作业以 pending 的 exit 2 收集；27290 字节原日志精确前缀、其他原回执和暂停介质摘要保持。三份不可变种子及两个旧构建另行复核不变，见 [退出后核验](../_scratch/pcie-axi-repair-20261205-01/original17-post-verification.json)。首次宿主启动因种子路径展开错误，在场景或介质创建前退出；失败日志保留，第二次仅改用完整绝对路径。生产源码、永久 helper 与候选均未修改，没有重建 QEMU。只有 original15 达成严格联合零响应，冷启动重复性、原始 UI 流程和唯一一次最终整体现审查仍未完成。

## original18：第二次严格联合成功，并取得实际服务响应链

全新 `original-18-response` 使用同一候选 `6a9b8d24...`、相同 FAT32 种子的新副本和已准备的有界响应观察器，自动 001–009 全部成功。精确 packet `61226048` / context `[293,141]` 的 group `0x12000` / op `0x29` 匹配终态为 0，原启动端点同时命中，严格结果为 `completed_success/matched_zero_response_and_startup_endpoint`。独立封存和联合验证 exit 0，50 个 CPU3 用户态 DFS 事件均逐个匹配 32 字节原 ELF，旧 original10 的 B00E 负对照仍被拒绝。见 [严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-18-response-verification.json) 和 [响应取证证明](../_scratch/pcie-axi-repair-20261205-01/original18-response-proof.json)。

此次实际响应序列为原 RTOS `0x48ec6a` 发送返回 0、包仍 F11E，接着 DFS `0x1c9fc → 0x1cf1c` 均返回 0；`0x1cf50` 以 fd12 发送 208 字节，缓冲 `+0xc8` 的状态为 0、`+0xcc` 指向目标包 `+0x10`，`0x1cf54` 实际返回 208；随后原 `0x48e850` 将匹配响应复制回目标包，`0x48ec78` 等待返回 0、包状态为 0。10 个 native-init 样本和 15 个 native-response 样本分别通过原 CPU/模式、每点最多 8 次及 32 字节原程序或 ELF 核验。后续其他 op3/op4 样本单独保留，不作为 op29 状态。该成功链不能反推 original17 未被观察的服务发送历史，也没有据此修改模型或介质。

original18 的只读 UI 基线仍为 selector=`0x1001`、modal=`0x23f`、route1/handler=`0x58b7d7`、clock_valid=`0000`、keys=0、swap=1；这是结构数据。随后仅经自己的请求 011 退出，14761 字节封存日志精确前缀、其他原回执及两份 native 轨迹均保持；工作盘 `8fafb07b...` 和三份不可变种子重新核验不变，原作业 exit 0 已收集，见 [退出后核验](../_scratch/pcie-axi-repair-20261205-01/original18-post-verification.json)。全新 original19 已从相同 FAT32 种子复制独立介质，使用同一候选和同一响应观察器继续冷启动；自动观测期间不发送 owner 诊断请求。现有严格联合成功为 original15、original18，original19 结果仍待实际快照，原始 UI 流程仍待验收。生产源码、永久 helper 与 QEMU 候选未改，未重建，唯一一次最终整体现审查仍未派发。

## original19：同配置连续冷启动通过，原 GPIO 输入已进入 UI

original19 继续使用与 original18 相同的响应启动器、固定候选、FAT32 种子的新副本及原有夹具。自动 001–009 全部成功，精确 op29 的匹配终态为 0、原启动端点命中，独立联合验证与旧 B00E 负对照均符合要求；50 个 DFS、8 个 native-init、10 个 native-response 事件通过原 CPU/模式和每处 32 字节身份核验。两轮首六个响应事件的返回值均为 `[0,0,0,12,208,0]`，候选、种子、原程序、stock DFS 与输入身份摘要相同。这是相同配置下两次连续实际成功冷启动，先前 original14/16 的无事务及 original17 的 pending 回执继续保留。见 [original19 封存](../_scratch/pcie-axi-repair-20261205-01/final-original-19-response-verification.json)、[响应证明](../_scratch/pcie-axi-repair-20261205-01/original19-response-proof.json) 和 [连续冷启动核验](../_scratch/pcie-axi-repair-20261205-01/original18-19-repeatability.json)。

在原自动结果封存后，仅经 original19 自己的 owner 请求推进 UI。请求 010 只读核对基线及原代码；请求 011 只改变现有 `s1-center-key-released` GPIO 属性，释放/按下/释放各经过原扫描器。实际观察到 raw/logical CENTER=`0x10`，原 `0x49b8c2` 分派及 `0x58b7d6` 处理器命中，selector 从 `0x1001`、modal `0x23f` 自然转到 selector `0x70db`、modal 0；释放后两个不同扫描 tick 的键状态均清零。33 个事件逐个通过原 CPU/模式与 32 字节原代码核验，见 [自然输入证明](../_scratch/pcie-axi-repair-20261205-01/original19-natural-center-proof.json)。新输出使用独立 `ui-natural-NNN` 目录，原严格结果、DFS 和两份 native 轨迹摘要保持；未执行 CLI parser、未写 UI 标志或注入内部任务事件。

请求 012 保持释放继续 128 次扫描，确认 route32 的原处理器 `0x621e03` 已安装；请求 013 再以物理 CENTER 输入，仍命中该处理器，但 selector/modal 未改变。后续 014–017 的实际生产链进一步区分两类原事件：键扫描包先产生 `0x0f03002d`、参数 0，进入当前页面处理器；标准 CENTER `0x0f000002`、键号 7 也确实产生并进入 `0x49be76`。前三层拦截谓词和全局过滤器前三项判断实际均返回 0，标准 CENTER 已到 `0x49bee8` 分派调用，但原 `0x4906d0 → 0x5d5e9a → 0x559f18` 最终返回 1，随后实际转到 `0x5f177e`，未到当前页面处理器。`0x559f22/0x559f26` 的较早核验样本读到表 `0x02918040` 的索引 1 为 `0x100`，五字表为 `[0,0x100,0,0,0]`。该内部点的 16 次额度在标准 CENTER 事件前已经耗尽，因此不能称为同一 CENTER 调用内的实际加载；本轮实际证明的是过滤器返回 1，另有较早加载与较晚只读表值相符，静态调用关系连接到五字判断函数。最后一个宿主断言因错误要求同调用内部样本而抛出 `StopIteration`，原脚本与失败保留，新的离线证明明确记录这个采样缺口，见 [过滤与分离掩码证据](../_scratch/pcie-axi-repair-20261205-01/original19-key-mask-gate-proof.json)。初始写入历史仍未知；不能将表值直接命名为某种硬件、RTC 或菜单状态，也不能清表绕过。原键事件摘要保存在 [014 生产链](../_scratch/pcie-axi-repair-20261205-01/original19-own014-producer-summary.json)、[016 全局过滤链](../_scratch/pcie-axi-repair-20261205-01/original19-own016-producer-summary.json) 及 [017 实际掩码样本](../_scratch/pcie-axi-repair-20261205-01/original19-own017-producer-summary.json)。

请求 018 仅只读保存当前掩码、键包与六处原指令，CPU0–2 的代码均匹配原程序，掩码仍相同；没有推进客机。最后仅经自己的请求 019 退出，原作业 exit 0 已收集。14438 字节封存日志精确前缀、27098 字节退出前前缀、所有严格回执、两份 native 轨迹和七份独立 UI 输出均保持；工作盘仍为 `8fafb07b...`，三份种子及两个旧构建重新核验不变，见 [退出后核验](../_scratch/pcie-axi-repair-20261205-01/original19-post-verification.json)。当前没有新渲染帧，clock_valid 仍为 `0000`，region-confirm/clock 保存和视觉验收未完成。下一步应在相同候选和种子新副本的全新启动中，以有界原指令取证捕获表 `+4` 的首个实际写入及调用来源；静态引用图或当前值不代替生产者历史。唯一一次最终整体现审查仍未派发。

本轮最后重新运行宿主完整套件 87/87（4.352s）、原观察器套件 9/9（3.165s）和 native-init/response tap 两项测试 2/2（0.853s），各套件 exit 0；随后独立校正采样边界的离线证据核验 exit 0。上述宿主脚本最后一个旧证明断言的 `StopIteration` 仍保留，不能把整条旧脚本宣称为通过。历史广域 scratch 的 21/20 字节 fixture 错误也保持，未宣称 full-scratch 全绿。生产源码、永久 helper 与固定候选未改，没有 QEMU 重建。

## original20-v2：首个掩码写入与原 CENTER 过滤链（12月6日续核）

首次 `original-20-keymask` 在命令001前遇到宿主 requests 目录创建竞态，失败目录保持。独立标签 `original-20-keymask-v2` 使用固定候选和 FAT32 种子新副本，自动001–009全部成功，精确 packet/context 的 op29 终态0与启动端点联合通过；15058字节封存日志前缀及其余严格产物摘要已再次核对。初始五字表全0，首个实际写入来自 CPU2 Thumb/SVC、原 PC `0x5ba4ec` / LR `0x4bc781` / SP `0x03a5e6d0`，把 `0x02918044` 从0写为 `0x20`；32字节原指令匹配，原 store 只单步一次，观察点随后退休。此证据没有赋予该值硬件、RTC或菜单含义，也未记录后续变为 `0x100` 的写入历史。见 [严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-20-keymask-v2-verification.json) 与 [首写证明](../_scratch/pcie-axi-repair-20261205-01/original20-keymask-v2-producer-proof.json)。

同一 owner 的自然 GPIO 探针已有478个事件，现已逐个独立核对原 CPU/模式/32字节代码。标准 CENTER 在事件16和260各出现一次；第二次的260–276链由 CPU2 执行：前三层谓词为0、全局前三项为0，随后内层索引0读0、索引1读 `0x100`，同一采样链的 SP/LR 与原 pop/tailcall/call/return 对应，内层和全局均返回1，最终到 `0x5f177e` 消费，后缀未见当前路由处理器。该结论限定为已识别的采样调用；原探针存在明确缺陷：开门后的内层点绕过16次限额，实际累计250/125次，不能称为有界采样或无观测干扰的因果实验。另一个 `physical_pressed_observed=false` 是旧阶段名比较错误，原始样本独立确认两次按下各15个 GPIO/raw/logical CENTER样本，释放末两点均清零且 tick不同。原输出不改写。见 [离线核验与限制](../_scratch/pcie-axi-repair-20261205-01/original20-keymask-v2-ui-proof.json)。

本轮 selector 从 `0x1001/modal0x23f` 自然转为 `0x70db/modal0/route32`，没有新帧，clock_valid始终0000。owner请求012的quit已accepted；没有正常completed012，后续进程核对无QEMU，不重试quit。下一诊断只针对实际未知的 `0x20→0x100` 写入来源：新 scratch观察器最多8次写入、见到目标值即退休；CENTER内层点只在第二次合格标准事件后启用，每点16次且不重置。行为测试先红后绿5/5；仅生成新启动器和owner脚本，尚未创建original21场景。未修改永久模型/helper或重建候选。

宿主完整套件本次首次为86通过/1错误：`test_s1_owner_command.OwnerCommandTests.test_waits_for_controller_verdict` 在完成文件写完前读取而触发JSONDecodeError；原helper直接见文件即解析，竞态独立于客机及本轮观察器。保留失败，不修改该永久helper；TMPDIR设在项目scratch后的单次复核87/87（2.925s）。此前广域scratch的21/20字节fixture错误也仍保留，未宣称所有历史运行全绿。

## original21：四次原写入与真正限额的 CENTER 内层证据

`original-21-mask-history` 在固定 `6a9b8d24...` 候选、同一 `ca31154b...` 种子新副本上再次取得严格联合成功：自动001–009全部成功，精确 op29 返回0且启动端点命中。最多8次的写观察器实际在第4次见到 `0x100` 后退休；四次均为 CPU2 Thumb/SVC、32字节原程序匹配，分别为 `0x5ba4ec / LR0x4bc781` 写 `0→0x20`，`0x2c6d5e / LR0x2c0975` 写 `0x20→0x20`，`0x5ba47a / LR0x55ec3d` 写 `0x20→0`，`0x64625a / LR0x49690f` 写 `0→0x100`。每次只移除自己的观察点、单步原 store 后按额度重新启用；没有写客机寄存器、表值或返回值。见 [严格封存](../_scratch/pcie-axi-repair-20261205-01/final-original-21-mask-history-verification.json) 与 [四次写入独立证明](../_scratch/pcie-axi-repair-20261205-01/original21-mask-history-proof.json)。这给出本轮实际写入来源，仍不赋予位值高层语义。

本轮 owner请求010运行修正后的自然 GPIO 探针，完成135个原 CPU/模式/32字节匹配事件。内层点只在第二次标准 CENTER 后启用，各16次后从活动集合退休；同一 CPU/SP/LR 的62–78采样链再次实际读到索引1=`0x100`，内层返回1、全局返回1并转到 `0x5f177e`，标准 CENTER 未进入当前路由处理器。selector/modal仍只从 `0x1001/0x23f` 自然转到 `0x70db/0/route32`，没有新帧，clock_valid仍0000。宿主执行测试还直接运行旧/新生成探针：旧脚本分别在提前开门及25次越过16次额度处真实失败，新脚本两项通过；未只靠文本断言证明修复。见 [有界UI与当前上下文核验](../_scratch/pcie-axi-repair-20261205-01/original21-ui-checkpoint-proof.json)。

owner请求011仅只读核对三核原代码与当前数据：表仍 `[0,0x100,0,0,0]`，`0x26d1d9c` 起始五字为 `[0,0,1,0,0]`。原静态代码显示实际写入函数随后以 `0xf0010001` 经 `0x29325c` 选择目标275；另一个静态路径 `0x64631a` 可在条件满足时于 `0x646362` 清除位 `0x100`。这只是原代码映射，尚未观察到实际发送返回、任务275接收及完成回调，不能把清除分支视为已执行。请求012只读取得275/276/293的 DRHT候选TCB及当前栈；275/276原始 `+4=0、+0x30=3` 仅按字段保存，未据此命名调度状态或推断过去执行历史。后续离线字段比较另确认：275/276的 `+0xd8` 值分别为 `0x1c69ab5/0x1c69acd`，均在当前已核对的 `03_program.bin` 地址区间之外；尚未采集这两处运行时指令或绑定其原始postboot模块，因此不能按program切片伪造身份，也不能据越出该单一文件推断未映射或客机故障。下一取证应先核对原postboot装载映射、任务字段布局，再观察实际消息生产—接收—完成链；不能手动resume线程、调用客机函数、改TCB或清表来绕过。

最后新鲜聚焦套件12/12（2.205s）、完整宿主87/87（2.140s）、独立检查点核验及Python编译均通过，旧探针两项RED原日志保持。此前宿主完成文件读取竞态和历史scratch fixture错误也继续明确保留。两个旧构建刚重新核验仍为 `7407a6aa... / f65d550e...`，固定候选与不可变FAT32种子保持；没有永久生产/helper修改或QEMU重建。当前模型直接读图仍因无图像输入能力失败，modlens仍无视觉provider；没有安装或更改设置，也未作视觉验收。唯一一次最终整体现审查仍未派发。

本轮最后仅经 original21 自己的请求013退出，accepted与三个所属进程消失均已核对，不等待quit的普通completed回执。26221字节退出前日志前缀、所有退出前JSON产物、工作盘 `8fafb07b...` 及不可变种子保持；启动、封存、UI提交和退出作业均以exit0结束并收集。见 [退出后核验](../_scratch/pcie-axi-repair-20261205-01/original21-post-verification.json)。

## postboot 与 task275/276：原始加载表和字段来源（12月6日续核）

本次先离线核对原程序，找到 `0xc7d948` 的五项16字节加载记录；原 `0x2f19bc` 按索引读取源、目的、LOAD头和长度，检查魔数后按模块头执行清零与复制。五份postboot原文件的地址/长度分别为 `0xf50000/0x480000`、`0x13d0000/0x20000`、`0x13f0000/0x7e0000`、`0x1bd0000/0x20000`、`0x1bf0000/0xe0000`，文件长度、LOAD头的复制范围和原程序scatter记录吻合，未从文件顺序猜装载基址。由此275/276的入口候选分别绑定到原 `09_postboot5.bin` 偏移 `0x79ab4/0x79acc`。原创建代码 `0x219f88–0x219fc2` 为275/276传入这两个指针，`0x21f4c8` 将用户入口写入TCB `+0xd8`，原 `0x33958c` 包装函数读取该字段并间接调用。这些是静态来源与字段用途，仍不解释原始 `+4/+0x30` 的调度含义或过去执行历史，也不补造original21未采集的运行时字节。见 [原模块绑定证明](../_scratch/pcie-axi-repair-20261205-01/original-task275-module-proof.json) 及同目录命名反汇编。

新scratch地址解析器固定核对六份原镜像摘要，按原加载表和LOAD头绑定，拒绝负偏移、跨镜像边界和不匹配运行时字节；5项测试先RED后GREEN。新的task275消息链观察器先在实际 `0x64625c` 观察写入后上下文，读取并核对运行时32字节后才加入postboot观察点，保存当前槽位/TCB，并限额观察发送返回、接收和条件完成路径；每点最多8次，错误CPU或代码也消耗额度，不重置开门。观察器4项RED→GREEN，连同地址解析器和既有观察器共16/16通过（3.811s）。仅为这条尚未观测的实际边界准备全新 `original-22-task275-chain`，同候选与不可变FAT32种子新副本；本段为启动前的准备记录，实际测试和取证结果见下一节。生产模型/helper未改、没有重建，UI/clock/region/visual仍未验收，唯一最终新鲜整体现审查未派发。

## original22：实际完成分支清除0x100，新的 raw→logical 边界

`original-22-task275-chain` 在相同固定候选和FAT32种子新副本上取得严格联合成功：自动001–009均成功，精确packet/context的op29终态0，原启动端点命中。新观察器在实际写入后的 `0x64625c` 开门并先核对运行时postboot代码；11个事件逐一匹配原CPU/Thumb SVC/32字节原指令。实际 `0x646292` 以 `0xf0010001` 调用原275发送包装器，`0x288906` 的目标参数275和消息号相符，队列发送返回及 `0x646296` 返回均为0。随后实际命中 `0x64631a`，两次 `0x646346` 谓词返回0，原 `0x646362` store前五字表为 `[0,0x100,0,0,0]`，下一实际 `0x646366` 样本已全0。完成入口消息的前四字原样为 `[0x113,0x125,0xf0010014,0x28e84c0]`。另采到一次 `0x2889a8` 返回0，其描述符前四字为 `[0x112,0x124,0xf0010001,0x3a6996c]`；尚未完整解码头字段与注册链，不能把这一次样本直接等同于已证实的task275接收。见 [独立实际链证明](../_scratch/pcie-axi-repair-20261205-01/original22-chain-proof.json) 和 [清除及后续边界核验](../_scratch/pcie-axi-repair-20261205-01/original22-checkpoint-proof.json)。

owner010只读复查中，三核postboot入口/间接调用处及发送/完成代码均匹配对应原镜像，当前表全0；275/276槽位全0仅为当前数据，不代表过去未执行。original22与original21的完成路径观测结果不同，尚未建立观测器、时序或调度的因果关系；本轮没有生产模型/helper改动、QEMU重建或客机状态强制，不能称为根因修复。

owner011复用已测试的限额物理CENTER探针，所属回执为成功，68个事件原代码身份匹配，但UI未推进。第一次按下的16个不同tick样本均为GPIO按下，其中15个raw CENTER、0个logical CENTER；第二次按下16个GPIO样本中raw/logical均0。三段释放末尾两点均清零且tick不同。selector仍 `0x1001`、modal `0x23f`、route1，clock_valid仍0000，无新帧。宿主包装脚本随后在要求所有顶层JSON摘要不变时，因活动的 `uart2-command14-fixture.json` 变化而exit1；当时未持久化该活动文件的前摘要，不能声称所有JSON不变。另一个初始离线UI证明在要求logical CENTER存在处真实失败，两份失败均保留。后续独立核验确认15117字节严格日志前缀、所有封存核心产物及实际消息链轨迹未变，并明确保留这次UI负结果，不将失败改写为通过。

owner012仅只读保存按键后当前CPU/原代码/掩码/raw/logical/UI控制和clock数据，表仍全0。下一具体工作应先离线比较original22与original21的原键包和 `0x2e1990→0x49053c→0x49be76` 边界，区分第一次raw已出现而logical未出现的实际条件；不能再把清除0x100作为未经观察的假设，也不能清表、改事件或强制过滤返回。若确需新运行，只为该新边界建立先RED后GREEN的有界观察器。

本轮最终聚焦18/18（3.720s）、完整宿主87/87（2.590s）、命名Python编译和退出后身份核验均通过；启动前另有16/16与87/87通过，历史竞态和fixture失败仍保留。最后只经本轮owner013单次退出，accepted且三个所属进程消失；16989字节退出前日志前缀、全部退出前JSON及工作盘 `8fafb07b...`、不可变种子均保持。四个managed作业已收集：启动/封存/独立链证明exit0，UI包装脚本exit1。见 [退出核验](../_scratch/pcie-axi-repair-20261205-01/original22-post-verification.json) 及 [最终验证](../_scratch/pcie-axi-repair-20261205-01/original22-final-verification.json)。没有VM或活动命令遗留，唯一最终新鲜整体现审查仍未派发。

## 仍未验收

原厂 NVMe/DFS 零响应与启动端点已在 original15、original18、original19、original20-v2、original21、original22 联合通过，original18/19提供相同配置的连续冷启动证据；原始 UI 流程仍待完成。缺少目标事务的原场景与 original17 的 pending 回执仍保持原判定。真实 PHY/APU/GPU/传感器、RTC 与 NAND 持久化及真机刷写安全均未因本轮工作而完成，最终整体现审查仍待后续验收就绪。

## raw→logical 输入边界：original22/original21 离线对比（12月6日续核）

- original22 `ui-natural-011` 与 original21 `ui-natural-022` 在首次按下的 `0x2e1990` 入口采样到相同84字节缓冲和相同寄存器（`r0/r1=0x02a6ab50`、`r2=0x10`、`r3=0x80851`；缓冲前两字均为`0x10`）。但 `0x2e1990` 入口在调用 `0x378464` 之前；原码只有该调用返回`r0==0`才复制84字节并调用`0x554640`转发，因此入口处相同缓冲不能证明本轮接收、复制或发送成功。
- 两轮首次按下前 UI 场景相同。original21 的首次按下样本在tick4350同时为raw/logical `0x10`并离开原路由；original22从tick4224采到15/16次raw `0x10`而logical始终0，selector/modal/route/clock及帧仍不变。original22 探针没有 `0x49053c` 或 `0x49be76` 事件。
- stock 静态调用图修正旧标签关系：`0x49053c` 是通过 `LR=0x4036e9` 从 `0x4036e4` 直接调用的常量事件stub；该stub再tail-branch到 `0x49be76`。后者执行predicate/interceptor检查并在允许时进入 `0x49b878` 的当前route/table dispatch。现有证据不证明 `0x2e1990` 直接调用或因果地产生 `0x49053c`；缺口是 `0x4036e4` 条件分支和 `0x2e1990` 接收/转发返回值的运行时观察。
- 不据此认定根因、不把差异归于mask `0x100`（original22后UI当前mask为全0），也不声称调度或时序因果。新增 `RawLogicalBoundaryTap` 为max8次/点、固定stock代码身份的只读observer，覆盖 `0x4036e4→0x49053c→0x49be76` 及 `0x2e1990` 接收返回/实际payload/转发返回；RED→GREEN聚焦22/22，宿主87/87。original23新鲜候选`6a9b…`及FAT32种子`ca311…`摘要和场景不存在预检已通过；该条记录时新strict尚在启动、未送自然按键owner请求；最终结果见下方接续核验。无生产模型/永久helper修改、无客机状态强制。

## original23 最终状态与 original24 接续（2026年12月6日）

接手时 original23 已经退出，先前“LIVE_READY、仅确认到第5条”的文字不是最终状态。其自动001–009均成功、原端点命中，但目标事务为空，strict 最终为 `incomplete/target_rpc_not_observed`。实际 native 轨迹只观察到 init52 的检查、发送及发送返回0，没有等待返回或 op29；DFS事件为0。这限定了本轮的观察缺口，不能据此断言guest线程故障，也没有自然按键验收资格。退出前后文件记录显示只经原owner010单次quit、未发送UI输入；本次WSL进程复核无QEMU。见 [原严格结果](../_scratch/pcie-axi-repair-20261205-01/strict-original-23-input-boundary/strict-result.json)、[原退出核验](../_scratch/pcie-axi-repair-20261205-01/original23-post-verification.json)。

本次独立核验全部已记录的退出后JSON摘要、26320字节controller日志前缀、候选 `6a9b8d24…`、不可变FAT32种子 `ca31154b…` 和original23工作盘均保持一致，见 [接手审计](../_scratch/pcie-axi-repair-20261205-01/takeover-20261206-audit.json)。原失败不改写，不重发旧quit。

为继续原raw→logical边界诊断，新建独占 `original-24-input-boundary`，沿用原launcher、全部observer和同一固定候选，以相同种子的全新独立副本启动。7份场景脚本仅替换场景编号并通过反向归一化逐字比较；启动前聚焦22/22（6.251s）、宿主87/87（2.729s）通过。自动运行期间不发送owner诊断或按键请求；仅在严格成功证明封存后，才允许同一owner的一次有界自然输入请求和单次退出。没有模型修复、永久helper改动或QEMU重建。其后实际结果如下。

original24 自动001–009通过；精确packet `61226048`、context `[293,141]` 的group `0x12000` / op `0x29` 匹配终态0，原启动端点同时命中，strict 为 `completed_success/matched_zero_response_and_startup_endpoint`。独立成功门槛核验退出0，封存18项基线产物；见 [成功封存](../_scratch/pcie-axi-repair-20261205-01/final-original-24-input-boundary-verification.json)。original23缺少init52后续样本而original24成功，是不同运行的实际结果，未建立时序因果或修复结论。

随后只经同一owner010执行一次有界自然GPIO请求，回执成功；含两次预定CENTER按下，两次各16个GPIO按下样本、15个raw CENTER及15个logical CENTER。三段释放末两点均清零且tick不同。selector/modal/route由 `0x1001/0x23f/1` 自然转为 `0x70db/0/32`，但clock_valid仍 `0000`、swap仍1、没有新帧。56个边界事件逐个核对CPU/Thumb SVC/32字节原镜像，所有点实际命中均不超过4（限额8），未发生限额耗尽。实际捕获了 `0x4036e4→0x49053c→0x49be76` 回调序列以及 `0x2e1990` 接收返回0、转发返回0和consumer返回码1。首次按下的入口缓冲前两字为0x10，实际接收payload前两字却为0；后续CPU2回调上下文又为0x10。这些跨核采样尚未绑定为同一消息的完整因果链。见 [独立输入核验](../_scratch/pcie-axi-repair-20261205-01/original24-input-boundary-proof.json)。原15269字节严格日志前缀及其余封存产物保持。

观察证据封存后，仅通过同一owner011发送一次quit，`.accepted`确认，owner/controller/QEMU均已退出；退出过程全部JSON与日志前缀保持。最终独立核验退出0：original23的45项JSON/26320字节前缀、original24的52项JSON/16921字节前缀均匹配；候选、种子、工作盘及41项继承输入/二进制摘要保持，当前无QEMU或待执行owner请求。见 [最终接续核验](../_scratch/pcie-axi-repair-20261205-01/takeover-20261206-final-verification.json)。

本轮退出沿用已验证的`.accepted`加进程消失协议；没有运行会等待不存在的`completed`退出回执的旧finish包装器，也没有改永久helper。下一工作单元转向route32之后的原始页面、RTC有效标志和下一帧触发；原UI完整流程与视觉验收仍待完成。NAND永久底座+SD插件目标未因这次诊断完成。
