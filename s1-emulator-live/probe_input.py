"""One bounded CENTER experiment on a new independent live disk; never retry.

python3 -B -m tools.s1_live.probe_input --hold-ms 5000
The output is development evidence. Inspect the pictures before claiming a page
transition; a changed SHA alone does not prove stock input consumption.
"""
from __future__ import annotations

import argparse
import json
import time

from session import BUILD, LiveSession, save_json


def run(hold_ms, build_dir=BUILD):
    session = LiveSession(max_seconds=180, build_dir=build_dir)
    try:
        print('START ' + json.dumps(session.start()), flush=True)
        first_deadline = time.monotonic() + 75
        while not session.frame_count and not session.error and time.monotonic() < first_deadline:
            time.sleep(.1)
        if not session.frame_count or session.error:
            raise RuntimeError('first frame unavailable: ' + str(session.error))
        # A quiet observation interval is a diagnostic choice, not a route-ready gate.
        time.sleep(10)
        protocol = dict(kind='DEVELOPMENT_EXPLORATION', case=session.case,
                        key='enter', hold_ms=hold_ms, settle_seconds=10,
                        observe_seconds=30, automatic_retries=0, formal_pass=False,
                        before=session.screenshot(), consumption='unverified')
        save_json(session.output/'input-protocol.json', protocol)
        print('BEFORE ' + json.dumps(session.status()), flush=True)
        result = session.key('enter', hold_ms=hold_ms)
        save_json(session.output/'input-result.json', result)
        print('RELEASED ' + json.dumps(result), flush=True)
        deadline = time.monotonic() + 30
        while not session.error and time.monotonic() < deadline:
            time.sleep(.25)
        save_json(session.output/'input-after.json', dict(after=session.screenshot(),
                  status=session.status(), consumption='requires image inspection', formal_pass=False))
        print('AFTER ' + json.dumps(session.status()), flush=True)
    finally:
        print('STOP ' + json.dumps(session.stop()), flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hold-ms', type=int, default=3000)
    parser.add_argument('--build-dir', default=BUILD)
    args = parser.parse_args(argv)
    if not 160 <= args.hold_ms <= 5000:
        parser.error('hold-ms must be 160..5000')
    run(args.hold_ms, args.build_dir)


if __name__ == '__main__':
    main()
