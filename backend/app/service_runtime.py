"""Persistent Phase 1 native candidate, with separate authenticated test controls."""
import csv
import ctypes
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid

def identity():
    executable=Path(os.environ['SystemRoot'])/'System32/whoami.exe'
    output=subprocess.check_output([str(executable),'/user','/fo','csv','/nh'],text=True)
    return next(csv.reader([output.strip()]))[1],not bool(ctypes.windll.shell32.IsUserAnAdmin())

def load_config(path, require_identity=True):
    from app.repositories.windows_secrets import transform
    path=Path(path).resolve(strict=True)
    if path.name!='service.dpapi' or path.parent.name!='private':
        raise ValueError('Unexpected service configuration layout')
    config=json.loads(transform(path.read_bytes()).decode('utf8'))
    if set(config)!={'expectedSid','misPassword','lmisPassword','inputHashes','controlToken'}:
        raise ValueError('Unexpected service configuration')
    if any(not isinstance(config[k],str) for k in ('expectedSid','misPassword','lmisPassword','controlToken')):
        raise ValueError('Invalid configuration types')
    if not re.fullmatch(r'S-1-5-21-\d+-\d+-\d+-\d+',config['expectedSid']):
        raise ValueError('Dedicated local SID required')
    if not re.fullmatch(r'[A-Za-z0-9_-]{32,128}',config['controlToken']):
        raise ValueError('Invalid control credential')
    if not isinstance(config['inputHashes'],list) or len(config['inputHashes'])!=2 or any(not isinstance(h,str) or not re.fullmatch('[a-f0-9]{64}',h) for h in config['inputHashes']):
        raise ValueError('Invalid source identities')
    if require_identity:
        sid,standard=identity()
        if sid!=config['expectedSid'] or not standard:
            raise RuntimeError('Unexpected service identity')
    return path.parent,config

def atomic_json(path, data):
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data,indent=2),encoding='utf8')
    deadline=time.monotonic()+2
    while True:
        try:
            os.replace(temporary,path)
            return
        except PermissionError:
            if time.monotonic()>=deadline:raise
            time.sleep(.03)

def serialized_loader(private,config,gate):
    from app.repositories.access_ado import read_pair
    def load():
        with gate:
            os.environ['PROOF_INPUT_ROOT']=str(private/'inputs')
            rows,evidence=read_pair(private/'inputs/MY6.accdb',private/'inputs/LMY6.accdb',
                                    config['misPassword'],config['lmisPassword'])
            if [evidence[k]['sha256'] for k in ('mis','lmis')]!=config['inputHashes']:
                raise RuntimeError('Service input identity changed')
            return rows,evidence
    return load

def controls(token,gate,stop,crash):
    from fastapi import APIRouter, HTTPException, Request
    router=APIRouter()
    def authorize(request):
        supplied=request.headers.get('X-Proof-Control','')
        if not supplied.isascii() or not secrets.compare_digest(supplied,token):
            raise HTTPException(401,detail={'code':'proof_control_denied'})
    @router.post('/api/proof-control/stop',status_code=202)
    def request_stop(request:Request):
        authorize(request)
        stop()
        return {'stopping':True}
    @router.post('/api/proof-control/crash')
    def request_crash(request:Request):
        authorize(request)
        if not gate.acquire(blocking=False):
            raise HTTPException(409,detail={'code':'source_read_in_progress'})
        try:
            crash()
        finally:
            # Actual controlled exit does not return; fixture callbacks can.
            gate.release()
        return {'controlledFailureRequested':True}
    return router

def record_startup_sources(loader,record):
    from app.services.reach import calculate_reach
    began=time.monotonic()
    try:
        rows,evidence=loader()
        record['startupSourceReadPassed']=True
        record['startupReach2026']={period:calculate_reach(rows,period)['value'] for period in ('annual','jan-jun','jul-dec')}
    except Exception as error:
        record['startupSourceReadPassed']=False
        record['startupSourceFailureType']=type(error).__name__
    record['startupSourceReadAt']=datetime.now(timezone.utc).isoformat()
    record['startupSourceReadSeconds']=round(time.monotonic()-began,3)

def run_service(path):
    import uvicorn
    from app.main import create_app
    private,config=load_config(path)
    state=private/'state'
    history=state/'instances'
    history.mkdir(exist_ok=True)
    gate=threading.Lock()
    record={'instance':uuid.uuid4().hex,'pid':os.getpid(),'sid':config['expectedSid'],
            'nonAdministrator':True,'startedAt':datetime.now(timezone.utc).isoformat(),
            'cleanShutdown':False,'controlledFailureRequested':False}
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetTickCount64.restype=ctypes.c_uint64
    record['kernelUptimeSeconds']=round(kernel.GetTickCount64()/1000,3)
    class Counters(ctypes.Structure):
        _fields_=[('cb',ctypes.c_uint32),('faults',ctypes.c_uint32)]+[(n,ctypes.c_size_t) for n in
          ('peakWorkingSet','workingSet','peakPaged','paged','peakNonPaged','nonPaged','pagefile','peakPagefile')]
    kernel.GetCurrentProcess.restype=ctypes.c_void_p
    psapi=ctypes.WinDLL('psapi',use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes=[ctypes.c_void_p,ctypes.POINTER(Counters),ctypes.c_uint32]
    psapi.GetProcessMemoryInfo.restype=ctypes.c_int
    def publish():
        counters=Counters();counters.cb=ctypes.sizeof(counters)
        if psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(counters),counters.cb):
            record['workingSetBytes']=counters.workingSet;record['peakWorkingSetBytes']=counters.peakWorkingSet
        atomic_json(history/(record['instance']+'.json'),record)
        atomic_json(state/'current-instance.json',record)
    holder=[]
    def stop(): holder[0].should_exit=True
    def crash():
        record['controlledFailureRequested']=True
        publish()
        os._exit(23)
    router=controls(config['controlToken'],gate,stop,crash)
    loader=serialized_loader(private,config,gate)
    app=create_app(account_path=state/'accounts.db',source_loader=loader,service_control=router)
    def startup():
        # A failed source probe leaves login/health available for diagnosis.
        record_startup_sources(loader,record)
        publish()
    app.router.add_event_handler('startup',startup)
    def shutdown():
        record['cleanShutdown']=True
        record['stoppedAt']=datetime.now(timezone.utc).isoformat()
        publish()
    app.router.add_event_handler('shutdown',shutdown)
    server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=8454,proxy_headers=False,
                          ssl_certfile=str(private/'tls/cert.pem'),ssl_keyfile=str(private/'tls/key.pem'),
                          timeout_graceful_shutdown=70,access_log=False,log_level='warning'))
    holder.append(server)
    server.run()
    return 0 if record['cleanShutdown'] else 1

def client(private,config):
    import http.cookiejar
    jar=http.cookiejar.CookieJar()
    context=ssl.create_default_context(cafile=str(private/'tls/cert.pem'))
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(jar),
                                       urllib.request.HTTPSHandler(context=context))
    def request(path,body=None,control=False):
        headers={'Content-Type':'application/json'}
        if control: headers['X-Proof-Control']=config['controlToken']
        req=urllib.request.Request('https://127.0.0.1:8454'+path,
              data=json.dumps(body).encode() if body is not None else None,headers=headers)
        try:
            with opener.open(req,timeout=65) as response: return response.status,response.read()
        except urllib.error.HTTPError as error: return error.code,error.read()
    return request,jar

def stop_service(path):
    private,config=load_config(path)
    current=json.loads((private/'state/current-instance.json').read_text(encoding='utf8'))
    request,_=client(private,config)
    if request('/api/proof-control/stop',{},control=True)[0]!=202:
        return 1
    deadline=time.monotonic()+75
    while time.monotonic()<deadline:
        record=json.loads((private/'state/instances'/(current['instance']+'.json')).read_text(encoding='utf8'))
        if record['cleanShutdown']: return 0
        time.sleep(.2)
    return 1

def initialize_state():
    from app.repositories.accounts import Accounts
    data=json.loads(sys.stdin.read(16385))
    if set(data)!={'username','password','guestPassword'} or any(not isinstance(v,str) for v in data.values()):
        raise ValueError('Invalid account setup')
    state=Path(os.environ['PROOF_STATE_ROOT'])
    if (state/'accounts.db').exists(): raise ValueError('Fresh state required')
    if data['username']=='phase1-guest': raise ValueError('Reserved test identity')
    accounts=Accounts(state/'accounts.db')
    accounts.create(data['username'],data['password'],'officer')
    accounts.create('phase1-guest',data['guestPassword'],'guest')
    print('{"initialized":true}')
    return 0

def check_service(path,payload):
    private,config=load_config(path,require_identity=False)
    report={'scope':'Persistent HTTPS service proof; native acceptance requires review',
            'nativeServiceAccepted':False,'phase1Complete':False,'checks':[],'passed':False}
    def check(name, passed):
        report['checks'].append({'name':name,'passed':bool(passed)})
        if not passed: raise RuntimeError('Service check failed')
    request,jar=client(private,config)
    state=private/'state'
    def current(): return json.loads((state/'current-instance.json').read_text(encoding='utf8'))
    def await_instance(previous=None):
        deadline=time.monotonic()+100
        while time.monotonic()<deadline:
            try:
                record=current()
                if record['instance']!=previous and request('/api/health')[0]==200: return record
            except (OSError,ValueError): pass
            time.sleep(.3)
        raise RuntimeError('Service readiness timeout')
    def login(): return request('/api/login',{'username':payload['username'],'password':payload['password']})[0]==200
    def data():
        values={}
        for period in ('annual','jan-jun','jul-dec'):
            started=time.monotonic();code,body=request('/api/data?period='+period)
            report.setdefault('dataRequestSeconds',[]).append(round(time.monotonic()-started,3))
            check('Data '+period,code==200)
            output=json.loads(body)
            check('Protected source identity '+period,[output['source']['misSha256'],output['source']['lmisSha256']]==config['inputHashes'])
            values[period]=output['kpis'][0]['value']
        return values
    try:
        first=await_instance()
        check('Intended standard service identity',first['sid']==config['expectedSid'] and first['nonAdministrator'])
        check('Encrypted sources read during service startup',first.get('startupSourceReadPassed') is True)
        report['serviceStart']=first
        check('Anonymous data denied',request('/api/data')[0]==401)
        check('Incorrect login denied',request('/api/login',{'username':payload['username'],'password':secrets.token_urlsafe(32)})[0]==401)
        check('Control refuses browser/anonymous authentication',request('/api/proof-control/stop',{})[0]==401)
        check('Fresh officer login',login())
        session=next(c for c in jar if c.name=='lan_proof_session')
        check('Secure session cookie',session.secure and session.has_nonstandard_attr('HttpOnly') and session.get_nonstandard_attr('SameSite','').lower()=='strict')
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:8454/api/me',timeout=5):
                rejected=False
        except OSError:rejected=True
        check('TLS listener refuses cleartext HTTP',rejected)
        report['reach2026']=data()
        if payload.get('guestPassword'):
            check('Guest login',request('/api/login',{'username':'phase1-guest','password':payload['guestPassword']})[0]==200)
            check('Guest data denied',request('/api/data')[0]==403)
            check('Officer re-login',login())
        if payload.get('exerciseLifecycle'):
            command=[str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),
                     '-NoProfile','-ExecutionPolicy','Bypass','-File',str(private.parent/'service-lifecycle.ps1'),'-Mode','Restart']
            result=subprocess.run(command,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=180)
            check('SCM stop/start command',result.returncode==0)
            stopped=json.loads((state/'instances'/(first['instance']+'.json')).read_text(encoding='utf8'))
            check('Graceful server shutdown recorded',stopped['cleanShutdown'])
            second=await_instance(first['instance'])
            check('Service restart clears sessions',request('/api/me')[0]==401)
            check('Officer login after restart',login())
            check('Source figures survive restart',data()==report['reach2026'])
            # This authenticated test control exits its OWN server only when the
            # serialized Access-read gate is idle; it cannot target another process.
            try: request('/api/proof-control/crash',{},control=True)
            except OSError: pass
            crashed=json.loads((state/'instances'/(second['instance']+'.json')).read_text(encoding='utf8'))
            check('Controlled own-server failure requested',crashed['controlledFailureRequested'] and not crashed['cleanShutdown'])
            third=await_instance(second['instance'])
            check('Recovery clears sessions',request('/api/me')[0]==401)
            check('Officer login after recovery',login())
            check('Source figures survive recovery',data()==report['reach2026'])
            report['recoveredServiceStart']=third
        check('Frontend available',request('/')[0]==200)
        report['passed']=True
    except Exception as error:
        report['failureType']=type(error).__name__
    return report

def dispatch(action,path=None):
    try:
        if action=='initialize': return initialize_state()
        if action=='run': return run_service(path)
        if action=='stop': return stop_service(path)
        if action=='check':
            report=check_service(path,json.loads(sys.stdin.read(16385)))
            print(json.dumps(report))
            return 0 if report['passed'] else 1
    except Exception as error:
        print(json.dumps({'passed':False,'failureType':type(error).__name__,'nativeServiceAccepted':False,'phase1Complete':False}))
        return 1
