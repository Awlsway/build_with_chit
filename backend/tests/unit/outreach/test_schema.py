"""Unit tests for Outreach schema initialization.

Tests schema creation, WAL mode, foreign keys, indexes, constraints, and idempotency.
"""
import sqlite3
import pytest
from pathlib import Path
from datetime import datetime, timezone
import tempfile
import shutil

from app.repositories.outreach import (
    OutreachStorageRepository,
    init_outreach_db,
    OutreachSchemaVersion,
    TableName,
)


@pytest.fixture
def temp_db_path():
    """Create temporary directory for test database."""
    temp_dir = Path(tempfile.mkdtemp())
    db_path = temp_dir / 'test_outreach.db'

    yield db_path

    # Cleanup
    if db_path.exists():
        db_path.unlink()
    shutil.rmtree(temp_dir)


@pytest.fixture
def storage_repo(temp_db_path):
    """Create OutreachStorageRepository with temporary database."""
    return OutreachStorageRepository(temp_db_path)


class TestSchemaInitialization:
    """Test schema initialization and creation."""

    def test_initialize_creates_database_file(self, storage_repo, temp_db_path):
        """Test that initialize creates the database file."""
        assert not temp_db_path.exists()

        storage_repo.initialize()

        assert temp_db_path.exists()

    def test_initialize_creates_all_tables(self, storage_repo, temp_db_path):
        """Test that all 14 tables are created."""
        storage_repo.initialize()

        conn = sqlite3.connect(temp_db_path)
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row[0] for row in cursor.fetchall()]

            expected_tables = [
                'outreach_audit_events',
                'outreach_backups',
                'outreach_certificate_renewals',
                'outreach_certificate_trust',
                'outreach_certificates',
                'outreach_devices',
                'outreach_encounters',
                'outreach_hotspot_peers',
                'outreach_hotspots',
                'outreach_operations',
                'outreach_pairing_codes',
                'outreach_schema_version',
                'outreach_sync_batches',
                'outreach_workers',
            ]

            assert tables == expected_tables, f"Expected {len(expected_tables)} tables, got {len(tables)}"

        finally:
            conn.close()

    def test_schema_version_is_recorded(self, storage_repo, temp_db_path):
        """Test that schema version 1 is recorded."""
        storage_repo.initialize()

        version = storage_repo.get_schema_version()
        assert version == OutreachSchemaVersion.V1

    def test_schema_version_has_timestamp(self, storage_repo, temp_db_path):
        """Test that schema version record has applied_at timestamp."""
        storage_repo.initialize()

        conn = sqlite3.connect(temp_db_path)
        try:
            cursor = conn.execute(
                'SELECT version, applied_at FROM outreach_schema_version'
            )
            row = cursor.fetchone()

            assert row is not None
            assert row[0] == OutreachSchemaVersion.V1
            assert row[1] is not None  # Timestamp exists

        finally:
            conn.close()

    def test_convenience_function_works(self, temp_db_path):
        """Test init_outreach_db convenience function."""
        init_outreach_db(temp_db_path)

        assert temp_db_path.exists()

        storage_repo = OutreachStorageRepository(temp_db_path)
        version = storage_repo.get_schema_version()
        assert version == OutreachSchemaVersion.V1

    def test_idempotent_initialization(self, storage_repo, temp_db_path):
        """Test that calling initialize multiple times is safe."""
        storage_repo.initialize()
        version1 = storage_repo.get_schema_version()

        # Call again - should not fail
        storage_repo.initialize()
        version2 = storage_repo.get_schema_version()

        assert version1 == version2 == OutreachSchemaVersion.V1


class TestWALMode:
    """Test WAL mode configuration."""

    def test_wal_mode_enabled(self, storage_repo, temp_db_path):
        """Test that WAL mode is enabled."""
        storage_repo.initialize()

        conn = sqlite3.connect(temp_db_path)
        try:
            cursor = conn.execute('PRAGMA journal_mode')
            mode = cursor.fetchone()[0]

            assert mode.lower() == 'wal'

        finally:
            conn.close()

    def test_wal_checkpoint_works(self, storage_repo, temp_db_path):
        """Test that WAL checkpoint executes without error."""
        storage_repo.initialize()

        # Insert some data
        conn = storage_repo.get_connection()
        try:
            conn.execute('''
                INSERT INTO outreach_workers (worker_id, username, created_at, updated_at)
                VALUES (?, ?, ?, ?)
            ''', ('worker-1', 'test_user', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'))
            conn.commit()
        finally:
            conn.close()

        # Checkpoint should work
        storage_repo.checkpoint_wal()

        # Verify data still exists
        conn = storage_repo.get_connection()
        try:
            cursor = conn.execute('SELECT worker_id FROM outreach_workers')
            assert cursor.fetchone() is not None
        finally:
            conn.close()


class TestForeignKeys:
    """Test foreign key constraints."""

    def test_foreign_keys_enabled(self, storage_repo, temp_db_path):
        """Test that foreign keys are enabled."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            cursor = conn.execute('PRAGMA foreign_keys')
            enabled = cursor.fetchone()[0]

            assert enabled == 1

        finally:
            conn.close()

    def test_foreign_key_constraint_enforced(self, storage_repo):
        """Test that foreign key constraints are enforced."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Try to insert hotspot without parent worker - should fail
            with pytest.raises(sqlite3.IntegrityError, match='FOREIGN KEY'):
                conn.execute('''
                    INSERT INTO outreach_hotspots (
                        hotspot_id, worker_id, name, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?)
                ''', (
                    'hotspot-1',
                    'nonexistent-worker',
                    'Test Hotspot',
                    '2026-01-26T10:00:00Z',
                    '2026-01-26T10:00:00Z'
                ))
                conn.commit()

        finally:
            conn.close()

    def test_foreign_key_cascade_delete(self, storage_repo):
        """Test cascade delete on hotspot_peers."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Create worker
            conn.execute('''
                INSERT INTO outreach_workers (worker_id, username, created_at, updated_at)
                VALUES (?, ?, ?, ?)
            ''', ('worker-1', 'test_user', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'))

            # Create hotspot
            conn.execute('''
                INSERT INTO outreach_hotspots (
                    hotspot_id, worker_id, name, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?)
            ''', ('hotspot-1', 'worker-1', 'Test Hotspot', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'))

            # Create peer
            conn.execute('''
                INSERT INTO outreach_hotspot_peers (hotspot_id, peer_label, display_order)
                VALUES (?, ?, ?)
            ''', ('hotspot-1', 'Peer A', 1))

            conn.commit()

            # Verify peer exists
            cursor = conn.execute('SELECT COUNT(*) FROM outreach_hotspot_peers')
            assert cursor.fetchone()[0] == 1

            # Delete hotspot (should cascade to peers)
            conn.execute('DELETE FROM outreach_hotspots WHERE hotspot_id = ?', ('hotspot-1',))
            conn.commit()

            # Verify peer was deleted
            cursor = conn.execute('SELECT COUNT(*) FROM outreach_hotspot_peers')
            assert cursor.fetchone()[0] == 0

        finally:
            conn.close()


class TestIndexes:
    """Test that indexes are created."""

    def test_indexes_created(self, storage_repo, temp_db_path):
        """Test that indexes are created for all tables."""
        storage_repo.initialize()

        conn = sqlite3.connect(temp_db_path)
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%' ORDER BY name"
            )
            indexes = [row[0] for row in cursor.fetchall()]

            # Should have many indexes
            assert len(indexes) > 20

            # Check some key indexes exist
            expected_indexes = [
                'idx_operations_canonical',
                'idx_operations_entity',
                'idx_workers_status',
                'idx_workers_username',
                'idx_hotspots_worker',
                'idx_encounters_worker',
                'idx_encounters_visit_date',
                'idx_devices_verifier',
                'idx_pairing_status',
                'idx_audit_occurred',
            ]

            for expected in expected_indexes:
                assert expected in indexes, f"Missing index: {expected}"

        finally:
            conn.close()

    def test_partial_indexes_created(self, storage_repo, temp_db_path):
        """Test that partial indexes (WHERE deleted_at IS NULL) are created."""
        storage_repo.initialize()

        conn = sqlite3.connect(temp_db_path)
        try:
            # Check for partial index on workers
            cursor = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='index' AND name='idx_workers_status'"
            )
            sql = cursor.fetchone()[0]

            assert 'WHERE deleted_at IS NULL' in sql

        finally:
            conn.close()


class TestConstraints:
    """Test table constraints."""

    def test_check_constraint_entity_type(self, storage_repo):
        """Test CHECK constraint on operations.entity_type."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Create prerequisites
            self._create_test_worker_and_device(conn)
            conn.execute('''
                INSERT INTO outreach_sync_batches (
                    batch_id, device_id, worker_id, received_at, operation_count
                ) VALUES (?, ?, ?, ?, ?)
            ''', ('batch-1', 'device-1', 'worker-1', '2026-01-26T10:00:00Z', 1))

            # Try invalid entity_type - should fail
            with pytest.raises(sqlite3.IntegrityError, match='CHECK'):
                conn.execute('''
                    INSERT INTO outreach_operations (
                        operation_id, sequence, batch_id, device_id, worker_id,
                        entity_type, entity_id, action, revision,
                        payload_json, canonical_hash, received_at, accepted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'op-1', 1, 'batch-1', 'device-1', 'worker-1',
                    'invalid_type', 'entity-1', 'create', 1,
                    '{}', 'hash123', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'
                ))
                conn.commit()

        finally:
            conn.close()

    def test_check_constraint_action(self, storage_repo):
        """Test CHECK constraint on operations.action."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Create prerequisites
            self._create_test_worker_and_device(conn)
            conn.execute('''
                INSERT INTO outreach_sync_batches (
                    batch_id, device_id, worker_id, received_at, operation_count
                ) VALUES (?, ?, ?, ?, ?)
            ''', ('batch-1', 'device-1', 'worker-1', '2026-01-26T10:00:00Z', 1))

            # Try invalid action - should fail
            with pytest.raises(sqlite3.IntegrityError, match='CHECK'):
                conn.execute('''
                    INSERT INTO outreach_operations (
                        operation_id, sequence, batch_id, device_id, worker_id,
                        entity_type, entity_id, action, revision,
                        payload_json, canonical_hash, received_at, accepted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'op-1', 1, 'batch-1', 'device-1', 'worker-1',
                    'worker', 'entity-1', 'invalid_action', 1,
                    '{}', 'hash123', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'
                ))
                conn.commit()

        finally:
            conn.close()

    def test_check_constraint_revision_positive(self, storage_repo):
        """Test CHECK constraint on revision > 0."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Create prerequisites
            self._create_test_worker_and_device(conn)
            conn.execute('''
                INSERT INTO outreach_sync_batches (
                    batch_id, device_id, worker_id, received_at, operation_count
                ) VALUES (?, ?, ?, ?, ?)
            ''', ('batch-1', 'device-1', 'worker-1', '2026-01-26T10:00:00Z', 1))

            # Try revision = 0 - should fail
            with pytest.raises(sqlite3.IntegrityError, match='CHECK'):
                conn.execute('''
                    INSERT INTO outreach_operations (
                        operation_id, sequence, batch_id, device_id, worker_id,
                        entity_type, entity_id, action, revision,
                        payload_json, canonical_hash, received_at, accepted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'op-1', 1, 'batch-1', 'device-1', 'worker-1',
                    'worker', 'entity-1', 'create', 0,
                    '{}', 'hash123', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'
                ))
                conn.commit()

        finally:
            conn.close()

    def test_unique_constraint_canonical_hash(self, storage_repo):
        """Test UNIQUE constraint on operations.canonical_hash."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Create prerequisites
            self._create_test_worker_and_device(conn)
            conn.execute('''
                INSERT INTO outreach_sync_batches (
                    batch_id, device_id, worker_id, received_at, operation_count
                ) VALUES (?, ?, ?, ?, ?)
            ''', ('batch-1', 'device-1', 'worker-1', '2026-01-26T10:00:00Z', 2))

            # Insert first operation
            conn.execute('''
                INSERT INTO outreach_operations (
                    operation_id, sequence, batch_id, device_id, worker_id,
                    entity_type, entity_id, action, revision,
                    payload_json, canonical_hash, received_at, accepted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                'op-1', 1, 'batch-1', 'device-1', 'worker-1',
                'worker', 'entity-1', 'create', 1,
                '{}', 'hash123', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'
            ))
            conn.commit()

            # Try to insert with same canonical_hash - should fail
            with pytest.raises(sqlite3.IntegrityError, match='UNIQUE'):
                conn.execute('''
                    INSERT INTO outreach_operations (
                        operation_id, sequence, batch_id, device_id, worker_id,
                        entity_type, entity_id, action, revision,
                        payload_json, canonical_hash, received_at, accepted_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'op-2', 2, 'batch-1', 'device-1', 'worker-1',
                    'worker', 'entity-2', 'create', 1,
                    '{}', 'hash123',  # Same hash
                    '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'
                ))
                conn.commit()

        finally:
            conn.close()

    def test_not_null_constraints(self, storage_repo):
        """Test NOT NULL constraints on required fields."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Try to insert worker without username - should fail
            with pytest.raises(sqlite3.IntegrityError, match='NOT NULL'):
                conn.execute('''
                    INSERT INTO outreach_workers (worker_id, created_at, updated_at)
                    VALUES (?, ?, ?)
                ''', ('worker-1', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'))
                conn.commit()

        finally:
            conn.close()

    def test_unique_constraint_device_generation(self, storage_repo):
        """Test UNIQUE constraint on (device_id, generation) in certificates."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Create prerequisites
            self._create_test_worker_and_device(conn)

            # Insert first certificate
            conn.execute('''
                INSERT INTO outreach_certificates (
                    device_id, generation, certificate_sha256, issued_at
                ) VALUES (?, ?, ?, ?)
            ''', ('device-1', 1, 'cert-hash-1', '2026-01-26T10:00:00Z'))
            conn.commit()

            # Try to insert another cert with same device_id and generation - should fail
            with pytest.raises(sqlite3.IntegrityError, match='UNIQUE'):
                conn.execute('''
                    INSERT INTO outreach_certificates (
                        device_id, generation, certificate_sha256, issued_at
                    ) VALUES (?, ?, ?, ?)
                ''', ('device-1', 1, 'cert-hash-2', '2026-01-26T10:00:00Z'))
                conn.commit()

        finally:
            conn.close()

    @staticmethod
    def _create_test_worker_and_device(conn: sqlite3.Connection):
        """Helper to create test worker and device."""
        conn.execute('''
            INSERT INTO outreach_workers (worker_id, username, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        ''', ('worker-1', 'test_user', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'))

        conn.execute('''
            INSERT INTO outreach_devices (
                device_id, worker_id, credential_verifier, paired_at
            ) VALUES (?, ?, ?, ?)
        ''', ('device-1', 'worker-1', 'verifier-hash', '2026-01-26T10:00:00Z'))

        conn.commit()


class TestIntegrityCheck:
    """Test database integrity checking."""

    def test_integrity_check_passes(self, storage_repo):
        """Test that integrity check passes on fresh database."""
        storage_repo.initialize()

        is_ok, message = storage_repo.check_integrity()

        assert is_ok is True
        assert message == 'ok'

    def test_integrity_check_nonexistent_db(self, storage_repo):
        """Test integrity check on nonexistent database."""
        # Don't initialize - database doesn't exist

        is_ok, message = storage_repo.check_integrity()

        assert is_ok is False
        assert 'does not exist' in message


class TestSchemaVersionValidation:
    """Test schema version validation."""

    def test_reject_newer_schema(self, storage_repo, temp_db_path):
        """Test that newer schema version is rejected."""
        storage_repo.initialize()

        # Manually insert a newer schema version
        conn = sqlite3.connect(temp_db_path)
        try:
            conn.execute(
                'INSERT INTO outreach_schema_version (version) VALUES (?)',
                (99,)  # Future version
            )
            conn.commit()
        finally:
            conn.close()

        # Try to initialize again - should fail
        with pytest.raises(RuntimeError, match='newer than supported'):
            storage_repo.initialize()

    def test_reject_invalid_schema_version(self, storage_repo, temp_db_path):
        """Test that invalid schema version (< 1) is rejected."""
        storage_repo.initialize()

        # Manually set invalid version
        conn = sqlite3.connect(temp_db_path)
        try:
            conn.execute('DELETE FROM outreach_schema_version')
            conn.execute(
                'INSERT INTO outreach_schema_version (version) VALUES (?)',
                (0,)  # Invalid
            )
            conn.commit()
        finally:
            conn.close()

        # Try to initialize again - should fail
        with pytest.raises(RuntimeError, match='Invalid.*schema version'):
            storage_repo.initialize()


class TestConnectionManagement:
    """Test connection management."""

    def test_get_connection_returns_configured_connection(self, storage_repo):
        """Test that get_connection returns properly configured connection."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Check row factory is set
            assert conn.row_factory == sqlite3.Row

            # Check foreign keys enabled
            cursor = conn.execute('PRAGMA foreign_keys')
            assert cursor.fetchone()[0] == 1

        finally:
            conn.close()

    def test_get_connection_before_init_fails(self, storage_repo):
        """Test that get_connection fails if database not initialized."""
        # Don't initialize

        with pytest.raises(RuntimeError, match='not initialized'):
            storage_repo.get_connection()

    def test_row_factory_dict_access(self, storage_repo):
        """Test that row factory allows dict-like access."""
        storage_repo.initialize()

        conn = storage_repo.get_connection()
        try:
            # Insert test data
            conn.execute('''
                INSERT INTO outreach_workers (worker_id, username, created_at, updated_at)
                VALUES (?, ?, ?, ?)
            ''', ('worker-1', 'test_user', '2026-01-26T10:00:00Z', '2026-01-26T10:00:00Z'))
            conn.commit()

            # Query with dict-like access
            cursor = conn.execute('SELECT worker_id, username FROM outreach_workers')
            row = cursor.fetchone()

            assert row['worker_id'] == 'worker-1'
            assert row['username'] == 'test_user'

        finally:
            conn.close()
