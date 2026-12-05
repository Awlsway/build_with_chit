"""Automatic cutoff date detection from MIS and LMIS data.

Scans date fields in both databases, finds the latest date in each,
takes the minimum (last complete month in BOTH), rounds to month-end.

The cutoff date is used to filter MIS clinical data only (not LMIS logistics data).
"""

from datetime import datetime
from typing import Dict, List, Optional
from calendar import monthrange


def detect_cutoff_from_data(mis_data: Dict[str, List[Dict]], lmis_data: Dict[str, List[Dict]]) -> Dict:
    """Detect cutoff date from MIS and LMIS data.

    Algorithm:
    1. Scan MIS tables for maximum date across RDate, ISDate, Testing Date fields
    2. Scan LMIS tables for maximum date across RDate, IssDate, ConDate fields
    3. Take minimum of the two maximums (last complete month in BOTH databases)
    4. Round to month-end

    This ensures we only use data where BOTH databases have records up to that point.

    Args:
        mis_data: MIS tables dict (e.g., {'01Client': [...], '02IService': [...], ...})
        lmis_data: LMIS tables dict (e.g., {'Item': [...], 'Transaction': [...], ...})

    Returns:
        Dict with:
        - date: ISO 8601 date string (month-end) or None
        - source: 'automatic' or 'none'
        - mis_max: ISO 8601 date string of MIS maximum or None
        - lmis_max: ISO 8601 date string of LMIS maximum or None
        - cutoff_basis: 'min_of_max_dates' or reason for None
    """
    # Scan both databases
    mis_max = scan_mis_dates(mis_data)
    lmis_max = scan_lmis_dates(lmis_data)

    # If either is missing, cannot determine cutoff
    if not mis_max or not lmis_max:
        return {
            'date': None,
            'source': 'none',
            'mis_max': mis_max.isoformat() if mis_max else None,
            'lmis_max': lmis_max.isoformat() if lmis_max else None,
            'cutoff_basis': 'missing_data'
        }

    # Take minimum (last complete month in BOTH databases)
    cutoff_raw = min(mis_max, lmis_max)

    # Round to month-end
    year = cutoff_raw.year
    month = cutoff_raw.month
    last_day = monthrange(year, month)[1]
    cutoff_month_end = datetime(year, month, last_day, 23, 59, 59)

    return {
        'date': cutoff_month_end.isoformat(),
        'source': 'automatic',
        'mis_max': mis_max.isoformat(),
        'lmis_max': lmis_max.isoformat(),
        'cutoff_basis': 'min_of_max_dates'
    }


def scan_mis_dates(mis_data: Dict[str, List[Dict]]) -> Optional[datetime]:
    """Scan MIS tables for maximum date across all date fields.

    Checks:
    - 01Client: RDate (registration date)
    - 02IService: ISDate (individual service date)
    - 05HIV: Testing Date (HIV testing date)

    Args:
        mis_data: MIS tables dict

    Returns:
        Maximum datetime found, or None if no dates
    """
    from backend.app.services.clinical.helpers import parse_date

    max_date = None

    # 01Client: RDate
    for row in mis_data.get('01Client', []):
        date = parse_date(row.get('RDate'))
        if date and (not max_date or date > max_date):
            max_date = date

    # 02IService: ISDate
    for row in mis_data.get('02IService', []):
        date = parse_date(row.get('ISDate'))
        if date and (not max_date or date > max_date):
            max_date = date

    # 05HIV: Testing Date
    for row in mis_data.get('05HIV', []):
        date = parse_date(row.get('Testing Date'))
        if date and (not max_date or date > max_date):
            max_date = date

    return max_date


def scan_lmis_dates(lmis_data: Dict[str, List[Dict]]) -> Optional[datetime]:
    """Scan LMIS tables for maximum date across all date fields.

    Checks all tables for:
    - RDate (received date)
    - IssDate (issued date)
    - ConDate (consumption date)

    Args:
        lmis_data: LMIS tables dict

    Returns:
        Maximum datetime found, or None if no dates
    """
    from backend.app.services.clinical.helpers import parse_date

    max_date = None

    # Check all LMIS tables for common date fields
    for table_name, rows in lmis_data.items():
        for row in rows:
            # Check each date field that might exist
            for field_name in ['RDate', 'IssDate', 'ConDate']:
                date = parse_date(row.get(field_name))
                if date and (not max_date or date > max_date):
                    max_date = date

    return max_date
