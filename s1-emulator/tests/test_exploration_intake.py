"""Single-process, offline fixtures for exploration_intake; no subprocesses/VMs."""

import hashlib
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exploration_intake import IntakeError, PROJECT_ROOT, main, prepare


FIXTURE_ROOT = PROJECT_ROOT / "_scratch/s1-acceptance/exploration-intake-agent-b"


def dump(path, value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def profile(directory, profile_id="A", suffix="a", input_points=None, graphics=None):
    artifact = directory / (suffix + ".bin")
    artifact.write_bytes(("fixture-" + suffix).encode())
    record = {"path": artifact.name, "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest()}
    media = directory / (suffix + "-media.bin")
    media.write_bytes(("media-" + suffix).encode())
    media_record = {"path": media.name, "sha256": hashlib.sha256(media.read_bytes()).hexdigest(),
                    "origin": "published source"}
    disk = directory / (suffix + "-disk.bin")
    disk.write_bytes(("disk-" + suffix).encode())
    disk_record = {"path": disk.name, "sha256": hashlib.sha256(disk.read_bytes()).hexdigest(),
                   "origin": "fresh per run"}
    image = directory / (suffix + ".png")
    image.write_bytes(b"synthetic screenshot fixture")
    image_record = {"path": image.name, "sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
                    "interaction": "tap synthetic fixture", "observation": "synthetic pixel marker"}
    return {
        "profile_id": profile_id,
        "qemu": {"binary": record, "git_commit": "a" * 40,
                 "build": {"compiler": "fixture compiler", "flags": ["-O2"]}},
        "board": {"argv": ["qemu-system-arm", "-M", "fixture-board"]},
        "firmware": [record],
        "media": {"source": media_record,
                  "workdisk": {"source": disk_record, "derivation": "copy source afresh per trial"}},
        "input": {"configuration": {"device": "fixture pointer", "mapping": "fixture map"}},
        "timing": {"clock": "fixture clock", "duration_seconds": 1},
        "observations": {"graphics": graphics or ["frame marker A"],
                         "input": input_points or ["pointer response A"]},
        "reproduction": {"argv": ["qemu-system-arm", "-M", "fixture-board"]},
        "evidence": {"image_interaction": [image_record]},
        "authenticity_limits": ["synthetic local fixtures; no device authenticity claim"],
        "status": "PASS", "scope": "exploration",
    }


class ExplorationIntakeTests(unittest.TestCase):
    def setUp(self):
        FIXTURE_ROOT.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="case-", dir=FIXTURE_ROOT)
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write_profile(self, name="a.json", **kwargs):
        path = self.root / name
        dump(path, profile(self.root, **kwargs))
        return path.name

    def test_complete_single_profile_is_only_g6_preparation_and_pass_is_exploratory(self):
        a = self.write_profile()
        result = prepare(self.root, a)
        self.assertEqual(result["status"], "NOT_ADMITTED")
        self.assertEqual(result["formal_pass_count"], 0)
        self.assertTrue(result["G6"]["preparation_complete"])
        self.assertEqual(len(result["G6"]["rounds"]), 10)
        self.assertTrue(all(row["state"] == "NOT_RUN" for row in result["G6"]["rounds"]))
        self.assertEqual(result["profiles"]["A"]["exploratory_result_claims"]["status"], "PASS")

    def test_missing_fields_reported_without_admission(self):
        dump(self.root / "partial.json", {"profile_id": "partial"})
        result = prepare(self.root, "partial.json")
        self.assertGreater(len(result["missing_fields"]), 10)
        self.assertEqual(result["status"], "NOT_ADMITTED")
        self.assertFalse(result["G6"]["preparation_complete"])

    def test_optional_pointer_field_map_adapts_different_publication_shape(self):
        raw = profile(self.root)
        dump(self.root / "raw.json", {"report": raw})
        mapping = {"fields": {field: "/report/" + "/".join(field.split("."))
                               for field in (
                                   "profile_id", "qemu.binary", "qemu.git_commit", "qemu.build",
                                   "board.argv", "firmware", "media.source",
                                   "media.workdisk.source", "media.workdisk.derivation",
                                   "input.configuration", "timing", "observations.graphics",
                                   "observations.input", "reproduction.argv",
                                   "evidence.image_interaction", "authenticity_limits")}}
        dump(self.root / "map.json", mapping)
        result = prepare(self.root, "raw.json", "map.json")
        self.assertEqual(result["profiles"]["A"]["missing_fields"], [])
        self.assertTrue(result["G6"]["preparation_complete"])

    def test_g7_requires_distinct_profiles_and_graphics_input_points(self):
        self.write_profile("a.json", profile_id="A", suffix="a",
                           graphics=["frame marker A"], input_points=["pointer response A"])
        self.write_profile("b.json", profile_id="B", suffix="b",
                           graphics=["different frame marker B"], input_points=["different input response B"])
        result = prepare(self.root, "a.json", comparison="b.json")
        self.assertEqual(result["G7"]["sequence"], ["A", "B", "A"])
        self.assertTrue(result["G7"]["preparation_complete"])
        self.assertEqual(result["G7"]["runs"], [])
        self.assertEqual(result["formal_pass_count"], 0)

    def test_exploration_pass_cannot_be_promoted_to_formal_pass(self):
        a = profile(self.root)
        a["formal_result"] = "PASS"
        dump(self.root / "claim.json", a)
        with self.assertRaisesRegex(IntakeError, "formal admission"):
            prepare(self.root, "claim.json")

    def test_unscoped_acceptance_status_pass_is_rejected(self):
        a = profile(self.root)
        a["acceptance_status"] = "PASS"
        dump(self.root / "acceptance-status.json", a)
        with self.assertRaisesRegex(IntakeError, "formal admission"):
            prepare(self.root, "acceptance-status.json")

    def test_nested_and_scope_formal_pass_claims_are_rejected(self):
        for claim in ({"formal": ["PASS"]}, {"scope": "formal", "status": "PASS"},
                      {"formal_pass_count": 1}, {"complete_baseline_pass": True}):
            with self.subTest(claim=claim):
                a = profile(self.root)
                a.update(claim)
                dump(self.root / "claim.json", a)
                with self.assertRaisesRegex(IntakeError, "formal admission"):
                    prepare(self.root, "claim.json")

    def test_missing_artifact_path_is_a_missing_field(self):
        a = profile(self.root)
        a["qemu"]["binary"] = {"sha256": "a" * 64}
        dump(self.root / "partial-artifact.json", a)
        result = prepare(self.root, "partial-artifact.json")
        self.assertIn("qemu.binary.path", result["missing_fields"])

    def test_unresolved_pointer_unknown_target_and_duplicate_json_are_rejected(self):
        self.write_profile()
        for mapping in ({"fields": {"profile_id": "/absent"}},
                        {"declarations": {"qemu.execute": "anything"}}):
            dump(self.root / "map.json", mapping)
            with self.assertRaises(IntakeError):
                prepare(self.root, "a.json", "map.json")
        (self.root / "duplicate.json").write_text('{"profile_id":"A","profile_id":"B"}')
        with self.assertRaisesRegex(IntakeError, "duplicate JSON key"):
            prepare(self.root, "duplicate.json")

    def test_explicit_declarations_and_artifact_leaf_mapping(self):
        self.write_profile()
        dump(self.root / "raw.json", {"revision": "f" * 40, "filename": "a.bin",
                                     "digest": hashlib.sha256((self.root / "a.bin").read_bytes()).hexdigest()})
        dump(self.root / "map.json", {
            "fields": {"qemu.binary.path": "/filename", "qemu.binary.sha256": "/digest",
                       "qemu.git_commit": "/revision"},
            "declarations": {"profile_id": "declared A"}})
        result = prepare(self.root, "raw.json", "map.json")
        self.assertNotIn("qemu.binary", result["missing_fields"])
        self.assertEqual(result["profiles"]["A"]["configuration"]["profile_id"], "declared A")

    def test_hash_mismatch_is_rejected(self):
        a = profile(self.root)
        a["qemu"]["binary"]["sha256"] = "0" * 64
        dump(self.root / "bad-hash.json", a)
        with self.assertRaisesRegex(IntakeError, "SHA256 mismatch"):
            prepare(self.root, "bad-hash.json")

    def test_nontext_git_commit_is_rejected_without_type_error(self):
        a = profile(self.root)
        a["qemu"]["git_commit"] = 17
        dump(self.root / "bad-commit.json", a)
        with self.assertRaisesRegex(IntakeError, "qemu.git_commit must be nonempty text"):
            prepare(self.root, "bad-commit.json")

    def test_parent_traversal_and_external_paths_are_rejected(self):
        with self.assertRaisesRegex(IntakeError, "parent traversal"):
            prepare(self.root, "../outside.json")
        a = profile(self.root)
        a["qemu"]["binary"]["path"] = "/etc/passwd"
        dump(self.root / "external.json", a)
        with self.assertRaisesRegex(IntakeError, "outside project"):
            prepare(self.root, "external.json")

    def test_symlinked_publication_is_rejected(self):
        dump(self.root / "real.json", profile(self.root))
        os.symlink(self.root / "real.json", self.root / "linked.json")
        with self.assertRaisesRegex(IntakeError, "linked local file"):
            prepare(self.root, "linked.json")

    def test_symlinked_artifact_and_intermediate_directory_are_rejected(self):
        a = profile(self.root)
        os.symlink(self.root / "a.bin", self.root / "linked.bin")
        a["qemu"]["binary"]["path"] = "linked.bin"
        dump(self.root / "artifact-link.json", a)
        with self.assertRaisesRegex(IntakeError, "linked local file"):
            prepare(self.root, "artifact-link.json")
        directory = self.root / "real-dir"
        directory.mkdir()
        dump(directory / "empty.json", {})
        os.symlink(directory, self.root / "linked-dir")
        with self.assertRaisesRegex(IntakeError, "linked local file"):
            prepare(self.root, "linked-dir/empty.json")

    def test_relabeling_same_execution_or_observations_is_not_g7_ready(self):
        a = profile(self.root)
        b = json.loads(json.dumps(a))
        b["profile_id"] = "B"
        dump(self.root / "a.json", a)
        dump(self.root / "b.json", b)
        result = prepare(self.root, "a.json", comparison="b.json")
        self.assertFalse(result["G7"]["preparation_complete"])
        self.assertIn("independent_execution_configuration", result["G7"]["missing_fields"])
        self.assertIn("distinct_observation_points.graphics", result["G7"]["missing_fields"])

    def test_external_path_in_reproduction_argv_is_rejected_lexically(self):
        a = profile(self.root)
        a["reproduction"]["argv"] = ["qemu-system-arm", "-drive", "file=/outside/disk"]
        dump(self.root / "argv.json", a)
        with self.assertRaisesRegex(IntakeError, "outside project"):
            prepare(self.root, "argv.json")

    def test_project_argv_symlink_is_rejected(self):
        a = profile(self.root)
        os.symlink(self.root / "a.bin", self.root / "linked.bin")
        a["reproduction"]["argv"] = [str(self.root / "linked.bin")]
        dump(self.root / "argv-link.json", a)
        with self.assertRaisesRegex(IntakeError, "linked or nonlocal argv path"):
            prepare(self.root, "argv-link.json")

    def test_cli_emits_rejected_json_without_a_traceback(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = main(["--publication", "../outside.json"])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(stderr.getvalue())["status"], "REJECTED")

    def test_import_keeps_publication_and_artifact_bytes_unchanged(self):
        self.write_profile()
        before = {path.name: path.read_bytes() for path in self.root.iterdir()}
        prepare(self.root, "a.json")
        self.assertEqual(before, {path.name: path.read_bytes() for path in self.root.iterdir()})

    def test_does_not_execute_or_start_any_command(self):
        a = profile(self.root)
        a["board"]["argv"] = ["touch", "_scratch/SHOULD_NOT_EXIST"]
        dump(self.root / "no-exec.json", a)
        result = prepare(self.root, "no-exec.json")
        self.assertEqual(result["status"], "NOT_ADMITTED")
        self.assertFalse((PROJECT_ROOT / "_scratch/SHOULD_NOT_EXIST").exists())


if __name__ == "__main__":
    unittest.main()
