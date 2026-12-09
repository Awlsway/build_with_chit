"""Client services API - Phase 7 WP-07A, WP-07B, and WP-07C.

Endpoints for searching clients, viewing complete client records, untested lists, and NS tracking.
All endpoints require clinical access (admin/officer).
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException, Path
from fastapi.responses import Response
from pydantic import BaseModel, Field

from ..core.guards import require_clinical_access
from ..core.errors import ErrorCode
from ..services.data_sources import get_state_manager
from ..services.clients import (
    search_clients,
    get_client_details,
    get_untested_clients,
    generate_untested_csv,
    get_ns_summary,
    get_client_ns_details
)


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


class UntestedClient(BaseModel):
    """Untested client record - WP-07B."""
    ccode: str = Field(..., description="Client MIS ID")
    name: str = Field(..., description="Client name")
    age: Optional[int] = Field(None, description="Age")
    gender: str = Field(..., description="Gender")
    address: Optional[str] = Field(None, description="Address")
    wardVil: Optional[int] = Field(None, description="Ward/Village code")
    township: Optional[int] = Field(None, description="Township code")
    registrationDate: Optional[str] = Field(None, description="Registration date (ISO 8601)")
    riskLevel: str = Field(..., description="Risk level (high/medium/low)")
    risk1: Optional[int] = Field(None, description="Risk factor 1 code")
    risk2: Optional[int] = Field(None, description="Risk factor 2 code")


class UntestedClientsResponse(BaseModel):
    """Untested clients list response - WP-07B."""
    results: List[UntestedClient] = Field(..., description="Untested clients")
    total: int = Field(..., description="Total results returned")
    filters: Dict[str, Any] = Field(..., description="Applied filters")
    snapshotVersion: int = Field(..., description="Data snapshot version")
    timestamp: str = Field(..., description="Response generation timestamp (ISO 8601)")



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


@router.get('/untested', response_model=UntestedClientsResponse)
def get_untested_clients_endpoint(
    age_min: Optional[int] = Query(None, ge=0, le=120, description="Minimum age filter"),
    age_max: Optional[int] = Query(None, ge=0, le=120, description="Maximum age filter"),
    gender: Optional[str] = Query(None, description="Gender filter (Male/Female/Other)"),
    township: Optional[int] = Query(None, description="Township code filter"),
    risk_level: Optional[str] = Query(None, description="Risk level filter (high/medium/low)"),
    sort_by: str = Query('name', description="Sort field (name/age/township/risk)"),
    sort_order: str = Query('asc', description="Sort order (asc/desc)"),
    user: dict = Depends(require_clinical_access)
) -> UntestedClientsResponse:
    """Get clients with zero HIV tests, optionally filtered - WP-07B.

    **Permission:** admin or officer (clinical access required)

    **Args:**
    - age_min: Minimum age (0-120)
    - age_max: Maximum age (0-120)
    - gender: Gender filter (Male/Female/Other)
    - township: Township code filter
    - risk_level: Risk level (high/medium/low)
    - sort_by: Sort field (name/age/township/risk)
    - sort_order: Sort direction (asc/desc)

    **Returns:** List of clients with no HIV test records

    **Errors:**
    - 503: MIS data source not loaded
    - 500: Query error
    """
    # Get current snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    # Check MIS data loaded
    if not snapshot.has_mis():
        _raise_source_unavailable()

    try:
        # Get untested clients
        results = get_untested_clients(
            snapshot,
            age_min=age_min,
            age_max=age_max,
            gender=gender,
            township=township,
            risk_level=risk_level,
            sort_by=sort_by,
            sort_order=sort_order
        )

        # Build filters dict for response
        filters = {}
        if age_min is not None:
            filters['age_min'] = age_min
        if age_max is not None:
            filters['age_max'] = age_max
        if gender:
            filters['gender'] = gender
        if township is not None:
            filters['township'] = township
        if risk_level:
            filters['risk_level'] = risk_level

        # Transform to response format
        untested_clients = [UntestedClient(**r) for r in results]

        return UntestedClientsResponse(
            results=untested_clients,
            total=len(untested_clients),
            filters=filters,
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
                "message": f"Untested clients query error: {str(e)}"
            }
        )


@router.get('/untested/export')
def export_untested_clients_endpoint(
    age_min: Optional[int] = Query(None, ge=0, le=120, description="Minimum age filter"),
    age_max: Optional[int] = Query(None, ge=0, le=120, description="Maximum age filter"),
    gender: Optional[str] = Query(None, description="Gender filter (Male/Female/Other)"),
    township: Optional[int] = Query(None, description="Township code filter"),
    risk_level: Optional[str] = Query(None, description="Risk level filter (high/medium/low)"),
    sort_by: str = Query('name', description="Sort field (name/age/township/risk)"),
    sort_order: str = Query('asc', description="Sort order (asc/desc)"),
    user: dict = Depends(require_clinical_access)
) -> Response:
    """Export untested clients to CSV - WP-07B.

    **Permission:** admin or officer (clinical access required)

    **Args:**
    - Same filters as /untested endpoint

    **Returns:** CSV file with untested clients (UTF-8 with BOM for Excel)

    **Errors:**
    - 503: MIS data source not loaded
    - 500: Export error
    """
    # Get current snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    # Check MIS data loaded
    if not snapshot.has_mis():
        _raise_source_unavailable()

    try:
        # Get untested clients with same filters
        results = get_untested_clients(
            snapshot,
            age_min=age_min,
            age_max=age_max,
            gender=gender,
            township=township,
            risk_level=risk_level,
            sort_by=sort_by,
            sort_order=sort_order
        )

        # Generate CSV
        csv_content = generate_untested_csv(results)

        # Generate filename with timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d')
        filename = f'untested_clients_{timestamp}.csv'

        # Return CSV response
        return Response(
            content=csv_content,
            media_type='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"'
            }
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
                "message": f"Untested clients export error: {str(e)}"
            }
        )


# ============================================================================
# NS (Needle/Syringe) Program Models - WP-07C
# ============================================================================

class DistributionsByType(BaseModel):
    """NS distributions by syringe type."""
    syringes3cc: int = Field(..., description="3cc syringes distributed")
    syringes1cc: int = Field(..., description="1cc syringes distributed")
    syringesLds: int = Field(..., description="Large dose syringes distributed")


class ReturnsByType(BaseModel):
    """NS returns by syringe type."""
    syringes3cc: int = Field(..., description="3cc syringes returned")
    syringes1cc: int = Field(..., description="1cc syringes returned")
    syringesLds: int = Field(..., description="Large dose syringes returned")


class RiskGroups(BaseModel):
    """Participant counts by risk group."""
    pwid: int = Field(..., description="People Who Inject Drugs (Risk1=1)")
    pwud: int = Field(..., description="People Who Use Drugs (Risk1=2)")
    other: int = Field(..., description="Other risk groups")


class NSSummaryResponse(BaseModel):
    """NS program summary statistics."""
    totalParticipants: int = Field(..., description="Distinct clients with NS services")
    totalDistributions: int = Field(..., description="Total syringes distributed")
    totalReturns: int = Field(..., description="Total syringes returned")
    returnRate: float = Field(..., description="Return rate percentage")
    distributionsByType: DistributionsByType
    returnsByType: ReturnsByType
    riskGroups: RiskGroups
    serviceCount: int = Field(..., description="Total service events")
    snapshotVersion: int = Field(..., description="Data snapshot version")
    timestamp: str = Field(..., description="Response generation timestamp")


class NSDistribution(BaseModel):
    """NS distribution quantities by type for a single service."""
    syringes3cc: int
    syringes1cc: int
    syringesLds: int
    total: int


class NSReturns(BaseModel):
    """NS return quantities by type for a single service."""
    syringes3cc: int
    syringes1cc: int
    syringesLds: int
    total: int


class NSServiceRecord(BaseModel):
    """Single NS service record."""
    serviceDate: Optional[str] = Field(None, description="Service date (ISO 8601)")
    distributions: NSDistribution
    returns: NSReturns


class LifetimeTotals(BaseModel):
    """Lifetime NS totals for a client."""
    totalDistributed: int
    totalReturned: int
    returnRate: float
    serviceVisits: int


class RiskAssessment(BaseModel):
    """NS risk assessment metrics."""
    riskLevel: str = Field(..., description="Overall risk level (High/Medium/Low)")
    frequency: float = Field(..., description="Visits per month")
    averageQuantity: float = Field(..., description="Average syringes per visit")
    returnRate: float = Field(..., description="Return rate percentage")
    consistencyScore: float = Field(..., description="Visit consistency score (0-100)")
    notes: List[str] = Field(..., description="Risk assessment notes")


class ClientNSDetailsResponse(BaseModel):
    """Individual client NS details and history."""
    ccode: str = Field(..., description="Client MIS ID")
    name: str = Field(..., description="Client name")
    riskGroup: str = Field(..., description="Risk group (PWID/PWUD/etc)")
    lifetimeTotals: LifetimeTotals
    riskAssessment: RiskAssessment
    distributionHistory: List[NSServiceRecord] = Field(..., description="Service history (most recent first)")
    snapshotVersion: int = Field(..., description="Data snapshot version")
    timestamp: str = Field(..., description="Response generation timestamp")


# ============================================================================
# NS Routes - WP-07C
# ============================================================================

@router.get('/ns/summary', response_model=NSSummaryResponse)
def get_ns_summary_endpoint(
    user: dict = Depends(require_clinical_access)
) -> NSSummaryResponse:
    """Get NS program summary statistics - WP-07C.
    
    **Permission:** admin or officer (clinical access required)
    
    **Returns:** Aggregate NS statistics including:
    - Participant counts
    - Distribution and return totals by syringe type
    - Overall return rate
    - Risk group breakdown
    
    **Errors:**
    - 503: MIS data source not loaded
    - 500: Retrieval error
    """
    # Get MIS snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()
    
    if snapshot is None:
        _raise_source_unavailable()
    
    try:
        # Get NS summary
        summary = get_ns_summary(snapshot)
        
        # Add metadata
        summary['snapshotVersion'] = snapshot.version
        summary['timestamp'] = _format_timestamp()
        
        return NSSummaryResponse(**summary)
    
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
                "message": f"NS summary error: {str(e)}"
            }
        )


@router.get('/ns/detail', response_model=ClientNSDetailsResponse)
def get_client_ns_details_endpoint(
    participant_id: str = Query(..., description="Client MIS ID (CCode/Participant ID)"),
    user: dict = Depends(require_clinical_access)
) -> ClientNSDetailsResponse:
    """Get individual client NS distribution history and risk assessment - WP-07C.

    **Permission:** admin or officer (clinical access required)

    **Args:**
    - participant_id: Client MIS ID (CCode/Participant ID)

    **Returns:** Complete NS history with:
    - Distribution and return history by service date
    - Lifetime totals
    - Risk assessment (frequency, quantity, consistency, return rate)

    **Errors:**
    - 404: Client not found or no NS services
    - 503: MIS data source not loaded
    - 500: Retrieval error
    """
    # Get MIS snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    if snapshot is None:
        _raise_source_unavailable()

    try:
        # Get client NS details
        details = get_client_ns_details(snapshot, participant_id)

        if details is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": ErrorCode.NOT_FOUND.value,
                    "message": f"Client {participant_id} not found or no NS services recorded"
                }
            )

        # Add metadata
        details['snapshotVersion'] = snapshot.version
        details['timestamp'] = _format_timestamp()

        return ClientNSDetailsResponse(**details)

    except HTTPException:
        raise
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
                "message": f"Client NS details error: {str(e)}"
            }
        )


@router.get('/detail', response_model=ClientDetailsResponse)
def get_client_details_endpoint(
    ccode: str = Query(..., description="Client MIS ID (CCode)"),
    user: dict = Depends(require_clinical_access)
) -> ClientDetailsResponse:
    """Get complete client details by MIS ID.

    **Permission:** admin or officer (clinical access required)

    **Args:**
    - ccode: Client MIS ID (CCode) passed as query parameter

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
