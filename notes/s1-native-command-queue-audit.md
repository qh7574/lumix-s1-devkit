# S1 原生命令队列与图形完成路径审计

本记录关联 explore-013/014/015 的原厂显示探索；015已实际到达类型8的硬件完成等待，尚无原生像素、GPU完成或swap证据。静态函数关系不能替代运行停点证据。

## 固定输入与可复核来源

- 程序：`_scratch/s1_plain/03_program.bin`，14,811,136字节，SHA256 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`，VA base `0x130000`；下文文件偏移均为VA减base。
- QEMU：`_scratch/boot-baseline-20261206-cpu-vfp-v4/candidate-build-001/artifacts/qemu-system-arm`，SHA256 `4232f214fda596b26c5c109dfed905add0b81a4d6fa599255fffd1b90610152b`。
- 同目录 `build-receipt.json` 第86–96行记录11,012份源文件核对和唯一变更 `target/arm/tcg/translate-vfp.c`；第34–38行记录来源归档。并未重新构建。
- 板级源：`_scratch/boot-baseline-20261206-cpu-vfp-v4/source-before/hw/arm/s5-rtos.c`，审计SHA256 `119fa14f0a0869c3747458db5a4c24685767a0d068525b90a5293c35e4b8b5c0`。同目录 `s1-rtos.c` 第22–25行表明继承该机器。

## 软件队列

初始化 `[0x3cf44c,0x3cf4aa)` 分配0xa68字节。literal `0x3cf840` 指向control `0x026ebd8c`；literal `0x3cf844` 指向六指针view `0x02c85510`。**view+4是指针，不能直接当head值。**

| view索引 | 指向位置 | 已证用途 |
|---|---|---|
| 0 | allocation+0 | 初始化为0，用途未定 |
| 1 | allocation+4 | head索引 |
| 2 | allocation+8 | tail索引 |
| 3 | allocation+0xc | 最近释放槽提示 |
| 4 | allocation+0x10 | 排队节点数 |
| 5 | allocation+0x14 | 20个0x84字节节点起点 |

head/tail/hint初始为−1，count初始为0。节点+0为占用byte，+4 next，+8 prev，+0xc起0x74字节命令，+0x80为完成对象指针。control+0为互斥用途同步handle槽，+4同步完成handle槽，+8 allocation，+0xc backend状态。

生产者 `[0x3cf4c2,0x3cf67c)` 要求count+N<20且N!=0，不满足返回1。wrapper `[0x4cfdcc,0x4cfdf4)` 对返回1做delay(1)后重试；因此重试也可能由N=0触发，不能无条件称队满。`0x3cf642..0x3cf65c` 仅在当前head节点command+8为0时，经 `0x3cf3ec` signal `0x026e9f1c`，不是每次enqueue必唤醒。

worker `[0x3cf3f8,0x3cf416)`：wait(0x026e9f1c) → peek `0x3cf804` → `0x3cf7da` → pop `0x3cf67c` → dispatch `0x3cf71c`。注册指针literal `0x21948c=0x3cf3f9`；任务名称未证明。pop在实际dispatch前减count并把0x78字节拷到consumer栈，因此count=0不证明渲染完成。

命令flags bit1可跳过硬件分发并走callback。同步producer等待与硬件完成等待不同：批次最后命令flags bit0置位时，producer等待control+4；dispatcher返回后，`0x3cf7f2..0x3cf7fc` 检查bit0与栈sp+0x74的对象指针，再signal。

## 图形硬件与完成路径

- 初始化 `[0x3693ba,0x3693c4)` 把literal `0x7c168000` 写入 `*(0x026e9f20)`，bytes `15491648086000207047`。literal区 `[0x369410,0x36941c)` 为 `209f6e02d43ec7000080167c`，三个word分别是026e9f20、c73ed4、7c168000。
- dispatch `[0x3cf71c,0x3cf7da)` 经 `0x3d2f4e/0x3d2fee/0x3d30c0/0x3d302c` 进入寄存器配置。`0x3693ca → 0x369304` 从026e9f20取base，按mask读改写 `[base,r0]`；最终STR在 `0x369332`。范围 `[0x369326,0x369336)` bytes `3a4a1268145819409c432143115010bd`。寄存器read `[0x369406,0x36940e)` bytes `0249096808587047`。
- `0x3cf7b6` 调用 `0x3d3194`，其中 `0x3d319c` 调用 `0x3693cc`；后者通过 `0x4cbc64` 等待 `*(0xc73ed4)` 同步对象，最终timeout参数为−1。返回后读取 `0x026e9f24`：80000000→1、04000000→2、40000000→3、否则0。部分类型还poll base+0x58 bit26。
- 状态处理入口 `0x369336/0x36936c/0x369394` 共同读取base+0x34，存到026e9f24，经 `0x3c9010` signal完成对象。跳板 `0x29d8c4/0x29d8c8/0x29d8cc` 分别跳369336/369394/36936c。后续独立静态核对已确认注册编号：`[0x215704,0x215740)` 依次以r0=0x100/0x101/0x102调用4cb444，literal `[0x215a64,0x215a70)` 为Thumb指针29d8c5/29d8c9/29d8cd。因此注册关系为256→369336、257→369394、258→36936c。尚未观察本轮GIC实际交付，不注入IRQ。

## 固定QEMU能力边界

板级源第1390–1394行给0x70000000..0x7fffffff装通用unknown-MMIO fallback，优先级−100。第1225–1296行默认读零，特殊分支没有0x7c168000；第1299–1309行写操作除serial特例外只记账。第1443–1446行module-controls仅覆盖0x7c160000长度0x1000，不覆盖图形块。后续具体设备映射未找到该块。display-test为宿主诊断功能，不具备图形命令执行与真实像素生成。

这些来源支持结论：固定QEMU缺失此VG硬件路径的寄存器、命令执行和完成状态模型。要使原guest自然执行此硬件路径，需要有证据支撑的设备模型；只补signal/IRQ或返回成功不能替代真实渲染。此结论不等于已经证明014阻塞在该等待上。

## 动态证据与后续边界

013正常取得S/B/W/D，观察到makeCurrent、命令派发、drawPath和clear，按八次阶段上限正常结束。014对普通入口去重后，仍在clear之后等待下一阶段20秒超时；真实停止包T02thread:04，CPU0–2都在21eb2a（21eb28为WFI），CPU3为3a0；不能凭空闲核快照重构等待线程。

014 的 `vm/qemu-trace.log` 第4339–4351行直接记录CPU2对该块的初始化访问；第4828–4843行记录后续配置写入：`0x7c1690d4=0x09b64800`、`0x7c1690dc=0x2020`、`0x7c1690d0=0x10001`、`0x7c1690e4=0x09be4800`、`0x7c1690ec=0x670`、`0x7c1690e0=1`，均标记ignored，配对读值为0。这是实际访问缺失模型的动态证据，但还不能仅据日志证明等待线程的PC。

015已按上述范围运行。可选consumer工具提交 `06fa140`，主代理普通与-O各32项测试通过，八项固定输入哈希匹配。总期限300秒、执行上限128，每阶段20秒，独立consumer最多8事件；短读和未知布局终止。

015的 `native-observation.json` 第1378–1557行：事件6取得真实S=5c67560；事件7在CPU2、3cf7ec保存sp=38f7b68处0x78B原始命令，SHA256 `28ac91389b48d434e3872965908d547381833f82a947d291f4fd544c121bf9ae`；第2个word是12。事件9到达3cf7f2。事件11在CPU2到达3d319c，r4=8，RAM026e9f20的8B为 `0080167c00000000`（base=7c168000、status=0）。首次pop停点随后已撤除，不能把最初的类型12命令当作后续类型8的提交描述符。

同次queue view六指针为5ccc480起每次+4，关系验证通过；硬件等待时header五word为 `(05c56a28,0,0,0,0)`，control四word为 `(0x115,0x11a,0x05ccc480,2)`。count=0仅证明队列头记录没有排队节点，不能证明正在执行的命令完成。

015的 `vm/qemu-trace.log` 第4085–4096行记录CPU2配置双路：`7c1690d4=09b64800`、`90dc=2020`、`90d0=10001`、`90e4=09be4800`、`90ec=670`、`90e0=1`；写均ignored，配对读均为0。事件13等待下一consumer停点20秒超时，真实包T02thread:04；未观察三个状态处理入口或swap。一次只读failure_snapshot后停止执行，自有QEMU退出0，终端返回prompt，主代理进程核对为空。015封存，不续跑或重用。

下一独立case应先取真实3d2f4e提交参数及描述符，核对CPU VA与DMA地址关系，之后才能按声明长度采流。不得将当前MMIO数值或历史D字段直接当RSP CPU虚拟地址；保持不读MMIO、不修改PC、返回值、队列或完成标志。仓库已有可复用的部分设备实现，其范围和完成夹具风险另见 [GPU模型复用审计](s1-native-gpu-model-reuse-audit.md)。
