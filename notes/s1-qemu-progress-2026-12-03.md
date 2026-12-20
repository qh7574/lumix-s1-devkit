# S1 QEMU 安全点进度报告

日期为 2026-12-03。原厂程序已通过软件图形驱动呈现时区设置提示，尚未进入相机主界面。本次安全点的构建和定向测试已经结束，调试 VM 已正常退出，启动锁已释放；报告提交后继续工作。

## 已通过的节点

| 节点 | 当前证据 |
| --- | --- |
| 原厂图形首帧 | 原厂 VG 调用完成首个 swap，1600×1200 PNG 显示 “Please set the time zone” 和 Set 按钮 |
| Linux 与 RTOS 内存隔离 | 修复 S5 别名覆盖问题，原厂 rootfs 写入高地址后，低地址 0x00400000..0x005b8000 的 1,802,240 字节仍精确匹配原程序 |
| Linux 启动推进 | CPU3 进入 0xc00ad96c 等 Linux 内核地址，完整 rootfs 4 MiB 比对此节点仍未通过 |
| LCD 配置完成 | 三次有限测试中断经原 ISR 将 LCD 状态 1→2→3→4，随后命中原厂配置完成回调 0x578ed8，原代码清除 pending |
| CENTER 输入模型 | 已增加显式 QOM 属性 s1-center-key-released，真实 ARM 读取验证按下、释放、字节通道及邻接地址；尚待完整启动集成 |

首帧路径为 [`frame-0000.png`](../_scratch/qemu-rtos/nand/live-phy-apu-gui-20261203-06/rendered/frame-0000.png)。软件图形驱动读取原厂实际调用参数，未另行绘制菜单内容。

## 当前阻点

配置完成回调已经将 0x026d17c4 清为 0，但原厂输入任务没有再次执行状态机循环。primary stage 与 secondary stage 仍为 2，primary step 为 0x3b0，secondary step 为 0x821。时区确认键尚未实际消费。

静态追踪表明 S1 物理输入节拍来自 timer0 / IRQ36，ISR 0x29cf1e 每十次通过原队列19唤醒 task24，再由原采样流程投递 UI 队列0x112。S1 CENTER 的 0x7f082814 bit4 是低电平有效；运行时映射表已核对 raw0x1000→logical0x10。下一步将读取节拍计数与使能字段，验证 CENTER 电平变化是否沿这条原厂链唤醒输入任务。

## 验证结果与范围

- Cairo 实际像素测试 9/9 通过。
- 独立 RAM 的两个配置共 6 项真实 ARM 存储验证通过，增加按键模型后的复验也通过。
- CENTER 模型 16 项真实 ARM 读取验证通过；修改前因属性不存在失败，修改后通过。
- 上一次完整检查为 5/6 suites，回归为 3/4。IRQ 场景未在期限内到达 0x2733c8，后续中断计数验证没有执行；此失败仍需定位。
- 最新按键改动完成了定向测试，尚未重新跑全套，也尚未通过原厂完整启动集成验证。

APU 仍使用引导握手 fixture，未执行 DSP 指令。PHY fixture、ADC11=768、SPI mask=65 是显式启动配置；绘图为 Cairo 软件替代，尚无 GPU 指令执行、guest 双缓冲同步或真实 scanout。LCD 三次脉冲属于有界测试输入，尚无自动物理显示时钟。

## 本地提交与恢复材料

本轮已有节点提交 7152f1a、96677dd、1c30368、23c9640。当前报告与 CENTER 输入改动一并形成下一检查点提交，不执行 push。

详细现场索引在 [`s1-qemu-gui-checkpoint-2026-12-03.md`](s1-qemu-gui-checkpoint-2026-12-03.md)，另一轮 NAND 工作在 [`s1-qemu-fidelity-2026-12-03.md`](s1-qemu-fidelity-2026-12-03.md)。静态分析工具为 `_scratch/s1_input_evidence.py` 和 `_scratch/s1_transition_wait_evidence.py`。最新 QEMU SHA256 为 `78738774d64b8015b2607db12c71bf889a1688ebbd22111abf6ade61d7d84b12`；原 NAND SHA256 仍为 `2eef3db9f84ed9a6736820250b8002fea44f5af216f64b2c221de0797665e905`。

下一轮继续启用 S1_SPLIT_HIGH_RAM=1，加入机器参数 s1-center-key-released=on，从干净启动复验输入链。依赖原固件、WSL 构建与未纳入 Git 的 upstream 图形参考文件，当前仓库尚不支持全新 checkout 独立复现。
