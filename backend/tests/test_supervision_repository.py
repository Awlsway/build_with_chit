"""Tests for supervision repository."""
import tempfile
from pathlib import Path
from datetime import date
import pytest

from backend.app.services.supervision.supervision_storage import init_supervision_db
from backend.app.services.supervision.repository import SupervisionRepository


@pytest.fixture
def repo():
    """Create temporary database and repository."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'
        init_supervision_db(db_path)
        yield SupervisionRepository(db_path)


def test_create_draft_basic(repo):
    """Test creating a basic supervision draft."""
    draft_data = {
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central Health Center'
    }

    draft_id = repo.create_draft(draft_data)

    assert draft_id is not None
    assert len(draft_id) > 0  # UUID format


def test_create_draft_with_full_data(repo):
    """Test creating draft with all fields."""
    draft_data = {
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central Health Center',
        'topics_covered': ['Clinical guidelines', 'Stock management'],
        'observations': 'Good performance overall',
        'strengths': 'Strong clinical skills',
        'areas_for_improvement': 'Documentation timeliness',
        'action_items': [
            {
                'description': 'Complete documentation within 24 hours',
                'due_date': '2026-12-15',
                'status': 'pending'
            },
            {
                'description': 'Attend stock training',
                'due_date': '2026-12-30',
                'status': 'pending'
            }
        ]
    }

    draft_id = repo.create_draft(draft_data)

    # Retrieve and verify
    draft = repo.get_draft_by_id(draft_id)
    assert draft is not None
    assert draft['supervisor'] == 'alice'
    assert draft['supervisee'] == 'bob'
    assert draft['facility'] == 'Central Health Center'
    assert draft['topics_covered'] == ['Clinical guidelines', 'Stock management']
    assert draft['observations'] == 'Good performance overall'
    assert len(draft['action_items']) == 2
    assert draft['action_items'][0]['description'] == 'Complete documentation within 24 hours'


def test_create_draft_missing_required_field(repo):
    """Test that creating draft without required field raises error."""
    # Missing supervisee
    draft_data = {
        'supervisor': 'alice',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }

    with pytest.raises(ValueError, match='Required field missing'):
        repo.create_draft(draft_data)


def test_get_draft_by_id_not_found(repo):
    """Test getting non-existent draft returns None."""
    draft = repo.get_draft_by_id('non-existent-id')
    assert draft is None


def test_update_draft_basic_fields(repo):
    """Test updating draft basic fields."""
    # Create draft
    draft_data = {
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    }
    draft_id = repo.create_draft(draft_data)

    # Update fields
    updates = {
        'facility': 'District Hospital',
        'observations': 'Added observations'
    }
    success = repo.update_draft(draft_id, updates)
    assert success is True

    # Verify updates
    draft = repo.get_draft_by_id(draft_id)
    assert draft['facility'] == 'District Hospital'
    assert draft['observations'] == 'Added observations'
    assert draft['supervisee'] == 'bob'  # Unchanged


def test_update_draft_action_items(repo):
    """Test updating action items."""
    # Create draft with action items
    draft_data = {
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC',
        'action_items': [
            {'description': 'Task 1', 'due_date': '2026-12-15'}
        ]
    }
    draft_id = repo.create_draft(draft_data)

    # Update action items (replace)
    updates = {
        'action_items': [
            {'description': 'New Task 1', 'due_date': '2026-12-20'},
            {'description': 'New Task 2', 'due_date': '2026-12-25'}
        ]
    }
    repo.update_draft(draft_id, updates)

    # Verify
    draft = repo.get_draft_by_id(draft_id)
    assert len(draft['action_items']) == 2
    assert draft['action_items'][0]['description'] == 'New Task 1'
    assert draft['action_items'][1]['description'] == 'New Task 2'


def test_update_draft_not_found(repo):
    """Test updating non-existent draft returns False."""
    success = repo.update_draft('non-existent-id', {'facility': 'New Facility'})
    assert success is False


def test_list_drafts_empty(repo):
    """Test listing drafts when none exist."""
    drafts = repo.list_drafts()
    assert drafts == []


def test_list_drafts_basic(repo):
    """Test listing drafts."""
    # Create multiple drafts
    for i in range(3):
        repo.create_draft({
            'supervisor': 'alice',
            'supervisee': f'user{i}',
            'visit_date': f'2026-12-0{i+1}',
            'facility': 'Central HC'
        })

    drafts = repo.list_drafts()
    assert len(drafts) == 3


def test_list_drafts_filter_by_status(repo):
    """Test filtering drafts by status."""
    # Create drafts (all start as 'draft')
    draft_id1 = repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    draft_id2 = repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'charlie',
        'visit_date': '2026-12-02',
        'facility': 'Central HC'
    })

    # List only drafts
    drafts = repo.list_drafts(status='draft')
    assert len(drafts) == 2


def test_list_drafts_filter_by_supervisee(repo):
    """Test filtering drafts by supervisee."""
    repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'charlie',
        'visit_date': '2026-12-02',
        'facility': 'Central HC'
    })

    # Filter by supervisee
    drafts = repo.list_drafts(supervisee='bob')
    assert len(drafts) == 1
    assert drafts[0]['supervisee'] == 'bob'


def test_list_drafts_filter_by_date_range(repo):
    """Test filtering drafts by date range."""
    repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-11-01',
        'facility': 'Central HC'
    })

    repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-15',
        'facility': 'Central HC'
    })

    # Filter by date range
    drafts = repo.list_drafts(date_from='2026-12-01', date_to='2026-12-10')
    assert len(drafts) == 1
    assert drafts[0]['visit_date'] == '2026-12-01'


def test_list_drafts_pagination(repo):
    """Test draft list pagination."""
    # Create 5 drafts
    for i in range(5):
        repo.create_draft({
            'supervisor': 'alice',
            'supervisee': f'user{i}',
            'visit_date': f'2026-12-{i+1:02d}',
            'facility': 'Central HC'
        })

    # First page
    page1 = repo.list_drafts(limit=2, offset=0)
    assert len(page1) == 2

    # Second page
    page2 = repo.list_drafts(limit=2, offset=2)
    assert len(page2) == 2

    # Third page
    page3 = repo.list_drafts(limit=2, offset=4)
    assert len(page3) == 1


def test_list_drafts_ordered_by_date(repo):
    """Test that drafts are ordered by visit_date DESC."""
    repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-11-01',
        'facility': 'Central HC'
    })

    repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-15',
        'facility': 'Central HC'
    })

    repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    drafts = repo.list_drafts()
    # Should be ordered DESC by visit_date
    assert drafts[0]['visit_date'] == '2026-12-15'
    assert drafts[1]['visit_date'] == '2026-12-01'
    assert drafts[2]['visit_date'] == '2026-11-01'


def test_delete_draft(repo):
    """Test deleting a draft."""
    draft_id = repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    # Delete
    success = repo.delete_draft(draft_id)
    assert success is True

    # Verify deleted
    draft = repo.get_draft_by_id(draft_id)
    assert draft is None


def test_delete_draft_not_found(repo):
    """Test deleting non-existent draft returns False."""
    success = repo.delete_draft('non-existent-id')
    assert success is False


def test_get_draft_status(repo):
    """Test getting draft status."""
    draft_id = repo.create_draft({
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
    })

    status = repo.get_draft_status(draft_id)
    assert status == 'draft'


def test_topics_covered_serialization(repo):
    """Test that topics_covered is properly serialized/deserialized."""
    draft_data = {
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC',
        'topics_covered': ['Topic 1', 'Topic 2', 'Topic 3']
    }

    draft_id = repo.create_draft(draft_data)
    draft = repo.get_draft_by_id(draft_id)

    assert draft['topics_covered'] == ['Topic 1', 'Topic 2', 'Topic 3']
    assert isinstance(draft['topics_covered'], list)


def test_empty_topics_covered(repo):
    """Test handling of empty topics_covered."""
    draft_data = {
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC',
        'topics_covered': []
    }

    draft_id = repo.create_draft(draft_data)
    draft = repo.get_draft_by_id(draft_id)

    assert draft['topics_covered'] == []


def test_null_topics_covered(repo):
    """Test handling of null topics_covered."""
    draft_data = {
        'supervisor': 'alice',
        'supervisee': 'bob',
        'visit_date': '2026-12-01',
        'facility': 'Central HC'
        # topics_covered not provided
    }

    draft_id = repo.create_draft(draft_data)
    draft = repo.get_draft_by_id(draft_id)

    assert draft['topics_covered'] == []
