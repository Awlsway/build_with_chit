"""Tests for supervision service layer."""
import tempfile
from pathlib import Path
import sqlite3
from datetime import date, timedelta
import pytest
import bcrypt

from app.services.supervision.supervision_storage import init_supervision_db
from app.services.supervision.repository import SupervisionRepository
from app.services.supervision.service import (
    SupervisionService,
    ValidationError,
    AuthorizationError,
    NotFoundError
)


@pytest.fixture
def accounts_db():
    """Create temporary accounts database with test users."""
    with tempfile.TemporaryDirectory() as tmpdir:
        accounts_path = Path(tmpdir) / 'accounts.db'

        # Create accounts database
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
            conn.execute('INSERT INTO users VALUES (?, ?, ?, ?)', ('inactive', hashed, 'officer', 0))

            conn.commit()
        finally:
            conn.close()

        yield accounts_path


@pytest.fixture
def service(accounts_db):
    """Create supervision service with test database."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'
        init_supervision_db(db_path)
        repo = SupervisionRepository(db_path)
        yield SupervisionService(repo, accounts_db)


def test_create_draft_success(service):
    """Test successful draft creation."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(current_user, draft_data)
    assert draft_id is not None


def test_create_draft_validates_supervisor_role(service):
    """Test that admins and officers can create drafts, guests cannot (Phase 7 UAT Fix revised)."""
    # Guest should be denied
    current_user = {'username': 'charlie', 'role': 'guest'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    with pytest.raises(AuthorizationError, match='lacks supervisor role'):
        service.create_draft(current_user, draft_data)

    # Officer should be allowed (Phase 7 UAT Fix revised)
    current_user = {'username': 'alice', 'role': 'officer'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }
    draft_id = service.create_draft(current_user, draft_data)
    assert draft_id is not None


def test_create_draft_prevents_self_supervision(service):
    """Test that supervisor cannot supervise themselves."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'admin',  # Same as supervisor
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    with pytest.raises(ValidationError, match='cannot supervise themselves'):
        service.create_draft(current_user, draft_data)


def test_create_draft_validates_supervisee_exists(service):
    """Test that supervisee must exist."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'nonexistent',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    with pytest.raises(ValidationError, match='User not found or inactive'):
        service.create_draft(current_user, draft_data)


def test_create_draft_rejects_inactive_supervisee(service):
    """Test that inactive users cannot be supervised."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'inactive',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    with pytest.raises(ValidationError, match='User not found or inactive'):
        service.create_draft(current_user, draft_data)


def test_create_draft_prevents_future_date(service):
    """Test that visit date cannot be in future."""
    current_user = {'username': 'admin', 'role': 'admin'}
    future_date = (date.today() + timedelta(days=1)).isoformat()

    draft_data = {
        'supervisee': 'bob',
        'visit_date': future_date,
        'facility': 'Central HC'
    }

    with pytest.raises(ValidationError, match='cannot be in future'):
        service.create_draft(current_user, draft_data)


def test_create_draft_validates_visit_date_format(service):
    """Test that visit date must be valid ISO format."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': 'invalid-date',
        'facility': 'Central HC'
    }

    with pytest.raises(ValidationError, match='Invalid visit_date format'):
        service.create_draft(current_user, draft_data)


def test_create_draft_requires_facility(service):
    """Test that facility is required."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01'
        # facility missing
    }

    with pytest.raises(ValidationError, match='facility is required'):
        service.create_draft(current_user, draft_data)


def test_create_draft_validates_action_items(service):
    """Test action item validation."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC',
        'action_items': [
            {'description': ''},  # Empty description
            {'description': 'Valid task', 'due_date': '2026-12-15'}
        ]
    }

    with pytest.raises(ValidationError, match='description required'):
        service.create_draft(current_user, draft_data)


def test_create_draft_validates_action_item_dates(service):
    """Test action item due date validation."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC',
        'action_items': [
            {'description': 'Task', 'due_date': 'invalid-date'}
        ]
    }

    with pytest.raises(ValidationError, match='Invalid due_date format'):
        service.create_draft(current_user, draft_data)


def test_get_draft_success(service):
    """Test successful draft retrieval."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(current_user, draft_data)
    draft = service.get_draft(current_user, draft_id)

    assert draft['id'] == draft_id
    assert draft['supervisor'] == 'admin'
    assert draft['supervisee'] == 'bob'


def test_get_draft_not_found(service):
    """Test getting non-existent draft."""
    current_user = {'username': 'admin', 'role': 'admin'}

    with pytest.raises(NotFoundError):
        service.get_draft(current_user, 'non-existent-id')


def test_get_draft_authorization_supervisor_can_view(service):
    """Test that supervisor can view their draft."""
    supervisor = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(supervisor, draft_data)
    draft = service.get_draft(supervisor, draft_id)

    assert draft is not None


def test_get_draft_authorization_supervisee_can_view(service):
    """Test that supervisee can view draft about them."""
    supervisor = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(supervisor, draft_data)

    # Bob (supervisee) should be able to view
    supervisee = {'username': 'bob', 'role': 'officer'}
    draft = service.get_draft(supervisee, draft_id)

    assert draft is not None


def test_get_draft_authorization_admin_can_view(service):
    """Test that admin can view any draft."""
    supervisor = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(supervisor, draft_data)

    # Admin should be able to view
    admin = {'username': 'admin', 'role': 'admin'}
    draft = service.get_draft(admin, draft_id)

    assert draft is not None


def test_get_draft_authorization_other_user_denied(service):
    """Test that other users cannot view draft."""
    supervisor = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(supervisor, draft_data)

    # Charlie (not involved) should not be able to view
    other_user = {'username': 'charlie', 'role': 'guest'}

    with pytest.raises(AuthorizationError):
        service.get_draft(other_user, draft_id)


def test_update_draft_success(service):
    """Test successful draft update."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(current_user, draft_data)

    updates = {
        'observations': 'Added observations',
        'strengths': 'Good clinical skills'
    }

    updated = service.update_draft(current_user, draft_id, updates)

    assert updated['observations'] == 'Added observations'
    assert updated['strengths'] == 'Good clinical skills'


def test_update_draft_only_creator_can_edit(service):
    """Test that only creator can edit draft."""
    creator = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(creator, draft_data)

    # Bob (supervisee) should not be able to edit
    other_user = {'username': 'bob', 'role': 'officer'}
    updates = {'observations': 'Trying to edit'}

    with pytest.raises(AuthorizationError, match='Only the creator can edit'):
        service.update_draft(other_user, draft_id, updates)


def test_update_draft_validates_supervisee_exists(service):
    """Test that updated supervisee must exist."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(current_user, draft_data)
    updates = {'supervisee': 'nonexistent'}

    with pytest.raises(ValidationError, match='User not found'):
        service.update_draft(current_user, draft_id, updates)


def test_update_draft_prevents_self_supervision(service):
    """Test that update cannot create self-supervision."""
    current_user = {'username': 'admin', 'role': 'admin'}
    draft_data = {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    draft_id = service.create_draft(current_user, draft_data)
    updates = {'supervisee': 'admin'}  # Try to supervise self

    with pytest.raises(ValidationError, match='cannot supervise themselves'):
        service.update_draft(current_user, draft_id, updates)


def test_list_drafts_admin_sees_own_drafts(service):
    """Test that admin sees only their own drafts."""
    admin = {'username': 'admin', 'role': 'admin'}

    # Admin creates drafts
    service.create_draft(admin, {
        'supervisee': 'charlie',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    service.create_draft(admin, {
        'supervisee': 'bob',
        'visit_date': '2026-12-02',
        'facility': 'District HC'
    })

    # Admin should see their own drafts
    admin_drafts = service.list_drafts(admin)
    assert len(admin_drafts) == 2
    assert all(draft['supervisor'] == 'admin' for draft in admin_drafts)


def test_list_drafts_admin_sees_all(service):
    """Test that admin sees all drafts."""
    admin = {'username': 'admin', 'role': 'admin'}

    # Create multiple drafts as admin
    service.create_draft(admin, {
        'supervisee': 'charlie',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    service.create_draft(admin, {
        'supervisee': 'bob',
        'visit_date': '2026-12-02',
        'facility': 'District HC'
    })

    # Admin should see all
    admin_drafts = service.list_drafts(admin)
    assert len(admin_drafts) == 2


def test_list_drafts_with_filters(service):
    """Test listing drafts with filters."""
    admin = {'username': 'admin', 'role': 'admin'}

    # Create multiple drafts
    service.create_draft(admin, {
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    service.create_draft(admin, {
        'supervisee': 'charlie',
        'visit_date': '2026-12-02',
        'facility': 'District HC'
    })

    # Filter by supervisee
    filtered = service.list_drafts(admin, supervisee='bob')
    assert len(filtered) == 1
    assert filtered[0]['supervisee'] == 'bob'
