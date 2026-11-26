"""Integration tests for WP-02B error handling and guards."""
import tempfile
from pathlib import Path
import pytest

from backend.app.main_v2 import create_app
from backend.app.core.config import Config, AppConfig, StorageConfig


def test_api_errors_structured(tmp_path):
    """Test that API errors return structured responses."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin', 'pass', 'admin')

    from fastapi.testclient import TestClient
    client = TestClient(app)

    # Test authentication_required error structure
    response = client.get('/api/me')
    assert response.status_code == 401
    assert 'detail' in response.json()
    assert response.json()['detail']['code'] == 'authentication_required'

    # Test invalid_credentials error structure
    response = client.post('/api/login', json={'username': 'admin', 'password': 'wrong'})
    assert response.status_code == 401
    assert response.json()['detail']['code'] == 'invalid_credentials'


def test_guards_protect_routes(tmp_path):
    """Test that guards properly protect routes."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('admin', 'pass', 'admin')
    app.state.accounts.create('guest', 'pass', 'guest')

    from fastapi.testclient import TestClient
    client = TestClient(app)

    # Login as guest
    response = client.post('/api/login', json={'username': 'guest', 'password': 'pass'})
    assert response.status_code == 200

    # Try to access clinical data - should be denied
    response = client.get('/api/data?period=annual')
    assert response.status_code == 403
    assert response.json()['detail']['code'] == 'clinical_access_denied'


def test_guards_allow_authorized_access(tmp_path):
    """Test that guards allow authorized users."""
    config = Config(storage=StorageConfig(root=tmp_path))

    # Mock source loader
    def mock_loader():
        rows = [{'CCode': 'C001', 'Age': 25, 'Risk1': 1, 'PreTestDate': '2026-03-15',
                 'Result1': 1, 'Genders': 1, 'SPoint': 1}]
        evidence = {
            'mis': {'sha256': 'mock_hash'},
            'lmis': {'sha256': 'mock_hash'}
        }
        return rows, evidence

    app = create_app(config=config, source_loader=mock_loader)
    app.state.accounts.create('admin', 'pass', 'admin')

    from fastapi.testclient import TestClient
    client = TestClient(app)

    # Login as admin
    response = client.post('/api/login', json={'username': 'admin', 'password': 'pass'})
    assert response.status_code == 200

    # Access clinical data - should succeed
    response = client.get('/api/data?period=annual')
    assert response.status_code == 200
    assert 'kpis' in response.json()


def test_source_unavailable_errors(tmp_path):
    """Test source unavailable error handling."""
    config = Config(
        storage=StorageConfig(root=tmp_path),
        source={'mis_path': None, 'lmis_path': None}  # Not configured
    )

    app = create_app(config=config)
    app.state.accounts.create('admin', 'pass', 'admin')

    from fastapi.testclient import TestClient
    client = TestClient(app)

    # Login
    client.post('/api/login', json={'username': 'admin', 'password': 'pass'})

    # Try to get data without sources configured
    response = client.get('/api/data?period=annual')
    assert response.status_code == 503
    assert response.json()['detail']['code'] == 'source_not_configured'
    assert 'not configured' in response.json()['detail']['message']


def test_me_endpoint_with_guard(tmp_path):
    """Test /api/me endpoint uses guard dependency."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)
    app.state.accounts.create('testuser', 'pass', 'officer')

    from fastapi.testclient import TestClient
    client = TestClient(app)

    # Without login - should fail
    response = client.get('/api/me')
    assert response.status_code == 401

    # With login - should succeed
    client.post('/api/login', json={'username': 'testuser', 'password': 'pass'})
    response = client.get('/api/me')
    assert response.status_code == 200
    assert response.json()['username'] == 'testuser'
    assert response.json()['role'] == 'officer'


def test_error_responses_dont_leak_secrets(tmp_path):
    """Test that error responses never expose passwords or paths."""
    config = Config(storage=StorageConfig(root=tmp_path))
    app = create_app(config=config)

    from fastapi.testclient import TestClient
    client = TestClient(app)

    # Try various endpoints that might error
    responses = [
        client.get('/api/me'),
        client.post('/api/login', json={'username': 'fake', 'password': 'secret123'}),
        client.get('/api/data'),
    ]

    for response in responses:
        response_text = response.text.lower()
        # Ensure no sensitive data in responses
        assert 'secret123' not in response_text
        assert 'password' not in response_text or 'password' in response.url
        assert 'd:/' not in response_text
        assert 'c:/' not in response_text
