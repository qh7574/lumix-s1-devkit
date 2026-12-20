"""Minimal Windows/Tk GUI for :mod:`backend`.

The UI exposes only host configuration and QMP controls.  The large status box
intentionally says that camera/frame output is not implemented; there is no fake
canvas or synthetic preview.
"""
from __future__ import annotations

import json
import queue
import threading
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from s1_qemu_framebuffer import FrameLayout, as_ppm

from .backend import (
    CalibrationProfile,
    FirmwareMode,
    LaunchConfig,
    NandMode,
    QemuSession,
    RuntimeSnapshot,
    SessionState,
)


class S1QemuApp:
    def __init__(self, root: tk.Tk, config: Optional[LaunchConfig] = None):
        self.root = root
        self.root.title("S1 QEMU 主机控制台（真实 QMP）")
        self.root.geometry("1120x760")
        self.config = config or LaunchConfig.defaults()
        self.session: Optional[QemuSession] = None
        self._poll_after: Optional[str] = None
        self._snapshot_queue: queue.Queue[RuntimeSnapshot] = queue.Queue()

        self.qemu_var = tk.StringVar(value=self.config.qemu_path)
        self.distro_var = tk.StringVar(value=self.config.wsl_distribution)
        self.firmware_mode_var = tk.StringVar(value=self.config.firmware_mode.value)
        self.firmware_var = tk.StringVar(value=str(self.config.firmware_path))
        self.address_var = tk.StringVar(value=f"0x{self.config.load_address:x}")
        self.nand_mode_var = tk.StringVar(value=self.config.nand_mode.value)
        self.nand_var = tk.StringVar(value=str(self.config.nand_path))
        self.cal_var = tk.StringVar(value=self.config.calibration.value)
        self.smp_var = tk.StringVar(value=str(self.config.smp))
        self.state_var = tk.StringVar(value="idle")
        self.qmp_var = tk.StringVar(value="QMP: disconnected")
        self.pc_var = tk.StringVar(value="PC: — (没有真实 QMP 读数)")
        self.phase_var = tk.StringVar(value="阶段: 未启动")
        self.warning_var = tk.StringVar(value="")

        self._ui_tasks = queue.Queue()
        self._main_thread = threading.current_thread()
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._schedule_poll()

    def _build(self) -> None:
        outer = ttk.Frame(self.root, padding=10)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(1, weight=1)
        outer.rowconfigure(5, weight=1)

        title = ttk.Label(outer, text="S1 QEMU 原生 NAND 链控制台", font=("Segoe UI", 16, "bold"))
        title.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
        ttk.Label(outer, textvariable=self.warning_var, foreground="#8a3b00", wraplength=1000).grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 8))

        host = ttk.LabelFrame(outer, text="主机 / WSL")
        host.grid(row=2, column=0, columnspan=3, sticky="ew", pady=4)
        host.columnconfigure(1, weight=1)
        self._entry(host, 0, "QEMU WSL 路径", self.qemu_var)
        self._entry(host, 1, "WSL 发行版", self.distro_var)
        self._entry(host, 2, "vCPU（原厂链默认 4；自定义诊断可用 1）", self.smp_var, width=8)

        fw = ttk.LabelFrame(outer, text="固件入口（不会写 guest RAM）")
        fw.grid(row=3, column=0, sticky="nsew", padx=(0, 5), pady=4)
        fw.columnconfigure(1, weight=1)
        ttk.Label(fw, text="入口").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        fw_combo = ttk.Combobox(fw, textvariable=self.firmware_mode_var, state="readonly", values=[m.value for m in FirmwareMode])
        fw_combo.grid(row=0, column=1, sticky="ew", padx=5, pady=3)
        fw_combo.bind("<<ComboboxSelected>>", lambda _event: self._firmware_mode_changed())
        self._entry(fw, 1, "固件文件", self.firmware_var)
        ttk.Button(fw, text="浏览", command=lambda: self._browse(self.firmware_var, "选择固件")).grid(row=1, column=2, padx=5)
        self._entry(fw, 2, "装载地址", self.address_var, width=12)
        self.firmware_note = ttk.Label(fw, text="natural-loader1：仅原始 loader1 @ 0x0，依赖 NAND。")
        self.firmware_note.grid(row=3, column=0, columnspan=3, sticky="w", padx=5, pady=(2, 5))

        nand = ttk.LabelFrame(outer, text="NAND 选择")
        nand.grid(row=3, column=1, sticky="nsew", padx=(0, 5), pady=4)
        nand.columnconfigure(1, weight=1)
        ttk.Label(nand, text="镜像").grid(row=0, column=0, sticky="w", padx=5, pady=3)
        nand_combo = ttk.Combobox(nand, textvariable=self.nand_mode_var, state="readonly", values=[m.value for m in NandMode])
        nand_combo.grid(row=0, column=1, sticky="ew", padx=5, pady=3)
        nand_combo.bind("<<ComboboxSelected>>", lambda _event: self._nand_mode_changed())
        self._entry(nand, 1, "镜像文件", self.nand_var)
        ttk.Button(nand, text="浏览", command=lambda: self._browse(self.nand_var, "选择 NAND 镜像")).grid(row=1, column=2, padx=5)
        ttk.Label(nand, text="默认：bootlayout/s1-nand-bootlayout-l3p27.bin（仅 loader1 预载）", wraplength=350).grid(row=2, column=0, columnspan=3, sticky="w", padx=5, pady=(2, 5))

        cal = ttk.LabelFrame(outer, text="校准 profile")
        cal.grid(row=3, column=2, sticky="nsew", pady=4)
        ttk.Radiobutton(cal, text="original（默认、非 fixture）", variable=self.cal_var, value=CalibrationProfile.ORIGINAL.value).pack(anchor="w", padx=8, pady=4)
        ttk.Radiobutton(cal, text="synthetic（显式 fixture）", variable=self.cal_var, value=CalibrationProfile.SYNTHETIC.value).pack(anchor="w", padx=8, pady=4)
        ttk.Label(cal, text="synthetic 只表示 opt-in 软件校准 fixture，不能称物理标定。", wraplength=230, foreground="#8a3b00").pack(anchor="w", padx=8, pady=(4, 7))

        controls = ttk.Frame(outer)
        controls.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(4, 8))
        self.start_btn = ttk.Button(controls, text="启动（暂停）", command=self.start)
        self.start_btn.pack(side="left", padx=(0, 6))
        self.pause_btn = ttk.Button(controls, text="暂停", command=self.pause, state="disabled")
        self.pause_btn.pack(side="left", padx=3)
        self.cont_btn = ttk.Button(controls, text="继续", command=self.resume, state="disabled")
        self.cont_btn.pack(side="left", padx=3)
        self.stop_btn = ttk.Button(controls, text="停止", command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=3)
        ttk.Button(controls, text="刷新 QMP", command=self.refresh).pack(side="left", padx=12)
        ttk.Button(controls, text="帧缓冲查看器", command=self.open_framebuffer).pack(side="left", padx=6)
        ttk.Label(controls, textvariable=self.state_var, font=("Segoe UI", 10, "bold")).pack(side="right", padx=5)

        status = ttk.LabelFrame(outer, text="真实状态（只读）")
        status.grid(row=5, column=0, columnspan=3, sticky="nsew")
        status.columnconfigure(1, weight=1)
        status.rowconfigure(3, weight=1)
        ttk.Label(status, text="阶段").grid(row=0, column=0, sticky="nw", padx=6, pady=4)
        ttk.Label(status, textvariable=self.phase_var).grid(row=0, column=1, sticky="nw", padx=6, pady=4)
        ttk.Label(status, text="QMP").grid(row=1, column=0, sticky="nw", padx=6, pady=4)
        ttk.Label(status, textvariable=self.qmp_var).grid(row=1, column=1, sticky="nw", padx=6, pady=4)
        ttk.Label(status, text="PC").grid(row=2, column=0, sticky="nw", padx=6, pady=4)
        ttk.Label(status, textvariable=self.pc_var).grid(row=2, column=1, sticky="nw", padx=6, pady=4)
        self.log_text = tk.Text(status, height=18, wrap="none", state="disabled", font=("Consolas", 9))
        self.log_text.grid(row=3, column=0, columnspan=2, sticky="nsew", padx=6, pady=5)
        scroll = ttk.Scrollbar(status, orient="vertical", command=self.log_text.yview)
        scroll.grid(row=3, column=2, sticky="ns", pady=5)
        self.log_text.configure(yscrollcommand=scroll.set)
        ttk.Label(status, text="相机 / GUI 帧：未实现。当前 S1 QEMU 无 native framebuffer/VNC/真实帧证据；本窗口不生成合成预览。", foreground="#8a3b00", wraplength=1000).grid(row=4, column=0, columnspan=3, sticky="w", padx=6, pady=(3, 6))
        self._firmware_mode_changed()
        self._nand_mode_changed()

    @staticmethod
    def _entry(parent: ttk.Widget, row: int, label: str, variable: tk.StringVar, width: int = 0) -> ttk.Entry:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=5, pady=3)
        entry = ttk.Entry(parent, textvariable=variable, width=width or 50)
        entry.grid(row=row, column=1, columnspan=1, sticky="ew", padx=5, pady=3)
        return entry

    @staticmethod
    def _browse(variable: tk.StringVar, title: str) -> None:
        selected = filedialog.askopenfilename(title=title)
        if selected:
            variable.set(selected)

    def _firmware_mode_changed(self) -> None:
        mode = self.firmware_mode_var.get()
        if mode == FirmwareMode.NATURAL_LOADER1.value:
            self.firmware_var.set(str(self.config.project_root / "_scratch" / "s1_plain" / "00_loader1.bin"))
            self.address_var.set("0x0")
            self.firmware_note.configure(text="natural-loader1：仅原始 loader1 @ 0x0，依赖 NAND；不预载 program、不写 guest-ready。")
        else:
            self.firmware_note.configure(text="custom-test：自定义原始二进制测试入口；UI 会报告 loaded bytes 与 QMP PC，不宣称自然执行。")

    def _nand_mode_changed(self) -> None:
        mode = self.nand_mode_var.get()
        if mode == NandMode.RELIABLE_LAYOUT.value:
            self.nand_var.set(str(self.config.project_root / "_scratch" / "qemu-rtos" / "nand" / "bootlayout" / "s1-nand-bootlayout-l3p27.bin"))
        elif mode == NandMode.STANDARD.value:
            self.nand_var.set(str(self.config.project_root / "_scratch" / "qemu-rtos" / "nand" / "s1-nand.bin"))

    def _make_config(self) -> LaunchConfig:
        try:
            address = int(self.address_var.get().strip(), 0)
            smp = int(self.smp_var.get().strip(), 0)
        except ValueError as exc:
            raise ValueError(f"地址/vCPU 格式错误：{exc}") from exc
        return LaunchConfig(
            qemu_path=self.qemu_var.get().strip(),
            wsl_distribution=self.distro_var.get().strip(),
            project_root=self.config.project_root,
            output_root=self.config.output_root,
            firmware_mode=FirmwareMode(self.firmware_mode_var.get()),
            firmware_path=Path(self.firmware_var.get().strip()),
            load_address=address,
            nand_mode=NandMode(self.nand_mode_var.get()),
            nand_path=Path(self.nand_var.get().strip()),
            calibration=CalibrationProfile(self.cal_var.get()),
            smp=smp,
        )

    def start(self) -> None:
        try:
            config = self._make_config()
            errors = config.validate()
            if errors:
                raise ValueError("\n".join(errors))
            self.session = QemuSession(config, self._queue_snapshot)
            self._set_warning(config)
            self._set_controls(active=True)
            self._append("starting: clean loader/NAND command; QEMU starts paused")
            threading.Thread(target=self._start_worker, daemon=True).start()
        except Exception as exc:
            messagebox.showerror("启动配置错误", str(exc))

    def _start_worker(self) -> None:
        if self.session:
            self.session.start()

    def _set_warning(self, config: LaunchConfig) -> None:
        if config.calibration is CalibrationProfile.SYNTHETIC:
            self.warning_var.set("synthetic profile 已显式启用：这是软件 fixture，不是物理相机校准，也不会生成真实帧。")
        elif config.firmware_mode is not FirmwareMode.NATURAL_LOADER1:
            self.warning_var.set("当前为测试入口：loaded bytes 与 QMP PC 可审计，但不能宣称自然 NAND 链或相机 GUI 已执行。")
        else:
            self.warning_var.set("自然入口：原始 loader1 @ 0x0 + 选定 NAND；不写 guest RAM/ready/PC。")

    def pause(self) -> None:
        self._call_session("pause")

    def resume(self) -> None:
        self._call_session("resume")

    def stop(self) -> None:
        self._call_session("stop")

    def refresh(self) -> None:
        self._call_session("refresh")

    def _call_session(self, method: str) -> None:
        session = self.session
        if not session:
            return
        def work() -> None:
            try:
                getattr(session, method)()
            except Exception as exc:
                self._append(f"{method}: {exc}")
        threading.Thread(target=work, daemon=True).start()

    def _set_controls(self, active: bool) -> None:
        self.start_btn.configure(state="disabled" if active else "normal")
        self.stop_btn.configure(state="normal" if active else "disabled")
        self.pause_btn.configure(state="normal" if active else "disabled")
        self.cont_btn.configure(state="normal" if active else "disabled")

    def _queue_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        self._snapshot_queue.put(snapshot)

    def _schedule_poll(self) -> None:
        self._poll_after = self.root.after(250, self._poll)

    def _poll(self) -> None:
        try:
            while True:
                self._ui_tasks.get_nowait()()
        except queue.Empty:
            pass
        try:
            while True:
                snap = self._snapshot_queue.get_nowait()
                self._render_snapshot(snap)
        except queue.Empty:
            pass
        if self.session and self.session.state in (SessionState.PAUSED, SessionState.RUNNING):
            # Poll from a worker so a slow QMP/HMP call never blocks Tk.
            if not getattr(self, "_refresh_busy", False):
                self._refresh_busy = True
                def refresh_worker() -> None:
                    try:
                        self.session.refresh() if self.session else None
                    finally:
                        self._refresh_busy = False
                threading.Thread(target=refresh_worker, daemon=True).start()
        self._schedule_poll()

    def _render_snapshot(self, snap: RuntimeSnapshot) -> None:
        self.state_var.set(snap.state.value)
        self.qmp_var.set(f"QMP: {'connected' if snap.qmp_connected else 'disconnected'}; status={snap.qmp_status or '—'}; process_rc={snap.process_returncode if snap.process_returncode is not None else '—'}")
        self.pc_var.set(f"PC: {('0x%08X' % snap.pc) if snap.pc is not None else '—'}  [QMP info registers]")
        self.phase_var.set("阶段: " + self._phase_for(snap))
        if snap.message:
            self._append(snap.message)
        if snap.stderr_tail:
            self._append_tail("--- qemu-stderr.log ---\n" + snap.stderr_tail)
        if snap.serial_tail:
            self._append_tail("--- serial.log ---\n" + snap.serial_tail)
        if snap.state in (SessionState.STOPPED, SessionState.EXITED, SessionState.ERROR):
            self._set_controls(active=False)

    @staticmethod
    def _phase_for(snap: RuntimeSnapshot) -> str:
        if snap.state is SessionState.STARTING:
            return "spawned → QMP handshake"
        if snap.state is SessionState.PAUSED and snap.qmp_connected:
            return "QMP connected / paused"
        if snap.state is SessionState.RUNNING:
            return "QMP running (real guest execution)"
        if snap.state is SessionState.STOPPED:
            return "stopped"
        if snap.state is SessionState.EXITED:
            return "QEMU exited"
        if snap.state is SessionState.ERROR:
            return "error"
        return snap.state.value

    def _append(self, text: str) -> None:
        if threading.current_thread() is not self._main_thread:
            self._ui_tasks.put(lambda value=text: self._append(value))
            return
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text.rstrip() + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _append_tail(self, text: str) -> None:
        # Keep the text widget bounded; logs remain complete on disk.
        self.log_text.configure(state="normal")
        current = self.log_text.get("1.0", "end-1c")
        if text.strip() and text.strip() not in current[-10000:]:
            self.log_text.insert("end", text[-10000:] + "\n")
            self.log_text.delete("1.0", "end-250l")
            self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def open_framebuffer(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("Guest RAM 帧缓冲 · 用户指定合同")
        window.geometry("760x600")
        window.columnconfigure(1, weight=1)
        note = "仅按你提供的 RAM 地址和格式读取实际 guest 像素。请先暂停 VM。这里不推测 S1 相机显示 ABI。"
        ttk.Label(window, text=note, wraplength=720).grid(row=0, column=0, columnspan=3, padx=12, pady=10, sticky="w")
        variables = {name: tk.StringVar() for name in ("address", "width", "height", "stride")}
        for row, (name, label) in enumerate((("address", "RAM 地址"), ("width", "宽度"), ("height", "高度"), ("stride", "行跨度 / 字节")), 1):
            self._entry(window, row, label, variables[name])
        pixel_format = tk.StringVar(value="RGB565LE")
        ttk.Label(window, text="像素格式").grid(row=5, column=0, padx=5, pady=3, sticky="w")
        ttk.Combobox(window, textvariable=pixel_format, state="readonly", values=("RGB565LE", "RGB888", "BGRX8888")).grid(row=5, column=1, sticky="ew", padx=5)
        status = tk.StringVar(value="未读取帧")
        image_label = ttk.Label(window, text="等待显式 RAM 布局")
        image_label.grid(row=8, column=0, columnspan=3, padx=12, pady=12)
        def preset():
            for key, value in {"address": "0x01000000", "width": "320", "height": "180", "stride": "640"}.items():
                variables[key].set(value)
            pixel_format.set("RGB565LE")
            status.set("已填入 tools/s1_qemu_frame_demo.S 的测试合同；不会自动装载或改写 guest")
        def capture():
            try:
                layout = FrameLayout(**{key: int(value.get(), 0) for key, value in variables.items()}, pixel_format=pixel_format.get())
                layout.validate()
                session = self.session
                if not session or session.state is not SessionState.PAUSED:
                    raise RuntimeError("请先启动并暂停 VM")
            except Exception as exc:
                messagebox.showerror("帧缓冲配置", str(exc), parent=window)
                return
            status.set("正在从 QEMU 读取 guest RAM…")
            def work():
                try:
                    raw = session.read_memory(layout.address, layout.byte_length)
                    ppm = as_ppm(raw, layout)
                    destination = session.paths.root / "framebuffer-view.ppm"
                    destination.write_bytes(ppm)
                    def show():
                        if window.winfo_exists():
                            image = tk.PhotoImage(data=ppm, format="PPM")
                            image_label.configure(image=image, text="")
                            image_label.image = image
                            status.set(f"实际 guest RAM：{layout.width} × {layout.height}，{len(raw)} 字节；已保存 {destination.name}")
                    self._ui_tasks.put(show)
                except Exception as exc:
                    self._ui_tasks.put(lambda error=str(exc): status.set("读取失败：" + error) if window.winfo_exists() else None)
            threading.Thread(target=work, daemon=True).start()
        buttons = ttk.Frame(window)
        buttons.grid(row=6, column=0, columnspan=3, sticky="w", padx=8, pady=8)
        ttk.Button(buttons, text="读取实际 guest 帧", command=capture).pack(side="left", padx=4)
        ttk.Button(buttons, text="填入诊断示例参数", command=preset).pack(side="left", padx=4)
        ttk.Label(window, textvariable=status, wraplength=720).grid(row=7, column=0, columnspan=3, sticky="w", padx=12)
        # Kept as explicit UI controls for a real Tk integration smoke test.
        window.frame_variables = variables
        window.frame_format = pixel_format
        window.capture_frame = capture
        window.apply_demo_contract = preset
        window.frame_image = image_label
        self.framebuffer_window = window

    def close(self) -> None:
        if self.session:
            try:
                self.session.close()
            except Exception:
                pass
        if self._poll_after:
            try:
                self.root.after_cancel(self._poll_after)
            except Exception:
                pass
        self.root.destroy()


def main() -> int:
    root = tk.Tk()
    S1QemuApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
