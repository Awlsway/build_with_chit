"""Opt-in feasibility adapter. Python retains all calculation/API ownership."""
import json
import shutil
import subprocess
from pathlib import Path
from .access import file_hash

ROOT = Path(__file__).resolve().parents[3]

def read_pair_via_helper(mis_path, lmis_path, mis_password='', lmis_password=''):
    __tracebackhide__ = True  # Pytest must not print credential-bearing arguments.
    input_root = (ROOT / '.private/inputs').resolve(strict=True)
    paths = [Path(value).resolve(strict=True) for value in (mis_path, lmis_path)]
    if any(not value.is_relative_to(input_root) or value.suffix.lower() != '.accdb' for value in paths):
        raise ValueError('Experiment requires private protected input copies')
    if paths[0] == paths[1]:
        raise ValueError('Distinct pair required')
    before = [file_hash(value) for value in paths]
    node = shutil.which('node')
    bundle = ROOT / 'adapters/access-node/dist/reader.cjs'
    if not node or not bundle.is_file():
        raise RuntimeError('Experimental helper runtime/build unavailable')
    config = {'inputRoot': str(input_root), 'misPath': str(paths[0]), 'lmisPath': str(paths[1]),
              'misPassword': mis_password, 'lmisPassword': lmis_password}
    try:
        run = subprocess.run([node, '--max-old-space-size=256', str(bundle)], input=json.dumps(config),
                             capture_output=True, text=True, encoding='utf8', timeout=30, cwd=ROOT)
        if run.returncode != 0 or len(run.stdout) > 32 * 1024 * 1024:
            raise RuntimeError('Experimental Access helper failed')
        result = json.loads(run.stdout)
        if not result.get('ok'):
            raise RuntimeError('Experimental Access helper failed')
        if [result['evidence'][name]['sha256'] for name in ('mis','lmis')] != before:
            raise RuntimeError('Helper input identity mismatch')
        return result['rows'], result['evidence']
    finally:
        if [file_hash(value) for value in paths] != before:
            raise RuntimeError('Protected input changed')
