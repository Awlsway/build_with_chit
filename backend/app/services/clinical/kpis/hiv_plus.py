"""HIV+ and New HTS calculations - R.No 11-20.

R.No 11-13: HIV+ (ALL positive tests, no Retesting GF filter)
R.No 14-17: New HTS (earliest occurrence with Testing=1 field)
R.No 18-20: New HIV+ (Retesting GF=0 filter)

Implements calculations following PHASE_05_CLINICAL_SPECIFICATIONS.md.
"""

from datetime import datetime
from typing import Dict, Optional
from ..helpers import (
    filter_by_period,
    filter_by_risk,
    earliest_occurrence,
    calculate_breakdown,
    filter_clients_by_cutoff
)


# HIV testing service codes (reused from hts.py)
HIV_TESTING_FOR_VALUES = [1, 3, 5, 7, 12, 15, 16, 18]


def calculate_r_no_11(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 11: PWUD HIV+ (ALL positive tests).

    Formula: COUNT(CCode) where Results=1,
             Testing_for in (1;3;5;7;12;15;16;18),
             Risk1=2

    Note: COUNT (not distinct) - counts ALL positive test records
    Does NOT filter Retesting GF - includes both new and retesting positives

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 11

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

    # NO FILTER on Retesting GF - count ALL positive tests

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_positives = []

    for test in hiv_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_positives.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_positives, client_map)

    return {
        'id': 'hiv_positive_pwud',
        'name': 'HIV+ (PWUD)',
        'category': 'HIV+',
        'value': len(pwud_positives),
        'breakdown': breakdown
    }


def calculate_r_no_12(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 12: SP/PT/FM/other HIV+ (ALL positive tests).

    Formula: COUNT(CCode) where Results=1,
             Testing_for in (1;3;5;7;12;15;16;18),
             Risk1>2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 12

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

    # NO FILTER on Retesting GF

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1>2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_positives = []

    for test in hiv_tests:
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

        other_positives.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_positives, client_map)

    return {
        'id': 'hiv_positive_other',
        'name': 'HIV+ (SP/PT/FM/other)',
        'category': 'HIV+',
        'value': len(other_positives),
        'breakdown': breakdown
    }


def calculate_r_no_13(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 13: OVP HIV+ (Aggregate).

    Formula: R.No 11 + R.No 12
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 13

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 11 and R.No 12
    r_no_11 = calculate_r_no_11(snapshot, period, year, cutoff)
    r_no_12 = calculate_r_no_12(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r_no_11['value'] + r_no_12['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_11['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_11['breakdown'][category].get(key, 0) +
                r_no_12['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'hiv_positive_ovp',
        'name': 'HIV+ (OVP)',
        'category': 'HIV+',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_11['value'],
            'other': r_no_12['value']
        }
    }


def calculate_r_no_14(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 14: PWID new HTS (earliest occurrence with Testing=1).

    Formula: COUNT(distinct CCode) where earliest occurrence,
             Testing=1, Retesting NAP=0, Retesting GF=0, Risk1=1

    Note: Uses Testing=1 field (not Testing_for values)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 14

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

    # Filter by Testing=1
    hts_services = [
        row for row in filtered_services
        if row.get('Testing') == 1
    ]

    # Filter by retesting flags (Retesting NAP=0 and Retesting GF=0)
    new_tests = []
    for row in hts_services:
        retesting_nap = row.get('Retesting NAP', 0)
        retesting_gf = row.get('Retesting GF', 0)
        if not retesting_nap and not retesting_gf:
            new_tests.append(row)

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
        'id': 'hts_pwid_new_testing_field',
        'name': 'new HTS (PWID)',
        'category': 'new HTS',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_15(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 15: PWUD new HTS (earliest occurrence with Testing=1).

    Formula: Same as R.No 14, but Risk1=2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 15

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

    # Filter by Testing=1
    hts_services = [
        row for row in filtered_services
        if row.get('Testing') == 1
    ]

    # Filter by retesting flags
    new_tests = []
    for row in hts_services:
        retesting_nap = row.get('Retesting NAP', 0)
        retesting_gf = row.get('Retesting GF', 0)
        if not retesting_nap and not retesting_gf:
            new_tests.append(row)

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
        'id': 'hts_pwud_new_testing_field',
        'name': 'new HTS (PWUD)',
        'category': 'new HTS',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_16(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 16: SP/PT/FM/other new HTS (earliest occurrence with Testing=1).

    Formula: Same as R.No 14, but Risk1>2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 16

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

    # Filter by Testing=1
    hts_services = [
        row for row in filtered_services
        if row.get('Testing') == 1
    ]

    # Filter by retesting flags
    new_tests = []
    for row in hts_services:
        retesting_nap = row.get('Retesting NAP', 0)
        retesting_gf = row.get('Retesting GF', 0)
        if not retesting_nap and not retesting_gf:
            new_tests.append(row)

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
        'id': 'hts_other_new_testing_field',
        'name': 'new HTS (SP/PT/FM/other)',
        'category': 'new HTS',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_17(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 17: OVP new HTS (Aggregate).

    Formula: R.No 15 + R.No 16
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 17

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 15 and R.No 16
    r_no_15 = calculate_r_no_15(snapshot, period, year, cutoff)
    r_no_16 = calculate_r_no_16(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r_no_15['value'] + r_no_16['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_15['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_15['breakdown'][category].get(key, 0) +
                r_no_16['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'hts_ovp_new_testing_field',
        'name': 'new HTS (OVP)',
        'category': 'new HTS',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_15['value'],
            'other': r_no_16['value']
        }
    }


def calculate_r_no_18(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 18: PWID new (+) - NEW HIV+ only (Retesting GF=0).

    Formula: COUNT(CCode) where Results=1,
             Testing_for in (1;3;5;7;12;15;16;18),
             Retesting GF=0, Risk1=1

    Note: This is different from R.No 10 which counts ALL positive tests

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 18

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

    # Filter by Retesting GF=0 (NEW positive tests only)
    new_positives = [
        row for row in hiv_tests
        if not row.get('Retesting GF', 0)
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=1
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_new_positives = []

    for test in new_positives:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_new_positives.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_new_positives, client_map)

    return {
        'id': 'hiv_positive_pwid_new',
        'name': 'new (+) (PWID)',
        'category': 'new (+)',
        'value': len(pwid_new_positives),
        'breakdown': breakdown
    }


def calculate_r_no_19(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 19: PWUD new (+) - NEW HIV+ only (Retesting GF=0).

    Formula: Same as R.No 18, but Risk1=2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 19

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

    # Filter by Retesting GF=0
    new_positives = [
        row for row in hiv_tests
        if not row.get('Retesting GF', 0)
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_new_positives = []

    for test in new_positives:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_new_positives.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_new_positives, client_map)

    return {
        'id': 'hiv_positive_pwud_new',
        'name': 'new (+) (PWUD)',
        'category': 'new (+)',
        'value': len(pwud_new_positives),
        'breakdown': breakdown
    }


def calculate_r_no_20(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 20: SP/PT/FM/other new (+) - NEW HIV+ only (Retesting GF=0).

    Formula: Same as R.No 18, but Risk1>2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 20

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

    # Filter by Retesting GF=0
    new_positives = [
        row for row in hiv_tests
        if not row.get('Retesting GF', 0)
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1>2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_new_positives = []

    for test in new_positives:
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

        other_new_positives.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_new_positives, client_map)

    return {
        'id': 'hiv_positive_other_new',
        'name': 'new (+) (SP/PT/FM/other)',
        'category': 'new (+)',
        'value': len(other_new_positives),
        'breakdown': breakdown
    }
