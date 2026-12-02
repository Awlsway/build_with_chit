"""Alert generation for LMIS logistics.

Generates low stock and expiry alerts based on MOS thresholds and expiry tracking.
Implements logic from PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 240-262 (MOS)
and lines 416-429 (Expiry).
"""

from typing import Dict, Any, List, Optional, Literal
from datetime import datetime

# Import from previous batches
from .mos import get_critical_items, get_warning_items
from .expiry import (
    get_six_month_window,
    determine_expiry_severity,
    calculate_months_until_expiry,
    format_expiry_message
)


# Type aliases
AlertSeverity = Literal["critical", "high", "warning", "medium"]
AlertType = Literal["low_stock", "expiry"]


def generate_low_stock_alerts(
    item_balances: Dict[int, Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Generate low stock alerts based on MOS thresholds.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 240-262:
    - MOS < 1.0: Critical alert (less than 1 month supply)
    - 1.0 <= MOS < 2.0: Warning alert (reorder needed)

    Uses Batch 2's get_critical_items() and get_warning_items() functions.

    Args:
        item_balances: Result from calculate_mos() with MOS and status fields

    Returns:
        List of low stock alerts with structure:
        {
            'severity': 'critical' | 'warning',
            'type': 'low_stock',
            'message': str,
            'itemInfo': {
                'desID': int,
                'description': str,
                'eid': int,
                'essentialName': str,
                'combinedSoh': float,
                'mos': float
            }
        }
    """
    alerts = []

    # Critical alerts: MOS < 1.0
    critical_items = get_critical_items(item_balances)
    for des_id, item in critical_items.items():
        alert = {
            'severity': 'critical',
            'type': 'low_stock',
            'message': f"Low Stock: {item['description']} - {item['mos']} months remaining",
            'itemInfo': {
                'desID': item['desID'],
                'description': item['description'],
                'eid': item['eid'],
                'essentialName': item['essentialName'],
                'combinedSoh': item['combinedSoh'],
                'mos': item['mos']
            }
        }
        alerts.append(alert)

    # Warning alerts: 1.0 <= MOS < 2.0
    warning_items = get_warning_items(item_balances)
    for des_id, item in warning_items.items():
        alert = {
            'severity': 'warning',
            'type': 'low_stock',
            'message': f"Reorder Warning: {item['description']} - {item['mos']} months remaining",
            'itemInfo': {
                'desID': item['desID'],
                'description': item['description'],
                'eid': item['eid'],
                'essentialName': item['essentialName'],
                'combinedSoh': item['combinedSoh'],
                'mos': item['mos']
            }
        }
        alerts.append(alert)

    return alerts


def generate_expiry_alerts(
    item_balances: Dict[int, Dict[str, Any]],
    reference_date: Optional[datetime] = None
) -> List[Dict[str, Any]]:
    """Generate expiry alerts for lots within six-month window.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 416-429:
    - Trigger: lot.rawExDate exists and is within six-month window
    - Severity:
      - Expired (rawExDate <= reference): "critical"
      - 3 months or less: "high"
      - More than 3 months but within 6: "medium"

    Args:
        item_balances: Result from replay_transactions() with lot details
        reference_date: Reference date (defaults to now)

    Returns:
        List of expiry alerts with structure:
        {
            'severity': 'critical' | 'high' | 'medium',
            'type': 'expiry',
            'message': str,
            'itemInfo': {
                'desID': int,
                'description': str,
                'eid': int,
                'essentialName': str,
                'combinedSoh': float
            },
            'lotInfo': {
                'itemID': int,
                'lotNo': str,
                'exDate': str,
                'lotBalance': float,
                'monthsUntilExpiry': int
            }
        }
    """
    if reference_date is None:
        reference_date = datetime.now()

    # Pre-calculate six-month window once for efficiency
    six_months_limit = get_six_month_window(reference_date)

    alerts = []

    # Process each item
    for des_id, item in item_balances.items():
        # Process each lot
        for lot in item.get('lots', []):
            raw_ex_date = lot.get('rawExDate')

            if not raw_ex_date:
                # No expiry date - skip
                continue

            # Determine severity
            severity = determine_expiry_severity(raw_ex_date, reference_date, six_months_limit)

            if severity is None:
                # Beyond 6 months - no alert
                continue

            # Calculate months remaining
            months_left = calculate_months_until_expiry(raw_ex_date, reference_date)

            # Format message
            message = format_expiry_message(
                item['description'],
                lot['lotNo'],
                lot['exDate'],
                severity,
                months_left
            )

            # Create alert
            alert = {
                'severity': severity,
                'type': 'expiry',
                'message': message,
                'itemInfo': {
                    'desID': item['desID'],
                    'description': item['description'],
                    'eid': item['eid'],
                    'essentialName': item['essentialName'],
                    'combinedSoh': item['combinedSoh']
                },
                'lotInfo': {
                    'itemID': lot['itemID'],
                    'lotNo': lot['lotNo'],
                    'exDate': lot['exDate'],
                    'lotBalance': lot['quantity'],
                    'monthsUntilExpiry': months_left
                }
            }
            alerts.append(alert)

    return alerts


def generate_all_alerts(
    item_balances: Dict[int, Dict[str, Any]],
    reference_date: Optional[datetime] = None
) -> List[Dict[str, Any]]:
    """Generate all alerts: low stock and expiry combined.

    Args:
        item_balances: Result from calculate_mos() with MOS fields and lot details
        reference_date: Reference date for expiry calculations (defaults to now)

    Returns:
        Combined list of all alerts (low stock + expiry)
    """
    low_stock_alerts = generate_low_stock_alerts(item_balances)
    expiry_alerts = generate_expiry_alerts(item_balances, reference_date)

    return low_stock_alerts + expiry_alerts


def filter_alerts_by_severity(
    alerts: List[Dict[str, Any]],
    severity: AlertSeverity
) -> List[Dict[str, Any]]:
    """Filter alerts by severity level.

    Args:
        alerts: List of alerts
        severity: Severity to filter by ("critical", "high", "warning", "medium")

    Returns:
        Filtered list of alerts matching the severity
    """
    return [alert for alert in alerts if alert.get('severity') == severity]


def filter_alerts_by_type(
    alerts: List[Dict[str, Any]],
    alert_type: AlertType
) -> List[Dict[str, Any]]:
    """Filter alerts by type.

    Args:
        alerts: List of alerts
        alert_type: Type to filter by ("low_stock" or "expiry")

    Returns:
        Filtered list of alerts matching the type
    """
    return [alert for alert in alerts if alert.get('type') == alert_type]


def get_critical_alerts(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Get all critical severity alerts.

    Args:
        alerts: List of alerts

    Returns:
        List of critical alerts
    """
    return filter_alerts_by_severity(alerts, "critical")


def get_high_alerts(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Get all high severity alerts.

    Args:
        alerts: List of alerts

    Returns:
        List of high severity alerts
    """
    return filter_alerts_by_severity(alerts, "high")


def get_warning_alerts(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Get all warning severity alerts.

    Args:
        alerts: List of alerts

    Returns:
        List of warning alerts
    """
    return filter_alerts_by_severity(alerts, "warning")


def get_medium_alerts(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Get all medium severity alerts.

    Args:
        alerts: List of alerts

    Returns:
        List of medium alerts
    """
    return filter_alerts_by_severity(alerts, "medium")


def get_low_stock_alerts(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Get all low stock alerts.

    Args:
        alerts: List of alerts

    Returns:
        List of low stock alerts
    """
    return filter_alerts_by_type(alerts, "low_stock")


def get_expiry_alerts(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Get all expiry alerts.

    Args:
        alerts: List of alerts

    Returns:
        List of expiry alerts
    """
    return filter_alerts_by_type(alerts, "expiry")


def sort_alerts_by_severity(alerts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort alerts by severity (critical > high > warning > medium).

    Args:
        alerts: List of alerts

    Returns:
        Sorted list of alerts (most severe first)
    """
    severity_order = {
        'critical': 0,
        'high': 1,
        'warning': 2,
        'medium': 3
    }

    return sorted(
        alerts,
        key=lambda a: severity_order.get(a.get('severity', 'medium'), 3)
    )


def get_alert_summary(alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generate summary statistics for alerts.

    Args:
        alerts: List of alerts

    Returns:
        Dictionary with alert counts by severity and type:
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
            }
        }
    """
    # Count by severity
    critical_count = len(get_critical_alerts(alerts))
    high_count = len(get_high_alerts(alerts))
    warning_count = len(get_warning_alerts(alerts))
    medium_count = len(get_medium_alerts(alerts))

    # Count by type
    low_stock_count = len(get_low_stock_alerts(alerts))
    expiry_count = len(get_expiry_alerts(alerts))

    return {
        'total': len(alerts),
        'bySeverity': {
            'critical': critical_count,
            'high': high_count,
            'warning': warning_count,
            'medium': medium_count
        },
        'byType': {
            'low_stock': low_stock_count,
            'expiry': expiry_count
        }
    }
