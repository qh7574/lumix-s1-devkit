"""Unit tests for Tier-1 safety diff guard against stock-10x and negative controls."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "s1-emulator/runner"))
import stock_coldboot_runner as runner
STOCK_10X = ROOT / "_scratch/s1-stock-coldboot"


class Tier1SafetyDiffTests(unittest.TestCase):
    def test_all_stock_10x_runs_zero_false_positives(self):
        for idx in range(1, 11):
            vm = STOCK_10X / f"stock-10x-r{idx:02d}/vm"
            if not vm.is_dir():
                self.skipTest(f"missing local stock-10x run {vm}")
            res = runner.audit_safety_diff(vm / "qemu-trace.log", vm / "qemu-stderr.log")
            self.assertTrue(res["clean"], f"False positive on stock-10x-r{idx:02d}: {res['alerts']}")

    def test_flags_new_unmodeled_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "trace.log").write_text("S5_RTOS_UNMODELED cpu=0 write addr=0x7f099998 size=4 value=0x1\n")
            (p / "stderr.log").write_text("")
            res = runner.audit_safety_diff(p / "trace.log", p / "stderr.log")
            self.assertFalse(res["clean"])
            self.assertIn("new_unmodeled_mmio_writes:1", res["alerts"])
            self.assertEqual(res["new_unmodeled_writes"], ["0x7f099998"])

    def test_flags_new_unmodeled_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "trace.log").write_text("S5_RTOS_UNMODELED cpu=0 read addr=0x7f09999c size=4 value=0x0\n")
            (p / "stderr.log").write_text("")
            res = runner.audit_safety_diff(p / "trace.log", p / "stderr.log")
            self.assertFalse(res["clean"])
            self.assertIn("new_unmodeled_mmio_reads:1", res["alerts"])

    def test_flags_eret_fix_t(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "trace.log").write_text("")
            (p / "stderr.log").write_text("[s1dbg] eret fix T @pc=00201234 hw=b510 spsr=00000013\n")
            res = runner.audit_safety_diff(p / "trace.log", p / "stderr.log")
            self.assertFalse(res["clean"])
            self.assertIn("eret_fix_t_triggered:1", res["alerts"])

    def test_flags_new_undef(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "trace.log").write_text("")
            (p / "stderr.log").write_text("[s1dbg] UNDEF pc=00334455 len=4\n")
            res = runner.audit_safety_diff(p / "trace.log", p / "stderr.log")
            self.assertFalse(res["clean"])
            self.assertIn("new_undef_pcs:1", res["alerts"])
            self.assertEqual(res["new_undef_pcs"], ["0x00334455"])

    def test_flags_unexpected_nand_program(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "trace.log").write_text("")
            (p / "stderr.log").write_text("s1nand: PROGRAM page=128 bytes=2080\n")
            res = runner.audit_safety_diff(p / "trace.log", p / "stderr.log")
            self.assertFalse(res["clean"])
            self.assertIn("unexpected_nand_program:1", res["alerts"])

            # Explicitly opting into NAND write allows it cleanly
            res_opt = runner.audit_safety_diff(p / "trace.log", p / "stderr.log", allow_nand_write=True)
            self.assertTrue(res_opt["clean"])


if __name__ == "__main__":
    unittest.main()
