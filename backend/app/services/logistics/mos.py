"""Months of Stock (MOS) calculations for LMIS.

Calculates MOS and stock status at item and essential category levels.
Implements logic from PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 196-262.
"""

from typing import Dict, Any, Literal


# Type alias for stock status
StockStatus = Literal["critical", "warning", "optimal"]


def calculate_mos(
    item_balances: Dict[int, Dict[str, Any]]
) -> Dict[int, Dict[str, Any]]:
    """Calculate Months of Stock (MOS) and stock status for all items.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md:
    - Formula: mos = round((combinedSoh / averageConsumption) * 10) / 10
    - Zero handling: Returns 0.0 if averageConsumption = 0 (prevents division by zero)
    - Rounding: One decimal place (multiply by 10, round, divide by 10)

    Stock status thresholds:
    - MOS < 1.0: "critical" (less than 1 month supply)
    - MOS >= 1.0 AND MOS < 2.0: "warning" (reorder needed)
    - MOS >= 2.0: "optimal" (adequate supply)

    Args:
        item_balances: Result from calculate_consumption() with averageConsumption field

    Returns:
        Modified item_balances with 'mos' and 'status' fields added to each item.
        Also calculates essential-level MOS and status.

    Example:
        >>> item_balances = {
        ...     123: {'combinedSoh': 100.0, 'averageConsumption': 20.0, ...},
        ...     124: {'combinedSoh': 25.0, 'averageConsumption': 20.0, ...}
        ... }
        >>> result = calculate_mos(item_balances)
        >>> result[123]['mos']
        5.0
        >>> result[123]['status']
        'optimal'
        >>> result[124]['mos']
        1.3
        >>> result[124]['status']
        'warning'
    """
    # Step 1: Calculate item-level MOS
    for des_id, item in item_balances.items():
        combined_soh = item.get('combinedSoh', 0.0)
        average_consumption = item.get('averageConsumption', 0.0)

        # Apply formula with zero average handling
        if average_consumption > 0:
            # Formula: round((combinedSoh / averageConsumption) * 10) / 10
            mos = round((combined_soh / average_consumption) * 10) / 10
        else:
            # Zero consumption case - prevents division by zero
            mos = 0.0

        # Determine stock status based on thresholds
        status = determine_stock_status(mos)

        # Add to item
        item['mos'] = mos
        item['status'] = status

    return item_balances


def determine_stock_status(mos: float) -> StockStatus:
    """Determine stock status based on MOS value.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 240-262:
    - MOS < 1.0: "critical" (immediate action required)
    - MOS >= 1.0 AND MOS < 2.0: "warning" (procurement should be initiated)
    - MOS >= 2.0: "optimal" (no immediate action needed)

    Args:
        mos: Months of Stock value

    Returns:
        Stock status: "critical", "warning", or "optimal"

    Example:
        >>> determine_stock_status(0.8)
        'critical'
        >>> determine_stock_status(1.5)
        'warning'
        >>> determine_stock_status(3.0)
        'optimal'
    """
    if mos < 1.0:
        return "critical"
    elif mos < 2.0:
        return "warning"
    else:
        return "optimal"


def get_essential_mos(
    item_balances: Dict[int, Dict[str, Any]]
) -> Dict[int, Dict[str, Any]]:
    """Get essential-level MOS aggregates.

    Aggregates SOH and consumption by essential category (EID),
    then calculates MOS and status at the essential level.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md:
    - Essential MOS uses aggregated combinedSoh and averageConsumption
    - Same formula and thresholds as item-level

    Args:
        item_balances: Result from calculate_mos()

    Returns:
        Dictionary mapping EID to essential MOS data:
        {
            eid: {
                'eid': int,
                'essentialName': str,
                'combinedSoh': float,
                'averageConsumption': float,
                'mos': float,
                'status': str,
                'itemCount': int
            }
        }
    """
    essential_totals: Dict[int, Dict[str, Any]] = {}

    # Step 1: Aggregate by EID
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
                'combinedSoh': 0.0,
                'totalConsumed': 0.0,
                'itemCount': 0
            }

        essential_totals[eid]['combinedSoh'] += item.get('combinedSoh', 0.0)
        essential_totals[eid]['totalConsumed'] += item.get('totalConsumed', 0.0)
        essential_totals[eid]['itemCount'] += 1

    # Step 2: Calculate AMC for each essential (6-month period)
    period_months = 6
    for eid, ess in essential_totals.items():
        total_consumed = ess['totalConsumed']

        if total_consumed > 0:
            ess['averageConsumption'] = round((total_consumed / period_months) * 10) / 10
        else:
            ess['averageConsumption'] = 0.0

    # Step 3: Calculate MOS for each essential
    for eid, ess in essential_totals.items():
        combined_soh = ess['combinedSoh']
        average_consumption = ess['averageConsumption']

        if average_consumption > 0:
            mos = round((combined_soh / average_consumption) * 10) / 10
        else:
            mos = 0.0

        ess['mos'] = mos
        ess['status'] = determine_stock_status(mos)

        # Clean up temporary field
        del ess['totalConsumed']

    return essential_totals


def get_items_by_status(
    item_balances: Dict[int, Dict[str, Any]],
    status: StockStatus
) -> Dict[int, Dict[str, Any]]:
    """Filter items by stock status.

    Args:
        item_balances: Result from calculate_mos()
        status: Status to filter by ("critical", "warning", or "optimal")

    Returns:
        Dictionary of items matching the specified status
    """
    return {
        des_id: item
        for des_id, item in item_balances.items()
        if item.get('status') == status
    }


def get_critical_items(
    item_balances: Dict[int, Dict[str, Any]]
) -> Dict[int, Dict[str, Any]]:
    """Get items with critical stock status (MOS < 1.0).

    Args:
        item_balances: Result from calculate_mos()

    Returns:
        Dictionary of items with critical status
    """
    return get_items_by_status(item_balances, "critical")


def get_warning_items(
    item_balances: Dict[int, Dict[str, Any]]
) -> Dict[int, Dict[str, Any]]:
    """Get items with warning stock status (1.0 <= MOS < 2.0).

    Args:
        item_balances: Result from calculate_mos()

    Returns:
        Dictionary of items with warning status
    """
    return get_items_by_status(item_balances, "warning")


def get_optimal_items(
    item_balances: Dict[int, Dict[str, Any]]
) -> Dict[int, Dict[str, Any]]:
    """Get items with optimal stock status (MOS >= 2.0).

    Args:
        item_balances: Result from calculate_mos()

    Returns:
        Dictionary of items with optimal status
    """
    return get_items_by_status(item_balances, "optimal")
