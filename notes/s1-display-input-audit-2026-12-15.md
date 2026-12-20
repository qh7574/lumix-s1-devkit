# S1 原厂图形与 CENTER 输入证据复核

本轮只读取当前工作区源码与既有记录，未启动 QEMU、提交 guest 请求、重放旧 case 或修改冻结输入。首次设置、拍摄 HUD、交互刷新和新工作盘冷启动均未完成验收。

## 当前结论

原厂固件已经产生可识别的时区提示绘图调用。explore-005 的 PNG 是这些调用经 Cairo 软件后端生成的图像；原厂 `eglSwapBuffers` 仍执行，但 PNG 不是已验证的原生 framebuffer/scanout。专用 CENTER GPIO 已存在，同固定 binary 的历史案例证明它能进入原厂路由。当前独立控制器的通用键盘事件与这条路径没有接通。

explore-005 在请求 008 的观察预算保护处停止，009 未完成，因此探索控制循环尚未开始。该案例没有实际按下 CENTER，不能将接口错配或另一案例的全局过滤器拒绝称为本次 008 失败的直接原因。

## 图像来源与原厂 swap 的边界

- [launcher](../_scratch/s1-explore/explore-005/guest/launcher.py#L145) 使用固定 QEMU 与 `s1-rtos`，显式开启 CENTER released 和其他输入 idle 配置。
- [首条命令](../_scratch/s1-explore/explore-005/guest/command-001.json#L2) 构造 `S1GraphicsMirror`，再调用 `s1_graphics_run_native_swap.next_swap`。
- [镜像适配器](../_scratch/qemu_harness/s1_graphics_mirror.py#L15) 使用 OpenVG HLE 和 Cairo；[surface 注册](../_scratch/qemu_harness/s1_graphics_mirror.py#L60) 从原厂 surface 的 `+0x2c/+0x30` 读取高宽。
- [draw_calls 集合](../_scratch/qemu_harness/s1_graphics_mirror.py#L49) 包含 `vgClear`、`vgFlush`、`vgFinish` 和 `vgDraw*`，不含 `eglSwapBuffers`。[驱动器](../_scratch/qemu_harness/s1_graphics_run_native_swap.py#L25) 对集合中的调用改写返回寄存器与 PC；其余调用运行到原厂 LR 并读取实际 r0。因此绘制被软件替代，原厂对象创建、查询和 swap 仍执行。
- [prepare](../_scratch/qemu_harness/s1_graphics_mirror.py#L71) 在进入原厂 swap 前保存软件图像。[软件后端](../_scratch/upstream/s5-emulator/display/openvg_backend.py#L613) 明确记录 `software_swap` 和软件渲染 provenance。PNG 的存在本身不证明随后的原厂 swap 成功，必须结合返回记录。
- [实际 API 记录](../_scratch/s1-explore/explore-005/guest/mirrored-api-events.json#L2142) 共 273 条，最后一条是 `eglSwapBuffers`，surface=96892256、实际返回值 1。[owner 日志](../_scratch/s1-explore/explore-005/owner.log#L28) 记录该帧与 draw_count=15。
- [首帧](../_scratch/s1-explore/explore-005/guest/rendered/frame-0000.png) 完整解码为 1600×1200 PNG，可见 “Please set the time zone” 和 “Set”。SHA256 为 `3af92d84dacbdd1280910d28608a8a7493f61332242bfcb7338dbc58f5e8eead`。

这可作为原厂 UI 调用经显式 HLE 呈现的首帧证据，不能表述为已实现自然扫描输出或完整 GPU 模拟。

## explore-005 实际执行到了哪里

[owner 日志](../_scratch/s1-explore/explore-005/owner.log#L29) 记录 GPIO=16，LCD 同步 `196→2、232→3、232→4`，随后到达原厂 sampler `0x2e35e4`，raw=0、scan tick=157。对应命令没有将 CENTER 切为按下；停在 sampler 入口也不是完成了一次原厂扫描。

[请求 007](../_scratch/s1-explore/explore-005/guest/command-007.json#L2) 显式发送研究模型的 frame IRQ 192/193，再等待原厂处理点。[逐次记录](../_scratch/s1-explore/explore-005/guest/post-barrier-paced-original-frames.json) 共 91 次，最后是 iteration=90、poll=91、pending=0、ack=`ff`。[日志末端](../_scratch/s1-explore/explore-005/owner.log#L113) 随后记录 `COMMAND_DONE 7`。这些是显式 host IRQ 辅助下的原厂处理进展，不是 91 张新图或自动硬件时序证明。

[IRQ 收据](../_scratch/s1-explore/explore-005/guest/post-barrier-frame-test-inputs.json#L1) 明确声明 `automatic_timing=false`、`hardware_clock_verified=false`。因此不能把本轮仍未完成的目标简化为“帧等待永远没有完成”。

[请求 008](../_scratch/s1-explore/explore-005/guest/command-008.json#L2) 中的 `run_until(..., 10)` 触发[固定 5 秒剩余单步预算保护](../_scratch/s1-explore/explore-005/owner.log#L140)，完成回执为 false；001–007 回执为 true，009 完成回执不存在。失败请求保持原样，不重放、不改长 timeout 后重交。

## S1 专用 CENTER 输入与当前控制器错配

固定 binary SHA256 为 `4232f214fda596b26c5c109dfed905add0b81a4d6fa599255fffd1b90610152b`，本轮重新计算匹配。[构建收据](../_scratch/boot-baseline-20261206-cpu-vfp-v4/candidate-build-001/build-receipt.json#L86) 绑定对应源快照；[S1 类](../_scratch/boot-baseline-20261206-cpu-vfp-v4/source-before/hw/arm/s1-rtos.c#L22) 继承 S5 类，不能由旧类名推断专用属性不存在。

[CENTER setter 和 MMIO 读取](../_scratch/boot-baseline-20261206-cpu-vfp-v4/source-before/hw/arm/s5-rtos.c#L1214) 的语义如下：

| 操作 | GPIO `0x7f082814` bit4 | 影响 |
| --- | --- | --- |
| `s1-center-key-released=true` | 1，即 16 | 释放电平 |
| `s1-center-key-released=false` | 0 | 按下电平 |

setter 只保存电平，不生成 IRQ、不调用页面、不自动按压或释放。[其他输入 idle](../_scratch/boot-baseline-20261206-cpu-vfp-v4/source-before/hw/arm/s5-rtos.c#L1185) 与 CENTER 独立，不能把 idle off 当作 CENTER 按下。

[当前控制器](../tools/s1_explore/explore_control.py#L121) 将 Enter 映射为 qcode `ret`，并在[执行分支](../tools/s1_explore/explore_control.py#L152) 调用 QMP `input-send-event`。它没有切换上述 CENTER 属性。USB 模型、QMP schema 或成功空返回都不能证明 S1 原厂 GPIO 输入已被消费。

[runner](../tools/s1_explore/run_explore.py#L90) 要求成功完成 009 才进入探索循环。因此本轮静态接口错配已证实，而运行中的 key 发送失败尚未发生。

## 已有物理输入消费证据及其限制

[历史有界 CENTER 实现](../_scratch/boot-baseline-20261206-v1/g3_setup_runtime.py#L14) 使用 QOM 电平，要求新鲜释放扫描和非零原厂 route handler；等待原厂 router 参数 `(0x0f000002, 7)`，最多 16 个原厂扫描 tick，并在 finally 释放。[signal/sampler 路径](../_scratch/boot-baseline-20261206-v1/g3_setup_runtime.py#L135) 包括 sampler `0x2e35e4`、扫描完成点 `0x2e1b1a` 和 router `0x49be76`。

[释放约束](../_scratch/qemu_harness/s1_checkpoint_contract.py#L30) 要求连续两次不同 tick 的完成扫描，均满足 GPIO bit4=1、raw/logical bit `0x10` 清零。[路由约束](../_scratch/qemu_harness/s1_checkpoint_contract.py#L48) 要求原厂已安装非零 handler。以上是必要条件，不能保证页面接受。

同固定 binary 的[历史独立审计](../_scratch/boot-baseline-20261207-g3-center-v2/case-001/independent-audit-summary.json#L6) 记录两次真实 QOM 按压与释放：tick 4263→4268、4600→4604。第二次原厂 router→dispatcher→filter 同调用链有 14 个 qualified events，末端 `0x49b8ae/r0=1`。本轮重新读取[原始寄存器记录](../_scratch/boot-baseline-20261207-g3-center-v2/case-001/g3-region-stage.json#L3210) 并断言这 14 点及末端值一致。结论是全局 filter 拒绝，`page_accepted=false`，不是首次设置完成。

[覆盖范围说明](../_scratch/boot-baseline-20261207-g3-center-v2/case-001/supplemental-mask-task275-audit.json#L68) 明确指出：该次 key 调用没有捕获 filter 内层数组读取。较早 mask=`0x100` 是相关候选，不能据此断言全部因果链，更不能直接迁移为 explore-005 的已验证根因。

[CLI 调试输入](../_scratch/qemu_harness/s1_cli_key.py#L78) 会构造临时栈并改写寄存器到 CLI 入口。即使使用原厂 parser，也不构成 GPIO 消费证据，不用于填补当前物理输入缺口。

## 后续工作的证据要求

1. 将探索输入能力定义与固定 binary 的专用 S1 GPIO 对齐，同时保留输入操作失败后的未知状态处理；通用键盘收据不足以通过门槛。
2. 单独解决 008 的观察预算和启动协议边界，保留旧失败案例，不修改冻结请求，不用重放取得表面成功。
3. 新 case 交互前检查唯一 VM、锁、固定输入和新鲜目录；保持其他键 idle。以两次完成扫描证明释放，以原厂 route handler 证明就绪。
4. 在同一次 CENTER release→press→release 中绑定 GPIO/raw/held、原厂 router/filter/page handler 和后续 swap/可见帧。若 filter 拒绝，捕获同次 mask 读取及原厂 writer/完成消息；不清 mask、不硬写队列、不借 CLI 绕过。
5. 地区/日期保存、HUD、可见交互返回及新工作盘冷启动仍需各自验收，当前首帧和归档审计不替代这些结果。

## 本轮验证

本轮纯读取断言脚本退出 0，核验固定 QEMU 与 PNG 哈希、完整 PNG 解码、273 个 API 事件、91 次轮询最终 pending=0、001–007 成功/008 失败/009 无完成回执，以及历史 14 点 qualified 链末端 PC/r0。未运行 guest 或正式验收，也未刷新历史 case 摘要。
