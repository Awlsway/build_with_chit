"""Stage a data-free persistent native proof; never run it on the developer host."""
import hashlib
import json
from pathlib import Path
import shutil
import uuid
root=Path(__file__).resolve().parents[1]
stage=root/('dist/KscPhase1-ServiceHttpsTest-'+uuid.uuid4().hex[:12])
shutil.copytree(root/'dist/KscPhase1Proof',stage/'runtime')
shutil.copy2(root/'docs/PROOF_PACKAGE_MANIFEST.json',stage)
for name in ('service-lifecycle.ps1','service-ui.ps1','service-account-test.ps1','native-account.cs','native-access.cs',
             'native-preflight.ps1','proof-certificate.ps1','proof-trust.ps1','Install-Service-Https-Test.bat',
             'Check-After-Reboot.bat','Remove-Service-Https-Test.bat','SERVICE_LIFECYCLE_README.md'):
    shutil.copy2(root/'deployment'/name,stage/name)
shutil.copytree(root/'dist/KscPhase1-NativePreflight/service-wrapper',stage/'service-wrapper')
files=[]
for file in sorted(stage.rglob('*')):
    if not file.is_file():continue
    if file.suffix.lower() in ('.db','.accdb','.mdb','.key','.pem','.cer','.pfx','.p12','.dpapi') or file.name.lower()=='node.exe' or '.private' in file.parts:
        raise SystemExit('Private payload refused')
    files.append({'path':file.relative_to(stage).as_posix(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
(stage/'LIFECYCLE_FILES.json').write_text(json.dumps({'files':files},indent=2),encoding='utf8')
archive=Path(shutil.make_archive(str(root/'dist/KscPhase1-ServiceHttpsTest'),'zip',root_dir=stage))
record={'file':str(archive),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'scope':'DESKTOP-D0MOCER persistent service HTTPS/lifecycle proof candidate; native run pending',
        'nativeServiceAccepted':False,'phase1Complete':False}
(root/'docs/SERVICE_HTTPS_PACKAGE.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(json.dumps(record,indent=2))
