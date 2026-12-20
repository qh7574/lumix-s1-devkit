"""Offline characterization of actual35's real strict-owner configure chain.

Only configure_launcher is reached. The owner effect boundary is replaced with
its real historical module import and a configure-only main. Popen is forbidden.
Run in a fresh process as __main__ for the historical import guard.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import sys


def probe(*, repaired):
    root = Path(__file__).resolve().parents[2]
    here = root / '_scratch/boot-baseline-20261210-task294-command05-v11'
    sys.path.insert(0, str(here))
    import candidate_v11 as candidate

    manifest = json.loads(candidate.MANIFEST.read_bytes())
    source = (root / '_scratch/main-boot-20261204-05/launcher.py').read_text()
    original_transform = candidate.launcher.transform_launcher
    observation = dict(mode='repaired' if repaired else 'baseline', configure_calls=0)

    def transform(configured):
        span = candidate.launcher
        observation.update(
            configure_calls=observation['configure_calls'] + 1,
            bootstrap_count=configured.count(span.BOOTSTRAP_ANCHOR),
            insertion_count=configured.count(span.ANCHOR),
            finalization_count=configured.count(span.FINALIZE_ANCHOR),
            starts_with_bootstrap_anchor=configured.startswith(span.BOOTSTRAP_ANCHOR),
            configured_sha256=hashlib.sha256(configured.encode()).hexdigest())
        if repaired:
            path = root / 's1-emulator/runner/launcher_cpu_vfp_prelude.py'
            spec = importlib.util.spec_from_file_location('_cpu_vfp_prelude_probe', path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            generated = module.transform_with_cpu_vfp_prelude(configured, original_transform, root=root)
        else:
            generated = original_transform(configured)
        compile(generated, '<offline-launcher>', 'exec')
        assert generated.index(span.BOOTSTRAP_SENTINEL) < generated.index('install_rsp_policy()') < generated.index('from qarm import')
        observation.update(result='accepted', generated_sha256=hashlib.sha256(generated.encode()).hexdigest())
        return generated

    def no_process(*args, **kwargs):
        raise AssertionError('offline probe must not start a process')

    def configure_only():
        extra = ['-drive', 'file=' + str(candidate.CASE / 'nvme.raw') + ',format=raw,if=none,id=s1strict',
                 '-device', 'nvme,drive=s1strict,serial=s1-original-axi-24,bus=dw-pcie,addr=0,x-msi=on']
        return candidate.strict.configure_launcher(source,
            Path(manifest['configuration']['argv_normalized'][0]), None, candidate.CASE / 'guest',
            None, extra, True, False, True)

    def owner_boundary(manifest_path, case, deadline):
        assert manifest_path == candidate.MANIFEST and case == candidate.CASE and deadline == 123
        path = root / '_scratch/pcie-axi-repair-20261205-01/launch-original-task275-chain.py'
        spec = importlib.util.spec_from_file_location('pinned_stock_diagnostic', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return candidate.strict.main()

    original_main = candidate.strict.main
    original_owner = candidate.owner._strict_owner
    original_popen = subprocess.Popen
    candidate.launcher.transform_launcher = transform
    candidate.strict.main = configure_only
    candidate.owner._strict_owner = owner_boundary
    subprocess.Popen = no_process
    try:
        candidate.strict_owner(123, manifest)
    except ValueError as error:
        if repaired:
            raise
        observation.update(result='rejected', error=str(error))
    finally:
        candidate.launcher.transform_launcher = original_transform
        candidate.strict.main = original_main
        candidate.owner._strict_owner = original_owner
        subprocess.Popen = original_popen
    assert observation['configure_calls'] == 1
    assert observation.get('result') == ('accepted' if repaired else 'rejected')
    return observation


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--repaired']):
        raise SystemExit('usage: probe_launcher_composition.py [--repaired]')
    print(json.dumps(probe(repaired=bool(sys.argv[1:])), indent=2))
