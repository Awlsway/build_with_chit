"""HTS calculations - R.No 6-10.

Implements HTS (HIV Testing Services) KPIs following PHASE_05_CLINICAL_SPECIFICATIONS.md.
Uses earliest occurrence logic for new tests (R.No 6-8).
"""

from datetime import datetime
from typing import Dict, List, Optional
from ..helpers import (
    filter_by_period,
    filter_by_risk,
    earliest_occurrence,
    check_retesting_flags,
    calculate_breakdown,
    filter_clients_by_cutoff
)


# Testing_for values for HIV testing (from PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 6)
HIV_TESTING_FOR_VALUES = [1, 3, 5, 7, 12, 15, 16, 18]


def calculate_r_no_6(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 6: PWID HTS (new) - Earliest occurrence.

    Formula: COUNT(distinct CCode) where earliest occurrence,
             Testing_for in (1;3;5;7;12;15;16;18),
             Retesting NAP=0, Retesting GF=0, Risk1=1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 6

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter services by period
    filtered_services = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Filter by Testing_for values
    hiv_tests = [
        row for row in filtered_services
        if row.get('Testing_for') in HIV_TESTING_FOR_VALUES
    ]

    # Filter by retesting flags
    new_tests = [
        row for row in hiv_tests
        if check_retesting_flags(row)
    ]

    # Get earliest occurrence per CCode
    earliest_tests = earliest_occurrence(new_tests, group_by='CCode', date_field='ISDate')

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=1
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_tests = []
    seen_ccodes = set()

    for test in earliest_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        if ccode not in seen_ccodes:
            seen_ccodes.add(ccode)
            pwid_tests.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_tests, client_map)

    return {
        'id': 'hts_pwid_new',
        'name': 'HTS (PWID) - new',
        'category': 'HTS',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_7(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 7: PWUD HTS (new) - Earliest occurrence.

    Formula: Same as R.No 6, but Risk1 = 2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 7

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter services by period
    filtered_services = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Filter by Testing_for values
    hiv_tests = [
        row for row in filtered_services
        if row.get('Testing_for') in HIV_TESTING_FOR_VALUES
    ]

    # Filter by retesting flags
    new_tests = [
        row for row in hiv_tests
        if check_retesting_flags(row)
    ]

    # Get earliest occurrence per CCode
    earliest_tests = earliest_occurrence(new_tests, group_by='CCode', date_field='ISDate')

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_tests = []
    seen_ccodes = set()

    for test in earliest_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        if ccode not in seen_ccodes:
            seen_ccodes.add(ccode)
            pwud_tests.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_tests, client_map)

    return {
        'id': 'hts_pwud_new',
        'name': 'HTS (PWUD) - new',
        'category': 'HTS',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_8(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 8: SP/PT/FM/other HTS (new) - Earliest occurrence.

    Formula: Same as R.No 6, but Risk1 > 2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 8

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter services by period
    filtered_services = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Filter by Testing_for values
    hiv_tests = [
        row for row in filtered_services
        if row.get('Testing_for') in HIV_TESTING_FOR_VALUES
    ]

    # Filter by retesting flags
    new_tests = [
        row for row in hiv_tests
        if check_retesting_flags(row)
    ]

    # Get earliest occurrence per CCode
    earliest_tests = earliest_occurrence(new_tests, group_by='CCode', date_field='ISDate')

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1>2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_tests = []
    seen_ccodes = set()

    for test in earliest_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 > 2 (Other)
        risk1 = client.get('Risk1')
        if type(risk1) not in (int, float) or risk1 <= 2:
            continue

        if ccode not in seen_ccodes:
            seen_ccodes.add(ccode)
            other_tests.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_tests, client_map)

    return {
        'id': 'hts_other_new',
        'name': 'HTS (SP/PT/FM/other) - new',
        'category': 'HTS',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_9(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 9: OVP HTS (new) - Aggregate.

    Formula: R.No 7 + R.No 8
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 9

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 7 and R.No 8
    r_no_7 = calculate_r_no_7(snapshot, period, year, cutoff)
    r_no_8 = calculate_r_no_8(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r_no_7['value'] + r_no_8['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_7['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_7['breakdown'][category].get(key, 0) +
                r_no_8['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'hts_ovp_new',
        'name': 'HTS (OVP) - new',
        'category': 'HTS',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_7['value'],
            'other': r_no_8['value']
        }
    }


def calculate_r_no_10(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 10: PWID HIV+ (ALL positive tests, not just new).

    Formula: COUNT(CCode) where Results=1,
             Testing_for in (1;3;5;7;12;15;16;18),
             Risk1=1

    Note: COUNT (not distinct) - counts ALL positive test records
    Does NOT filter Retesting GF - includes both new and retesting positives

    CORRECTED: Previously incorrectly filtered Retesting GF=0
    R.No 10 = ALL HIV+ tests (new + retesting)
    R.No 18 = NEW HIV+ tests only (Retesting GF=0)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 10 (corrected interpretation)

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    hiv_rows = snapshot.mis_data.get('05HIV', [])

    # Filter by period
    filtered_hiv = filter_by_period(hiv_rows, period, year, 'HDate', cutoff)

    # Filter by Results=1 (HIV positive)
    positive_tests = [
        row for row in filtered_hiv
        if row.get('Results') == 1
    ]

    # Filter by Testing_for values
    hiv_tests = [
        row for row in positive_tests
        if row.get('Testing_for') in HIV_TESTING_FOR_VALUES
    ]

    # NO FILTER on Retesting GF - count ALL positive tests (new + retesting)
    # This is the key difference from R.No 18 (which filters Retesting GF=0)

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=1
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_positives = []

    for test in hiv_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_positives.append(test)

    # Calculate breakdown (note: may count same client multiple times)
    breakdown = calculate_breakdown(pwid_positives, client_map)

    return {
        'id': 'hiv_positive_pwid',
        'name': 'HIV+ (PWID)',
        'category': 'HIV+',
        'value': len(pwid_positives),  # COUNT, not distinct
        'breakdown': breakdown
    }
