"""Build a separate data-free guided-test archive without replacing preflight evidence."""
import hashlib
import json
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
identity = hashlib.sha256((root/'dist/KscPhase1Proof/KscPhase1Proof.exe').read_bytes()).hexdigest()[:12]
stage = root/('dist/KscPhase1-DashboardTest-'+identity)
if stage.exists():
    raise SystemExit('Staging folder exists; refusing overwrite.')
shutil.copytree(root/'dist/KscPhase1Proof', stage/'runtime')
shutil.copy2(root/'docs/PROOF_PACKAGE_MANIFEST.json', stage)
for name in ('native-preflight.ps1', 'Run-Native-Preflight.bat', 'guided-test.ps1',
             'Run-Dashboard-Test.bat', 'DASHBOARD_TEST_README.md'):
    shutil.copy2(root/'deployment'/name, stage/name)
shutil.copytree(root/'dist/KscPhase1-NativePreflight/service-wrapper', stage/'service-wrapper')
for file in stage.rglob('*'):
    if file.is_file() and (file.suffix.lower() in ('.accdb', '.mdb', '.db', '.pem', '.key', '.pfx', '.p12')
                           or file.name.lower() == 'node.exe' or '.private' in file.parts):
        raise SystemExit('Private material refused.')
archive = Path(shutil.make_archive(str(root/'dist/KscPhase1-DashboardTest'), 'zip', root_dir=stage))
record = {'file': str(archive), 'bytes': archive.stat().st_size,
          'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
          'scope': 'Guided interactive coexistence test; not service/HTTPS acceptance'}
(root/'docs/DASHBOARD_TEST_PACKAGE.json').write_text(json.dumps(record, indent=2), encoding='utf8')
print(json.dumps(record, indent=2))
