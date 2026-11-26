import sqlite3
import pytest
pytest.importorskip('bcrypt', reason='Real bcrypt dependency unavailable; security proof BLOCKED, not passed')
from fastapi.testclient import TestClient
from app.main import create_app
from app.repositories.accounts import Accounts, password_bytes

def test_password_edges(tmp_path):
    accounts = Accounts(tmp_path / 'accounts.db')
    accounts.create('unicode', 'မြန်မာPassword', 'officer')
    assert accounts.verify('unicode', 'မြန်မာPassword')
    assert accounts.verify('unicode', 'wrong') is None
    with accounts.connect() as db:
        assert db.execute('SELECT hash FROM users').fetchone()[0].startswith(b'$2b$')
    for invalid in ['', 'a' * 73, 'က' * 25, 'nul\x00value']:
        with pytest.raises(ValueError):
            password_bytes(invalid)
    assert len(password_bytes('a' * 72)) == 72
    accounts.create('boundary', 'a' * 72, 'officer')
    assert accounts.verify('boundary', 'a' * 72)
    assert accounts.verify('boundary', 'a' * 73) is None
    accounts.create('unicode-boundary', 'က' * 24, 'officer')
    assert accounts.verify('unicode-boundary', 'က' * 24)
    assert accounts.verify('unicode-boundary', 'က' * 25) is None

def test_browser_access_and_expiry(tmp_path):
    app = create_app(tmp_path / 'accounts.db', lambda: ([{'CCode': 'A', 'RDate': '2026-01-01', 'Risk1': 1}], {'mis': {'sha256': 'a'}, 'lmis': {'sha256': 'b'}}))
    app.state.accounts.create('officer', 'proof-password', 'officer')
    app.state.accounts.create('guest', 'proof-password', 'guest')
    with TestClient(app, base_url='https://browser.test') as c:
        assert c.get('/api/data').status_code == 401
        response = c.post('/api/login', json={'username': 'officer', 'password': 'proof-password'})
        assert response.status_code == 200
        assert 'HttpOnly' in response.headers['set-cookie'] and 'Secure' in response.headers['set-cookie']
        assert c.get('/api/data').json()['kpis'][0]['value'] == 1
        assert c.get('/api/data?period=invalid').status_code == 422
        for session in app.state.sessions.values():
            session['expires'] = 0
        assert c.get('/api/data').status_code == 401
        c.post('/api/login', json={'username': 'guest', 'password': 'proof-password'})
        assert c.get('/api/data').status_code == 403
        c.post('/api/logout')
        assert c.get('/api/me').status_code == 401

def test_restart_and_transport_binding(tmp_path):
    path = tmp_path / 'accounts.db'
    app = create_app(path)
    app.state.accounts.create('a', 'password', 'admin')
    with TestClient(app, base_url='https://browser.test') as c:
        assert c.post('/api/login', json={'username': 'a', 'password': 'password'}).status_code == 200
        token = c.cookies.get('lan_proof_session')
        restarted = create_app(path)
        with TestClient(restarted, base_url='https://browser.test') as other:
            assert other.get('/api/me', headers={'Cookie': 'lan_proof_session=' + token}).status_code == 401
        with TestClient(app, base_url='http://browser.test') as plain:
            assert plain.get('/api/me', headers={'Cookie': 'lan_proof_session=' + token}).status_code == 401

def test_source_failure_keeps_login_available(tmp_path):
    def fail():
        raise RuntimeError('private-password-or-path')
    app = create_app(tmp_path / 'accounts.db', fail)
    app.state.accounts.create('a', 'password', 'admin')
    with TestClient(app) as c:
        assert c.post('/api/login', json={'username': 'a', 'password': 'password'}).status_code == 200
        response = c.get('/api/data')
        assert response.status_code == 503
        assert 'private-password-or-path' not in response.text
        assert c.get('/api/me').status_code == 200
