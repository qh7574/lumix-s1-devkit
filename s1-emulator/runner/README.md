# s1-emulator/runner — 原厂冷启动验收与只读基线工具

## 当前主入口

- `stock_coldboot_runner.py`：原厂 V2.40 单 VM 完整冷启动验收器（同轮 NVMe 真实读写 + RPC 挂载 + QOM 真实按键完成首次设置向导 + 拍摄 HUD ↔ 菜单往返 + 128 拍稳定 + 三阶段 1600×1200 GPU080 渲染帧核验 + QMP 干净退出；已完成连续 10 轮 `stock-10x` 10/10 PASS 基线）：
  ```bash
  python3 -B s1-emulator/runner/stock_coldboot_runner.py --case coldboot-check-01
  ```
- `gpu080_strict_adapter.py` / `qarm.py` / `s1_uart2_command14_peer.py` / `stock_trace_allowlist.json`：GPU080 严格观测适配器、QMP 客户端与原厂 trace 白名单。

---

## 历史只读基线工具说明（v1 归档参考）

> 历史工作区说明与静态合同已归档于仓库本地 `.docs/archive/`；协作请直接在 `/home/qh7574/projects/S1` 执行，依赖旧路径的受信任命令通过 [run-in-ext4.sh](run-in-ext4.sh) 运行。

当前目录同时保留历史 task293 / command04 的只读快照策略与独立原始字节审计模块。它只通过注入的 `read(cpu, address, size)` 回调读取，不具备运行/单步/写 RAM/发送输入的接口。`Snapshot.capture()` 一经尝试不能重试；原生/OS wrapper 状态、当前任务表、保存帧、请求头尾和原调用者全部绑定后，才能输出该停点的活动等待分类。`F11E` 仅表示该快照原状态，不能推断整段持续等待或 guest 失败。

```bash
python3 -B -m unittest discover -s s1-emulator/tests -p 'test_*.py' -v
```

快照测试使用明确合成的 RAM 字节。工具不包含原厂固件或运行所需的固件/工作盘。宿主 GREEN 不构成完整基线通过。当前运行适配仍在 ignored scratch；其依赖恢复包、原始证据索引及实际命令由本轮结果 note 引用。

[CPU/VFP launcher 适配器](<launcher_cpu_vfp_prelude.py>)用于后续 fresh scope：只识别路径及 SHA 均匹配的继承 policy 前言，调用原有严格 transform，再将原前言放在认证 bootstrap 之后、原 launcher header 之前。原 transform 必须保留唯一 header 并负责拒绝未知前言、缺失/重复 anchor 和 consumed 输入；适配器不改变预算或 guest 操作。actual35 的冻结 v11 继续保持原字节，尚未接入此修复。

[离线组合探针](<probe_launcher_composition.py>)和[回归测试](<test_launcher_cpu_vfp_prelude.py>)依赖本工作区保留的 v11 源、历史 task275 配置链及 case manifest。探针只运行真实继承配置链，在 owner 启动边界换成 configure-only main，禁止 Popen，只编译生成文本。`python3 -B s1-emulator/runner/probe_launcher_composition.py` 复现原拒绝；追加 `--repaired` 验证修复后组合。它们不启动 VM，也不发送 guest 请求。
