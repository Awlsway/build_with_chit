"""Write barrier middleware for backup operations.

This middleware blocks write operations during backup to ensure consistent
multi-store snapshots. Read operations continue normally.

Blocked Methods: POST, PUT, PATCH, DELETE
Allowed Methods: GET, HEAD, OPTIONS
Response: 503 Service Unavailable with Retry-After header

The barrier uses a threading lock to coordinate between the backup process
and incoming HTTP requests.
"""

import logging
import time
from threading import RLock
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


logger = logging.getLogger(__name__)


class BackupWriteBarrier:
    """Thread-safe barrier to block write operations during backup.

    Usage:
        barrier = BackupWriteBarrier()

        # In backup process:
        with barrier.acquire():
            # Perform backup operations
            pass

        # In middleware:
        if barrier.is_active() and not is_read_method(request.method):
            return 503 response
    """

    def __init__(self):
        """Initialize the write barrier."""
        self._lock = RLock()
        self._active = False
        self._activated_at = None

    def acquire(self):
        """Acquire the barrier to block writes.

        Returns:
            Context manager that activates barrier on enter and releases on exit

        Example:
            with barrier.acquire():
                # Writes are blocked during this scope
                perform_backup()
        """
        return self._BarrierContext(self)

    def is_active(self) -> bool:
        """Check if barrier is currently active.

        Returns:
            True if writes are blocked, False otherwise
        """
        with self._lock:
            return self._active

    def _activate(self):
        """Activate the barrier (internal use only)."""
        with self._lock:
            self._active = True
            self._activated_at = time.time()
            logger.info("Write barrier activated")

    def _deactivate(self):
        """Deactivate the barrier (internal use only)."""
        with self._lock:
            self._active = False
            duration = time.time() - self._activated_at if self._activated_at else 0
            self._activated_at = None
            logger.info(f"Write barrier deactivated (active for {duration:.2f}s)")

    class _BarrierContext:
        """Context manager for barrier activation."""

        def __init__(self, barrier: 'BackupWriteBarrier'):
            self.barrier = barrier

        def __enter__(self):
            self.barrier._activate()
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            self.barrier._deactivate()
            return False


# Global barrier instance (singleton pattern)
_global_barrier = BackupWriteBarrier()


def get_write_barrier() -> BackupWriteBarrier:
    """Get the global write barrier instance.

    Returns:
        Global BackupWriteBarrier instance
    """
    return _global_barrier


class BackupWriteBarrierMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware that enforces write barrier during backup.

    When barrier is active:
    - Non-read requests (POST/PUT/PATCH/DELETE) return 503
    - Read requests (GET/HEAD/OPTIONS) continue normally
    - 503 responses include Retry-After: 30 header

    Health check and status endpoints are always allowed.
    """

    # Read methods that are always allowed
    READ_METHODS = {"GET", "HEAD", "OPTIONS"}

    # Paths that bypass the barrier (health checks, status)
    BYPASS_PATHS = {
        "/health",
        "/api/status",
        "/api/data-sources/status"
    }

    def __init__(self, app, barrier: BackupWriteBarrier = None):
        """Initialize middleware.

        Args:
            app: FastAPI application
            barrier: BackupWriteBarrier instance (uses global if None)
        """
        super().__init__(app)
        self.barrier = barrier or get_write_barrier()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and enforce write barrier.

        Args:
            request: Incoming HTTP request
            call_next: Next middleware/handler in chain

        Returns:
            Response (503 if barrier blocks, normal response otherwise)
        """
        # Check if barrier is active
        if not self.barrier.is_active():
            # Barrier not active, allow all requests
            return await call_next(request)

        # Barrier is active - check if request should be blocked
        method = request.method.upper()
        path = request.url.path

        # Always allow read methods
        if method in self.READ_METHODS:
            return await call_next(request)

        # Always allow bypass paths
        if path in self.BYPASS_PATHS:
            return await call_next(request)

        # Block write operation during backup
        logger.warning(
            f"Blocked {method} {path} during backup (barrier active)"
        )

        return JSONResponse(
            status_code=503,
            content={
                "error": "service_unavailable",
                "message": "Service temporarily unavailable during backup operation",
                "retry_after": 30
            },
            headers={
                "Retry-After": "30"
            }
        )
