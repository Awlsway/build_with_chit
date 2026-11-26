"""Stage the next data-free localhost HTTPS test; never copy private material."""
import hashlib
import json
from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[1]
identity=hashlib.sha256((root/'dist/KscPhase1Proof/KscPhase1Proof.exe').read_bytes()).hexdigest()[:12]
stage=root/('dist/KscPhase1-HttpsTest-'+identity)
if stage.exists(): raise SystemExit('Staging folder exists; refusing overwrite.')
shutil.copytree(root/'dist/KscPhase1Proof',stage/'runtime')
shutil.copy2(root/'docs/PROOF_PACKAGE_MANIFEST.json',stage)
for name in ('native-preflight.ps1','Run-Native-Preflight.bat','guided-test.ps1',
             'Run-HTTPS-Test.bat','proof-certificate.ps1','proof-trust.ps1',
             'HTTPS_TEST_README.md','SERVICE_HTTPS_TEST_PLAN.md'):
    shutil.copy2(root/'deployment'/name,stage/name)
shutil.copytree(root/'dist/KscPhase1-NativePreflight/service-wrapper',stage/'service-wrapper')
for file in stage.rglob('*'):
    if file.is_file() and (file.suffix.lower() in ('.accdb','.mdb','.db','.pem','.key','.pfx','.p12','.cer') or '.private' in file.parts or file.name.lower()=='node.exe'):
        raise SystemExit('Private material refused.')
archive=Path(shutil.make_archive(str(root/'dist/KscPhase1-HttpsTest'),'zip',root_dir=stage))
record={'file':str(archive),'bytes':archive.stat().st_size,
        'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'scope':'Localhost trusted-browser HTTPS test; no service installation or native acceptance'}
(root/'docs/HTTPS_TEST_PACKAGE.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(json.dumps(record,indent=2))
