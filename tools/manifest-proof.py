"""Identify developer candidate; refuse runtime data/credentials in its payload."""
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
folder=root / 'dist/KscPhase1Proof'
files=[]
for file in sorted(folder.rglob('*')):
    if not file.is_file(): continue
    relative=file.relative_to(folder).as_posix()
    if file.suffix.lower() in ('.accdb','.mdb','.db','.pem','.key','.pfx','.p12') or '.private' in file.parts or file.name.lower() in ('node.exe','accounts.db'):
        raise SystemExit('Disallowed candidate data/credential/Node runtime: '+relative)
    files.append({'path':relative,'bytes':file.stat().st_size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
result={'scope':'developer feasibility package, not accepted offline installer/release','adapter':'ado-ace16-candidate',
        'python':'3.11.9 x64','pyinstaller':metadata.version('pyinstaller'),
        'directRuntimePins':{n:metadata.version(n) for n in ['fastapi','uvicorn','pydantic','starlette','bcrypt']},
        'prerequisites':['Windows x64','compatible registered Microsoft ACE OLE DB 16.0; driver distribution/support profile not yet accepted'],
        'exclusions':['office data','passwords','fresh accounts','certificates/private keys','Node reader/runtime'],
        'nativeServiceAcceptance':'pending','files':files}
(root / 'docs/PROOF_PACKAGE_MANIFEST.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print('Developer candidate manifested:',len(files),'files; no Access/SQLite/private-key/Node payload.')
