"""Package a target-scoped native probe without datasets, accounts or secrets."""
import hashlib
import json
from pathlib import Path
import shutil
import uuid

root=Path(__file__).resolve().parents[1]
stage=root/('dist/KscPhase1-ServiceAccountTest-R2-'+uuid.uuid4().hex[:12])
shutil.copytree(root/'dist/KscPhase1Proof',stage/'runtime')
shutil.copy2(root/'docs/PROOF_PACKAGE_MANIFEST.json',stage)
for name in ('native-preflight.ps1','Run-Native-Preflight.bat','native-account.cs',
             'service-account-test.ps1','Run-Service-Account-Test.bat','Remove-Service-Probe.bat',
             'certificate-cleanup.ps1','Run-Certificate-Cleanup.bat','SERVICE_ACCOUNT_README.md',
             'SERVICE_HTTPS_TEST_PLAN.md'):
    shutil.copy2(root/'deployment'/name,stage/name)
shutil.copytree(root/'dist/KscPhase1-NativePreflight/service-wrapper',stage/'service-wrapper')
files=[]
for file in sorted(stage.rglob('*')):
    if not file.is_file(): continue
    if file.suffix.lower() in ('.accdb','.mdb','.db','.pem','.key','.pfx','.p12','.cer','.dpapi') or '.private' in file.parts or file.name.lower()=='node.exe':
        raise SystemExit('Private material refused.')
    files.append({'path':file.relative_to(stage).as_posix(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
(stage/'SERVICE_TEST_FILES.json').write_text(json.dumps({'files':files},indent=2),encoding='utf8')
archive=Path(shutil.make_archive(str(root/'dist/KscPhase1-ServiceAccountTest-R2'),'zip',root_dir=stage))
record={'file':str(archive),'bytes':archive.stat().st_size,
        'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'scope':'DESKTOP-D0MOCER one-shot dedicated service-account read probe; not full service acceptance',
        'nativeServiceAccepted':False,'phase1Complete':False}
(root/'docs/SERVICE_ACCOUNT_TEST_PACKAGE_R2.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(json.dumps(record,indent=2))
