"""HCV and TB referral/treatment calculations - R.No 61-70.

Implements HCV referrals/treatment and TB referrals/treatment across risk groups
following PHASE_05_CLINICAL_SPECIFICATIONS.md.

R.No 61: OVP HCV(+) - aggregate sum of R.No 59 + 60
R.No 62-63: PWID HCV refer/treat (Service=15, 03RService)
R.No 64-66: TB referrals by risk group (Service=4, DateFr period)
R.No 67: OVP TB refer - aggregate sum of R.No 65 + 66
R.No 68-70: TB treatment by risk group (Service=4, TreatmentDate not null)
"""

from datetime import datetime
from typing import Dict, Optional
from ..helpers import filter_by_period, calculate_breakdown, filter_clients_by_cutoff


def calculate_r_no_61(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 61: OVP HCV(+).

    Formula: sum of R.No 59 and 60

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 61

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown (summed)
    """
    # Import here to avoid circular dependency
    from .hepatitis import calculate_r_no_59, calculate_r_no_60

    r59 = calculate_r_no_59(snapshot, period, year, cutoff)
    r60 = calculate_r_no_60(snapshot, period, year, cutoff)

    # Sum values
    total_value = r59['value'] + r60['value']

    # Merge breakdowns safely
    breakdown = {
        'by_sex': {
            'male': r59['breakdown'].get('by_sex', {}).get('male', 0) + r60['breakdown'].get('by_sex', {}).get('male', 0),
            'female': r59['breakdown'].get('by_sex', {}).get('female', 0) + r60['breakdown'].get('by_sex', {}).get('female', 0),
            'other': r59['breakdown'].get('by_sex', {}).get('other', 0) + r60['breakdown'].get('by_sex', {}).get('other', 0)
        },
        'by_age': {}
    }

    # Merge age breakdown
    r59_age = r59['breakdown'].get('by_age', {})
    r60_age = r60['breakdown'].get('by_age', {})
    all_age_groups = set(r59_age.keys()) | set(r60_age.keys())
    for age_group in all_age_groups:
        breakdown['by_age'][age_group] = (
            r59_age.get(age_group, 0) +
            r60_age.get(age_group, 0)
        )

    return {
        'id': 'hcv_positive_ovp',
        'name': 'HCV(+) (OVP)',
        'category': 'HCV(+)',
        'value': total_value,
        'breakdown': breakdown
    }


def calculate_r_no_62(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 62: PWID HCV refer.

    Formula: COUNT([03RService].CCode) where Service=15 and DateFr within period and Risk1=1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 62

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service = 15 (HCV treatment)
    hcv_referrals = [
        row for row in service_rows
        if row.get('Service') == 15
    ]

    # Filter by period (DateFr field)
    hcv_referrals = filter_by_period(hcv_referrals, period, year, 'DateFr', cutoff)

    # Join with client data and filter by Risk1 = 1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_referrals = []

    for service in hcv_referrals:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_referrals.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_referrals, client_map)

    return {
        'id': 'hcv_refer_pwid',
        'name': 'HCV refer (PWID)',
        'category': 'HCV refer',
        'value': len(pwid_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_63(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 63: PWID HCV treat.

    Formula: COUNT([03RService].CCode) where Service=15 and TreatmentDate not null
             and TreatmentDate within period and Risk1=1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 63

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service = 15 (HCV treatment) and TreatmentDate not null
    hcv_treatments = [
        row for row in service_rows
        if row.get('Service') == 15 and row.get('TreatmentDate') is not None
    ]

    # Filter by period (TreatmentDate field)
    hcv_treatments = filter_by_period(hcv_treatments, period, year, 'TreatmentDate', cutoff)

    # Join with client data and filter by Risk1 = 1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_treatments = []

    for service in hcv_treatments:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_treatments.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_treatments, client_map)

    return {
        'id': 'hcv_treat_pwid',
        'name': 'HCV treat (PWID)',
        'category': 'HCV treat',
        'value': len(pwid_treatments),
        'breakdown': breakdown
    }


def calculate_r_no_64(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 64: PWID TB refer.

    Formula: COUNT([03RService].CCode) where Service=4 and DateFr within period and Risk1=1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 64

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service = 4 (TB)
    tb_referrals = [
        row for row in service_rows
        if row.get('Service') == 4
    ]

    # Filter by period (DateFr field)
    tb_referrals = filter_by_period(tb_referrals, period, year, 'DateFr', cutoff)

    # Join with client data and filter by Risk1 = 1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_referrals = []

    for service in tb_referrals:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_referrals.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_referrals, client_map)

    return {
        'id': 'tb_refer_pwid',
        'name': 'TB refer (PWID)',
        'category': 'TB refer',
        'value': len(pwid_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_65(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 65: PWUD TB refer.

    Formula: COUNT([03RService].CCode) where Service=4 and DateFr within period and Risk1=2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 65

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service = 4 (TB)
    tb_referrals = [
        row for row in service_rows
        if row.get('Service') == 4
    ]

    # Filter by period (DateFr field)
    tb_referrals = filter_by_period(tb_referrals, period, year, 'DateFr', cutoff)

    # Join with client data and filter by Risk1 = 2 (PWUD)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_referrals = []

    for service in tb_referrals:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_referrals.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_referrals, client_map)

    return {
        'id': 'tb_refer_pwud',
        'name': 'TB refer (PWUD)',
        'category': 'TB refer',
        'value': len(pwud_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_66(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 66: SP/PT/FM/other TB refer.

    Formula: COUNT([03RService].CCode) where Service=4 and DateFr within period and Risk1>2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 66

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service = 4 (TB)
    tb_referrals = [
        row for row in service_rows
        if row.get('Service') == 4
    ]

    # Filter by period (DateFr field)
    tb_referrals = filter_by_period(tb_referrals, period, year, 'DateFr', cutoff)

    # Join with client data and filter by Risk1 > 2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_referrals = []

    for service in tb_referrals:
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

        other_referrals.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_referrals, client_map)

    return {
        'id': 'tb_refer_other',
        'name': 'TB refer (SP/PT/FM/other)',
        'category': 'TB refer',
        'value': len(other_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_67(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 67: OVP TB refer.

    Formula: sum of R.No 65 and 66

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 67

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown (summed)
    """
    r65 = calculate_r_no_65(snapshot, period, year, cutoff)
    r66 = calculate_r_no_66(snapshot, period, year, cutoff)

    # Sum values
    total_value = r65['value'] + r66['value']

    # Merge breakdowns safely
    breakdown = {
        'by_sex': {
            'male': r65['breakdown'].get('by_sex', {}).get('male', 0) + r66['breakdown'].get('by_sex', {}).get('male', 0),
            'female': r65['breakdown'].get('by_sex', {}).get('female', 0) + r66['breakdown'].get('by_sex', {}).get('female', 0),
            'other': r65['breakdown'].get('by_sex', {}).get('other', 0) + r66['breakdown'].get('by_sex', {}).get('other', 0)
        },
        'by_age': {}
    }

    # Merge age breakdown
    r65_age = r65['breakdown'].get('by_age', {})
    r66_age = r66['breakdown'].get('by_age', {})
    all_age_groups = set(r65_age.keys()) | set(r66_age.keys())
    for age_group in all_age_groups:
        breakdown['by_age'][age_group] = (
            r65_age.get(age_group, 0) +
            r66_age.get(age_group, 0)
        )

    return {
        'id': 'tb_refer_ovp',
        'name': 'TB refer (OVP)',
        'category': 'TB refer',
        'value': total_value,
        'breakdown': breakdown
    }


def calculate_r_no_68(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 68: PWID TB treat.

    Formula: COUNT([03RService].CCode) where Service=4 and TreatmentDate not null
             and TreatmentDate within period and Risk1=1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 68

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service = 4 (TB) and TreatmentDate not null
    tb_treatments = [
        row for row in service_rows
        if row.get('Service') == 4 and row.get('TreatmentDate') is not None
    ]

    # Filter by period (TreatmentDate field)
    tb_treatments = filter_by_period(tb_treatments, period, year, 'TreatmentDate', cutoff)

    # Join with client data and filter by Risk1 = 1 (PWID)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_treatments = []

    for service in tb_treatments:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_treatments.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_treatments, client_map)

    return {
        'id': 'tb_treat_pwid',
        'name': 'TB treat (PWID)',
        'category': 'TB treat',
        'value': len(pwid_treatments),
        'breakdown': breakdown
    }


def calculate_r_no_69(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 69: PWUD TB treat.

    Formula: COUNT([03RService].CCode) where Service=4 and TreatmentDate not null
             and TreatmentDate within period and Risk1=2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 69

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service = 4 (TB) and TreatmentDate not null
    tb_treatments = [
        row for row in service_rows
        if row.get('Service') == 4 and row.get('TreatmentDate') is not None
    ]

    # Filter by period (TreatmentDate field)
    tb_treatments = filter_by_period(tb_treatments, period, year, 'TreatmentDate', cutoff)

    # Join with client data and filter by Risk1 = 2 (PWUD)
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_treatments = []

    for service in tb_treatments:
        ccode = service.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_treatments.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_treatments, client_map)

    return {
        'id': 'tb_treat_pwud',
        'name': 'TB treat (PWUD)',
        'category': 'TB treat',
        'value': len(pwud_treatments),
        'breakdown': breakdown
    }


def calculate_r_no_70(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 70: SP/PT/FM/other TB treat.

    Formula: COUNT([03RService].CCode) where Service=4 and TreatmentDate not null
             and TreatmentDate within period and Risk1>2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 70

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service = 4 (TB) and TreatmentDate not null
    tb_treatments = [
        row for row in service_rows
        if row.get('Service') == 4 and row.get('TreatmentDate') is not None
    ]

    # Filter by period (TreatmentDate field)
    tb_treatments = filter_by_period(tb_treatments, period, year, 'TreatmentDate', cutoff)

    # Join with client data and filter by Risk1 > 2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_treatments = []

    for service in tb_treatments:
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

        other_treatments.append(service)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_treatments, client_map)

    return {
        'id': 'tb_treat_other',
        'name': 'TB treat (SP/PT/FM/other)',
        'category': 'TB treat',
        'value': len(other_treatments),
        'breakdown': breakdown
    }
