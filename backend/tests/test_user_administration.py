"""Tests for Phase 3 user administration API (WP-03D)."""
import pytest
from fastapi.testclient import TestClient

from app.main_v2 import create_app
from app.core.config import Config, StorageConfig


def test_list_users_as_admin(tmp_path):
    """Test admin can list all users."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'pass456', 'officer')
    app.state.accounts.create('user2', 'pass789', 'guest')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # List users
    response = client.get('/api/users')
    assert response.status_code == 200

    data = response.json()
    assert 'users' in data
    assert 'count' in data
    assert data['count'] == 3

    # Verify user data structure
    usernames = [u['username'] for u in data['users']]
    assert 'admin1' in usernames
    assert 'user1' in usernames
    assert 'user2' in usernames

    # Check fields
    for user in data['users']:
        assert 'username' in user
        assert 'role' in user
        assert 'active' in user


def test_list_users_as_non_admin(tmp_path):
    """Test non-admin cannot list users."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login as officer
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to list users
    response = client.get('/api/users')
    assert response.status_code == 403


def test_create_user_as_admin(tmp_path):
    """Test admin can create new user."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Create new user
    response = client.post('/api/users', json={
        'username': 'newuser',
        'password': 'newpass123',
        'role': 'officer'
    })
    assert response.status_code == 200

    data = response.json()
    assert data['username'] == 'newuser'
    assert data['role'] == 'officer'
    assert data['active'] is True

    # Verify user can login
    response = client.post('/api/login', json={'username': 'newuser', 'password': 'newpass123'})
    assert response.status_code == 200


def test_create_user_duplicate_username(tmp_path):
    """Test cannot create user with duplicate username."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('existing', 'pass456', 'officer')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to create duplicate
    response = client.post('/api/users', json={
        'username': 'existing',
        'password': 'newpass123',
        'role': 'officer'
    })
    assert response.status_code == 400
    assert 'already exists' in response.json()['detail']['message'].lower()


def test_create_user_invalid_password(tmp_path):
    """Test cannot create user with password < 8 characters (decision #9)."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to create with short password
    response = client.post('/api/users', json={
        'username': 'newuser',
        'password': 'short',
        'role': 'officer'
    })
    assert response.status_code == 422  # Pydantic validation error


def test_create_user_invalid_role(tmp_path):
    """Test cannot create user with invalid role."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to create with invalid role
    response = client.post('/api/users', json={
        'username': 'newuser',
        'password': 'password123',
        'role': 'superuser'
    })
    assert response.status_code == 422  # Pydantic validation error


def test_create_user_as_non_admin(tmp_path):
    """Test non-admin cannot create users."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login as officer
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to create user
    response = client.post('/api/users', json={
        'username': 'newuser',
        'password': 'password123',
        'role': 'officer'
    })
    assert response.status_code == 403


def test_deactivate_user(tmp_path):
    """Test admin can deactivate user (soft delete, decision #8)."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'pass456', 'officer')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Deactivate user
    response = client.put('/api/users/user1/deactivate')
    assert response.status_code == 200
    assert response.json()['active'] is False

    # User can no longer login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass456'})
    assert response.status_code == 401


def test_deactivate_user_nonexistent(tmp_path):
    """Test cannot deactivate nonexistent user."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to deactivate nonexistent user
    response = client.put('/api/users/nonexistent/deactivate')
    assert response.status_code == 404


def test_deactivate_user_as_non_admin(tmp_path):
    """Test non-admin cannot deactivate users."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'pass123', 'officer')
    app.state.accounts.create('user2', 'pass456', 'officer')

    client = TestClient(app)

    # Login as officer
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to deactivate another user
    response = client.put('/api/users/user2/deactivate')
    assert response.status_code == 403


def test_activate_user(tmp_path):
    """Test admin can activate deactivated user."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'pass456', 'officer')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Deactivate user
    response = client.put('/api/users/user1/deactivate')
    assert response.status_code == 200

    # Activate user
    response = client.put('/api/users/user1/activate')
    assert response.status_code == 200
    assert response.json()['active'] is True

    # User can login again
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass456'})
    assert response.status_code == 200


def test_activate_user_nonexistent(tmp_path):
    """Test cannot activate nonexistent user."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to activate nonexistent user
    response = client.put('/api/users/nonexistent/activate')
    assert response.status_code == 404


def test_admin_change_user_password(tmp_path):
    """Test admin can change any user's password without current password."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'oldpass', 'officer')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Change user's password
    response = client.put('/api/users/user1/password', json={
        'new_password': 'newpass123'
    })
    assert response.status_code == 200
    assert response.json()['ok'] is True

    # User can login with new password
    response = client.post('/api/login', json={'username': 'user1', 'password': 'newpass123'})
    assert response.status_code == 200

    # Old password doesn't work
    response = client.post('/api/login', json={'username': 'user1', 'password': 'oldpass'})
    assert response.status_code == 401


def test_admin_change_password_nonexistent_user(tmp_path):
    """Test admin cannot change password for nonexistent user."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to change nonexistent user's password
    response = client.put('/api/users/nonexistent/password', json={
        'new_password': 'newpass123'
    })
    assert response.status_code == 404


def test_admin_change_password_too_short(tmp_path):
    """Test admin cannot set password < 8 characters."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'oldpass', 'officer')

    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Try to set short password
    response = client.put('/api/users/user1/password', json={
        'new_password': 'short'
    })
    assert response.status_code == 422  # Pydantic validation error


def test_self_service_password_change(tmp_path):
    """Test user can change own password with current password (decision #9)."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'oldpass', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'oldpass'})
    assert response.status_code == 200

    # Change own password
    response = client.put('/api/users/me/password', json={
        'current_password': 'oldpass',
        'new_password': 'newpass123'
    })
    if response.status_code != 200:
        print(f"Response: {response.status_code} - {response.json()}")
    assert response.status_code == 200
    assert response.json()['ok'] is True

    # Can login with new password
    response = client.post('/api/login', json={'username': 'user1', 'password': 'newpass123'})
    assert response.status_code == 200


def test_self_service_password_change_wrong_current(tmp_path):
    """Test self-service password change fails with wrong current password."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'oldpass', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'oldpass'})
    assert response.status_code == 200

    # Try to change with wrong current password
    response = client.put('/api/users/me/password', json={
        'current_password': 'wrongpass',
        'new_password': 'newpass123'
    })
    assert response.status_code == 400
    assert 'incorrect' in response.json()['detail']['message'].lower()


def test_self_service_password_change_missing_current(tmp_path):
    """Test self-service password change requires current password."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'oldpass', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'oldpass'})
    assert response.status_code == 200

    # Try to change without current password
    response = client.put('/api/users/me/password', json={
        'new_password': 'newpass123'
    })
    assert response.status_code == 400
    assert 'required' in response.json()['detail']['message'].lower()


def test_self_service_password_change_too_short(tmp_path):
    """Test self-service password change validates minimum length."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('user1', 'oldpass', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'oldpass'})
    assert response.status_code == 200

    # Try to set short password
    response = client.put('/api/users/me/password', json={
        'current_password': 'oldpass',
        'new_password': 'short'
    })
    assert response.status_code == 422  # Pydantic validation error


def test_backward_compatibility_v1_schema(tmp_path):
    """Test user API works with v1 schema (no active column)."""
    # This test verifies fallback behavior when active column doesn't exist
    # In practice, schema is migrated automatically, but this tests the code path
    config = Config(storage=StorageConfig(root=tmp_path))

    # Create app with v1 schema by manually creating database
    import sqlite3
    accounts_path = tmp_path / 'accounts.db'
    conn = sqlite3.connect(accounts_path)

    # Create v1 schema (no active column, no schema_version)
    conn.execute('''
        CREATE TABLE users (
            username TEXT PRIMARY KEY NOT NULL,
            hash BLOB NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','officer','guest'))
        )
    ''')
    conn.commit()
    conn.close()

    # Insert user manually with bcrypt
    import bcrypt
    from app.repositories.accounts import password_bytes
    hashed = bcrypt.hashpw(password_bytes('pass123'), bcrypt.gensalt(rounds=12))

    conn = sqlite3.connect(accounts_path)
    conn.execute('INSERT INTO users (username, hash, role) VALUES (?,?,?)',
                ('admin1', hashed, 'admin'))
    conn.commit()
    conn.close()

    # Create app - should handle v1 schema gracefully
    from app.repositories.accounts import Accounts
    from app.main_v2 import create_app

    # Note: init_accounts_db will migrate v1 -> v2 automatically
    # But Accounts.verify() has fallback for v1 schema
    app = create_app(config=config)

    client = TestClient(app)

    # Login should work (uses verify which has v1 fallback)
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # List users should work (has v1 fallback)
    response = client.get('/api/users')
    assert response.status_code == 200

    data = response.json()
    assert data['count'] == 1
    # In v1 schema fallback, all users assumed active
    assert data['users'][0]['active'] is True


def test_deactivated_user_session_invalidated(tmp_path):
    """Test BEH-03: Deactivating user invalidates session on next request."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'pass456', 'officer')

    client_admin = TestClient(app)
    client_user = TestClient(app)

    # Login as admin
    response = client_admin.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})
    assert response.status_code == 200

    # Login as user
    response = client_user.post('/api/login', json={'username': 'user1', 'password': 'pass456'})
    assert response.status_code == 200

    # User can access
    response = client_user.get('/api/me')
    assert response.status_code == 200

    # Admin deactivates user
    response = client_admin.put('/api/users/user1/deactivate')
    assert response.status_code == 200

    # User's next request fails (session checked on every request via get_current_user)
    response = client_user.get('/api/me')
    assert response.status_code == 401
