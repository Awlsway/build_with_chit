import json
import re
import subprocess
from pathlib import Path
from dataclasses import dataclass, field
import pytest
from fastapi.testclient import TestClient
from app.repositories.access_helper import read_pair_via_helper, ROOT
from app.services.reach import calculate_reach
from app.main import create_app

@dataclass
class ProtectedPair:
    mis: Path
    lmis: Path
    password: str = field(repr=False)

    def __iter__(self):
        return iter((self.mis,self.lmis,self.password))

@pytest.fixture(scope='module')
def pair():
    if not (ROOT / '.private/inputs/MY6.accdb').exists():
        pytest.skip('Private input copies absent')
    loader = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
    password = re.search(r'password: "([^"]+)"', loader).group(1)
    mis, lmis = ROOT / '.private/inputs/MY6.accdb', ROOT / '.private/inputs/LMY6.accdb'
    return ProtectedPair(mis,lmis,password)

@pytest.mark.parametrize('period', ['annual','jan-jun','jul-dec'])
def test_helper_pair_matches_current_engine(pair, period):
    mis, lmis, password = pair
    rows, evidence = read_pair_via_helper(mis,lmis,password)
    assert evidence['mis']['unchanged'] and evidence['lmis']['unchanged']
    assert set(evidence['lmis']['counts']) == {'Essential','2Description','5Receive','6Issue','7Consumption'}
    assert all(set(row) <= {'CCode','RDate','Risk1','Genders','Age','SPoint'} for row in rows)
    # This selected KPI uses only the exported six fields.
    run = subprocess.run(['node',str(ROOT / 'tools/reference-reach.mjs')], input=json.dumps({'rows':rows,'period':period}),text=True,capture_output=True,check=True)
    assert calculate_reach(rows,period) == json.loads(run.stdout)

def test_helper_rejects_wrong_password(pair):
    mis,lmis,_ = pair
    with pytest.raises(RuntimeError,match='helper failed'):
        read_pair_via_helper(mis,lmis,'deliberately-wrong-proof-password')

def test_helper_rejects_reference_paths(pair):
    _,lmis,password = pair
    with pytest.raises(ValueError,match='private protected'):
        read_pair_via_helper('D:/LAN/database/MY6.accdb',lmis,password)

def test_retired_helper_cannot_be_selected_in_application(pair,tmp_path,monkeypatch):
    mis,lmis,password = pair
    monkeypatch.setenv('PROOF_ACCESS_ADAPTER','node-helper-experiment')
    monkeypatch.setenv('PROOF_MIS_PATH',str(mis))
    monkeypatch.setenv('PROOF_LMIS_PATH',str(lmis))
    monkeypatch.setenv('PROOF_MIS_PASSWORD',password)
    app = create_app(tmp_path / 'accounts.db')
    app.state.accounts.create('proof','proof-password','officer')
    with TestClient(app) as client:
        assert client.get('/api/data').status_code == 401
        assert client.post('/api/login',json={'username':'proof','password':'proof-password'}).status_code == 200
        response = client.get('/api/data')
        assert response.status_code == 503
        assert response.json()['detail']['code']=='source_pair_unavailable'
