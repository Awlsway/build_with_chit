"""Clinical KPIs Batch 05 - R.No 41-50.

R.No 41: OVP STI (sum of R.No 39 + 40)
R.No 42-44: HBV test (PWID, PWUD, SP/PT/FM/other)
R.No 45: OVP HBV test (sum of R.No 43 + 44)
R.No 46-48: HBV (+) reactive results (PWID, PWUD, SP/PT/FM/other)
R.No 49: OVP HBV (+) (sum of R.No 47 + 48)
R.No 50: PWID HBV vaccinated

Implements calculations following PHASE_05_CLINICAL_SPECIFICATIONS.md.
"""

from datetime import datetime
from typing import Dict, Optional
from ..helpers import (
    filter_clients_by_cutoff,
    filter_by_period,
    filter_by_risk,
    calculate_breakdown
)


def calculate_r_no_41(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 41: OVP STI (sum of R.No 39 + 40).

    Formula: sum of R.No 39 (PWUD STI) and R.No 40 (SP/PT/FM/other STI)

    Note: This is a derived KPI - requires R.No 39 and 40 to be calculated first
    Will raise ValueError if R.No 39 or 40 are not implemented yet.

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 41

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Import calculate_kpi from engine to avoid circular dependency
    from ..engine import calculate_kpi

    try:
        # Calculate R.No 39 and R.No 40
        r_no_39 = calculate_kpi(39, snapshot, period, year, cutoff)
        r_no_40 = calculate_kpi(40, snapshot, period, year, cutoff)

        # Sum the values
        total_value = r_no_39['value'] + r_no_40['value']

        # Merge breakdowns
        breakdown = {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {},
        }

        for category in breakdown.keys():
            for key in r_no_39['breakdown'][category].keys():
                breakdown[category][key] = (
                    r_no_39['breakdown'][category].get(key, 0) +
                    r_no_40['breakdown'][category].get(key, 0)
                )

        return {
            'id': 'sti_ovp',
            'name': 'STI (OVP)',
            'category': 'STI',
            'value': total_value,
            'breakdown': breakdown,
            'components': {
                'pwud': r_no_39['value'],
                'other': r_no_40['value']
            }
        }
    except ValueError as e:
        # R.No 39 or 40 not implemented yet
        raise ValueError(f"R.No 41 requires R.No 39 and 40 to be implemented: {e}")


def calculate_r_no_42(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 42: PWID HBV test.

    Formula: COUNT(CCode) from 02IService join 01Client
             where Testing_B=1, Risk1=1 (PWID)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 42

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

    # Filter by Testing_B = 1 (HBV test)
    hbv_tests = [
        row for row in filtered_services
        if row.get('Testing_B') == 1
    ]

    # Join with client data to filter by Risk1=1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_hbv_tests = []

    for test in hbv_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_hbv_tests.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_hbv_tests, client_map)

    return {
        'id': 'hbv_test_pwid',
        'name': 'HBV test (PWID)',
        'category': 'HBV test',
        'value': len(pwid_hbv_tests),
        'breakdown': breakdown
    }


def calculate_r_no_43(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 43: PWUD HBV test.

    Formula: COUNT(CCode) from 02IService join 01Client
             where Testing_B=1, Risk1=2 (PWUD)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 43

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

    # Filter by Testing_B = 1 (HBV test)
    hbv_tests = [
        row for row in filtered_services
        if row.get('Testing_B') == 1
    ]

    # Join with client data to filter by Risk1=2 (PWUD)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_hbv_tests = []

    for test in hbv_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_hbv_tests.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_hbv_tests, client_map)

    return {
        'id': 'hbv_test_pwud',
        'name': 'HBV test (PWUD)',
        'category': 'HBV test',
        'value': len(pwud_hbv_tests),
        'breakdown': breakdown
    }


def calculate_r_no_44(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 44: SP/PT/FM/other HBV test.

    Formula: COUNT(CCode) from 02IService join 01Client
             where Testing_B=1, Risk1>2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 44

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

    # Filter by Testing_B = 1 (HBV test)
    hbv_tests = [
        row for row in filtered_services
        if row.get('Testing_B') == 1
    ]

    # Join with client data to filter by Risk1>2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_hbv_tests = []

    for test in hbv_tests:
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

        other_hbv_tests.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_hbv_tests, client_map)

    return {
        'id': 'hbv_test_other',
        'name': 'HBV test (SP/PT/FM/other)',
        'category': 'HBV test',
        'value': len(other_hbv_tests),
        'breakdown': breakdown
    }


def calculate_r_no_45(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 45: OVP HBV test (sum of R.No 43 + 44).

    Formula: sum of R.No 43 (PWUD HBV test) and R.No 44 (SP/PT/FM/other HBV test)

    Note: This is a derived KPI - requires R.No 43 and 44 to be calculated first

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 45

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 43 and R.No 44
    r_no_43 = calculate_r_no_43(snapshot, period, year)
    r_no_44 = calculate_r_no_44(snapshot, period, year)

    # Sum the values
    total_value = r_no_43['value'] + r_no_44['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_43['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_43['breakdown'][category].get(key, 0) +
                r_no_44['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'hbv_test_ovp',
        'name': 'HBV test (OVP)',
        'category': 'HBV test',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_43['value'],
            'other': r_no_44['value']
        }
    }


def calculate_r_no_46(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 46: PWID HBV (+) reactive result.

    Formula: COUNT(CCode) from 05HIV join 01Client
             where Results=1, Testing_for=2 (HBV), Risk1=1 (PWID)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 46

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

    # Filter by Results=1 (reactive) and Testing_for=2 (HBV)
    hbv_reactive = [
        row for row in filtered_hiv
        if row.get('Results') == 1 and row.get('Testing_for') == 2
    ]

    # Join with client data to filter by Risk1=1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_hbv_reactive = []

    for test in hbv_reactive:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_hbv_reactive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_hbv_reactive, client_map)

    return {
        'id': 'hbv_positive_pwid',
        'name': 'HBV (+) (PWID)',
        'category': 'HBV (+)',
        'value': len(pwid_hbv_reactive),
        'breakdown': breakdown
    }


def calculate_r_no_47(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 47: PWUD HBV (+) reactive result.

    Formula: COUNT(CCode) from 05HIV join 01Client
             where Results=1, Testing_for=2 (HBV), Risk1=2 (PWUD)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 47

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

    # Filter by Results=1 (reactive) and Testing_for=2 (HBV)
    hbv_reactive = [
        row for row in filtered_hiv
        if row.get('Results') == 1 and row.get('Testing_for') == 2
    ]

    # Join with client data to filter by Risk1=2 (PWUD)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_hbv_reactive = []

    for test in hbv_reactive:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_hbv_reactive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_hbv_reactive, client_map)

    return {
        'id': 'hbv_positive_pwud',
        'name': 'HBV (+) (PWUD)',
        'category': 'HBV (+)',
        'value': len(pwud_hbv_reactive),
        'breakdown': breakdown
    }


def calculate_r_no_48(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 48: SP/PT/FM/other HBV (+) reactive result.

    Formula: COUNT(CCode) from 05HIV join 01Client
             where Results=1, Testing_for=2 (HBV), Risk1>2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 48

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

    # Filter by Results=1 (reactive) and Testing_for=2 (HBV)
    hbv_reactive = [
        row for row in filtered_hiv
        if row.get('Results') == 1 and row.get('Testing_for') == 2
    ]

    # Join with client data to filter by Risk1>2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_hbv_reactive = []

    for test in hbv_reactive:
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

        other_hbv_reactive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_hbv_reactive, client_map)

    return {
        'id': 'hbv_positive_other',
        'name': 'HBV (+) (SP/PT/FM/other)',
        'category': 'HBV (+)',
        'value': len(other_hbv_reactive),
        'breakdown': breakdown
    }


def calculate_r_no_49(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 49: OVP HBV (+) (sum of R.No 47 + 48).

    Formula: sum of R.No 47 (PWUD HBV +) and R.No 48 (SP/PT/FM/other HBV +)

    Note: This is a derived KPI - requires R.No 47 and 48 to be calculated first

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 49

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 47 and R.No 48
    r_no_47 = calculate_r_no_47(snapshot, period, year)
    r_no_48 = calculate_r_no_48(snapshot, period, year)

    # Sum the values
    total_value = r_no_47['value'] + r_no_48['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_47['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_47['breakdown'][category].get(key, 0) +
                r_no_48['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'hbv_positive_ovp',
        'name': 'HBV (+) (OVP)',
        'category': 'HBV (+)',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_47['value'],
            'other': r_no_48['value']
        }
    }


def calculate_r_no_50(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 50: PWID HBV vaccinated.

    Formula: COUNT(CCode) from 02IService join 01Client
             where Third Time Vacc=1 (completed 3-dose HBV vaccination), Risk1=1 (PWID)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 50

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

    # Filter by Third Time Vacc = 1 (completed 3-dose HBV vaccination)
    vaccinated = [
        row for row in filtered_services
        if row.get('Third Time Vacc') == 1
    ]

    # Join with client data to filter by Risk1=1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_vaccinated = []

    for vacc in vaccinated:
        ccode = vacc.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_vaccinated.append(vacc)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_vaccinated, client_map)

    return {
        'id': 'hbv_vaccinated_pwid',
        'name': 'HBV vaccinated (PWID)',
        'category': 'HBV vaccinated',
        'value': len(pwid_vaccinated),
        'breakdown': breakdown
    }
