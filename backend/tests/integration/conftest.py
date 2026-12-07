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
def phase1_mis_data():
    """Phase 1 verified MIS schema data for WP-07A client tests.

    Uses actual Phase 1 ADO schema field names:
    - CCode (MIS ID)
    - CName (client name)
    - RDate (registration date)
    - Genders (int: 1=Male, 2=Female)
    - Age (int)
    """
    return {
        '01Client': [
            {
                'CCode': 'TEST001',
                'CName': 'Test Client One',
                'RDate': datetime(2026, 1, 15),
                'Genders': 1,  # Male
                'Age': 35,
                'Address': '123 Main St, Phone: 09123456789',
                'WardVil': 1,
                'Township': 10,
                'PSite': 'Site A',
                'PYear': 2026,
                'SPoint': 1,
                'Status': 1,
                'Risk1': 1,
                'Risk2': 0,
                'Marrital': 2,  # Married
                'Race': 1,
                'Religion': 1,
                'Education': 3,
                'Occupation': 2,
                'Previous HTC Status': 1,
                'Previous HCV Status': 0,
                'Previous HBV Status': 0,
                'ART Status': 0,
                'MMT Status': 1,
                'Remark': 'Test remark for client one'
            },
            {
                'CCode': 'TEST002',
                'CName': 'Test Client Two',
                'RDate': datetime(2026, 3, 20),
                'Genders': 2,  # Female
                'Age': 28,
                'Address': '456 Oak Ave',
                'WardVil': 2,
                'Township': 10,
                'PSite': 'Site B',
                'PYear': 2026,
                'SPoint': 2,
                'Status': 1,
                'Risk1': 1,
                'Risk2': 0,
                'Marrital': 1,  # Single
                'Race': 1,
                'Religion': 2,
                'Education': 2,
                'Occupation': 3,
                'Previous HTC Status': 0,
                'Previous HCV Status': 0,
                'Previous HBV Status': 0,
                'ART Status': 0,
                'MMT Status': 0,
                'Remark': None
            },
            {
                'CCode': 'TEST003',
                'CName': 'Test Client Three',
                'RDate': datetime(2026, 8, 10),
                'Genders': 1,  # Male
                'Age': 42,
                'Address': '789 Elm Rd',
                'WardVil': 1,
                'Township': 11,
                'PSite': 'Site A',
                'PYear': 2026,
                'SPoint': 1,
                'Status': 1,
                'Risk1': 1,
                'Risk2': 0,
                'Marrital': 2,
                'Race': 1,
                'Religion': 1,
                'Education': 4,
                'Occupation': 1,
                'Previous HTC Status': 1,
                'Previous HCV Status': 1,
                'Previous HBV Status': 0,
                'ART Status': 1,
                'MMT Status': 1,
                'Remark': None
            }
        ],
        '02IService': [
            {
                'CCode': 'TEST001',
                'SDate': datetime(2026, 1, 15),
                'SType': 1,
                'SPoint': 1,
                'Township': 10,
                'PSite': 'Site A',
                'Remark': 'First visit'
            },
            {
                'CCode': 'TEST001',
                'SDate': datetime(2026, 2, 20),
                'SType': 2,
                'SPoint': 1,
                'Township': 10,
                'PSite': 'Site A',
                'Remark': 'Follow-up'
            },
            {
                'CCode': 'TEST002',
                'SDate': datetime(2026, 3, 20),
                'SType': 1,
                'SPoint': 2,
                'Township': 10,
                'PSite': 'Site B',
                'Remark': None
            },
            {
                'CCode': 'TEST003',
                'SDate': datetime(2026, 8, 10),
                'SType': 1,
                'SPoint': 1,
                'Township': 11,
                'PSite': 'Site A',
                'Remark': 'Initial registration'
            }
        ],
        '05HIV': []  # Required for MIS shape validation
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


@pytest.fixture
def client_officer_with_phase1_mis(test_app, phase1_mis_data):
    """TestClient authenticated as officer with Phase 1 verified MIS schema data.

    For WP-07A client search and details tests.
    Uses actual Phase 1 ADO field names (CCode, CName, RDate, Genders, etc.).
    """
    # Load only MIS data (clients don't need LMIS)
    state_manager = get_state_manager()

    snapshot = DataSnapshot(
        version=1,
        timestamp=datetime.now(),
        mis_data=phase1_mis_data,
        lmis_data=None,
        mis_evidence={'sha256': 'test_phase1_mis', 'schema': {}, 'counts': {'01Client': 3}, 'warnings': []},
        lmis_evidence=None,
        cutoff=None
    )

    state_manager.swap_snapshot(snapshot)

    # Authenticate
    client = TestClient(test_app)
    response = client.post('/api/login', json={'username': 'officer1', 'password': 'officer_pass'})
    assert response.status_code == 200

    return client
