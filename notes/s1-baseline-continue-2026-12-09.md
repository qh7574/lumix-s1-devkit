# S1 原厂完整启动基线续接（2026-12-09）

## actual33 只读收尾检查点

从 `main@437b5e5ec4c115a04b6dfac5519f53805209d16b` 入场，父提交为 `e6bf7ce14164b0b6650dde32bf2fee858bbf9931`。重新核对真实 Windows Git status、空 index、6处继承 tracked dirty 和原 untracked；不创建分支/worktree，不 push。根、父目录及 notes 未找到适用 AGENTS.md。临时分析工具和中间产物置于 `_scratch/boot-baseline-20261209-continuation/`；本次 Git 仅提交明确新增的续接记录与持久证据包。

[入场核验](<../_scratch/boot-baseline-20261209-continuation/entry-verification.json>)重算 protected37、v9冻结336份源码、最终三份日志摘要及恢复包819个登记成员，全部匹配。实际 HEAD 为上述审核文档提交，不改旧 freeze 的 e6bf7ce 绑定。重新读取 boot_id、start_ticks、完整 argv/父子链：actual33原owner523/controller539/QEMU540均已不存在；扫描无相关冲突实例。未启动或连接VM，无guest请求。

读取监督、原case-result、shutdown及原只读收集器后，仅执行一次：

```text
wsl.exe -d Ubuntu-24.04 -u root --exec /usr/bin/python3 -B /mnt/e/Project/S1/_scratch/boot-baseline-20261208-v9-host-session2/collect_actual33.py
```

该命令实际退出0，生成新的[actual33-accounting](<../_scratch/boot-baseline-20261208-v9-host-session2/actual33-accounting.json>)，SHA256 `c71e1fb06aed139a31e8b9fd0a83f98a4f466be7f8b4d0872843e42baf93823c`。原收集器未修改，无新版本或失败覆盖。旧launcher、marker、case及前32历史文件保留。独立[收集后验证](<../_scratch/boot-baseline-20261209-continuation/actual33-verification.json>)退出0：前32行字典逐项完全相同、旧文件SHA匹配；按全部33行重新计数为 **cold33，storage PASS19 / INCONCLUSIVE14 / FAIL_CONFIRMED0，完整PASS0，正式十轮未开始**。新增[累计补充](<../_scratch/boot-baseline-20261209-continuation/attempt-history-through-actual33.json>)保留该前缀，不更新旧累计文件。

原 `audit_closed_v9.audit_case` 再次由收集器只读执行：storage INCONCLUSIVE、evidence_admissible=false、implementation_errors为空。closure_analysis.closed=true；snapshot011、唯一quit012、12512字节controller日志前缀SHA及原所属进程退出一致。监督wrapper原exit1、实际run原exit2都保留，不将观察器中止命名为guest失败。缺完整runtime封印/span capture prefix/natural51/task293终态；command04首个缺失仍为same_request_send_binding。

原journal为778 span run / 782 raw attempt / 4次consumed_by_original_owner交接，response events和bindings均0。v9完成command007；command008在原 `StartupTrace.run_until` 的单步前触发固定5秒剩余保护，最后raw为CPU2/PC0x296dd4、记录remaining=4.909572386。endpoint_hit=true而transactions为空，G2 target_rpc_not_observed，ui_sent=false；唯一帧仍是时区提示，无HUD/完整启动进展。

新增[持久收尾包](<../tools/s1_baseline/recovery/actual33-close-evidence-20261209.tar.gz>) SHA256 `d51cd4876865ccf760f49e607d97101ea6feda177fdfe65708a667a301c4108e`，105个登记成员已从归档逐项重开重算，见[回执](<../tools/s1_baseline/recovery/actual33-close-evidence-20261209.json>)。它保留收集器/新账本、原进程与监督回执、原case JSON/journal/requests/controller/launcher/渲染PNG、源码冻结与审查身份，以及新入场和收集验证工具/回执；不含固件、工作盘，不能代替完整运行恢复包或新动态准入。

执行工具调用曾误带用户禁止的sandbox_permissions参数；调用没有触发权限请求或拒绝，但不能声称符合该调用约束。该问题不改变以上原始证据，后续需省略此参数。独立审核仍由原审核agent负责，本记录是执行者收尾验证，不宣称基线验收。

## 后续授权工作

继续离线分析actual32/33，不恢复旧case：重建command008局部10秒、外层330秒、owner600秒与whole1800秒的来源及消费者/保存边界；按实际记录区分guest进展、重复断点/轮询与观测缺口。现有记录不足以拆分guest运行、RSP往返、读内存、序列化、落盘的精确用时，不用保存基准归因动态超时。保持固定5秒保护、原预算和cap8；有可复现实现缺陷才修复。任何新诊断必须新版本/合法HEAD冻结、逐成员恢复核验、fresh gate、新盘/owner/目录，QEMU出生后才计cold34；当前没有启动actual34。首个可否证问题：是否有已停在启动观察点的CPU被无关CPU/消费者的stop反复计入，或局部调用预算与原轮询返回合同不一致，从而在尚有外层预算时触发保护。
