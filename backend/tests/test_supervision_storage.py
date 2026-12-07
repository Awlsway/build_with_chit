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

        # Verify schema version (fresh installs go to V2)
        version = get_schema_version(db_path)
        assert version == SupervisionSchemaVersion.V2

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
            assert 'supervision_comments' in tables  # V2 addition
        finally:
            conn.close()


def test_init_idempotent():
    """Test that initialization is idempotent (safe to call multiple times)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        # Initialize twice
        init_supervision_db(db_path)
        init_supervision_db(db_path)

        # Should still be version 2
        version = get_schema_version(db_path)
        assert version == SupervisionSchemaVersion.V2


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

            # Check required indexes (V1)
            assert 'idx_supervision_status' in indexes
            assert 'idx_supervision_supervisee' in indexes
            assert 'idx_supervision_supervisor' in indexes
            assert 'idx_supervision_visit_date' in indexes
            assert 'idx_action_items_draft' in indexes
            assert 'idx_action_items_status' in indexes

            # Check V2 indexes
            assert 'idx_comments_draft' in indexes
            assert 'idx_comments_author' in indexes
        finally:
            conn.close()


def test_schema_version_tracking():
    """Test schema version tracking."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        # Before initialization
        assert get_schema_version(db_path) is None

        # After initialization (fresh install goes to V2)
        init_supervision_db(db_path)
        assert get_schema_version(db_path) == SupervisionSchemaVersion.V2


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


def test_migration_v1_to_v2():
    """Test migration from V1 to V2 schema."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        # Manually create V1 schema
        conn = sqlite3.connect(db_path)
        try:
            # Create schema_version table
            conn.execute('''
                CREATE TABLE schema_version (
                    version INTEGER NOT NULL,
                    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Create V1 tables
            conn.execute('''
                CREATE TABLE supervision_drafts (
                    id TEXT PRIMARY KEY,
                    supervisor TEXT NOT NULL,
                    supervisee TEXT NOT NULL,
                    visit_date TEXT NOT NULL,
                    facility TEXT NOT NULL,
                    topics_covered TEXT,
                    observations TEXT,
                    strengths TEXT,
                    areas_for_improvement TEXT,
                    status TEXT NOT NULL DEFAULT 'draft',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    issued_at TEXT,
                    CHECK(status IN ('draft', 'issued'))
                )
            ''')

            conn.execute('''
                CREATE TABLE supervision_action_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    draft_id TEXT NOT NULL,
                    description TEXT NOT NULL,
                    due_date TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (draft_id) REFERENCES supervision_drafts(id) ON DELETE CASCADE,
                    CHECK(status IN ('pending', 'completed', 'cancelled'))
                )
            ''')

            # Record V1
            conn.execute('INSERT INTO schema_version (version) VALUES (?)', (SupervisionSchemaVersion.V1,))
            conn.commit()
        finally:
            conn.close()

        # Verify V1
        assert get_schema_version(db_path) == SupervisionSchemaVersion.V1

        # Run initialization (should trigger migration)
        init_supervision_db(db_path)

        # Verify V2
        assert get_schema_version(db_path) == SupervisionSchemaVersion.V2

        # Verify comments table created
        conn = sqlite3.connect(db_path)
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='supervision_comments'"
            )
            assert cursor.fetchone() is not None

            # Verify comment indexes created
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name IN ('idx_comments_draft', 'idx_comments_author')"
            )
            indexes = [row[0] for row in cursor.fetchall()]
            assert 'idx_comments_draft' in indexes
            assert 'idx_comments_author' in indexes
        finally:
            conn.close()


def test_comments_foreign_key_constraints():
    """Test that comments foreign key constraints are defined."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        init_supervision_db(db_path)

        conn = sqlite3.connect(db_path)
        try:
            # Check comments foreign key to supervision_drafts
            cursor = conn.execute("PRAGMA foreign_key_list(supervision_comments)")
            fks = cursor.fetchall()

            assert len(fks) > 0
            # Verify foreign key to supervision_drafts
            assert any(fk[2] == 'supervision_drafts' for fk in fks)
        finally:
            conn.close()


def test_comments_cascade_delete():
    """Test that deleting a draft cascades to comments."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / 'supervision.db'

        init_supervision_db(db_path)

        conn = sqlite3.connect(db_path)
        conn.execute('PRAGMA foreign_keys = ON')  # Enable foreign keys

        try:
            # Insert draft
            draft_id = 'test-draft-123'
            conn.execute('''
                INSERT INTO supervision_drafts (
                    id, supervisor, supervisee, visit_date, facility,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                draft_id, 'alice', 'bob', '2026-12-01', 'Central HC',
                'draft', '2026-12-01T10:00:00Z', '2026-12-01T10:00:00Z'
            ))

            # Insert comment
            conn.execute('''
                INSERT INTO supervision_comments (
                    draft_id, author, comment_text, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?)
            ''', (draft_id, 'alice', 'Test comment', '2026-12-01T10:00:00Z', '2026-12-01T10:00:00Z'))

            conn.commit()

            # Verify comment exists
            cursor = conn.execute('SELECT COUNT(*) FROM supervision_comments WHERE draft_id = ?', (draft_id,))
            assert cursor.fetchone()[0] == 1

            # Delete draft
            conn.execute('DELETE FROM supervision_drafts WHERE id = ?', (draft_id,))
            conn.commit()

            # Verify comment was cascaded deleted
            cursor = conn.execute('SELECT COUNT(*) FROM supervision_comments WHERE draft_id = ?', (draft_id,))
            assert cursor.fetchone()[0] == 0

        finally:
            conn.close()
