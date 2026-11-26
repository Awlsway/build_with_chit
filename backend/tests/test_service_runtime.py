"""Persistent runtime boundaries. Fixtures do not create a Windows service/account."""
import json
from pathlib import Path
import threading
import time
from fastapi.testclient import TestClient
import pytest
from app import service_runtime as runtime
from app.main import create_app
from app.repositories.accounts import Accounts
from app.repositories import windows_secrets,access_ado

SID='S-1-5-21-1-2-3-1001'
@pytest.fixture
def config(tmp_path,monkeypatch):
    private=tmp_path/'private';private.mkdir()
    path=private/'service.dpapi';path.write_bytes(b'fixture-cipher')
    data={'expectedSid':SID,'misPassword':'PRIVATE-SENTINEL','lmisPassword':'',
          'inputHashes':['a'*64,'b'*64],'controlToken':'z'*43}
    monkeypatch.setattr(windows_secrets,'transform',lambda value:json.dumps(data).encode())
    monkeypatch.setattr(runtime,'identity',lambda:(SID,True))
    return path,data

def test_config_exact_identity_required(config,monkeypatch):
    path,data=config
    assert runtime.load_config(path)[1]==data
    monkeypatch.setattr(runtime,'identity',lambda:(SID+'0',True))
    with pytest.raises(RuntimeError):runtime.load_config(path)

def test_config_admin_rejected_but_operator_check_explicit(config,monkeypatch):
    path,data=config
    monkeypatch.setattr(runtime,'identity',lambda:(SID,False))
    with pytest.raises(RuntimeError):runtime.load_config(path)
    assert runtime.load_config(path,require_identity=False)[1]==data

@pytest.mark.parametrize('field,value',[('controlToken','x\r\nINJECT'),('misPassword',7),('inputHashes',['bad']),('expectedSid','S-1-5-18')])
def test_config_rejects_malformed_values(config,field,value):
    path,data=config;data[field]=value
    with pytest.raises(ValueError):runtime.load_config(path)

def test_controls_are_separate_from_browser_sessions(tmp_path):
    events=[];gate=threading.Lock()
    router=runtime.controls('t'*43,gate,lambda:events.append('stop'),lambda:events.append('crash'))
    accounts=Accounts(tmp_path/'accounts.db');accounts.create('officer','synthetic','officer')
    app=create_app(account_path=accounts.path,service_control=router)
    with TestClient(app) as client:
        assert client.post('/api/login',json={'username':'officer','password':'synthetic'}).status_code==200
        assert client.post('/api/proof-control/stop').status_code==401
        assert client.post('/api/proof-control/crash',headers={'X-Proof-Control':'bad'}).status_code==401
        assert not events
        gate.acquire()
        try:assert client.post('/api/proof-control/crash',headers={'X-Proof-Control':'t'*43}).status_code==409
        finally:gate.release()
        assert client.post('/api/proof-control/crash',headers={'X-Proof-Control':'t'*43}).status_code==200
        assert client.post('/api/proof-control/stop',headers={'X-Proof-Control':'t'*43}).status_code==202
        assert events==['crash','stop']

def test_browser_app_does_not_expose_service_controls(tmp_path):
    with TestClient(create_app(account_path=tmp_path/'accounts.db')) as client:
        assert client.post('/api/proof-control/stop').status_code!=202

def test_loader_serializes_and_pins_source_identities(config,monkeypatch):
    path,data=config;gate=threading.Lock();counts={'active':0,'maximum':0}
    monkeypatch.setenv('PROOF_INPUT_ROOT',str(path.parent/'inputs'))
    def read(*args):
        counts['active']+=1;counts['maximum']=max(counts['maximum'],counts['active']);time.sleep(.02);counts['active']-=1
        return [],{'mis':{'sha256':'a'*64},'lmis':{'sha256':'b'*64}}
    monkeypatch.setattr(access_ado,'read_pair',read)
    load=runtime.serialized_loader(path.parent,data,gate)
    threads=[threading.Thread(target=load) for _ in range(4)]
    for thread in threads:thread.start()
    for thread in threads:thread.join()
    assert counts['maximum']==1
    data['inputHashes'][0]='c'*64
    with pytest.raises(RuntimeError):load()

def test_state_initialization_hashes_passwords_and_requires_fresh_store(tmp_path,monkeypatch,capsys):
    import io
    payload={'username':'owner','password':'Synthetic-Only','guestPassword':'Synthetic-Guest'}
    monkeypatch.setenv('PROOF_STATE_ROOT',str(tmp_path))
    monkeypatch.setattr(runtime.sys,'stdin',io.StringIO(json.dumps(payload)))
    assert runtime.initialize_state()==0
    accounts=Accounts(tmp_path/'accounts.db')
    assert accounts.verify('owner','Synthetic-Only')['role']=='officer'
    assert accounts.verify('phase1-guest','Synthetic-Guest')['role']=='guest'
    assert b'Synthetic-Only' not in (tmp_path/'accounts.db').read_bytes()
    monkeypatch.setattr(runtime.sys,'stdin',io.StringIO(json.dumps(payload)))
    with pytest.raises(ValueError):runtime.initialize_state()

def test_startup_source_failure_keeps_login_available(tmp_path):
    record={}
    def failed_source():raise RuntimeError('PRIVATE-SOURCE-SENTINEL')
    accounts=Accounts(tmp_path/'accounts.db');accounts.create('owner','synthetic','officer')
    app=create_app(account_path=accounts.path,source_loader=failed_source)
    app.router.add_event_handler('startup',lambda:runtime.record_startup_sources(failed_source,record))
    with TestClient(app) as client:
        assert record['startupSourceReadPassed'] is False
        assert client.get('/api/health').status_code==200
        assert client.post('/api/login',json={'username':'owner','password':'synthetic'}).status_code==200
        response=client.get('/api/data')
        assert response.status_code==503
        assert 'PRIVATE-SOURCE-SENTINEL' not in response.text+json.dumps(record)
