"""Frozen boundary smoke: .NET DPAPI -> Python; wrong identity refuses source read.

Does not create/run a Windows service, account, logon right or profile.
"""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from app.guided_test import protect
work=root/'.private/service-boundary-smoke'/uuid.uuid4().hex
work.parent.mkdir(parents=True,exist_ok=True)
protect(work)
shutil.copytree(root/'dist/KscPhase1Proof',work/'runtime')
private=work/'private'
(private/'state').mkdir(parents=True)
config={'expectedSid':'S-1-5-21-0-0-0-0','misPassword':'Synthetic-Not-A-Database-Password',
        'lmisPassword':'','inputHashes':['synthetic-mis','synthetic-lmis']}
script="""$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Security;
$text=[Console]::In.ReadToEnd(); $bytes=[Text.Encoding]::UTF8.GetBytes($text);
$cipher=[Security.Cryptography.ProtectedData]::Protect($bytes,$null,[Security.Cryptography.DataProtectionScope]::LocalMachine);
[Console]::Out.Write([Convert]::ToBase64String($cipher));"""
protected=subprocess.run(['powershell.exe','-NoProfile','-Command',script],input=json.dumps(config),
                         capture_output=True,text=True,timeout=30)
if protected.returncode: raise SystemExit('Local .NET DPAPI generation failed; no native changes attempted.')
path=private/'credentials.dpapi'
path.write_bytes(base64.b64decode(protected.stdout,validate=True))
exe=work/'runtime/KscPhase1Proof.exe'
result=subprocess.run([str(exe),'--service-probe-config',str(path)],capture_output=True,text=True,timeout=30)
report=json.loads((private/'state/probe-result.json').read_text(encoding='utf8'))
summary={'scope':'Developer copied frozen boundary smoke, deliberately wrong SID; no native service/account/profile operations',
         'exeSha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'dotnetDpapiReadableByFrozenPython':'actualSid' in report,
         'identityRejectedBeforeSourceRead':result.returncode==1 and report.get('identityMatches') is False and 'tables' not in report,
         'passwordAbsentFromReport':config['misPassword'] not in json.dumps(report),
         'nativeServiceAccepted':False,'phase1Complete':False}
summary['passed']=all(summary[k] for k in ('dotnetDpapiReadableByFrozenPython','identityRejectedBeforeSourceRead','passwordAbsentFromReport'))
(root/'docs/SERVICE_PROBE_DEVELOPER_SMOKE.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
print(json.dumps(summary,indent=2))
raise SystemExit(0 if summary['passed'] else 1)
