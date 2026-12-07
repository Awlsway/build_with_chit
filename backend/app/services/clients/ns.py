"""NS (Needle/Syringe) program services.

Tracks needle/syringe distribution and return for harm reduction programs.
Data sourced from 02IService table (NSDist_* and NSReturn_* columns).
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from ...services.data_sources.snapshot import DataSnapshot


# NS column names in 02IService table
NS_DIST_COLUMNS = ['NSDist_3cc', 'NSD 1cc', 'NSDist_lds']
NS_RETURN_COLUMNS = ['NSReturn_3cc', 'NR 1cc', 'NSReturn_lds']


def get_ns_summary(snapshot: DataSnapshot) -> Dict[str, Any]:
    """Get aggregate NS program statistics.

    Returns summary including:
    - Total participants (distinct clients with any NS distribution)
    - Total distributions and returns by syringe type
    - Return rates
    - Risk group breakdown (PWID vs PWUD)

    Args:
        snapshot: Current data snapshot with MIS data

    Returns:
        Dictionary with aggregate NS statistics

    Raises:
        ValueError: If MIS data not loaded
    """
    if not snapshot.has_mis():
        raise ValueError('MIS data not loaded')

    # Get MIS tables
    clients = snapshot.mis_data.get('01Client', [])
    services = snapshot.mis_data.get('02IService', [])

    # Build client risk lookup
    client_risk_map = {
        str(c.get('CCode', '')).strip(): c.get('Risk1')
        for c in clients
    }

    # Collect NS service records
    ns_services = []
    participants = set()  # Distinct clients with NS services

    for service in services:
        # Check if this service has any NS distribution
        has_ns = False
        ns_totals = {
            'dist_3cc': _safe_int(service.get('NSDist_3cc')),
            'dist_1cc': _safe_int(service.get('NSD 1cc')),
            'dist_lds': _safe_int(service.get('NSDist_lds')),
            'return_3cc': _safe_int(service.get('NSReturn_3cc')),
            'return_1cc': _safe_int(service.get('NR 1cc')),
            'return_lds': _safe_int(service.get('NSReturn_lds'))
        }

        # Check if any distribution occurred
        if any(ns_totals[k] > 0 for k in ['dist_3cc', 'dist_1cc', 'dist_lds']):
            has_ns = True
            ccode = str(service.get('CCode', '')).strip()
            participants.add(ccode)

            ns_services.append({
                'ccode': ccode,
                'date': service.get('ISDate'),
                'risk': client_risk_map.get(ccode),
                **ns_totals
            })

    # Aggregate statistics
    total_dist_3cc = sum(s['dist_3cc'] for s in ns_services)
    total_dist_1cc = sum(s['dist_1cc'] for s in ns_services)
    total_dist_lds = sum(s['dist_lds'] for s in ns_services)
    total_return_3cc = sum(s['return_3cc'] for s in ns_services)
    total_return_1cc = sum(s['return_1cc'] for s in ns_services)
    total_return_lds = sum(s['return_lds'] for s in ns_services)

    total_distributed = total_dist_3cc + total_dist_1cc + total_dist_lds
    total_returned = total_return_3cc + total_return_1cc + total_return_lds

    # Calculate return rate
    return_rate = (total_returned / total_distributed * 100) if total_distributed > 0 else 0

    # Risk group breakdown
    pwid_participants = len([p for p in participants if client_risk_map.get(p) == 1])
    pwud_participants = len([p for p in participants if client_risk_map.get(p) == 2])
    other_participants = len(participants) - pwid_participants - pwud_participants

    return {
        'totalParticipants': len(participants),
        'totalDistributions': total_distributed,
        'totalReturns': total_returned,
        'returnRate': round(return_rate, 1),
        'distributionsByType': {
            'syringes3cc': total_dist_3cc,
            'syringes1cc': total_dist_1cc,
            'syringesLds': total_dist_lds
        },
        'returnsByType': {
            'syringes3cc': total_return_3cc,
            'syringes1cc': total_return_1cc,
            'syringesLds': total_return_lds
        },
        'riskGroups': {
            'pwid': pwid_participants,  # People Who Inject Drugs (Risk1=1)
            'pwud': pwud_participants,  # People Who Use Drugs (Risk1=2)
            'other': other_participants
        },
        'serviceCount': len(ns_services)
    }


def get_client_ns_details(snapshot: DataSnapshot, ccode: str) -> Optional[Dict[str, Any]]:
    """Get individual client NS distribution history and risk assessment.

    Returns client NS details including:
    - Distribution history (all service dates with quantities by type)
    - Return history
    - Lifetime totals
    - Risk assessment (frequency, quantity, consistency)

    Args:
        snapshot: Current data snapshot with MIS data
        ccode: Client MIS ID (CCode)

    Returns:
        Dictionary with client NS details, or None if client not found or no NS services

    Raises:
        ValueError: If MIS data not loaded
    """
    if not snapshot.has_mis():
        raise ValueError('MIS data not loaded')

    # Get MIS tables
    clients = snapshot.mis_data.get('01Client', [])
    services = snapshot.mis_data.get('02IService', [])

    # Find client
    client = None
    for c in clients:
        if str(c.get('CCode', '')).strip() == str(ccode).strip():
            client = c
            break

    if not client:
        return None

    # Collect NS service records for this client
    ns_services = []
    for service in services:
        if str(service.get('CCode', '')).strip() != str(ccode).strip():
            continue

        # Check if this service has any NS distribution
        dist_3cc = _safe_int(service.get('NSDist_3cc'))
        dist_1cc = _safe_int(service.get('NSD 1cc'))
        dist_lds = _safe_int(service.get('NSDist_lds'))
        return_3cc = _safe_int(service.get('NSReturn_3cc'))
        return_1cc = _safe_int(service.get('NR 1cc'))
        return_lds = _safe_int(service.get('NSReturn_lds'))

        # Include service if any NS activity (distribution or return)
        if any([dist_3cc, dist_1cc, dist_lds, return_3cc, return_1cc, return_lds]):
            ns_services.append({
                'serviceDate': _format_date(service.get('ISDate')),
                'distributions': {
                    'syringes3cc': dist_3cc,
                    'syringes1cc': dist_1cc,
                    'syringesLds': dist_lds,
                    'total': dist_3cc + dist_1cc + dist_lds
                },
                'returns': {
                    'syringes3cc': return_3cc,
                    'syringes1cc': return_1cc,
                    'syringesLds': return_lds,
                    'total': return_3cc + return_1cc + return_lds
                }
            })

    # Return None if no NS services
    if not ns_services:
        return None

    # Sort by date (most recent first)
    ns_services.sort(
        key=lambda s: s['serviceDate'] if s['serviceDate'] else '',
        reverse=True
    )

    # Calculate lifetime totals
    total_distributed = sum(s['distributions']['total'] for s in ns_services)
    total_returned = sum(s['returns']['total'] for s in ns_services)
    return_rate = (total_returned / total_distributed * 100) if total_distributed > 0 else 0

    # Risk assessment
    risk_assessment = _calculate_risk_assessment(ns_services, client)

    return {
        'ccode': client.get('CCode'),
        'name': client.get('CName'),
        'riskGroup': _decode_risk_group(client.get('Risk1')),
        'lifetimeTotals': {
            'totalDistributed': total_distributed,
            'totalReturned': total_returned,
            'returnRate': round(return_rate, 1),
            'serviceVisits': len(ns_services)
        },
        'riskAssessment': risk_assessment,
        'distributionHistory': ns_services
    }


def _calculate_risk_assessment(ns_services: List[Dict[str, Any]], client: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate risk assessment based on distribution patterns.

    Risk factors:
    - Frequency: How often they receive services (visits per month)
    - Quantity: Average syringes per visit
    - Return rate: Percentage of syringes returned (safe disposal indicator)
    - Consistency: Regularity of visits (standard deviation of gaps)

    Args:
        ns_services: List of NS service records (sorted by date, newest first)
        client: Client record

    Returns:
        Dictionary with risk metrics and overall risk level
    """
    if not ns_services:
        return {
            'riskLevel': 'Unknown',
            'frequency': 0,
            'averageQuantity': 0,
            'returnRate': 0,
            'consistencyScore': 0,
            'notes': []
        }

    # Parse dates for temporal analysis
    dates = []
    for service in ns_services:
        date_str = service.get('serviceDate')
        if date_str:
            try:
                dates.append(datetime.fromisoformat(date_str.replace('Z', '+00:00')))
            except:
                pass

    # Calculate frequency (visits per month)
    frequency = 0
    if len(dates) >= 2:
        date_span_days = (max(dates) - min(dates)).days
        if date_span_days > 0:
            frequency = len(dates) / (date_span_days / 30.0)
    elif len(dates) == 1:
        frequency = 1  # Single visit, treat as 1 per month

    # Calculate average quantity per visit
    total_distributed = sum(s['distributions']['total'] for s in ns_services)
    average_quantity = total_distributed / len(ns_services) if ns_services else 0

    # Calculate return rate
    total_returned = sum(s['returns']['total'] for s in ns_services)
    return_rate = (total_returned / total_distributed * 100) if total_distributed > 0 else 0

    # Calculate consistency score (based on gaps between visits)
    consistency_score = 0
    if len(dates) >= 3:
        gaps = [(dates[i] - dates[i+1]).days for i in range(len(dates)-1)]
        if gaps:
            avg_gap = sum(gaps) / len(gaps)
            # Standard deviation of gaps
            variance = sum((g - avg_gap) ** 2 for g in gaps) / len(gaps)
            std_dev = variance ** 0.5
            # Consistency score: lower std_dev = more consistent
            # Normalize to 0-100 scale (100 = perfectly consistent)
            consistency_score = max(0, 100 - (std_dev / avg_gap * 100)) if avg_gap > 0 else 0

    # Determine overall risk level
    risk_notes = []
    risk_score = 0

    # High frequency increases risk
    if frequency > 2:
        risk_score += 2
        risk_notes.append('High service frequency')
    elif frequency > 1:
        risk_score += 1

    # High quantity increases risk
    if average_quantity > 50:
        risk_score += 2
        risk_notes.append('High average quantity per visit')
    elif average_quantity > 20:
        risk_score += 1

    # Low return rate increases risk (not safely disposing)
    if return_rate < 50:
        risk_score += 2
        risk_notes.append('Low return rate - safe disposal concern')
    elif return_rate < 70:
        risk_score += 1

    # Low consistency could indicate unstable situation
    if consistency_score < 50 and len(dates) >= 3:
        risk_score += 1
        risk_notes.append('Irregular visit pattern')

    # Determine risk level
    if risk_score >= 5:
        risk_level = 'High'
    elif risk_score >= 3:
        risk_level = 'Medium'
    else:
        risk_level = 'Low'

    return {
        'riskLevel': risk_level,
        'frequency': round(frequency, 1),
        'averageQuantity': round(average_quantity, 1),
        'returnRate': round(return_rate, 1),
        'consistencyScore': round(consistency_score, 1),
        'notes': risk_notes
    }


def _decode_risk_group(risk_code: Optional[int]) -> str:
    """Decode risk group code to string."""
    risk_map = {
        1: 'PWID',  # People Who Inject Drugs
        2: 'PWUD',  # People Who Use Drugs
        3: 'SP/PT/FM',  # Sexual Partners/Spouses/Family Members
        4: 'OVP'  # Other Vulnerable Populations
    }
    return risk_map.get(risk_code, 'Unknown')


def _safe_int(value) -> int:
    """Safely convert value to integer, returning 0 for None or invalid values."""
    if value is None:
        return 0
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0


def _format_date(date_value) -> Optional[str]:
    """Format datetime to ISO string."""
    if date_value is None:
        return None

    # Handle datetime objects
    if hasattr(date_value, 'isoformat'):
        return date_value.isoformat()

    return str(date_value)
