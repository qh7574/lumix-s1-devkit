"""Compose the pinned inherited CPU/VFP policy after launcher authentication.

Used by a future fresh scope; consumed frozen launchers remain immutable.
"""
from pathlib import Path


_ORIGINAL_HEADER = 'import json,os,sys,time,traceback\n'
_CPU_TOOLS_SHA256 = '4b2edd4e88a98db92ecd3dacfed3359bf97c4563a45167090b7c213ab690362b'


def transform_with_cpu_vfp_prelude(source, transform, *, root):
    """Keep strict core validation while moving only the exact sealed prelude.

    ``transform`` authenticates and instruments the original launcher. Its
    bootstrap must run before the inherited policy's first local import; the
    policy must still run before the original launcher imports qarm.
    """
    tools = Path(root) / '_scratch/boot-baseline-20261206-cpu-vfp-v1/cpu_vfp_tools.py'
    prelude = (
        f'import sys\nsys.path[:0]=[{str(tools.parent)!r},{str(Path(root) / "_scratch")!r}]\n'
        'import hashlib\nfrom pathlib import Path\n'
        f'assert hashlib.sha256(Path({str(tools)!r}).read_bytes()).hexdigest()=='
        f'{_CPU_TOOLS_SHA256!r}\n'
        'from cpu_vfp_tools import install_rsp_policy\ninstall_rsp_policy()\n'
    )
    if not isinstance(source, str) or not source.startswith(prelude):
        # The original transform rejects unknown prefixes, malformed anchors,
        # and already consumed input; do not broaden its admission rules.
        return transform(source)
    core = source[len(prelude):]
    if source.count(prelude) != 1 or not core.startswith(_ORIGINAL_HEADER):
        raise ValueError('CPU/VFP prelude must occur once before the original launcher header')
    result = transform(core)
    if result.count(_ORIGINAL_HEADER) != 1:
        raise ValueError('transformed launcher must retain one original header')
    return result.replace(_ORIGINAL_HEADER, prelude + _ORIGINAL_HEADER, 1)
