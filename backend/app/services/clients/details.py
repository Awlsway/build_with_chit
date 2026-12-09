"""Client details service.

Retrieves complete client record with demographics and service history.
"""
from typing import Dict, Any, List, Optional
from ...services.data_sources.snapshot import DataSnapshot


def get_client_details(snapshot: DataSnapshot, ccode: str) -> Optional[Dict[str, Any]]:
    """Get complete client details by MIS ID (CCode).

    Returns client demographics from 01Client plus visit history from 02IService.

    Args:
        snapshot: Current data snapshot with MIS data
        ccode: Client MIS ID (CCode)

    Returns:
        Complete client record with demographics and visits, or None if not found

    Raises:
        ValueError: If MIS data not loaded
    """
    if not snapshot.has_mis():
        raise ValueError('MIS data not loaded')

    # Get 01Client table
    clients = snapshot.mis_data.get('01Client', [])

    # Find client by CCode
    client = None
    for c in clients:
        if str(c.get('CCode', '')).strip() == str(ccode).strip():
            client = c
            break

    if not client:
        return None

    # Get visit history from 02IService
    visits = _get_client_visits(snapshot, ccode)

    # Build complete record
    return {
        'ccode': client.get('CCode'),
        'name': client.get('CName'),
        'demographics': {
            'age': client.get('Age'),
            'gender': _decode_gender(client.get('Genders')),
            'maritalStatus': _decode_marital_status(client.get('Marrital')),
            'race': client.get('Race'),
            'religion': client.get('Religion'),
            'education': client.get('Education'),
            'occupation': client.get('Occupation')
        },
        'location': {
            'address': client.get('Address'),
            'wardVil': client.get('WardVil'),
            'township': client.get('Township'),
            'psite': client.get('PSite')
        },
        'registration': {
            'registrationDate': _format_date(client.get('RDate')),
            'programYear': client.get('PYear'),
            'servicePoint': client.get('SPoint'),
            'status': client.get('Status')
        },
        'riskFactors': {
            'risk1': client.get('Risk1'),
            'risk2': client.get('Risk2')
        },
        'medicalHistory': {
            'previousHtcStatus': client.get('Previous HTC Status'),
            'previousHcvStatus': client.get('Previous HCV Status'),
            'previousHbvStatus': client.get('Previous HBV Status'),
            'artStatus': client.get('ART Status'),
            'mmtStatus': client.get('MMT Status')
        },
        'remark': client.get('Remark'),
        'visits': visits,
        'visitCount': len(visits)
    }


def _get_client_visits(snapshot: DataSnapshot, ccode: str) -> List[Dict[str, Any]]:
    """Get visit history for client from 02IService table.

    Args:
        snapshot: Current data snapshot
        ccode: Client MIS ID

    Returns:
        List of visit records sorted by date (most recent first)
    """
    # Get 02IService table
    services = snapshot.mis_data.get('02IService', [])

    # Filter visits for this client
    client_visits = []
    for service in services:
        if str(service.get('CCode', '')).strip() == str(ccode).strip():
            client_visits.append({
                'serviceDate': _format_date(service.get('SDate')),
                'serviceType': service.get('SType'),
                'servicePoint': service.get('SPoint'),
                'township': service.get('Township'),
                'psite': service.get('PSite'),
                'remark': service.get('Remark')
            })

    # Sort by date (most recent first)
    # Handle None dates by sorting them last
    client_visits.sort(
        key=lambda v: v['serviceDate'] if v['serviceDate'] else '',
        reverse=True
    )

    return client_visits


def _decode_gender(gender_code: int) -> str:
    """Decode gender code to string."""
    gender_map = {
        1: 'Male',
        2: 'Female',
        3: 'Other'
    }
    return gender_map.get(gender_code, 'Unknown')


def _decode_marital_status(status_code: int) -> str:
    """Decode marital status code to string."""
    # Based on common MIS convention
    status_map = {
        1: 'Single',
        2: 'Married',
        3: 'Divorced',
        4: 'Widowed',
        5: 'Separated'
    }
    return status_map.get(status_code, 'Unknown')


def _format_date(date_value) -> Optional[str]:
    """Format datetime to ISO string."""
    if date_value is None:
        return None

    # Handle datetime objects
    if hasattr(date_value, 'isoformat'):
        return date_value.isoformat()

    return str(date_value)
