"""Read-only correlation of input, original scans and visible selection pixels.

The mask is a narrow, explicit image heuristic, not OCR or LCD verification.
Its first changed PNG must also be inspected; a different whole-frame SHA is
never accepted as a selection change. Times are host monotonic seconds.
"""
import argparse
import json
from pathlib import Path

from PIL import Image


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def selection_mask(path):
    with Image.open(path) as image:
        if image.size != (1600, 1200):
            raise ValueError('unexpected Guest PNG layout')
        # Only map area; exclude Set/time/daylight indicators and footer.
        pixels = image.convert('RGB').crop((70, 95, 950, 585)).getdata()
        return bytes(b > 150 and r < 80 for r, g, b in pixels)


def audit(case):
    case = Path(case)
    events = rows(case / 'events.jsonl')
    trace = rows(case / 'input-trace.jsonl')
    presses = [r for r in events if r['kind'] == 'input-level'
               and r.get('property') == 's1-direction-adc2-sample' and r.get('value') == 602]
    if len(presses) != 1:
        raise ValueError('expected exactly one RIGHT pulse')
    press = presses[0]['monotonic']
    requests = [r for r in events if r['kind'] == 'input-request' and r.get('key') == 'right']
    request = requests[0]['monotonic']
    levels = [r for r in events if r['kind'] == 'input-level' and r['monotonic'] > press
              and r.get('property') == 's1-direction-adc2-sample' and r.get('value') == 4095]
    release = levels[0]['monotonic']
    before = [r for r in events if r['kind'] == 'frame' and r['monotonic'] < request][-1]
    baseline_path = case / Path(before['evidence_png']).name
    mask = selection_mask(baseline_path)
    if sum(mask) < 1000:
        raise ValueError('baseline has no visible map highlight')
    before_scan = [r for r in trace if r.get('monotonic_ns', 0) / 1e9 < press and r.get('route') == 32][-1]
    index = before_scan['region_index']
    changed = [r for r in trace if r.get('monotonic_ns', 0) / 1e9 > press
               and r.get('route') == 32 and r.get('region_index') != index]
    if not changed:
        raise ValueError('no original scan selection transition')
    transition = changed[0]
    seen_press = next((r for r in trace if r.get('monotonic_ns', 0) / 1e9 > press
                       and r.get('raw') == 2 and r.get('route') == 32), None)
    seen_release = next((r for r in trace if r.get('monotonic_ns', 0) / 1e9 > release
                         and r.get('raw') == r.get('logical') == 0 and r.get('route') == 32
                         and r.get('kind') in ('scan', 'filter')), None)
    candidates = []
    for frame in events:
        if (frame['kind'] != 'frame' or not frame.get('evidence_png')
                or frame['producer_monotonic_ns'] < transition['monotonic_ns']):
            continue
        path = case / Path(frame['evidence_png']).name
        candidate = selection_mask(path)
        delta = sum(a != b for a, b in zip(mask, candidate))
        if sum(candidate) > 1000 and delta > 500:
            candidates.append(dict(frame=frame, png=str(path), highlight_changed_pixels=delta))
    if not candidates:
        raise ValueError('no corresponding visible map highlight change')
    first = candidates[0]
    frame = first['frame']
    presentation = next((r for r in events if r['kind'] == 'ui-present' and r['seq'] == frame['seq']), None)
    result = dict(case=case.name, formal_pass=False, lcd_ownership='unknown',
                  before_png=str(baseline_path), first_selection_change_png=first['png'],
                  highlight_changed_pixels=first['highlight_changed_pixels'],
                  region_before=index, region_after=transition['region_index'],
                  right_press_readback_monotonic=press, right_release_readback_monotonic=release,
                  right_original_press=seen_press, right_original_release=seen_release,
                  original_selection_transition=transition,
                  press_to_original_selection_ms=(transition['monotonic_ns']/1e9-press)*1000,
                  press_to_export_ms=(frame['producer_monotonic_ns']/1e9-press)*1000,
                  press_to_received_ms=(frame['received_monotonic']-press)*1000,
                  request_to_received_ms=(frame['received_monotonic']-request)*1000,
                  press_to_gtk_submit_ms=(presentation['submitted_to_gtk_monotonic']-press)*1000 if presentation else None,
                  first_changed_frame=frame,
                  timing_limit='readback-to-verified-export/host receipt/GTK submission, not physical LCD or compositor presentation; PNG requires visual inspection')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.case), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
