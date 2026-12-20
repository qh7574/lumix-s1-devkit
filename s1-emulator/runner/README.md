# S1 原厂基线只读工具 v1

> **2026-12-13**　[WSL 独立工作区与自检入口](../../notes/s1-wsl-workspace.md)。协作请直接打开 `/home/qh7574/projects/S1`，下文旧盘符仅供历史核对。

> **2026-12-12**　请在 Ubuntu-24.04 的 `/home/qh7574/projects/S1` 协作。历史绝对路径需要[私有挂载入口](run-in-ext4.sh)。参见[基线环境和运行记录](../../notes/s1-boot-baseline-results-2026-12-06.md)。

当前版本提供 task293 / command04 的一次同停点快照策略与独立原始字节审计。它只通过注入的 `read(cpu, address, size)` 回调读取，不具备运行/单步/写RAM/发送输入的接口。`Snapshot.capture()` 一经尝试不能重试；原生/OS wrapper状态、当前任务表、保存帧、请求头尾和原调用者全部绑定后，才能输出该停点的活动等待分类。`F11E`仅表示该快照原状态，不能推断整段持续等待或guest失败。

原指令身份、TCB布局和固定帧公式来自[静态合同](<../../notes/s1-task293-command04-contract-2026-12-07.md>)。本版本仅适用该合同中的原厂program SHA256，不能用于地址改变的第三方镜像。短读保留全部已返回字节与缺失地址/长度；不扩栈、不复读、不跟随未知caller。独立审计拒绝跨case、改写summary、缺tail及不一致停点。

```bash
python3 -B -m unittest discover -s tools/s1_baseline -p 'test_*.py' -v
```

快照测试使用明确合成的 RAM 字节。工具不包含原厂固件或运行所需的固件/工作盘。宿主 GREEN 不构成完整基线通过。当前运行适配仍在 ignored scratch；其依赖恢复包、原始证据索引及实际命令由本轮结果 note 引用。

[CPU/VFP launcher 适配器](<launcher_cpu_vfp_prelude.py>)用于后续 fresh scope：只识别路径及 SHA 均匹配的继承 policy 前言，调用原有严格 transform，再将原前言放在认证 bootstrap 之后、原 launcher header 之前。原 transform 必须保留唯一 header 并负责拒绝未知前言、缺失/重复 anchor 和 consumed 输入；适配器不改变预算或 guest 操作。actual35 的冻结 v11 继续保持原字节，尚未接入此修复。

[离线组合探针](<probe_launcher_composition.py>)和[回归测试](<test_launcher_cpu_vfp_prelude.py>)依赖本工作区保留的 v11 源、历史 task275 配置链及 case manifest。探针只运行真实继承配置链，在 owner 启动边界换成 configure-only main，禁止 Popen，只编译生成文本。`python3 -B tools/s1_baseline/probe_launcher_composition.py` 复现原拒绝；追加 `--repaired` 验证修复后组合。它们不启动 VM，也不发送 guest 请求。
