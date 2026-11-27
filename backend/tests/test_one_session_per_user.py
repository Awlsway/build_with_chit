"""Test for one-session-per-user enforcement (UAT finding #1).

Phase 3 Decision 5: Only one active session per user.
When a user logs in, all their existing sessions are invalidated.
"""
import pytest
from fastapi.testclient import TestClient

from app.core.config import Config, StorageConfig
from app.main_v2 import create_app


def test_one_session_per_user_enforcement(tmp_path):
    """Test that logging in invalidates all previous sessions for that user.

    UAT finding #1: Second login should invalidate first session.
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('user1', 'pass123', 'officer')

    # Create two separate clients (simulating two browsers/devices)
    client1 = TestClient(app)
    client2 = TestClient(app)

    # Client 1 logs in
    response = client1.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Client 1 can access protected endpoint
    response = client1.get('/api/me')
    assert response.status_code == 200
    assert response.json()['username'] == 'user1'

    # Client 2 logs in with same username (new session)
    response = client2.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Client 2 can access protected endpoint
    response = client2.get('/api/me')
    assert response.status_code == 200
    assert response.json()['username'] == 'user1'

    # Client 1's old session should now be INVALID (Decision 5)
    response = client1.get('/api/me')
    assert response.status_code == 401, "Old session should be invalidated when user logs in again"


def test_one_session_per_user_multiple_logins(tmp_path):
    """Test that multiple logins keep invalidating previous sessions."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('user1', 'pass123', 'officer')

    clients = [TestClient(app) for _ in range(3)]

    # Three sequential logins
    for i, client in enumerate(clients):
        response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
        assert response.status_code == 200

        # Current client works
        response = client.get('/api/me')
        assert response.status_code == 200

        # All previous clients should be invalid
        for j in range(i):
            response = clients[j].get('/api/me')
            assert response.status_code == 401, f"Client {j} should be invalid after client {i} logged in"


def test_different_users_have_independent_sessions(tmp_path):
    """Test that different users can have concurrent sessions."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('user1', 'pass123', 'officer')
    app.state.accounts.create('user2', 'pass456', 'officer')

    client1 = TestClient(app)
    client2 = TestClient(app)

    # User1 logs in
    response = client1.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # User2 logs in
    response = client2.post('/api/login', json={'username': 'user2', 'password': 'pass456'})
    assert response.status_code == 200

    # Both sessions should remain valid (different users)
    response = client1.get('/api/me')
    assert response.status_code == 200
    assert response.json()['username'] == 'user1'

    response = client2.get('/api/me')
    assert response.status_code == 200
    assert response.json()['username'] == 'user2'


def test_session_expiration_audit_logged(tmp_path):
    """Test that session expiration creates audit log (UAT finding #2)."""
    import time
    from app.core.audit import query_audit_logs

    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Get session and expire it manually
    cookie = response.cookies.get('lan_session')
    session = app.state.sessions[cookie]
    session['expires'] = time.monotonic() - 1  # Already expired

    # Try to access - should fail and log expiration
    response = client.get('/api/me')
    assert response.status_code == 401

    # Check audit log for session_expired event
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, actor='user1', action='session_expired')
    assert len(logs) == 1
    assert logs[0]['result'] == 'denied'
