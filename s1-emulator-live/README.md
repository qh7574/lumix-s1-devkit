# s1-emulator-live — DC-S1 拟物风格实时浏览器控制台

基于 GPU080 固定版 QEMU 的本地回环实时交互控制台，在浏览器中呈现 1600×1200 实时 Guest 渲染画面与拟物风格 Panasonic Lumix DC-S1 全机身按键、拨盘与开关。

## 启动方式

在仓库根目录（Ubuntu-24.04 / WSL2）以普通用户运行：

```bash
# 1. 原厂 V2.40 固件实时模式（默认监听 http://127.0.0.1:8765）
python3 -B s1-emulator-live/server.py --port 8765

# 2. Stage-1 卡引导 + Stage-2 动态 Hook 与 .s1p 插件实时模式
python3 -B s1-emulator-live/server.py --port 8765 --stage2

# 3. 自定义 NAND backing image 与 FAT32 卡镜像
python3 -B s1-emulator-live/server.py --port 8765 --nand <path/to/nand.bin> --seed <path/to/card.raw>
```

随后在浏览器打开 `http://127.0.0.1:8765/`，点击 **启动** 创建独立 `live-NNN` 工作盘会话。

## 目录结构

- `server.py`：仅监听回环地址的 HTTP/API 后端（自动管理单 VM 锁与独立写时复制工作盘，支持 `--stage2`、`--nand`、`--seed`）。
- `web.html`：拟物风格 DC-S1 全机身前端（十字键、MENU/SET、BACK/返回、DISP、PLAY、Q、WB/ISO/曝光补偿、快门半按/全按、前后拨盘、模式拨盘、驱动拨盘、AF 模式、LOCK 拨杆、Fn 键与键盘快捷键映射）。
- `gpu080_session.py`：GPU080 实时 VM 会话驱动（帧流发布 SHA 核验、QOM 按键扫描注入、NVMe 存储统计、安全退出）。
- `desktop.py` / `session.py`：兼容保留的 WSLg GTK3 本地窗口客户端与会话基础组件。
- `tests/`：离线 HTTP、会话与按键契约单元测试（不启动 VM）。
- `legacy-gui/`：早期 Windows/Tk 桌面启动器归档（仅作历史参考）。
- `runtime/`（gitignored）：运行期 `live-NNN` 会话目录（工作盘、帧图与日志）。

## 离线单元测试

```bash
python3 -B -m unittest discover -s s1-emulator-live/tests -p 'test_*.py' -v
```

## 安全边界与约定

- 同一时间仅允许运行一台 QEMU 实例（遵守仓库共享 `vm.lock` 协议）；切勿用 `SIGKILL` 强杀，请通过页面 **停止** 或终端 `Ctrl+C` 干净退出。
- 页面展示的画面为 GPU080 完整发布且通过 SHA-256 校验的真实 Guest 渲染帧；不篡改 Guest 状态，不自动连接其他进程拥有的 VM。
