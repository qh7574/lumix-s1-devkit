# S1 原生命令设备模型复用审计

最初的只读审计和后续独立回放按阶段记录。固定探索 QEMU 未实现图形块，嵌套仓提供了可复用的部分实现。本文不证明真实新帧、完整菜单或真机像素一致。

## 来源和身份

- 嵌套仓 `lumix-s1-mod`，worker记录HEAD `e1b3af6344bac2a06f4788a042502ab3b0ab14d0`。
- `qemu/mc892_osd_gpu.c` SHA256 `c228d855b2a5a4fd9b6e4084ef59e8cb36ec64bd8032735fe61d50a44ac32e08`；`registry/mc892_dmp_isa.json` SHA256 `6473f1774ec982cdd334c9eec5e26c873c7c09878f0c705e2e2aa0c52eae8b65`。主代理亲算两项吻合。
- worker直接对当前固定 `03_program.bin` 的32个instruction_windows重算，32/32一致；主代理随后独立重算全部32窗也全部匹配，未解密、下载或展开大fixture。主代理另独立反汇编215704的三次IRQ注册、29d8c4三个跳板、3d2f4e入口和3cf7da消费路径，核对程序全量SHA为 `1fd2db11a58b265755a019dd4df6f0183f6d59a61c16485408d589393cca0f06`。
- `docs/re-mc892-dmp-gpu.md` 给双路写入与寄存器编码；最新覆盖以 `docs/re-mc892-dmp-raster-primitives.md` 为准。历史QEMU成功声明的build收据、RAW与真机对照本轮未复核，不能直接继承为验收；该文亦记载全仓门禁失败及外部依赖缺失。

## 可复用接口

1. `mc892_osd_gpu.h` 定义7c168000/20f4窗口以及IRQ和RAM range/read/write回调。C第900–946行从10d4/10e4锁存两路DMA地址，从10dc/10ec取8B单位长度，验证整段RAM后读取真实guest命令，执行双流解码与光栅化。这不同于拦截OpenVG API的Cairo镜像。
2. 固定程序3d2f4e配置双路，10d0=10001、10e0=1；寄存器包为40000000|id|(byteMask<<16)后跟一个value，路径包头20000000|(token<<16)后跟binary32坐标。007c/01a6启动与0085/00a6序号关系已有部分实现。尾marker完整硬件作用、32xx及扩展标志仍未闭合。
3. IRQ注册的静态关系已闭合：256→369336、257→369394、258→36936c；三个状态分别对应80000000、04000000、40000000。C第956–981行采用相同编号。真实延迟、电平和错误完成行为未证明，本轮未观察GIC实际交付，不人工注入。
4. C第1487–1517行的回调使用address_space_read/write并检查MEMTX_OK和RAM属性；没有自动进行guest VA→PA转换。接入必须绑定当前板级真实地址空间，不能沿用其他板的内存图、旧高RAM或XOR alias假设。

## 不能直接迁入的完成语义

- C第883–897行对DMP_UNSUPPORTED仅计skipped_primitives，对DMP_FAILED仅计failed_jobs，仍更新bank与completed_jobs。completed_jobs不是成功像素作业数。
- 第900–906行缺RAM回调直接返回；第951–953行描述符、读流或预检失败只计rejected_batches。dmp_submit返回void。
- 第1100–1111行调用dmp_submit后无条件增加submission、pending和DONE_BIT，再dispatch。拒绝、失败、跳过乃至缺回调都可能交付完成。第一条lane在等待配对时就可能发IRQ，早于两路配对与RAM写回。
- 20f0/1c等其他门铃没有同样的双流光栅路径，仍可完成通知。仅移植寄存器回显、IRQ或该模型原样完成逻辑，会把缺失执行掩盖成成功，不能用于本任务。

## 像素和格式边界

C第739行从pixel[1a4]取目标地址、[1a3]取宽高；第773–778行上限4096、要求4对齐并假设stride=width*4，selector0采用模拟器紧排RGBA8888。固色按低字节至高字节解释R/G/B/A；001b0020纹理另采用首byte alpha与预乘解释。第550–551、565行对目标写入和纹理采样翻Y，这些是当前模型约定，尚非本轮真机校准结果。

头文件的1664×1200常量、历史1600×1200/6400以及1024×682裁剪区各有不同用途，不能混作当前目标尺寸。其余纹理格式、混合、AA权重、cache/alias一致性和LCD scanout仍待证；DMP命名也不证明具体GPU IP型号或官方ISA。

## 本轮采证顺序

015已自然到类型8完成等待且固定QEMU忽略双路门铃，但首个pop是类型12，未取得随后类型8描述符。先在全新实例于3d2f4e捕获真实参数和0x20B描述符，核对502734/4d390c导出的CPU地址与DMA地址关系；未知域保持opaque。保持ObjectReader每读不超过256B、总64KiB及既有执行期限，不直接将DMA数值交给CPU虚拟内存读取。

地址域成立后，按声明长度和独立预算采双流，离线记录每作业支持/skip/fail、目标与源RAM范围及初值。独立候选需要分别记录实际RAM变化、失败计数和完成交付，解决配对前完成与失败无条件完成，再讨论原生帧验收。历史08cbe800/09411800不作为本次目标；不得为过关写Guest PC、寄存器、队列、成功标志或人工完成IRQ。

## 016描述符与地址域收窄

016事件11已在真正3d2f4e入口验证当前kind8的live来源，64B描述符前四word为09b64800/4040/09be4800/ce0，其余为0，SHA256 `a52220e4e519f6572a799e7636f6b32c4c079a534c858da753c8d667f02d8c02`。原始word数4040/ce0经固件右移1得到门铃长度2020/670，两路65792/13184B、总78976B，超过ObjectReader的65536B。只取得参数，未读流或像素，不能用历史流代替。

主代理亲读固定s5-rtos.c第1344–1400行：低PA0到min(RAM,1GiB)为machine->ram；当s1_rtos_split_high_ram为真，PA80000000起为独立Linux RAM，而非低RAM别名。worker另核对s1_rtos_profile.h第14–23行证明原生s1-rtos无条件使用该profile。不能对QMP物理地址简单异或80000000。

主代理独立重算固定程序VA[d18358,d18398)的转换表，SHA256 `c3fa58c50b89d365eca35f60f7c6cab3a2d09df2fd16dd5fc300f8cd7261d58b`，四行[size,col1,col2,col3]：

```
80000000 00000000 0000dead 80000000
16100000 80000000 00000000 0000dead
59f00000 96100000 0000dead 16100000
00000000 0000dead 0000dead 0000dead
```

主代理反汇编3bc116/3bc12e与3b51a0/3bbcb2：G=026e963c，3bc12e把G+4域转换为G+8域，结果=G[8]+input−G[4]；有效检查包含末端，实际采流应收紧为半开区间。唯一setter通过STM写G+4/+8/+c；调用者把原输入经387492输出写G+4、原输入写G+8、长度写G+c。worker补充387492选择表col3→col1；由此低09b...到候选高CPU VA89b...具有静态来源，但当前CPU2页表下是否真的到PA09b...尚未验证。

后续应先在全新case同一提交停止点核对运行时映射，再使用独立、有明确范围和总预算的DMA接口采两路。不能把推导的高CPU VA直接交给原ObjectReader，也不能重新实例化reader规避总预算。QMP HMC的gva2gpa、cpu-index选择及pmemsave可能提供只读验证链，但当前固定source-before中未找到这些实现；命令支持、当前CPU选择与返回格式都须实际验证，未知即停止，不把此方案写成已具备的能力。

主代理只读扫描冻结QEMU artifact `4232f214fda596b26c5c109dfed905add0b81a4d6fa599255fffd1b90610152b` 的原始字节，发现字符串 `gva2gpa`、`pmemsave`、`human-monitor-command` 和 `cpu-index` 均存在。这只说明二进制含这些字符串，不能证明monitor命令注册、QAPI参数schema、CPU选择行为、PA读取范围或返回数据契约；不能据此解除前述接口阻塞。

随后主代理用同一固定binary启动独立空白 `s1-rtos -m 512M -S -display none -nodefaults`，没有固件、磁盘或探索case。QEMU 9.2.4干净地接受QMP并 `quit` 返回0；`query-cpus-fast`列出CPU index 0–3与各自host thread-id。`human-monitor-command`调用 `help gva2gpa` 和 `help pmemsave` 均返回对应命令帮助，且请求携带 `cpu-index:2` 被接受。由此确认monitor注册和基础QMP命令在此空机上的接口存在。

该空机没有原厂程序或其MMU页表，CPU/RSP线程对应关系在真实probe stop时也未建立；没有执行地址翻译或物理内存导出，没有验证`cpu-index`是否控制目标monitor命令、完整schema约束、RAM overlay/目标span许可或输出文件契约。故仍不能据此声称当前CPU VA→PA映射成立或授权采流；须在新的真实提交停点核实CPU对应关系和逐页翻译，并另行验证物理读取边界与byte cap。

## 空白机 pmemsave 契约反例

后续仅在同一固定QEMU、空白 `s1-rtos -m 512M -S -nodefaults` 上做独立小样本试验；未加载固件、磁盘或探索case。`info mtree` 显示低RAM映射为 `0x00000000–0x1fffffff`，`0x70000000–0x7fffffff` 有MMIO/低优先级overlay，`0x80000000–0x9fffffff` 是独立高RAM，另有 `0x1f0000000–0x1f7ffffff` 高内存区。

对PA `0x1000`、`0x1ffff000`、`0x20000000`、`0x7ffff000` 和 `0x80000000` 分别执行16字节 `pmemsave`，每条HMP回复均为空字符串，且都生成16字节文件；五个文件SHA256完全相同，内容全零。由此确认了这几种输入下的最小文件长度行为，但命令同样接受RAM外、MMIO/overlay附近的地址；精确长度和成功回复不能判定PA是否落在可读RAM，也不能证明目标RAM span的属性。必须由 `info mtree` 或等价可信区域证据先收紧每个完整PA区间，再结合当前真实停点的映射结果；此空机试验不授权读取描述符指向的stream。

逐页地址翻译的实现仍需解决CPU身份绑定。仅把RSP `T05thread:n`减一映射到QMP `cpu-index`，再看到 `query-cpus-fast`列出0–3，不足以证明两套编号在当前真实stop上对应；绑定必须使用RSP所见当前CPU的已知PC/代码字节与显式 `cpu-index` 翻译结果做一致性验证，并要求唯一匹配，否则失败关闭。描述符与G的前后快照、每4KiB翻译和小样本导出应在同一自然 `3d2f4e` 停点完成；本次没有创建017，也没有启动固件VM。

## 017–018 原厂提交停点与地址反例

017 在连接阶段超时，未记录执行事件，QEMU 返回 -9。后续仅将 QMP 初始问候与能力协商的等待延至 10 秒，之后恢复 0.5 秒。固定空机和 018 的四核共享宿主线程号，因此用 RSP 线程说明、四核显式索引的 HMP 寄存器、唯一命中 PC 和现场代码交叉核对。

018 的 `native-observation.json` 第 1369–1485 行记录事件 11，CPU2 自然停在 `0x3d2f4e`。包位于 `0x038f7b68`，kind 8。低 RAM 视图、代码首尾翻译和物理 16 字节比对通过。G 给出 `0x08cbe800 / 0x88cbe800 / 0x01700000`。首路候选 VA `0x89b64800` 翻译为 PA `0x89b64800`，落入独立的 `s1-rtos.independent-linux-ram`。报告中的 `lanes[0].pa=0x9b64800` 是被推翻的预期值，实测以 monitor 回复为准。探针返回 2，载荷读取 0 字节，QEMU 返回 0。

原厂 Thumb `0x5027b0` 调用 `0x4d390c` 导出描述符，`0x5027ba` 将生产对象指针存到包 `+0x28`。两路结构分别从对象 `+4` 与 `+0x30` 开始，路内 `+4` 为 DMA 基址、`+8` 为 CPU 写基址。`0x42d354`、`0x42e4bc` 和尾部填充代码使用写基址。导出会改变游标，应以提交时保存的 DMA 相对偏移和生产对象计算 CPU 地址，再与 G 和实际逐页翻译核对。尚无设备 DMA 取数、完成或画面证据。原有 machine、APU、PHY fixtures 和 synthetic UART2 command14 回复仍存在。

## 019 生产端地址验证

`--case explore-019 --mapping-probe` 实测事件 11 的 CPU2 提交包 `+0x28` 指向 `0x05c67460`，前后 96 字节 SHA256 均为 `dd66830aa5a5e4f0344798fc2d1f25b0d20a4c374ddfa0b8e2ae929a6e142169`。`0x4d3956..0x4d395c` 在重置游标前保存两路结束索引到路内 `+0x10`。两路 DMA 字段分别等于各自 DMA 基址，保存的结束索引与描述符的 16448 和 3296 字相符。生产对象给出的写基址 `0x89b64800` 和 `0x89be4800` 与 G 换算一致。两路 17 和 4 个页片段的首尾均为同值 PA，处于独立高 RAM。低地址对照只做首尾翻译。见本例 `native-observation.json` 第 1451–1841 行。探针退出 0，QEMU 已回收，返回 -9，未正常退出。载荷读取 0 字节，设备的地址解释仍未知。

## 020 生产端双流采集

固定探索机的 `--case explore-020 --stream-probe` 在事件 11 停止，探针和 QEMU 均返回 0。采集只在新实例显式开启。双路映射均通过后，每次 `xp` 最多读 256 字节，独立总预算 128 KiB。复核描述符、生产对象、链接、G 与寄存器后，以排他创建方式保存。`--mapping-probe` 单独运行仍不读载荷。原有 machine、APU、PHY fixtures 及 synthetic UART2 command14 回复均保留。

见 `_scratch/s1-explore/explore-020/native-observation.json` 第 3318–3393 行。两个文件共 78,976 字节，来自独立高 RAM。

| 文件 | 生产端 PA | 字节数 | SHA256 |
|---|---|---:|---|
| `producer-0.bin` | `0x89b64800` | 65,792 | `7ada47ecef73d5cc6abf6cf632b02c2e9e5b1cf81447d06ad4b260cf9cf54a88` |
| `producer-1.bin` | `0x89be4800` | 13,184 | `b1236568ccfd31a4c3e1ea831078f02c253f622f280bcab6e3ce4b96d865909b` |

Python 离线解码得到 61 对作业、2342 个寄存器包、4098 个路径包，未知字为 0。全部目标字段为 `0x08cbe800`，尺寸 1600×1200。Python 光栅器执行 14 对，跳过 24 对描边、16 对 paint mode 0 和 7 对曲线或扩展路径。采集仅确定提交时 CPU 写入的内容，尚无设备 DMA、完成、换帧或地区画面证据。

## C 配对回放边界

`tools/s1_explore/dmp_pair.h` 只用于离线独立执行，直接复用嵌套仓 GPU 模型的双流解码和光栅代码；不接板级总线或 GIC。它现在要求地址与长度四个整字均由当前批次写入，首路门铃锁定首路描述符，整字门铃顺序配对两路；只接受 pending 中的整字零 ACK，并须完成 drain 写入及 `0x1200` 整字读回后，才接受后续批次。未经证明的 board adapter 草稿已删除，不应把软件推定的 `0x09xxxxxx → 0x89xxxxxx` 关系移入设备。

在 `_scratch/s1-explore/replay-021` 使用 `gcc -O2 -Wall -Wextra -Werror -Ilumix-s1-mod/qemu tools/s1_explore/replay_pair.c -lm` 编译。`bad` 流拒绝，rejected=1、像素和 IRQ 为 0；拒绝第一次像素写的 `deny` 路径报告失败且没有计入像素或完成 IRQ；`draw` 路径运行两批，检查每批一次 IRQ 高/低、两个 ACK、DONE drain 后才允许第二批，首批 783203 像素。此回放未验证中途部分目标写入失败时的回滚；模型可以已更新 bank，也不是设备时间顺序或硬件 DMA 证据。

## 嵌套 mc892 RAM alias 不适用于固定 s1-rtos（2026-12-15）

先前把嵌套仓 `lumix-s1-mod/qemu/mc892_board.c` 的 RAM alias 关系写入了当前地址域判断；该关系只属于那份不同板模，不能外推到固定探索 QEMU。独立复核固定源码 `_scratch/s1-explore/device-build-001/source/hw/arm/s5-rtos.c`：`s1-rtos` profile 令 `s1_rtos_split_high_ram()` 为真，machine RAM 从低地址映射；高地址 `0x80000000` 起由新的 `memory_region_init_ram_nomigrate()` 建立独立 backing，并未 alias 到 low RAM。故当前固定配置中 `0x89b64800` 与 `0x09b64800` 属于不同的 `MemoryRegion`/backing；不能以 mc892 板模中曾存在的别名解释它们。

嵌套仓 `mc892_osd_gpu.c` 的 DMP HLE callbacks 直访其进程的 `address_space_memory` 并按整跨度检查 RAM；固定 `s1-rtos` 未实例化该 OSD 设备，`0x70000000` 等未知寄存器仍是存取忽略的 stub。该 HLE 路径不能证明固定探索机或真实设备的 DMA 地址域。当前流证据仍以 `explore-020` 的高 PA `0x89b64800`、`0x89be4800` 为准；低 descriptor 地址 `0x09...` 的设备解释仍未闭合，禁止添加 `0x09xxxxxx → 0x89xxxxxx` 换算或把嵌套模型直接接入固定机。

这次修正是源码静态核对，没有运行 VM、重跑 case、读取固件现场或操作实体机。硬件 bus-master 地址规则、GPU DMA 完成、IRQ 与真实 scanout 仍缺独立证据。
