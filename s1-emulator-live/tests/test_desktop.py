"""Offline UI-only checks. No GTK display, VM, device build or Guest writes."""
import json
from pathlib import Path
import queue
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desktop import Window
from session import LiveSession
from ui_evidence import selection_mask
import ui_runtime as runtime


class RuntimeTests(unittest.TestCase):
    def test_intention_present_before_lock_and_removed_on_busy(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(runtime, 'COORD', Path(tmp)):
            def busy(session):
                self.assertTrue((Path(tmp) / 'want-vm').is_file())
                raise BlockingIOError('busy')
            with patch.object(LiveSession, '_acquire', busy):
                with self.assertRaises(BlockingIOError):
                    runtime.UISession()._acquire()
            self.assertFalse((Path(tmp) / 'want-vm').exists())

    def test_intention_removed_on_success(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(runtime, 'COORD', Path(tmp)):
            with patch.object(LiveSession, '_acquire') as acquire:
                runtime.UISession()._acquire()
                acquire.assert_called_once()
            self.assertFalse((Path(tmp) / 'want-vm').exists())

    def test_pinned_build_mismatch_fails_before_parent_inputs(self):
        with patch.object(runtime, 'sha256', return_value='wrong'):
            with self.assertRaisesRegex(RuntimeError, 'build-016 identity mismatch'):
                runtime.verify_build()

    def test_trace_parser_only_tolerates_incomplete_concurrent_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            session = Mock(output=root)
            path = root / 'input-trace.jsonl'
            path.write_text('{"route":32}\n{"route":')
            self.assertEqual(runtime.trace_rows(session), [{'route': 32}])
            path.write_text('{"route":32}\ninvalid\n')
            with self.assertRaises(json.JSONDecodeError):
                runtime.trace_rows(session)

    def test_map_gate_rejects_busy_held_old_and_wrong_scene(self):
        row = dict(kind='filter', monotonic_ns=10, scene='db7000000002000000000000',
                   route=32, raw=0, logical=0, busy=[0, 0], mask=[0]*5, gate=[1, 0, 255, 0, 0, 0])
        self.assertTrue(runtime.map_ready(row, 9))
        self.assertFalse(runtime.map_ready(row, 10))
        for update in ({'busy': [1, 0]}, {'raw': 2}, {'logical': 2}, {'mask': [1]*5},
                       {'scene': 'other'}, {'gate': []}, {'kind': 'router'}, {'route': 1}):
            self.assertFalse(runtime.map_ready(dict(row, **update), 9))


class WindowTests(unittest.TestCase):
    def make_window(self):
        w = Window.__new__(Window)
        w.session = Mock()
        w.session.status.return_value = dict(state='running', error=None)
        w.pending, w.held, w.released_at = set(), set(), {}
        w.closing, w.focused, w.direction_ms = False, True, 1200
        w.done = queue.Queue()
        return w

    def test_input_disabled_on_unfocus_pause_fault_and_busy(self):
        w = self.make_window()
        self.assertTrue(w.can_key())
        w.focused = False
        self.assertFalse(w.can_key())
        w.focused = True
        w.pending.add('enter')
        self.assertFalse(w.can_key())
        w.pending.clear()
        for state, error in [('paused', None), ('running', 'unknown input')]:
            w.session.status.return_value = dict(state=state, error=error)
            self.assertFalse(w.can_key())

    def test_focus_loss_clears_held_and_releases(self):
        w = self.make_window()
        w.held.add(36)
        w.dispatch = Mock()
        self.assertFalse(w.focus(False))
        self.assertFalse(w.held)
        self.assertFalse(w.focused)
        w.dispatch.assert_called_once_with('release')

    def test_native_key_action_uses_successful_finite_pulses(self):
        for key, hold in [('enter', 3000), ('right', 1200)]:
            w = self.make_window()
            w.dispatch(key)
            action, result, reply = w.done.get(timeout=1)
            w.session.key.assert_called_once_with(key, hold_ms=hold)
            self.assertEqual(action, key)

    def test_repeated_or_busy_key_is_not_queued(self):
        w = self.make_window()
        w.pending.add('enter')
        reply = queue.Queue()
        w.dispatch('right', reply)
        self.assertIsInstance(reply.get_nowait(), RuntimeError)
        w.session.key.assert_not_called()

    def test_quit_stops_owned_session_even_while_key_pending(self):
        w = self.make_window()
        w.pending.add('enter')
        w.dispatch('quit')
        self.assertEqual(w.done.get(timeout=1)[0], 'quit')
        self.assertTrue(w.closing)
        w.session.stop.assert_called_once()

    def test_delete_event_does_not_destroy_window_before_cleanup(self):
        w = self.make_window()
        w.dispatch = Mock()
        self.assertTrue(w.request_close())
        w.dispatch.assert_called_once_with('quit')

    def test_same_physical_key_press_not_repeated(self):
        w = self.make_window()
        w.g = Mock()
        w.g.gdk_event_get_keyval.side_effect = lambda event, p: setattr(p._obj, 'value', 0xff0d)
        w.g.gdk_event_get_keycode.side_effect = lambda event, p: setattr(p._obj, 'value', 36)
        w.dispatch = Mock()
        w.keyboard(None, True)
        w.keyboard(None, True)
        w.dispatch.assert_called_once_with('enter')
        w.keyboard(None, False)
        w.keyboard(None, True)  # synthetic X11 release/press repeat
        self.assertEqual(w.dispatch.call_count, 1)
        w.held.clear()  # settled real release, normally handled by tick
        w.released_at.clear()
        w.keyboard(None, True)
        self.assertEqual(w.dispatch.call_count, 2)


class VisibleMaskTests(unittest.TestCase):
    def test_gray_text_and_footer_changes_do_not_count_as_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'image.png'
            image = Image.new('RGB', (1600, 1200))
            image.save(path)
            before = selection_mask(path)
            draw = ImageDraw.Draw(image)
            draw.rectangle((100, 100, 400, 400), fill='gray')
            draw.rectangle((100, 700, 400, 900), fill='cyan')
            image.save(path)
            self.assertEqual(before, selection_mask(path))
            draw.rectangle((100, 100, 200, 200), fill='cyan')
            image.save(path)
            self.assertGreater(sum(selection_mask(path)), 1000)

    def test_unexpected_image_dimensions_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'image.png'
            Image.new('RGB', (10, 10)).save(path)
            with self.assertRaises(ValueError):
                selection_mask(path)


if __name__ == '__main__':
    unittest.main()
