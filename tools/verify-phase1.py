"""Bounded developer verification, distinct from native Phase 1 acceptance."""
import hashlib
import importlib.metadata as metadata
import json
import os
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
os.environ['TZ'] = 'UTC'
results = {'phase1Complete': False, 'nativeWindowsAcceptance': 'pending', 'livePhoneAcceptance': 'pending'}
for name, command in [('tests', [sys.executable, '-m', 'pytest', '-c', 'backend/pytest.ini', 'backend/tests', '-q','--tb=short','--ignore=backend/tests/test_access_helper.py']), ('frontendBuild', ['node', 'tools/build-frontend.mjs'])]:
    started = time.perf_counter()
    run = subprocess.run(command, text=True, capture_output=True, encoding='utf8', errors='replace')
    results[name] = {'exitCode': run.returncode, 'elapsedSeconds': round(time.perf_counter() - started, 4), 'output': run.stdout + run.stderr}
    print(name, 'exit', run.returncode)

sys.path.insert(0, str(root / 'backend'))
from app.services.reach import calculate_reach
private_rows = root / '.private/inputs/reach-rows.json'
if private_rows.exists():
    rows = json.loads(private_rows.read_text(encoding='utf8'))
    tracemalloc.start()
    started = time.perf_counter()
    calculate_reach(rows)
    first = time.perf_counter() - started
    started = time.perf_counter()
    for _ in range(100):
        calculate_reach(rows)
    warm = (time.perf_counter() - started) / 100
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    results['timing'] = {'scope': 'selected Python calculation only, not Access/API/UI or process RSS', 'rows': len(rows), 'firstCallSeconds': first, 'warmMeanSeconds100Calls': warm, 'pythonTracemallocPeakBytes': peak}
results['runtime'] = {'python': sys.version, 'timezone': 'UTC', 'packages': {name: metadata.version(name) for name in ['fastapi', 'uvicorn', 'pydantic', 'starlette', 'pyodbc', 'pytest', 'httpx']}}
try:
    results['runtime']['packages']['bcrypt'] = metadata.version('bcrypt')
except metadata.PackageNotFoundError:
    results['runtime']['packages']['bcrypt'] = 'missing: browser-security proof blocked'
reference = Path('D:/LAN')
paths = ['server/metrics-clinical.ts', 'server/targets.ts', 'src/components/ClinicalKPITab.tsx', 'src/index.css', 'docs/REBUILD_WITH_LOVE/03_Target_Architecture.md', 'docs/REBUILD_WITH_LOVE/04_Migration_Roadmap.md', 'resources/target.csv', 'resources/98formatKPI.csv']
results['referenceFiles'] = {name: hashlib.sha256((reference / name).read_bytes()).hexdigest() for name in paths}
results['inputs'] = {}
for name in ['MY6.accdb', 'LMY6.accdb']:
    original = hashlib.sha256((reference / 'database' / name).read_bytes()).hexdigest()
    copied = hashlib.sha256((root / '.private/inputs' / name).read_bytes()).hexdigest()
    results['inputs'][name] = {'referenceSha256': original, 'copySha256': copied, 'match': original == copied}
(root / 'docs/VERIFICATION_RESULT.json').write_text(json.dumps(results, indent=2), encoding='utf8')
print('Evidence saved in docs/VERIFICATION_RESULT.json; Phase 1 remains incomplete.')
raise SystemExit(1 if any(results[key]['exitCode'] for key in ('tests', 'frontendBuild')) else 0)
