"""Tests for Phase 3 audit logging (WP-03F)."""
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from datetime import datetime, timedelta

from app.core.config import Config, StorageConfig
from app.core.audit import (
    init_audit_db,
    log_audit_event,
    query_audit_logs,
    cleanup_old_audit_logs,
    export_audit_logs_csv,
    AuditAction,
    AuditResult,
    SchemaVersion
)
from app.main_v2 import create_app


def test_init_audit_db(tmp_path):
    """Test audit database initialization."""
    db_path = tmp_path / 'audit.db'
    init_audit_db(db_path)

    # Verify database exists
    assert db_path.exists()

    # Verify schema_version table
    import sqlite3
    conn = sqlite3.connect(db_path)
    cursor = conn.execute("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
    version = cursor.fetchone()[0]
    assert version == SchemaVersion.AUDIT_V1

    # Verify audit_log table
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='audit_log'")
    assert cursor.fetchone() is not None

    conn.close()


def test_log_audit_event(tmp_path):
    """Test logging an audit event."""
    db_path = tmp_path / 'audit.db'
    init_audit_db(db_path)

    # Log event
    log_audit_event(
        db_path,
        actor='admin1',
        action=AuditAction.LOGIN,
        result=AuditResult.SUCCESS
    )

    # Verify logged
    import sqlite3
    conn = sqlite3.connect(db_path)
    cursor = conn.execute('SELECT actor, action, result FROM audit_log')
    row = cursor.fetchone()

    assert row[0] == 'admin1'
    assert row[1] == 'login'
    assert row[2] == 'success'

    conn.close()


def test_log_audit_event_with_details(tmp_path):
    """Test logging audit event with details."""
    db_path = tmp_path / 'audit.db'
    init_audit_db(db_path)

    # Log event with details
    log_audit_event(
        db_path,
        actor='admin1',
        action=AuditAction.USER_CREATED,
        result=AuditResult.SUCCESS,
        target='newuser',
        details={'role': 'officer'}
    )

    # Verify details stored as JSON
    import sqlite3
    import json
    conn = sqlite3.connect(db_path)
    cursor = conn.execute('SELECT target, details FROM audit_log')
    row = cursor.fetchone()

    assert row[0] == 'newuser'
    details = json.loads(row[1])
    assert details['role'] == 'officer'

    conn.close()


def test_query_audit_logs(tmp_path):
    """Test querying audit logs."""
    db_path = tmp_path / 'audit.db'
    init_audit_db(db_path)

    # Log multiple events
    log_audit_event(db_path, 'admin1', AuditAction.LOGIN, AuditResult.SUCCESS)
    log_audit_event(db_path, 'officer1', AuditAction.LOGIN, AuditResult.SUCCESS)
    log_audit_event(db_path, 'admin1', AuditAction.USER_CREATED, AuditResult.SUCCESS, target='user1')

    # Query all
    logs = query_audit_logs(db_path)
    assert len(logs) == 3

    # Query by actor
    logs = query_audit_logs(db_path, actor='admin1')
    assert len(logs) == 2

    # Query by action
    logs = query_audit_logs(db_path, action='login')
    assert len(logs) == 2


def test_query_audit_logs_date_filter(tmp_path):
    """Test querying audit logs with date filters."""
    db_path = tmp_path / 'audit.db'
    init_audit_db(db_path)

    # Log events
    log_audit_event(db_path, 'admin1', AuditAction.LOGIN, AuditResult.SUCCESS)

    # Query by date - use yesterday to ensure we capture today's log
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    logs = query_audit_logs(db_path, start_date=yesterday)
    assert len(logs) == 1

    # Query future date (should be empty)
    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    logs = query_audit_logs(db_path, start_date=tomorrow)
    assert len(logs) == 0


def test_cleanup_old_audit_logs(tmp_path):
    """Test cleanup of old audit logs."""
    db_path = tmp_path / 'audit.db'
    init_audit_db(db_path)

    # Insert old records manually
    import sqlite3
    conn = sqlite3.connect(db_path)
    old_date = (datetime.now() - timedelta(days=400)).strftime('%Y-%m-%d %H:%M:%S')
    recent_date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    conn.execute(
        "INSERT INTO audit_log (timestamp, actor, action, result) VALUES (?, 'admin1', 'login', 'success')",
        (old_date,)
    )
    conn.execute(
        "INSERT INTO audit_log (timestamp, actor, action, result) VALUES (?, 'admin2', 'login', 'success')",
        (recent_date,)
    )
    conn.commit()
    conn.close()

    # Cleanup (365 day retention)
    deleted = cleanup_old_audit_logs(db_path, retention_days=365)
    assert deleted == 1

    # Verify only recent record remains
    logs = query_audit_logs(db_path)
    assert len(logs) == 1
    assert logs[0]['actor'] == 'admin2'


def test_export_audit_logs_csv(tmp_path):
    """Test exporting audit logs to CSV."""
    db_path = tmp_path / 'audit.db'
    init_audit_db(db_path)

    # Log events
    log_audit_event(db_path, 'admin1', AuditAction.LOGIN, AuditResult.SUCCESS)
    log_audit_event(db_path, 'admin1', AuditAction.USER_CREATED, AuditResult.SUCCESS, target='user1')

    # Export
    output_path = tmp_path / 'audit.csv'
    count = export_audit_logs_csv(db_path, output_path)
    assert count == 2

    # Verify CSV
    content = output_path.read_text()
    assert 'actor' in content
    assert 'admin1' in content
    assert 'login' in content


def test_login_creates_audit_log(tmp_path):
    """Test successful login creates audit log."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    # Create user
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})
    assert response.status_code == 200

    # Verify audit log
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, actor='user1', action='login')
    assert len(logs) == 1
    assert logs[0]['result'] == 'success'


def test_failed_login_creates_audit_log(tmp_path):
    """Test failed login creates audit log."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    # Create user
    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)

    # Failed login
    response = client.post('/api/login', json={'username': 'user1', 'password': 'wrong'})
    assert response.status_code == 401

    # Verify audit log
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, actor='user1', action='login')
    assert len(logs) == 1
    assert logs[0]['result'] == 'failure'


def test_logout_creates_audit_log(tmp_path):
    """Test logout creates audit log."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})

    # Logout
    response = client.post('/api/logout')
    assert response.status_code == 200

    # Verify audit log
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, actor='user1', action='logout')
    assert len(logs) == 1
    assert logs[0]['result'] == 'success'


def test_user_creation_creates_audit_log(tmp_path):
    """Test user creation creates audit log."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})

    # Create user (8+ character password)
    response = client.post('/api/users', json={
        'username': 'newuser',
        'password': 'pass4567',
        'role': 'officer'
    })
    assert response.status_code == 200

    # Verify audit log
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, action='user_created')
    assert len(logs) == 1
    assert logs[0]['actor'] == 'admin1'
    assert logs[0]['target'] == 'newuser'


def test_user_deactivation_creates_audit_log(tmp_path):
    """Test user deactivation creates audit log."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')
    app.state.accounts.create('user1', 'pass456', 'officer')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})

    # Deactivate user
    response = client.put('/api/users/user1/deactivate')
    assert response.status_code == 200

    # Verify audit log
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, action='user_deactivated')
    assert len(logs) == 1
    assert logs[0]['actor'] == 'admin1'
    assert logs[0]['target'] == 'user1'


def test_password_change_creates_audit_log(tmp_path):
    """Test password change creates audit log."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('user1', 'pass123', 'officer')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'user1', 'password': 'pass123'})

    # Change own password
    response = client.put('/api/users/me/password', json={
        'current_password': 'pass123',
        'new_password': 'newpass456'
    })
    assert response.status_code == 200

    # Verify audit log
    audit_db = tmp_path / 'audit.db'
    logs = query_audit_logs(audit_db, action='password_changed')
    assert len(logs) == 1
    assert logs[0]['actor'] == 'user1'
    assert logs[0]['target'] == 'user1'


def test_audit_query_endpoint(tmp_path):
    """Test audit log query API endpoint."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})

    # Query audit logs
    response = client.get('/api/admin/audit')
    assert response.status_code == 200

    data = response.json()
    assert 'logs' in data
    assert 'count' in data
    assert data['count'] >= 1  # At least the login


def test_audit_query_endpoint_requires_admin(tmp_path):
    """Test audit log query endpoint requires admin."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('officer1', 'pass123', 'officer')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'officer1', 'password': 'pass123'})

    # Try to query audit logs as non-admin
    response = client.get('/api/admin/audit')
    assert response.status_code == 403


def test_audit_export_json(tmp_path):
    """Test audit log export in JSON format."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})

    # Export as JSON
    response = client.get('/api/admin/audit/export?format=json')
    assert response.status_code == 200
    assert response.headers['content-type'] == 'application/json'

    import json
    data = json.loads(response.content)
    assert 'logs' in data
    assert 'count' in data


def test_audit_export_csv(tmp_path):
    """Test audit log export in CSV format."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    app.state.accounts.create('admin1', 'pass123', 'admin')

    client = TestClient(app)
    client.post('/api/login', json={'username': 'admin1', 'password': 'pass123'})

    # Export as CSV
    response = client.get('/api/admin/audit/export?format=csv')
    assert response.status_code == 200
    assert 'text/csv' in response.headers['content-type']

    content = response.content.decode('utf-8')
    assert 'actor' in content
    assert 'action' in content
    assert 'admin1' in content
