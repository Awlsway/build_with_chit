"""Reach calculations - R.No 1-5.

Reuses Phase 1 proven implementation for R.No 1.
Implements R.No 2-5 following PHASE_05_CLINICAL_SPECIFICATIONS.md.
"""

from datetime import datetime
from typing import Dict, List, Optional
from ...reach import calculate_reach  # R.No 1 from Phase 1
from ..helpers import filter_by_period, filter_by_risk, calculate_breakdown, filter_clients_by_cutoff


def calculate_r_no_1(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 1: PWID Reach (Phase 1 proven implementation).

    CRITICAL: Must match Phase 1 baseline:
    - Annual: 885
    - Jan-Jun: 719
    - Jul-Dec: 166

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Reuse Phase 1 implementation exactly
    client_rows = snapshot.mis_data.get('01Client', [])
    return calculate_reach(client_rows, period=period, year=year, cutoff=cutoff)


def calculate_r_no_2(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 2: PWID New Reach - LEFT(CCode, 4) = year.

    Formula: COUNT(distinct CCode) where LEFT(CCode, 4) = '2026' and Risk1 = 1
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 2

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])

    # Filter by period
    filtered = filter_by_period(client_rows, period, year, 'RDate', cutoff)

    # Filter by Risk1 = 1 (PWID)
    pwid_rows = filter_by_risk(filtered, risk_condition=1)

    # Filter by LEFT(CCode, 4) = year
    year_str = str(year)
    new_clients = []
    seen_ccodes = set()

    for row in pwid_rows:
        ccode = row.get('CCode')
        if not ccode:
            continue

        # Check LEFT(CCode, 4) = year
        ccode_str = str(ccode)
        if len(ccode_str) >= 4 and ccode_str[:4] == year_str:
            if ccode not in seen_ccodes:
                seen_ccodes.add(ccode)
                new_clients.append(row)

    # Build client map for breakdown
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Calculate breakdown
    breakdown = calculate_breakdown(new_clients, client_map)

    return {
        'id': 'new_reach_pwid',
        'name': 'New Reach (PWID)',
        'category': 'New Reach',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_3(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 3: PWUD Reach.

    Formula: COUNT(distinct CCode) where Risk1 = 2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 3

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])

    # Filter by period
    filtered = filter_by_period(client_rows, period, year, 'RDate', cutoff)

    # Filter by Risk1 = 2 (PWUD)
    pwud_rows = filter_by_risk(filtered, risk_condition=2)

    # Count distinct CCode
    seen_ccodes = set()
    unique_clients = []

    for row in pwud_rows:
        ccode = row.get('CCode')
        if not ccode:
            continue
        if ccode not in seen_ccodes:
            seen_ccodes.add(ccode)
            unique_clients.append(row)

    # Build client map for breakdown
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Calculate breakdown
    breakdown = calculate_breakdown(unique_clients, client_map)

    return {
        'id': 'reach_pwud',
        'name': 'Reach (PWUD)',
        'category': 'Reach',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_4(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 4: SP/PT/FM/other Reach.

    Formula: COUNT(distinct CCode) where Risk1 > 2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 4

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])

    # Filter by period
    filtered = filter_by_period(client_rows, period, year, 'RDate', cutoff)

    # Filter by Risk1 > 2 (Other)
    other_rows = filter_by_risk(filtered, risk_condition=lambda r: r > 2)

    # Count distinct CCode
    seen_ccodes = set()
    unique_clients = []

    for row in other_rows:
        ccode = row.get('CCode')
        if not ccode:
            continue
        if ccode not in seen_ccodes:
            seen_ccodes.add(ccode)
            unique_clients.append(row)

    # Build client map for breakdown
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Calculate breakdown
    breakdown = calculate_breakdown(unique_clients, client_map)

    return {
        'id': 'reach_other',
        'name': 'Reach (SP/PT/FM/other)',
        'category': 'Reach',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_5(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 5: OVP Reach (Aggregate).

    Formula: R.No 3 + R.No 4
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 5

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 3 and R.No 4
    r_no_3 = calculate_r_no_3(snapshot, period, year, cutoff)
    r_no_4 = calculate_r_no_4(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r_no_3['value'] + r_no_4['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_3['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_3['breakdown'][category].get(key, 0) +
                r_no_4['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'reach_ovp',
        'name': 'Reach (OVP)',
        'category': 'Reach',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_3['value'],
            'other': r_no_4['value']
        }
    }
