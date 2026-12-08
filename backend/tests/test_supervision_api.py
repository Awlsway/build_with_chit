"""Tests for supervision API endpoints - Phase 7 WP-07J.

Tests Excel export functionality and authorization.
"""
import tempfile
from pathlib import Path
import sqlite3
from io import BytesIO
import pytest
import bcrypt
from fastapi import FastAPI
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from backend.app.api.supervision import router as supervision_router
from backend.app.core.config import Config, StorageConfig
from backend.app.services.supervision.supervision_storage import init_supervision_db
from backend.app.services.supervision.repository import SupervisionRepository
from backend.app.services.supervision.service import SupervisionService


@pytest.fixture
def test_app():
    """Create test FastAPI app with supervision router."""
    app = FastAPI()
    app.include_router(supervision_router, prefix="/api/supervision")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)

        # Create config
        storage_config = StorageConfig(root=tmpdir_path)
        app.state.config = Config(storage=storage_config)

        # Create accounts database
        accounts_path = tmpdir_path / 'accounts.db'
        conn = sqlite3.connect(accounts_path)
        try:
            conn.execute('''
                CREATE TABLE users (
                    username TEXT PRIMARY KEY,
                    hash BLOB NOT NULL,
                    role TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1
                )
            ''')

            # Create test users
            test_password = b'password123'
            hashed = bcrypt.hashpw(test_password, bcrypt.gensalt(rounds=4))

            conn.execute('INSERT INTO users VALUES (?, ?, ?, ?)', ('admin', hashed, 'admin', 1))
            conn.execute('INSERT INTO users VALUES (?, ?, ?, ?)', ('alice', hashed, 'officer', 1))
            conn.execute('INSERT INTO users VALUES (?, ?, ?, ?)', ('bob', hashed, 'officer', 1))
            conn.execute('INSERT INTO users VALUES (?, ?, ?, ?)', ('charlie', hashed, 'guest', 1))

            conn.commit()
        finally:
            conn.close()

        # Initialize supervision database
        supervision_db_path = tmpdir_path / 'supervision.db'
        init_supervision_db(supervision_db_path)

        # Create service
        repository = SupervisionRepository(supervision_db_path)
        service = SupervisionService(repository, accounts_path)
        app.state.supervision_service = service

        yield app


@pytest.fixture
def client(test_app):
    """Create test client."""
    return TestClient(test_app)


@pytest.fixture
def sample_draft(test_app):
    """Create a sample draft for testing."""
    service = test_app.state.supervision_service

    # Create draft as alice supervising bob
    alice_user = {'username': 'alice', 'role': 'officer'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-01-15',
        'facility': 'Central Health Center',
        'topics_covered': ['Patient Care', 'Data Quality', 'Stock Management'],
        'observations': 'Good overall performance with attention to detail.',
        'strengths': 'Strong communication skills and thorough documentation.',
        'areas_for_improvement': 'Could improve speed in routine tasks.',
        'action_items': [
            {
                'description': 'Complete refresher training on stock management',
                'due_date': '2026-02-15',
                'status': 'pending'
            },
            {
                'description': 'Submit weekly progress reports',
                'due_date': '2026-01-22',
                'status': 'pending'
            }
        ]
    }

    draft_id = service.create_draft(alice_user, draft_data)
    return draft_id


@pytest.fixture
def minimal_draft(test_app):
    """Create a minimal draft (required fields only)."""
    service = test_app.state.supervision_service

    alice_user = {'username': 'alice', 'role': 'officer'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-01-20',
        'facility': 'District Hospital'
    }

    draft_id = service.create_draft(alice_user, draft_data)
    return draft_id


def test_export_draft_as_supervisor(client, test_app, sample_draft):
    """Test: Supervisor can export their own draft."""
    # Mock authentication as alice (supervisor)
    def mock_require_clinical_access():
        return {'username': 'alice', 'role': 'officer'}

    # Override dependency
    from backend.app.api import supervision
    supervision.require_clinical_access = mock_require_clinical_access

    # Export draft
    response = client.get(f'/api/supervision/drafts/{sample_draft}/export.xlsx')

    assert response.status_code == 200
    assert response.headers['content-type'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    assert 'attachment' in response.headers['content-disposition']
    assert 'supervision_report_' in response.headers['content-disposition']

    # Verify Excel file is valid
    wb = load_workbook(BytesIO(response.content))
    assert wb.active.title == 'Supervision Report'


def test_export_draft_as_supervisee(client, test_app, sample_draft):
    """Test: Supervisee can export draft about them."""
    # Mock authentication as bob (supervisee)
    def mock_require_clinical_access():
        return {'username': 'bob', 'role': 'officer'}

    from backend.app.api import supervision
    supervision.require_clinical_access = mock_require_clinical_access

    response = client.get(f'/api/supervision/drafts/{sample_draft}/export.xlsx')

    assert response.status_code == 200
    assert response.headers['content-type'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def test_export_draft_as_admin(client, test_app, sample_draft):
    """Test: Admin can export any draft."""
    # Mock authentication as admin
    def mock_require_clinical_access():
        return {'username': 'admin', 'role': 'admin'}

    from backend.app.api import supervision
    supervision.require_clinical_access = mock_require_clinical_access

    response = client.get(f'/api/supervision/drafts/{sample_draft}/export.xlsx')

    assert response.status_code == 200
    assert response.headers['content-type'] == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def test_export_draft_unauthorized(client, test_app, sample_draft):
    """Test: Unauthorized user cannot export draft."""
    # Mock authentication as charlie (not involved in draft)
    def mock_require_clinical_access():
        return {'username': 'charlie', 'role': 'guest'}

    from backend.app.api import supervision
    supervision.require_clinical_access = mock_require_clinical_access

    response = client.get(f'/api/supervision/drafts/{sample_draft}/export.xlsx')

    assert response.status_code == 403


def test_export_draft_not_found(client, test_app):
    """Test: Export returns 404 for non-existent draft."""
    def mock_require_clinical_access():
        return {'username': 'alice', 'role': 'officer'}

    from backend.app.api import supervision
    supervision.require_clinical_access = mock_require_clinical_access

    response = client.get('/api/supervision/drafts/nonexistent-id/export.xlsx')

    assert response.status_code == 404


def test_export_excel_contains_all_fields(client, test_app, sample_draft):
    """Test: Excel file contains all draft fields."""
    def mock_require_clinical_access():
        return {'username': 'alice', 'role': 'officer'}

    from backend.app.api import supervision
    supervision.require_clinical_access = mock_require_clinical_access

    response = client.get(f'/api/supervision/drafts/{sample_draft}/export.xlsx')

    assert response.status_code == 200

    # Load Excel file
    wb = load_workbook(BytesIO(response.content))
    ws = wb.active

    # Check header
    assert ws['A1'].value == 'SUPERVISION REPORT'

    # Verify sections exist
    sheet_values = [str(cell.value) for row in ws.iter_rows() for cell in row if cell.value]

    assert 'VISIT DETAILS' in sheet_values
    assert 'alice' in sheet_values  # Supervisor
    assert 'bob' in sheet_values  # Supervisee
    assert 'Central Health Center' in sheet_values  # Facility

    assert 'TOPICS COVERED' in sheet_values
    assert 'Patient Care' in sheet_values

    assert 'OBSERVATIONS' in sheet_values
    assert 'Good overall performance with attention to detail.' in sheet_values

    assert 'STRENGTHS' in sheet_values
    assert 'Strong communication skills and thorough documentation.' in sheet_values

    assert 'AREAS FOR IMPROVEMENT' in sheet_values
    assert 'Could improve speed in routine tasks.' in sheet_values

    assert 'ACTION ITEMS' in sheet_values
    assert 'Complete refresher training on stock management' in sheet_values

    assert 'REPORT METADATA' in sheet_values


def test_export_minimal_draft(client, test_app, minimal_draft):
    """Test: Export works with minimal data (required fields only)."""
    def mock_require_clinical_access():
        return {'username': 'alice', 'role': 'officer'}

    from backend.app.api import supervision
    supervision.require_clinical_access = mock_require_clinical_access

    response = client.get(f'/api/supervision/drafts/{minimal_draft}/export.xlsx')

    assert response.status_code == 200

    # Load Excel file
    wb = load_workbook(BytesIO(response.content))
    ws = wb.active

    # Verify required fields present
    sheet_values = [str(cell.value) for row in ws.iter_rows() for cell in row if cell.value]

    assert 'VISIT DETAILS' in sheet_values
    assert 'alice' in sheet_values
    assert 'bob' in sheet_values
    assert 'District Hospital' in sheet_values

    # Optional sections should not appear
    assert 'TOPICS COVERED' not in sheet_values
    assert 'OBSERVATIONS' not in sheet_values
    assert 'ACTION ITEMS' not in sheet_values


def test_export_filename_format(client, test_app, sample_draft):
    """Test: Export filename has correct format."""
    def mock_require_clinical_access():
        return {'username': 'alice', 'role': 'officer'}

    from backend.app.api import supervision
    supervision.require_clinical_access = mock_require_clinical_access

    response = client.get(f'/api/supervision/drafts/{sample_draft}/export.xlsx')

    assert response.status_code == 200

    disposition = response.headers['content-disposition']
    assert 'filename=' in disposition
    assert 'supervision_report_' in disposition
    assert 'bob' in disposition  # Supervisee name
    assert '.xlsx' in disposition
