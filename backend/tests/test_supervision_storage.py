"""Tests for supervision storage initialization."""
import tempfile
from pathlib import Path
import sqlite3
import pytest

from backend.app.services.supervision.supervision_storage import (
    init_supervision_db,
    get_schema_version,
    SupervisionSchemaVersion
)


def test_init_fresh_database():
    """Test initialization of fresh supervision database."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        # Initialize database
        init_supervision_db(db_path)

        # Verify database created
        assert db_path.exists()

        # Verify schema version
        version = get_schema_version(db_path)
        assert version == SupervisionSchemaVersion.V1

        # Verify tables created
        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row[0] for row in cursor.fetchall()]

            assert 'schema_version' in tables
            assert 'supervision_drafts' in tables
            assert 'supervision_action_items' in tables
        finally:
            conn.close()


def test_init_idempotent():
    """Test that initialization is idempotent (safe to call multiple times)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        # Initialize twice
        init_supervision_db(db_path)
        init_supervision_db(db_path)

        # Should still be version 1
        version = get_schema_version(db_path)
        assert version == SupervisionSchemaVersion.V1


def test_indexes_created():
    """Test that all required indexes are created."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        init_supervision_db(db_path)

        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' ORDER BY name"
            )
            indexes = [row[0] for row in cursor.fetchall()]

            # Check required indexes
            assert 'idx_supervision_status' in indexes
            assert 'idx_supervision_supervisee' in indexes
            assert 'idx_supervision_supervisor' in indexes
            assert 'idx_supervision_visit_date' in indexes
            assert 'idx_action_items_draft' in indexes
            assert 'idx_action_items_status' in indexes
        finally:
            conn.close()


def test_schema_version_tracking():
    """Test schema version tracking."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        # Before initialization
        assert get_schema_version(db_path) is None

        # After initialization
        init_supervision_db(db_path)
        assert get_schema_version(db_path) == SupervisionSchemaVersion.V1


def test_foreign_key_constraints():
    """Test that foreign key constraints are defined."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        init_supervision_db(db_path)

        conn = sqlite3.connect(db_path)
        try:
            # Check action_items foreign key to supervision_drafts
            cursor = conn.execute("PRAGMA foreign_key_list(supervision_action_items)")
            fks = cursor.fetchall()

            assert len(fks) > 0
            # Verify foreign key to supervision_drafts
            assert any(fk[2] == 'supervision_drafts' for fk in fks)
        finally:
            conn.close()


def test_check_constraints():
    """Test that CHECK constraints are enforced."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        init_supervision_db(db_path)

        conn = sqlite3.connect(db_path)
        try:
            # Try to insert draft with invalid status
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute('''
                    INSERT INTO supervision_drafts (
                        id, supervisor, supervisee, visit_date, facility,
                        status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'test-id', 'alice', 'bob', '2026-12-01', 'Central HC',
                    'invalid_status', '2026-12-01T10:00:00Z', '2026-12-01T10:00:00Z'
                ))

            # Valid status should work
            conn.execute('''
                INSERT INTO supervision_drafts (
                    id, supervisor, supervisee, visit_date, facility,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                'test-id', 'alice', 'bob', '2026-12-01', 'Central HC',
                'draft', '2026-12-01T10:00:00Z', '2026-12-01T10:00:00Z'
            ))
            conn.commit()
        finally:
            conn.close()
