"""Local isolated developer-package check; not clean-PC/service acceptance."""
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import uuid
import ssl
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'backend'))
from app.repositories.accounts import Accounts

root=Path(__file__).resolve().parents[1]
tls='--tls' in sys.argv
certificate=root / '.private/local-proof-tls/cert.pem'
private_key=root / '.private/local-proof-tls/key.pem'
ssl_context=ssl.create_default_context(cafile=str(certificate)) if tls else None
scheme='https' if tls else 'http'
candidate=root / 'dist/KscPhase1Proof'
work=root / '.private/package-smoke' / str(uuid.uuid4())
package=work / 'runtime'
shutil.copytree(candidate,package)
state=work / 'state'
Accounts(state / 'accounts.db').create('synthetic-smoke','Package-Proof-Only','officer')
exe=package / 'KscPhase1Proof.exe'
environment={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME','VIRTUAL_ENV','PROOF_ACCESS_ADAPTER')}
environment['PATH']=str(Path(os.environ['SystemRoot']) / 'System32')
environment['PROOF_STATE_ROOT']=str(state)
environment['PROOF_INPUT_ROOT']=str(root / '.private/inputs')
environment['PROOF_MIS_PATH']=str(root / '.private/inputs/MY6.accdb')
environment['PROOF_LMIS_PATH']=str(root / '.private/inputs/LMY6.accdb')
source=Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
environment['PROOF_MIS_PASSWORD']=re.search(r'password: "([^"]+)"',source).group(1)
identity=hashlib.sha256(exe.read_bytes()).hexdigest()
runtime=subprocess.run([str(exe),'--check-runtime'],cwd=work,env=environment,capture_output=True,text=True,timeout=20)
results={'scope':'local copied frozen package; installed ACE on developer PC; not clean Windows or WinSW',
         'exeSha256':identity,'runtimeExitCode':runtime.returncode,'independentWorkingDirectory':True,
         'developerPythonAndNodeRemovedFromPATH':True,'nativeServiceAcceptance':'pending'}
if runtime.returncode:
    results['failure']='runtime check failed'
else:
    results['runtime']=json.loads(runtime.stdout)
    port=8456 if tls else 8455
    process=None
    def start():
        arguments=[str(exe),'--port',str(port)]+(['--certfile',str(certificate),'--keyfile',str(private_key)] if tls else [])
        process=subprocess.Popen(arguments,cwd=work,env=environment,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        deadline=time.monotonic()+20
        while time.monotonic()<deadline:
            if process.poll() is not None: raise RuntimeError('Frozen server exited before readiness')
            try:
                with urllib.request.urlopen(scheme+'://127.0.0.1:'+str(port)+'/api/health',timeout=1,context=ssl_context) as response:
                    if response.status==200: return process
            except OSError: time.sleep(.1)
        process.terminate();process.wait(timeout=10)
        raise RuntimeError('Frozen readiness timeout')
    cookies=http.cookiejar.CookieJar()
    handlers=[urllib.request.HTTPCookieProcessor(cookies)]+([urllib.request.HTTPSHandler(context=ssl_context)] if tls else [])
    client=urllib.request.build_opener(*handlers)
    def request(path,body=None):
        data=json.dumps(body).encode() if body is not None else None
        req=urllib.request.Request(scheme+'://127.0.0.1:'+str(port)+path,data=data,headers={'Content-Type':'application/json'})
        try:
            with client.open(req,timeout=65) as response: return response.status,response.read()
        except urllib.error.HTTPError as error: return error.code,error.read()
    try:
        process=start()
        results['anonymousStatus']=request('/api/data')[0]
        results['loginStatus']=request('/api/login',{'username':'synthetic-smoke','password':'Package-Proof-Only'})[0]
        status,body=request('/api/data')
        output=json.loads(body)
        results['dataStatus']=status
        results['reach']=output.get('kpis',[{}])[0].get('value')
        results['adapter']=output.get('source',{}).get('adapter')
        results['frontendStatus']=request('/')[0]
        process.terminate();process.wait(timeout=10);process=None
        process=start()
        results['sessionAfterRestartStatus']=request('/api/me')[0]
        results['passed']=results['anonymousStatus']==401 and results['loginStatus']==200 and status==200 and results['reach']==885 and results['adapter']=='ado-ace16-candidate' and results['frontendStatus']==200 and results['sessionAfterRestartStatus']==401
    except Exception as error:
        results['failureType']=type(error).__name__
        results['passed']=False
    finally:
        if process is not None:
            process.terminate();process.wait(timeout=10)
    results['shutdownScope']='Own test processes terminated for cleanup; graceful WinSW shutdown/recovery not established'
if tls: results['tlsScope']='Verified localhost SAN and dedicated certificate via explicit client trust; no Windows trust-store/browser/service acceptance'
(root / ('docs/FROZEN_PROOF_TLS_SMOKE_RESULT.json' if tls else 'docs/FROZEN_PROOF_SMOKE_RESULT.json')).write_text(json.dumps(results,indent=2),encoding='utf8')
print(json.dumps(results,indent=2))
raise SystemExit(0 if results.get('passed') else 1)
