"""Hepatitis B and C calculations - R.No 51-60.

Implements Hepatitis B vaccination and Hepatitis C testing/reactive KPIs
following PHASE_05_CLINICAL_SPECIFICATIONS.md.

R.No 51-53: HBV vaccinated (Third Time Vacc = 1)
R.No 54-57: HCV test (Testing_C = 1)
R.No 58-60: HCV reactive (Results = 1, Testing_for = 4)
"""

from datetime import datetime
from typing import Dict, Optional
from ..helpers import filter_by_risk, calculate_breakdown, filter_clients_by_cutoff


def calculate_r_no_51(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 51: PWUD HBV vaccinated.

    Formula: COUNT([02IService].CCode) where [Third Time Vacc] = 1 and Risk1 = 2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 51

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used - vaccination status)
        year: Reporting year (not used - vaccination status)

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by Third Time Vacc = 1 (completed 3-dose HBV vaccination)
    vaccinated = [
        row for row in service_rows
        if row.get('Third Time Vacc') == 1
    ]

    # Join with client data and filter by Risk1 = 2 (PWUD)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_vaccinated = []
    seen_ccodes = set()

    for service in vaccinated:
        ccode = service.get('CCode')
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
            pwud_vaccinated.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_vaccinated, client_map)

    return {
        'id': 'hbv_vaccinated_pwud',
        'name': 'HBV vaccinated (PWUD)',
        'category': 'HBV vaccinated',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_52(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 52: SP/PT/FM/other HBV vaccinated.

    Formula: COUNT([02IService].CCode) where [Third Time Vacc] = 1 and Risk1 > 2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 52

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used)
        year: Reporting year (not used)

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by Third Time Vacc = 1
    vaccinated = [
        row for row in service_rows
        if row.get('Third Time Vacc') == 1
    ]

    # Join with client data and filter by Risk1 > 2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_vaccinated = []
    seen_ccodes = set()

    for service in vaccinated:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 > 2 (SP/PT/FM/other)
        risk1 = client.get('Risk1')
        if type(risk1) not in (int, float) or risk1 <= 2:
            continue

        if ccode not in seen_ccodes:
            seen_ccodes.add(ccode)
            other_vaccinated.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_vaccinated, client_map)

    return {
        'id': 'hbv_vaccinated_other',
        'name': 'HBV vaccinated (SP/PT/FM/other)',
        'category': 'HBV vaccinated',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_53(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 53: OVP HBV vaccinated.

    Formula: sum of R.No 51 and 52

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 53

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown (summed)
    """
    r51 = calculate_r_no_51(snapshot, period, year)
    r52 = calculate_r_no_52(snapshot, period, year)

    # Sum values
    total_value = r51['value'] + r52['value']

    # Merge breakdowns
    merged_breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {}
    }

    for category in merged_breakdown.keys():
        for key in r51['breakdown'][category].keys():
            merged_breakdown[category][key] = (
                r51['breakdown'][category][key] + r52['breakdown'][category][key]
            )

    return {
        'id': 'hbv_vaccinated_ovp',
        'name': 'HBV vaccinated (OVP)',
        'category': 'HBV vaccinated',
        'value': total_value,
        'breakdown': merged_breakdown
    }


def calculate_r_no_54(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 54: PWID HCV test.

    Formula: COUNT([02IService].CCode) where [Testing_C] = 1 and Risk1 = 1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 54

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used)
        year: Reporting year (not used)

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by Testing_C = 1 (HCV test)
    hcv_tests = [
        row for row in service_rows
        if row.get('Testing_C') == 1
    ]

    # Join with client data and filter by Risk1 = 1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_tests = []
    seen_ccodes = set()

    for service in hcv_tests:
        ccode = service.get('CCode')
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
            pwid_tests.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_tests, client_map)

    return {
        'id': 'hcv_test_pwid',
        'name': 'HCV test (PWID)',
        'category': 'HCV test',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_55(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 55: PWUD HCV test.

    Formula: COUNT([02IService].CCode) where [Testing_C] = 1 and Risk1 = 2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 55

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used)
        year: Reporting year (not used)

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by Testing_C = 1
    hcv_tests = [
        row for row in service_rows
        if row.get('Testing_C') == 1
    ]

    # Join with client data and filter by Risk1 = 2 (PWUD)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_tests = []
    seen_ccodes = set()

    for service in hcv_tests:
        ccode = service.get('CCode')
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
            pwud_tests.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_tests, client_map)

    return {
        'id': 'hcv_test_pwud',
        'name': 'HCV test (PWUD)',
        'category': 'HCV test',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_56(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 56: SP/PT/FM/other HCV test.

    Formula: COUNT([02IService].CCode) where [Testing_C] = 1 and Risk1 > 2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 56

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used)
        year: Reporting year (not used)

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by Testing_C = 1
    hcv_tests = [
        row for row in service_rows
        if row.get('Testing_C') == 1
    ]

    # Join with client data and filter by Risk1 > 2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_tests = []
    seen_ccodes = set()

    for service in hcv_tests:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 > 2 (SP/PT/FM/other)
        risk1 = client.get('Risk1')
        if type(risk1) not in (int, float) or risk1 <= 2:
            continue

        if ccode not in seen_ccodes:
            seen_ccodes.add(ccode)
            other_tests.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_tests, client_map)

    return {
        'id': 'hcv_test_other',
        'name': 'HCV test (SP/PT/FM/other)',
        'category': 'HCV test',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_57(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 57: OVP HCV test.

    Formula: sum of R.No 55 and 56

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 57

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown (summed)
    """
    r55 = calculate_r_no_55(snapshot, period, year)
    r56 = calculate_r_no_56(snapshot, period, year)

    # Sum values
    total_value = r55['value'] + r56['value']

    # Merge breakdowns
    merged_breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {}
    }

    for category in merged_breakdown.keys():
        for key in r55['breakdown'][category].keys():
            merged_breakdown[category][key] = (
                r55['breakdown'][category][key] + r56['breakdown'][category][key]
            )

    return {
        'id': 'hcv_test_ovp',
        'name': 'HCV test (OVP)',
        'category': 'HCV test',
        'value': total_value,
        'breakdown': merged_breakdown
    }


def calculate_r_no_58(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 58: PWID HCV(+).

    Formula: COUNT([05HIV].CCode) where Results = 1, Testing_for = 4, Risk1 = 1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 58

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used)
        year: Reporting year (not used)

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    hiv_rows = snapshot.mis_data.get('05HIV', [])

    # Filter by Results = 1 (reactive) and Testing_for = 4 (HCV)
    hcv_positive = [
        row for row in hiv_rows
        if row.get('Results') == 1 and row.get('Testing_for') == 4
    ]

    # Join with client data and filter by Risk1 = 1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_positive = []
    seen_ccodes = set()

    for test in hcv_positive:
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
            pwid_positive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_positive, client_map)

    return {
        'id': 'hcv_positive_pwid',
        'name': 'HCV(+) (PWID)',
        'category': 'HCV(+)',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_59(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 59: PWUD HCV(+).

    Formula: COUNT([05HIV].CCode) where Results = 1, Testing_for = 4, Risk1 = 2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 59

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used)
        year: Reporting year (not used)

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    hiv_rows = snapshot.mis_data.get('05HIV', [])

    # Filter by Results = 1 and Testing_for = 4
    hcv_positive = [
        row for row in hiv_rows
        if row.get('Results') == 1 and row.get('Testing_for') == 4
    ]

    # Join with client data and filter by Risk1 = 2 (PWUD)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_positive = []
    seen_ccodes = set()

    for test in hcv_positive:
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
            pwud_positive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_positive, client_map)

    return {
        'id': 'hcv_positive_pwud',
        'name': 'HCV(+) (PWUD)',
        'category': 'HCV(+)',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }


def calculate_r_no_60(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 60: SP/PT/FM/other HCV(+).

    Formula: COUNT([05HIV].CCode) where Results = 1, Testing_for = 4, Risk1 > 2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 60

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used)
        year: Reporting year (not used)

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    hiv_rows = snapshot.mis_data.get('05HIV', [])

    # Filter by Results = 1 and Testing_for = 4
    hcv_positive = [
        row for row in hiv_rows
        if row.get('Results') == 1 and row.get('Testing_for') == 4
    ]

    # Join with client data and filter by Risk1 > 2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_positive = []
    seen_ccodes = set()

    for test in hcv_positive:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 > 2 (SP/PT/FM/other)
        risk1 = client.get('Risk1')
        if type(risk1) not in (int, float) or risk1 <= 2:
            continue

        if ccode not in seen_ccodes:
            seen_ccodes.add(ccode)
            other_positive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_positive, client_map)

    return {
        'id': 'hcv_positive_other',
        'name': 'HCV(+) (SP/PT/FM/other)',
        'category': 'HCV(+)',
        'value': len(seen_ccodes),
        'breakdown': breakdown
    }
