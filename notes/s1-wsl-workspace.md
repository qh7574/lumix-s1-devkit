# S1 在 WSL 中的独立工作区

2026-12-13 起，工作目录为 `/home/qh7574/projects/S1`。在 Ubuntu-24.04 里直接打开这个目录。这里包含所有已核验的 v20 原厂启动输入。仍需当前 Linux 的系统软件、内核、Python 3.12、Pillow、Git、运行库以及挂载工具。请保留完整目录，包括 Git 忽略文件。

## 直接在 WSL 中协作

普通终端即可编辑、提交和检查，不需要访问宿主盘。

```bash
cd /home/qh7574/projects/S1
git --no-optional-locks status --short
python3 -B tools/s1_baseline/check_workspace.py
```

如果希望执行 agent 完全看不到常用 Windows 盘符，建议从下面的私有终端启动 Linux 版 agent。首次 sudo 可能需要输入 Ubuntu 密码。入口清空继承环境，使用 Linux PATH。启动器和登录信息需要在 Linux 用户环境中可用。

```bash
cd /home/qh7574/projects/S1
sudo --preserve-env=WSL_DISTRO_NAME bash tools/s1_baseline/run-in-ext4.sh --as-user
```

进入后 `id -un` 应为 `qh7574`，`pwd` 应为原生工作目录。用 `exit` 离开。此入口只作用于子进程，不更改系统自动挂载，不影响其他项目。它用于防止误用路径，不能替代安全沙箱。直接打开现有 WSL 会话时，普通 shell 仍然看得到系统的其他挂载点。

## 历史运行环境

对需要历史路径和 root 的可信命令使用下列入口。这个例子只校验文件、列出 QEMU 机型，不启动客机。

```bash
sudo --preserve-env=WSL_DISTRO_NAME bash tools/s1_baseline/run-in-ext4.sh python3 -B tools/s1_baseline/check_workspace.py --isolated
```

私有命名空间覆盖 `/mnt` 和 `/root`，使用内存文件系统托管旧父目录。历史 `/mnt/e/Project/S1` 是当前项目的 bind 别名。历史 `/root/s1` 指向项目内 `_scratch/wsl-local/legacy`。入口不使用外部 Git 配置，根用户的临时配置随命名空间释放。避免向临时目录写入需要保留的材料。需要额外环境变量时，在入口后显式使用 `env NAME=value COMMAND`。不要把旧版本运行盘或兼容 QEMU 替换进当前清单。

自检基准是已消费的 v20 清单。923 个启动输入、514 个冻结源与 45 个恢复包外置文件存在重叠，共 930 个不同文件。它会检查固定 SHA 和路径归属，确认已核验的 QEMU 提供 s1-rtos。此操作不占用新 case，不会刷新历史摘要。后继版本如果有意修改依赖，应独立生成新版本清单，保留旧清单用于对照。

## 本地材料

- 当前启动使用清单固定的 `_scratch/boot-baseline-20261206-cpu-vfp-v4/candidate-build-001/artifacts/qemu-system-arm`。历史 QEMU 源码、安装树、NAND 样本及配套设备树单独保存在 `_scratch/wsl-local/legacy`。旧构建树的 414 个引用已改为相对链接，其中 34 个旧打包链接指向同一份本地安装树中的同名资源。映射保存在 `_scratch/wsl-local/relocated-links.json`。这些旧打包资源没有参加 v20 机型替换。
- 旧 rootfs1 实验目录按原样归档在 `_scratch/wsl-local/rootfs1.tar`，含客机设备节点。当前基线不需要展开它。历史修改 rootfs1 的实验脚本不属于此处的启动入口。
- 迁移校验、旧版文件和旧 Git 备份从项目父目录归入 `_scratch/wsl-local/migration/`。旧说明里的迁移路径仅作历史记录。不要重新运行清理脚本。
- `lumix-exp1` 的双向 Git 工作树引用已修复到本工作区内的 `lumix-s5-v29-firmware`，原提交保持 e95fb4d。原厂主线仍在项目根目录。
