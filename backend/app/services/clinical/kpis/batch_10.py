"""Clinical KPIs Batch 10 - R.No 91-98.

R.No 91: Active PE (COUNT DISTINCT PECode, Status=1, last month only)
R.No 92: ICG Session (COUNT 04HEService, Service=6)
R.No 93: ICG Member (COUNT DISTINCT ICGCode, Status=1, last month only)
R.No 94: ART+MMT (COUNT DISTINCT clients on both ART and MMT)
R.No 95: HIV-TB Co-infection (COUNT 03RService, Service=5, TreatmentDate not null)
R.No 96: HIV-HBV Co-infection (clients with both HIV+ and HBV+)
R.No 97: HIV-HCV Co-infection (clients with both HIV+ and HCV+)
R.No 98: HIV-HBV-HCV Co-infection (clients with all three)

Implements calculations following PHASE_05_CLINICAL_SPECIFICATIONS.md.
"""

from datetime import datetime
from typing import Dict, Optional, Set
from ..helpers import filter_by_period, calculate_breakdown, filter_clients_by_cutoff


# HIV testing service codes (reused from hiv_plus.py)
HIV_TESTING_FOR_VALUES = [1, 3, 5, 7, 12, 15, 16, 18]


def _filter_last_month(rows, period: str, year: int, date_field: str = 'ISDate'):
    """Filter to last month of reporting period only.

    For snapshots like Active PE/ICG members - not cumulative.

    Args:
        rows: Records to filter
        period: 'annual' (Dec), 'jan-jun' (Jun), 'jul-dec' (Dec)
        year: Reporting year
        date_field: Date field to check

    Returns:
        Records in last month of period
    """
    from ...reach import parse_date, PERIODS

    # Determine last month of period
    if period == 'annual':
        last_month = 12  # December
    elif period == 'jan-jun':
        last_month = 6   # June
    elif period == 'jul-dec':
        last_month = 12  # December
    else:
        raise ValueError(f"Invalid period: {period}")

    filtered = []
    for row in rows:
        date_value = parse_date(row.get(date_field))
        if not date_value:
            continue
        if date_value.year != year:
            continue
        if date_value.month != last_month:
            continue
        filtered.append(row)

    return filtered


def calculate_r_no_91(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 91: Active PE.

    Formula: COUNT(distinct PECode) from [PE] where [Status] = 1
             (last month of reporting period only)

    Note: Snapshot at end of reporting period, not cumulative

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 91

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value (no breakdown - PE records don't link to clients)
    """
    pe_rows = snapshot.mis_data.get('PE', [])

    # Filter to last month of period (snapshot)
    last_month_pe = _filter_last_month(pe_rows, period, year, date_field='PEDate')

    # Filter by Status = 1 (active)
    active_pe = [
        row for row in last_month_pe
        if row.get('Status') == 1
    ]

    # Count distinct PECode
    pe_codes = {row['PECode'] for row in active_pe if row.get('PECode')}

    # No breakdown - PE records don't have client demographics
    empty_breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    return {
        'id': 'active_pe',
        'name': 'Active PE',
        'category': 'PE',
        'value': len(pe_codes),
        'breakdown': empty_breakdown
    }


def calculate_r_no_92(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 92: ICG Session.

    Formula: COUNT(records) from [04HEService] where [Service] = 6

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 92

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    heservice_rows = snapshot.mis_data.get('04HEService', [])

    # Filter by period
    filtered_services = filter_by_period(heservice_rows, period, year, 'HEDate', cutoff)

    # Filter by Service = 6 (ICG meetings)
    icg_sessions = [
        row for row in filtered_services
        if row.get('Service') == 6
    ]

    # Calculate breakdown
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}
    breakdown = calculate_breakdown(icg_sessions, client_map)

    return {
        'id': 'icg_session',
        'name': 'ICG Session',
        'category': 'ICG',
        'value': len(icg_sessions),
        'breakdown': breakdown
    }


def calculate_r_no_93(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 93: ICG Member.

    Formula: COUNT(distinct ICGCode) from [ICG] where [Status] = 1
             (last month of reporting period only)

    Note: Snapshot at end of reporting period, not cumulative

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 93

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value (no breakdown - ICG records don't link to clients)
    """
    icg_rows = snapshot.mis_data.get('ICG', [])

    # Filter to last month of period (snapshot)
    last_month_icg = _filter_last_month(icg_rows, period, year, date_field='ICGDate')

    # Filter by Status = 1 (active)
    active_icg = [
        row for row in last_month_icg
        if row.get('Status') == 1
    ]

    # Count distinct ICGCode
    icg_codes = {row['ICGCode'] for row in active_icg if row.get('ICGCode')}

    # No breakdown - ICG records don't have client demographics
    empty_breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    return {
        'id': 'icg_member',
        'name': 'ICG Member',
        'category': 'ICG',
        'value': len(icg_codes),
        'breakdown': empty_breakdown
    }


def calculate_r_no_94(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 94: ART+MMT.

    Formula: COUNT(distinct [01Client].CCode) where client has both:
             - Service=2 (ART) with TreatmentDate not null
             - Service=1 (MMT) with TreatmentDate not null

    Note: Self-join on 03RService to find clients on both ART and MMT

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 94

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by period
    filtered_services = filter_by_period(rservice_rows, period, year, 'DateFr', cutoff)

    # Find clients on ART (Service=2 with TreatmentDate not null)
    art_clients: Set[str] = set()
    for row in filtered_services:
        if row.get('Service') == 2 and row.get('TreatmentDate') is not None:
            ccode = row.get('CCode')
            if ccode:
                art_clients.add(ccode)

    # Find clients on MMT (Service=1 with TreatmentDate not null)
    mmt_clients: Set[str] = set()
    for row in filtered_services:
        if row.get('Service') == 1 and row.get('TreatmentDate') is not None:
            ccode = row.get('CCode')
            if ccode:
                mmt_clients.add(ccode)

    # Intersection: clients on BOTH ART and MMT
    both_clients = art_clients & mmt_clients

    # Create pseudo-rows for breakdown calculation (one per client)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}
    pseudo_rows = [{'CCode': ccode} for ccode in both_clients]
    breakdown = calculate_breakdown(pseudo_rows, client_map)

    return {
        'id': 'art_mmt',
        'name': 'ART+MMT',
        'category': 'ART+MMT',
        'value': len(both_clients),
        'breakdown': breakdown
    }


def calculate_r_no_95(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 95: HIV-TB Co-infection.

    Formula: COUNT([03RService].CCode) where Service=5 (HIV-TB)
             and TreatmentDate is not null

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 95

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by period
    filtered_services = filter_by_period(rservice_rows, period, year, 'DateFr', cutoff)

    # Filter by Service=5 (HIV-TB) and TreatmentDate not null
    hiv_tb_cases = [
        row for row in filtered_services
        if row.get('Service') == 5 and row.get('TreatmentDate') is not None
    ]

    # Calculate breakdown
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}
    breakdown = calculate_breakdown(hiv_tb_cases, client_map)

    return {
        'id': 'hiv_tb_coinfection',
        'name': 'HIV-TB Co-infection',
        'category': 'Co-infection',
        'value': len(hiv_tb_cases),
        'breakdown': breakdown
    }


def calculate_r_no_96(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 96: HIV-HBV Co-infection.

    Formula: COUNT(distinct [01Client].CCode) where:
             - (Previous HTC Status = 1 OR HIV positive test result) AND
             - (Previous HBV Status = 1 OR HBV positive test result)

    HIV positive test: Testing_for in (1,3,5,7,12,15,16,18) and Results=1
    HBV positive test: Testing_for=2 and Results=1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 96

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    hiv_rows = snapshot.mis_data.get('05HIV', [])

    # Build client map
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Filter HIV tests by period
    filtered_hiv = filter_by_period(hiv_rows, period, year, 'HDate', cutoff)

    # Find clients with HIV positive status
    hiv_positive_clients: Set[str] = set()

    # From baseline status
    for client in clients:
        if client.get('Previous HTC Status') == 1:
            ccode = client.get('CCode')
            if ccode:
                hiv_positive_clients.add(ccode)

    # From test results
    for test in filtered_hiv:
        if (test.get('Testing_for') in HIV_TESTING_FOR_VALUES and
            test.get('Results') == 1):
            ccode = test.get('CCode')
            if ccode:
                hiv_positive_clients.add(ccode)

    # Find clients with HBV positive status
    hbv_positive_clients: Set[str] = set()

    # From baseline status
    for client in clients:
        if client.get('Previous HBV Status') == 1:
            ccode = client.get('CCode')
            if ccode:
                hbv_positive_clients.add(ccode)

    # From test results
    for test in filtered_hiv:
        if test.get('Testing_for') == 2 and test.get('Results') == 1:
            ccode = test.get('CCode')
            if ccode:
                hbv_positive_clients.add(ccode)

    # Intersection: clients with BOTH HIV and HBV
    coinfection_clients = hiv_positive_clients & hbv_positive_clients

    # Create pseudo-rows for breakdown
    pseudo_rows = [{'CCode': ccode} for ccode in coinfection_clients]
    breakdown = calculate_breakdown(pseudo_rows, client_map)

    return {
        'id': 'hiv_hbv_coinfection',
        'name': 'HIV-HBV Co-infection',
        'category': 'Co-infection',
        'value': len(coinfection_clients),
        'breakdown': breakdown
    }


def calculate_r_no_97(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 97: HIV-HCV Co-infection.

    Formula: COUNT(distinct [01Client].CCode) where:
             - (Previous HTC Status = 1 OR HIV positive test result) AND
             - (Previous HCV Status = 1 OR HCV positive test result)

    HIV positive test: Testing_for in (1,3,5,7,12,15,16,18) and Results=1
    HCV positive test: Testing_for=4 and Results=1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 97

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    hiv_rows = snapshot.mis_data.get('05HIV', [])

    # Build client map
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Filter HIV tests by period
    filtered_hiv = filter_by_period(hiv_rows, period, year, 'HDate', cutoff)

    # Find clients with HIV positive status
    hiv_positive_clients: Set[str] = set()

    # From baseline status
    for client in clients:
        if client.get('Previous HTC Status') == 1:
            ccode = client.get('CCode')
            if ccode:
                hiv_positive_clients.add(ccode)

    # From test results
    for test in filtered_hiv:
        if (test.get('Testing_for') in HIV_TESTING_FOR_VALUES and
            test.get('Results') == 1):
            ccode = test.get('CCode')
            if ccode:
                hiv_positive_clients.add(ccode)

    # Find clients with HCV positive status
    hcv_positive_clients: Set[str] = set()

    # From baseline status
    for client in clients:
        if client.get('Previous HCV Status') == 1:
            ccode = client.get('CCode')
            if ccode:
                hcv_positive_clients.add(ccode)

    # From test results
    for test in filtered_hiv:
        if test.get('Testing_for') == 4 and test.get('Results') == 1:
            ccode = test.get('CCode')
            if ccode:
                hcv_positive_clients.add(ccode)

    # Intersection: clients with BOTH HIV and HCV
    coinfection_clients = hiv_positive_clients & hcv_positive_clients

    # Create pseudo-rows for breakdown
    pseudo_rows = [{'CCode': ccode} for ccode in coinfection_clients]
    breakdown = calculate_breakdown(pseudo_rows, client_map)

    return {
        'id': 'hiv_hcv_coinfection',
        'name': 'HIV-HCV Co-infection',
        'category': 'Co-infection',
        'value': len(coinfection_clients),
        'breakdown': breakdown
    }


def calculate_r_no_98(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 98: HIV-HBV-HCV Co-infection.

    Formula: COUNT(distinct [01Client].CCode) where:
             - (Previous HTC Status = 1 OR HIV positive test result) AND
             - (Previous HBV Status = 1 OR HBV positive test result) AND
             - (Previous HCV Status = 1 OR HCV positive test result)

    Triple co-infection requiring all three conditions.

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 98

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    hiv_rows = snapshot.mis_data.get('05HIV', [])

    # Build client map
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Filter HIV tests by period
    filtered_hiv = filter_by_period(hiv_rows, period, year, 'HDate', cutoff)

    # Find clients with HIV positive status
    hiv_positive_clients: Set[str] = set()

    # From baseline status
    for client in clients:
        if client.get('Previous HTC Status') == 1:
            ccode = client.get('CCode')
            if ccode:
                hiv_positive_clients.add(ccode)

    # From test results
    for test in filtered_hiv:
        if (test.get('Testing_for') in HIV_TESTING_FOR_VALUES and
            test.get('Results') == 1):
            ccode = test.get('CCode')
            if ccode:
                hiv_positive_clients.add(ccode)

    # Find clients with HBV positive status
    hbv_positive_clients: Set[str] = set()

    # From baseline status
    for client in clients:
        if client.get('Previous HBV Status') == 1:
            ccode = client.get('CCode')
            if ccode:
                hbv_positive_clients.add(ccode)

    # From test results
    for test in filtered_hiv:
        if test.get('Testing_for') == 2 and test.get('Results') == 1:
            ccode = test.get('CCode')
            if ccode:
                hbv_positive_clients.add(ccode)

    # Find clients with HCV positive status
    hcv_positive_clients: Set[str] = set()

    # From baseline status
    for client in clients:
        if client.get('Previous HCV Status') == 1:
            ccode = client.get('CCode')
            if ccode:
                hcv_positive_clients.add(ccode)

    # From test results
    for test in filtered_hiv:
        if test.get('Testing_for') == 4 and test.get('Results') == 1:
            ccode = test.get('CCode')
            if ccode:
                hcv_positive_clients.add(ccode)

    # Triple intersection: clients with ALL THREE infections
    coinfection_clients = hiv_positive_clients & hbv_positive_clients & hcv_positive_clients

    # Create pseudo-rows for breakdown
    pseudo_rows = [{'CCode': ccode} for ccode in coinfection_clients]
    breakdown = calculate_breakdown(pseudo_rows, client_map)

    return {
        'id': 'hiv_hbv_hcv_coinfection',
        'name': 'HIV-HBV-HCV Co-infection',
        'category': 'Co-infection',
        'value': len(coinfection_clients),
        'breakdown': breakdown
    }
