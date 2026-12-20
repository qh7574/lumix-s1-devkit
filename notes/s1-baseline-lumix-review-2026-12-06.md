# S1 基线报告与 lumix-s1-mod 独立核验（2026-12-06）

## 核验范围及结论

本项目核验起点 `main@2530a268406b8fea774f3c7452b0aadfd345daee`；嵌套仓库 `lumix-s1-mod` 起点 `e1b3af6`（完整身份见审计 JSON），其 Git 工作区干净。本轮只读核验、宿主测试及新增本报告，没有启动 VM、连接 owner、改写 guest、重建 QEMU、迁移模型或 push。用户指定由其他 agent 执行，我负责审核。

**报告中的关键字节观察及“尚未修复”的结论成立。新仓库有明确参考价值，但不具备可直接替换的完整启动基线。当前仍不能验收第三方固件正确启动。** 可以开展有限启动烟雾测试，失败必须与同配置原厂对照，不能直接归责第三方固件。

## 当前工作区与报告核验

- `2530a26` 仅提交结果记录新增 9 行，未提交 QEMU 实现修改。
- 独立重算封存报告列出的 12 份原始文件，摘要全部一致；新 manifest 的 116 个 `expected_inputs` 文件全部匹配。执行器记载的 119 项预检另含其他检查，不把两种计数混为一项。
- 重新调用原存储核验器的只读 `explain()`，结果为 `INCONCLUSIVE` / `target_rpc_pending`，见 [fresh-storage-verification.json](../_scratch/independent-review-20261206-lumix-v1/fresh-storage-verification.json)。没有执行其会写旧报告的 CLI。
- 重新调用独立 prefix 原字节审计，errors 为空；4 个实际 GOT 路由均对应原 libc `410bd5c0`。prefix 为 7 个合格、9 个拒绝；两个实际点各耗满 8 次，无重置。
- 从原始 NWA 捕获重新比较 488 字节：init52 前后完全相同；op29 orders9→10 只有 offsets0…7 不同，源首16为 `00200100010000000300000068d20800`，返回目的首16为 `726967696e616c2d0300000068d20800`。其余 480 字节一致，支持报告对新损坏形态的描述。
- 原 startup ledger 明确 op29 pending，endpoint 命中不足以通过；init52 的 native wait0 不代替 op29 终态。目标 op29 缺少 first16 写后样本，不能判定实际 writer。
- 尝试索引为 13 个关闭诊断，存储门 PASS5 / INCONCLUSIVE8；v4 的实时 PASS 是另外的历史口径。完整 baseline PASS0，正式十轮未开始；G3 时钟/HUD、G4–G7 尚未验收。
- 重新运行宿主 discover：125/125、退出0；prefix probe/adapter/raw audit：16/16、退出0。日志和摘要见 [独立审计目录](../_scratch/independent-review-20261206-lumix-v1/)。这不表示 QEMU 冷启动已修复，也不验证测试未覆盖的 CPU 语义。
- 原保护清单 37 个文件字节全部匹配，原暂存差异摘要匹配；当前 Windows git status 仍有继承的未提交/未跟踪改动。本轮未触碰这些内容。
- 当前 WSL 未发现相关 QEMU、strict、baseline runner/owner 进程。封存记录声明 snapshot010、唯一 quit011 accepted、所属三个 PID 消失。本轮只能核对记录及当前进程，不能重新观察历史关闭瞬间，也不能从进程列表证明其他聊天的自动目标状态。

原始审计与重算结果：[evidence.json](../_scratch/independent-review-20261206-lumix-v1/evidence.json)、[tests.json](../_scratch/independent-review-20261206-lumix-v1/tests.json)、[保护核验](../_scratch/independent-review-20261206-lumix-v1/protected-state-verification.json)。

## 新发现：优先审计 CPU/VFP 语义

当前 `patch_qemu.py` 给 `vfp_access_check()` 插入无条件 `return true`，并有复位时预开 FPU、去除 NSACR 门控的修改。**冻结候选二进制本身也已静态确认该函数直接返回1**：`0x72da54 mov $0x1,%eax; 0x72da59 ret`，见 [候选反汇编](../_scratch/independent-review-20261206-lumix-v1/candidate-vfp-access-check.asm)。该检查绕过并非只存在于未生效模板中。

原 libc 的当前 memcpy 使用 `vldr/vstr d0/d1`。Linux 可用禁用 FPU 后的首次访问异常完成惰性上下文切换；若模型绕过检查，则存在未恢复另一任务浮点状态的风险。当前 op29 首个 load 前样本之后，记录确实出现 CPU3 上不同 SP/LR/源目的指针的同地址 memcpy 样本。但未记录目标写后 D0/D1、任务切换与 VFP 保存恢复链，**尚不能宣布这是根因**，更不能直接把旧 ZERO16 全归于它。

坏值 `riginal-` 恰为本轮 NVMe serial `s1-original-axi-24` 从 offset4 起的8字节。它是内容来源候选，不是唯一来源证明；既可能关联内存覆盖，也可能关联寄存器残留，**不能仅凭字符串认定 NVMe DMA 写坏**。

旧探针把 d0/d1/FPSCR/FPEXC 硬编码为26/27/74/76，raw审计仅检查编号一致和长度，未独立证明名称映射。现存 QEMU 源树的 arm-core + arm-neon + vfp-sysregs XML 静态布局与这些编号相容；下次仍应读取实际目标 qXfer XML 后按名称解析。可借鉴新仓库 `observe_mc892_boot.py::register_map()`，不要拿另一构建的 XML 替代当前进程证据。

## lumix-s1-mod 的真实状态

该仓 `registry/mc892_v24.json` 的 program SHA 与本项目相同：`1fd2db11…cca0f06`。它针对同一 MC892 / V2.40 原厂样本，地址、驱动及微码研究可复用，不只是另一型号的泛化资料。

它的权威新状态在 [HANDOVER.md](../lumix-s1-mod/HANDOVER.md) 开头：A1 `blocked-on-external`，4组零外部注入/零诊断写冷启动 A1 达标 **0/4**，APU ready 非零发布、ARM锁存及正常 UI 主循环未验收，停点涉及 `2F46` / 候选 `2FD3` 的未定 ISA 语义。旧文档 S1–S4 指资源装载、CPU3交接、两份 rootfs 挂载、ICC/ICSM，不含本项目的 init52/op29 联合存储门、时钟/HUD或正式10轮。不要把同名 S1 阶段当本项目完整目标。

本次 clone 没有 `build/`；重要冷启动日志、RAW/PNG、门禁收据位于原作者 `/home/ran/.../build/e2e-logs/`，未随检出提供。因此本轮确认的是源码、测试和文档口径，未独立验收它声称的922项门禁、历史帧或冷启动次数。真机 LUT 成功是另一专题，不能据此认为其 QEMU 已正确完整启动。

## 可加速内容与迁移优先级

| 优先级 | 可借鉴内容 | 对本项目的帮助 | 使用边界 |
|---|---|---|---|
| P0 | `observe_mc892_boot.py` 的 XML寄存器解析、CPU/模式/原字节校验；构建脚本不改 target/arm 的对照 | 改进当前 VFP 上下文取证，减少 CPU补丁造成的混淆 | 先绑定当前进程 XML 和冻结二进制，不直接换板模 |
| P1 | `mc892_vin.c/.h`、`test_vin_field.py` | 由原厂写3448/7020启表，以虚拟时钟产生192/193，减少宿主手工送场，利于重复冷启动 | 30/60Hz、积压合并、B008读清服务状态属模型假设，非真机精确时序；待存储缺口解决后单独版本验证 |
| P2 | `mc892_osd_gpu.c/.h`、原厂双路命令fixture、DMP研究 | 设备模型直接消费guest命令并写显存，有望减少现有 Cairo 软件镜像及宿主观察器工作 | 只实现部分光栅化/纹理语义，有skip计数；不能把非零像素当主界面通过。先用同命令流离线差分，再接显示链 |
| P3 | `mc892_bis.c`、PL022从机时钟patch、`mc892_apu0.c`、原始ISA/启动研究 | 长期减少BIS/APU固定回复，提升模型保真 | APU关键语义仍未裁决，不应让当前基线停下来等待全ISA完成；不迁入未验证候选 |
| 后置 | USB、JPEG、SD、Wi-Fi、插件SDK及真机LUT研究 | 将来测试自定义功能和外设行为 | 不是当前op29坏头及首个完整HUD基线的直接解法 |

不建议整仓合并或替换 QEMU：本项目冻结 QEMU9.2.4 / `s1-rtos` / 512M / 已实现PCIe+NVMe+MSI及严格DFS链；新板模要求 QEMU8.2.2 / `mc892` / 384M，独立Linux低64M与高128M、其余RTOS窗口不同，PCIe处主要为寄存器bank而非本项目已验收的完整NVMe链。替换会改变CPU、RAM、设备、NAND、时序和判据多个变量，并丢失现有存储成果的可比性。两个仓使用的132MiB NAND容器摘要也不同，不能互换后沿用旧摘要结论。

其构建脚本仍固定原作者 venv 路径，不能直接在本机照抄运行。当前TCG审计插件只覆盖loader早期，进入`program+4`后停止该核采集，且过滤当前高VA；不会原样捕获Linux用户态`410bd688`或目标PA写入。插件思路可参考，需要另做有界适配并确认当前构建支持；CPU访存插件也不会自动覆盖设备DMA写入。

## 给执行 agent 的下一步建议

1. 保持所有旧case、二进制、manifest、计数和失败证据不变。先核对本报告原字节差分与候选 `vfp_access_check` 反汇编，不盲跑UI。
2. 在新诊断版本中，用目标XML确认FPEXC/D寄存器名称与实际编号；保留任务身份/实际CPU/SP/LR。以首16 load/store区间为界采 D0/D1、源/目的PA与前缀，目标和非目标调用分开标记但仍消耗固定预算。若用有界指令单步或限定写追踪，先证明新控制器不会吞掉stop或执行错误线程；没有目标写后样本就不声称写入者已确定。
3. 优先区分“原目标store写出了错误D0”与“store正确、随后被覆盖”，并观察目标load/store间是否发生Linux调度、惰性VFP异常和保存恢复。当前证据不足以选择其一。序列号匹配仅用作追踪线索，不先改serial制造另一配置。
4. 若指向CPU补丁，先做针对Linux浮点上下文切换的最小回归，再在独立新候选中恢复正确检查或缩小早期兼容范围，保留原厂代码与旧候选。不要直接关掉全部补丁或写头部/改GOT/强制返回求绿。新构建必须封存完整CPU相关源码、配置和二进制身份。
5. 存储联合门通过且机制解释成立后，按原路线继续G3、G4、阴性控制和正式10轮。VIN/DMP分别迁入、分别对照和提交，不把多个模型同轮替换。原计划十轮计数只对最终冻结配置生效。

本轮核验可以接受“故障仍未解决，完整基线未通过”的报告；不接受据此宣布正确启动或故障已归因。新仓库能减少外设研究和模型编写成本，不能直接消除当前不确定性，无法据静态比较承诺完成日期。
