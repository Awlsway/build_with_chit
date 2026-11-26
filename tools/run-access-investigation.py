"""Controlled steps 1–3 only; does not import/start/change the application."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import pyodbc

ROOT=Path(__file__).resolve().parents[1]
INPUTS=ROOT / '.private/inputs'
def sha(path):
    with open(path,'rb') as source: return hashlib.file_digest(source,'sha256').hexdigest()

def odbc_worker(config):
    # All writes/schema commands are excluded. Test files must be OS read-only.
    path=Path(config['path']).resolve(strict=True)
    if not path.is_relative_to(INPUTS.resolve()) or path.stat().st_mode & 0o200:
        return {'success':False,'stage':'input protection','harnessErrorType':'InputNotProtected'}
    pyodbc.pooling=False
    settings='DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ='+str(path)+';'
    if config['options'].get('readOnlyString',True): settings+='READONLY=TRUE;'
    if config['options'].get('admin'): settings+='UID=Admin;'
    if config['options'].get('ansiSQL'): settings+='ExtendedAnsiSQL=1;'
    kwargs={'readonly':config['options'].get('readonly',True),'timeout':5,
            'autocommit':config['options'].get('autocommit',False),
            'ansi':config['options'].get('ansi',False)}
    if config['options'].get('keywordPassword'):
        kwargs['password']=config['password']
    else: settings+='PWD='+config['password']+';'
    connection=None;stage='connect'
    try:
        connection=pyodbc.connect(settings,**kwargs)
        stage='count'
        count=connection.execute('SELECT COUNT(*) FROM ['+config['table']+']').fetchone()[0]
        return {'success':True,'stage':stage,'rowCount':int(count)}
    except pyodbc.Error as error:
        text=str(error).lower()
        return {'success':False,'stage':stage,'sqlState':error.args[0],
                'passwordRejected':'valid password' in text,'registryError':'registry key' in text,
                'isamError':'installable isam' in text}
    finally:
        if connection is not None: connection.close()

def main():
    # Existing application's verified reader credential; never emitted/saved.
    loader=Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
    password=re.search(r'password: "([^"]+)"',loader).group(1)
    cases=[
        ('P-01','odbc',{}),
        ('P-02','odbc',{'ansi':True}),
        ('P-03a','odbc',{'readonly':False}),
        ('P-03b','odbc',{'readOnlyString':False}),
        ('P-04a','odbc',{'admin':True}),
        ('P-04b','odbc',{'ansiSQL':True}),
        ('P-04c','odbc',{'autocommit':True}),
        ('P-04d','odbc',{'keywordPassword':True}),
        ('P-05a','ado',{'provider':'Microsoft.ACE.OLEDB.12.0'}),
        ('P-05b','ado',{'provider':'Microsoft.ACE.OLEDB.16.0'}),
        ('P-06','dao',{}),
    ]
    results=[]
    for name in ['LMY6','MY6']:
        path=INPUTS / (name+'.accdb')
        if path.stat().st_mode & 0o200: raise RuntimeError('Protected file attribute missing')
        for ident,method,options in cases:
            config={'method':method,'path':str(path),'password':password if name=='MY6' else '',
                    'table':'01Client' if name=='MY6' else 'Essential','options':options,**options}
            result=execute(ident,name,method,options,config,path)
            results.append(result)
            print(ident,name,'PASS' if result.get('success') else 'FAIL/BLOCKED',result.get('stage','worker'),flush=True)
    # Deliberately wrong credential is a negative control, not password guessing.
    path=INPUTS / 'MY6.accdb'
    for method,options in [('odbc',{}),('ado',{'provider':'Microsoft.ACE.OLEDB.16.0'}),('dao',{})]:
        config={'method':method,'path':str(path),'password':'deliberately-wrong-test-credential',
                'table':'01Client','options':options,**options}
        results.append(execute('C-01', 'MY6',method,options,config,path))
    report={'scope':'controlled investigation steps 1–3 only; architecture decision deferred',
            'credentialSource':'existing application code; no credential value saved',
            'executionContext':'restricted Codex command session, current interactive user; not native service/clean PC',
            'python':sys.version,'pythonBits':ctypes.sizeof(ctypes.c_void_p)*8,'pyodbc':pyodbc.version,
            'pooling':False,'perCaseTimeoutSeconds':20,'results':results}
    (ROOT / 'docs/ACCESS_CONTROLLED_TEST_RESULTS.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('Saved controlled results; step 4 remains deferred.',flush=True)

def execute(ident,name,method,options,config,path):
    before=sha(path);started=time.perf_counter()
    script=Path(__file__) if method=='odbc' else ROOT / 'tools/access-com-investigation.py'
    args=[sys.executable,str(script)]+(['--worker'] if method=='odbc' else [])
    try:
        run=subprocess.run(args,input=json.dumps(config),text=True,encoding='utf8',capture_output=True,timeout=20,cwd=ROOT)
        if run.returncode:
            result={'success':False,'stage':'worker','workerExitCode':run.returncode,'rawOutputSuppressed':True}
        else:
            try: result=json.loads(run.stdout)
            except ValueError: result={'success':False,'stage':'worker output','harnessErrorType':'InvalidJSON'}
    except subprocess.TimeoutExpired:
        result={'success':False,'stage':'timeout'}
    after=sha(path)
    if after!=before: raise RuntimeError('Protected input changed; stop investigation')
    return {'id':ident,'input':name,'method':method,'settings':options,
            'sha256Before':before,'sha256After':after,'unchanged':True,
            'elapsedSeconds':round(time.perf_counter()-started,4),**result}

if __name__=='__main__':
    if '--worker' in sys.argv:
        try: print(json.dumps(odbc_worker(json.loads(sys.stdin.read()))))
        except Exception as error: print(json.dumps({'success':False,'stage':'worker','harnessErrorType':type(error).__name__}))
    else: main()
