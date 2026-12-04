"""Clinical calculation helper functions.

Reuses proven functions from Phase 1 (reach.py) and follows exact specifications
from PHASE_05_CLINICAL_SPECIFICATIONS.md.
"""

from datetime import datetime
from typing import List, Dict, Optional, Any
from collections import defaultdict

# Reuse from Phase 1
from ..reach import parse_date, PERIODS


def filter_by_period(
    rows: List[Dict],
    period: str,
    year: int,
    date_field: str = 'ISDate',
    cutoff: Optional[datetime] = None
) -> List[Dict]:
    """Filter rows by period (annual, jan-jun, jul-dec) and optional cutoff date.

    Args:
        rows: List of records to filter
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year
        date_field: Field name containing the date (default: 'ISDate')
        cutoff: Optional cutoff date - exclude records after this date

    Returns:
        Filtered list of records within the period and before/on cutoff
    """
    if period not in PERIODS:
        raise ValueError(f"Invalid period: {period}. Must be one of {list(PERIODS.keys())}")

    start_month, end_month = PERIODS[period]
    filtered = []

    for row in rows:
        date_value = parse_date(row.get(date_field))
        if not date_value:
            continue
        if date_value.year != year:
            continue
        if not start_month <= date_value.month <= end_month:
            continue
        # Check cutoff date if provided
        if cutoff and date_value > cutoff:
            continue
        filtered.append(row)

    return filtered


def filter_clients_by_cutoff(
    client_rows: List[Dict],
    cutoff: Optional[datetime] = None
) -> List[Dict]:
    """Filter clients by registration date <= cutoff.

    Used to ensure only clients registered before/on cutoff date are included
    in calculations. Applies to MIS data only (not LMIS).

    Args:
        client_rows: List of client records (from 01Client table)
        cutoff: Optional cutoff date - exclude clients registered after this date

    Returns:
        Filtered list of clients registered before/on cutoff (or all if cutoff is None)
    """
    if not cutoff:
        return client_rows

    filtered = []
    for row in client_rows:
        rdate = parse_date(row.get('RDate'))
        # Include if no RDate or RDate <= cutoff
        if not rdate or rdate <= cutoff:
            filtered.append(row)

    return filtered


def filter_by_risk(rows: List[Dict], risk_condition: Any) -> List[Dict]:
    """Filter by Risk1 field.

    Args:
        rows: List of records to filter
        risk_condition: Can be:
            - int (e.g., 1 for PWID, 2 for PWUD)
            - callable (e.g., lambda r: r > 2 for Other)

    Returns:
        Filtered list matching the risk condition
    """
    filtered = []

    for row in rows:
        risk_value = row.get('Risk1')

        # Skip if Risk1 is not numeric
        if type(risk_value) not in (int, float):
            continue

        # Check condition
        if callable(risk_condition):
            if risk_condition(risk_value):
                filtered.append(row)
        else:
            if risk_value == risk_condition:
                filtered.append(row)

    return filtered


def earliest_occurrence(
    rows: List[Dict],
    group_by: str,
    date_field: str
) -> List[Dict]:
    """Return earliest record per group (for HTS KPIs).

    Used by R.No 6-8 (HTS new) - returns the FIRST occurrence of each client.

    Args:
        rows: List of records
        group_by: Field to group by (usually 'CCode')
        date_field: Field containing the date (usually 'ISDate')

    Returns:
        List of earliest records per group
    """
    # Group records by the grouping field
    groups = defaultdict(list)

    for row in rows:
        key = row.get(group_by)
        if not key:
            continue

        date_value = parse_date(row.get(date_field))
        if not date_value:
            continue

        groups[key].append((date_value, row))

    # Return earliest record per group
    earliest = []
    for key, records in groups.items():
        # Sort by date and take the first
        records.sort(key=lambda x: x[0])
        earliest.append(records[0][1])

    return earliest


def check_retesting_flags(row: Dict) -> bool:
    """Check if Retesting NAP=0 and Retesting GF=0.

    Used by newly diagnosed KPIs (R.No 6-10, etc.) to exclude retesting cases.

    Per PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 6:
    - Retesting NAP = 0 (not NAP retesting)
    - Retesting GF = 0 (not GF retesting)

    Args:
        row: Record to check

    Returns:
        True if both retesting flags are 0 (or falsy), False otherwise
    """
    # Both must be 0 or falsy (None, empty)
    retesting_nap = row.get('Retesting NAP', 0)
    retesting_gf = row.get('Retesting GF', 0)

    # Check both are 0 (or evaluate to False)
    return not retesting_nap and not retesting_gf


def calculate_breakdown(
    rows: List[Dict],
    client_map: Dict[str, Dict]
) -> Dict[str, Dict[str, int]]:
    """Calculate gender/age/service point/risk group breakdown.

    Reuses Phase 1 logic from reach.py.

    Args:
        rows: List of records (with CCode)
        client_map: Map of CCode -> client record from 01Client

    Returns:
        Breakdown dictionary with counts per category
    """
    breakdown = {
        'gender': {'Male': 0, 'Female': 0, 'Other': 0},
        'ageGroup': {'<25': 0, '25 & above': 0, 'Unknown': 0},
        'servicePoint': {'Outreach': 0, 'DIC': 0, 'Unknown': 0},
        'riskGroup': {'PWID': 0, 'PWUD': 0, 'Other': 0},
    }

    for row in rows:
        ccode = row.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Gender (from Phase 1 reach.py:37)
        gender = 'Male' if client.get('Genders') == 1 else 'Female' if client.get('Genders') == 2 else 'Other'

        # Age (from Phase 1 reach.py:38-43)
        age = client.get('Age')
        try:
            # JS null < 25 is true; undefined < 25 is false
            young = float(0 if age is None and 'Age' in client else age) < 25
        except (ValueError, TypeError):
            young = False
        age_group = '<25' if young else '25 & above'

        # Service Point (from Phase 1 reach.py:44)
        point = 'Outreach' if client.get('SPoint') == 1 else 'DIC' if client.get('SPoint') == 2 else 'Unknown'

        # Risk Group
        risk1 = client.get('Risk1')
        if type(risk1) in (int, float):
            if risk1 == 1:
                risk_group = 'PWID'
            elif risk1 == 2:
                risk_group = 'PWUD'
            else:
                risk_group = 'Other'
        else:
            risk_group = 'Other'

        # Increment counts
        breakdown['gender'][gender] += 1
        breakdown['ageGroup'][age_group] += 1
        breakdown['servicePoint'][point] += 1
        breakdown['riskGroup'][risk_group] += 1

    return breakdown
