"""Stage the exact data-free native preflight artifact; no machine changes."""
import hashlib
import json
from pathlib import Path
import shutil
root=Path(__file__).resolve().parents[1]
stage=root / 'dist/KscPhase1-NativePreflight'
if stage.exists(): raise SystemExit('Staging directory exists; refusing an ambiguous overwrite.')
shutil.copytree(root / 'dist/KscPhase1Proof',stage / 'runtime')
shutil.copy2(root / 'docs/PROOF_PACKAGE_MANIFEST.json',stage)
for name in ['native-preflight.ps1','Run-Native-Preflight.bat','NATIVE_CANDIDATE_README.md']:
    shutil.copy2(root / 'deployment' / name,stage / name)
wrapper=Path('D:/LAN/tools/winsw/WinSW.NET461.exe')
expected='b5066b7bbdfba1293e5d15cda3caaea88fbeab35bd5b38c41c913d492aadfc4f'
if hashlib.sha256(wrapper.read_bytes()).hexdigest()!=expected: raise SystemExit('WinSW supply hash mismatch')
(stage / 'service-wrapper').mkdir()
for name in ['WinSW.NET461.exe','LICENSE.txt','service-wrapper.lock.json']:
    shutil.copy2(wrapper.parent / name,stage / 'service-wrapper' / name)
for file in stage.rglob('*'):
    if file.is_file() and (file.suffix.lower() in ('.accdb','.mdb','.db','.pem','.key','.pfx','.p12') or file.name.lower()=='node.exe'):
        raise SystemExit('Forbidden private/source/runtime material in staging')
archive=Path(shutil.make_archive(str(stage),'zip',root_dir=stage))
record={'scope':'preflight-only artifact, not installed/accepted release','file':archive.name,'bytes':archive.stat().st_size,
        'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'serviceWrapperSha256':expected,'nativeAcceptance':'pending'}
(root / 'docs/NATIVE_PREFLIGHT_PACKAGE.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(json.dumps(record,indent=2))
