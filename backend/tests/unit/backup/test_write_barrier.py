"""Unit tests for backup write barrier middleware."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock
from fastapi import FastAPI, Request
from starlette.responses import JSONResponse

from app.middleware.backup_barrier import (
    BackupWriteBarrier,
    BackupWriteBarrierMiddleware,
    get_write_barrier
)


@pytest.fixture
def barrier():
    """Create a fresh barrier for each test."""
    return BackupWriteBarrier()


@pytest.fixture
def app():
    """Create FastAPI app for testing."""
    app = FastAPI()

    @app.get("/test")
    async def test_get():
        return {"method": "GET"}

    @app.post("/test")
    async def test_post():
        return {"method": "POST"}

    @app.put("/test")
    async def test_put():
        return {"method": "PUT"}

    @app.delete("/test")
    async def test_delete():
        return {"method": "DELETE"}

    @app.patch("/test")
    async def test_patch():
        return {"method": "PATCH"}

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


class TestBackupWriteBarrier:
    """Tests for BackupWriteBarrier class."""

    def test_barrier_initialization(self, barrier):
        """Barrier should initialize in inactive state."""
        assert barrier.is_active() is False

    def test_barrier_activate(self, barrier):
        """Should activate barrier."""
        barrier._activate()

        assert barrier.is_active() is True

    def test_barrier_deactivate(self, barrier):
        """Should deactivate barrier."""
        barrier._activate()
        assert barrier.is_active() is True

        barrier._deactivate()
        assert barrier.is_active() is False

    def test_barrier_context_manager(self, barrier):
        """Should work as context manager."""
        assert barrier.is_active() is False

        with barrier.acquire():
            # Barrier should be active inside context
            assert barrier.is_active() is True

        # Barrier should be inactive after context
        assert barrier.is_active() is False

    def test_barrier_context_manager_with_exception(self, barrier):
        """Should deactivate barrier even if exception occurs."""
        assert barrier.is_active() is False

        try:
            with barrier.acquire():
                assert barrier.is_active() is True
                raise ValueError("Test exception")
        except ValueError:
            pass

        # Barrier should be deactivated despite exception
        assert barrier.is_active() is False

    def test_barrier_multiple_activations(self, barrier):
        """Should handle multiple activate/deactivate cycles."""
        for _ in range(3):
            assert barrier.is_active() is False

            barrier._activate()
            assert barrier.is_active() is True

            barrier._deactivate()
            assert barrier.is_active() is False

    def test_barrier_nested_context_managers(self, barrier):
        """Should handle nested context managers (each deactivates independently)."""
        assert barrier.is_active() is False

        with barrier.acquire():
            assert barrier.is_active() is True

            with barrier.acquire():
                # Still active in nested context
                assert barrier.is_active() is True

            # Inactive after inner context exits (no RLock counting)
            assert barrier.is_active() is False

        # Still inactive after outer context
        assert barrier.is_active() is False

    def test_get_write_barrier_returns_singleton(self):
        """Should return same barrier instance."""
        barrier1 = get_write_barrier()
        barrier2 = get_write_barrier()

        assert barrier1 is barrier2


class TestBackupWriteBarrierMiddleware:
    """Tests for BackupWriteBarrierMiddleware class."""

    @pytest.mark.anyio
    async def test_middleware_allows_read_methods_when_inactive(self, barrier):
        """Should allow read methods when barrier is inactive."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        # Create mock request
        request = Mock(spec=Request)
        request.method = "GET"
        request.url.path = "/test"

        # Create mock call_next
        call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

        # Process request
        response = await middleware.dispatch(request, call_next)

        # Should call next middleware
        call_next.assert_called_once()
        assert response.status_code == 200

    @pytest.mark.anyio
    async def test_middleware_allows_write_methods_when_inactive(self, barrier):
        """Should allow write methods when barrier is inactive."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        # Create mock request
        request = Mock(spec=Request)
        request.method = "POST"
        request.url.path = "/test"

        # Create mock call_next
        call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

        # Process request
        response = await middleware.dispatch(request, call_next)

        # Should call next middleware
        call_next.assert_called_once()
        assert response.status_code == 200

    @pytest.mark.anyio
    async def test_middleware_allows_read_methods_when_active(self, barrier):
        """Should allow read methods when barrier is active."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        # Activate barrier
        barrier._activate()

        try:
            # Create mock request
            request = Mock(spec=Request)
            request.method = "GET"
            request.url.path = "/test"

            # Create mock call_next
            call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

            # Process request
            response = await middleware.dispatch(request, call_next)

            # Should call next middleware
            call_next.assert_called_once()
            assert response.status_code == 200

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_blocks_post_when_active(self, barrier):
        """Should block POST requests when barrier is active."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        # Activate barrier
        barrier._activate()

        try:
            # Create mock request
            request = Mock(spec=Request)
            request.method = "POST"
            request.url.path = "/test"

            # Create mock call_next
            call_next = AsyncMock()

            # Process request
            response = await middleware.dispatch(request, call_next)

            # Should NOT call next middleware
            call_next.assert_not_called()

            # Should return 503
            assert response.status_code == 503

            # Check response body
            body = response.body.decode()
            assert "unavailable" in body.lower()

            # Check Retry-After header
            assert "Retry-After" in response.headers
            assert response.headers["Retry-After"] == "30"

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_blocks_put_when_active(self, barrier):
        """Should block PUT requests when barrier is active."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            request = Mock(spec=Request)
            request.method = "PUT"
            request.url.path = "/test"

            call_next = AsyncMock()

            response = await middleware.dispatch(request, call_next)

            call_next.assert_not_called()
            assert response.status_code == 503

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_blocks_patch_when_active(self, barrier):
        """Should block PATCH requests when barrier is active."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            request = Mock(spec=Request)
            request.method = "PATCH"
            request.url.path = "/test"

            call_next = AsyncMock()

            response = await middleware.dispatch(request, call_next)

            call_next.assert_not_called()
            assert response.status_code == 503

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_blocks_delete_when_active(self, barrier):
        """Should block DELETE requests when barrier is active."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            request = Mock(spec=Request)
            request.method = "DELETE"
            request.url.path = "/test"

            call_next = AsyncMock()

            response = await middleware.dispatch(request, call_next)

            call_next.assert_not_called()
            assert response.status_code == 503

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_allows_head_when_active(self, barrier):
        """Should allow HEAD requests when barrier is active."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            request = Mock(spec=Request)
            request.method = "HEAD"
            request.url.path = "/test"

            call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

            response = await middleware.dispatch(request, call_next)

            call_next.assert_called_once()
            assert response.status_code == 200

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_allows_options_when_active(self, barrier):
        """Should allow OPTIONS requests when barrier is active."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            request = Mock(spec=Request)
            request.method = "OPTIONS"
            request.url.path = "/test"

            call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

            response = await middleware.dispatch(request, call_next)

            call_next.assert_called_once()
            assert response.status_code == 200

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_bypasses_health_check(self, barrier):
        """Should always allow health check endpoint."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            request = Mock(spec=Request)
            request.method = "POST"  # Even POST to health check
            request.url.path = "/health"

            call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

            response = await middleware.dispatch(request, call_next)

            call_next.assert_called_once()
            assert response.status_code == 200

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_bypasses_status_endpoints(self, barrier):
        """Should always allow status endpoints."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            # Test /api/status
            request = Mock(spec=Request)
            request.method = "POST"
            request.url.path = "/api/status"

            call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

            response = await middleware.dispatch(request, call_next)
            call_next.assert_called_once()

            # Test /api/data-sources/status
            request = Mock(spec=Request)
            request.method = "PUT"
            request.url.path = "/api/data-sources/status"

            call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

            response = await middleware.dispatch(request, call_next)
            assert call_next.call_count == 1

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_case_insensitive_methods(self, barrier):
        """Should handle method names case-insensitively."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            # Test lowercase method
            request = Mock(spec=Request)
            request.method = "get"  # lowercase
            request.url.path = "/test"

            call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

            response = await middleware.dispatch(request, call_next)

            # Should allow (GET is read method)
            call_next.assert_called_once()

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_concurrent_requests(self, barrier):
        """Should handle concurrent requests correctly."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            # Create multiple requests
            read_request = Mock(spec=Request)
            read_request.method = "GET"
            read_request.url.path = "/test"

            write_request = Mock(spec=Request)
            write_request.method = "POST"
            write_request.url.path = "/test"

            call_next = AsyncMock(return_value=JSONResponse({"status": "ok"}))

            # Process concurrently
            read_response, write_response = await asyncio.gather(
                middleware.dispatch(read_request, call_next),
                middleware.dispatch(write_request, call_next)
            )

            # Read should succeed
            assert read_response.status_code == 200

            # Write should be blocked
            assert write_response.status_code == 503

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_error_response_format(self, barrier):
        """Should return properly formatted 503 response."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        barrier._activate()

        try:
            request = Mock(spec=Request)
            request.method = "POST"
            request.url.path = "/test"

            call_next = AsyncMock()

            response = await middleware.dispatch(request, call_next)

            # Verify response format
            assert response.status_code == 503
            assert response.headers["Retry-After"] == "30"

            # Parse JSON body
            import json
            body = json.loads(response.body)

            assert "error" in body
            assert body["error"] == "service_unavailable"
            assert "message" in body
            assert "retry_after" in body
            assert body["retry_after"] == 30

        finally:
            barrier._deactivate()

    @pytest.mark.anyio
    async def test_middleware_uses_global_barrier_by_default(self):
        """Should use global barrier if none provided."""
        middleware = BackupWriteBarrierMiddleware(None)

        # Should use global barrier
        assert middleware.barrier is get_write_barrier()

    @pytest.mark.anyio
    async def test_middleware_uses_provided_barrier(self, barrier):
        """Should use provided barrier instance."""
        middleware = BackupWriteBarrierMiddleware(None, barrier)

        # Should use provided barrier
        assert middleware.barrier is barrier

    def test_barrier_tracks_activation_time(self, barrier):
        """Should track when barrier was activated."""
        import time

        barrier._activate()
        assert barrier._activated_at is not None

        activation_time = barrier._activated_at
        time.sleep(0.1)

        barrier._deactivate()
        assert barrier._activated_at is None

    def test_read_methods_constant(self):
        """Should define correct read methods."""
        middleware = BackupWriteBarrierMiddleware(None)

        assert "GET" in middleware.READ_METHODS
        assert "HEAD" in middleware.READ_METHODS
        assert "OPTIONS" in middleware.READ_METHODS
        assert "POST" not in middleware.READ_METHODS
        assert "PUT" not in middleware.READ_METHODS

    def test_bypass_paths_constant(self):
        """Should define correct bypass paths."""
        middleware = BackupWriteBarrierMiddleware(None)

        assert "/health" in middleware.BYPASS_PATHS
        assert "/api/status" in middleware.BYPASS_PATHS
        assert "/api/data-sources/status" in middleware.BYPASS_PATHS
