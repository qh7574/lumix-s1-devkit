# GPU051 原采样行边存储候选审阅

2026-12-18。状态：候选审阅记录；GPU051 已按唯一授权完成一次 VM 运行并封存 explore-139。GPU050 / explore-138 的1024事件例外仅限该轮，不能据此启动139。

## 138 根因与离线证据

138 的首拒绝为 pair140/job4/path_edges，原8192条存储达到上限；当时对象读取预算尚余4,164,912 bytes、全局事件尚余474，不是事件、时间或对象预算耗尽。完整11300-byte路径和412个effective-bank寄存器均已保存，旧case不重跑。

- [实际049回放](../_scratch/s1-explore/review-138-gpu049-actual/manifest.json) SHA `62b4548b65a74fa51b42db1c11cdf2f2d6f8f769fd8bbc53a4df4255461e4fa0`：未改049以8192容量复现拒绝；仅test-only扩大cap后完整10829非水平边，全部与原band和clip y相交。
- [独立几何报告](../_scratch/s1-explore/review-138-path-independent/report.md)及[清单](../_scratch/s1-explore/review-138-path-independent/manifest.json) SHA `e4df21c8850cd7c392716e815e7e319d96542b04ef11eca117dfbf3d8db54b03`：实际scale2/band[480,640)，7300条边至少命中一次原sample，3529条从不命中。C原dmp_hits比较全部320个sample的排序x double bits和direction，0 mismatch；独立Python枚举mask逐字节相同，mask SHA `7e9f0455d05827be428b3676c6fa54e237697c3d2f01ea5308e4c0f7aa292b16`。
- 完整bounds为x[781.451223095857,992.5488806043286]、y[540.4748967313208,581.6507619683107]；target09411800/1600×1200、clip[779,518,1002,1200)、原draw rows[540,582)。原完整计费 `42×2×(1600+4×10829+1)=3773028`，33554432预算余29781404。

19个move-defined子路径、81个非退化quadratic的固定16段贡献大多数边；原算法已经过滤水平/零面积退化，小量精确重复不足以解决容量，未据此减少曲线细分或改变winding。

## 最小源码变更

[051 DMP](../tools/s1_explore/gpu051_dmp.c)相对冻结049只增加sample_scale状态、原band gate之后的精确采样行存储过滤和内部parser参数。有效band满足0<=y0<y1<=4096且scale为1/2/4时，以整数sample index二分第一个sample_y>=lo，随后检查sample_y<hi；sample_y使用原表达式 `row+(sample+0.5)/scale`。索引上界16384，unsigned乘加/中点安全。没有ceil/floor浮点重写。

每次parser入口重置新状态；无band、无效scale或越界band禁用新过滤。保留边的端点、方向和顺序不变，不按x或clip删边。all_edge_count和全bounds在过滤之前更新，完整解析、8192容量、原32Mi全边计费/共享pair预算、原EMPTY_BAND证明、发布与IRQ语义保持不变。stored0且fullcount>0仍为普通DRAWN；普通全DRAWN零写批次不能完成。

独立源码审查0 blocker/0 major。原两项minor中，新增完成桥接测试补足actual051→048 publish/empty/IRQ证据；另一项是host模型证据的适用范围，见末节。

## 根代理最终测试

- [采样/完整渲染回归](../tools/s1_explore/test_gpu051_samples.py)：17 tests通过。覆盖scale1/2/4所有sample的lo含/hi不含与nextafter、8192/8193容量、非法scale/hugeband/no-band reset、完整坏尾验证、全bounds与极端clamp、stroke/闭合/变换/winding/no-x-culling、真实pair共享预算及cost±1。
- [完成桥接](../tools/s1_explore/test_gpu051_completion.py)：5 tests通过。实际051 parser与冻结048 adapter/dmp_pair连接，验证stored0仍DRAWN、普通全零写publish拒绝且无DONE/IRQ、mixed有写正常发布、strict allEMPTY的IRQ/ACK/drain及原失败guards。
- [入口回归](../tools/s1_explore/test_gpu051_probe.py)：12 tests通过。全部真实inputs/configure/进程/网络由mock或failfast阻止，验证固定1024/600、覆盖及继承pins、035原dependency factory、配置不重试、native identity、无activation拒绝、只读help/check-inputs。新增051 private help仅修改父创建的新函数独立globals里的doc，不改native/parent函数或代码。
- [138完整051对照清单](../_scratch/s1-explore/review-138-gpu051/manifest.json) SHA `7a611e01a3704f015f91d26d330478b9b90753a4f0b9198145c89d31e6ef88d5`：实际051与test-only cap32768的完整049 renderer逐项比较，10829全边→7300 stored，全部320sample交点、保留端点顺序、回调顺序及完整7.68MB像素一致；5251pixels、287writes、全cost3773028、余29781404。

最初新增测试误把极端几何完全clamp到target之外的原行为预期为EMPTY，实际049/051均DRAWN；只修正错误测试预期，未改变production实现。完成fixture首轮字符串适配也仅在新测试中修正。

## 一次新构建与固定输入

[构建配方](../tools/s1_explore/build_gpu051.py)由049精确派生，保留035父链、048设备和plugin；只更换新DMP与新输出/源目录。普通用户通过受信任WSL命名空间先check-inputs，再首次构建，均exit0；旧源、旧构建、旧case保留。

| 对象 | SHA256 |
| --- | --- |
| [DMP](../tools/s1_explore/gpu051_dmp.c) | `bfd1e6a6e0ab4bdd8cdddce376f8e34055dc058802586e416afc13c54901ea33` |
| [recipe](../tools/s1_explore/build_gpu051.py) | `525b6a293dfb7c6ed284c88395195ac56bf2b7b9987539bd88df0c7d0fa3ad6a` |
| [binary](../_scratch/s1-explore/device-build-001/gpu-051/qemu-system-arm) | `6a0aefc29f5f2cf076548917100a519d7c17bc1b66e3699ab75738271abd52a3` |
| [receipt](../_scratch/s1-explore/device-build-001/gpu-051/build.json) | `7d171e434a6c19e1f12cc28cc41203657a3f1f5c9186744bf1ca1e2a4afc18b7` |
| [frozen048 device](../tools/s1_explore/s1_gpu048.c) | `859446c06dda54d42eae66f30ee4053f47aad0d85c58c5459af149b061889afa` |
| [plugin](../_scratch/s1-explore/device-build-001/gpu-051/s1_gpu_events.so) | `220c8e8532b802bea58d2f7c990052029023721d700bff9a480b50518f8b853e` |

Receipt保留233 sources、1036 reused link inputs、14 parent/child路径替换、63 definitions+606 imports，接口相等；只允许已有s1_gpu_natural_event尺寸6972→7100变化。[check-inputs结果](../_scratch/s1-explore/gpu051-probe-input-audit.json)已用最终[051入口](../tools/s1_explore/gpu051_probe.py)pins通过。

最终[051入口](../tools/s1_explore/gpu051_probe.py) SHA `368191baf765365c7ed8f65aebcf9bec20a956dbc49c248321b6f8033b4d99c2`。[真实只读配置审计](../_scratch/s1-explore/gpu051-actual-audit.json) SHA `1e0d809cfbb0faa7b179e50522dcbce1a7602d1ebdd583f38af896048edeba7f`，脚本SHA `7df6eb6739b2656679b1be3b091a93944cc38911c9256a8cfd952f103ffe21e8`。在runner导入前安装进程/网络/文件写failfast，实际调用inputs/configure并重建receipt source/link inventory，exit0、ok=true：1538pins、2715独立文件hash，233sources/1036links/14替换，实际051 QEMU/plugin、035原factory、唯一047→044→039、050唯一budget clone、1024/600/4259840无refill、native/private函数边界、051helpdoc及第二次configure拒绝全部通过。无进程或网络尝试，无VM或native main/run调用。

工具调用记录存在参数约束失误：部分根代理/子代理调用误带sandbox_permissions，未遵从用户要求省略该字段；没有触发审批、改变权限或扩大执行范围。此项不影响上述测试结果，但属于本轮操作失误。

## 新139的具体授权边界（历史记录）

候选命令仅为新盘 `gpu051_probe.py --activate-reviewed-budget --case explore-139`，固定1024events/600s、一次性4,259,840-byte对象读取预算且无refill；保留原local256、CENTER48预检和held128门，沿用唯一047→044→039观察链。预算manifest保留gpu050标签说明预算来源，实际设备由qemu及gpu051_*输入pins识别。activation flag本身不是用户授权；138的例外不能扩展到139。

上述单轮授权已使用：139已按固定预算和全部原guard运行一次并封存；不得重跑138/139、进一步扩容或放宽guard。后续路径仍不能保证低于8192或在600秒内到达HUD。

离线证据来自当前host模型与synthetic零RAM，不能证明硬件等价、guest像素/lease或此前pair预算历史。地区保存/日期/HUD、自然MENU往返、返回后128个不同RAWtick和第二独立新盘全链仍未取得，正式PASS=0。

## 用户单轮授权与启动前安全点

用户在明确选项中选择“批准仅 GPU051 / explore-139”。授权对象是候选提交 `8c1c325` 的051入口/设备、新独立盘、仅一次运行，固定1024事件/600秒/4259840-byte一次性读取预算且无refill，全部原guards保留。不含重跑138或其他旧case，也不含进一步扩大限制。授权后重新核对实际HEAD、入口/binary/receipt/recipe/DMP SHA、新139不存在及VM锁；既有测试和只读审计证据沿用，不重复构建。

## explore-139 实际结果与封存

用户随后只授权上述单轮运行。139使用051候选、新独立盘、1024 events/600s 和 4,259,840-byte 无refill对象预算；实际manifest核对了GPU051 binary、预算、独立盘复制及冻结输入。运行结束后 QEMU 94153、runner 94085 均已退出，VM锁已释放。

- 139未出现138的 `path_edges` GPU fault。自然地区路径把 `region_index` 从1推进到2、mirror为 `0200`；第二次CENTER路径进入 `modal=14`，`region_save.waits`有一个event672/tick2039停点。之后保护器在第二次CENTER前的自然扫描检查处停止，最终为 `stopped_on_bound_or_unknown`，错误为 `ObservationError: unsafe CENTER pre-press scan cadence or state`。
- 对象读取使用157088、剩余4102752；不是600秒或对象预算耗尽。`date_setup`只留下一个`open_date`前置记录，`checkpoints=[]`、`scans=[]`；`post_return_scans=[]`、`distinct_raw_scan_ticks=[]`，所以没有日期完成、自然MENU往返或返回后128个不同RAW tick。
- 唯一严格PNG仍是初始时区画面，目视为“Please set the time zone / Set”，SHA `da18db0bb1bd1458414a0bdafa255c4dd49a8a8f5be077a640f0eac4e13ecf14`；没有停止后补读RAM帧。完整原始证据的SHA、运行状态和限制保存在[139 review manifest](../_scratch/s1-explore/review-139-gpu051/manifest.json)。
- 离线复核保护门的直接触发条件：`gpu_probe.py` 的 `quiet_scans()` 在失败时取到最后四个候选 UI 停点 event `726,746,766,768`，kind 为 `scan,scan,scan_complete,scan`，event 间隔 `20,20,2`。该函数在允许的 tick 间隔 `<=64` 之前还要求每个相邻 event 恰好 `+2`，因此拒绝了 modal14 后的自然扫描节奏；139没有发送被拒绝的CENTER输入。该诊断只用于后续host候选评估，不是本轮运行的成功证据。
- 139永久封存，不能重跑或把modal14解释为日期/HUD/MENU通过。任何针对pre-press安全门的host修复、新VM或guard调整都需要新的明确授权；正式PASS仍为0。
