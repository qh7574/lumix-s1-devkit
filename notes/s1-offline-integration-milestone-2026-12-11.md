# DC-S1 离线集成阶段记录（2026-12-11）

本记录保存 controller completion 与 owner launcher 顺序两个 I1 的独立、有限范围验收结论。实现和测试材料继续留在工作区临时区域，本次不纳入版本管理；下列路径和 SHA-256 标识本地证据，本提交不包含可运行修复。

## 原厂启动状态

cold boot 尝试仍为 35；storage 仍为 PASS 19、INCONCLUSIVE 16、FAIL 0；完整 stock PASS 仍为 0，原始 closure 仍为 `UNRESOLVED`。

目标仍是原厂基线 PASS、冻结、10 次 fresh 连续 PASS、独立 profile、A→B→A、原审阅者验收，最终推进 NAND 永久底座与 SD 插件。下面的离线接受结论不推进这些原厂验收里程碑。

## Controller completion I1：局部关闭

原问题是先写可见 completion，再执行可能失败的 composer/guard 验证。修复改为先验证和预分配，再进行一次写入，成功后仅赋值提交；验证或写入失败则封存、保留 pending 和最早错误，部分写入标为 unknown，禁止重试。

- 本地实现：`_scratch/actual36-v13-work/controller-lifecycle-fix01/lifecycle_fix.py`。
- 实现 SHA-256：`aff5786cf37a3f368d03bde4ae0f11331ab27ed83526485274c8f5b0a711ca5a`。
- 独立审查：`_scratch/actual36-v13-work/lead-review-controller-lifecycle-fix01-REVIEW.md`。
- 审查 SHA-256：`856c2185d5e605780c75c6ab0175862bbdef261246f86e7f65b41e793a9c9ccc`。
- 独立验证 SHA-256：`9b81f14c09fa42f8a3ca9a62c191c1d033b9fe55a635eecc6376b1206165be02`。

既有独立记录结论：I1 ADDRESSED、修复增量 ACCEPTED、C/I/M 0/0/0，控制 exit 0，178 个保护文件不变。实际修复方法和选定生成 handler 在合成外部边界下接受检查；不构成完整 controller、真实崩溃原子性、完整 owner 或 stock 验收。

## Owner launcher 顺序 I1：局部关闭

原集成在 configure 返回时过早应用完整 launcher 转换，早于 strict 原有 output-path 与 StartupTrace 字符串处理。修复 finalizer 位于这些处理之后、原 launcher 写入之前；CPU/VFP/v12 configure 链保持一次调用，scheduler/receipt 函数直接委托封存基础实现。

- 本地实现：`_scratch/actual36-v13-work/owner-request-integration-fix01/owner_requests_fix.py`。
- 实现 SHA-256：`29bda1a3cbd581ce1771416582a07427b87c39e88e9102e0f7d4502f1c3028d1`。
- 独立审查：`_scratch/actual36-v13-work/review-owner-request-integration-fix01/REVIEW.md`。
- 审查 SHA-256：`ed8f742d7ff0ddf3334c46b4e14d8aa4bc1697dce8cd08482af696b67f2dd92e`。
- 独立验证 SHA-256：`7799773bc04226fd0ceeddfd638e0ae382c06f165260623539a62e7685cf4f4c`。

既有独立记录结论：I1 ADDRESSED、局部 spec 与新增修复 ACCEPTED、C/I/M 0/0/0，控制 exit 0，81 个保护文件不变。检查选定原 strict configure→path→trace→late hook→内存写入的顺序、文本身份、一次调用和恢复；没有执行完整 main、owner、launcher、物理队列、请求体或 guest。

## 下一处接入缺口

只读映射确认：既有 v12 worker 在 consume 后直接调用模块全局 strict_owner，没有进入已接受 owner fix01 的 install scope。successor 应在既有 strict_owner 外安装，使其捕获集成 main；只改 service 属性或 public run 父进程不能选中新 worker 行为。

现有源码枚举不会自动纳入新集成文件；freeze 要求成员和每项 SHA 完全一致，admission evidence、recovery archive、worker lease 也绑定这些身份。仅扩源码表无法复用旧证据、归档或 lease。后继应保持封存历史路径，显式投影必要成员，不能整片接纳 scratch。

## Fresh launcher 路径适配：有限范围接受

原 accepted launcher fix 要求完整 captured launcher 与 fixed launcher 的 SHA 都匹配，fresh CASE/out 字符串会被拒绝。新增适配仅允许固定 fresh case 的两处完整文本：out Path 与 uart drive 参数；先还原完整 canonical 文本并调用真实 accepted 转换，再投影回 fresh，反向投影后的全文仍须等于封存 fixed bytes。原 scheduler/receipt 对象和 strict globals 保持，late hook 顺序与异常恢复继续有效。

- 本地实现：`_scratch/actual36-v13-work/fresh-case-owner/fresh_owner.py`。
- 实现 SHA-256：`e7f1201190ca0d853cdc405a3ec2ed88409345dfaae3f9250a06957ecfa46527`。
- fresh launcher 惰性输出 SHA-256：`23b1d789033a508a5d9bd714ecd4921689c3afa3fba1d0fa805505fc18dde285`。
- 独立审查：`_scratch/actual36-v13-work/review-fresh-case-owner/REVIEW.md`。
- 审查 SHA-256：`c1621fcf0ac8e0b24473ce8a0747b1b1dac03ac6789360fc0c8ce5088cf6e46d`。
- 独立验证 SHA-256：`0ec1212f0a0a45685df4a56bc16df53a582669baf6a7c00a5e812f8f358278ca`。

独立 spec 与 quality 均 ACCEPTED，C/I/M 0/0/0；一次新控制运行 exit 0，记录 47 项断言、29 个 author/固定输入前后不变。作者 RED 是 6 个预期 missing-implementation 失败；focused GREEN 是 6/6、exit 0、0.822 秒，审阅者没有重跑。执行面仅为认证惰性转换及 selected strict/candidate/CPU 定义、闭合 fake 与内存写入；未运行完整入口、launcher、请求或 guest。审阅者另披露一次越出其 no-Git scope 的只读 git status，无 Git 修改，此过程偏差与代码验收分别记录。

## Fresh 路径适配的独立复核

Task5 独立审查确认 bounded spec 与代码质量均 ACCEPTED，C/I/M 0/0/0；一次新控制 exit 0，47 项断言通过，29 个 author/固定输入文件哈希一致。审查验证 exact two-site projection、完整 canonical 输入/输出身份、实际 accepted 转换调用、selected strict late-hook、globals/scheduler/receipt 身份和异常恢复。未重跑作者 6/6，未执行完整入口、launcher、owner、worker、请求、guest/native/media。

审阅者另外披露一次超出 review brief 的只读 `git status` 调用；报告称退出 0 且无任何 Git 修改。该过程偏差与零代码发现分开记录，不代表做过仓库前后状态审计。

- 审查：`_scratch/actual36-v13-work/review-fresh-case-owner/REVIEW.md`，SHA-256 `c1621fcf0ac8e0b24473ce8a0747b1b1dac03ac6789360fc0c8ce5088cf6e46d`。
- 独立验证：`_scratch/actual36-v13-work/review-fresh-case-owner/verification.json`，SHA-256 `0ec1212f0a0a45685df4a56bc16df53a582669baf6a7c00a5e812f8f358278ca`。

下一步接真实 worker 分支与显式源码成员投影。成员映射仍是只读结论，未执行 candidate、admission、derive、freeze、recovery 或真实 worker/owner；新 manifest/lease/evidence、真实准入、冻结、恢复包、完整 owner 与 stock boot 仍待完成。

## Task6 worker helper 身份 I1：修复差分局部关闭

原 I1 已关闭。修复在 `source_paths()` 返回前，把投影 helper 绑定到加载时固定 SHA，并拒绝 helper 自身或祖先为 symlink、非普通文件及缺失路径。原 candidate 到 fix01 仅增加三行；本结论只覆盖该 I1 与修复差分，不覆盖完整 worker、legacy union、准入、freeze、lease、recovery 或继承 v12 runtime 的端到端兼容。

- 修复候选：`_scratch/actual36-v13-work/worker-entry-v13/fix01-candidate_v13.py`，SHA-256 `cb876dac7cb29264c12d4888a84647708291053cf80befeff4035643aa171492`。
- 独立复审：`_scratch/actual36-v13-work/review-worker-entry-v13-fix01/REVIEW.md`，SHA-256 `a8b42dc12f6c68f491e180b8f344b963995114a3c08158c3d899e9a5fd2916cb`。
- 独立验证：`_scratch/actual36-v13-work/review-worker-entry-v13-fix01/verification.json`，SHA-256 `1725a0d77e02984dc9f3e753d5f2208b4031c160ac27f42778c343f5ab7c0b3f`。
- 封存结论：`_scratch/actual36-v13-work/review-worker-entry-v13-fix01/closure.json`，SHA-256 `e84aa17d937fd8ad3c95dae48d232b61132ff616152d95b88ac261b443170561`。

独立 review 对 fix delta 的 spec 与代码质量均为 ACCEPTED_FOR_I1_DELTA，新增 C/I/M 0/0/0。一次新回顾性合成差分控制 exit 0，57 项断言、12 个场景：旧边界允许 helper 漂移、自身/祖先链接、非普通或缺失路径；修复边界拒绝这些变化，同时对同 SHA helper 保留完整返回集合。控制只执行选定 AST 语句与封闭 synthetic 输入，未调用 candidate 函数；66 个明确 artifact、23 个保护输入及 brief 前后哈希一致。

有效的目标边界历史 TDD RED **未建立**：早期 RED/GREEN01 选中了 legacy 函数，原始 runner 未封存；新的差分控制仅证明回顾性回归敏感度，不能补作历史 RED。作者 GREEN02 是 guard-only 1/1，审阅者未重跑。另保留早期四个 generated 路径曾被覆盖、随后按原 pins 恢复的过程偏差；当前哈希匹配不能证明历史一直未改。复审者未报告自身过程偏差。故此结论是代码差分的局部接受，不是完整过程合规或完整 Task6 验收。

该离线结果不改变原厂状态：cold35；storage PASS19、INCONCLUSIVE16、FAIL0；完整 stock PASS0；原始 closure `UNRESOLVED`。

## 后续留档约束

按用户最新要求，小阶段成果也及时创建本地提交，替代此前禁止 stage/commit 的限制。临时文件不纳入版本管理，保留其他 dirty 改动，不 reset、clean、cleanup、push、切分支或建 worktree。production/guest replay、Task1 repeats、guest/proc/ports/control 及 NVMe/media/firmware/ELF 内容读取禁令继续有效。
