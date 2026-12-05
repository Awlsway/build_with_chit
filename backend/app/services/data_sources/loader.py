"""Background data loader with worker thread and COM initialization.

Implements Decision 11 (Worker thread with COM) for non-blocking ADO operations.
Loads MIS/LMIS databases in background while keeping main thread responsive.
"""
import threading
import logging
from pathlib import Path
from typing import Optional, Callable
from datetime import datetime

from .state_manager import StateManager, get_state_manager
from .snapshot import DataSnapshot, create_empty_snapshot
from .mis_reader import read_mis
from .lmis_reader import read_lmis
from .cutoff_detector import detect_cutoff_from_data


logger = logging.getLogger(__name__)


class LoadOperation:
    """Represents a single load operation with result callback."""

    def __init__(
        self,
        operation_id: str,
        mis_path: Optional[str] = None,
        lmis_path: Optional[str] = None,
        mis_password: str = "",
        lmis_password: str = "",
        on_success: Optional[Callable[[DataSnapshot], None]] = None,
        on_failure: Optional[Callable[[Exception], None]] = None
    ):
        """Initialize load operation.

        Args:
            operation_id: Unique identifier for this operation
            mis_path: Path to MIS database (None to skip)
            lmis_path: Path to LMIS database (None to skip)
            mis_password: MIS database password
            lmis_password: LMIS database password
            on_success: Callback when load succeeds
            on_failure: Callback when load fails
        """
        self.operation_id = operation_id
        self.mis_path = mis_path
        self.lmis_path = lmis_path
        self.mis_password = mis_password
        self.lmis_password = lmis_password
        self.on_success = on_success
        self.on_failure = on_failure
        self.started_at = datetime.now()


class DataLoader:
    """Background data loader with worker thread.

    Implements non-blocking loading per Decision 11 (Worker thread with COM).
    ADO operations require thread-affinity COM initialization.

    Thread Safety:
        - Load operations run on dedicated worker thread
        - Main thread remains responsive
        - State updates via StateManager's atomic swaps
    """

    def __init__(self, state_manager: Optional[StateManager] = None):
        """Initialize data loader.

        Args:
            state_manager: State coordinator (uses global singleton if None)
        """
        self._state = state_manager or get_state_manager()
        self._worker: Optional[threading.Thread] = None
        self._worker_lock = threading.Lock()
        self._current_operation: Optional[LoadOperation] = None
        self._stop_flag = threading.Event()

        # State tracking for status API
        self._last_state: str = 'idle'  # idle, loading, success, failed
        self._last_error: Optional[Exception] = None
        self._state_lock = threading.Lock()

    def load_pair_async(
        self,
        mis_path: str,
        lmis_path: str,
        mis_password: str = "",
        lmis_password: str = "",
        on_success: Optional[Callable[[DataSnapshot], None]] = None,
        on_failure: Optional[Callable[[Exception], None]] = None
    ) -> str:
        """Load MIS and LMIS pair in background.

        Args:
            mis_path: Path to MIS database
            lmis_path: Path to LMIS database
            mis_password: MIS database password
            lmis_password: LMIS database password
            on_success: Optional callback when load succeeds
            on_failure: Optional callback when load fails

        Returns:
            Operation ID

        Raises:
            RuntimeError: If another load is already in progress
        """
        operation = LoadOperation(
            operation_id=f'pair-{datetime.now().timestamp()}',
            mis_path=mis_path,
            lmis_path=lmis_path,
            mis_password=mis_password,
            lmis_password=lmis_password,
            on_success=on_success,
            on_failure=on_failure
        )

        self._start_operation(operation)
        return operation.operation_id

    def load_mis_async(
        self,
        mis_path: str,
        mis_password: str = "",
        on_success: Optional[Callable[[DataSnapshot], None]] = None,
        on_failure: Optional[Callable[[Exception], None]] = None
    ) -> str:
        """Load MIS only in background, preserving LMIS.

        Args:
            mis_path: Path to MIS database
            mis_password: MIS database password
            on_success: Optional callback when load succeeds
            on_failure: Optional callback when load fails

        Returns:
            Operation ID

        Raises:
            RuntimeError: If another load is already in progress
        """
        operation = LoadOperation(
            operation_id=f'mis-{datetime.now().timestamp()}',
            mis_path=mis_path,
            mis_password=mis_password,
            on_success=on_success,
            on_failure=on_failure
        )

        self._start_operation(operation)
        return operation.operation_id

    def load_lmis_async(
        self,
        lmis_path: str,
        lmis_password: str = "",
        on_success: Optional[Callable[[DataSnapshot], None]] = None,
        on_failure: Optional[Callable[[Exception], None]] = None
    ) -> str:
        """Load LMIS only in background, preserving MIS.

        Args:
            lmis_path: Path to LMIS database
            lmis_password: LMIS database password
            on_success: Optional callback when load succeeds
            on_failure: Optional callback when load fails

        Returns:
            Operation ID

        Raises:
            RuntimeError: If another load is already in progress
        """
        operation = LoadOperation(
            operation_id=f'lmis-{datetime.now().timestamp()}',
            lmis_path=lmis_path,
            lmis_password=lmis_password,
            on_success=on_success,
            on_failure=on_failure
        )

        self._start_operation(operation)
        return operation.operation_id

    def _start_operation(self, operation: LoadOperation) -> None:
        """Start a load operation on worker thread.

        Args:
            operation: Load operation to execute

        Raises:
            RuntimeError: If another load is already in progress
        """
        with self._worker_lock:
            if self._worker is not None and self._worker.is_alive():
                raise RuntimeError('Another load operation is already in progress')

            self._current_operation = operation
            self._stop_flag.clear()

            # Start worker thread
            self._worker = threading.Thread(
                target=self._worker_main,
                args=(operation,),
                name=f'data-loader-{operation.operation_id}',
                daemon=True
            )
            self._worker.start()

            logger.info(f'Started load operation: {operation.operation_id}')

    def _worker_main(self, operation: LoadOperation) -> None:
        """Worker thread main function with COM initialization.

        Implements Decision 11: Worker thread with COM initialization for ADO.

        Args:
            operation: Load operation to execute
        """
        try:
            # Set loading state
            with self._state_lock:
                self._last_state = 'loading'
                self._last_error = None

            # Initialize COM for this thread (required for ADO)
            from backend.app.repositories.windows_automation import initialize_com
            initialize_com()

            logger.info(f'Worker thread started for {operation.operation_id}')

            # Execute load operation
            snapshot = self._execute_load(operation)

            # Atomically swap to new snapshot
            self._state.swap_snapshot(snapshot)

            # Set success state
            with self._state_lock:
                self._last_state = 'success'
                self._last_error = None

            logger.info(
                f'Load operation {operation.operation_id} completed successfully: '
                f'version {snapshot.version}, {snapshot.get_total_row_count()} total rows'
            )

            # Call success callback if provided
            if operation.on_success:
                try:
                    operation.on_success(snapshot)
                except Exception as e:
                    logger.error(f'Success callback failed: {e}', exc_info=True)

        except Exception as e:
            logger.error(f'Load operation {operation.operation_id} failed: {e}', exc_info=True)

            # Set failed state
            with self._state_lock:
                self._last_state = 'failed'
                self._last_error = e

            # Call failure callback if provided
            if operation.on_failure:
                try:
                    operation.on_failure(e)
                except Exception as callback_error:
                    logger.error(f'Failure callback failed: {callback_error}', exc_info=True)

        finally:
            # Clear current operation
            with self._worker_lock:
                self._current_operation = None

    def _execute_load(self, operation: LoadOperation) -> DataSnapshot:
        """Execute the actual load operation.

        Args:
            operation: Load operation to execute

        Returns:
            New snapshot with loaded data

        Raises:
            ValueError: If validation fails
            RuntimeError: If file read fails
        """
        mis_data = None
        lmis_data = None
        mis_evidence = None
        lmis_evidence = None

        # Load MIS if path provided
        if operation.mis_path:
            logger.info(f'Loading MIS from {operation.mis_path}')
            mis_data, mis_evidence = read_mis(operation.mis_path, operation.mis_password)
            logger.info(
                f'MIS loaded: {sum(mis_evidence["counts"].values())} rows, '
                f'SHA256: {mis_evidence["sha256"][:16]}...'
            )

        # Load LMIS if path provided
        if operation.lmis_path:
            logger.info(f'Loading LMIS from {operation.lmis_path}')
            lmis_data, lmis_evidence = read_lmis(operation.lmis_path, operation.lmis_password)
            logger.info(
                f'LMIS loaded: {sum(lmis_evidence["counts"].values())} rows, '
                f'SHA256: {lmis_evidence["sha256"][:16]}...'
            )

        # Create new snapshot with loaded data
        # Detect cutoff from data (automatic detection from MIS/LMIS dates)
        cutoff = detect_cutoff_from_data(mis_data, lmis_data)
        new_snapshot = self._state.create_next_snapshot(
            mis_data=mis_data,
            lmis_data=lmis_data,
            mis_evidence=mis_evidence,
            lmis_evidence=lmis_evidence,
            cutoff=cutoff
        )

        return new_snapshot

    def is_loading(self) -> bool:
        """Check if a load operation is in progress.

        Returns:
            True if worker thread is active
        """
        with self._worker_lock:
            return self._worker is not None and self._worker.is_alive()

    def get_current_operation_id(self) -> Optional[str]:
        """Get current operation ID if loading.

        Returns:
            Operation ID or None if not loading
        """
        with self._worker_lock:
            if self._current_operation:
                return self._current_operation.operation_id
            return None

    def wait_for_completion(self, timeout: Optional[float] = None) -> bool:
        """Wait for current operation to complete.

        Args:
            timeout: Maximum seconds to wait (None = wait forever)

        Returns:
            True if operation completed, False if timeout
        """
        with self._worker_lock:
            worker = self._worker

        if worker is None:
            return True

        worker.join(timeout=timeout)
        return not worker.is_alive()

    def get_last_state(self) -> str:
        """Get last load operation state.

        Returns:
            One of: 'idle', 'loading', 'success', 'failed'
        """
        with self._state_lock:
            return self._last_state

    def get_last_error(self) -> Optional[Exception]:
        """Get last load error if failed.

        Returns:
            Exception if last load failed, None otherwise
        """
        with self._state_lock:
            return self._last_error


# Global singleton instance
_data_loader: Optional[DataLoader] = None
_loader_lock = threading.Lock()


def get_data_loader() -> DataLoader:
    """Get global data loader singleton.

    Returns:
        Global DataLoader instance

    Thread Safety:
        Lazy initialization with lock. Safe for concurrent access.
    """
    global _data_loader

    if _data_loader is None:
        with _loader_lock:
            if _data_loader is None:
                _data_loader = DataLoader()

    return _data_loader


def reset_data_loader() -> None:
    """Reset global data loader (for testing only).

    Warning:
        Only use in test fixtures. Not safe during normal operation.
    """
    global _data_loader

    with _loader_lock:
        _data_loader = None
