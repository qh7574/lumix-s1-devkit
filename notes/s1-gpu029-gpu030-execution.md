# GPU-029 / GPU-030 原厂主线执行记录

状态：EXPLORATORY；G2、HUD、MENU 往返与独立盘复现尚未验收。

## 修复与冻结产物

GPU-029 修复 `dmp_pair.h` 的整批分类：零空项沿原发布；合法全空仍走严格 `complete_empty`；存在空项但未全空、全部作业完成且像素增量非零时发布一次。完成统计、错误拒绝、IRQ/ACK/drain 不变。13 jobs / 11 empty / 2 real 及发布失败已有离线回归。

GPU-029 已独立构建并冻结，未启动 Guest。独审复算全部167 sources、150 frozen copies、13 production inputs、1036 reused link inputs、14 argv替换，实际动态符号父子均为63 definitions + 606 imports，全部属性一致。插件复用，不扩大导出。

- recipe：`tools/s1_explore/build_gpu029.py`，SHA256 `92d1191dee55765d9cfeb341ffedb1e88315aa638471fa70a2ee94d4f69e3e05`
- binary：`_scratch/s1-explore/device-build-001/gpu-029/qemu-system-arm`，SHA256 `da901dfcdffa8df0019fc68ce157be2eb0273ba6ebe1a0133b9aa01c906b593f`
- receipt：`_scratch/s1-explore/device-build-001/gpu-029/build.json`，SHA256 `cc2f42e36eb947e1c488b8c02f1aa116a0c4888e0393fbd31d65b56db9d79e72`
- runner：`tools/s1_explore/gpu029_probe.py`，SHA256 `8b99a0c052be566d9c7c5fec4464ca28f532f45a33fca9dc216286a3dad419cd`。源码推进前完整843 pins通过；推进后正确拒绝当前origin漂移，不放宽旧runner。

独审另发现未显式拒绝 `empty_jobs > jobs`。实际renderer每个空项最多累加一次，尚无真实可达异常证据；为补齐任务书统计矛盾要求，增加5行guard与主机分类边界故障注入回归。覆盖超额empty且有像素、mixed但零像素，两者均在发布、空完成、DONE、pending与IRQ之前fault。完整 `python3 -B -m unittest tools.s1_explore.test_empty_band` 13项通过。首次故障注入放在submit前未改变delta，回归失败；已改为host-only core_stats边界注入后通过，不修改Guest。

防御修订使用独立GPU-030，GPU-029原件不覆盖、不重建。

- recipe：`tools/s1_explore/build_gpu030.py`，SHA256 `986a1dce052854459bffa53d5d54bab5b58e791860a591e45353aa35f6c5eb49`
- binary：`_scratch/s1-explore/device-build-001/gpu-030/qemu-system-arm`，SHA256 `4ce74781d749530efa437043b8414e18783078595abd87310ecc5939c818e4f6`
- receipt：`_scratch/s1-explore/device-build-001/gpu-030/build.json`，SHA256 `bdb26d17d3a3f8f5143a7da733e2be1fb7c470ba42b8dd6d4bc84d9e99321244`
- variant：`GPU-030-GPU029-derived-empty-count-guard-overlay`，diagnostic_only=false。
- 实际构建一次exit0，184 sources / 167 frozen / 13 production / 1036 reused / 14 changes。四项固定环境，3 compile + link + 2 readelf。s1_gpu.c不变，dmp_pair.h SHA256 `e2bd0b72fc4133ecc1e5ef6d5f8037fe5d4330776ea783084b604c61052ab29a`。
- 构建日志：`_scratch/s1-explore/gpu030-build.log`。

## 当前准入位置

用户已在侧栏终端完成sudo授权。重新执行隔离wrapper自检成功：v20 923 inputs、514 sources、45 archive-external、930 distinct local files，s1-rtos available，isolated=True。

准入时最新case为explore-111，112未创建，vm.lock可独占。110/111继续封存，不重跑、不读取fault后图。

GPU030运行器 `tools/s1_explore/gpu030_probe.py` SHA256 `b78a30ce93588868a13802946e861dc693325e56354feb93216378e833892bd7` 已完成，原生完整1031 pins通过。父链冻结副本、当前origin、14项recipe_changes内容、额外CPATH和readelf命令篡改负例均拒绝。flags/configure/main与029仅版本标识不同。

隔离wrapper首次相对脚本入口检查exit1：ROOT保留bind mount `/mnt/e/Project/S1` 前缀，GPU024冻结收据的原生绝对路径精确比较拒绝。未创建case；使用原生绝对脚本路径后同一wrapper --check-inputs exit0，未改任何runner/receipt或放宽校验。通过日志 `_scratch/s1-explore/gpu030-probe-input-audit-pty.log`。

全新explore-112使用固定512events/600s、原生绝对脚本入口，已在首次新安全门拒绝处停止并封存，不恢复、不重跑。

## explore-112：混合批恢复，CENTER预按阶段停止

- trace第4164–4184行：batch4 target PA=88cbe800，before=`ac57ec62d4e0f709c62025794857c5d7b0822bf29848e3d8530c556d1b11285e`，input0=`66d6a7045ce38fb6bd21ee7e614f2be006b8369374c50723f8d1f35b7b83a62c`，input1=`547302dec1cf455bdb231fabb37419dc4f9dcbcd56be62a56fff4b40b09e5904`。实际13jobs、11empty、2129pixels，完成/渲染各+13，无拒绝/失败/跳过，empty_route guard0，publish一次；after=`a2d5c71f17f994144668609f2c586c0ad66d2e6bad789a45f7b58d432231ad72`，与109已知结果一致。随后IRQ256拉高，1020/1800自然ACK后pending0、IRQ拉低，继续batch5。
- 最远已发布batch10，PA=89411800；尚未到31/32，不声称全空真实合同已验收。诊断中的empty_route日志字段empty_callback_called=1是旧日志在该gate的名称推断，mixed路径没有调用complete_empty；实际发布与代码/离线回归相符。
- observation outcome=`stopped_on_bound_or_unknown`，event67，错误`LCD, key mask or pending changed before CENTER dispatch`；owned_qemu_returncode=-9为owner收尾。prepress release采样尚未完成，center_edges尚未产生；event61/63/65仍为modal23f、LCD4、keymask0、pending0。event67的guard在sample异常前未保存当前state，不能据此断言具体哪个字段改变。没有GPU fault日志；不放宽输入门。
- 下一功能运行需补首次拒绝state证据并处理无边沿的预按就绪等待。MENU还需要独立ADC0.5输入；030只有shared idle，不能当作自然MENU。后继仅增加独立12-bit sample，setter不写Guest状态或发IRQ，保留030冻结原件。

可见HUD、MENU三图、真正返回后128不同原始扫描tick及第二新盘复现仍需完成。
