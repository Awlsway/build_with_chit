"""Copied frozen persistent runtime smoke; no WinSW/account/trust installation."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import sys
import time
import uuid
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
from app.guided_test import protect
from app.repositories.windows_secrets import transform
from app.service_runtime import identity,client

sid,standard=identity()
if not standard:raise SystemExit('Developer smoke requires a standard/filtered token; no native changes attempted.')
work=root/'.private/persistent-smoke'/uuid.uuid4().hex
work.parent.mkdir(exist_ok=True,parents=True);protect(work)
shutil.copytree(root/'dist/KscPhase1Proof',work/'runtime')
private=work/'private'
for name in ('inputs','tls','state'):(private/name).mkdir(parents=True)
hashes=[]
for name in ('MY6.accdb','LMY6.accdb'):
    target=private/'inputs'/name;shutil.copyfile(root/'.private/inputs'/name,target);target.chmod(stat.S_IREAD)
    hashes.append(hashlib.sha256(target.read_bytes()).hexdigest())
cert=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(root/'deployment/proof-certificate.ps1'),
                     '-OutputDirectory',str(private/'tls')],capture_output=True,timeout=30)
if cert.returncode:raise SystemExit('Private certificate creation failed; no trust-store change requested.')
source=Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
database_password=re.search(r'password: "([^"]+)"',source).group(1)
config={'expectedSid':sid,'misPassword':database_password,'lmisPassword':'','inputHashes':hashes,'controlToken':secrets.token_urlsafe(32)}
path=private/'service.dpapi';path.write_bytes(transform(json.dumps(config).encode(),protect=True))
environment=os.environ.copy();environment['PROOF_STATE_ROOT']=str(private/'state')
exe=work/'runtime/KscPhase1Proof.exe'
account={'username':'synthetic-owner','password':'Synthetic-Only-\u2603','guestPassword':'Synthetic-Guest-Only'}
init=subprocess.run([str(exe),'--initialize-service-state'],input=json.dumps(account),capture_output=True,text=True,env=environment,timeout=20)
if init.returncode:raise SystemExit('Frozen account bootstrap failed.')
report={'scope':'Developer standalone copied frozen runtime; NO Windows service/account/profile/trust changes; no SCM recovery acceptance',
        'exeSha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'nativeServiceAccepted':False,'phase1Complete':False,'passed':False}
process=None
def start():
    global process
    process=subprocess.Popen([str(exe),'--service-config',str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=environment)
    request,_=client(private,config);deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        if process.poll() is not None:raise RuntimeError('Frozen runtime exited before readiness')
        try:
            if request('/api/health')[0]==200:return
        except OSError:time.sleep(.1)
    raise RuntimeError('Frozen readiness timeout')
try:
    start()
    payload={**account,'exerciseLifecycle':False}
    check=subprocess.run([str(exe),'--check-service-config',str(path)],input=json.dumps(payload),capture_output=True,text=True,env=environment,timeout=100)
    result=json.loads(check.stdout)
    report['checks']=result.get('checks');report['reach2026']=result.get('reach2026')
    report['tlsAuthenticationAndDataPassed']=check.returncode==0 and result.get('passed') and result.get('reach2026')=={'annual':885,'jan-jun':719,'jul-dec':166}
    first=json.loads((private/'state/current-instance.json').read_text())
    stop=subprocess.run([str(exe),'--stop-service-config',str(path)],capture_output=True,timeout=90)
    process.wait(timeout=10);process=None
    stopped=json.loads((private/'state/instances'/(first['instance']+'.json')).read_text())
    report['gracefulStopHelperPassed']=stop.returncode==0 and stopped['cleanShutdown']
    start()
    request,_=client(private,config)
    try:request('/api/proof-control/crash',{},control=True)
    except OSError:pass
    process.wait(timeout=10)
    report['controlledOwnProcessFailurePassed']=process.returncode==23
    process=None
    report['copiesUnchanged']=[hashlib.sha256((private/'inputs'/name).read_bytes()).hexdigest() for name in ('MY6.accdb','LMY6.accdb')]==hashes
    report['passed']=all(report[k] for k in ('tlsAuthenticationAndDataPassed','gracefulStopHelperPassed','controlledOwnProcessFailurePassed','copiesUnchanged'))
except Exception as error:report['failureType']=type(error).__name__
finally:
    if process is not None and process.poll() is None:process.terminate();process.wait(timeout=10)
    (root/'docs/PERSISTENT_SERVICE_DEVELOPER_SMOKE.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))
raise SystemExit(0 if report['passed'] else 1)
