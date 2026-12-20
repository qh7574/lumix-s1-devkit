"""Local WSLg GTK3 window, using installed shared libraries (no pip/sudo).

Run from the repository root: python3 -B -m tools.s1_live.desktop
Only UI/lifecycle calls into LiveSession; the completed build-016 is pinned.
"""
from __future__ import annotations

import argparse
import ctypes as C
import ctypes.util
import io
import queue
import threading
import time

from ui_runtime import UISession


class GTK:
    """Small typed GTK3 ABI surface; all widget calls stay on the main thread."""
    def __init__(self):
        self.callbacks = []
        self.libs = {}
        for name in ('gtk-3', 'gobject-2.0', 'glib-2.0', 'gdk-3', 'gdk_pixbuf-2.0', 'cairo'):
            lib = ctypes.util.find_library(name)
            if not lib:
                raise RuntimeError('missing installed GUI library: ' + name)
            self.libs[name] = C.CDLL(lib)
        p, i, s, u = C.c_void_p, C.c_int, C.c_char_p, C.c_uint
        definitions = {
            'gtk-3': {
                'gtk_init_check': (i, p, p), 'gtk_window_new': (p, i),
                'gtk_window_set_title': (None, p, s), 'gtk_window_set_default_size': (None, p, i, i),
                'gtk_container_add': (None, p, p), 'gtk_container_set_border_width': (None, p, u),
                'gtk_box_new': (p, i, i), 'gtk_box_pack_start': (None, p, p, i, i, u),
                'gtk_button_new_with_label': (p, s), 'gtk_label_new': (p, s),
                'gtk_label_set_text': (None, p, s), 'gtk_label_set_xalign': (None, p, C.c_float),
                'gtk_label_set_line_wrap': (None, p, i), 'gtk_image_new': (p,),
                'gtk_image_set_from_pixbuf': (None, p, p), 'gtk_widget_set_sensitive': (None, p, i),
                'gtk_widget_show_all': (None, p),
                'gtk_widget_destroy': (None, p), 'gtk_main': (None,), 'gtk_main_quit': (None,),
                'gtk_widget_set_can_focus': (None, p, i),
                'gtk_widget_draw': (None, p, p),
                'gtk_widget_get_allocated_width': (i, p),
                'gtk_widget_get_allocated_height': (i, p),
            },
            'gobject-2.0': {
                'g_signal_connect_data': (C.c_ulong, p, s, p, p, p, i),
                'g_object_unref': (None, p),
            },
            'glib-2.0': {'g_timeout_add': (u, u, p, p)},
            'cairo': {
                'cairo_image_surface_create': (p, i, i, i),
                'cairo_create': (p, p), 'cairo_destroy': (None, p),
                'cairo_surface_write_to_png': (i, p, s),
                'cairo_surface_destroy': (None, p),
            },
            'gdk-3': {
                'gdk_event_get_keyval': (i, p, C.POINTER(u)),
                'gdk_event_get_keycode': (i, p, C.POINTER(C.c_ushort)),
            },
            'gdk_pixbuf-2.0': {
                'gdk_pixbuf_new_from_data': (p, p, i, i, i, i, i, i, p, p),
            },
        }
        for lib, funcs in definitions.items():
            for name, (result, *args) in funcs.items():
                f = getattr(self.libs[lib], name)
                f.restype, f.argtypes = result, args
                setattr(self, name, f)
        if not self.gtk_init_check(None, None):
            raise RuntimeError('WSLg DISPLAY unavailable; run in the native WSL desktop session')

    def connect(self, widget, signal, handler, event=False):
        signature = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p, C.c_void_p) if event else C.CFUNCTYPE(None, C.c_void_p, C.c_void_p)
        def call(*args):
            try:
                return int(bool(handler(args[1]))) if event else handler()
            except Exception as error:
                print('GUI callback:', error, flush=True)
                return 1 if event else None
        cb = signature(call)
        self.callbacks.append(cb)
        self.g_signal_connect_data(widget, signal.encode(), cb, None, None, 0)

    def timer(self, handler):
        cb = C.CFUNCTYPE(C.c_int, C.c_void_p)(lambda _: handler())
        self.callbacks.append(cb)
        self.g_timeout_add(100, cb, None)


KEYS = {0xff0d: 'enter', 0xff51: 'left', 0xff52: 'up', 0xff53: 'right', 0xff54: 'down'}


class Window:
    def __init__(self, session=None, *, direction_ms=1200):
        if direction_ms not in (500, 1200):
            raise ValueError('direction_ms must be 500 or 1200')
        self.direction_ms = direction_ms
        self.g = GTK()
        self.session = session or UISession()
        self.jobs = queue.Queue()
        self.done = queue.Queue()
        self.pending = set()
        self.held = set()
        self.released_at = {}
        self.focused = True
        self.closing = False
        self.notice_text = f'Starting a fresh disk. Enter=CENTER 3s; arrows={direction_ms}ms. No auto-repeat.'
        self.last_identity = None
        self.pixbuf = self.pixels = None
        self.drawn_frames = []
        self.win = self.g.gtk_window_new(0)
        self.g.gtk_window_set_title(self.win, b'S1 live - stock firmware / build-016')
        self.g.gtk_window_set_default_size(self.win, 880, 840)
        self.g.gtk_container_set_border_width(self.win, 10)
        box = self.g.gtk_box_new(1, 7)
        self.g.gtk_container_add(self.win, box)
        self.status_label = self.label(box, 'S1 live / waiting for verified Guest surface')
        self.label(box, 'Guest GPU published surface; LCD ownership UNKNOWN. Development only, formal PASS=0.')
        row = self.g.gtk_box_new(0, 6)
        self.g.gtk_box_pack_start(box, row, 0, 0, 0)
        self.buttons = {}
        for action, text in [('start', 'New session'), ('pause', 'Pause'), ('resume', 'Resume'),
                             ('screenshot', 'Screenshot'), ('quit', 'Safe exit')]:
            self.button(row, action, text)
        self.image = self.g.gtk_image_new()
        self.g.gtk_box_pack_start(box, self.image, 1, 1, 0)
        row = self.g.gtk_box_new(0, 6)
        self.g.gtk_box_pack_start(box, row, 0, 0, 0)
        for key, text in [('left', 'Left'), ('up', 'Up'), ('enter', 'CENTER (3s)'), ('down', 'Down'), ('right', f'Right ({direction_ms}ms)')]:
            self.button(row, key, text)
        self.notice = self.label(box, self.notice_text)
        self.identity = self.label(box, 'No frame yet. Paused/faulted frames are retained and labelled stale.')
        self.g.connect(self.win, 'delete-event', lambda _: self.request_close(), event=True)
        self.g.connect(self.win, 'key-press-event', lambda event: self.keyboard(event, True), event=True)
        self.g.connect(self.win, 'key-release-event', lambda event: self.keyboard(event, False), event=True)
        self.g.connect(self.win, 'focus-out-event', lambda _: self.focus(False), event=True)
        self.g.connect(self.win, 'focus-in-event', lambda _: self.focus(True), event=True)
        self.g.connect(self.win, 'unmap-event', lambda _: self.focus(False), event=True)
        self.g.gtk_widget_show_all(self.win)
        self.g.timer(self.tick)

    def label(self, box, text):
        label = self.g.gtk_label_new(text.encode())
        self.g.gtk_label_set_xalign(label, 0)
        self.g.gtk_label_set_line_wrap(label, 1)
        self.g.gtk_box_pack_start(box, label, 0, 0, 0)
        return label

    def button(self, row, action, text):
        button = self.g.gtk_button_new_with_label(text.encode())
        self.g.gtk_widget_set_can_focus(button, 0)
        self.g.gtk_box_pack_start(row, button, 0, 0, 0)
        self.g.connect(button, 'clicked', lambda: self.dispatch(action))
        self.buttons[action] = button

    def can_key(self):
        s = self.session.status()
        return self.focused and not self.pending and not self.closing and s['state'] == 'running' and not s['error']

    def keyboard(self, event, pressed):
        value, code = C.c_uint(), C.c_ushort()
        self.g.gdk_event_get_keyval(event, C.byref(value))
        self.g.gdk_event_get_keycode(event, C.byref(code))
        key = KEYS.get(value.value)
        if not key:
            return False
        if not pressed:
            # X11 may synthesize release/press pairs for autorepeat. Defer
            # clearing briefly; a repeated press cancels it but never re-fires.
            self.released_at[code.value] = time.monotonic()
        else:
            self.released_at.pop(code.value, None)
            if code.value not in self.held:
                self.held.add(code.value)
                if self.can_key():
                    self.dispatch(key)
        return True

    def focus(self, focused):
        self.focused = focused
        if not focused:
            self.held.clear()
            self.released_at.clear()
            self.dispatch('release')
        return False

    def dispatch(self, action, reply=None):
        if action == 'quit':
            self.closing = True
        if (action in KEYS.values() and not self.can_key()) or action in self.pending:
            if reply:
                reply.put(RuntimeError('UI busy/unfocused; action not queued'))
            return
        self.pending.add(action)
        def work():
            try:
                if action in KEYS.values():
                    result = self.session.key(action, hold_ms=3000 if action == 'enter' else self.direction_ms)
                else:
                    method = {'quit': 'stop', 'release': 'release_inputs'}.get(action, action)
                    result = getattr(self.session, method)()
            except Exception as error:
                result = error
            self.done.put((action, result, reply))
        threading.Thread(target=work, name='s1-ui-' + action, daemon=True).start()

    def request_close(self):
        self.dispatch('quit')
        return True  # Keep GTK alive until the owned QEMU has actually exited.

    def call(self, action, timeout=110):
        """Bounded regression driver: use the very same main-thread UI actions."""
        reply = queue.Queue()
        self.jobs.put((action, reply))
        result = reply.get(timeout=timeout)
        if isinstance(result, Exception):
            raise result
        return result

    def capture(self):
        # WSLg/Wayland's compositor capture can return an all-black window.
        # Render the EXISTING widget tree, not a synthetic Guest frame. This
        # evidence is explicitly a widget render, not display presentation.
        surface = self.g.cairo_image_surface_create(0,
            self.g.gtk_widget_get_allocated_width(self.win),
            self.g.gtk_widget_get_allocated_height(self.win))
        context = self.g.cairo_create(surface)
        path = self.session.output / f'widget-render-{time.time_ns()}.png'
        try:
            self.g.gtk_widget_draw(self.win, context)
            if self.g.cairo_surface_write_to_png(surface, str(path).encode()) != 0:
                raise RuntimeError('GTK widget render failed')
        finally:
            self.g.cairo_destroy(context)
            self.g.cairo_surface_destroy(surface)
        return str(path)

    def draw(self, status):
        from PIL import Image
        identity = (status['case'], status['frame'].get('seq'))
        if not status['frame'] or identity == self.last_identity:
            return
        with self.session.frame_lock:
            data, frame = self.session.png_bytes, dict(self.session.last_frame)
        if not data:
            return
        image = Image.open(io.BytesIO(data)).convert('RGB')
        image.thumbnail((840, 630))
        pixels = C.create_string_buffer(image.tobytes())
        pixbuf = self.g.gdk_pixbuf_new_from_data(pixels, 0, 0, 8, image.width, image.height, image.width * 3, None, None)
        if not pixbuf:
            raise RuntimeError('GTK pixbuf creation failed')
        self.g.gtk_image_set_from_pixbuf(self.image, pixbuf)
        if self.pixbuf:
            self.g.g_object_unref(self.pixbuf)
        self.pixbuf, self.pixels = pixbuf, pixels
        self.last_identity = (status['case'], frame['seq'])
        row = dict(case=status['case'], seq=frame['seq'], batch=frame['batch'],
                   received_monotonic=frame['received_monotonic'],
                   submitted_to_gtk_monotonic=time.monotonic(), sha256=frame['sha256'])
        self.drawn_frames.append(row)
        self.session._record('ui-present', **row)

    def tick(self):
        try:
            for code, released in list(self.released_at.items()):
                if time.monotonic() - released > .08:
                    self.held.discard(code)
                    self.released_at.pop(code, None)
            while not self.jobs.empty():
                action, reply = self.jobs.get_nowait()
                if action == 'capture':
                    try:
                        reply.put(self.capture())
                    except Exception as error:
                        reply.put(error)
                else:
                    self.dispatch(action, reply)
            while not self.done.empty():
                action, result, reply = self.done.get_nowait()
                self.pending.discard(action)
                self.notice_text = f'{action}: {result}' if isinstance(result, Exception) else f'{action}: done'
                if action == 'screenshot' and isinstance(result, dict):
                    self.notice_text = 'Saved: ' + result['screenshot']
                if reply:
                    reply.put(result)
                if action == 'quit':
                    self.g.gtk_widget_destroy(self.win)
                    self.g.gtk_main_quit()
                    return 0
            s = self.session.status()
            self.draw(s)
            age = 'unknown' if s['frame_age_ms'] is None else f'{s["frame_age_ms"]:.0f} ms'
            stale = s['state'] != 'running' or bool(s['error']) or s['frame_age_ms'] is None or s['frame_age_ms'] > 2000
            self.g.gtk_label_set_text(self.status_label,
                f'{s["case"]} | {s["state"]} | frames={s["frame_count"]} | age={age} | {"RETAINED / STALE" if stale else "LIVE published surface"}'.encode())
            f = s['frame']
            text = f'build-016 | batch={f.get("batch")} seq={f.get("seq")} PA={f.get("pa")} | {s["effective_publication_fps"]:.2f} FPS\nSHA={f.get("sha256", "waiting")}\n{str(s["error"] or self.notice_text)[:240]}'
            self.g.gtk_label_set_text(self.identity, text.encode())
            self.g.gtk_label_set_text(self.notice, f'Enter: CENTER 3s | arrows: {self.direction_ms}ms | focus loss releases | no repeat | Safe exit waits for owned VM'.encode())
            for action, button in self.buttons.items():
                if action in KEYS.values():
                    allowed = self.can_key()
                else:
                    allowed = not self.closing and action not in self.pending and {
                        'start': s['state'] in ('idle', 'stopped', 'error') and not self.pending,
                        'pause': s['state'] == 'running', 'resume': s['state'] == 'paused',
                        'screenshot': bool(f), 'quit': True,
                    }[action]
                self.g.gtk_widget_set_sensitive(button, allowed)
            return 1
        except Exception as error:
            self.notice_text = 'GUI error: ' + str(error)
            print(self.notice_text, flush=True)
            self.request_close()
            return 1

    def run(self, autostart=True):
        if autostart:
            self.dispatch('start')
        try:
            self.g.gtk_main()
        finally:
            self.session.close()
            if self.pixbuf:
                self.g.g_object_unref(self.pixbuf)
                self.pixbuf = self.pixels = None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--direction-ms', type=int, choices=(500, 1200), default=1200,
                        help='finite direction pulse; 500ms can miss slow original scans')
    args = parser.parse_args(argv)
    try:
        Window(direction_ms=args.direction_ms).run()
    except (RuntimeError, OSError) as error:
        parser.exit(1, str(error) + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
