"""Offline tests for the frame integrity and input/lifecycle failure boundaries."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from session import LIVE_ROOT, LiveSession, FRAME_BYTES, MAILBOX_BYTES, mailbox_frame


class MailboxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.buffer = bytearray(MAILBOX_BYTES)
        cls.buffer[:8] = b'S1LIVE01'
        struct.pack_into('<6I', cls.buffer, 8, 1, 256, 1600, 1200, 6400, 1)
        struct.pack_into('<5Q', cls.buffer, 32, 0x88cbe800, 5, 2, FRAME_BYTES, 123456)
        cls.buffer[72:136] = hashlib.sha256(cls.buffer[256:]).hexdigest().encode()

    def test_stable_frame_and_duplicate_skip(self):
        result = mailbox_frame(self.buffer)
        self.assertEqual((result['seq'], result['batch'], len(result['raw'])), (2, 5, FRAME_BYTES))
        self.assertIsNone(mailbox_frame(self.buffer, 2))

    def test_odd_sequence_is_never_published(self):
        data = bytearray(self.buffer)
        struct.pack_into('<Q', data, 48, 3)
        self.assertIsNone(mailbox_frame(data))

    def test_corrupted_pixels_rejected(self):
        data = bytearray(self.buffer)
        data[1024] = 255
        with self.assertRaisesRegex(ValueError, 'SHA mismatch'):
            mailbox_frame(data)

    def test_unknown_layout_rejected(self):
        data = bytearray(self.buffer)
        struct.pack_into('<I', data, 24, 4096)
        with self.assertRaisesRegex(ValueError, 'layout'):
            mailbox_frame(data)


class InputTests(unittest.TestCase):
    def make_session(self):
        session = LiveSession('live-999')
        session.state = 'running'
        session.qmp = object()
        session._record = lambda *a, **k: None
        self.levels = []
        session._level = lambda prop, value: self.levels.append((prop, value))
        return session

    def test_center_releases_both_hardware_inputs(self):
        session = self.make_session()
        session.key('enter')
        self.assertEqual(self.levels, [('s1-center-key-released', False),
                                       ('s1-center-key-released', True),
                                       ('s1-direction-adc2-sample', 4095)])
        self.assertEqual(session.last_input['consumption'], 'not yet verified')

    def test_center_witness_is_recorded_before_and_after_pulse(self):
        session = self.make_session()
        states = iter((
            {'read_count': 4, 'read_count_while_pressed': 0,
             'set_epoch': 8, 'last_read_monotonic_ns': 100},
            {'read_count': 9, 'read_count_while_pressed': 3,
             'set_epoch': 10, 'last_read_monotonic_ns': 200},
        ))

        class WitnessQMP:
            def cmd(self, command, arguments):
                return json.dumps(next(states))

        session.qmp = WitnessQMP()
        session.key('enter')
        self.assertEqual(session.last_input['center_state_before']['read_count'], 4)
        self.assertEqual(session.last_input['center_state_after']['read_count_while_pressed'], 3)

    def test_duration_bounds_never_send_an_invalid_pulse(self):
        session = self.make_session()
        for value in (True, None, 159, 5001, 1000.0, '3000'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                session.key('enter', hold_ms=value)
        self.assertEqual(self.levels, [])

    def test_release_interrupts_long_pulse_before_its_deadline(self):
        session = self.make_session()
        pressed = threading.Event()
        result = []
        def level(prop, value):
            self.levels.append((prop, value))
            if value is False:
                pressed.set()
        session._level = level
        worker = threading.Thread(target=lambda: result.append(session.key('enter', hold_ms=5000)))
        worker.start()
        try:
            self.assertTrue(pressed.wait(1))
            session.release_inputs()
            worker.join(1)
            self.assertFalse(worker.is_alive(), 'release must wake the pulse while command lock is held')
        finally:
            session.release_inputs()
            worker.join(6)
        self.assertTrue(result[0]['cancelled'])
        self.assertTrue(result[0]['released'])
        self.assertLess(result[0]['measured_hold_ms'], 1000)
        self.assertEqual(self.levels[-2:], [('s1-center-key-released', True),
                                           ('s1-direction-adc2-sample', 4095)])

    def test_press_error_still_attempts_release_and_blocks_retry(self):
        session = self.make_session()
        def broken(prop, value):
            self.levels.append((prop, value))
            if value is False:
                raise RuntimeError('uncertain send')
        session._level = broken
        with self.assertRaisesRegex(RuntimeError, 'uncertain send'):
            session.key('enter')
        self.assertEqual(self.levels[-2:], [('s1-center-key-released', True),
                                           ('s1-direction-adc2-sample', 4095)])
        before = len(self.levels)
        with self.assertRaisesRegex(RuntimeError, 'not ready'):
            session.key('enter')
        self.assertEqual(len(self.levels), before)

    def test_lifecycle_actions_cancel_long_pulse_before_waiting_for_lock(self):
        for action in ('pause', 'stop'):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as directory:
                session = self.make_session()
                session.output = Path(directory)
                pressed = threading.Event()
                cancel_requested = threading.Event()
                result, errors = [], []
                cancel = session._cancel_input
                def request_cancel():
                    cancel()
                    cancel_requested.set()
                session._cancel_input = request_cancel
                def level(prop, value):
                    self.levels.append((prop, value))
                    if value is False:
                        pressed.set()
                session._level = level
                session._command = lambda *args: {'running': False}
                session._cleanup = session.release_inputs
                def pulse():
                    try:
                        result.append(session.key('enter', hold_ms=5000))
                    except Exception as error:
                        errors.append(error)
                worker = threading.Thread(target=pulse)
                worker.start()
                try:
                    self.assertTrue(pressed.wait(1))
                    lifecycle = threading.Thread(target=getattr(session, action))
                    lifecycle.start()
                    self.assertTrue(cancel_requested.wait(1))
                    worker.join(1)
                    lifecycle.join(1)
                    self.assertFalse(worker.is_alive(), 'lifecycle must cancel before acquiring lock')
                    self.assertFalse(lifecycle.is_alive())
                    self.assertFalse(errors)
                    self.assertTrue(result[0]['cancelled'])
                    self.assertLess(result[0]['measured_hold_ms'], 1000)
                    self.assertEqual(session.lifecycle_pending, 0)
                finally:
                    session.release_inputs()
                    worker.join(6)
                    lifecycle.join(6)

    def test_rejected_pause_leaves_no_blocker_for_resume(self):
        session = self.make_session()
        session.state = 'paused'
        with self.assertRaisesRegex(RuntimeError, 'not running'):
            session.pause()
        self.assertEqual(session.lifecycle_pending, 0)
        session._command = lambda *args: {'running': True}
        session.resume()
        session.key('enter')
        self.assertTrue(session.last_input['released'])

    def test_cancel_between_command_lock_and_event_registration_sends_no_press(self):
        session = self.make_session()
        acquired, proceed, cancelled = (threading.Event() for _ in range(3))
        lock = session.command_lock
        class PausingLock:
            def acquire(self, blocking=True):
                result = lock.acquire(blocking=blocking)
                if not blocking and result:
                    acquired.set()
                    if not proceed.wait(2):
                        raise RuntimeError('test barrier timed out')
                return result
            def release(self):
                lock.release()
            def __enter__(self):
                lock.acquire()
            def __exit__(self, *args):
                lock.release()
        session.command_lock = PausingLock()
        original_cancel = session._cancel_input
        def cancel(**kwargs):
            original_cancel(**kwargs)
            cancelled.set()
        session._cancel_input = cancel
        errors = []
        def pulse():
            try:
                session.key('enter', hold_ms=5000)
            except Exception as error:
                errors.append(str(error))
        worker = threading.Thread(target=pulse)
        worker.start()
        releaser = threading.Thread(target=session.release_inputs)
        try:
            self.assertTrue(acquired.wait(1))
            releaser.start()
            self.assertTrue(cancelled.wait(1))
        finally:
            proceed.set()
            worker.join(2)
            if releaser.ident:
                releaser.join(2)
        self.assertEqual(errors, ['input cancelled before press'])
        self.assertIsNone(session.error)
        self.assertNotIn(('s1-center-key-released', False), self.levels)

    def test_failed_center_release_still_attempts_adc_and_clears_active_event(self):
        session = self.make_session()
        def level(prop, value):
            self.levels.append((prop, value))
            if prop == 's1-center-key-released' and value is True:
                raise RuntimeError('readback unavailable')
        session._level = level
        with self.assertRaisesRegex(RuntimeError, 'release unconfirmed'):
            session.key('enter')
        self.assertIsNone(session.active_input_cancel)
        self.assertIn(('s1-direction-adc2-sample', 4095), self.levels)
        self.assertIn('input outcome unknown', session.error)

    def test_release_failure_blocks_later_input_even_outside_a_pulse(self):
        session = self.make_session()
        def level(prop, value):
            self.levels.append((prop, value))
            if value is True:
                raise RuntimeError('release readback unavailable')
        session._level = level
        with self.assertRaisesRegex(RuntimeError, 'release unconfirmed'):
            session.release_inputs()
        self.assertIn(('s1-direction-adc2-sample', 4095), self.levels)
        with self.assertRaisesRegex(RuntimeError, 'not ready'):
            session.key('enter')
        self.assertNotIn(('s1-center-key-released', False), self.levels)

    def test_observed_gpu_fault_closes_qmp_and_rejects_new_input_even_with_old_switch(self):
        LIVE_ROOT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='fault-test-', dir=LIVE_ROOT) as directory:
            session = self.make_session()
            session.output = Path(directory)
            vm = session.output / 'vm'
            vm.mkdir()
            (vm / 'qemu-trace.log').write_text('S1_GPU fault reject=0 failed=0 skipped=0\n')
            session.start_monotonic = time.monotonic()
            session.proc = Mock(returncode=0, pid=12345)
            session.proc.poll.return_value = None
            session.peer = Mock()
            qmp = Mock()
            session.qmp = qmp
            commands, records = [], []
            session._command = lambda name, args=None: commands.append(name)

            def record(kind, **fields):
                records.append(kind)
                if kind == 'fault':
                    # This is the interval before stop obtains the lifecycle
                    # lock: state still says running, but error must block keys.
                    self.assertEqual(session.state, 'running')
                    for key in ('enter', 'up', 'left', 'down', 'right'):
                        with self.assertRaisesRegex(RuntimeError, 'not ready'):
                            session.key(key)
                    self.assertEqual(self.levels, [])
            session._record = record
            with patch.dict('os.environ', {'S1_LIVE_KEEP_QMP_ON_FAULT': '1'}):
                session._observe()
            self.assertEqual(session.state, 'error')
            self.assertIn('GPU fault', session.error)
            self.assertEqual(commands, ['quit'])
            self.assertEqual(self.levels, [('s1-center-key-released', True),
                                           ('s1-direction-adc2-sample', 4095)])
            self.assertIsNone(session.qmp)
            self.assertIsNone(session.proc)
            qmp.close.assert_called_once()
            self.assertNotIn('fault-qmp-retained', records)
            self.assertTrue((session.output / 'exit.json').is_file())
            self.assertTrue((session.output / 'status.json').is_file())
            before = list(self.levels)
            for key in ('enter', 'up', 'left', 'down', 'right'):
                with self.assertRaisesRegex(RuntimeError, 'not ready'):
                    session.key(key)
            self.assertEqual(self.levels, before)

    def test_paused_input_does_not_send(self):
        session = self.make_session()
        session.state = 'paused'
        with self.assertRaisesRegex(RuntimeError, 'not ready'):
            session.key('right')
        self.assertEqual(self.levels, [])


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir=LIVE_ROOT)
        self.addCleanup(self.directory.cleanup)
        self.build = Path(self.directory.name)
        self.binary = self.build / 'qemu-system-arm'
        self.binary.write_bytes(b'test binary, never executed')
        self.plugin = self.build / 's1_gpu_events.so'
        self.plugin.write_bytes(b'test plugin, never loaded')
        self.original = self.build / 'original-plugin.so'
        self.original.write_bytes(b'pinned original plugin')
        self.pin = hashlib.sha256(self.original.read_bytes()).hexdigest()
        self.receipt = dict(variant='GPU051-live-display-001',
                            sha256=hashlib.sha256(self.binary.read_bytes()).hexdigest())

    def inputs(self):
        (self.build / 'build.json').write_text(json.dumps(self.receipt))
        with patch('session.PINS', {'plugin': (self.original, self.pin)}):
            return LiveSession(build_dir=self.build)._inputs()

    def trace(self):
        self.receipt.update(variant='GPU051-live-input-002', input_trace=dict(
            plugin=str(self.plugin),
            plugin_sha256=hashlib.sha256(self.plugin.read_bytes()).hexdigest(),
            guest_writes=False,
            events={'100': '0x002e35e4', '101': '0x002e1b1a', '102': '0x0049be76'}))

    def test_default_display_keeps_pinned_original_plugin(self):
        self.assertEqual(self.inputs()['plugin']['path'], str(self.original))

    def test_trace_selects_matching_independent_plugin(self):
        self.trace()
        self.assertEqual(self.inputs()['plugin']['path'], str(self.plugin))

    def test_trace_rejects_corrupt_plugin(self):
        self.trace()
        self.plugin.write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError, 'trace build mismatch'):
            self.inputs()

    def test_trace_rejects_inconsistent_recipe(self):
        for key, value in (('guest_writes', True), ('events', {}), ('plugin', str(self.original))):
            with self.subTest(key=key):
                self.trace()
                self.receipt['input_trace'][key] = value
                with self.assertRaisesRegex(RuntimeError, 'trace build mismatch'):
                    self.inputs()


class RecordTests(unittest.TestCase):
    def test_concurrent_records_match_disk_order_and_monotonic_timestamps(self):
        with tempfile.TemporaryDirectory() as directory:
            session = LiveSession('live-999')
            session.output = Path(directory)
            barrier = threading.Barrier(4)
            def record(kind):
                barrier.wait()
                for i in range(40):
                    session._record(kind, index=i)
            workers = [threading.Thread(target=record, args=(kind,))
                       for kind in ('frame', 'input-request', 'input-level', 'pause')]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(2)
                self.assertFalse(worker.is_alive())
            rows = [json.loads(line) for line in (session.output/'events.jsonl').read_text().splitlines()]
            self.assertEqual(rows, session.receipts)
            self.assertEqual(len(rows), 160)
            times = [row['monotonic'] for row in rows]
            self.assertEqual(times, sorted(times))


if __name__ == '__main__':
    unittest.main()
