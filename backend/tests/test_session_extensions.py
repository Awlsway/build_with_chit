"""Tests for Phase 3 session management extensions."""
import time
from fastapi.testclient import TestClient

from app.main_v2 import create_app
from app.core.config import Config, StorageConfig


def test_session_renewal_throttled(tmp_path):
    """Test that session renewal is throttled (5 minutes)."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Get session token
    cookie = response.cookies.get('lan_session')
    session = app.state.sessions[cookie]
    initial_expires = session['expires']
    initial_renewed = session['last_renewed']

    # Wait 1 second (less than 5 minute throttle)
    time.sleep(1)

    # Make another request
    response = client.get('/api/me')
    assert response.status_code == 200

    # Session should NOT be renewed (throttle not passed)
    assert session['expires'] == initial_expires
    assert session['last_renewed'] == initial_renewed


def test_session_renewal_after_throttle(tmp_path):
    """Test that session renews after throttle period."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Get session and modify last_renewed to simulate 6 minutes ago
    cookie = response.cookies.get('lan_session')
    session = app.state.sessions[cookie]
    session['last_renewed'] = time.monotonic() - 360  # 6 minutes ago

    initial_expires = session['expires']

    # Make another request
    response = client.get('/api/me')
    assert response.status_code == 200

    # Session SHOULD be renewed (throttle passed)
    assert session['expires'] > initial_expires
    assert session['last_renewed'] > time.monotonic() - 10  # Recent


def test_logout_endpoint(tmp_path):
    """Test logout destroys session."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Verify logged in
    response = client.get('/api/me')
    assert response.status_code == 200

    # Logout
    response = client.post('/api/logout')
    assert response.status_code == 200
    assert response.json()['ok'] is True

    # Verify logged out
    response = client.get('/api/me')
    assert response.status_code == 401


def test_admin_list_sessions(tmp_path):
    """Test admin can list active sessions."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'pass123', 'officer')

    client_admin = TestClient(app)
    client_user = TestClient(app)

    # Login as admin
    response = client_admin.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Login as user
    response = client_user.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Admin lists sessions
    response = client_admin.get('/api/admin/sessions')
    assert response.status_code == 200

    data = response.json()
    assert 'sessions' in data
    assert data['count'] >= 2  # At least admin and user sessions

    # Check session structure
    usernames = [s['username'] for s in data['sessions']]
    assert 'admin1' in usernames
    assert 'user1' in usernames


def test_non_admin_cannot_list_sessions(tmp_path):
    """Test non-admin cannot list sessions."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login as officer
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to list sessions
    response = client.get('/api/admin/sessions')
    assert response.status_code == 403


def test_admin_revoke_session(tmp_path):
    """Test admin can revoke another user's session."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'pass123', 'officer')

    client_admin = TestClient(app)
    client_user = TestClient(app)

    # Login as admin
    response = client_admin.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Login as user
    response = client_user.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Get user's session token
    user_token = response.cookies.get('lan_session')

    # User can access
    response = client_user.get('/api/me')
    assert response.status_code == 200

    # Admin revokes user's session
    response = client_admin.post(f'/api/admin/sessions/{user_token}/revoke')
    assert response.status_code == 200
    assert response.json()['ok'] is True
    assert response.json()['revoked'] == 'user1'

    # User can no longer access (session revoked)
    response = client_user.get('/api/me')
    assert response.status_code == 401


def test_require_admin_guard(tmp_path):
    """Test require_admin guard works."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('officer1', 'pass123', 'officer')
    app.state.accounts.create('guest1', 'pass123', 'guest')

    client = TestClient(app)

    # Admin can access
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    response = client.get('/api/admin/sessions')
    assert response.status_code == 200

    # Officer cannot access
    client.post('/api/login', json={'username': 'officer1', 'password': 'pass123'})
    response = client.get('/api/admin/sessions')
    assert response.status_code == 403

    # Guest cannot access
    client.post('/api/login', json={'username': 'guest1', 'password': 'pass123'})
    response = client.get('/api/admin/sessions')
    assert response.status_code == 403


def test_phase2_sessions_get_last_renewed(tmp_path):
    """Test Phase 2 sessions without last_renewed work."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Simulate Phase 2 session (no last_renewed)
    cookie = response.cookies.get('lan_session')
    session = app.state.sessions[cookie]
    del session['last_renewed']  # Remove Phase 3 field

    # Make request - should initialize last_renewed
    response = client.get('/api/me')
    assert response.status_code == 200

    # Verify last_renewed was added
    assert 'last_renewed' in session
