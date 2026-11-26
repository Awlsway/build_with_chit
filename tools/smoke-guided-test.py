"""Developer-only automatic launcher check; no browser or owner acceptance."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

root = Path(__file__).resolve().parents[1]
work = root/'.private/guided-smoke'/str(uuid.uuid4())
work.mkdir(parents=True)
shutil.copytree(root/'dist/KscPhase1Proof', work/'runtime')
shutil.copy2(root/'docs/PROOF_PACKAGE_MANIFEST.json', work)
tls = '--tls' in sys.argv
if tls:
    for name in ('proof-certificate.ps1', 'proof-trust.ps1'):
        shutil.copy2(root/'deployment'/name, work/name)
(work/'reports').mkdir()
# This stub allows exercising the harness in the restricted developer session.
# It is explicitly not target preflight evidence.
(work/'reports/NATIVE_PREFLIGHT_RESULT.json').write_text(json.dumps({
    'computer': os.environ.get('COMPUTERNAME'), 'allListedChecksPassed': True,
    'providerVersion': 'developer smoke stub; not native preflight evidence'}), encoding='utf8')
environment = os.environ.copy()
environment['GUIDED_MIS_PATH'] = str(root/'.private/inputs/MY6.accdb')
environment['GUIDED_LMIS_PATH'] = str(root/'.private/inputs/LMY6.accdb')
# Private reference is read in memory only, never printed or serialized.
source = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
password = re.search(r'password: "([^"]+)"', source).group(1)
answers = json.dumps({'misPassword': password, 'lmisPassword': '',
                      'username': 'guided-smoke', 'password': 'Synthetic-Proof-Only'})+'\n'
exe = work/'runtime/KscPhase1Proof.exe'
arguments = [str(exe), '--guided-test', '--automated-checks-only', '--test-root', str(work)]
if tls:
    arguments += ['--trusted-https-test']
result = subprocess.run(arguments,
                        input=answers, env=environment, capture_output=True,
                        text=True, timeout=180)
report_path = work/'reports'/('HTTPS_TEST_RESULT.json' if tls else 'INTERACTIVE_TEST_RESULT.json')
report = json.loads(report_path.read_text(encoding='utf8')) if report_path.exists() else {}
safe = {'scope': 'Developer frozen harness automatic checks; preflight stub; no browser or visual/coexistence acceptance',
        'exeSha256': hashlib.sha256(exe.read_bytes()).hexdigest(),
        'exitCode': result.returncode, 'automatedChecksPassed': report.get('automatedChecksPassed'),
        'checks': report.get('checks'), 'reach2026': report.get('reach2026'),
        'failureType': report.get('failureType'), 'nativeAcceptance': False,
        'reportContainsPassword': password in report_path.read_text(encoding='utf8') if report_path.exists() else None}
safe['tlsScope'] = 'Dedicated client trust; no Windows trust-store operation or browser opening' if tls else 'HTTP'
(root/'docs'/('HTTPS_TEST_DEVELOPER_SMOKE.json' if tls else 'GUIDED_TEST_DEVELOPER_SMOKE.json')).write_text(json.dumps(safe, indent=2), encoding='utf8')
print(json.dumps(safe, indent=2))
raise SystemExit(0 if result.returncode == 0 and safe['automatedChecksPassed'] and not safe['reportContainsPassword'] else 1)
