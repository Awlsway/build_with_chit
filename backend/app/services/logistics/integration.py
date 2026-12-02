"""Integration and orchestration for LMIS logistics calculations.

Provides the complete LMIS pipeline orchestration, combining all batches:
- Batch 1: Transaction replay and SOH
- Batch 2: Consumption and MOS
- Batch 3: Expiry tracking and alerts

This is the main entry point for logistics services that API endpoints
(WP-05F) will call.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

# Import from Batch 1
from .transaction_replay import replay_transactions
from .stock import calculate_soh
from .helpers import build_descriptions_map, build_essentials_map

# Import from Batch 2
from .consumption import calculate_consumption
from .mos import calculate_mos, get_critical_items, get_warning_items

# Import from Batch 3
from .expiry import track_expiry
from .alerts import generate_all_alerts


def get_logistics_report(
    receives: List[Dict[str, Any]],
    issues: List[Dict[str, Any]],
    consumptions: List[Dict[str, Any]],
    descriptions: List[Dict[str, Any]],
    essentials: List[Dict[str, Any]],
    reference_date: Optional[datetime] = None
) -> Dict[str, Any]:
    """Generate complete LMIS logistics report.

    Orchestrates the full calculation pipeline:
    1. Build metadata maps (descriptions, essentials)
    2. Replay transactions to calculate SOH (Batch 1)
    3. Calculate consumption metrics (Batch 2)
    4. Calculate MOS and stock status (Batch 2)
    5. Track expiry for lots (Batch 3)
    6. Generate alerts (Batch 3)
    7. Calculate summary statistics

    This is the main entry point for logistics calculations. API endpoints
    should call this function and use the report formatting functions to
    prepare responses.

    Args:
        receives: Records from 5Receive table
        issues: Records from 6Issue table
        consumptions: Records from 7Consumption table
        descriptions: Records from 2Description table
        essentials: Records from Essential table
        reference_date: Reference date for expiry calculations (defaults to now)

    Returns:
        Complete logistics report with structure:
        {
            'item_balances': {desID: item_data, ...},
            'alerts': [alert_list],
            'summary': {summary_statistics}
        }

    Raises:
        ValueError: If required tables are missing or empty
        TypeError: If input data is malformed

    Example:
        >>> report = get_logistics_report(
        ...     receives=receive_records,
        ...     issues=issue_records,
        ...     consumptions=consumption_records,
        ...     descriptions=description_records,
        ...     essentials=essential_records,
        ...     reference_date=datetime(2026, 1, 15)
        ... )
        >>> report['summary']['totalItems']
        125
        >>> len(report['alerts'])
        15
    """
    # Validate inputs
    if not isinstance(receives, list):
        raise TypeError("receives must be a list")
    if not isinstance(issues, list):
        raise TypeError("issues must be a list")
    if not isinstance(consumptions, list):
        raise TypeError("consumptions must be a list")
    if not isinstance(descriptions, list):
        raise TypeError("descriptions must be a list")
    if not isinstance(essentials, list):
        raise TypeError("essentials must be a list")

    # Set default reference date
    if reference_date is None:
        reference_date = datetime.now()

    # Step 1: Build metadata maps (Batch 1 helpers)
    essentials_map = build_essentials_map(essentials)
    descriptions_map = build_descriptions_map(descriptions, essentials_map)

    # Step 2: Replay transactions to get SOH (Batch 1)
    item_balances = replay_transactions(
        receives=receives,
        issues=issues,
        consumptions=consumptions,
        descriptions_map=descriptions_map
    )

    # Step 3: Calculate consumption metrics (Batch 2)
    item_balances = calculate_consumption(item_balances)

    # Step 4: Calculate MOS and stock status (Batch 2)
    item_balances = calculate_mos(item_balances)

    # Step 5: Track expiry for all lots (Batch 3)
    item_balances = track_expiry(item_balances, reference_date)

    # Step 6: Generate all alerts (Batch 3)
    alerts = generate_all_alerts(item_balances, reference_date)

    # Step 7: Calculate summary statistics
    summary = calculate_summary(item_balances, alerts)

    return {
        'item_balances': item_balances,
        'alerts': alerts,
        'summary': summary,
        'reference_date': reference_date.isoformat() if reference_date else None
    }


def calculate_summary(
    item_balances: Dict[int, Dict[str, Any]],
    alerts: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Calculate summary statistics for logistics report.

    Aggregates key metrics across all items:
    - Item counts by stock status
    - Alert counts by severity and type
    - Stock value totals
    - Essential category counts

    Args:
        item_balances: Result from calculate_mos()
        alerts: Result from generate_all_alerts()

    Returns:
        Summary statistics dictionary:
        {
            'totalItems': int,
            'itemsWithStock': int,
            'itemsOutOfStock': int,
            'criticalItems': int,
            'warningItems': int,
            'optimalItems': int,
            'totalAlerts': int,
            'criticalAlerts': int,
            'highAlerts': int,
            'warningAlerts': int,
            'mediumAlerts': int,
            'lowStockAlerts': int,
            'expiryAlerts': int,
            'totalMainStoreValue': float,
            'totalSubStoreValue': float,
            'totalCombinedValue': float,
            'totalCategories': int,
            'totalLots': int
        }
    """
    # Count items by stock status
    critical_items = get_critical_items(item_balances)
    warning_items = get_warning_items(item_balances)

    items_with_stock = sum(
        1 for item in item_balances.values()
        if item.get('combinedSoh', 0) > 0
    )

    items_out_of_stock = sum(
        1 for item in item_balances.values()
        if item.get('combinedSoh', 0) == 0
    )

    optimal_items = sum(
        1 for item in item_balances.values()
        if item.get('status') == 'optimal'
    )

    # Count alerts by severity
    critical_alerts = sum(
        1 for alert in alerts
        if alert.get('severity') == 'critical'
    )

    high_alerts = sum(
        1 for alert in alerts
        if alert.get('severity') == 'high'
    )

    warning_alerts = sum(
        1 for alert in alerts
        if alert.get('severity') == 'warning'
    )

    medium_alerts = sum(
        1 for alert in alerts
        if alert.get('severity') == 'medium'
    )

    # Count alerts by type
    low_stock_alerts = sum(
        1 for alert in alerts
        if alert.get('type') == 'low_stock'
    )

    expiry_alerts = sum(
        1 for alert in alerts
        if alert.get('type') == 'expiry'
    )

    # Calculate stock value totals
    total_main_store = sum(
        item.get('mainStoreSoh', 0)
        for item in item_balances.values()
    )

    total_sub_store = sum(
        item.get('subStoreSoh', 0)
        for item in item_balances.values()
    )

    total_combined = total_main_store + total_sub_store

    # Count essential categories (excluding "Unknown Category")
    unique_eids = set(
        item.get('eid')
        for item in item_balances.values()
        if item.get('essentialName') != 'Unknown Category'
    )

    # Count total lots
    total_lots = sum(
        len(item.get('lots', []))
        for item in item_balances.values()
    )

    return {
        'totalItems': len(item_balances),
        'itemsWithStock': items_with_stock,
        'itemsOutOfStock': items_out_of_stock,
        'criticalItems': len(critical_items),
        'warningItems': len(warning_items),
        'optimalItems': optimal_items,
        'totalAlerts': len(alerts),
        'criticalAlerts': critical_alerts,
        'highAlerts': high_alerts,
        'warningAlerts': warning_alerts,
        'mediumAlerts': medium_alerts,
        'lowStockAlerts': low_stock_alerts,
        'expiryAlerts': expiry_alerts,
        'totalMainStoreValue': total_main_store,
        'totalSubStoreValue': total_sub_store,
        'totalCombinedValue': total_combined,
        'totalCategories': len(unique_eids),
        'totalLots': total_lots
    }


def get_items_list(
    item_balances: Dict[int, Dict[str, Any]],
    include_negative_lots: bool = False
) -> List[Dict[str, Any]]:
    """Convert item_balances dict to list format for API responses.

    Args:
        item_balances: Result from calculate_mos()
        include_negative_lots: If True, include lots with negative balances

    Returns:
        List of item dictionaries sorted by desID
    """
    items_list = []

    for des_id, item in item_balances.items():
        # Filter lots based on includeNegativeLots option
        filtered_lots = []
        for lot in item.get('lots', []):
            if include_negative_lots or lot.get('quantity', 0) > 0:
                filtered_lots.append(lot)

        # Create item entry
        item_entry = {
            'desID': item['desID'],
            'description': item['description'],
            'eid': item['eid'],
            'essentialName': item['essentialName'],
            'totalReceived': item['totalReceived'],
            'totalIssued': item['totalIssued'],
            'totalConsumed': item['totalConsumed'],
            'mainStoreSoh': item['mainStoreSoh'],
            'subStoreSoh': item['subStoreSoh'],
            'combinedSoh': item['combinedSoh'],
            'averageConsumption': item.get('averageConsumption', 0.0),
            'mos': item.get('mos', 0.0),
            'status': item.get('status', 'optimal'),
            'lots': filtered_lots,
            'lotCount': len(filtered_lots)
        }

        items_list.append(item_entry)

    # Sort by desID for consistent ordering
    return sorted(items_list, key=lambda x: x['desID'])


def get_essentials_list(
    item_balances: Dict[int, Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Aggregate item_balances to essential-level for API responses.

    Args:
        item_balances: Result from calculate_mos()

    Returns:
        List of essential category aggregates sorted by eid
    """
    essential_totals: Dict[int, Dict[str, Any]] = {}

    # Aggregate by EID
    for des_id, item in item_balances.items():
        eid = item.get('eid', 0)
        essential_name = item.get('essentialName', 'Unknown Category')

        # Skip Unknown Category
        if essential_name == 'Unknown Category':
            continue

        if eid not in essential_totals:
            essential_totals[eid] = {
                'eid': eid,
                'essentialName': essential_name,
                'totalReceived': 0.0,
                'totalIssued': 0.0,
                'totalConsumed': 0.0,
                'mainStoreSoh': 0.0,
                'subStoreSoh': 0.0,
                'combinedSoh': 0.0,
                'itemCount': 0
            }

        ess = essential_totals[eid]
        ess['totalReceived'] += item.get('totalReceived', 0.0)
        ess['totalIssued'] += item.get('totalIssued', 0.0)
        ess['totalConsumed'] += item.get('totalConsumed', 0.0)
        ess['mainStoreSoh'] += item.get('mainStoreSoh', 0.0)
        ess['subStoreSoh'] += item.get('subStoreSoh', 0.0)
        ess['combinedSoh'] += item.get('combinedSoh', 0.0)
        ess['itemCount'] += 1

    # Calculate AMC and MOS for each essential (using 6-month period)
    period_months = 6
    for eid, ess in essential_totals.items():
        total_consumed = ess['totalConsumed']

        if total_consumed > 0:
            ess['averageConsumption'] = round((total_consumed / period_months) * 10) / 10
        else:
            ess['averageConsumption'] = 0.0

        # Calculate MOS
        combined_soh = ess['combinedSoh']
        average_consumption = ess['averageConsumption']

        if average_consumption > 0:
            ess['mos'] = round((combined_soh / average_consumption) * 10) / 10
        else:
            ess['mos'] = 0.0

        # Determine status
        if ess['mos'] < 1.0:
            ess['status'] = 'critical'
        elif ess['mos'] < 2.0:
            ess['status'] = 'warning'
        else:
            ess['status'] = 'optimal'

    # Convert to list and sort by eid
    essentials_list = list(essential_totals.values())
    return sorted(essentials_list, key=lambda x: x['eid'])
