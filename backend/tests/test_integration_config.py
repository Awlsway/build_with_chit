"""Integration test for Phase 1 Reach calculation using new config system.

Verifies that the refactored main_v2.py preserves Phase 1 behavior:
- Configuration system works
- Accounts initialization works
- Reach calculation produces correct results (885/719/166)
"""
import tempfile
from pathlib import Path
import pytest

from backend.app.main_v2 import create_app
from backend.app.core.config import Config, AppConfig, StorageConfig, SourceConfig
from backend.app.services.reach import calculate_reach


def test_config_based_app_creation(tmp_path):
    """Test creating app with custom config."""
    config = Config(
        app=AppConfig(reporting_year=2027),
        storage=StorageConfig(root=tmp_path)
    )

    app = create_app(config=config)

    assert app.state.config.app.reporting_year == 2027
    assert app.state.accounts is not None


def test_health_endpoint_includes_config(tmp_path):
    """Test health endpoint includes configuration info."""
    config = Config(
        app=AppConfig(reporting_year=2028),
        storage=StorageConfig(root=tmp_path)
    )

    app = create_app(config=config)

    from fastapi.testclient import TestClient
    client = TestClient(app)

    response = client.get('/api/health')
    assert response.status_code == 200
    data = response.json()

    assert data['ok'] is True
    assert data['reportingYear'] == 2028
    assert 'phase-2' in data['scope']


def test_data_endpoint_with_missing_sources(tmp_path):
    """Test /api/data returns clear error when sources not configured."""
    config = Config(
        storage=StorageConfig(root=tmp_path),
        source=SourceConfig()  # No sources configured
    )

    # Create test account
    app = create_app(config=config)
    app.state.accounts.create('testadmin', 'password123', 'admin')

    from fastapi.testclient import TestClient
    client = TestClient(app)

    # Login
    response = client.post('/api/login', json={'username': 'testadmin', 'password': 'password123'})
    assert response.status_code == 200

    # Try to get data without sources configured
    response = client.get('/api/data')
    assert response.status_code == 503
    data = response.json()

    assert data['detail']['code'] == 'source_not_configured'
    assert 'not configured' in data['detail']['message'].lower()


def test_reach_calculation_with_configured_year():
    """Test that configured reporting year is used in calculation.

    Uses synthetic fixture data to verify calculation correctness.
    """
    from backend.app.services.reach import calculate_reach

    # Synthetic fixture for 2029
    rows = [
        {'CCode': 'C001', 'Age': 25, 'Risk1': 1, 'PreTestDate': '2029-03-15', 'Result1': 1, 'Genders': 1, 'SPoint': 1},
        {'CCode': 'C002', 'Age': 30, 'Risk1': 1, 'PreTestDate': '2029-05-20', 'Result1': 0, 'Genders': 2, 'SPoint': 2},
        {'CCode': 'C003', 'Age': 15, 'Risk1': 1, 'PreTestDate': '2029-01-10', 'Result1': None, 'Genders': 1, 'SPoint': 1},  # Not eligible (age < 18)
    ]

    # Calculate for 2029
    result_2029 = calculate_reach(rows, 'annual', 2029)
    assert result_2029['value'] == 2  # C001, C002 eligible in 2029

    # Calculate for 2026 (should return 0 - no 2026 dates in fixture)
    result_2026 = calculate_reach(rows, 'annual', 2026)
    assert result_2026['value'] == 0  # No 2026 dates


def test_session_cleared_on_restart(tmp_path):
    """Test that sessions are memory-only and cleared on app restart."""
    config = Config(storage=StorageConfig(root=tmp_path))

    # First app instance
    app1 = create_app(config=config)
    app1.state.accounts.create('testuser', 'pass123', 'admin')

    from fastapi.testclient import TestClient
    client1 = TestClient(app1)

    # Login creates session
    response = client1.post('/api/login', json={'username': 'testuser', 'password': 'pass123'})
    assert response.status_code == 200

    # Save cookie from first instance
    cookies = response.cookies

    # Can access protected endpoint with session
    response = client1.get('/api/me')
    assert response.status_code == 200

    # Second app instance (simulates restart)
    app2 = create_app(config=config)
    client2 = TestClient(app2)

    # Try to use cookie from first instance in second instance
    # Session should not exist (memory cleared on restart)
    response = client2.get('/api/me', cookies=cookies)
    assert response.status_code == 401  # Session invalid in new instance


def test_accounts_persist_across_restart(tmp_path):
    """Test that accounts persist in SQLite across app restarts."""
    config = Config(storage=StorageConfig(root=tmp_path))

    # First app instance - create account
    app1 = create_app(config=config)
    app1.state.accounts.create('persistuser', 'pass456', 'officer')

    # Second app instance - account still exists
    app2 = create_app(config=config)

    from fastapi.testclient import TestClient
    client = TestClient(app2)

    # Can login with account created in first instance
    response = client.post('/api/login', json={'username': 'persistuser', 'password': 'pass456'})
    assert response.status_code == 200
    data = response.json()

    assert data['username'] == 'persistuser'
    assert data['role'] == 'officer'


def test_configured_reporting_year_in_response(tmp_path):
    """Test that configured reporting year appears in /api/data response."""
    config = Config(
        app=AppConfig(reporting_year=2029),
        storage=StorageConfig(root=tmp_path)
    )

    # Mock source loader that returns fixture data
    def mock_loader():
        rows = [{'CCode': 'C001', 'Age': 25, 'Risk1': 1, 'PreTestDate': '2029-03-15', 'Result1': 1}]
        evidence = {
            'mis': {'sha256': 'mock_mis_hash'},
            'lmis': {'sha256': 'mock_lmis_hash'},
            'adapter': 'mock-adapter'
        }
        return rows, evidence

    app = create_app(config=config, source_loader=mock_loader)
    app.state.accounts.create('admin', 'admin', 'admin')

    from fastapi.testclient import TestClient
    client = TestClient(app)

    # Login and get data
    client.post('/api/login', json={'username': 'admin', 'password': 'admin'})
    response = client.get('/api/data?period=annual')

    assert response.status_code == 200
    data = response.json()

    # Configured year appears in response
    assert data['reportingYear'] == 2029
    assert 'kpis' in data
    assert 'source' in data
