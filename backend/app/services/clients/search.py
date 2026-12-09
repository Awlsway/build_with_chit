"""Client search service.

Searches MIS 01Client table by name, ID, address, or village.
"""
from typing import List, Dict, Any
from ...services.data_sources.snapshot import DataSnapshot


def search_clients(snapshot: DataSnapshot, query: str, limit: int = 50) -> List[Dict[str, Any]]:
    """Search for clients matching query string.

    Searches across:
    - CName (client name)
    - CCode (MIS ID)
    - Address (may contain phone)
    - WardVil (village/ward code as string)

    Args:
        snapshot: Current data snapshot with MIS data
        query: Search query string
        limit: Maximum results to return (default 50)

    Returns:
        List of matching client records with key fields

    Raises:
        ValueError: If MIS data not loaded
    """
    if not snapshot.has_mis():
        raise ValueError('MIS data not loaded')

    # Get 01Client table
    clients = snapshot.mis_data.get('01Client', [])

    if not query or not query.strip():
        # Empty query returns first N clients
        return _format_results(clients[:limit])

    # Normalize query for case-insensitive matching
    query_lower = query.lower().strip()

    # Search across name, ID, address, village
    matches = []
    for client in clients:
        # Search in CName (name)
        name = str(client.get('CName', '')).lower()
        if query_lower in name:
            matches.append(client)
            continue

        # Search in CCode (MIS ID)
        ccode = str(client.get('CCode', '')).lower()
        if query_lower in ccode:
            matches.append(client)
            continue

        # Search in Address (may contain phone)
        address = str(client.get('Address', '')).lower()
        if query_lower in address:
            matches.append(client)
            continue

        # Search in WardVil (village code)
        ward_vil = str(client.get('WardVil', '')).lower()
        if query_lower in ward_vil:
            matches.append(client)
            continue

    # Limit results
    matches = matches[:limit]

    return _format_results(matches)


def _format_results(clients: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Format client records for search results.

    Returns essential fields only for search results list.
    """
    results = []
    for client in clients:
        results.append({
            'ccode': client.get('CCode'),
            'name': client.get('CName'),
            'age': client.get('Age'),
            'gender': _decode_gender(client.get('Genders')),
            'address': client.get('Address'),
            'wardVil': client.get('WardVil'),
            'township': client.get('Township'),
            'registrationDate': _format_date(client.get('RDate')),
            'status': client.get('Status')
        })
    return results


def _decode_gender(gender_code: int) -> str:
    """Decode gender code to string."""
    # Based on MIS convention (verify with actual data)
    gender_map = {
        1: 'Male',
        2: 'Female',
        3: 'Other'
    }
    return gender_map.get(gender_code, 'Unknown')


def _format_date(date_value) -> str:
    """Format datetime to ISO string."""
    if date_value is None:
        return None

    # Handle datetime objects
    if hasattr(date_value, 'isoformat'):
        return date_value.isoformat()

    return str(date_value)
