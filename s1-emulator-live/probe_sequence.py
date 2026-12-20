"""Bounded stock live sequence: natural released map gate, RIGHT, fresh frames.

Run: PYTHONPATH=. python3 -B -m tools.s1_live.probe_sequence --build-dir PATH
No retry and no input after a fault; every invocation uses a fresh disk/case.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import time

from session import LiveSession, ROOT, save_json

COORD = ROOT / '_scratch/s1-coordination/pi-dual/b'


def note(case, result, next_step, blocker='无', image='待生成'):
    (COORD / 'status.txt').write_text(
        f'{datetime.now().astimezone().isoformat()} case={case} 结果={result} '
        f'下一步={next_step} 阻塞={blocker} 截图={image}\n')


class OwnedSession(LiveSession):
    def _acquire(self):
        try:
            super()._acquire()
        finally:
            (COORD / 'want-vm').unlink(missing_ok=True)


def read_rows(session):
    p = session.output / 'input-trace.jsonl'
    out = []
    if p.is_file():
        for line in p.read_text().splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def ready(row, since_ns):
    gate = row.get('gate', [])
    return (row.get('kind') == 'filter' and row.get('monotonic_ns', 0) > since_ns
            and row.get('scene') == 'db7000000002000000000000'
            and row.get('route') == 32 and row.get('raw') == 0 and row.get('logical') == 0
            and row.get('busy') == [0, 0] and row.get('mask') == [0] * 5
            and len(gate) == 6 and gate[0] in (0, 1)
            and (gate[1] == 0 or gate[4] != 0 and gate[5] == 0)
            and gate[2] == 255 and gate[3] in (0, 1))


def run(build_dir, case=None, right_ms=1200):
    if not 1 <= right_ms <= 2000:
        raise ValueError('RIGHT hold must be 1..2000ms')
    s = OwnedSession(case, max_seconds=150, build_dir=build_dir)
    result = {'formal_pass': False, 'right_sent': False}
    note(case or 'new-live', '申请VM窗口', '内置非阻塞锁启动独立盘')
    (COORD / 'want-vm').write_text(datetime.now().astimezone().isoformat() + '\n')
    try:
        s.start()
        note(s.case, '独立盘启动', 'prompt门后CENTER，再等released地图门')
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline and not s.error:
            rows = read_rows(s)
            row = rows[-1] if rows else {}
            if (s.frame_count and row.get('route') == 1
                    and row.get('scene') == '01100000000200003f020000'
                    and row.get('raw') == row.get('logical') == 0):
                break
            time.sleep(.025)
        else:
            raise RuntimeError(f'prompt gate unavailable: {s.error}')
        result['prompt'] = s.screenshot()
        result['center'] = s.key('enter', hold_ms=3000)
        release_ns = time.monotonic_ns()
        deadline = time.monotonic() + 8
        sample = None
        while time.monotonic() < deadline and not s.error:
            rows = read_rows(s)
            # Select only the latest full boundary state; never an old ready
            # row preceding a more recent busy/modal transition.
            row = rows[-1] if rows else {}
            if (ready(row, release_ns) and time.monotonic_ns() - row['monotonic_ns'] < 500000000
                    and s.status().get('frame', {}).get('batch', 0) > 20):
                sample = row
                break
            time.sleep(.01)
        if sample is None or s.error:
            raise RuntimeError(f'released map gate unavailable: {s.error}')
        result['gate'] = sample
        result['before_right'] = s.screenshot()
        result['right'] = s.key('right', hold_ms=right_ms)
        result['right_sent'] = True
        note(s.case, f'released地图门成立，RIGHT{right_ms}ms已释放', '观察索引及后续真实帧',
             image=result['before_right']['screenshot'])
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and not s.error:
            time.sleep(.05)
        result['after_right'] = s.screenshot()
        result['trace'] = read_rows(s)
        result['status'] = s.status()
        save_json(s.output / 'sequence.json', result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
        return result
    except Exception as error:
        result['error'] = f'{type(error).__name__}: {error}'
        if s.output.is_dir():
            save_json(s.output / 'sequence.json', result)
        raise
    finally:
        try:
            if s.proc or s.output.is_dir():
                s.stop()
        finally:
            s.close()
            (COORD / 'want-vm').unlink(missing_ok=True)
            note(s.case, f'安全结束 right_sent={result["right_sent"]}', '核对lease/索引/前后帧并提交',
                 s.error or result.get('error', '无'), str(s.output / 'latest.png'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-dir', type=Path, required=True)
    parser.add_argument('--case')
    parser.add_argument('--right-ms', type=int, default=1200)
    args = parser.parse_args()
    run(args.build_dir, args.case, args.right_ms)
