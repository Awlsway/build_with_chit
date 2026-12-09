"""Untested clients service - WP-07B.

Identifies clients with zero HIV tests recorded in MIS.
Supports filtering by demographics and risk factors.
"""
from typing import List, Dict, Any, Optional
from ...services.data_sources.snapshot import DataSnapshot


def get_untested_clients(
    snapshot: DataSnapshot,
    age_min: Optional[int] = None,
    age_max: Optional[int] = None,
    gender: Optional[str] = None,
    township: Optional[int] = None,
    risk_level: Optional[str] = None,
    sort_by: str = 'name',
    sort_order: str = 'asc'
) -> List[Dict[str, Any]]:
    """Get clients with zero HIV tests, optionally filtered.

    Queries 01Client and 05HIV tables, returning clients with no test records.

    Args:
        snapshot: Current data snapshot with MIS data
        age_min: Minimum age filter (inclusive)
        age_max: Maximum age filter (inclusive)
        gender: Gender filter ('Male', 'Female', 'Other')
        township: Township code filter
        risk_level: Risk level filter ('high', 'medium', 'low')
        sort_by: Sort field ('name', 'age', 'township', 'risk')
        sort_order: Sort direction ('asc', 'desc')

    Returns:
        List of untested client records with demographics and risk indicators

    Raises:
        ValueError: If MIS data not loaded
    """
    if not snapshot.has_mis():
        raise ValueError('MIS data not loaded')

    # Get tables
    clients = snapshot.mis_data.get('01Client', [])
    hiv_tests = snapshot.mis_data.get('05HIV', [])

    # Build set of clients with HIV tests for fast lookup
    tested_ccodes = set()
    for test in hiv_tests:
        ccode = str(test.get('CCode', '')).strip()
        if ccode:
            tested_ccodes.add(ccode)

    # Find untested clients
    untested = []
    for client in clients:
        ccode = str(client.get('CCode', '')).strip()

        # Skip if has HIV test
        if ccode in tested_ccodes:
            continue

        # Apply filters
        if not _matches_filters(client, age_min, age_max, gender, township):
            continue

        # Calculate risk level
        risk = _calculate_risk_level(client)

        # Apply risk filter
        if risk_level and risk != risk_level:
            continue

        # Format client record
        untested.append(_format_untested_client(client, risk))

    # Sort results
    untested = _sort_results(untested, sort_by, sort_order)

    return untested


def _matches_filters(
    client: Dict[str, Any],
    age_min: Optional[int],
    age_max: Optional[int],
    gender: Optional[str],
    township: Optional[int]
) -> bool:
    """Check if client matches demographic filters."""

    # Age filter
    age = client.get('Age')
    if age is not None:
        if age_min is not None and age < age_min:
            return False
        if age_max is not None and age > age_max:
            return False

    # Gender filter
    if gender:
        client_gender = _decode_gender(client.get('Genders'))
        if client_gender != gender:
            return False

    # Township filter
    if township is not None:
        client_township = client.get('Township')
        if client_township != township:
            return False

    return True


def _calculate_risk_level(client: Dict[str, Any]) -> str:
    """Calculate risk level for untested client.

    Risk assessment based on:
    - Age (younger clients at higher risk for undiagnosed HIV)
    - Risk factors (Risk1, Risk2 codes)
    - Service history indicators

    Returns:
        'high', 'medium', or 'low'
    """
    risk_score = 0

    # Age-based risk (15-49 key demographic for HIV testing)
    age = client.get('Age')
    if age is not None:
        if 15 <= age <= 49:
            risk_score += 2  # High priority testing age
        elif age < 15 or age > 49:
            risk_score += 1  # Still need testing, lower priority

    # Risk factor codes
    risk1 = client.get('Risk1')
    risk2 = client.get('Risk2')

    # Risk1/Risk2: Higher codes typically indicate higher risk behaviors
    # (Exact mapping depends on program guidelines - using conservative approach)
    if risk1 is not None and risk1 > 0:
        risk_score += 2
    if risk2 is not None and risk2 > 0:
        risk_score += 1

    # Previous test status (if recorded in 01Client but no test in 05HIV)
    previous_htc = client.get('Previous HTC Status')
    if previous_htc is not None and previous_htc > 0:
        # Has previous status but no test record - flag for follow-up
        risk_score += 1

    # Determine risk level
    if risk_score >= 4:
        return 'high'
    elif risk_score >= 2:
        return 'medium'
    else:
        return 'low'


def _format_untested_client(client: Dict[str, Any], risk: str) -> Dict[str, Any]:
    """Format untested client record for response."""
    return {
        'ccode': client.get('CCode'),
        'name': client.get('CName'),
        'age': client.get('Age'),
        'gender': _decode_gender(client.get('Genders')),
        'address': client.get('Address'),
        'wardVil': client.get('WardVil'),
        'township': client.get('Township'),
        'registrationDate': _format_date(client.get('RDate')),
        'riskLevel': risk,
        'risk1': client.get('Risk1'),
        'risk2': client.get('Risk2')
    }


def _sort_results(
    results: List[Dict[str, Any]],
    sort_by: str,
    sort_order: str
) -> List[Dict[str, Any]]:
    """Sort results by specified field and order."""

    # Map sort fields to keys
    sort_key_map = {
        'name': 'name',
        'age': 'age',
        'township': 'township',
        'risk': 'riskLevel'
    }

    sort_key = sort_key_map.get(sort_by, 'name')
    reverse = (sort_order == 'desc')

    # Sort with None handling
    results.sort(
        key=lambda x: (x.get(sort_key) is None, x.get(sort_key)),
        reverse=reverse
    )

    return results


def _decode_gender(gender_code: int) -> str:
    """Decode gender code to string.

    Reuses WP-07A pattern from search.py and details.py.
    """
    gender_map = {
        1: 'Male',
        2: 'Female',
        3: 'Other'
    }
    return gender_map.get(gender_code, 'Unknown')


def _format_date(date_value) -> Optional[str]:
    """Format datetime to ISO string.

    Reuses WP-07A pattern from search.py and details.py.
    """
    if date_value is None:
        return None

    # Handle datetime objects
    if hasattr(date_value, 'isoformat'):
        return date_value.isoformat()

    return str(date_value)


def generate_untested_csv(clients: List[Dict[str, Any]]) -> str:
    """Generate CSV export of untested clients.

    Args:
        clients: List of untested client records

    Returns:
        CSV content as string with UTF-8 BOM for Excel compatibility
    """
    import csv
    import io

    output = io.StringIO()

    # UTF-8 BOM for Excel
    output.write('﻿')

    writer = csv.writer(output)

    # Header row
    writer.writerow([
        'MIS ID',
        'Name',
        'Age',
        'Gender',
        'Township',
        'Ward/Village',
        'Address',
        'Registration Date',
        'Risk Level',
        'Risk Factor 1',
        'Risk Factor 2'
    ])

    # Data rows
    for client in clients:
        writer.writerow([
            client.get('ccode', ''),
            client.get('name', ''),
            client.get('age', ''),
            client.get('gender', ''),
            client.get('township', ''),
            client.get('wardVil', ''),
            client.get('address', ''),
            client.get('registrationDate', ''),
            client.get('riskLevel', ''),
            client.get('risk1', ''),
            client.get('risk2', '')
        ])

    return output.getvalue()
