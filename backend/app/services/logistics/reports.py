"""Report formatting functions for LMIS logistics data.

Provides data structure preparation and formatting utilities for API responses.
These functions transform the internal calculation results into API-friendly
formats without implementing the actual API endpoints (that's WP-05F).
"""

from typing import List, Dict, Any, Optional


def format_soh_report(
    item_balances: Dict[int, Dict[str, Any]],
    include_negative_lots: bool = False,
    filter_category: Optional[int] = None
) -> Dict[str, Any]:
    """Format Stock on Hand (SOH) data for display/API consumption.

    Prepares item-level and lot-level stock data with optional filtering.

    Args:
        item_balances: Result from replay_transactions() or calculate_mos()
        include_negative_lots: If True, include lots with negative balances
        filter_category: If provided, only include items from this EID

    Returns:
        Formatted SOH report:
        {
            'items': [
                {
                    'desID': int,
                    'description': str,
                    'eid': int,
                    'essentialName': str,
                    'mainStoreSoh': float,
                    'subStoreSoh': float,
                    'combinedSoh': float,
                    'lotCount': int,
                    'lots': [lot_details, ...]
                },
                ...
            ],
            'summary': {
                'totalItems': int,
                'itemsWithStock': int,
                'totalMainStore': float,
                'totalSubStore': float,
                'totalCombined': float
            }
        }
    """
    items_list = []
    total_main = 0.0
    total_sub = 0.0
    items_with_stock = 0

    for des_id, item in item_balances.items():
        # Apply category filter if specified
        if filter_category is not None and item.get('eid') != filter_category:
            continue

        # Filter lots
        filtered_lots = []
        for lot in item.get('lots', []):
            if include_negative_lots or lot.get('quantity', 0) > 0:
                lot_entry = {
                    'itemID': lot['itemID'],
                    'lotNo': lot['lotNo'],
                    'exDate': lot['exDate'],
                    'mainStoreSoh': lot['mainStoreSoh'],
                    'subStoreSoh': lot['subStoreSoh'],
                    'quantity': lot['quantity']
                }
                filtered_lots.append(lot_entry)

        # Create item entry
        item_entry = {
            'desID': item['desID'],
            'description': item['description'],
            'eid': item['eid'],
            'essentialName': item['essentialName'],
            'mainStoreSoh': item['mainStoreSoh'],
            'subStoreSoh': item['subStoreSoh'],
            'combinedSoh': item['combinedSoh'],
            'lotCount': len(filtered_lots),
            'lots': filtered_lots
        }

        items_list.append(item_entry)

        # Update summary totals
        total_main += item['mainStoreSoh']
        total_sub += item['subStoreSoh']
        if item['combinedSoh'] > 0:
            items_with_stock += 1

    summary = {
        'totalItems': len(items_list),
        'itemsWithStock': items_with_stock,
        'totalMainStore': total_main,
        'totalSubStore': total_sub,
        'totalCombined': total_main + total_sub
    }

    return {
        'items': sorted(items_list, key=lambda x: x['desID']),
        'summary': summary
    }


def format_consumption_report(
    item_balances: Dict[int, Dict[str, Any]],
    filter_status: Optional[str] = None
) -> Dict[str, Any]:
    """Format consumption and MOS data for display/API consumption.

    Args:
        item_balances: Result from calculate_mos()
        filter_status: If provided, only include items with this status
                      ("critical", "warning", or "optimal")

    Returns:
        Formatted consumption report:
        {
            'items': [
                {
                    'desID': int,
                    'description': str,
                    'eid': int,
                    'essentialName': str,
                    'combinedSoh': float,
                    'totalConsumed': float,
                    'averageConsumption': float,
                    'mos': float,
                    'status': str
                },
                ...
            ],
            'summary': {
                'totalItems': int,
                'criticalCount': int,
                'warningCount': int,
                'optimalCount': int
            }
        }
    """
    items_list = []
    critical_count = 0
    warning_count = 0
    optimal_count = 0

    for des_id, item in item_balances.items():
        # Apply status filter if specified
        item_status = item.get('status', 'optimal')
        if filter_status is not None and item_status != filter_status:
            continue

        # Count by status
        if item_status == 'critical':
            critical_count += 1
        elif item_status == 'warning':
            warning_count += 1
        elif item_status == 'optimal':
            optimal_count += 1

        # Create item entry
        item_entry = {
            'desID': item['desID'],
            'description': item['description'],
            'eid': item['eid'],
            'essentialName': item['essentialName'],
            'combinedSoh': item['combinedSoh'],
            'totalConsumed': item.get('totalConsumed', 0.0),
            'averageConsumption': item.get('averageConsumption', 0.0),
            'mos': item.get('mos', 0.0),
            'status': item_status
        }

        items_list.append(item_entry)

    summary = {
        'totalItems': len(items_list),
        'criticalCount': critical_count,
        'warningCount': warning_count,
        'optimalCount': optimal_count
    }

    return {
        'items': sorted(items_list, key=lambda x: x['desID']),
        'summary': summary
    }


def format_alert_summary(alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Summarize alerts by severity and type for display.

    Args:
        alerts: Result from generate_all_alerts()

    Returns:
        Alert summary:
        {
            'total': int,
            'bySeverity': {
                'critical': int,
                'high': int,
                'warning': int,
                'medium': int
            },
            'byType': {
                'low_stock': int,
                'expiry': int
            },
            'criticalAlerts': [alert_list],
            'highAlerts': [alert_list],
            'warningAlerts': [alert_list],
            'mediumAlerts': [alert_list]
        }
    """
    # Count by severity
    critical_alerts = [a for a in alerts if a.get('severity') == 'critical']
    high_alerts = [a for a in alerts if a.get('severity') == 'high']
    warning_alerts = [a for a in alerts if a.get('severity') == 'warning']
    medium_alerts = [a for a in alerts if a.get('severity') == 'medium']

    # Count by type
    low_stock_count = sum(1 for a in alerts if a.get('type') == 'low_stock')
    expiry_count = sum(1 for a in alerts if a.get('type') == 'expiry')

    return {
        'total': len(alerts),
        'bySeverity': {
            'critical': len(critical_alerts),
            'high': len(high_alerts),
            'warning': len(warning_alerts),
            'medium': len(medium_alerts)
        },
        'byType': {
            'low_stock': low_stock_count,
            'expiry': expiry_count
        },
        'criticalAlerts': critical_alerts,
        'highAlerts': high_alerts,
        'warningAlerts': warning_alerts,
        'mediumAlerts': medium_alerts
    }


def format_expiry_report(
    item_balances: Dict[int, Dict[str, Any]],
    filter_severity: Optional[str] = None
) -> Dict[str, Any]:
    """Format lot-level expiry data for display/API consumption.

    Args:
        item_balances: Result from track_expiry()
        filter_severity: If provided, only include lots with this severity
                        ("critical", "high", or "medium")

    Returns:
        Formatted expiry report:
        {
            'lots': [
                {
                    'desID': int,
                    'description': str,
                    'itemID': int,
                    'lotNo': str,
                    'exDate': str,
                    'quantity': float,
                    'expirySeverity': str,
                    'monthsUntilExpiry': int
                },
                ...
            ],
            'summary': {
                'totalLots': int,
                'criticalCount': int,
                'highCount': int,
                'mediumCount': int
            }
        }
    """
    lots_list = []
    critical_count = 0
    high_count = 0
    medium_count = 0

    for des_id, item in item_balances.items():
        for lot in item.get('lots', []):
            expiry_severity = lot.get('expirySeverity')

            # Skip lots without expiry tracking
            if expiry_severity is None:
                continue

            # Apply severity filter if specified
            if filter_severity is not None and expiry_severity != filter_severity:
                continue

            # Count by severity
            if expiry_severity == 'critical':
                critical_count += 1
            elif expiry_severity == 'high':
                high_count += 1
            elif expiry_severity == 'medium':
                medium_count += 1

            # Create lot entry
            lot_entry = {
                'desID': item['desID'],
                'description': item['description'],
                'eid': item['eid'],
                'essentialName': item['essentialName'],
                'itemID': lot['itemID'],
                'lotNo': lot['lotNo'],
                'exDate': lot['exDate'],
                'quantity': lot['quantity'],
                'expirySeverity': expiry_severity,
                'monthsUntilExpiry': lot.get('monthsUntilExpiry')
            }

            lots_list.append(lot_entry)

    summary = {
        'totalLots': len(lots_list),
        'criticalCount': critical_count,
        'highCount': high_count,
        'mediumCount': medium_count
    }

    # Sort by expiry date (soonest first)
    # Then by severity (critical > high > medium)
    severity_order = {'critical': 0, 'high': 1, 'medium': 2}
    lots_list.sort(
        key=lambda x: (
            severity_order.get(x['expirySeverity'], 3),
            x['exDate']
        )
    )

    return {
        'lots': lots_list,
        'summary': summary
    }


def format_category_aggregates(
    item_balances: Dict[int, Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Aggregate and format data by essential category.

    Args:
        item_balances: Result from calculate_mos()

    Returns:
        List of category aggregates:
        [
            {
                'eid': int,
                'essentialName': str,
                'itemCount': int,
                'totalReceived': float,
                'totalIssued': float,
                'totalConsumed': float,
                'combinedSoh': float,
                'averageConsumption': float,
                'mos': float,
                'status': str
            },
            ...
        ]
    """
    category_totals: Dict[int, Dict[str, Any]] = {}

    # Aggregate by EID
    for des_id, item in item_balances.items():
        eid = item.get('eid', 0)
        essential_name = item.get('essentialName', 'Unknown Category')

        # Skip Unknown Category
        if essential_name == 'Unknown Category':
            continue

        if eid not in category_totals:
            category_totals[eid] = {
                'eid': eid,
                'essentialName': essential_name,
                'itemCount': 0,
                'totalReceived': 0.0,
                'totalIssued': 0.0,
                'totalConsumed': 0.0,
                'combinedSoh': 0.0
            }

        cat = category_totals[eid]
        cat['itemCount'] += 1
        cat['totalReceived'] += item.get('totalReceived', 0.0)
        cat['totalIssued'] += item.get('totalIssued', 0.0)
        cat['totalConsumed'] += item.get('totalConsumed', 0.0)
        cat['combinedSoh'] += item.get('combinedSoh', 0.0)

    # Calculate AMC and MOS for each category
    period_months = 6
    for eid, cat in category_totals.items():
        total_consumed = cat['totalConsumed']

        # Calculate AMC
        if total_consumed > 0:
            cat['averageConsumption'] = round((total_consumed / period_months) * 10) / 10
        else:
            cat['averageConsumption'] = 0.0

        # Calculate MOS
        combined_soh = cat['combinedSoh']
        average_consumption = cat['averageConsumption']

        if average_consumption > 0:
            cat['mos'] = round((combined_soh / average_consumption) * 10) / 10
        else:
            cat['mos'] = 0.0

        # Determine status
        if cat['mos'] < 1.0:
            cat['status'] = 'critical'
        elif cat['mos'] < 2.0:
            cat['status'] = 'warning'
        else:
            cat['status'] = 'optimal'

    # Convert to list and sort by eid
    categories_list = list(category_totals.values())
    return sorted(categories_list, key=lambda x: x['eid'])
