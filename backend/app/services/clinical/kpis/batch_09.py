"""Batch 09: Clinical KPIs R.No 81-90.

R.No 81: NS return - Sum of needle/syringe returns
R.No 82: Condom - Sum of condoms distributed
R.No 83: MMT - OST/MMT referrals (Service=1)
R.No 84: BPN - OST/BPN referrals (Service=18)
R.No 85: Overdose - Overdose case management (PHC=4)
R.No 86: PSEA Training - Training sessions + participants (Service=12)
R.No 87: PSEA Session - Awareness sessions + participants (Service=18)
R.No 88: YPO Supervision - Supportive supervision (Service=17)
R.No 89: HE Session - HE/IEC/BCC sessions (Service=1)
R.No 90: PE Training - PE training sessions (Service=2)

Implements calculations following PHASE_05_CLINICAL_SPECIFICATIONS.md.
"""

from datetime import datetime
from typing import Dict, Optional
from ..helpers import filter_by_period, calculate_breakdown, filter_clients_by_cutoff


def calculate_r_no_81(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 81: NS return.

    Formula: SUM([NSReturn_3cc] + [NR 1cc] + [NSReturnlds])
             from [02IService] where [ISDate] within reporting period

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 81

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by period using ISDate
    filtered_services = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Sum three needle/syringe return columns
    total_returned = 0
    for row in filtered_services:
        ns_return_3cc = row.get('NSReturn_3cc') or 0
        nr_1cc = row.get('NR 1cc') or 0
        ns_return_lds = row.get('NSReturnlds') or 0

        # Ensure numeric values
        try:
            total_returned += float(ns_return_3cc) + float(nr_1cc) + float(ns_return_lds)
        except (ValueError, TypeError):
            continue

    return {
        'id': 'ns_return',
        'name': 'NS return',
        'category': 'NS return',
        'value': int(total_returned),
        'breakdown': {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {}
        }
    }


def calculate_r_no_82(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 82: Condom.

    Formula: SUM([Condom]) from [02IService] where [ISDate] within reporting period

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 82

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by period using ISDate
    filtered_services = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Sum condom distribution
    total_condoms = 0
    for row in filtered_services:
        condom_count = row.get('Condom') or 0

        # Ensure numeric value
        try:
            total_condoms += float(condom_count)
        except (ValueError, TypeError):
            continue

    return {
        'id': 'condom',
        'name': 'Condom',
        'category': 'Condom',
        'value': int(total_condoms),
        'breakdown': {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {}
        }
    }


def calculate_r_no_83(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 83: MMT.

    Formula: COUNT([03RService].CCode) where [Service] = 1 (MMT)
             and [DateFr] within reporting period

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 83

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

    # Filter by Service=1 (MMT)
    mmt_referrals = [
        row for row in filtered_rservice
        if row.get('Service') == 1
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Build client map for breakdown
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Calculate breakdown
    breakdown = calculate_breakdown(mmt_referrals, client_map)

    return {
        'id': 'mmt',
        'name': 'MMT',
        'category': 'MMT',
        'value': len(mmt_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_84(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 84: BPN.

    Formula: COUNT([03RService].CCode) where [Service] = 18 (BPN)
             and [DateFr] within reporting period

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 84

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

    # Filter by Service=18 (BPN)
    bpn_referrals = [
        row for row in filtered_rservice
        if row.get('Service') == 18
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Build client map for breakdown
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Calculate breakdown
    breakdown = calculate_breakdown(bpn_referrals, client_map)

    return {
        'id': 'bpn',
        'name': 'BPN',
        'category': 'BPN',
        'value': len(bpn_referrals),
        'breakdown': breakdown
    }


def calculate_r_no_85(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 85: Overdose.

    Formula: COUNT([02IService].CCode) where [PHC] = 4 (overdose management)
             and [ISDate] within reporting period

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 85

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec'
        year: Reporting year

    Returns:
        Result dict with value and breakdown
    """
    client_rows = snapshot.mis_data.get('01Client', [])
    service_rows = snapshot.mis_data.get('02IService', [])

    # Filter by period using ISDate
    filtered_services = filter_by_period(service_rows, period, year, 'ISDate', cutoff)

    # Filter by PHC=4 (overdose management)
    overdose_cases = [
        row for row in filtered_services
        if row.get('PHC') == 4
    ]

    # Filter clients by cutoff
    clients = filter_clients_by_cutoff(client_rows, cutoff)

    # Build client map for breakdown
    client_map = {r['CCode']: r for r in clients if r.get('CCode')}

    # Calculate breakdown
    breakdown = calculate_breakdown(overdose_cases, client_map)

    return {
        'id': 'overdose',
        'name': 'Overdose',
        'category': 'Overdose',
        'value': len(overdose_cases),
        'breakdown': breakdown
    }


def calculate_r_no_86(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 86: PSEA Training.

    Formula: COUNT(sessions) + SUM(Male+Female participants)
             from [04HEService] where [Service]=12

    Note: This is a composite metric combining session count and participant count.
    The specification indicates both sessions and participants should be counted.

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 86

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used - status indicator)
        year: Reporting year (not used - status indicator)

    Returns:
        Result dict with value (sessions + participants) and breakdown
    """
    he_service_rows = snapshot.mis_data.get('04HEService', [])

    # Filter by Service=12 (PSEA training)
    psea_training = [
        row for row in he_service_rows
        if row.get('Service') == 12
    ]

    # Count sessions
    session_count = len(psea_training)

    # Sum participants (Male + Female)
    total_participants = 0
    for row in psea_training:
        male = row.get('Male') or 0
        female = row.get('Female') or 0

        try:
            total_participants += int(male) + int(female)
        except (ValueError, TypeError):
            continue

    # Total value is sessions + participants
    total_value = session_count + total_participants

    return {
        'id': 'psea_training',
        'name': 'PSEA Training',
        'category': 'Training',
        'value': total_value,
        'breakdown': {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {}
        },
        'components': {
            'sessions': session_count,
            'participants': total_participants
        }
    }


def calculate_r_no_87(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 87: PSEA Session.

    Formula: COUNT(sessions) + SUM(Male+Female participants)
             from [04HEService] where [Service]=18

    Note: This is a composite metric combining session count and participant count.

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 87

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used - status indicator)
        year: Reporting year (not used - status indicator)

    Returns:
        Result dict with value (sessions + participants) and breakdown
    """
    he_service_rows = snapshot.mis_data.get('04HEService', [])

    # Filter by Service=18 (PSEA awareness session)
    psea_sessions = [
        row for row in he_service_rows
        if row.get('Service') == 18
    ]

    # Count sessions
    session_count = len(psea_sessions)

    # Sum participants (Male + Female)
    total_participants = 0
    for row in psea_sessions:
        male = row.get('Male') or 0
        female = row.get('Female') or 0

        try:
            total_participants += int(male) + int(female)
        except (ValueError, TypeError):
            continue

    # Total value is sessions + participants
    total_value = session_count + total_participants

    return {
        'id': 'psea_session',
        'name': 'PSEA Session',
        'category': 'Session',
        'value': total_value,
        'breakdown': {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {}
        },
        'components': {
            'sessions': session_count,
            'participants': total_participants
        }
    }


def calculate_r_no_88(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 88: YPO Supervision.

    Formula: COUNT(records) from [04HEService] where [Service] = 17

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 88

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used - status indicator)
        year: Reporting year (not used - status indicator)

    Returns:
        Result dict with value and breakdown
    """
    he_service_rows = snapshot.mis_data.get('04HEService', [])

    # Filter by Service=17 (YPO supervision)
    ypo_supervision = [
        row for row in he_service_rows
        if row.get('Service') == 17
    ]

    return {
        'id': 'ypo_supervision',
        'name': 'YPO Supervision',
        'category': 'Supervision',
        'value': len(ypo_supervision),
        'breakdown': {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {}
        }
    }


def calculate_r_no_89(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 89: HE Session.

    Formula: COUNT(records) from [04HEService] where [Service] = 1

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 89

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used - status indicator)
        year: Reporting year (not used - status indicator)

    Returns:
        Result dict with value and breakdown
    """
    he_service_rows = snapshot.mis_data.get('04HEService', [])

    # Filter by Service=1 (HE/IEC/BCC session)
    he_sessions = [
        row for row in he_service_rows
        if row.get('Service') == 1
    ]

    return {
        'id': 'he_session',
        'name': 'HE Session',
        'category': 'Session',
        'value': len(he_sessions),
        'breakdown': {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {}
        }
    }


def calculate_r_no_90(snapshot, period: str = 'annual', year: int = 2026, cutoff: Optional[datetime] = None) -> Dict:
    """R.No 90: PE Training.

    Formula: COUNT(records) from [04HEService] where [Service] = 2

    Source: PHASE_05_CLINICAL_SPECIFICATIONS.md R.No 90

    Args:
        snapshot: DataSnapshot with MIS data
        period: One of 'annual', 'jan-jun', 'jul-dec' (not used - status indicator)
        year: Reporting year (not used - status indicator)

    Returns:
        Result dict with value and breakdown
    """
    he_service_rows = snapshot.mis_data.get('04HEService', [])

    # Filter by Service=2 (PE training)
    pe_training = [
        row for row in he_service_rows
        if row.get('Service') == 2
    ]

    return {
        'id': 'pe_training',
        'name': 'PE Training',
        'category': 'Training',
        'value': len(pe_training),
        'breakdown': {
            'gender': {},
            'ageGroup': {},
            'servicePoint': {},
            'riskGroup': {}
        }
    }
