"""Unit tests for state manager and loader (WP-04B).

Tests thread-safe state coordination and background loading orchestration.
"""
import pytest
import threading
import time
from datetime import datetime
from unittest.mock import Mock, patch

from backend.app.services.data_sources import (
    DataSnapshot,
    create_empty_snapshot,
    StateManager,
    DataLoader,
    reset_state_manager,
    reset_data_loader
)


class TestDataSnapshot:
    """Tests for immutable snapshot model."""

    def test_empty_snapshot_creation(self):
        """Empty snapshot has no data."""
        snapshot = create_empty_snapshot(version=0)

        assert snapshot.version == 0
        assert snapshot.is_empty()
        assert not snapshot.has_mis()
        assert not snapshot.has_lmis()
        assert not snapshot.has_pair()
        assert snapshot.get_total_row_count() == 0

    def test_snapshot_immutability(self):
        """Snapshot is immutable (frozen dataclass)."""
        snapshot = create_empty_snapshot(version=0)

        with pytest.raises(AttributeError):
            snapshot.version = 1

    def test_snapshot_with_mis_data(self):
        """Snapshot with MIS data."""
        from backend.app.services.data_sources.snapshot import create_snapshot_with_mis

        mis_data = {'01Client': [{'CCode': '001'}]}
        mis_evidence = {'sha256': 'abc123', 'counts': {'01Client': 1}}

        snapshot = create_snapshot_with_mis(
            version=1,
            mis_data=mis_data,
            mis_evidence=mis_evidence
        )

        assert snapshot.version == 1
        assert snapshot.has_mis()
        assert not snapshot.has_lmis()
        assert not snapshot.is_empty()
        assert snapshot.get_total_row_count() == 1
        assert snapshot.get_mis_source_identity() == 'abc123'

    def test_snapshot_with_lmis_data(self):
        """Snapshot with LMIS data."""
        from backend.app.services.data_sources.snapshot import create_snapshot_with_lmis

        lmis_data = {'Essential': [{'EID': 1}]}
        lmis_evidence = {'sha256': 'def456', 'counts': {'Essential': 1}}

        snapshot = create_snapshot_with_lmis(
            version=1,
            lmis_data=lmis_data,
            lmis_evidence=lmis_evidence
        )

        assert snapshot.version == 1
        assert not snapshot.has_mis()
        assert snapshot.has_lmis()
        assert not snapshot.is_empty()
        assert snapshot.get_total_row_count() == 1
        assert snapshot.get_lmis_source_identity() == 'def456'

    def test_snapshot_with_pair(self):
        """Snapshot with both MIS and LMIS."""
        from backend.app.services.data_sources.snapshot import create_snapshot_with_pair

        mis_data = {'01Client': [{'CCode': '001'}, {'CCode': '002'}]}
        lmis_data = {'Essential': [{'EID': 1}]}
        mis_evidence = {'sha256': 'abc123', 'counts': {'01Client': 2}}
        lmis_evidence = {'sha256': 'def456', 'counts': {'Essential': 1}}

        snapshot = create_snapshot_with_pair(
            version=1,
            mis_data=mis_data,
            lmis_data=lmis_data,
            mis_evidence=mis_evidence,
            lmis_evidence=lmis_evidence
        )

        assert snapshot.version == 1
        assert snapshot.has_mis()
        assert snapshot.has_lmis()
        assert snapshot.has_pair()
        assert snapshot.get_total_row_count() == 3


class TestStateManager:
    """Tests for thread-safe state manager."""

    @pytest.fixture(autouse=True)
    def reset_manager(self):
        """Reset state manager before each test."""
        reset_state_manager()
        yield
        reset_state_manager()

    def test_initial_state_is_empty(self):
        """State manager starts with empty snapshot."""
        manager = StateManager()

        snapshot = manager.get_snapshot()
        assert snapshot.version == 0
        assert snapshot.is_empty()
        assert not manager.has_data()

    def test_atomic_snapshot_swap(self):
        """Snapshot swap is atomic."""
        manager = StateManager()

        new_snapshot = create_empty_snapshot(version=1)
        manager.swap_snapshot(new_snapshot)

        snapshot = manager.get_snapshot()
        assert snapshot.version == 1

    def test_swap_requires_increasing_version(self):
        """Swap rejects non-increasing versions."""
        manager = StateManager()

        snapshot_v1 = create_empty_snapshot(version=1)
        manager.swap_snapshot(snapshot_v1)

        snapshot_v1_again = create_empty_snapshot(version=1)
        with pytest.raises(ValueError, match='must be greater'):
            manager.swap_snapshot(snapshot_v1_again)

    def test_lock_free_reads(self):
        """get_snapshot is lock-free for concurrent reads."""
        manager = StateManager()
        results = []

        def reader():
            for _ in range(100):
                snapshot = manager.get_snapshot()
                results.append(snapshot.version)

        threads = [threading.Thread(target=reader) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # All reads succeeded (1000 total)
        assert len(results) == 1000

    def test_create_next_snapshot_helper(self):
        """create_next_snapshot generates properly versioned snapshots."""
        manager = StateManager()

        # Create and swap v1
        snapshot_v1 = manager.create_next_snapshot(
            mis_data={'01Client': []},
            mis_evidence={'counts': {'01Client': 0}}
        )
        assert snapshot_v1.version == 1
        manager.swap_snapshot(snapshot_v1)

        # Create v2
        snapshot_v2 = manager.create_next_snapshot(
            lmis_data={'Essential': []},
            lmis_evidence={'counts': {'Essential': 0}}
        )
        assert snapshot_v2.version == 2
        # MIS preserved from v1
        assert snapshot_v2.has_mis()
        assert snapshot_v2.has_lmis()

    def test_clear_snapshot(self):
        """clear_snapshot resets to empty state."""
        manager = StateManager()

        # Swap to v1 with data
        snapshot_v1 = create_empty_snapshot(version=1)
        manager.swap_snapshot(snapshot_v1)

        # Clear
        manager.clear_snapshot()

        snapshot = manager.get_snapshot()
        assert snapshot.version == 2
        assert snapshot.is_empty()

    def test_get_statistics(self):
        """get_statistics returns current state info."""
        manager = StateManager()

        stats = manager.get_statistics()

        assert stats['version'] == 0
        assert stats['is_empty'] is True
        assert stats['has_mis'] is False
        assert stats['has_lmis'] is False
        assert stats['total_rows'] == 0


class TestDataLoader:
    """Tests for background data loader."""

    @pytest.fixture(autouse=True)
    def reset_loader(self):
        """Reset loader and state before each test."""
        reset_data_loader()
        reset_state_manager()
        yield
        reset_data_loader()
        reset_state_manager()

    def test_loader_initialization(self):
        """Loader initializes with state manager."""
        loader = DataLoader()

        assert not loader.is_loading()
        assert loader.get_current_operation_id() is None

    def test_load_pair_async_starts_worker(self):
        """load_pair_async starts background worker."""
        loader = DataLoader()

        with patch('backend.app.services.data_sources.loader.read_mis') as mock_mis, \
             patch('backend.app.services.data_sources.loader.read_lmis') as mock_lmis:

            mock_mis.return_value = ({'01Client': []}, {'counts': {'01Client': 0}, 'sha256': 'abc'})
            mock_lmis.return_value = ({'Essential': []}, {'counts': {'Essential': 0}, 'sha256': 'def'})

            operation_id = loader.load_pair_async(
                mis_path='/test/mis.accdb',
                lmis_path='/test/lmis.accdb'
            )

            assert operation_id.startswith('pair-')
            assert loader.is_loading() or loader.wait_for_completion(timeout=2.0)

    def test_concurrent_loads_rejected(self):
        """Only one load operation at a time."""
        loader = DataLoader()

        with patch('backend.app.services.data_sources.loader.read_mis') as mock_mis:
            mock_mis.return_value = ({'01Client': []}, {'counts': {'01Client': 0}, 'sha256': 'abc'})

            # Start first load
            loader.load_mis_async(mis_path='/test/mis1.accdb')

            # Try second load immediately
            with pytest.raises(RuntimeError, match='already in progress'):
                loader.load_mis_async(mis_path='/test/mis2.accdb')

    def test_successful_load_calls_callback(self):
        """Success callback invoked after successful load."""
        loader = DataLoader()
        callback_called = threading.Event()
        result_snapshot = None

        def on_success(snapshot):
            nonlocal result_snapshot
            result_snapshot = snapshot
            callback_called.set()

        with patch('backend.app.services.data_sources.loader.read_mis') as mock_mis:
            mock_mis.return_value = (
                {'01Client': [{'CCode': '001'}]},
                {'counts': {'01Client': 1}, 'sha256': 'abc123'}
            )

            loader.load_mis_async(
                mis_path='/test/mis.accdb',
                on_success=on_success
            )

            # Wait for completion
            assert callback_called.wait(timeout=2.0), "Callback not called"
            assert result_snapshot is not None
            assert result_snapshot.has_mis()

    def test_failed_load_calls_error_callback(self):
        """Failure callback invoked when load fails."""
        loader = DataLoader()
        callback_called = threading.Event()
        result_error = None

        def on_failure(error):
            nonlocal result_error
            result_error = error
            callback_called.set()

        with patch('backend.app.services.data_sources.loader.read_mis') as mock_mis:
            mock_mis.side_effect = ValueError('Invalid database')

            loader.load_mis_async(
                mis_path='/test/mis.accdb',
                on_failure=on_failure
            )

            # Wait for completion
            assert callback_called.wait(timeout=2.0), "Callback not called"
            assert result_error is not None
            assert 'Invalid database' in str(result_error)

    def test_failed_load_preserves_previous_snapshot(self):
        """Failed load does not corrupt current snapshot."""
        manager = StateManager()
        loader = DataLoader(state_manager=manager)

        # Load initial data
        with patch('backend.app.services.data_sources.loader.read_mis') as mock_mis:
            mock_mis.return_value = (
                {'01Client': [{'CCode': '001'}]},
                {'counts': {'01Client': 1}, 'sha256': 'abc123'}
            )

            loader.load_mis_async(mis_path='/test/mis1.accdb')
            loader.wait_for_completion(timeout=2.0)

            snapshot_v1 = manager.get_snapshot()
            assert snapshot_v1.has_mis()
            version_before = snapshot_v1.version

        # Try to load invalid data
        with patch('backend.app.services.data_sources.loader.read_mis') as mock_mis:
            mock_mis.side_effect = ValueError('Invalid database')

            loader.load_mis_async(mis_path='/test/invalid.accdb')
            loader.wait_for_completion(timeout=2.0)

            # Snapshot unchanged
            snapshot_after = manager.get_snapshot()
            assert snapshot_after.version == version_before
            assert snapshot_after.has_mis()
