"""Build and execute the device lease's pure/mock controls without a VM."""
from pathlib import Path
import subprocess
import sys
import tempfile
import hashlib
import json
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from session import LIVE_ROOT


class CommandLeaseTests(unittest.TestCase):
    def test_actual_c_bounds_claim_and_negative_controls(self):
        LIVE_ROOT.mkdir(parents=True, exist_ok=True)
        source = (Path(__file__).resolve().parents[1] / 'command_lease_harness.c').resolve()
        with tempfile.TemporaryDirectory(prefix='command-lease-test-', dir=LIVE_ROOT) as directory:
            binary = Path(directory) / 'harness'
            subprocess.run(['cc', '-std=gnu11', '-Wall', '-Wextra', str(source), '-o', str(binary)],
                           check=True, capture_output=True, text=True)
            fixture = json.loads(source.with_name('command_structure_fixture.json').read_text())
            lane_paths = []
            for i, row in enumerate(fixture['lanes']):
                raw = bytes.fromhex(row['hex'])
                self.assertEqual(len(raw), row['bytes'])
                self.assertEqual(hashlib.sha256(raw).hexdigest(), row['sha256'])
                path = Path(directory) / f'lane{i}.bin'
                path.write_bytes(raw)
                lane_paths.append(str(path))
            result = subprocess.run([str(binary), *lane_paths], check=True,
                                    capture_output=True, text=True)
            self.assertIn('controls PASS', result.stdout)


if __name__ == '__main__':
    unittest.main()
