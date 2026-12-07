"""Calculation results API - Phase 5 WP-05F.

Endpoints for clinical, logistics, cross-checks, and SOH data.
All endpoints require clinical access (admin/officer).

This router provides the main data delivery endpoints for the dashboard,
connecting Phase 5 calculation services to the frontend.
"""

from typing import List, Dict, Any, Optional, Literal
from datetime import datetime, date
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field

from ..core.guards import require_clinical_access, require_admin
from ..core.errors import ErrorCode
from ..core.config import get_config
from ..services.data_sources import get_state_manager
from ..api.config_api import get_reporting_year

# Service imports
from ..services.clinical.engine import calculate_batch
from ..services.logistics.integration import get_logistics_report
from ..services.logistics.reports import format_soh_report
from ..services.cross_checks.engine import run_all_checks
from ..services.targets.comparisons import compare_all_kpis_against_targets


router = APIRouter()


# ============================================================================
# Pydantic Models - Request/Response Schemas
# ============================================================================

class CutoffUpdate(BaseModel):
    """Cutoff state update request."""
    cutoff: Dict[str, Any] = Field(..., description="Cutoff configuration (flexible structure)")


class CutoffUpdateResponse(BaseModel):
    """Cutoff update response."""
    success: bool
    version: int = Field(..., description="New snapshot version after cutoff update")
    message: str

class KPIResult(BaseModel):
    """Single KPI result with breakdowns and target comparison."""
    r_no: int = Field(..., description="KPI registration number (1-98)")
    indicator: str = Field(..., description="KPI indicator name")
    value: Optional[int] = Field(None, description="Calculated value")
    breakdown: Dict[str, Dict[str, int]] = Field(
        default_factory=dict,
        description="Breakdowns by dimension (gender/age/service-point/risk-group)"
    )
    target: Optional[float] = Field(None, description="Target value for this KPI")
    achievement_pct: Optional[float] = Field(None, description="Achievement percentage")
    remaining: Optional[int] = Field(None, description="Remaining to target (clamped >= 0)")
    status: Optional[str] = Field(None, description="Achievement status")


class ClinicalDataResponse(BaseModel):
    """Clinical KPI data response (all 98 indicators)."""
    kpis: List[KPIResult] = Field(..., description="All 98 KPI results")
    reportingYear: int = Field(..., description="Reporting year from configuration")
    period: str = Field(..., description="Period filter applied (annual/jan-jun/jul-dec)")
    snapshotVersion: int = Field(..., description="Data snapshot version")
    timestamp: str = Field(..., description="Response generation timestamp (ISO 8601)")


class LotDetail(BaseModel):
    """Lot-level stock detail."""
    itemID: int
    lotNo: str
    exDate: Optional[str]
    mainStoreSoh: float
    subStoreSoh: float
    quantity: float
    expiry_severity: Optional[str] = None


class ItemBalance(BaseModel):
    """Item-level stock balance with MOS and alerts."""
    desID: int
    description: str
    eid: int
    essentialName: str
    mainStoreSoh: float
    subStoreSoh: float
    combinedSoh: float
    avgConsumption: Optional[float] = None
    mos: Optional[float] = None
    status: Optional[str] = None  # 'critical', 'warning', 'optimal'
    lots: List[LotDetail] = Field(default_factory=list)


class Alert(BaseModel):
    """Stock or expiry alert."""
    type: str  # 'low_stock', 'expiry_warning'
    severity: str  # 'critical', 'high', 'medium'
    desID: int
    description: str
    message: str
    details: Dict[str, Any] = Field(default_factory=dict)


class LogisticsDataResponse(BaseModel):
    """Logistics data response (stock, consumption, MOS, alerts)."""
    items: List[ItemBalance] = Field(..., description="Item-level stock balances")
    alerts: List[Alert] = Field(..., description="Stock and expiry alerts")
    summary: Dict[str, Any] = Field(..., description="Summary statistics")
    referenceDate: str = Field(..., description="Reference date for expiry calculations")
    snapshotVersion: int = Field(..., description="Data snapshot version")
    timestamp: str = Field(..., description="Response generation timestamp")


class CheckResult(BaseModel):
    """Single cross-check result."""
    ccid: int = Field(..., description="Cross-check identity (1-71, excluding gaps)")
    s_no: int = Field(..., description="Display sequence number")
    description: str = Field(..., description="Check description")
    category: str = Field(..., description="Check category")
    status: str = Field(..., description="Pass/fail/error status")
    failureCount: int = Field(0, description="Number of failures found")
    failures: List[Dict[str, Any]] = Field(default_factory=list, description="Failure details with clues")


class CrossChecksResponse(BaseModel):
    """Cross-checks audit data response (60 rules)."""
    checks: List[CheckResult] = Field(..., description="All 60 cross-check results")
    summary: Dict[str, int] = Field(..., description="Summary counts (total/passed/failed/etc)")
    timestamp: str = Field(..., description="Response generation timestamp")
    snapshotVersion: int = Field(..., description="Data snapshot version")


class SohReportItem(BaseModel):
    """SOH report item (formatted for print report)."""
    desID: int
    description: str
    eid: int
    essentialName: str
    mainStoreSoh: float
    subStoreSoh: float
    combinedSoh: float
    lotCount: int
    lots: List[LotDetail] = Field(default_factory=list)


class SohReportResponse(BaseModel):
    """Stock on Hand (SOH) report response."""
    items: List[SohReportItem] = Field(..., description="Items with nonzero stock, ordered by essential/expiry")
    summary: Dict[str, Any] = Field(..., description="Summary statistics")
    referenceDate: str = Field(..., description="Reference date")
    snapshotVersion: int = Field(..., description="Data snapshot version")
    timestamp: str = Field(..., description="Response generation timestamp")


# ============================================================================
# Helper Functions
# ============================================================================

def _raise_source_unavailable(source_type: str) -> None:
    """Raise 503 error when required data source not loaded."""
    raise HTTPException(
        status_code=503,
        detail={
            "code": ErrorCode.SOURCE_PAIR_UNAVAILABLE.value,
            "message": f"{source_type} data source not loaded",
            "source_type": source_type
        }
    )


def _format_timestamp() -> str:
    """Generate ISO 8601 timestamp for responses."""
    return datetime.now().isoformat()


# ============================================================================
# API Endpoints
# ============================================================================

@router.get('/data', response_model=ClinicalDataResponse)
def get_clinical_data(
    period: Literal['annual', 'jan-jun', 'jul-dec'] = Query('annual', description="Reporting period"),
    year: Optional[int] = Query(None, ge=2020, le=2030, description="Reporting year (default: current configured year)"),
    user: dict = Depends(require_clinical_access)
) -> ClinicalDataResponse:
    """Get clinical KPI data (all 98 indicators).

    **Permission:** admin or officer (clinical access required)

    **Returns:** Clinical data with KPIs, targets, demographics, and reporting year

    **Errors:**
    - 503: MIS data source not loaded (snapshot version 0 or no MIS data)
    - 500: Calculation error
    """
    # Get current snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    # Check MIS data loaded
    if not snapshot.has_mis():
        _raise_source_unavailable("MIS")

    # Get reporting year (use provided year or runtime configured year)
    if year is None:
        year = get_reporting_year()

    # Extract cutoff date from snapshot
    cutoff_date = None
    if snapshot.cutoff and 'date' in snapshot.cutoff:
        from backend.app.services.clinical.helpers import parse_date
        cutoff_date = parse_date(snapshot.cutoff['date'])

    try:
        # Calculate all 98 KPIs (R.No 1-98)
        r_nos = list(range(1, 99))
        kpi_results = calculate_batch(r_nos, snapshot, period, year, cutoff_date)

        # Get target comparisons
        target_results = compare_all_kpis_against_targets(snapshot, year, period)

        # Build target lookup for merging
        target_lookup = {t['r_no']: t for t in target_results}

        # Merge KPI results with targets
        kpis = []
        for r_no in r_nos:
            kpi_data = kpi_results.get(r_no, {})
            target_data = target_lookup.get(r_no, {})

            kpi_result = KPIResult(
                r_no=r_no,
                indicator=kpi_data.get('indicator', f'KPI {r_no}'),
                value=kpi_data.get('value'),
                breakdown=kpi_data.get('breakdown', {}),
                target=target_data.get('target'),
                achievement_pct=target_data.get('achievement_pct'),
                remaining=target_data.get('remaining'),
                status=target_data.get('status')
            )
            kpis.append(kpi_result)

        return ClinicalDataResponse(
            kpis=kpis,
            reportingYear=year,
            period=period,
            snapshotVersion=snapshot.version,
            timestamp=_format_timestamp()
        )

    except Exception as e:
        # Log error (use app logger when available)
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": f"Clinical calculation error: {str(e)}"
            }
        )


@router.get('/lmis-data', response_model=LogisticsDataResponse)
def get_logistics_data(
    reference_date: Optional[str] = Query(None, description="Reference date (ISO 8601, default: today)"),
    user: dict = Depends(require_clinical_access)
) -> LogisticsDataResponse:
    """Get LMIS logistics data (stock, consumption, MOS, alerts).

    **Permission:** admin or officer

    **Args:**
    - reference_date: Reference date for expiry calculations (ISO 8601, default: today)

    **Returns:** Logistics report with items, alerts, summary

    **Errors:**
    - 503: LMIS data not loaded
    - 400: Invalid reference_date format
    - 500: Calculation error
    """
    # Get current snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    # Check LMIS data loaded
    if not snapshot.has_lmis():
        _raise_source_unavailable("LMIS")

    # Parse reference date
    if reference_date:
        try:
            ref_date = datetime.fromisoformat(reference_date)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": ErrorCode.INVALID_FIELD_VALUE.value,
                    "message": f"Invalid reference_date format: {reference_date}. Expected ISO 8601.",
                    "field": "reference_date"
                }
            )
    else:
        ref_date = datetime.now()

    try:
        # Extract LMIS tables from snapshot
        receives = snapshot.lmis_data.get('5Receive', [])
        issues = snapshot.lmis_data.get('6Issue', [])
        consumptions = snapshot.lmis_data.get('7Consumption', [])
        descriptions = snapshot.lmis_data.get('2Description', [])
        essentials = snapshot.lmis_data.get('Essential', [])

        # Call logistics integration
        report = get_logistics_report(
            receives=receives,
            issues=issues,
            consumptions=consumptions,
            descriptions=descriptions,
            essentials=essentials,
            reference_date=ref_date
        )

        # Transform to API response format
        # Note: service returns item_balances as dict keyed by desID
        items = []
        for item_data in report.get('item_balances', {}).values():
            item = ItemBalance(
                desID=item_data['desID'],
                description=item_data['description'],
                eid=item_data['eid'],
                essentialName=item_data['essentialName'],
                mainStoreSoh=item_data['mainStoreSoh'],
                subStoreSoh=item_data['subStoreSoh'],
                combinedSoh=item_data['combinedSoh'],
                avgConsumption=item_data.get('avgConsumption'),
                mos=item_data.get('mos'),
                status=item_data.get('status'),
                lots=[LotDetail(**lot) for lot in item_data.get('lots', [])]
            )
            items.append(item)

        # Transform alerts: flatten itemInfo to match Alert model
        alerts = []
        for raw_alert in report.get('alerts', []):
            item_info = raw_alert.get('itemInfo', {})
            alert = Alert(
                type=raw_alert['type'],
                severity=raw_alert['severity'],
                desID=item_info.get('desID', 0),
                description=item_info.get('description', 'Unknown'),
                message=raw_alert['message'],
                details=raw_alert  # Preserve full structure including lotInfo
            )
            alerts.append(alert)

        return LogisticsDataResponse(
            items=items,
            alerts=alerts,
            summary=report.get('summary', {}),
            referenceDate=ref_date.date().isoformat(),
            snapshotVersion=snapshot.version,
            timestamp=_format_timestamp()
        )

    except Exception as e:
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": f"Logistics calculation error: {str(e)}"
            }
        )


@router.get('/audit-print-data', response_model=CrossChecksResponse)
def get_cross_checks_data(
    reconciliation_month: Optional[str] = Query(None, description="Month for CCIDs 51-63 (format: YYYY-MM)"),
    period: Literal['annual', 'jan-jun', 'jul-dec'] = Query('annual', description="Period for cumulative checks"),
    year: Optional[int] = Query(None, ge=2020, le=2030, description="Reporting year (default: current configured year)"),
    user: dict = Depends(require_clinical_access)
) -> CrossChecksResponse:
    """Get cross-check audit data (60 rules).

    **Permission:** admin or officer

    **Args:**
    - reconciliation_month: Month for MIS-LMIS reconciliation (CCIDs 51-63, format: YYYY-MM)
    - period: Reporting period for cumulative checks

    **Returns:** Cross-check results with findings and counts

    **Errors:**
    - 503: MIS or LMIS data not loaded (cross-checks need both)
    - 500: Calculation error
    """
    # Get current snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    # Check both MIS and LMIS loaded (cross-checks need both)
    if not snapshot.has_pair():
        _raise_source_unavailable("MIS and LMIS")

    # Get reporting year (use provided year or runtime configured year)
    if year is None:
        year = get_reporting_year()

    try:
        # Run all cross-checks
        result = run_all_checks(
            snapshot=snapshot,
            year=year,
            period=period,
            reconciliation_month=reconciliation_month
        )

        # Transform to API response format: add s_no (sequential display number)
        checks = []
        for idx, check in enumerate(result.get('checks', []), start=1):
            check_data = {
                'ccid': check['ccid'],
                's_no': idx,  # Sequential display number (1-60)
                'description': check['description'],
                'category': check['category'],
                'status': check['status'],
                'failureCount': check.get('failureCount', 0),
                'failures': check.get('failures', [])
            }
            checks.append(CheckResult(**check_data))

        return CrossChecksResponse(
            checks=checks,
            summary=result.get('summary', {}),
            timestamp=_format_timestamp(),
            snapshotVersion=snapshot.version
        )

    except Exception as e:
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": f"Cross-checks calculation error: {str(e)}"
            }
        )


@router.get('/soh-print-data', response_model=SohReportResponse)
def get_soh_report_data(
    reference_date: Optional[str] = Query(None, description="Reference date (ISO 8601, default: today)"),
    user: dict = Depends(require_clinical_access)
) -> SohReportResponse:
    """Get Stock on Hand (SOH) report data.

    Distinct from general logistics data - formatted for SOH print report:
    - Combined main/sub stock
    - Nonzero lots only
    - Essential grouping
    - Expiry ordering

    **Permission:** admin or officer

    **Returns:** SOH report formatted data

    **Errors:**
    - 503: LMIS data not loaded
    - 400: Invalid reference_date format
    - 500: Calculation error
    """
    # Get current snapshot
    state_manager = get_state_manager()
    snapshot = state_manager.get_snapshot()

    # Check LMIS data loaded
    if not snapshot.has_lmis():
        _raise_source_unavailable("LMIS")

    # Parse reference date
    if reference_date:
        try:
            ref_date = datetime.fromisoformat(reference_date)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": ErrorCode.INVALID_FIELD_VALUE.value,
                    "message": f"Invalid reference_date format: {reference_date}. Expected ISO 8601.",
                    "field": "reference_date"
                }
            )
    else:
        ref_date = datetime.now()

    try:
        # Get logistics report (which includes item balances)
        receives = snapshot.lmis_data.get('5Receive', [])
        issues = snapshot.lmis_data.get('6Issue', [])
        consumptions = snapshot.lmis_data.get('7Consumption', [])
        descriptions = snapshot.lmis_data.get('2Description', [])
        essentials = snapshot.lmis_data.get('Essential', [])

        logistics_report = get_logistics_report(
            receives=receives,
            issues=issues,
            consumptions=consumptions,
            descriptions=descriptions,
            essentials=essentials,
            reference_date=ref_date
        )

        # Use format_soh_report to get SOH-specific formatting
        # Service already returns item_balances as dict keyed by desID
        item_balances = logistics_report.get('item_balances', {})

        soh_report = format_soh_report(
            item_balances=item_balances,
            include_negative_lots=False  # Only nonzero lots for SOH report
        )

        # Transform to API response format
        items = []
        for item_data in soh_report.get('items', []):
            # Only include items with nonzero stock
            if item_data['combinedSoh'] > 0:
                item = SohReportItem(
                    desID=item_data['desID'],
                    description=item_data['description'],
                    eid=item_data['eid'],
                    essentialName=item_data['essentialName'],
                    mainStoreSoh=item_data['mainStoreSoh'],
                    subStoreSoh=item_data['subStoreSoh'],
                    combinedSoh=item_data['combinedSoh'],
                    lotCount=item_data['lotCount'],
                    lots=[LotDetail(**lot) for lot in item_data.get('lots', [])]
                )
                items.append(item)

        # Sort: essential first, then by expiry
        items.sort(key=lambda x: (not (x.essentialName == 'Essential'), x.desID))

        return SohReportResponse(
            items=items,
            summary=soh_report.get('summary', {}),
            referenceDate=ref_date.date().isoformat(),
            snapshotVersion=snapshot.version,
            timestamp=_format_timestamp()
        )

    except Exception as e:
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": f"SOH report error: {str(e)}"
            }
        )


@router.post('/cutoff', response_model=CutoffUpdateResponse)
def update_cutoff(
    cutoff_update: CutoffUpdate,
    user: dict = Depends(require_admin)
) -> CutoffUpdateResponse:
    """Update cutoff state.

    Creates a new snapshot with updated cutoff configuration.
    Snapshot version increments, triggering frontend refresh via polling.

    **Permission:** admin only (state modification)

    **Args:**
    - cutoff: Cutoff configuration (flexible structure for different cutoff types)

    **Returns:** Success status and new snapshot version

    **Errors:**
    - 500: Snapshot update error

    **Example cutoff structures:**
    - Period cutoff: {"period": "jan-jun", "type": "semester"}
    - Date cutoff: {"date": "2026-06-30", "type": "selected_month"}
    - Multiple: {"dashboard_period": "annual", "reconciliation_month": "2026-06"}
    """
    try:
        state_manager = get_state_manager()

        # Create new snapshot with updated cutoff (preserves all data)
        new_snapshot = state_manager.create_next_snapshot(
            cutoff=cutoff_update.cutoff
        )

        # Atomically swap to new snapshot
        state_manager.swap_snapshot(new_snapshot)

        return CutoffUpdateResponse(
            success=True,
            version=new_snapshot.version,
            message=f"Cutoff updated successfully. Snapshot version: {new_snapshot.version}"
        )

    except Exception as e:
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail={
                "code": ErrorCode.INTERNAL_ERROR.value,
                "message": f"Cutoff update error: {str(e)}"
            }
        )
