import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpu080_strict_adapter as adapter


class GPU080StrictAdapterTests(unittest.TestCase):
    def test_case004_dispatcher_identity_distinguishes_reused_buffer_from_transaction(self):
        trace = json.loads(Path(
            "_scratch/s1-baseline-gpu080/case-004/guest/dfs-service-trace.json"
        ).read_text())
        result = adapter.adjudicate_dispatcher_requests(trace["events"])
        self.assertEqual(result["verdict"], "SAME_BUFFER_REUSED_AND_REWRITTEN")
        self.assertEqual(result["guest_address"], 0x8da80)
        self.assertTrue(result["transaction_identity_changed"])
        self.assertEqual(result["first"]["context"], (293, 141))
        self.assertEqual(result["second"]["context"], (30, 143))
        self.assertEqual(result["first"]["command"], 41)
        self.assertEqual(result["second"]["command"], 41)
        self.assertEqual(result["producer"], "unknown")

    def test_case004_causal_chain_is_guest_reentry_after_completion(self):
        base = Path("_scratch/s1-baseline-gpu080/case-004/guest")
        trace = json.loads((base / "dfs-service-trace.json").read_text())
        rpc = json.loads((base / "startup-evidence.json").read_text())
        ui = json.loads((base / "gpu080-ui-adapter.json").read_text())
        cause = adapter.adjudicate_request_cause(
            trace["events"], rpc, ui, (base / "controller.log").read_text())
        self.assertEqual(cause["classification"],
                         "GUEST_REENTRY_AFTER_COMPLETION_SERVICE_STATUS_5")
        self.assertTrue(cause["same_buffer_reused_and_rewritten"])
        self.assertTrue(cause["same_original_dispatcher_reentered"])
        self.assertEqual(cause["second_service_status_before"], 5)
        self.assertEqual(cause["second_op29_return"], 0xA007)
        self.assertEqual(cause["service_status_path"], "status_gt_2_returns_A007")
        self.assertTrue(cause["completion_notification"]["observed"])
        self.assertFalse(cause["strict_ui_gate_triggered_second_request"])

    def test_case004_strict_g2_and_closeout_remain_incomplete(self):
        base = Path("_scratch/s1-baseline-gpu080/case-004/guest")
        result = adapter.adjudicate_g2(
            json.loads((base / "strict-result.json").read_text()),
            json.loads((base / "startup-evidence.json").read_text()))
        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["reason"], "followup_service_busy_failure")
        self.assertEqual(result["transactions"], 2)
        association = result["request_association"]
        self.assertEqual(association["target"]["context"], [293, 141])
        self.assertEqual(association["target"]["status"], 0)
        self.assertEqual(association["target"]["verdict"], "PASS")
        self.assertEqual(association["followups"][0]["context"], [30, 143])
        self.assertEqual(association["followups"][0]["status"], 0xA007)
        self.assertEqual(association["followups"][0]["classification"],
                         "REAL_SERVICE_BUSY_FAILURE")
        cleanup = json.loads((base.parent / "adapter-cleanup.json").read_text())
        self.assertTrue(cleanup["quit"]["quit_accepted"])
        self.assertTrue(cleanup["quit"]["processes_gone"])
        self.assertEqual(cleanup["qmp_acknowledged"], "unknown")
        self.assertEqual(adapter._adjudicate_exit({
            "quit_accepted": cleanup["quit"]["quit_accepted"],
            "qmp_acknowledged": cleanup["qmp_acknowledged"],
            "processes_gone": cleanup["quit"]["processes_gone"]}),
            "INCONCLUSIVE:qmp_quit_ack_missing")

    def test_saved_case004_projection_is_bound_and_nonpass(self):
        result = adapter.adjudicate_saved_case(
            adapter.SCRATCH / "s1-baseline-gpu080/case-004")
        self.assertTrue(result["snapshot_owner_bound"])
        self.assertEqual(result["g2"]["verdict"], "INCOMPLETE")
        self.assertEqual(result["formal_pass_count"], 0)
        self.assertEqual(result["ui"]["input_edges"], [])
        self.assertEqual(result["owner_exit"], "INCONCLUSIVE:qmp_quit_ack_missing")

    def test_real_ui_pair_cannot_be_spliced_into_strict_case004(self):
        base = adapter.SCRATCH / "s1-baseline-gpu080/case-004"
        manifest = json.loads((base / "adapter-manifest.json").read_text())
        rpc = json.loads((base / "guest/startup-evidence.json").read_text())
        records = adapter.SCRATCH / "s1-explore/ui-records-20261219"
        for number in (282, 283):
            with self.subTest(case=number):
                profile = json.loads((records / f"explore-{number}.json").read_text())
                # Even identical QEMU/seed bytes and real UI do not identify a run.
                self.assertEqual(profile["qemu"]["binary"]["sha256"],
                                 manifest["runtime_qemu_sha256"])
                self.assertEqual(profile["media"]["source"]["sha256"],
                                 manifest["media"]["source_seed_sha256"])
                record = {"case_id": manifest["case_id"], "strict_rpc": rpc,
                          "ui_state": {"case_id": profile["profile_id"]}}
                self.assertEqual(adapter._adjudicate_case(record, manifest, True),
                                 "INCONCLUSIVE:cross_case_ui_artifact")
                self.assertFalse(profile["evidence"]["owner_exit"]["acknowledged"])
                self.assertEqual(adapter.adjudicate_g2(
                    json.loads((base / "guest/strict-result.json").read_text()), rpc
                )[
                    "reason"], "followup_service_busy_failure")

    def test_ui_seam_requires_target_identity_and_records_128_scan_contract(self):
        source = adapter._ui_code()
        self.assertIn("target_context", source)
        self.assertIn("REAL_SERVICE_BUSY_FAILURE", source)
        self.assertIn("for _gpu080_index in range(128)", source)
        self.assertIn("_gpu080_seen_ticks.add(_gpu080_sample['tick'])", source)
        self.assertIn("emu.step()", source)
        self.assertIn("_gpu080_wait_state(", source)
        self.assertIn("date saved", source)
        self.assertIn("MENU return to HUD", source)
        self.assertIn("OBSERVED_UI_FLOW_SAME_OWNER", source)
        self.assertNotIn("g2_strict_outcome'] != 'completed_success'", source)

    def test_rpc_tampered_response_transaction_is_rejected(self):
        base = Path("_scratch/s1-baseline-gpu080/case-004/guest")
        strict = json.loads((base / "strict-result.json").read_text())
        rpc = json.loads((base / "startup-evidence.json").read_text())
        for event in rpc["events"]:
            if event["kind"] == "response" and event["transaction"] == 2:
                event["transaction"] = 1
        self.assertEqual(adapter.adjudicate_g2(strict, rpc)["reason"],
                         "rpc_pairing_or_schema_invalid")

    def test_replay_rejects_filtered_or_fabricated_success(self):
        base = Path("_scratch/s1-baseline-gpu080/case-004/guest")
        strict = json.loads((base / "strict-result.json").read_text())
        original = json.loads((base / "startup-evidence.json").read_text())
        for mutation in ("drop_second_transaction", "fake_zero", "fake_success"):
            with self.subTest(mutation=mutation):
                rpc = copy.deepcopy(original)
                if mutation == "drop_second_transaction":
                    rpc["transactions"].pop()
                elif mutation == "fake_zero":
                    rpc["transactions"][1]["status"] = 0
                else:
                    rpc["outcome"] = "completed_success"
                self.assertEqual(adapter.adjudicate_g2(strict, rpc)["reason"],
                                 "rpc_pairing_or_schema_invalid")

    def test_dispatcher_repeated_snapshot_is_not_buffer_rewrite(self):
        event = json.loads(Path(
            "_scratch/s1-baseline-gpu080/case-004/guest/dfs-service-trace.json"
        ).read_text())["events"][0]
        self.assertEqual(adapter.adjudicate_dispatcher_requests([event, event])["verdict"],
                         "INCONCLUSIVE")
        damaged = copy.deepcopy(event)
        damaged["dispatcher_request"]["bytes"] = "00"
        self.assertEqual(adapter.adjudicate_dispatcher_requests([event, damaged])["reason"],
                         "dispatcher_snapshot_invalid")

    def test_pinned_gpu080_inputs_are_current(self):
        pins = adapter.validate_gpu080_inputs()
        self.assertEqual(pins["qemu_sha256"], adapter.GPU080_QEMU_SHA256)
        self.assertEqual(pins["receipt_sha256"], adapter.GPU080_RECEIPT_SHA256)
        self.assertTrue(pins["plugin_sha256"])

    def test_g2_qemu_does_not_export_gpu080_plugin_event_abi(self):
        with self.assertRaises(adapter.AdapterError):
            adapter.select_qemu("g2", {})

    def test_startup_inputs_are_added_before_guest_entry(self):
        original = Path("_scratch/main-boot-20261204-05/launcher.py").read_text()
        configured = adapter.configure_gpu080_startup(original)
        self.assertIn("s1-input-gpio-7f081c4c-bit4=1", configured)
        self.assertIn("s1-input-gpio-7f08103c-bit4=0", configured)
        self.assertIn('"lens-release-input-high"', configured)
        self.assertLess(configured.index("qom-set"), configured.index("print('LIVE_READY'"))
        compile(configured, "gpu080-adapter-launcher.py", "exec")

    def test_snapshot_cleanup_waits_for_strict_result_marker(self):
        import inspect
        source = inspect.getsource(adapter._watch_owner_and_quit)
        target_source = inspect.getsource(adapter._cleanup_target)
        self.assertTrue(adapter.is_owner_snapshot_request(json.loads(
            Path("_scratch/s1-baseline-gpu080/case-002/guest/requests/009.accepted").read_text())["code"]))
        target = adapter._cleanup_target(Path("_scratch/s1-baseline-gpu080/case-002"))
        self.assertIsNotNone(target)
        self.assertTrue(target["snapshot_present"])
        self.assertEqual(target["strict_result"]["last_sequence"], 9)
        self.assertIn("snapshot_matches_result", source)
        self.assertIn("strict-paused-state.json", target_source)
        self.assertNotIn("strict-owner.log", source)

    def test_cleanup_wait_exception_is_recorded_without_retry(self):
        class FailedWait:
            def join(self, timeout=None):
                raise RuntimeError("simulated wait failure")
            def is_alive(self):
                return True
        result = {}
        adapter._join_cleanup_thread(FailedWait(), result)
        self.assertEqual(result["wait_error"], "RuntimeError: simulated wait failure")

    def test_dfs_install_adds_read_only_service_state_capture(self):
        source = adapter.compose_dfs_install(lambda: (
            "from s1_dfs_trace import DfsTrace\n"
            "dfs_trace=DfsTrace(strict_trace,scratch/'s1_plain/30_rootfs1.bin')\n"
        ))
        compile(source, "gpu080-dfs-state-observer.py", "exec")
        self.assertIn("status_before", source)
        self.assertIn("0x8e51c + 0xbc * _gpu080_index + 0xb4", source)
        self.assertIn("_gpu080_dispatch_pc = 0x1c9e8", source)
        self.assertIn("dispatcher_request", source)
        self.assertIn("dispatcher_stack", source)
        self.assertIn("dfs_trace.startup.POINTS", source)
        self.assertIn("frame_bytes", source)
        self.assertIn("dfs_trace.startup.extra_observers[0x16cf8]", source)
        self.assertNotIn("qom-set", source)
        self.assertNotIn("write_mem", source)

    def test_observation_seam_is_inserted_once(self):
        source = "strict_deadline=time.monotonic()+7.0\nstrict_end_tick=word(0x26d6e2c)"
        result = adapter.compose_observation(source, 7)
        self.assertIn("same_rsp_runner", result)
        self.assertIn("strict_deadline=time.monotonic()+7.0", result)
        self.assertEqual(result.count("strict_deadline="), 1)
        self.assertEqual(result.count("strict_end_tick=word(0x26d6e2c)"), 1)

    def test_real_case002_observation_request_compiles_with_deadline_unchanged(self):
        accepted = json.loads(Path(
            "_scratch/s1-baseline-gpu080/case-002/guest/requests/008.accepted"
        ).read_text())["code"]
        self.assertNotIn("same_rsp_runner", accepted)
        composed = adapter.compose_observation(accepted, 45.0)
        self.assertEqual(composed.count("strict_deadline=time.monotonic()+45.0"), 1)
        compile(composed, "case002-request-008.py", "exec")

    def test_changed_strict_source_is_rejected(self):
        with self.assertRaises(adapter.AdapterError):
            adapter.compose_observation("strict_deadline=time.monotonic()+45.0\n"
                                        "strict_end_tick=word(0x26d6e2c)", 7)

    def test_negative_controls_fail_closed(self):
        result = adapter.negative_controls()
        self.assertEqual(result["missing_g2"], "INCONCLUSIVE:G2_missing_ui_not_admitted")
        self.assertEqual(result["cross_case_ui"], "INCONCLUSIVE:cross_case_ui_artifact")
        self.assertEqual(result["missing_quit_ack"], "INCONCLUSIVE:qmp_quit_ack_missing")

    def test_private_alias_is_project_bound(self):
        self.assertIn("/mnt/e/Project/S1/tools/s1_baseline",
                      adapter._private_alias(Path("tools/s1_baseline/gpu080_strict_adapter.py")))
        with self.assertRaises(adapter.AdapterError):
            adapter._private_alias(Path("/tmp/outside"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
