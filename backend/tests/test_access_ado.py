import ctypes as c
from dataclasses import dataclass,field
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import re
import pytest
from fastapi.testclient import TestClient
from app.repositories.access_ado import ROOT,read_full_pair,decode
from app.repositories.ado_worker import encode
from app.repositories.windows_automation import VARIANT,DECIMAL,value_of,auto
from app.main import create_app
from app.services.reach import calculate_reach

@dataclass
class PrivatePair:
    mis:Path
    lmis:Path
    password:str=field(repr=False)

@pytest.fixture(scope='module')
def pair():
    source=Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
    return PrivatePair(ROOT / '.private/inputs/MY6.accdb',ROOT / '.private/inputs/LMY6.accdb',re.search(r'password: "([^"]+)"',source).group(1))

@pytest.fixture(scope='module')
def native_pair(pair):
    return read_full_pair(pair.mis,pair.lmis,pair.password)

@pytest.mark.parametrize('period,expected',[('annual',885),('jan-jun',719),('jul-dec',166)])
def test_native_reach(native_pair,period,expected):
    tables,evidence=native_pair
    assert evidence['mis']['unchanged'] and evidence['lmis']['unchanged']
    assert calculate_reach(tables['mis']['01Client'],period)['value']==expected

def test_types_and_all_selected_tables(native_pair):
    tables,evidence=native_pair
    assert len(tables['mis']['01Client'])==950
    assert evidence['lmis']['counts']=={'Essential':12,'2Description':353,'5Receive':178,'6Issue':230,'7Consumption':405}
    assert any(isinstance(row['RDate'],datetime) for row in tables['mis']['01Client'])
    assert any(value is None for rows in tables['lmis'].values() for row in rows for value in row.values())

def test_wrong_password(pair):
    with pytest.raises(RuntimeError,match='ADO source pair unavailable'):
        read_full_pair(pair.mis,pair.lmis,'deliberately-wrong-password')

def test_unprotected_reference_refused(pair):
    with pytest.raises(ValueError,match='protected private'):
        read_full_pair('D:/LAN/database/MY6.accdb',pair.lmis,pair.password)

def test_real_ado_api(pair,tmp_path,monkeypatch):
    monkeypatch.setenv('PROOF_ACCESS_ADAPTER','ado-ace16-candidate')
    monkeypatch.setenv('PROOF_MIS_PATH',str(pair.mis))
    monkeypatch.setenv('PROOF_LMIS_PATH',str(pair.lmis))
    monkeypatch.setenv('PROOF_MIS_PASSWORD',pair.password)
    app=create_app(tmp_path / 'accounts.db')
    app.state.accounts.create('proof','synthetic-password','officer')
    with TestClient(app) as client:
        assert client.get('/api/data').status_code==401
        assert client.post('/api/login',json={'username':'proof','password':'synthetic-password'}).status_code==200
        result=client.get('/api/data')
        assert result.status_code==200
        assert result.json()['kpis'][0]['value']==885
        assert result.json()['source']['adapter']=='ado-ace16-candidate'
        assert 'CCode' not in result.text and 'CName' not in result.text
        monkeypatch.setenv('PROOF_MIS_PASSWORD','wrong-password')
        assert client.get('/api/data').status_code==503
        assert client.get('/api/me').status_code==200

@pytest.mark.parametrize('value',[datetime(2026,12,31,23,59,59),Decimal('79228162514264337593543950335'),b'\x00\xff',None,True,'မြန်မာµ😀'])
def test_private_wire_preserves_types(value):
    encoded=json.dumps(value,default=encode,ensure_ascii=True)
    assert json.loads(encoded,object_hook=decode)==value

def test_native_scalar_conversion():
    value=VARIANT();value.vt=1;assert value_of(value) is None
    value.vt=11;value.data.short=-1;assert value_of(value) is True
    value.vt=6;value.data.ll=-123456;assert value_of(value)==Decimal('-12.3456')
    value.vt=7;value.data.double=2.5;assert value_of(value)==datetime(1900,1,1,12)
    value.vt=8;value.data.ptr=auto.SysAllocString('မြန်မာµ😀')
    try: assert value_of(value)=='မြန်မာµ😀'
    finally: auto.VariantClear(c.byref(value))
    value=VARIANT();value.vt=14
    number=c.cast(c.byref(value),c.POINTER(DECIMAL)).contents
    number.high=0xffffffff;number.low=0xffffffffffffffff;number.scale=0;number.sign=0
    assert value_of(value)==Decimal('79228162514264337593543950335')
