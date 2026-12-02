"""Consumption calculations for LMIS.

Calculates Average Monthly Consumption (AMC) at item and essential category levels.
Implements logic from PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 147-193.
"""

from typing import Dict, Any


def calculate_consumption(
    item_balances: Dict[int, Dict[str, Any]],
    period_months: int = 6
) -> Dict[int, Dict[str, Any]]:
    """Calculate Average Monthly Consumption (AMC) for all items.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md:
    - Formula: averageConsumption = round((totalConsumed / periodMonths) * 10) / 10
    - Period: Fixed 6-month window (default)
    - Rounding: One decimal place (multiply by 10, round, divide by 10)
    - Zero handling: Returns 0.0 if totalConsumed = 0

    Args:
        item_balances: Result from replay_transactions() containing totalConsumed
        period_months: Number of months in consumption period (default: 6)

    Returns:
        Modified item_balances with 'averageConsumption' field added to each item.
        Also calculates essential-level averageConsumption.

    Example:
        >>> item_balances = {
        ...     123: {'totalConsumed': 120.0, 'eid': 1, ...},
        ...     124: {'totalConsumed': 125.0, 'eid': 1, ...}
        ... }
        >>> result = calculate_consumption(item_balances)
        >>> result[123]['averageConsumption']
        20.0
        >>> result[124]['averageConsumption']
        20.8
    """
    # Step 1: Calculate item-level AMC
    for des_id, item in item_balances.items():
        total_consumed = item.get('totalConsumed', 0.0)

        # Apply formula with zero handling
        if total_consumed > 0:
            # Formula: round((totalConsumed / periodMonths) * 10) / 10
            average_consumption = round((total_consumed / period_months) * 10) / 10
        else:
            # Zero consumption case
            average_consumption = 0.0

        # Add to item
        item['averageConsumption'] = average_consumption

    # Step 2: Calculate essential-level AMC
    # Aggregate totalConsumed by EID, then apply same formula
    essential_totals: Dict[int, Dict[str, Any]] = {}

    for des_id, item in item_balances.items():
        eid = item.get('eid', 0)
        essential_name = item.get('essentialName', 'Unknown Category')

        if eid not in essential_totals:
            essential_totals[eid] = {
                'eid': eid,
                'essentialName': essential_name,
                'totalConsumed': 0.0
            }

        essential_totals[eid]['totalConsumed'] += item.get('totalConsumed', 0.0)

    # Calculate AMC for each essential category
    for eid, ess in essential_totals.items():
        total_consumed = ess['totalConsumed']

        if total_consumed > 0:
            ess['averageConsumption'] = round((total_consumed / period_months) * 10) / 10
        else:
            ess['averageConsumption'] = 0.0

    # Store essential-level calculations in item_balances metadata
    # (This allows downstream MOS calculations to access essential-level data)
    for des_id, item in item_balances.items():
        eid = item.get('eid', 0)
        if eid in essential_totals:
            item['_essential_amc'] = essential_totals[eid]['averageConsumption']

    return item_balances


def get_essential_consumption(
    item_balances: Dict[int, Dict[str, Any]],
    period_months: int = 6
) -> Dict[int, Dict[str, Any]]:
    """Get essential-level consumption aggregates.

    Aggregates consumption data by essential category (EID) and calculates AMC.

    Args:
        item_balances: Result from calculate_consumption()
        period_months: Number of months in consumption period (default: 6)

    Returns:
        Dictionary mapping EID to essential consumption data:
        {
            eid: {
                'eid': int,
                'essentialName': str,
                'totalConsumed': float,
                'averageConsumption': float,
                'itemCount': int
            }
        }
    """
    essential_totals: Dict[int, Dict[str, Any]] = {}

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
                'totalConsumed': 0.0,
                'itemCount': 0
            }

        essential_totals[eid]['totalConsumed'] += item.get('totalConsumed', 0.0)
        essential_totals[eid]['itemCount'] += 1

    # Calculate AMC for each essential
    for eid, ess in essential_totals.items():
        total_consumed = ess['totalConsumed']

        if total_consumed > 0:
            ess['averageConsumption'] = round((total_consumed / period_months) * 10) / 10
        else:
            ess['averageConsumption'] = 0.0

    return essential_totals
