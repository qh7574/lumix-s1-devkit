"""Regression for actual35's sealed CPU/VFP prelude before v11 bootstrap."""
from pathlib import Path
import importlib.util
import json
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
V11 = ROOT / '_scratch/boot-baseline-20261210-task294-command05-v11'
sys.path.insert(0, str(V11))
import launcher_span_v11 as span


def repair(source):
    path = Path(__file__).with_name('launcher_cpu_vfp_prelude.py')
    spec = importlib.util.spec_from_file_location('_cpu_vfp_launcher_repair', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.transform_with_cpu_vfp_prelude(source, span.transform_launcher, root=ROOT)


def expected_prelude():
    tools = ROOT / '_scratch/boot-baseline-20261206-cpu-vfp-v1/cpu_vfp_tools.py'
    return (f'import sys\nsys.path[:0]=[{str(tools.parent)!r},{str(ROOT / "_scratch")!r}]\n'
            'import hashlib\nfrom pathlib import Path\n'
            f'assert hashlib.sha256(Path({str(tools)!r}).read_bytes()).hexdigest()=='
            "'4b2edd4e88a98db92ecd3dacfed3359bf97c4563a45167090b7c213ab690362b'\n"
            'from cpu_vfp_tools import install_rsp_policy\ninstall_rsp_policy()\n')


def configured_launcher():
    harness = ROOT / '_scratch/qemu_harness'
    sys.path.insert(0, str(harness))
    import s1_strict_startup as strict
    original = strict.configure_launcher
    path = ROOT / '_scratch/pcie-axi-repair-20261205-01/launch-original-task275-chain.py'
    spec = importlib.util.spec_from_file_location('_launcher_task275_fixture', path)
    module = importlib.util.module_from_spec(spec)
    try:
        # Real historical native tap insertion; do not call the one-shot main.
        spec.loader.exec_module(module)
        source = (ROOT / '_scratch/main-boot-20261204-05/launcher.py').read_text()
        body = module.configure_with_native_init(source, Path('/tmp/qemu'), None, Path('/tmp/guest'))
    finally:
        strict.configure_launcher = original
    return expected_prelude() + body


class CpuVfpPreludeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = configured_launcher()

    def test_attested_policy_runs_after_bootstrap_and_before_qarm(self):
        try:
            code = repair(self.source)
        except ValueError as error:
            self.fail(f'actual35 sealed CPU/VFP prelude was rejected: {error}')
        compile(code, '<repaired-offline-launcher>', 'exec')
        self.assertEqual(code.count(span.BOOTSTRAP_SENTINEL), 1)
        self.assertEqual(code.count(expected_prelude()), 1)
        self.assertEqual(code.count(span.SENTINEL), 1)
        self.assertEqual(code.count(span.FINALIZE_SENTINEL), 1)
        self.assertLess(code.index(span.BOOTSTRAP_SENTINEL), code.index(expected_prelude()))
        self.assertLess(code.index('install_rsp_policy()'), code.index('from qarm import'))
        # Compile the generated code without executing the guest/controller body.
        header = code[:code.index(span.BOOTSTRAP_ANCHOR)]
        self.assertIn('install_rsp_policy()', header)
        self.assertTrue(header.startswith(span.BOOTSTRAP_SENTINEL))

    def test_original_launcher_and_budget_code_are_byte_preserved(self):
        try:
            code = repair(self.source)
        except ValueError as error:
            self.fail(f'cannot verify round trip before prelude fix: {error}')
        restored = code.replace(span.bootstrap_code(), '', 1)
        restored = restored.replace(span.installation_code(), '', 1)
        restored = restored.replace(span.finalization_code(), '', 1)
        restored = restored.replace(span.COMMAND_CODE, span.COMMAND_ANCHOR, 1)
        self.assertEqual(restored, self.source)

    def test_bare_original_launcher_keeps_original_transform(self):
        core = self.source[len(expected_prelude()):]
        self.assertEqual(repair(core), span.transform_launcher(core))

    def test_full_strict_owner_chain_before_and_after_repair(self):
        probe = Path(__file__).with_name('probe_launcher_composition.py')
        observations = []
        for args in ([], ['--repaired']):
            result = subprocess.run([sys.executable, '-B', str(probe), *args],
                                    cwd=ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            observed = json.loads(result.stdout)
            self.assertEqual(observed['configure_calls'], 1)
            for key in ('bootstrap_count', 'insertion_count', 'finalization_count'):
                self.assertEqual(observed[key], 1)
            self.assertFalse(observed['starts_with_bootstrap_anchor'])
            observations.append(observed)
        self.assertEqual(observations[0]['result'], 'rejected')
        self.assertIn('anchors missing, duplicated or consumed', observations[0]['error'])
        self.assertEqual(observations[1]['result'], 'accepted')
        self.assertEqual(observations[0]['configured_sha256'], observations[1]['configured_sha256'])

    def test_unknown_prefix_is_rejected(self):
        with self.assertRaises(ValueError):
            repair('print("unexpected code")\n' + self.source)

    def test_changed_policy_digest_is_rejected(self):
        changed = self.source.replace('4b2edd4e88a98db9', '0b2edd4e88a98db9', 1)
        with self.assertRaises(ValueError):
            repair(changed)

    def test_duplicate_policy_prelude_is_rejected(self):
        with self.assertRaises(ValueError):
            repair(expected_prelude() + self.source)

    def test_consumed_launcher_cannot_be_transformed_twice(self):
        try:
            code = repair(self.source)
        except ValueError as error:
            self.fail(f'first transformation must succeed: {error}')
        with self.assertRaises(ValueError):
            repair(code)

    def test_missing_native_anchor_stays_rejected(self):
        with self.assertRaises(ValueError):
            repair(self.source.replace(span.ANCHOR, '', 1))


if __name__ == '__main__':
    unittest.main(verbosity=2)
