"""Test fixtures for WP-05F integration tests.

Provides authenticated test clients with various roles and data states.
"""
import pytest
from pathlib import Path
from datetime import datetime
from fastapi.testclient import TestClient

from app.core.config import Config, StorageConfig, SourceConfig, AppConfig
from app.main_v2 import create_app
from app.services.data_sources import get_state_manager
from app.services.data_sources.snapshot import DataSnapshot


# ============================================================================
# Configuration and App Fixtures
# ============================================================================

@pytest.fixture
def tmp_config(tmp_path):
    """Create temporary test configuration."""
    return Config(
        storage=StorageConfig(root=tmp_path),
        source=SourceConfig(mis_path=None, lmis_path=None),
        app=AppConfig(reporting_year=2026, adapter='ado-ace16')
    )


@pytest.fixture
def test_app(tmp_config):
    """Create test application with temporary storage."""
    app = create_app(config=tmp_config)

    # Create test users
    app.state.accounts.create('admin1', 'admin_pass', 'admin')
    app.state.accounts.create('officer1', 'officer_pass', 'officer')
    app.state.accounts.create('guest1', 'guest_pass', 'guest')

    return app


# ============================================================================
# Unauthenticated Client
# ============================================================================

@pytest.fixture
def client_unauthenticated(test_app):
    """TestClient without authentication (no login)."""
    return TestClient(test_app)


# ============================================================================
# Authenticated Clients (No Data)
# ============================================================================

@pytest.fixture
def client_guest(test_app):
    """TestClient authenticated as guest role (no data)."""
    client = TestClient(test_app)
    response = client.post('/api/login', json={'username': 'guest1', 'password': 'guest_pass'})
    assert response.status_code == 200
    return client


@pytest.fixture
def client_officer_no_data(test_app):
    """TestClient authenticated as officer role, no data loaded."""
    client = TestClient(test_app)
    response = client.post('/api/login', json={'username': 'officer1', 'password': 'officer_pass'})
    assert response.status_code == 200
    return client


@pytest.fixture
def client_admin_no_data(test_app):
    """TestClient authenticated as admin role, no data loaded."""
    client = TestClient(test_app)
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'admin_pass'})
    assert response.status_code == 200
    return client


# ============================================================================
# Test Data Fixtures
# ============================================================================

@pytest.fixture
def mock_mis_data():
    """Minimal mock MIS data for testing."""
    return {
        '01Client': [
            {
                'RegNo': 'P00001',
                'RegDate': datetime(2026, 1, 15),
                'Gender': 'Male',
                'AgeGroup': '25-49',
                'ServicePoint': 'DIC',
                'Risk1': 1,
                'Risk2': 0,
                'Risk3': 0
            },
            {
                'RegNo': 'P00002',
                'RegDate': datetime(2026, 3, 20),
                'Gender': 'Female',
                'AgeGroup': '15-24',
                'ServicePoint': 'Outreach',
                'Risk1': 1,
                'Risk2': 0,
                'Risk3': 0
            },
            {
                'RegNo': 'P00003',
                'RegDate': datetime(2026, 8, 10),
                'Gender': 'Male',
                'AgeGroup': '50+',
                'ServicePoint': 'DIC',
                'Risk1': 1,
                'Risk2': 0,
                'Risk3': 0
            }
        ],
        '02Service': [
            {'RegNo': 'P00001', 'ServiceDate': datetime(2026, 1, 15), 'Service': 'HIV Testing'},
            {'RegNo': 'P00002', 'ServiceDate': datetime(2026, 3, 20), 'Service': 'Condom Distribution'}
        ],
        '05RiskRecode': [
            {'Risk': 1, 'RiskName': 'PWID'},
            {'Risk': 2, 'RiskName': 'FSW'},
            {'Risk': 3, 'RiskName': 'MSM'}
        ]
    }


@pytest.fixture
def mock_mis_evidence():
    """Minimal mock MIS evidence."""
    return {
        'sha256': 'test_mis_hash_123',
        'schema': {'01Client': ['RegNo', 'RegDate', 'Gender'], '02Service': ['RegNo', 'ServiceDate']},
        'counts': {'01Client': 3, '02Service': 2, '05RiskRecode': 3},
        'warnings': []
    }


@pytest.fixture
def mock_lmis_data():
    """Minimal mock LMIS data for testing."""
    return {
        '5Receive': [
            {'TranDate': datetime(2026, 1, 10), 'ItemID': 'COND-M', 'Quantity': 1000, 'Store': 'Main'},
            {'TranDate': datetime(2026, 2, 15), 'ItemID': 'SYRINGE-5ML', 'Quantity': 500, 'Store': 'Main'}
        ],
        '6Issue': [
            {'TranDate': datetime(2026, 1, 20), 'ItemID': 'COND-M', 'Quantity': 100, 'Store': 'Main'}
        ],
        '7Consumption': [
            {'MonthYear': datetime(2026, 1, 1), 'ItemID': 'COND-M', 'Quantity': 200}
        ],
        '2Description': [
            {'DesID': 1, 'ItemID': 'COND-M', 'Description': 'Male Condoms', 'EID': 1},
            {'DesID': 2, 'ItemID': 'SYRINGE-5ML', 'Description': '5ml Syringe', 'EID': 2}
        ],
        'Essential': [
            {'EID': 1, 'EName': 'Essential'},
            {'EID': 2, 'EName': 'Non-Essential'}
        ]
    }


@pytest.fixture
def mock_lmis_evidence():
    """Minimal mock LMIS evidence."""
    return {
        'sha256': 'test_lmis_hash_456',
        'schema': {'5Receive': ['TranDate', 'ItemID'], '6Issue': ['TranDate', 'ItemID']},
        'counts': {'5Receive': 2, '6Issue': 1, '7Consumption': 1, '2Description': 2, 'Essential': 2},
        'warnings': []
    }


def load_test_snapshot(app, mis_data, lmis_data, mis_evidence, lmis_evidence):
    """Helper: Load test data into state manager."""
    state_manager = get_state_manager()

    # Create snapshot with test data
    snapshot = DataSnapshot(
        version=1,
        timestamp=datetime.now(),
        mis_data=mis_data,
        lmis_data=lmis_data,
        mis_evidence=mis_evidence,
        lmis_evidence=lmis_evidence,
        cutoff=None
    )

    # Swap to new snapshot
    state_manager.swap_snapshot(snapshot)


# ============================================================================
# Authenticated Clients with Test Data
# ============================================================================

@pytest.fixture
def client_officer_with_data(test_app, mock_mis_data, mock_lmis_data, mock_mis_evidence, mock_lmis_evidence):
    """TestClient authenticated as officer with test MIS/LMIS data loaded."""
    # Load test data into state manager
    load_test_snapshot(test_app, mock_mis_data, mock_lmis_data, mock_mis_evidence, mock_lmis_evidence)

    # Authenticate
    client = TestClient(test_app)
    response = client.post('/api/login', json={'username': 'officer1', 'password': 'officer_pass'})
    assert response.status_code == 200

    return client


@pytest.fixture
def client_admin_with_data(test_app, mock_mis_data, mock_lmis_data, mock_mis_evidence, mock_lmis_evidence):
    """TestClient authenticated as admin with test MIS/LMIS data loaded."""
    # Load test data into state manager
    load_test_snapshot(test_app, mock_mis_data, mock_lmis_data, mock_mis_evidence, mock_lmis_evidence)

    # Authenticate
    client = TestClient(test_app)
    response = client.post('/api/login', json={'username': 'admin1', 'password': 'admin_pass'})
    assert response.status_code == 200

    return client


@pytest.fixture
def client_mis_only(test_app, mock_mis_data, mock_mis_evidence):
    """TestClient authenticated as officer with only MIS data (no LMIS)."""
    # Load only MIS data
    load_test_snapshot(test_app, mock_mis_data, None, mock_mis_evidence, None)

    # Authenticate
    client = TestClient(test_app)
    response = client.post('/api/login', json={'username': 'officer1', 'password': 'officer_pass'})
    assert response.status_code == 200

    return client


# ============================================================================
# Performance Testing Fixtures
# ============================================================================

@pytest.fixture
def perf_client_with_data(client_officer_with_data):
    """Alias for performance testing (same as officer_with_data)."""
    return client_officer_with_data
