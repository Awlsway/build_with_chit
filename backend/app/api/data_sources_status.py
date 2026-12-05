"""Data sources status API - exposes loader and snapshot state.

GET /api/data-sources/status - Current loading state and loaded snapshot info.

Phase 4 WP-04B: User-visible loading progress and loaded sources.
"""
from typing import Optional, Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..core.guards import require_clinical_access
from ..services.data_sources import get_state_manager, get_data_loader


router = APIRouter()


class SourceInfo(BaseModel):
    """Information about one loaded source."""
    loaded: bool = Field(..., description="Whether this source is loaded in current snapshot")
    fileName: Optional[str] = Field(None, description="Database filename (not full path)")


class CutoffInfo(BaseModel):
    """Automatic cutoff detection metadata."""
    date: Optional[str] = Field(None, description="Cutoff date (ISO 8601 month-end)")
    source: Optional[str] = Field(None, description="Cutoff source ('automatic' or 'none')")
    mis_max: Optional[str] = Field(None, description="MIS maximum date found (ISO 8601)")
    lmis_max: Optional[str] = Field(None, description="LMIS maximum date found (ISO 8601)")
    cutoff_basis: Optional[str] = Field(None, description="How cutoff was determined")


class SnapshotInfo(BaseModel):
    """Current snapshot information."""
    version: int = Field(..., description="Snapshot version number")
    mis: SourceInfo = Field(..., description="MIS source info")
    lmis: SourceInfo = Field(..., description="LMIS source info")
    cutoff: Optional[CutoffInfo] = Field(None, description="Automatic cutoff detection metadata (Phase 5)")


class LastLoadInfo(BaseModel):
    """Last load attempt information."""
    state: Literal['idle', 'loading', 'succeeded', 'failed'] = Field(..., description="Last load state")
    error: Optional[str] = Field(None, description="Sanitized error message if failed")


class StatusResponse(BaseModel):
    """Response for GET /api/data-sources/status."""
    loading: bool = Field(..., description="Whether loading is currently in progress")
    lastLoad: LastLoadInfo = Field(..., description="Last load attempt state")
    snapshot: Optional[SnapshotInfo] = Field(None, description="Current snapshot info (null if none)")


def _sanitize_error(error: str) -> str:
    """Sanitize error message: remove passwords, paths, and sensitive data.

    Args:
        error: Raw error message

    Returns:
        Sanitized error safe for user display
    """
    # Remove common password patterns
    sanitized = error

    # Remove anything after "password" keyword
    if 'password' in sanitized.lower():
        sanitized = "Database password required or incorrect"

    # Remove full paths, keep only filename
    import re
    sanitized = re.sub(r'[A-Za-z]:[/\\][^\s]+[/\\]([^/\\]+\.accdb)', r'\1', sanitized)
    sanitized = re.sub(r'/[^\s]+/([^/]+\.accdb)', r'\1', sanitized)

    # Limit length
    if len(sanitized) > 200:
        sanitized = sanitized[:197] + "..."

    return sanitized


@router.get(
    '/data-sources/status',
    response_model=StatusResponse,
    summary="Get data sources loading status",
    description="Returns current loading state and loaded snapshot information"
)
def get_sources_status(
    user: dict = Depends(require_clinical_access)
) -> StatusResponse:
    """Get current data sources loading status and snapshot info.

    Permission: admin or officer (clinical access required)

    Returns:
        Status response with loading state and snapshot info

    Security:
        - Does not expose passwords, full paths, or sensitive data
        - Does not trigger loading or access databases
        - Read-only snapshot inspection
    """
    state_manager = get_state_manager()
    loader = get_data_loader()

    # Get current snapshot (atomic read, no lock)
    snapshot = state_manager.get_snapshot()

    # Get loader state
    is_loading = loader.is_loading()
    last_state = loader.get_last_state()
    last_error = loader.get_last_error()

    # Build snapshot info if snapshot exists
    snapshot_info = None
    if snapshot.version > 0:
        # Extract filenames from evidence if available
        # Evidence structure: {'sourceIdentity': {'path': '...', ...}, ...}
        mis_filename = None
        lmis_filename = None

        if snapshot.mis_evidence:
            # Path is nested under sourceIdentity
            source_identity = snapshot.mis_evidence.get('sourceIdentity', {})
            mis_path = source_identity.get('path', '')
            if mis_path:
                from pathlib import Path
                mis_filename = Path(mis_path).name

        if snapshot.lmis_evidence:
            source_identity = snapshot.lmis_evidence.get('sourceIdentity', {})
            lmis_path = source_identity.get('path', '')
            if lmis_path:
                from pathlib import Path
                lmis_filename = Path(lmis_path).name

        snapshot_info = SnapshotInfo(
            version=snapshot.version,
            mis=SourceInfo(
                loaded=snapshot.mis_data is not None,
                fileName=mis_filename
            ),
            lmis=SourceInfo(
                loaded=snapshot.lmis_data is not None,
                fileName=lmis_filename
            ),
            cutoff=CutoffInfo(**snapshot.cutoff) if snapshot.cutoff else None
        )

    # Build last load info
    # Map loader states to API states
    state_map = {
        'idle': 'idle',
        'loading': 'loading',
        'success': 'succeeded',
        'failed': 'failed'
    }

    api_state = state_map.get(last_state, 'idle')

    # Sanitize error if present
    sanitized_error = None
    if last_error:
        sanitized_error = _sanitize_error(str(last_error))

    return StatusResponse(
        loading=is_loading,
        lastLoad=LastLoadInfo(
            state=api_state,
            error=sanitized_error
        ),
        snapshot=snapshot_info
    )
