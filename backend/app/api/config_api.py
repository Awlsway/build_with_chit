"""Configuration API - WP-06A Reporting Year Setup.

Endpoints for runtime configuration management, starting with reporting year.
Admin users can change the reporting year, which affects all calculation endpoints.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

from ..core.guards import require_clinical_access, require_admin
from ..core.errors import ErrorCode
from ..core.config import get_config


router = APIRouter()


# Global runtime reporting year (overrides config default)
_runtime_reporting_year: Optional[int] = None


def get_reporting_year() -> int:
    """Get current reporting year (runtime override or config default)."""
    if _runtime_reporting_year is not None:
        return _runtime_reporting_year
    return get_config().app.reporting_year


def set_reporting_year(year: int) -> None:
    """Set runtime reporting year (admin only, validated)."""
    global _runtime_reporting_year
    if year < 2020 or year > 2030:
        raise ValueError(f"Reporting year must be between 2020-2030, got {year}")
    _runtime_reporting_year = year


# ============================================================================
# Request/Response Models
# ============================================================================

class ReportingYearResponse(BaseModel):
    """Current reporting year response."""
    year: int = Field(..., description="Current reporting year")
    source: str = Field(..., description="Source of year (runtime/config)")


class ReportingYearUpdate(BaseModel):
    """Reporting year update request."""
    year: int = Field(..., ge=2020, le=2030, description="New reporting year (2020-2030)")

    @field_validator('year')
    @classmethod
    def validate_year_range(cls, v):
        if v < 2020 or v > 2030:
            raise ValueError("Year must be between 2020 and 2030")
        return v


# ============================================================================
# Endpoints
# ============================================================================

@router.get('/reporting-year', response_model=ReportingYearResponse)
async def get_reporting_year_endpoint(
    _user: dict = Depends(require_clinical_access)
):
    """Get current reporting year.

    Returns the active reporting year used by all calculation endpoints.
    Can be runtime-configured (by admin) or default from config.

    **Access:** Requires clinical access (admin/officer)

    **Returns:**
    - `year`: Current reporting year
    - `source`: Whether from runtime config or default
    """
    year = get_reporting_year()
    source = "runtime" if _runtime_reporting_year is not None else "config"
    return ReportingYearResponse(year=year, source=source)


@router.post('/reporting-year', response_model=ReportingYearResponse)
async def update_reporting_year_endpoint(
    update: ReportingYearUpdate,
    _user: dict = Depends(require_admin)
):
    """Update reporting year (admin only).

    Changes the active reporting year for all calculation endpoints.
    Change takes effect immediately without server restart.

    **Access:** Requires admin role

    **Request Body:**
    - `year`: New reporting year (2020-2030)

    **Returns:**
    - Updated year configuration

    **Errors:**
    - 403: User is not admin
    - 422: Invalid year (outside 2020-2030 range)
    """
    try:
        set_reporting_year(update.year)
    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail={
                "code": ErrorCode.INVALID_INPUT.value,
                "message": str(e)
            }
        )

    return ReportingYearResponse(year=update.year, source="runtime")
