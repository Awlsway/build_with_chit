"""Stock on Hand (SOH) calculations for LMIS.

Provides SOH calculation and aggregation functions at lot, item, and
essential category levels. Implements logic from PHASE_05_LOGISTICS_SPECIFICATIONS.md.
"""

from typing import List, Dict, Any, Optional


def calculate_soh(
    item_balances: Dict[int, Dict[str, Any]],
    include_negative_lots: bool = False
) -> Dict[str, Any]:
    """Calculate Stock on Hand (SOH) from transaction replay results.

    Aggregates lot-level balances to item and essential levels.
    Optionally filters out negative lot balances.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md:
    - combinedSoh = mainStoreSoh + subStoreSoh
    - Negative lots excluded by default (includeNegativeLots option)

    Args:
        item_balances: Result from replay_transactions()
        include_negative_lots: If True, include lots with negative balances

    Returns:
        Dictionary with SOH results:
        {
            'items': [item_summary_list],
            'essentials': [essential_summary_list],
            'summary': {
                'totalItems': int,
                'totalCategories': int,
                'totalMainStoreValue': float,
                'totalSubStoreValue': float,
                'totalCombinedValue': float
            }
        }
    """
    items_list = []
    essential_totals = {}

    # Process each item
    for des_id, item in item_balances.items():
        # Filter lots based on includeNegativeLots option
        filtered_lots = []
        for lot in item['lots']:
            if include_negative_lots or lot['quantity'] > 0:
                filtered_lots.append(lot)

        # Create item summary
        item_summary = {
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
            'lots': filtered_lots,
            'lotCount': len(filtered_lots)
        }

        items_list.append(item_summary)

        # Aggregate to essential level
        eid = item['eid']
        essential_name = item['essentialName']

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
        ess['totalReceived'] += item['totalReceived']
        ess['totalIssued'] += item['totalIssued']
        ess['totalConsumed'] += item['totalConsumed']
        ess['mainStoreSoh'] += item['mainStoreSoh']
        ess['subStoreSoh'] += item['subStoreSoh']
        ess['combinedSoh'] += item['combinedSoh']
        ess['itemCount'] += 1

    # Convert essential_totals to list and filter out Unknown Category
    essentials_list = [
        ess for ess in essential_totals.values()
        if ess['essentialName'] != 'Unknown Category'
    ]

    # Calculate overall summary
    total_main_store = sum(item['mainStoreSoh'] for item in item_balances.values())
    total_sub_store = sum(item['subStoreSoh'] for item in item_balances.values())
    total_combined = total_main_store + total_sub_store

    summary = {
        'totalItems': len(items_list),
        'totalCategories': len(essentials_list),
        'totalMainStoreValue': total_main_store,
        'totalSubStoreValue': total_sub_store,
        'totalCombinedValue': total_combined
    }

    return {
        'items': items_list,
        'essentials': essentials_list,
        'summary': summary
    }


def get_item_soh(
    item_balances: Dict[int, Dict[str, Any]],
    des_id: int,
    include_negative_lots: bool = False
) -> Optional[Dict[str, Any]]:
    """Get SOH for a specific item by DesID.

    Args:
        item_balances: Result from replay_transactions()
        des_id: Item description ID
        include_negative_lots: If True, include lots with negative balances

    Returns:
        Item SOH summary, or None if item not found
    """
    if des_id not in item_balances:
        return None

    item = item_balances[des_id]

    # Filter lots based on includeNegativeLots option
    filtered_lots = []
    for lot in item['lots']:
        if include_negative_lots or lot['quantity'] > 0:
            filtered_lots.append(lot)

    return {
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
        'lots': filtered_lots,
        'lotCount': len(filtered_lots)
    }


def get_lot_soh(
    item_balances: Dict[int, Dict[str, Any]],
    des_id: int,
    item_id: int
) -> Optional[Dict[str, Any]]:
    """Get SOH for a specific lot by DesID and ItemID.

    Args:
        item_balances: Result from replay_transactions()
        des_id: Item description ID
        item_id: Unique lot identifier

    Returns:
        Lot SOH details, or None if lot not found
    """
    if des_id not in item_balances:
        return None

    item = item_balances[des_id]

    # Find the specific lot
    for lot in item['lots']:
        if lot['itemID'] == item_id:
            return lot

    return None


def filter_items_by_category(
    item_balances: Dict[int, Dict[str, Any]],
    eid: int,
    include_negative_lots: bool = False
) -> List[Dict[str, Any]]:
    """Filter items by essential category (EID).

    Args:
        item_balances: Result from replay_transactions()
        eid: Essential category ID
        include_negative_lots: If True, include lots with negative balances

    Returns:
        List of item SOH summaries for the category
    """
    items_list = []

    for des_id, item in item_balances.items():
        if item['eid'] == eid:
            # Filter lots
            filtered_lots = []
            for lot in item['lots']:
                if include_negative_lots or lot['quantity'] > 0:
                    filtered_lots.append(lot)

            item_summary = {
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
                'lots': filtered_lots,
                'lotCount': len(filtered_lots)
            }

            items_list.append(item_summary)

    return items_list


def get_items_with_stock(
    item_balances: Dict[int, Dict[str, Any]],
    include_negative_lots: bool = False
) -> List[Dict[str, Any]]:
    """Get only items with positive combined SOH.

    Args:
        item_balances: Result from replay_transactions()
        include_negative_lots: If True, include lots with negative balances

    Returns:
        List of item SOH summaries with combinedSoh > 0
    """
    items_list = []

    for des_id, item in item_balances.items():
        if item['combinedSoh'] > 0:
            # Filter lots
            filtered_lots = []
            for lot in item['lots']:
                if include_negative_lots or lot['quantity'] > 0:
                    filtered_lots.append(lot)

            item_summary = {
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
                'lots': filtered_lots,
                'lotCount': len(filtered_lots)
            }

            items_list.append(item_summary)

    return items_list
