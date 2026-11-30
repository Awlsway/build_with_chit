"""Thread-safe state coordinator with atomic snapshot swaps.

Manages current data snapshot with lock-free reads and atomic writes per
Decision 8 (Immutable versioned snapshots).
"""
import threading
from typing import Optional
from .snapshot import DataSnapshot, create_empty_snapshot


class StateManager:
    """Thread-safe state coordinator for data snapshots.

    Provides lock-free reads and atomic writes for concurrent access.
    Implements Decision 8: Immutable versioned snapshots with copy-on-write.

    Thread Safety:
    - get_snapshot(): Lock-free, can be called concurrently
    - swap_snapshot(): Acquires lock for atomic swap
    - Version numbers prevent stale reads
    """

    def __init__(self):
        """Initialize state manager with empty snapshot."""
        self._current: DataSnapshot = create_empty_snapshot(version=0)
        self._lock = threading.Lock()
        self._next_version = 1

    def get_snapshot(self) -> DataSnapshot:
        """Get current snapshot (lock-free read).

        Returns:
            Current immutable snapshot

        Thread Safety:
            Lock-free - can be called concurrently by multiple threads.
            Snapshot immutability guarantees consistency.
        """
        return self._current

    def get_version(self) -> int:
        """Get current snapshot version (lock-free read).

        Returns:
            Current version number
        """
        return self._current.version

    def has_data(self) -> bool:
        """Check if any data is loaded (lock-free).

        Returns:
            True if MIS or LMIS data loaded
        """
        return not self._current.is_empty()

    def swap_snapshot(self, new_snapshot: DataSnapshot) -> None:
        """Atomically swap to new snapshot.

        Args:
            new_snapshot: New immutable snapshot to publish

        Thread Safety:
            Acquires lock for atomic swap. Only one swap at a time.
            In-flight API requests continue reading previous snapshot.

        Raises:
            ValueError: If new snapshot version is not greater than current
        """
        with self._lock:
            if new_snapshot.version <= self._current.version:
                raise ValueError(
                    f'New snapshot version {new_snapshot.version} must be greater '
                    f'than current version {self._current.version}'
                )

            self._current = new_snapshot
            self._next_version = new_snapshot.version + 1

    def create_next_snapshot(
        self,
        mis_data=None,
        lmis_data=None,
        mis_evidence=None,
        lmis_evidence=None,
        cutoff=None
    ) -> DataSnapshot:
        """Create a new snapshot with next version number.

        Helper method for creating properly versioned snapshots.
        Does NOT publish the snapshot - caller must call swap_snapshot().

        Args:
            mis_data: MIS tables (None to preserve current or leave empty)
            lmis_data: LMIS tables (None to preserve current or leave empty)
            mis_evidence: MIS metadata (None to preserve current or leave empty)
            lmis_evidence: LMIS metadata (None to preserve current or leave empty)
            cutoff: Cutoff state (None to preserve current or leave empty)

        Returns:
            New unpublished snapshot with next version number

        Thread Safety:
            Reads current snapshot version without lock (safe for version read).
            Caller must handle swap_snapshot() separately.
        """
        from .snapshot import DataSnapshot
        from datetime import datetime

        with self._lock:
            version = self._next_version
            current = self._current

        # Determine what to include in new snapshot
        # None means preserve from current, explicit values replace
        final_mis_data = mis_data if mis_data is not None else (
            current.mis_data if current.has_mis() else None
        )
        final_lmis_data = lmis_data if lmis_data is not None else (
            current.lmis_data if current.has_lmis() else None
        )
        final_mis_evidence = mis_evidence if mis_evidence is not None else (
            current.mis_evidence if current.has_mis() else None
        )
        final_lmis_evidence = lmis_evidence if lmis_evidence is not None else (
            current.lmis_evidence if current.has_lmis() else None
        )
        final_cutoff = cutoff if cutoff is not None else current.cutoff

        return DataSnapshot(
            version=version,
            timestamp=datetime.now(),
            mis_data=final_mis_data,
            lmis_data=final_lmis_data,
            mis_evidence=final_mis_evidence,
            lmis_evidence=final_lmis_evidence,
            cutoff=final_cutoff
        )

    def clear_snapshot(self) -> None:
        """Clear all data (reset to empty snapshot).

        Creates new empty snapshot with next version number.
        Used by reset operations (WP-04D).

        Thread Safety:
            Acquires lock for atomic swap.
        """
        with self._lock:
            version = self._next_version
            self._current = create_empty_snapshot(version=version)
            self._next_version = version + 1

    def get_statistics(self) -> dict:
        """Get current state statistics (lock-free).

        Returns:
            Dictionary with version, timestamp, row counts, source identities
        """
        snapshot = self._current

        return {
            'version': snapshot.version,
            'timestamp': snapshot.timestamp.isoformat(),
            'has_mis': snapshot.has_mis(),
            'has_lmis': snapshot.has_lmis(),
            'has_pair': snapshot.has_pair(),
            'is_empty': snapshot.is_empty(),
            'total_rows': snapshot.get_total_row_count(),
            'mis_source': snapshot.get_mis_source_identity(),
            'lmis_source': snapshot.get_lmis_source_identity()
        }


# Global singleton instance
_state_manager: Optional[StateManager] = None
_state_manager_lock = threading.Lock()


def get_state_manager() -> StateManager:
    """Get global state manager singleton.

    Returns:
        Global StateManager instance

    Thread Safety:
        Lazy initialization with lock. Safe for concurrent access.
    """
    global _state_manager

    if _state_manager is None:
        with _state_manager_lock:
            if _state_manager is None:
                _state_manager = StateManager()

    return _state_manager


def reset_state_manager() -> None:
    """Reset global state manager (for testing only).

    Warning:
        Only use in test fixtures. Not safe during normal operation.
    """
    global _state_manager

    with _state_manager_lock:
        _state_manager = None
