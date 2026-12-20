"""One bounded native-window regression on a NEW independent build-016 disk.

python3 -B -m tools.s1_live.ui_regression
No device build/change, no automatic retry. If vm.lock is busy, exit and yield.
"""
import argparse
import json
import queue
import threading
import time

from desktop import Window
from session import save_json
from ui_evidence import audit
from ui_runtime import UISession, map_ready, note, trace_rows


def wait_for(session, predicate, seconds, description):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if session.error:
            raise RuntimeError(session.error)
        value = predicate()
        if value:
            return value
        time.sleep(.02)
    raise TimeoutError(description)


def run(direction_ms=1200):
    session = UISession(max_seconds=150)
    window = Window(session, direction_ms=direction_ms)
    result = {'formal_pass': False, 'device_changes': False, 'right_sent': False,
              'direction_ms': direction_ms, 'ui_image_meaning': 'existing GTK widget tree render, not compositor screen capture'}
    failure = []

    def driver():
        try:
            window.call('start')
            note(f'B持VM {session.case} GTK窗口回归：等待原厂prompt门。')
            def prompt():
                rows = trace_rows(session)
                row = rows[-1] if rows else {}
                return (session.frame_count and row.get('route') == 1
                        and row.get('scene') == '01100000000200003f020000'
                        and row.get('raw') == row.get('logical') == 0)
            wait_for(session, prompt, 90, 'prompt gate unavailable')
            result['prompt'] = window.call('screenshot')
            result['center'] = window.call('enter')
            release_ns = time.monotonic_ns()
            def gate():
                rows = trace_rows(session)
                row = rows[-1] if rows else {}
                return row if (map_ready(row, release_ns)
                    and time.monotonic_ns() - row['monotonic_ns'] < 500_000_000
                    and session.last_frame.get('batch', 0) > 20) else None
            result['gate'] = wait_for(session, gate, 8, 'fresh released map gate unavailable')
            result['before_right'] = window.call('screenshot')
            result['right'] = window.call('right')
            result['right_sent'] = True
            # Observe only, no second pulse or automatic resubmission.
            time.sleep(5)
            if session.error:
                raise RuntimeError(session.error)
            result['after_right'] = window.call('screenshot')
            result['window_running'] = window.call('capture')
            result['pause'] = window.call('pause')
            time.sleep(.6)  # Allow any in-flight host PNG encode to settle.
            seq = session.status()['frame'].get('seq')
            time.sleep(.6)
            result['paused_frame_stable'] = session.status()['frame'].get('seq') == seq
            result['paused_screenshot'] = window.call('screenshot')
            result['window_paused'] = window.call('capture')
            result['resume'] = window.call('resume')
            time.sleep(.5)
            result['window_resumed'] = window.call('capture')
            result['status'] = session.status()
            result['timing'] = audit(session.output)
            if not result['timing']['right_original_release']:
                raise RuntimeError('original scan release not observed')
            if not result['paused_frame_stable']:
                raise RuntimeError('paused frame did not settle')
            result['result'] = 'map_selection_and_lifecycle_observed'
        except Exception as error:
            result['error'] = f'{type(error).__name__}: {error}'
            failure.append(error)
        finally:
            if session.output.is_dir():
                save_json(session.output / 'ui-regression.json', result)
            try:
                result['exit_status'] = window.call('quit', timeout=25)
            except (Exception, queue.Empty) as error:
                failure.append(error)
                # Keep ownership in the same process; no unrelated PID control.
                window.jobs.put(('quit', None))

    thread = threading.Thread(target=driver, name='s1-ui-regression', daemon=True)
    thread.start()
    window.run(autostart=False)
    thread.join(timeout=2)
    if session.output.is_dir():
        result['final_status'] = session.status()
        result['window_drawn_frames'] = window.drawn_frames
        save_json(session.output / 'ui-regression.json', result)
    note(f'B已让出VM {session.case} GUI回归={result.get("result", result.get("error"))}; 证据={session.output}')
    summary = {key: result.get(key) for key in ('result', 'error', 'right_sent', 'timing')}
    summary['case'] = session.case
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return 1 if failure else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--direction-ms', type=int, choices=(500, 1200), default=1200)
    args = parser.parse_args()
    raise SystemExit(run(args.direction_ms))
