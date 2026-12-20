# S1 协作入口

唯一工作区是 Ubuntu-24.04 内的 `/home/qh7574/projects/S1`。以普通用户 `qh7574` 在 `main` 工作。开始接手时先看 [当前进度](CURRENT.md)、`git status -sb` 和 `git log -1 --oneline`；保留其他人的工作与冻结证据，提交时明确限定路径。

## 接手顺序

1. 阅读 [当前进度](CURRENT.md) 与 [WSL 操作说明](notes/s1-wsl-workspace.md)，再按需查 [路线图](ROADMAP.md) 和 [工作区索引](notes/s1-workspace-index.md)。旧任务书和 [交接文档-2](交接文档-2.md) 只作历史材料；最新用户指令优先。
2. 核对 `git status -sb`、`git log -1 --oneline`。可只读核对相应 manifest、实际二进制、运行器及锁。工作区文档提交不代表实验进展。
3. 保存有效安全点的证据，更新 CURRENT.md 与探索记录，并按明确路径本地提交。共享写入使用 `_scratch/s1-coordination/git-write.lock`。提交后按当前用户安排继续。
4. 同一时间只运行一台探索 VM，遵守既有 vm.lock 与 owner 协议。新实验使用新编号和独立盘。旧工作树目录只存历史资料，不作为执行入口。
5. **暂停状态：**用户已暂停实验并准备自行派 Dot。Dot 只由用户派发；Pi 等待用户通知再恢复，不自动启动 VM、构建、测试或代理。收到新指令后，以该指令更新本顺序。

## 路径与依赖

- 直接使用 Linux 工具。源码、依赖、工作盘、证据及新增文件都在此仓库内。不要通过 PowerShell、Windows Git、盘符或共享路径查找项目，不要扫描其他挂载点或上级目录。
- 先读 [WSL 操作说明](notes/s1-wsl-workspace.md)。模拟器源码与验收运行器位于 `s1-emulator/`，实时网页控制台位于 `s1-emulator-live/`，第三方固件/插件/门禁工具位于 `s1-tools/`，历史探索归档位于 `archive/`；第三方参考仓库统一放在 `~/projects/` 与 `S1` 并列。
- 历史绝对路径是兼容标签。不要直接在普通 shell 下使用它们。依赖旧路径的受信任命令通过 `sudo --preserve-env=WSL_DISTRO_NAME bash s1-emulator/runner/run-in-ext4.sh COMMAND [ARG...]` 运行。普通编辑和 Git 提交始终使用原生目录。
- 恢复清单中的 external 指未打入恢复包的项目内文件。先按清单在项目内验证。不要从旧主机路径补文件，不要批量替换历史路径、哈希或换行。
- 完整工作区包括忽略的 `_scratch` 和 Git 元数据。禁止清空该目录或以裸 clone 覆盖现场。归档的迁移脚本、历史快照和临时目录不作为当前执行入口。

## 长期目标

完整原厂启动、交互和可重复的第三方固件对照。正式判据见 [路线图](ROADMAP.md)。历史 case 不重跑，探索和正式验收分开记账。不要操作实体机、改写原始输入、伪造 guest 状态或把未验证画面计为通过。
