import hashlib
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.api.device import DeviceStore, create_device_app

FIXTURES = Path('D:/LAN/docs/fixtures/outreach/v1')

def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding='utf8'))

def test_fixture_integrity():
    for line in (FIXTURES / 'SHA256SUMS.txt').read_text().splitlines():
        expected, name = line.split(maxsplit=1)
        assert hashlib.sha256((FIXTURES / name.strip()).read_bytes()).hexdigest() == expected

@pytest.fixture
def client(tmp_path):
    store = DeviceStore(tmp_path / 'devices.db')
    expected = fixture('sync-status.response.json')
    token = 'A' * 43
    with store.connect() as db:
        db.execute('INSERT INTO devices VALUES (?,?,?,?,?,?,?)', (expected['device_id'], expected['worker_id'], hashlib.sha256(token.encode()).hexdigest(), 'active', expected['last_successful_sync_at'], expected['last_accepted_sequence'], expected['last_accepted_operation_id']))
    health = fixture('health-success.response.json')
    app = create_device_app(store, health['dashboard_id'], health['dashboard_name'], lambda: expected['server_time'])
    return TestClient(app, base_url='https://device.test'), token, store

def test_health_contract(client):
    c, _, _ = client
    expected = fixture('health-success.response.json')
    result = c.get('/api/v1/health').json()
    result['server_time'] = expected['server_time']
    assert result == expected

def test_status_contract(client):
    c, token, _ = client
    result = c.get('/api/v1/sync/status', headers={'Authorization': 'Bearer ' + token})
    expected = fixture('sync-status.response.json')
    body = result.json()
    assert body['request_id'] == result.headers['X-Request-ID']
    body['request_id'] = expected['request_id']
    assert body == expected

@pytest.mark.parametrize('headers', [{}, {'Cookie': 'lan_proof_session=browser-token'}, {'Authorization': 'Bearer bad'}, {'Authorization': 'Bearer ' + 'B' * 43}])
def test_browser_cookie_and_bad_credentials_denied(client, headers):
    c, _, _ = client
    response = c.get('/api/v1/sync/status', headers=headers)
    assert response.status_code == 401
    assert response.json()['error_code'] == 'invalid_device_credential'

@pytest.mark.parametrize('state', ['revoked', 'retired'])
def test_inactive_device_denied(client, state):
    c, token, store = client
    with store.connect() as db:
        db.execute('UPDATE devices SET status=?', (state,))
    response = c.get('/api/v1/sync/status', headers={'Authorization': 'Bearer ' + token})
    assert response.status_code == 403
    assert response.json()['error_code'] == 'device_' + state

def test_unbuilt_sync_not_success(client):
    c, token, _ = client
    assert c.post('/api/v1/sync', headers={'Authorization': 'Bearer ' + token}).status_code == 404
