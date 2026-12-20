"""Standalone C-mock tests for the read-only live input trace header."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[2]
HARNESS = Path(__file__).resolve().parents[1] / "input_trace_harness.c"
SCRATCH = REPO / "_scratch" / "s1-live"


class InputTraceHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        SCRATCH.mkdir(parents=True, exist_ok=True)
        cls.build_dir = tempfile.TemporaryDirectory(prefix="input-trace-build-", dir=SCRATCH)
        cls.binary = Path(cls.build_dir.name) / "input_trace_harness"
        subprocess.run(
            ["cc", "-std=gnu11", "-Wall", "-Wextra", "-O0", str(HARNESS),
             "-o", str(cls.binary)],
            cwd=REPO,
            check=True,
            text=True,
            capture_output=True,
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.build_dir.cleanup()

    def run_case(self, mode: str, path: Path) -> list[str]:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_symlink() and not path.exists():
            path.touch(mode=0o600)
            path.chmod(0o600)
        env = os.environ.copy()
        env["S1_LIVE_INPUT_TRACE"] = str(path)
        result = subprocess.run(
            [str(self.binary), mode], cwd=REPO, env=env, check=True,
            text=True, capture_output=True,
        )
        self.assertEqual(result.stdout, "")
        if path.is_symlink():
            return []
        return path.read_text(encoding="utf-8").splitlines()

    def fresh_path(self, name: str) -> Path:
        return Path(self.build_dir.name) / name

    def test_valid_scan_filter_and_router_events_emit_json(self) -> None:
        lines = self.run_case("valid", self.fresh_path("valid.jsonl"))
        self.assertEqual(len(lines), 3)
        records = [json.loads(line) for line in lines]
        self.assertEqual([r["kind"] for r in records], ["scan", "filter", "router"])
        self.assertEqual([r["event"] for r in records], [100, 101, 102])
        self.assertEqual([r["seq"] for r in records], [1, 2, 3])
        self.assertTrue(all(r["schema"] == "s1-live-input-v1" for r in records))
        self.assertTrue(all(r["thumb"] == 1 for r in records))

    def test_code_identity_mismatch_fails_closed(self) -> None:
        lines = self.run_case("code_bad", self.fresh_path("code-bad.jsonl"))
        self.assertEqual(len(lines), 1)
        record = json.loads(lines[0])
        self.assertEqual(record["disabled"], 1)
        self.assertEqual(record["reason"], "program_identity")

    def test_cpu_thumb_and_ram_mapping_rejections_fail_closed(self) -> None:
        for mode, filename, reason in (
            ("cpu_bad", "cpu-bad.jsonl", "cpu_or_thumb"),
            ("thumb_bad", "thumb-bad.jsonl", "cpu_or_thumb"),
            ("ram_bad", "ram-bad.jsonl", "program_identity"),
        ):
            with self.subTest(mode=mode):
                lines = self.run_case(mode, self.fresh_path(filename))
                self.assertEqual(len(lines), 1)
                self.assertEqual(json.loads(lines[0])["reason"], reason)

    def test_rejects_symlink_without_touching_target(self) -> None:
        target = self.fresh_path("symlink-target.jsonl")
        target.write_text("keep\n", encoding="utf-8")
        target.chmod(0o600)
        link = self.fresh_path("trace-link.jsonl")
        link.symlink_to(target)
        self.assertEqual(self.run_case("valid", link), [])
        self.assertEqual(target.read_text(encoding="utf-8"), "keep\n")

    def test_rejects_nonempty_regular_file(self) -> None:
        path = self.fresh_path("nonempty.jsonl")
        path.write_text("already here\n", encoding="utf-8")
        path.chmod(0o600)
        self.assertEqual(self.run_case("valid", path), ["already here"])

    def test_rejects_wrong_mode_regular_file(self) -> None:
        path = self.fresh_path("wrong-mode.jsonl")
        path.touch(mode=0o644)
        path.chmod(0o644)
        self.assertEqual(self.run_case("valid", path), [])
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o644)

    def test_event_and_byte_limits_disable_trace_within_bounds(self) -> None:
        event_path = self.fresh_path("event-cap.jsonl")
        lines = self.run_case("event_cap", event_path)
        self.assertLessEqual(len(lines), 1024)
        self.assertLessEqual(event_path.stat().st_size, 512 * 1024)
        self.assertEqual(json.loads(lines[-1])["disabled"], 1)

        byte_path = self.fresh_path("byte-cap.jsonl")
        byte_lines = self.run_case("byte_cap", byte_path)
        self.assertEqual(len(byte_lines), 1)
        self.assertLessEqual(byte_path.stat().st_size, 512 * 1024)

    def test_maximum_32_bit_values_fit_json_line_buffer(self) -> None:
        path = self.fresh_path("worst-values.jsonl")
        lines = self.run_case("worst", path)
        self.assertEqual(len(lines), 1)
        self.assertLessEqual(len(lines[0].encode("utf-8")) + 1, 768)
        record = json.loads(lines[0])
        self.assertEqual(record["r0"], 0xFFFFFFFF)
        self.assertEqual(record["tick"], 0xFFFFFFFF)
        self.assertEqual(record["gate"], [0xFFFFFFFF] * 4 + [255, 255])


if __name__ == "__main__":
    unittest.main()
