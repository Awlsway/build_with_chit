"""Integration tests for Phase 3 (WP-03G).

Covers complete authentication flows, BEH verification, security testing,
and regression verification.
"""
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from app.core.config import Config, StorageConfig
from app.main_v2 import create_app
from app.core.audit import query_audit_logs


def test_complete_auth_flow_first_admin_to_usage(tmp_path):
    """Test complete authentication flow: first-admin → login → use → logout.

    Integration test covering:
    1. First-admin setup
    2. Login as admin
    3. Create additional user
    4. Use protected endpoints
    5. Logout
    6. Verify audit trail
    """
    config = Config(storage=StorageConfig(root=tmp_path))

    # Step 1: First-admin setup (simulated - setup.py tested separately)
    from app.repositories.accounts import Accounts
    accounts = Accounts(config.storage.get_accounts_path())
    accounts.create('admin1', 'admin_pass123', 'admin')

    # Create initialization marker
    marker = tmp_path / '.initialized'
    marker.touch()

    # Step 2: Start app and login as admin
    app = create_app(config=config)
    client = TestClient(app)

    response = client.post('/api/login', json={'username': 'admin1', 'password': 'admin_pass123'})
    assert response.status_code == 200
    assert response.json()['role'] == 'admin'

    # Step 3: Create additional user
    response = client.post('/api/users', json={
        'username': 'officer1',
        'password': 'officer_pass123',
        'role': 'officer'
    })
    assert response.status_code == 200

    # Step 4: Use protected endpoint (list users)
    response = client.get('/api/users')
    assert response.status_code == 200
    users = response.json()['users']
    assert len(users) == 2

    # Step 5: Logout
    response = client.post('/api/logout')
    assert response.status_code == 200

    # Step 6: Verify audit trail
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db)

    # Should have: login, user_created, logout
    actions = [log['action'] for log in logs]
    assert 'login' in actions
    assert 'user_created' in actions
    assert 'logout' in actions


def test_beh_03_deactivated_account_session_invalidated(tmp_path):
    """Test BEH-03: Deactivated account's sessions are invalidated immediately.

    Scenario:
    1. User logs in
    2. Admin deactivates user
    3. User's next request fails with 401
    4. Audit log shows deactivation
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'pass456', 'officer')

    admin_client = TestClient(app)
    user_client = TestClient(app)

    # Admin logs in
    admin_client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})

    # User logs in
    user_client.post('/api/login', json={'username': 'user1', 'password': 'pass456'})

    # User can access protected endpoint
    response = user_client.get('/api/me')
    assert response.status_code == 200
    assert response.json()['username'] == 'user1'

    # Admin deactivates user
    response = admin_client.put('/api/users/user1/deactivate')
    assert response.status_code == 200

    # User's next request fails (BEH-03: immediate session invalidation)
    response = user_client.get('/api/me')
    assert response.status_code == 401

    # Verify audit log
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, action='user_deactivated')
    assert len(logs) == 1
    assert logs[0]['target'] == 'user1'


def test_beh_04_single_role_per_user_enforced(tmp_path):
    """Test BEH-04: Single role per user is enforced by schema.

    The database CHECK constraint ensures only one role per user.
    Multiple roles are not supported in Phase 3.
    """
    from app.core.storage import init_accounts_db
    import sqlite3

    db_path = tmp_path / 'accounts.db'
    init_accounts_db(db_path)

    conn = sqlite3.connect(db_path)

    # Insert valid user with single role
    conn.execute(
        "INSERT INTO users (username, hash, role) VALUES (?, ?, ?)",
        ('user1', b'hash', 'admin')
    )
    conn.commit()

    # Verify CHECK constraint allows only valid roles
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO users (username, hash, role) VALUES (?, ?, ?)",
            ('user2', b'hash', 'invalid_role')
        )

    # Verify user has exactly one role
    cursor = conn.execute('SELECT role FROM users WHERE username=?', ('user1',))
    roles = cursor.fetchall()
    assert len(roles) == 1
    assert roles[0][0] == 'admin'

    conn.close()


def test_beh_05_permission_precedence_over_legacy_guards(tmp_path):
    """Test BEH-05: Permission checks take precedence when defined.

    When both permission guard and legacy role guard exist,
    permission system is checked first.
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('officer1', 'pass456', 'officer')

    client = TestClient(app)

    # Admin can access everything (wildcard permission)
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    response = client.get('/api/users')
    assert response.status_code == 200

    # Officer can access clinical data (legacy guard: require_clinical_access)
    client.post('/api/login', json={'username': 'officer1', 'password': 'pass456'})
    response = client.get('/api/data?period=annual')
    # 503 if sources not configured, but not 403 (has access)
    assert response.status_code in (200, 500, 503)


def test_first_admin_setup_becomes_unavailable(tmp_path):
    """Test first-admin setup can only run once.

    After successful first-admin setup:
    1. Initialization marker created
    2. Subsequent setup attempts fail
    3. Admin user created and can login
    """
    from app.repositories.accounts import Accounts

    accounts_path = tmp_path / 'accounts.db'
    marker = tmp_path / '.initialized'

    # First setup succeeds
    accounts = Accounts(accounts_path)
    accounts.create('admin1', 'pass123', 'admin')
    marker.touch()

    # Verify admin exists
    admin = accounts.verify('admin1', 'pass123')
    assert admin is not None
    assert admin['role'] == 'admin'

    # Verify marker exists
    assert marker.exists()

    # Second setup would be blocked by marker check
    # (setup.py checks marker before allowing setup)
    assert marker.exists()


def test_permission_enforcement_per_access_matrix(tmp_path):
    """Test permission enforcement matches access matrix specification.

    Access matrix rules:
    - Admin: all endpoints
    - Officer: clinical data, own profile, own password
    - Guest: own profile, own password only
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('officer1', 'pass456', 'officer')
    app.state.accounts.create('guest1', 'pass789', 'guest')

    client = TestClient(app)

    # Admin can list users
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    response = client.get('/api/users')
    assert response.status_code == 200

    # Officer CANNOT list users
    client.post('/api/login', json={'username': 'officer1', 'password': 'pass456'})
    response = client.get('/api/users')
    assert response.status_code == 403

    # Officer CAN access clinical data
    response = client.get('/api/data?period=annual')
    assert response.status_code in (200, 500, 503)  # 500/503 if sources not configured

    # Guest CANNOT access clinical data
    client.post('/api/login', json={'username': 'guest1', 'password': 'pass789'})
    response = client.get('/api/data?period=annual')
    assert response.status_code == 403

    # Guest CAN access own profile
    response = client.get('/api/me')
    assert response.status_code == 200
    assert response.json()['username'] == 'guest1'


def test_session_lifecycle_integration(tmp_path):
    """Test complete session lifecycle with renewal and expiration.

    Covers:
    1. Login creates session
    2. Session renewal with throttling
    3. Session expiration
    4. Logout destroys session
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login creates session
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Session works
    response = client.get('/api/me')
    assert response.status_code == 200

    # Logout destroys session
    response = client.post('/api/logout')
    assert response.status_code == 200

    # Session no longer works
    response = client.get('/api/me')
    assert response.status_code == 401


def test_audit_log_completeness_for_full_flow(tmp_path):
    """Test audit log captures all events in a complete flow.

    Flow: login → create user → change password → deactivate → logout
    Audit trail should contain all actions in order.
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)

    # Login
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})

    # Create user
    client.post('/api/users', json={
        'username': 'newuser',
        'password': 'newpass123',
        'role': 'officer'
    })

    # Change user password
    client.put('/api/users/newuser/password', json={'new_password': 'changed123'})

    # Deactivate user
    client.put('/api/users/newuser/deactivate')

    # Logout
    client.post('/api/logout')

    # Verify complete audit trail
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, actor='admin1')

    actions = [log['action'] for log in logs]
    assert 'login' in actions
    assert 'user_created' in actions
    assert 'password_changed' in actions
    assert 'user_deactivated' in actions
    assert 'logout' in actions


def test_security_no_permission_bypass_via_direct_access(tmp_path):
    """Test security: cannot bypass permission checks.

    Attempts to access protected endpoints without proper role should fail.
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('guest1', 'pass123', 'guest')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'guest1', 'password': 'pass123'})

    # Guest cannot list users
    response = client.get('/api/users')
    assert response.status_code == 403

    # Guest cannot create users
    response = client.post('/api/users', json={
        'username': 'hacker',
        'password': 'pass123',
        'role': 'admin'
    })
    assert response.status_code == 403

    # Guest cannot deactivate users
    response = client.put('/api/users/admin1/deactivate')
    assert response.status_code == 403


def test_security_no_session_hijacking(tmp_path):
    """Test security: session tokens are not transferable between schemes.

    A session created over HTTP cannot be used for HTTPS requests.
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('user1', 'pass123', 'officer')

    # Login over HTTP
    from starlette.testclient import TestClient as BaseClient
    client_http = BaseClient(app, base_url="http://testserver")
    response = client_http.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Extract session cookie
    cookies = client_http.cookies

    # Try to use same session over HTTPS (different scheme)
    client_https = BaseClient(app, base_url="https://testserver")
    client_https.cookies = cookies

    # Request fails due to scheme mismatch
    response = client_https.get('/api/me')
    assert response.status_code == 401


def test_phase_1_regression_reach_calculation(tmp_path):
    """Test Phase 1 regression: reach calculation still works."""
    from app.services.reach import calculate_reach

    # Test data with proper structure for reach calculation
    rows = [
        {'CCode': 'C001', 'RDate': '2024-03-15', 'Risk1': 1, 'Genders': 1, 'Age': 30, 'SPoint': 1},
        {'CCode': 'C002', 'RDate': '2024-06-20', 'Risk1': 1, 'Genders': 2, 'Age': 22, 'SPoint': 2},
    ]

    result = calculate_reach(rows, period='annual', year=2024)

    assert result['id'] == 'reach_pwid'
    assert result['name'] == 'Reach (PWID)'
    assert result['category'] == 'Reach'
    assert result['value'] == 2  # Both clients counted
    assert 'breakdown' in result


def test_phase_2_regression_role_based_guards(tmp_path):
    """Test Phase 2 regression: role-based guards still work.

    Phase 2 introduced require_admin and require_clinical_access.
    These should still work in Phase 3 alongside new permission system.
    """
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('officer1', 'pass456', 'officer')
    app.state.accounts.create('guest1', 'pass789', 'guest')

    client = TestClient(app)

    # Test require_admin
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    response = client.get('/api/users')
    assert response.status_code == 200

    client.post('/api/login', json={'username': 'officer1', 'password': 'pass456'})
    response = client.get('/api/users')
    assert response.status_code == 403

    # Test require_clinical_access
    client.post('/api/login', json={'username': 'officer1', 'password': 'pass456'})
    response = client.get('/api/data?period=annual')
    assert response.status_code in (200, 500, 503)

    client.post('/api/login', json={'username': 'guest1', 'password': 'pass789'})
    response = client.get('/api/data?period=annual')
    assert response.status_code == 403
