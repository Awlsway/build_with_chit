"""ADO candidate boundary: isolated Python process, no Node/PowerShell reader."""
import base64
from datetime import datetime
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[3]
def sha(path):
    with open(path,'rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()
def decode(value):
    if set(value)=={'$adoType','value'}:
        kind=value['$adoType']
        if kind=='datetime': return datetime.fromisoformat(value['value'])
        if kind=='decimal': return Decimal(value['value'])
        if kind=='bytes': return base64.b64decode(value['value'],validate=True)
        raise ValueError('Unknown ADO wire type')
    return value
def read_full_pair(mis_path,lmis_path,mis_password='',lmis_password=''):
    __tracebackhide__=True
    root=Path(os.environ.get('PROOF_INPUT_ROOT',ROOT / '.private/inputs')).resolve(strict=True)
    paths=[Path(p).resolve(strict=True) for p in (mis_path,lmis_path)]
    if any(not p.is_relative_to(root) or p.suffix.lower()!='.accdb' or p.stat().st_mode & 0o200 for p in paths) or paths[0]==paths[1]:
        raise ValueError('Distinct protected private input copies required')
    before=[sha(p) for p in paths]
    config={'inputRoot':str(root),'misPath':str(paths[0]),'lmisPath':str(paths[1]),'misPassword':mis_password,'lmisPassword':lmis_password}
    command=[sys.executable,'--ado-worker'] if getattr(sys,'frozen',False) else [sys.executable,'-m','app.repositories.ado_worker']
    try:
        result=subprocess.run(command,input=json.dumps(config),capture_output=True,text=True,encoding='utf8',cwd=ROOT if getattr(sys,'frozen',False) else ROOT / 'backend',timeout=60)
        if result.returncode or not result.stdout or len(result.stdout.encode('utf8'))>67108864: raise RuntimeError('ADO source pair unavailable')
        data=json.loads(result.stdout,object_hook=decode)
        if not data.get('ok') or [data['evidence'][k]['sha256'] for k in ('mis','lmis')]!=before:
            raise RuntimeError('ADO source identity mismatch')
        return data['tables'],data['evidence']
    finally:
        if [sha(p) for p in paths]!=before: raise RuntimeError('Protected input changed')
def read_pair(mis_path,lmis_path,mis_password='',lmis_password=''):
    tables,evidence=read_full_pair(mis_path,lmis_path,mis_password,lmis_password)
    return tables['mis']['01Client'],evidence
