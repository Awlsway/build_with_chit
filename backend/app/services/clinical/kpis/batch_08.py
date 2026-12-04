"""Batch 08: Clinical KPIs R.No 71-80.

R.No 71: OVP TB treat - Aggregate sum of R.No 69 + 70
R.No 72-74: HIV-TB referrals (Service=5, DateFr within period)
R.No 75: OVP HIV-TB refer - Aggregate sum of R.No 73 + 74
R.No 76-78: HIV-TB treatment (Service=5, TreatmentDate not null)
R.No 79: OVP HIV-TB treat - Aggregate sum of R.No 77 + 78
R.No 80: NS distribute - SUM(NSDist_3cc + NSD 1cc + NSDistlds) from 02IService

Implements calculations following PHASE_05_CLINICAL_SPECIFICATIONS.md.
"""

from datetime import datetime
from typing import Dict, Optional
from ..helpers import filter_by_period, calculate_breakdown, filter_clients_by_cutoff


def calculate_r_no_71(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 71: OVP TB treat - Aggregate.

    Formula: sum of R.No 69 and 70
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 71

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Import from batch_07 (R.No 69-70 are in batch 07)
    from .batch_07 import calculate_r_no_69, calculate_r_no_70

    # Calculate component KPIs
    r69 = calculate_r_no_69(snapshot, period, year, cutoff)
    r70 = calculate_r_no_70(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r69['value'] + r70['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown:
        for key in r69['breakdown'][category]:
            breakdown[category][key] = (
                r69['breakdown'][category][key] +
                r70['breakdown'][category][key]
            )

    return {
        'id': 'tb_treat_ovp',
        'name': 'TB treat (OVP)',
        'category': 'TB treat',
        'value': total_value,
        'breakdown': breakdown
    }


def calculate_r_no_72(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 72: PWID HIV-TB refer.

    Formula: COUNT(CCode) where Service=5 (HIV-TB),
             DateFr within reporting period, Risk1=1 (PWID)
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 72

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by period using DateFr
    filtered_rservice = filter_by_period(rservice_rows, period, year, 'DateFr', cutoff)

    # Filter by Service=5 (HIV-TB)
    hiv_tb_referrals = [
        row for row in filtered_rservice
        if row.get('Service') == 5
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=1
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_hiv_tb_referrals = []

    for referral in hiv_tb_referrals:
        ccode = referral.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_hiv_tb_referrals.append(referral)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_hiv_tb_referrals, client_map)

    return {
        'id': 'hiv_tb_refer_pwid',
        'name': 'HIV-TB refer (PWID)',
        'category': 'HIV-TB refer',
        'value': len(pwid_hiv_tb_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_73(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 73: PWUD HIV-TB refer.

    Formula: COUNT(CCode) where Service=5 (HIV-TB),
             DateFr within reporting period, Risk1=2 (PWUD)
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 73

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by period using DateFr
    filtered_rservice = filter_by_period(rservice_rows, period, year, 'DateFr', cutoff)

    # Filter by Service=5 (HIV-TB)
    hiv_tb_referrals = [
        row for row in filtered_rservice
        if row.get('Service') == 5
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_hiv_tb_referrals = []

    for referral in hiv_tb_referrals:
        ccode = referral.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_hiv_tb_referrals.append(referral)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_hiv_tb_referrals, client_map)

    return {
        'id': 'hiv_tb_refer_pwud',
        'name': 'HIV-TB refer (PWUD)',
        'category': 'HIV-TB refer',
        'value': len(pwud_hiv_tb_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_74(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 74: SP/PT/FM/other HIV-TB refer.

    Formula: COUNT(CCode) where Service=5 (HIV-TB),
             DateFr within reporting period, Risk1>2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 74

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by period using DateFr
    filtered_rservice = filter_by_period(rservice_rows, period, year, 'DateFr', cutoff)

    # Filter by Service=5 (HIV-TB)
    hiv_tb_referrals = [
        row for row in filtered_rservice
        if row.get('Service') == 5
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1>2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_hiv_tb_referrals = []

    for referral in hiv_tb_referrals:
        ccode = referral.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 > 2 (Other)
        risk1 = client.get('Risk1')
        if type(risk1) not in (int, float) or risk1 <= 2:
            continue

        other_hiv_tb_referrals.append(referral)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_hiv_tb_referrals, client_map)

    return {
        'id': 'hiv_tb_refer_other',
        'name': 'HIV-TB refer (SP/PT/FM/other)',
        'category': 'HIV-TB refer',
        'value': len(other_hiv_tb_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_75(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 75: OVP HIV-TB refer - Aggregate.

    Formula: sum of R.No 73 and 74
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 75

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 73 and R.No 74
    r73 = calculate_r_no_73(snapshot, period, year, cutoff)
    r74 = calculate_r_no_74(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r73['value'] + r74['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown:
        for key in r73['breakdown'][category]:
            breakdown[category][key] = (
                r73['breakdown'][category][key] +
                r74['breakdown'][category][key]
            )

    return {
        'id': 'hiv_tb_refer_ovp',
        'name': 'HIV-TB refer (OVP)',
        'category': 'HIV-TB refer',
        'value': total_value,
        'breakdown': breakdown
    }


def calculate_r_no_76(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 76: PWID HIV-TB treat.

    Formula: COUNT(CCode) where Service=5 (HIV-TB),
             TreatmentDate is not null, TreatmentDate within reporting period,
             Risk1=1 (PWID)
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 76

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service=5 (HIV-TB)
    hiv_tb_services = [
        row for row in rservice_rows
        if row.get('Service') == 5
    ]

    # Filter by TreatmentDate not null
    hiv_tb_received = [
        row for row in hiv_tb_services
        if row.get('TreatmentDate') is not None
    ]

    # Filter by period using TreatmentDate
    filtered_hiv_tb = filter_by_period(hiv_tb_received, period, year, 'TreatmentDate', cutoff)

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=1
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_hiv_tb_received = []

    for treatment in filtered_hiv_tb:
        ccode = treatment.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_hiv_tb_received.append(treatment)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_hiv_tb_received, client_map)

    return {
        'id': 'hiv_tb_treat_pwid',
        'name': 'HIV-TB treat (PWID)',
        'category': 'HIV-TB treat',
        'value': len(pwid_hiv_tb_received),
        'breakdown': breakdown
    }


def calculate_r_no_77(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 77: PWUD HIV-TB treat.

    Formula: COUNT(CCode) where Service=5 (HIV-TB),
             TreatmentDate is not null, TreatmentDate within reporting period,
             Risk1=2 (PWUD)
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 77

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service=5 (HIV-TB)
    hiv_tb_services = [
        row for row in rservice_rows
        if row.get('Service') == 5
    ]

    # Filter by TreatmentDate not null
    hiv_tb_received = [
        row for row in hiv_tb_services
        if row.get('TreatmentDate') is not None
    ]

    # Filter by period using TreatmentDate
    filtered_hiv_tb = filter_by_period(hiv_tb_received, period, year, 'TreatmentDate', cutoff)

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1=2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_hiv_tb_received = []

    for treatment in filtered_hiv_tb:
        ccode = treatment.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_hiv_tb_received.append(treatment)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_hiv_tb_received, client_map)

    return {
        'id': 'hiv_tb_treat_pwud',
        'name': 'HIV-TB treat (PWUD)',
        'category': 'HIV-TB treat',
        'value': len(pwud_hiv_tb_received),
        'breakdown': breakdown
    }


def calculate_r_no_78(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 78: SP/PT/FM/other HIV-TB treat.

    Formula: COUNT(CCode) where Service=5 (HIV-TB),
             TreatmentDate is not null, TreatmentDate within reporting period,
             Risk1>2
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 78

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service=5 (HIV-TB)
    hiv_tb_services = [
        row for row in rservice_rows
        if row.get('Service') == 5
    ]

    # Filter by TreatmentDate not null
    hiv_tb_received = [
        row for row in hiv_tb_services
        if row.get('TreatmentDate') is not None
    ]

    # Filter by period using TreatmentDate
    filtered_hiv_tb = filter_by_period(hiv_tb_received, period, year, 'TreatmentDate', cutoff)

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Join with client data to filter by Risk1>2
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_hiv_tb_received = []

    for treatment in filtered_hiv_tb:
        ccode = treatment.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 > 2 (Other)
        risk1 = client.get('Risk1')
        if type(risk1) not in (int, float) or risk1 <= 2:
            continue

        other_hiv_tb_received.append(treatment)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_hiv_tb_received, client_map)

    return {
        'id': 'hiv_tb_treat_other',
        'name': 'HIV-TB treat (SP/PT/FM/other)',
        'category': 'HIV-TB treat',
        'value': len(other_hiv_tb_received),
        'breakdown': breakdown
    }


def calculate_r_no_79(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 79: OVP HIV-TB treat - Aggregate.

    Formula: sum of R.No 77 and 78
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 79

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 77 and R.No 78
    r77 = calculate_r_no_77(snapshot, period, year, cutoff)
    r78 = calculate_r_no_78(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r77['value'] + r78['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown:
        for key in r77['breakdown'][category]:
            breakdown[category][key] = (
                r77['breakdown'][category][key] +
                r78['breakdown'][category][key]
            )

    return {
        'id': 'hiv_tb_treat_ovp',
        'name': 'HIV-TB treat (OVP)',
        'category': 'HIV-TB treat',
        'value': total_value,
        'breakdown': breakdown
    }


def calculate_r_no_80(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 80: NS distribute.

    Formula: SUM(NSDist_3cc + NSD 1cc + NSDistlds) from 02IService
             where ISDate within reporting period
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 80

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value (no breakdown for NS distribution)
    """
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by period
    filtered_service = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Sum the three NS distribution columns
    total_ns = 0
    for row in filtered_service:
        # Handle None values by treating them as 0
        ns_3cc = row.get('NSDist_3cc') or 0
        ns_1cc = row.get('NSD 1cc') or 0
        ns_lds = row.get('NSDistlds') or 0

        # Only sum if they are numeric
        if isinstance(ns_3cc, (int, float)):
            total_ns += ns_3cc
        if isinstance(ns_1cc, (int, float)):
            total_ns += ns_1cc
        if isinstance(ns_lds, (int, float)):
            total_ns += ns_lds

    return {
        'id': 'ns_distribute',
        'name': 'NS distribute',
        'category': 'NS distribute',
        'value': int(total_ns),
        'breakdown': {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {},
        }
    }
