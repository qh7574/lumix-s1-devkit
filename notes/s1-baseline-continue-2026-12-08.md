# 原厂完整启动基线续接（2026-12-08）

接管main fd124568993aa188d4250a9e266bea5e17f8c9dd，保留原有dirty/未跟踪文件与空index。335份v8冻结源码、37个保护输入均逐项匹配；旧case和一次性启动marker保持原样。

actual32已由原owner完成快照、日志前缀核验和唯一quit；1415/1434/1435均消失。本次独立收集器保留前31行，累计32次实际冷启动：storage PASS19 / INCONCLUSIVE13 / FAIL_CONFIRMED0，完整PASS0，正式十轮未开始。证据为`_scratch/boot-baseline-20261208-takeover-v8/actual32-accounting.json`。本轮567个span run、570次raw运行、3次原watch交接、0个响应事件；原command007在帧推进时触及固定5秒单步剩余预算保护。缺本轮G2/command04/UI证据，结论为观测未完成，不能认定固件失败。

同一2,832,794字节原journal三组宿主测量：逐片json.dump为0.303–0.310秒，json.dumps后单次write为0.088–0.090秒，六个文件SHA逐字节相同。这只证明宿主保存成本，尚未证明动态启动改善。v9仅改变此无损保存策略，保留create-only临时文件与替换，不改原guest、消费者、watch/stop身份、固定5秒step保护、cap8、readiness128/held16和600/1200/1800预算。

真实消费者回放RED复现2807次写入；修正后18项定向控制通过。最终同源回归285项，284通过，1项文件系统符号链接能力跳过，336份源码前后相同。独立复核与本轮处置绑定最终源码及验证日志。

新增持久源码恢复包79成员，逐成员从归档重算一致：`tools/s1_baseline/recovery/task293-v9-single-write-source-20261208.tar.gz`，SHA256 `9ab345d9aa41f2f8682a06c9482a34cd0b0c6e09aa76624dca859c8e5d947e87`。该包不含固件或工作盘。

本检查点尚未启动actual33。下一步绑定本提交进行最终freeze/recovery/live门禁，再由systemd临时服务监督唯一新盘新case。实际QEMU出生后才计actual33，关闭后使用独立收集器保留前32行。原厂G2同轮严格成功、command04返回链、日期保存、HUD、可见交互及连续十轮仍需实际证据。
