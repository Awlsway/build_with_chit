"""ART Referral, ART Received, and RDT calculations - R.No 21-30.

R.No 21: OVP new (+) - Sum of R.No 19 + 20
R.No 22-24: ART refer (Service=2, DateFr within period)
R.No 25: OVP ART refer - Sum of R.No 23 + 24
R.No 26-28: ART received (Service=2, TreatmentDate not null, within period)
R.No 29: OVP ART received - Sum of R.No 27 + 28
R.No 30: PWID RDT (Testing_for > 10)

Implements calculations following PHASE_05_CLINICAL_SPECIFICATIONS.md.
"""

from datetime import datetime
from typing import Dict, Optional
from ..helpers import (
    filter_by_period,
    filter_by_risk,
    calculate_breakdown,
    filter_clients_by_cutoff
)


def calculate_r_no_21(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 21: OVP new (+) - Aggregate.

    Formula: R.No 19 + R.No 20
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 21

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Import from hiv_plus module
    from .hiv_plus import calculate_r_no_19, calculate_r_no_20

    # Calculate R.No 19 and R.No 20
    r_no_19 = calculate_r_no_19(snapshot, period, year, cutoff)
    r_no_20 = calculate_r_no_20(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r_no_19['value'] + r_no_20['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_19['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_19['breakdown'][category].get(key, 0) +
                r_no_20['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'hiv_positive_ovp_new',
        'name': 'new (+) (OVP)',
        'category': 'new (+)',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_19['value'],
            'other': r_no_20['value']
        }
    }


def calculate_r_no_22(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 22: PWID ART refer.

    Formula: COUNT(CCode) where Service=2 (ART),
             DateFr within reporting period, Risk1=1 (PWID)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 22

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

    # Filter by Service=2 (ART)
    art_referrals = [
        row for row in filtered_rservice
        if row.get('Service') == 2
    ]

    # Join with client data to filter by Risk1=1
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_art_referrals = []

    for referral in art_referrals:
        ccode = referral.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_art_referrals.append(referral)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_art_referrals, client_map)

    return {
        'id': 'art_refer_pwid',
        'name': 'ART refer (PWID)',
        'category': 'ART refer',
        'value': len(pwid_art_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_23(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 23: PWUD ART refer.

    Formula: COUNT(CCode) where Service=2 (ART),
             DateFr within reporting period, Risk1=2 (PWUD)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 23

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

    # Filter by Service=2 (ART)
    art_referrals = [
        row for row in filtered_rservice
        if row.get('Service') == 2
    ]

    # Join with client data to filter by Risk1=2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_art_referrals = []

    for referral in art_referrals:
        ccode = referral.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_art_referrals.append(referral)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_art_referrals, client_map)

    return {
        'id': 'art_refer_pwud',
        'name': 'ART refer (PWUD)',
        'category': 'ART refer',
        'value': len(pwud_art_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_24(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 24: SP/PT/FM/other ART refer.

    Formula: COUNT(CCode) where Service=2 (ART),
             DateFr within reporting period, Risk1>2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 24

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

    # Filter by Service=2 (ART)
    art_referrals = [
        row for row in filtered_rservice
        if row.get('Service') == 2
    ]

    # Join with client data to filter by Risk1>2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_art_referrals = []

    for referral in art_referrals:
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

        other_art_referrals.append(referral)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_art_referrals, client_map)

    return {
        'id': 'art_refer_other',
        'name': 'ART refer (SP/PT/FM/other)',
        'category': 'ART refer',
        'value': len(other_art_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_25(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 25: OVP ART refer - Aggregate.

    Formula: R.No 23 + R.No 24
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 25

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 23 and R.No 24
    r_no_23 = calculate_r_no_23(snapshot, period, year, cutoff)
    r_no_24 = calculate_r_no_24(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r_no_23['value'] + r_no_24['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_23['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_23['breakdown'][category].get(key, 0) +
                r_no_24['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'art_refer_ovp',
        'name': 'ART refer (OVP)',
        'category': 'ART refer',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_23['value'],
            'other': r_no_24['value']
        }
    }


def calculate_r_no_26(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 26: PWID ART received.

    Formula: COUNT(CCode) where Service=2 (ART),
             TreatmentDate is not null, TreatmentDate within reporting period,
             Risk1=1 (PWID)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 26

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service=2 (ART)
    art_services = [
        row for row in rservice_rows
        if row.get('Service') == 2
    ]

    # Filter by TreatmentDate not null
    art_received = [
        row for row in art_services
        if row.get('TreatmentDate') is not None
    ]

    # Filter by period using TreatmentDate
    filtered_art = filter_by_period(art_received, period, year, 'TreatmentDate', cutoff)

    # Join with client data to filter by Risk1=1
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_art_received = []

    for art in filtered_art:
        ccode = art.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_art_received.append(art)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_art_received, client_map)

    return {
        'id': 'art_received_pwid',
        'name': 'ART received (PWID)',
        'category': 'ART received',
        'value': len(pwid_art_received),
        'breakdown': breakdown
    }


def calculate_r_no_27(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 27: PWUD ART received.

    Formula: COUNT(CCode) where Service=2 (ART),
             TreatmentDate is not null, TreatmentDate within reporting period,
             Risk1=2 (PWUD)

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 27

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service=2 (ART)
    art_services = [
        row for row in rservice_rows
        if row.get('Service') == 2
    ]

    # Filter by TreatmentDate not null
    art_received = [
        row for row in art_services
        if row.get('TreatmentDate') is not None
    ]

    # Filter by period using TreatmentDate
    filtered_art = filter_by_period(art_received, period, year, 'TreatmentDate', cutoff)

    # Join with client data to filter by Risk1=2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwud_art_received = []

    for art in filtered_art:
        ccode = art.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 2 (PWUD)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 2:
            continue

        pwud_art_received.append(art)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwud_art_received, client_map)

    return {
        'id': 'art_received_pwud',
        'name': 'ART received (PWUD)',
        'category': 'ART received',
        'value': len(pwud_art_received),
        'breakdown': breakdown
    }


def calculate_r_no_28(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 28: SP/PT/FM/other ART received.

    Formula: COUNT(CCode) where Service=2 (ART),
             TreatmentDate is not null, TreatmentDate within reporting period,
             Risk1>2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 28

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    rservice_rows = snapshot.mis_data.get('03RService', [])

    # Filter by Service=2 (ART)
    art_services = [
        row for row in rservice_rows
        if row.get('Service') == 2
    ]

    # Filter by TreatmentDate not null
    art_received = [
        row for row in art_services
        if row.get('TreatmentDate') is not None
    ]

    # Filter by period using TreatmentDate
    filtered_art = filter_by_period(art_received, period, year, 'TreatmentDate', cutoff)

    # Join with client data to filter by Risk1>2
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    other_art_received = []

    for art in filtered_art:
        ccode = art.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 > 2 (Other)
        risk1 = client.get('Risk1')
        if type(risk1) not in (int, float) or risk1 <= 2:
            continue

        other_art_received.append(art)

    # Calculate breakdown
    breakdown = calculate_breakdown(other_art_received, client_map)

    return {
        'id': 'art_received_other',
        'name': 'ART received (SP/PT/FM/other)',
        'category': 'ART received',
        'value': len(other_art_received),
        'breakdown': breakdown
    }


def calculate_r_no_29(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 29: OVP ART received - Aggregate.

    Formula: R.No 27 + R.No 28
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 29

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    # Calculate R.No 27 and R.No 28
    r_no_27 = calculate_r_no_27(snapshot, period, year, cutoff)
    r_no_28 = calculate_r_no_28(snapshot, period, year, cutoff)

    # Sum the values
    total_value = r_no_27['value'] + r_no_28['value']

    # Merge breakdowns
    breakdown = {
        'gender': {},
        'ageGroup': {},
        'servicePoint': {},
        'riskGroup': {},
    }

    for category in breakdown.keys():
        for key in r_no_27['breakdown'][category].keys():
            breakdown[category][key] = (
                r_no_27['breakdown'][category].get(key, 0) +
                r_no_28['breakdown'][category].get(key, 0)
            )

    return {
        'id': 'art_received_ovp',
        'name': 'ART received (OVP)',
        'category': 'ART received',
        'value': total_value,
        'breakdown': breakdown,
        'components': {
            'pwud': r_no_27['value'],
            'other': r_no_28['value']
        }
    }


def calculate_r_no_30(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 30: PWID RDT (STI/RDT for Syphilis).

    Formula: COUNT(CCode) where Testing_for > 10, Risk1=1 (PWID)

    Note: No period filter applied as per specifications
    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 30

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    hiv_rows = snapshot.mis_data.get('05HIV', [])

    # Filter by Testing_for > 10 (STI/RDT tests)
    rdt_tests = [
        row for row in hiv_rows
        if type(row.get('Testing_for')) in (int, float) and row.get('Testing_for') > 10
    ]

    # Join with client data to filter by Risk1=1
    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    pwid_rdt = []

    for test in rdt_tests:
        ccode = test.get('CCode')
        if not ccode:
            continue

        client = client_map.get(ccode)
        if not client:
            continue

        # Check Risk1 = 1 (PWID)
        if type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue

        pwid_rdt.append(test)

    # Calculate breakdown
    breakdown = calculate_breakdown(pwid_rdt, client_map)

    return {
        'id': 'rdt_pwid',
        'name': 'RDT (PWID)',
        'category': 'RDT',
        'value': len(pwid_rdt),
        'breakdown': breakdown
    }
