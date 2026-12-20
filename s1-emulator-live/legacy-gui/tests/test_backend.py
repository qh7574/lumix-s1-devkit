"""Pure-logic tests; no QEMU process or build is started."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.s1_qemu_gui.backend import (
    CalibrationProfile,
    FirmwareMode,
    LaunchConfig,
    NandMode,
    SessionPaths,
    build_command,
    parse_pc,
    to_wsl_path,
)


class BackendLogicTests(unittest.TestCase):
    def test_parse_pc_uses_real_r15_field(self) -> None:
        self.assertEqual(parse_pc("R00=00000000 R15=7B1001EC PSR=000001D3"), 0x7B1001EC)
        self.assertIsNone(parse_pc("guest pc is not a QMP register line"))

    def test_windows_path_conversion_is_local(self) -> None:
        self.assertEqual(to_wsl_path(r"E:\Project\S1\blob.bin"), "/mnt/e/Project/S1/blob.bin")
        self.assertEqual(to_wsl_path("/root/s1/blob.bin"), "/root/s1/blob.bin")

    def test_natural_command_is_loader_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "_scratch/s1_plain").mkdir(parents=True)
            (root / "_scratch/qemu-rtos/nand/bootlayout").mkdir(parents=True)
            (root / "_scratch/s1_plain/00_loader1.bin").write_bytes(b"\0\0\0\0")
            (root / "_scratch/qemu-rtos/nand/bootlayout/s1-nand-bootlayout-l3p27.bin").write_bytes(b"NAND" * 528)
            cfg = LaunchConfig.defaults(root)
            paths = SessionPaths.create(root / "_scratch/s1-qemu-gui")
            argv, _env, metadata = build_command(cfg, paths, qmp_port=4555)
            self.assertEqual(cfg.smp, 4)
            self.assertIn("-device", argv)
            self.assertIn("addr=0x0,force-raw=on", " ".join(argv))
            self.assertNotIn("rtos_patchboot", " ".join(argv))
            self.assertTrue(metadata["natural_chain"])
            self.assertEqual(metadata["qmp_port"], 4555)

    def test_custom_loader_is_explicit_test_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fw = root / "diag.bin"
            fw.write_bytes(b"\x00\x00\x00\x00")
            cfg = LaunchConfig.defaults(root)
            cfg.firmware_mode = FirmwareMode.CUSTOM_TEST
            cfg.firmware_path = fw
            cfg.nand_mode = NandMode.NONE
            cfg.calibration = CalibrationProfile.ORIGINAL
            self.assertEqual(cfg.validate(), [])
            self.assertFalse(cfg.natural_chain)


if __name__ == "__main__":
    unittest.main()
