"""Client search and details API - Phase 7 WP-07A.

Endpoints for searching clients and viewing complete client records.
All endpoints require clinical access (admin/officer).
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException, Path
from pydantic import BaseModel, Field

from ..core.guards import require_clinical_access
from ..core.errors import ErrorCode
from ..services.data_sources import get_state_manager
from ..services.clients import search_clients, get_client_details


router = APIRouter()


# ============================================================================
# Pydantic Models - Request/Response Schemas
# ============================================================================

class ClientSearchResult(BaseModel):
    """Single client search result."""
    ccode: str = Field(..., description="Client MIS ID")
    name: str = Field(..., description="Client name")
    age: Optional[int] = Field(None, description="Age")
    gender: str = Field(..., description="Gender (Male/Female/Other)")
    address: Optional[str] = Field(None, description="Address (may contain phone)")
    wardVil: Optional[int] = Field(None, description="Ward/Village code")
    township: Optional[int] = Field(None, description="Township code")
    registrationDate: Optional[str] = Field(None, description="Registration date (ISO 8601)")
    status: Optional[int] = Field(None, description="Client status code")


class ClientSearchResponse(BaseModel):
    """Client search response."""
    results: List[ClientSearchResult] = Field(..., description="Matching clients")
    total: int = Field(..., description="Total results returned")
    query: str = Field(..., description="Search query used")
    snapshotVersion: int = Field(..., description="Data snapshot version")
    timestamp: str = Field(..., description="Response generation timestamp (ISO 8601)")


class Demographics(BaseModel):
    """Client demographics."""
    age: Optional[int]
    gender: str
    maritalStatus: str
    race: Optional[int]
    religion: Optional[int]
    education: Optional[int]
    occupation: Optional[int]


class Location(BaseModel):
    """Client location information."""
    address: Optional[str]
    wardVil: Optional[int]
    township: Optional[int]
    psite: Optional[str]


class Registration(BaseModel):
    """Client registration information."""
    registrationDate: Optional[str]
    programYear: Optional[int]
    servicePoint: Optional[int]
    status: Optional[int]


class RiskFactors(BaseModel):
    """Client risk factors."""
    risk1: Optional[int]
    risk2: Optional[int]


class MedicalHistory(BaseModel):
    """Client medical history."""
    previousHtcStatus: Optional[int]
    previousHcvStatus: Optional[int]
    previousHbvStatus: Optional[int]
    artStatus: Optional[int]
    mmtStatus: Optional[int]


class Visit(BaseModel):
    """Service visit record."""
    serviceDate: Optional[str]
    serviceType: Optional[int]
    servicePoint: Optional[int]
    township: Optional[int]
    psite: Optional[str]
    remark: Optional[str]


class ClientDetailsResponse(BaseModel):
    """Complete client details response."""
    ccode: str = Field(..., description="Client MIS ID")
    name: str = Field(..., description="Client name")
    demographics: Demographics
    location: Location
    registration: Registration
    riskFactors: RiskFactors
    medicalHistory: MedicalHistory
    remark: Optional[str] = Field(None, description="Additional remarks")
    visits: List[Visit] = Field(..., description="Visit history (most recent first)")
    visitCount: int = Field(..., description="Total number of visits")
    snapshotVersion: int = Field(..., description="Data snapshot version")
    timestamp: str = Field(..., description="Response generation timestamp")


# ============================================================================
# Helper Functions
# ============================================================================

def _raise_source_unavailable() -> None:
    """Raise 503 error when MIS data not loaded."""
    raise HTTPException(
        status_code=503,
        detail={
            "code": ErrorCode.SOURCE_PAIR_UNAVAILABLE.value,
            "message": "MIS data source not loaded",
            "source_type": "MIS"
        }
    )


def _format_timestamp() -> str:
    """Generate ISO 8601 timestamp for responses."""
    return datetime.now().isoformat()


# ============================================================================
# API Endpoints
# ============================================================================

@router.get('/search', response_model=ClientSearchResponse)
def search_clients_endpoint(
    q: str = Query('', description="Search query (name/ID/address/village)"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results to return"),
    user: dict = Depends(require_clinical_access)
) -> ClientSearchResponse:
    """Search for clients by name, MIS ID, address, or village.

    **Permission:** admin or officer (clinical access required)

    **Args:**
    - q: Search query string (searches across name, MIS ID, address, village)
    - limit: Maximum results to return (1-100, default 50)

    **Returns:** List of matching clients with key identifiers

    **Errors:**
    - 503: MIS data source not loaded
    - 500: Search error
    """
    # Get current snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    # Check MIS data loaded
    if not snapshot.has_mis():
        _raise_source_unavailable()

    try:
        # Search clients
        results = search_clients(snapshot, q, limit=limit)

        # Transform to response format
        client_results = [ClientSearchResult(**r) for r in results]

        return ClientSearchResponse(
            results=client_results,
            total=len(client_results),
            query=q,
            snapshotVersion=snapshot.version,
            timestamp=_format_timestamp()
        )

    except ValueError as e:
        raise HTTPException(
            status_code=503,
            detail={
                "code": ErrorCode.SOURCE_PAIR_UNAVAILABLE.value,
                "message": str(e)
            }
        )
    except Exception as e:
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": f"Client search error: {str(e)}"
            }
        )


@router.get('/{ccode}', response_model=ClientDetailsResponse)
def get_client_details_endpoint(
    ccode: str = Path(..., description="Client MIS ID (CCode)"),
    user: dict = Depends(require_clinical_access)
) -> ClientDetailsResponse:
    """Get complete client details by MIS ID.

    **Permission:** admin or officer (clinical access required)

    **Args:**
    - ccode: Client MIS ID (CCode)

    **Returns:** Complete client record with demographics and visit history

    **Errors:**
    - 404: Client not found
    - 503: MIS data source not loaded
    - 500: Retrieval error
    """
    # Get current snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    # Check MIS data loaded
    if not snapshot.has_mis():
        _raise_source_unavailable()

    try:
        # Get client details
        client = get_client_details(snapshot, ccode)

        if not client:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": ErrorCode.INVALID_FIELD_VALUE.value,
                    "message": f"Client not found: {ccode}",
                    "field": "ccode"
                }
            )

        # Add metadata
        client['snapshotVersion'] = snapshot.version
        client['timestamp'] = _format_timestamp()

        return ClientDetailsResponse(**client)

    except HTTPException:
        raise  # Re-raise 404
    except ValueError as e:
        raise HTTPException(
            status_code=503,
            detail={
                "code": ErrorCode.SOURCE_PAIR_UNAVAILABLE.value,
                "message": str(e)
            }
        )
    except Exception as e:
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": f"Client details error: {str(e)}"
            }
        )
