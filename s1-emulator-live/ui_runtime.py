"""UI-only coordination and the completed build-016 identity (no device edits)."""
from datetime import datetime
import json

from session import LIVE_ROOT, ROOT, LiveSession, sha256

BUILD = LIVE_ROOT / 'build-016'
COORD = ROOT / '_scratch/s1-coordination/pi-dual/b'
PINS = {
    'qemu-system-arm': '9a056827facf5d832115094bc012c705910f8bf9959309bfbc85cefdf59911cd',
    's1_gpu_events.so': 'c770e77897f79e666bbfa24f9b4efe29df1399bc759b2715c67fe7b1796c2b27',
    'build.json': 'fa1c1d526880db63dec1879a8394141ab6c04b5e21edb5944450641b72ea0f8b',
}


def note(text):
    COORD.mkdir(parents=True, exist_ok=True)
    (COORD / 'status.txt').write_text(datetime.now().astimezone().isoformat() + ' ' + text + '\n')


def verify_build():
    for name, expected in PINS.items():
        if sha256(BUILD / name) != expected:
            raise RuntimeError('completed build-016 identity mismatch: ' + name)
    receipt = json.loads((BUILD / 'build.json').read_text())
    if receipt.get('inputs_unchanged_after_build') is not True:
        raise RuntimeError('build-016 parent input receipt mismatch')


class UISession(LiveSession):
    def __init__(self, **kwargs):
        super().__init__(build_dir=BUILD, **kwargs)

    def _acquire(self):
        note('B申请VM：原生界面，build-016固定；锁忙即让出，不旁接A。')
        intention = COORD / 'want-vm'
        intention.write_text(datetime.now().astimezone().isoformat() + '\n')
        try:
            # The inherited NONBLOCK lock covers startup, owner and process
            # conflict checks, every input and confirmed process reclamation.
            super()._acquire()
        finally:
            intention.unlink(missing_ok=True)

    def _inputs(self):
        verify_build()
        return super()._inputs()

    def start(self):
        try:
            result = super().start()
            note(f'B持VM {self.case} 原生GUI运行；build-016，无设备修改。')
            return result
        except BaseException as error:
            note(f'B已让出VM：启动未完成 {type(error).__name__}: {error}')
            raise

    def stop(self, fault=False):
        result = super().stop(fault=fault)
        note(f'B已释放VM {self.case} state={self.state} error={self.error}; 界面证据={self.output}')
        return result


def trace_rows(session):
    path = session.output / 'input-trace.jsonl'
    rows = []
    if path.is_file():
        text = path.read_text()
        lines = text.splitlines()
        for index, line in enumerate(lines):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                # Do not skip a corrupt complete state and then accept an old
                # ready sample. Only the unfinished concurrent tail may wait.
                if index == len(lines) - 1 and not text.endswith('\n'):
                    break
                raise
    return rows


def map_ready(row, since_ns):
    gate = row.get('gate', [])
    return (row.get('kind') == 'filter' and row.get('monotonic_ns', 0) > since_ns
            and row.get('scene') == 'db7000000002000000000000'
            and row.get('route') == 32 and row.get('raw') == row.get('logical') == 0
            and row.get('busy') == [0, 0] and row.get('mask') == [0] * 5
            and len(gate) == 6 and gate[0] in (0, 1)
            and (gate[1] == 0 or gate[4] != 0 and gate[5] == 0)
            and gate[2] == 255 and gate[3] in (0, 1))
