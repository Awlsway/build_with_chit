"""Outreach reporting API endpoints.

Privacy-safe reporting for Outreach encounters with role-based access control.
All endpoints require admin/officer/assistant roles.
"""
from typing import Optional
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Depends, Query, HTTPException, Request
from pydantic import Field

from ...core.guards import get_current_user
from ...core.errors import ErrorCode
from ...schemas.outreach_reports import (
    MonthsResponse, MonthInfo,
    OptionsResponse, WorkerOption, HotspotOption,
    SummaryResponse, ReportFilters, SummaryTotals,
    TestCounts, CommodityDistributed, CommodityRecollected, Referrals,
    RecordsResponse, EncounterRecord, PaginationInfo
)
from ...repositories.outreach.workers import WorkerRepository
from ...repositories.outreach.hotspots import HotspotRepository
from ...repositories.outreach.encounters import EncounterRepository
from ...services.outreach.reporting import ReportingService


router = APIRouter()


def require_outreach_access(user: dict = Depends(get_current_user)) -> dict:
    """Require Outreach report access (admin/officer/assistant).

    Args:
        user: Current authenticated user

    Returns:
        User dict

    Raises:
        HTTPException: 403 if user lacks required role
    """
    if user['role'] not in ('admin', 'officer', 'assistant'):
        raise HTTPException(
            status_code=403,
            detail={
                'error': ErrorCode.ACCESS_DENIED,
                'message': 'Outreach report access requires admin, officer or assistant role'
            }
        )
    return user


def get_outreach_db_path(request: Request) -> Path:
    """Get Outreach database path from config.

    Args:
        request: FastAPI request object

    Returns:
        Path to Outreach database

    Raises:
        HTTPException: 500 if database not configured
    """
    config = request.app.state.config
    outreach_db = config.storage.root / 'outreach.db'

    if not outreach_db.exists():
        raise HTTPException(
            status_code=500,
            detail={
                'error': ErrorCode.STORAGE_ERROR,
                'message': 'Outreach database not initialized'
            }
        )

    return outreach_db


def get_reporting_service(request: Request) -> ReportingService:
    """Get ReportingService instance.

    Args:
        request: FastAPI request object

    Returns:
        ReportingService instance
    """
    db_path = get_outreach_db_path(request)

    worker_repo = WorkerRepository(db_path)
    hotspot_repo = HotspotRepository(db_path)
    encounter_repo = EncounterRepository(db_path)

    return ReportingService(worker_repo, hotspot_repo, encounter_repo)


@router.get('/api/outreach/report/months', response_model=MonthsResponse)
def get_available_months(
    request: Request,
    user: dict = Depends(require_outreach_access)
):
    """Get months with Outreach encounter data.

    Returns:
        MonthsResponse with list of months sorted descending

    Requires:
        Authentication: admin/officer/assistant
    """
    service = get_reporting_service(request)

    # Get available months (YYYY-MM format)
    months_list = service.get_available_months()

    # Build response with month info
    month_infos = []
    encounter_repo = EncounterRepository(get_outreach_db_path(request))

    for month_str in months_list:
        year, month = month_str.split('-')
        year = int(year)
        month = int(month)

        # Count encounters for this month
        date_from = f"{month_str}-01"
        if month == 12:
            date_to = f"{year + 1}-01-01"
        else:
            date_to = f"{year}-{month + 1:02d}-01"

        count = encounter_repo.count_encounters(
            date_from=date_from,
            date_to=date_to,
            include_deleted=False
        )

        # Adjust for exact month boundary
        encounters = encounter_repo.query_encounters(
            date_from=date_from,
            date_to=date_to,
            include_deleted=False,
            limit=100000
        )
        filtered = [e for e in encounters if e['visit_date'] < date_to]
        count = len(filtered)

        # Format month label
        month_names = [
            'January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December'
        ]
        label = f"{month_names[month - 1]} {year}"

        month_infos.append(MonthInfo(
            year=year,
            month=month,
            label=label,
            encounter_count=count
        ))

    return MonthsResponse(months=month_infos)


@router.get('/api/outreach/report/options', response_model=OptionsResponse)
def get_filter_options(
    request: Request,
    year: int = Query(..., description="Year"),
    month: int = Query(..., ge=1, le=12, description="Month (1-12)"),
    user: dict = Depends(require_outreach_access)
):
    """Get filter options (workers, hotspots) for selected month.

    Args:
        year: Year
        month: Month (1-12)

    Returns:
        OptionsResponse with workers and hotspots active in that month

    Requires:
        Authentication: admin/officer/assistant
    """
    service = get_reporting_service(request)

    # Format month as YYYY-MM
    month_str = f"{year}-{month:02d}"

    # Get filter options
    options = service.get_filter_options(month_str)

    # Get encounter counts per worker/hotspot
    encounter_repo = EncounterRepository(get_outreach_db_path(request))

    date_from = f"{month_str}-01"
    if month == 12:
        date_to = f"{year + 1}-01-01"
    else:
        date_to = f"{year}-{month + 1:02d}-01"

    encounters = encounter_repo.query_encounters(
        date_from=date_from,
        date_to=date_to,
        include_deleted=False,
        limit=100000
    )

    # Filter by exact month boundary
    filtered_encounters = [e for e in encounters if e['visit_date'] < date_to]

    # Count by worker
    worker_counts = {}
    for enc in filtered_encounters:
        wid = enc['worker_id']
        worker_counts[wid] = worker_counts.get(wid, 0) + 1

    # Count by hotspot
    hotspot_counts = {}
    for enc in filtered_encounters:
        hid = enc['hotspot_id']
        hotspot_counts[hid] = hotspot_counts.get(hid, 0) + 1

    # Build response
    workers = [
        WorkerOption(
            worker_id=w['worker_id'],
            username=w['worker_name'],
            encounter_count=worker_counts.get(w['worker_id'], 0)
        )
        for w in options['workers']
    ]

    hotspots = [
        HotspotOption(
            hotspot_id=h['hotspot_id'],
            name=h['hotspot_name'],
            encounter_count=hotspot_counts.get(h['hotspot_id'], 0)
        )
        for h in options['hotspots']
    ]

    return OptionsResponse(workers=workers, hotspots=hotspots)


@router.get('/api/outreach/report/summary', response_model=SummaryResponse)
def get_summary_report(
    request: Request,
    year: int = Query(..., description="Year"),
    month: int = Query(..., ge=1, le=12, description="Month (1-12)"),
    worker_id: Optional[str] = Query(None, description="Filter by worker"),
    hotspot_id: Optional[str] = Query(None, description="Filter by hotspot"),
    user: dict = Depends(require_outreach_access)
):
    """Get service summary with aggregated totals.

    Args:
        year: Year
        month: Month (1-12)
        worker_id: Optional worker filter
        hotspot_id: Optional hotspot filter

    Returns:
        SummaryResponse with aggregated counts

    Requires:
        Authentication: admin/officer/assistant
    """
    service = get_reporting_service(request)

    # Format month as YYYY-MM
    month_str = f"{year}-{month:02d}"

    # Get summary from service
    summary = service.get_summary(month_str, worker_id, hotspot_id)

    # Build response matching spec format
    test_counts = summary['test_counts']

    # Count unique workers and hotspots
    encounter_repo = EncounterRepository(get_outreach_db_path(request))

    date_from = f"{month_str}-01"
    if month == 12:
        date_to = f"{year + 1}-01-01"
    else:
        date_to = f"{year}-{month + 1:02d}-01"

    encounters = encounter_repo.query_encounters(
        worker_id=worker_id,
        hotspot_id=hotspot_id,
        date_from=date_from,
        date_to=date_to,
        include_deleted=False,
        limit=100000
    )

    # Filter by exact month boundary
    filtered = [e for e in encounters if e['visit_date'] < date_to]

    unique_workers = len(set(e['worker_id'] for e in filtered))
    unique_hotspots = len(set(e['hotspot_id'] for e in filtered))

    # Aggregate commodities
    dist_3cc = sum(e.get('dist_3cc', 0) for e in filtered)
    dist_1cc = sum(e.get('dist_1cc', 0) for e in filtered)
    dist_lds = sum(e.get('dist_lds', 0) for e in filtered)
    dist_alcohol = sum(e.get('dist_alcohol_swab', 0) for e in filtered)
    dist_water = sum(e.get('dist_sterile_water', 0) for e in filtered)
    dist_condom = sum(e.get('dist_condom', 0) for e in filtered)

    recollect_3cc = sum(e.get('recollect_3cc', 0) for e in filtered)
    recollect_1cc = sum(e.get('recollect_1cc', 0) for e in filtered)
    recollect_lds = sum(e.get('recollect_lds', 0) for e in filtered)

    refer_dic = sum(1 for e in filtered if e.get('refer_dic', 0) == 1)

    # Build test counts structure
    tests_dict = {
        'hiv': {
            'positive': test_counts['hiv_reactive'],
            'negative': test_counts['hiv_tested'] - test_counts['hiv_reactive'],
            'not_performed': len(filtered) - test_counts['hiv_tested']
        },
        'hcv': {
            'positive': test_counts['hcv_reactive'],
            'negative': test_counts['hcv_tested'] - test_counts['hcv_reactive'],
            'not_performed': len(filtered) - test_counts['hcv_tested']
        },
        'hbv': {
            'positive': test_counts['hbv_reactive'],
            'negative': test_counts['hbv_tested'] - test_counts['hbv_reactive'],
            'not_performed': len(filtered) - test_counts['hbv_tested']
        },
        'syphilis': {
            'positive': test_counts['syphilis_reactive'],
            'negative': test_counts['syphilis_tested'] - test_counts['syphilis_reactive'],
            'not_performed': len(filtered) - test_counts['syphilis_tested']
        }
    }

    totals = SummaryTotals(
        encounters=len(filtered),
        hotspots=unique_hotspots,
        workers=unique_workers,
        tests=tests_dict,
        commodities_distributed=CommodityDistributed(
            syringe_3cc=dist_3cc,
            syringe_1cc=dist_1cc,
            lds=dist_lds,
            alcohol_swab=dist_alcohol,
            sterile_water=dist_water,
            condom=dist_condom
        ),
        commodities_recollected=CommodityRecollected(
            syringe_3cc=recollect_3cc,
            syringe_1cc=recollect_1cc,
            lds=recollect_lds
        ),
        referrals=Referrals(dic=refer_dic)
    )

    filters = ReportFilters(
        year=year,
        month=month,
        worker_id=worker_id,
        hotspot_id=hotspot_id
    )

    return SummaryResponse(filters=filters, totals=totals)


@router.get('/api/outreach/report/records', response_model=RecordsResponse)
def get_encounter_records(
    request: Request,
    year: int = Query(..., description="Year"),
    month: int = Query(..., ge=1, le=12, description="Month (1-12)"),
    worker_id: Optional[str] = Query(None, description="Filter by worker"),
    hotspot_id: Optional[str] = Query(None, description="Filter by hotspot"),
    search: Optional[str] = Query(None, description="Search in hotspot names"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(25, ge=1, le=100, description="Records per page"),
    user: dict = Depends(require_outreach_access)
):
    """Get paginated encounter records (privacy-safe).

    Args:
        year: Year
        month: Month (1-12)
        worker_id: Optional worker filter
        hotspot_id: Optional hotspot filter
        search: Optional search in hotspot names
        page: Page number (1-indexed)
        page_size: Records per page (max 100)

    Returns:
        RecordsResponse with paginated records

    Requires:
        Authentication: admin/officer/assistant
    """
    service = get_reporting_service(request)

    # Format month as YYYY-MM
    month_str = f"{year}-{month:02d}"

    # Get records from service
    result = service.get_records(month_str, worker_id, hotspot_id, page, page_size)

    # Apply search filter if provided
    records = result['records']
    if search:
        search_lower = search.lower()
        records = [r for r in records if search_lower in r['hotspot_name'].lower()]

        # Recalculate pagination after search
        total_count = len(records)
        total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 0

        # Apply pagination to filtered results
        offset = (page - 1) * page_size
        records = records[offset:offset + page_size]
    else:
        total_count = result['pagination']['total_count']
        total_pages = result['pagination']['total_pages']

    # Format records for response
    formatted_records = []
    for rec in records:
        # Build tests dict
        tests = {}
        for test_result in rec['test_results']:
            tests[test_result['test'].lower()] = test_result['result']

        formatted_records.append(EncounterRecord(
            encounter_id=rec['encounter_id'],
            visit_date=rec['visit_date'],
            worker_username=rec['worker_name'],
            hotspot_name=rec['hotspot_name'],
            client_kind=rec.get('client_kind'),
            user_type=rec.get('user_type'),
            gender=rec.get('gender'),
            tests=tests,
            commodities_distributed=rec['distributions'],
            commodities_recollected={
                'syringe_3cc': rec['distributions'].get('recollect_3cc', 0),
                'syringe_1cc': rec['distributions'].get('recollect_1cc', 0),
                'lds': rec['distributions'].get('recollect_lds', 0)
            },
            referrals={'dic': 1 if rec.get('referred_to_dic') else 0}
        ))

    filters = ReportFilters(
        year=year,
        month=month,
        worker_id=worker_id,
        hotspot_id=hotspot_id
    )

    pagination = PaginationInfo(
        page=page,
        page_size=page_size,
        total_records=total_count,
        total_pages=total_pages
    )

    return RecordsResponse(
        filters=filters,
        records=formatted_records,
        pagination=pagination
    )
