"""Offline pair20 regression controls; no VM or ignored case files required."""
from copy import deepcopy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from producer_compat import PIN_PAYLOAD_SHA, Witness, check, negative_controls, parse_trace
from session import LIVE_ROOT


# Complete 96-byte field excerpts from live-016 / live-017, in offset order.
# Payload digests below are recorded only for live-016; live-017 faulted first.
SUCCESS_WORDS = (
    '00000000 00020000 09b64800 89b64800 00015f60 00016010 '
    '00016010 00016010 0001600f 00004000 00004000 00000100 '
    '00010000 09be4800 89be4800 00004cf0 00005010 00005010 '
    '00005010 00004ffd 00004000 00004000 00000000 00000000'
)
REJECT_WORDS = (
    '00000000 00020000 09b64800 89b64800 00006650 00006700 '
    '00006700 00006700 000066fe 00004000 00004000 00000100 '
    '00010000 09be4800 89be4800 000054e0 000057c0 000057c0 '
    '000057c0 000057b1 00004000 00004000 00000000 00000000'
)
SUCCESS_SHA = '7e662981965a5b08ddf80022e181ac9adc3b293c5797de541635b50272a1bffc'
REJECT_SHA = '71326806a0e82e74928becd37d7835210098c8bef0fd5a125f149679147fa86a'


def witness(rejected=False):
    words = (REJECT_WORDS if rejected else SUCCESS_WORDS).split()
    commands = (
        dict(lane=0, dma=0x09B7E140 if rejected else 0x09BBC580,
             bytes=704, producer=0x09B64800, va=0x89B64800),
        dict(lane=1, dma=0x09BF9B80 if rejected else 0x09BF7BC0,
             bytes=2944 if rejected else 3200, producer=0x09BE4800, va=0x89BE4800),
    )
    return Witness({i * 4: int(word, 16) for i, word in enumerate(words)},
                   commands, (None, None) if rejected else PIN_PAYLOAD_SHA,
                   'live-017 excerpt' if rejected else 'live-016 excerpt')


def trace(w, tail=None):
    raw = b''.join(w.fields[i].to_bytes(4, 'little') for i in range(0, 96, 4))
    lines = [
        f'S1_GPU lane={c["lane"]} dma={c["dma"]:08x} n={c["bytes"]} '
        f'producer={c["producer"]:08x} va={c["va"]:08x}' for c in w.commands
    ]
    lines.append(f'S1_GPU producer-witness pair=20 sha={hashlib.sha256(raw).hexdigest()} bytes=96')
    lines.extend(f'S1_GPU producer-field pair=20 offset={i} value={w.fields[i]:08x}'
                 for i in range(0, 96, 4))
    if tail is None:
        tail = ''.join(f'S1_GPU input{i}={sha}\n' for i, sha in enumerate(w.payload_sha)
                       if sha is not None)
    return '\n'.join(lines) + '\n' + tail


class ProducerCompatTests(unittest.TestCase):
    def parse(self, text):
        LIVE_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='pair20-test-', dir=LIVE_ROOT) as directory:
            path = Path(directory) / 'trace.log'
            path.write_text(text)
            return parse_trace(path)

    def test_recorded_positive_and_rejected_fields(self):
        positive, rejected = check(witness()), check(witness(True))
        self.assertEqual(positive['fields_sha256'], SUCCESS_SHA)
        self.assertEqual(rejected['fields_sha256'], REJECT_SHA)
        self.assertTrue(positive['compatible'])
        self.assertTrue(rejected['structural_valid'])
        self.assertFalse(rejected['command_identity'])
        self.assertFalse(rejected['payload_available'])
        self.assertFalse(rejected['compatible'])
        self.assertTrue(negative_controls(witness(), witness(True))['negative_controls_pass'])

    def test_each_fixed_field_mutation_rejects_even_with_matching_payloads(self):
        from producer_compat import FIXED_FIELDS
        for offset in FIXED_FIELDS:
            with self.subTest(offset=offset):
                value = deepcopy(witness())
                value.fields[offset] ^= 1
                self.assertFalse(check(value)['structural_valid'])
                self.assertFalse(check(value)['compatible'])

    def test_cursor_mapping_and_length_mutations_fail_closed(self):
        for offset in (8, 12, 16, 20, 24, 28, 32, 52, 56, 60, 64, 68, 72, 76):
            with self.subTest(offset=offset):
                value = deepcopy(witness())
                # Move last-cursor fields beyond the command end, others by one word.
                value.fields[offset] += 0x1000 if offset in (32, 76) else 4
                self.assertFalse(check(value)['structural_valid'])
                self.assertFalse(check(value)['compatible'])
        for size in (-8, 0, 4, 131080):
            with self.subTest(size=size):
                value = deepcopy(witness())
                value.commands[0]['bytes'] = size
                self.assertFalse(check(value)['structural_valid'])

    def test_outside_dma_window_is_rejected(self):
        for address in (0x01FFFFFC, 0x0A3BE800, 0xFFFFFFFF):
            with self.subTest(address=address):
                value = deepcopy(witness())
                value.commands[0]['dma'] = address
                self.assertFalse(check(value)['structural_valid'])
                self.assertFalse(check(value)['compatible'])

    def test_payload_absence_or_wrong_identity_never_passes(self):
        for payload in ((None, None), (PIN_PAYLOAD_SHA[0], None),
                        ('0' * 64, PIN_PAYLOAD_SHA[1])):
            with self.subTest(payload=payload):
                value = witness()
                value.payload_sha = payload
                self.assertFalse(check(value)['compatible'])

    def test_parse_complete_recorded_excerpt(self):
        parsed = self.parse(trace(witness()))
        self.assertTrue(check(parsed)['compatible'])
        self.assertEqual(parsed.fields, witness().fields)

    def test_parser_cannot_borrow_payload_from_after_failure_or_next_batch(self):
        hashes = ''.join(f'S1_GPU input{i}={sha}\n' for i, sha in enumerate(PIN_PAYLOAD_SHA))
        boundaries = ('S1_GPU fault reject=0 failed=0 skipped=0',
                      'S1_GPU guard line=1033',
                      'S1_GPU G low=08cbe800 high=88cbe800 length=01700000',
                      'S1_GPU diag28 record=1 pair=21 gate=prepare guard=0')
        for boundary in boundaries:
            with self.subTest(boundary=boundary):
                parsed = self.parse(trace(witness(), boundary + '\n' + hashes))
                self.assertEqual(parsed.payload_sha, (None, None))
                self.assertFalse(check(parsed)['compatible'])

    def test_incomplete_duplicate_and_corrupted_fields_rejected(self):
        valid = trace(witness())
        line = 'S1_GPU producer-field pair=20 offset=20 value=00016010\n'
        for text in (valid.replace(line, ''), valid.replace(line, line + line),
                     valid.replace('offset=20 value=00016010', 'offset=20 value=00016014')):
            with self.subTest(text=text[:80]), self.assertRaises(ValueError):
                self.parse(text)


if __name__ == '__main__':
    unittest.main()
