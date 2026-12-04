"""RDT and STI Treatment calculations - R.No 31-40.

R.No 31-33: RDT (Syphilis testing)
R.No 34-37: RDT (+) (Reactive Syphilis results)
R.No 38-40: STI (Syphilis treatment)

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


def calculate_r_no_31(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 31: PWUD RDT (Syphilis testing).

    Formula: COUNT(CCode) where Testing_for > 10, Risk1 = 2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 31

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

    # Filter by Testing_for > 10 (Syphilis testing)
    syphilis_tests = [
        row for row in filtered_hiv
        if isinstance(row.get('Testing_for'), (int, float)) and row.get('Testing_for') > 10
    ]

    # Join with client data to filter by Risk1=2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_rdt = []

    for test in syphilis_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_rdt.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_rdt, client_map)

    return {
        'id': 'rdt_pwud',
        'name': 'RDT (PWUD)',
        'category': 'RDT',
        'value': len(pwud_rdt),
        'breakdown': breakdown
    }


def calculate_r_no_32(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 32: SP/PT/FM/other RDT (Syphilis testing).

    Formula: COUNT(CCode) where Testing_for > 10, Risk1 > 2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 32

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

    # Filter by Testing_for > 10
    syphilis_tests = [
        row for row in filtered_hiv
        if isinstance(row.get('Testing_for'), (int, float)) and row.get('Testing_for') > 10
    ]

    # Join with client data to filter by Risk1>2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_rdt = []

    for test in syphilis_tests:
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

        other_rdt.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_rdt, client_map)

    return {
        'id': 'rdt_other',
        'name': 'RDT (SP/PT/FM/other)',
        'category': 'RDT',
        'value': len(other_rdt),
        'breakdown': breakdown
    }


def calculate_r_no_33(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 33: OVP RDT (sum of R.No 31 + 32).

    Formula: sum of R.No 31 and 32
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 33

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate component KPIs
    r31 = calculate_r_no_31(snapshot, period, year)
    r32 = calculate_r_no_32(snapshot, period, year)

    # Sum the values
    total_value = r31['value'] + r32['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown:
        for key in r31['breakdown'][category]:
            breakdown[category][key] = (
                r31['breakdown'][category][key] +
                r32['breakdown'][category][key]
            )

    return {
        'id': 'rdt_ovp',
        'name': 'RDT (OVP)',
        'category': 'RDT',
        'value': total_value,
        'breakdown': breakdown
    }


def calculate_r_no_34(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 34: PWID RDT (+) (Reactive Syphilis result).

    Formula: COUNT(CCode) where Results=1, Testing_for=11, Risk1=1
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 34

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

    # Filter by Results=1 (Reactive) and Testing_for=11 (Syphilis)
    reactive_syphilis = [
        row for row in filtered_hiv
        if row.get('Results') == 1 and row.get('Testing_for') == 11
    ]

    # Join with client data to filter by Risk1=1
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_reactive = []

    for test in reactive_syphilis:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_reactive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_reactive, client_map)

    return {
        'id': 'rdt_positive_pwid',
        'name': 'RDT (+) (PWID)',
        'category': 'RDT (+)',
        'value': len(pwid_reactive),
        'breakdown': breakdown
    }


def calculate_r_no_35(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 35: PWUD RDT (+) (Reactive Syphilis result).

    Formula: COUNT(CCode) where Results=1, Testing_for=11, Risk1=2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 35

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

    # Filter by Results=1 and Testing_for=11
    reactive_syphilis = [
        row for row in filtered_hiv
        if row.get('Results') == 1 and row.get('Testing_for') == 11
    ]

    # Join with client data to filter by Risk1=2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_reactive = []

    for test in reactive_syphilis:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_reactive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_reactive, client_map)

    return {
        'id': 'rdt_positive_pwud',
        'name': 'RDT (+) (PWUD)',
        'category': 'RDT (+)',
        'value': len(pwud_reactive),
        'breakdown': breakdown
    }


def calculate_r_no_36(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 36: SP/PT/FM/other RDT (+) (Reactive Syphilis result).

    Formula: COUNT(CCode) where Results=1, Testing_for=11, Risk1>2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 36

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

    # Filter by Results=1 and Testing_for=11
    reactive_syphilis = [
        row for row in filtered_hiv
        if row.get('Results') == 1 and row.get('Testing_for') == 11
    ]

    # Join with client data to filter by Risk1>2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_reactive = []

    for test in reactive_syphilis:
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

        other_reactive.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_reactive, client_map)

    return {
        'id': 'rdt_positive_other',
        'name': 'RDT (+) (SP/PT/FM/other)',
        'category': 'RDT (+)',
        'value': len(other_reactive),
        'breakdown': breakdown
    }


def calculate_r_no_37(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 37: OVP RDT (+) (sum of R.No 35 + 36).

    Formula: sum of R.No 35 and 36
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 37

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate component KPIs
    r35 = calculate_r_no_35(snapshot, period, year)
    r36 = calculate_r_no_36(snapshot, period, year)

    # Sum the values
    total_value = r35['value'] + r36['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown:
        for key in r35['breakdown'][category]:
            breakdown[category][key] = (
                r35['breakdown'][category][key] +
                r36['breakdown'][category][key]
            )

    return {
        'id': 'rdt_positive_ovp',
        'name': 'RDT (+) (OVP)',
        'category': 'RDT (+)',
        'value': total_value,
        'breakdown': breakdown
    }


def calculate_r_no_38(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 38: PWID STI (Syphilis treatment).

    Formula: COUNT(CCode) where Syphilis_Tx=1, Risk1=1
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 38

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by period
    filtered_service = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Filter by Syphilis_Tx=1 (STI treatment)
    sti_treatment = [
        row for row in filtered_service
        if row.get('Syphilis_Tx') == 1
    ]

    # Join with client data to filter by Risk1=1
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_sti = []

    for service in sti_treatment:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_sti.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_sti, client_map)

    return {
        'id': 'sti_pwid',
        'name': 'STI (PWID)',
        'category': 'STI',
        'value': len(pwid_sti),
        'breakdown': breakdown
    }


def calculate_r_no_39(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 39: PWUD STI (Syphilis treatment).

    Formula: COUNT(CCode) where Syphilis_Tx=1, Risk1=2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 39

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by period
    filtered_service = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Filter by Syphilis_Tx=1
    sti_treatment = [
        row for row in filtered_service
        if row.get('Syphilis_Tx') == 1
    ]

    # Join with client data to filter by Risk1=2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_sti = []

    for service in sti_treatment:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_sti.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_sti, client_map)

    return {
        'id': 'sti_pwud',
        'name': 'STI (PWUD)',
        'category': 'STI',
        'value': len(pwud_sti),
        'breakdown': breakdown
    }


def calculate_r_no_40(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 40: SP/PT/FM/other STI (Syphilis treatment).

    Formula: COUNT(CCode) where Syphilis_Tx=1, Risk1>2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 40

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by period
    filtered_service = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Filter by Syphilis_Tx=1
    sti_treatment = [
        row for row in filtered_service
        if row.get('Syphilis_Tx') == 1
    ]

    # Join with client data to filter by Risk1>2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_sti = []

    for service in sti_treatment:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 > 2 (Other)
        risk1 = client.get('Risk1')
        if type(risk1) not in (int, float) or risk1 <= 2:
            continue

        other_sti.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_sti, client_map)

    return {
        'id': 'sti_other',
        'name': 'STI (SP/PT/FM/other)',
        'category': 'STI',
        'value': len(other_sti),
        'breakdown': breakdown
    }
