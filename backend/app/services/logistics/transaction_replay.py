"""Transaction replay engine for LMIS calculations.

Processes Receive, Issue, and Consumption transactions in chronological order
to calculate stock balances at lot and item levels. Implements the exact logic
from PHASE_05_LOGISTICS_SPECIFICATIONS.md.
"""

from typing import List, Dict, Any, Set, Optional
from datetime import datetime
from collections import defaultdict

from .helpers import (
    get_des_id,
    get_item_id,
    get_quantity,
    get_transaction_date,
    is_sub_store_issue,
    get_lot_no,
    get_expiry_date,
    get_remark,
    sort_transactions_by_date,
    build_item_id_to_des_id_map,
    resolve_des_id,
)


def replay_transactions(
    receives: List[Dict[str, Any]],
    issues: List[Dict[str, Any]],
    consumptions: List[Dict[str, Any]],
    descriptions_map: Dict[int, Dict[str, Any]]
) -> Dict[int, Dict[str, Any]]:
    """Replay LMIS transactions to calculate stock balances.

    Processes transactions in chronological order following the exact logic
    from PHASE_05_LOGISTICS_SPECIFICATIONS.md:

    1. Receive: Establishes ItemID → DesID mapping, increases mainStoreSoh
    2. Issue: Decreases mainStoreSoh, increases subStoreSoh if IssTo=5
    3. Consumption: Decreases subStoreSoh if lot was issued to sub store

    Args:
        receives: List of records from 5Receive table
        issues: List of records from 6Issue table
        consumptions: List of records from 7Consumption table
        descriptions_map: DesID → description metadata mapping

    Returns:
        Dictionary mapping DesID to item balance with the following structure:
        {
            desID: int,
            description: str,
            eid: int,
            essentialName: str,
            totalReceived: float,
            totalIssued: float,
            totalConsumed: float,
            mainStoreSoh: float,
            subStoreSoh: float,
            combinedSoh: float,
            lots: [
                {
                    itemID: int,
                    lotNo: str,
                    exDate: str,
                    rawExDate: datetime | None,
                    remark: str,
                    mainStoreSoh: float,
                    subStoreSoh: float,
                    quantity: float
                },
                ...
            ]
        }
    """
    # Step 1: Build ItemID → DesID mapping from Receive transactions
    # This is CRITICAL - Issue and Consumption only have ItemID
    item_id_to_des_id = build_item_id_to_des_id_map(receives)

    # Initialize item balances for all known descriptions
    item_balances: Dict[int, Dict[str, Any]] = {}
    for des_id, desc_info in descriptions_map.items():
        item_balances[des_id] = {
            'desID': des_id,
            'description': desc_info['description'],
            'eid': desc_info['eid'],
            'essentialName': desc_info['essentialName'],
            'totalReceived': 0.0,
            'totalIssued': 0.0,
            'totalConsumed': 0.0,
            'mainStoreSoh': 0.0,
            'subStoreSoh': 0.0,
            'combinedSoh': 0.0,
            'lots': []
        }

    # Track lot-level balances: (desID, itemID) → lot_balance
    lot_balances: Dict[tuple, Dict[str, Any]] = {}

    # Track which ItemIDs were issued to sub store (for consumption processing)
    sub_store_item_ids: Set[int] = set()

    # Step 2: Process Receive transactions (chronologically)
    sorted_receives = sort_transactions_by_date(receives, 'receive')

    for row in sorted_receives:
        des_id = get_des_id(row)
        item_id = get_item_id(row)
        qty = get_quantity(row, 'receive')

        if des_id is None or item_id is None or qty <= 0:
            continue

        # Ensure item balance exists (may not be in descriptions_map)
        if des_id not in item_balances:
            item_balances[des_id] = {
                'desID': des_id,
                'description': f'Item {des_id}',
                'eid': 0,
                'essentialName': 'Unknown Category',
                'totalReceived': 0.0,
                'totalIssued': 0.0,
                'totalConsumed': 0.0,
                'mainStoreSoh': 0.0,
                'subStoreSoh': 0.0,
                'combinedSoh': 0.0,
                'lots': []
            }

        item = item_balances[des_id]

        # Update item-level balances
        item['totalReceived'] += qty
        item['mainStoreSoh'] += qty

        # Create lot balance
        lot_key = (des_id, item_id)
        if lot_key not in lot_balances:
            # Extract lot metadata
            lot_no = get_lot_no(row)
            raw_ex_date = get_expiry_date(row)
            ex_date = raw_ex_date.strftime('%Y-%m-%d') if raw_ex_date else ''
            remark = get_remark(row)

            lot_balances[lot_key] = {
                'itemID': item_id,
                'lotNo': lot_no,
                'exDate': ex_date,
                'rawExDate': raw_ex_date,
                'remark': remark,
                'mainStoreSoh': qty,
                'subStoreSoh': 0.0
            }
        else:
            # Additional receive for existing lot
            lot_balances[lot_key]['mainStoreSoh'] += qty

    # Step 3: Process Issue transactions (chronologically)
    sorted_issues = sort_transactions_by_date(issues, 'issue')

    for row in sorted_issues:
        item_id = get_item_id(row)
        qty = get_quantity(row, 'issue')

        if item_id is None or qty <= 0:
            continue

        # Resolve DesID from ItemID via Receive mapping
        des_id = resolve_des_id(row, item_id_to_des_id)
        if des_id is None:
            # Cannot process Issue without DesID resolution
            continue

        # Ensure item balance exists
        if des_id not in item_balances:
            item_balances[des_id] = {
                'desID': des_id,
                'description': f'Item {des_id}',
                'eid': 0,
                'essentialName': 'Unknown Category',
                'totalReceived': 0.0,
                'totalIssued': 0.0,
                'totalConsumed': 0.0,
                'mainStoreSoh': 0.0,
                'subStoreSoh': 0.0,
                'combinedSoh': 0.0,
                'lots': []
            }

        item = item_balances[des_id]

        # Update item-level balances
        item['totalIssued'] += qty
        item['mainStoreSoh'] -= qty

        # Update lot-level balance
        lot_key = (des_id, item_id)
        if lot_key in lot_balances:
            lot_balances[lot_key]['mainStoreSoh'] -= qty

        # Check if issued to Sub Store (IssTo = 5)
        if is_sub_store_issue(row):
            # Add to sub store
            item['subStoreSoh'] += qty

            # Update lot-level sub store balance
            if lot_key in lot_balances:
                lot_balances[lot_key]['subStoreSoh'] += qty

            # Mark this ItemID as issued to sub store
            sub_store_item_ids.add(item_id)

    # Step 4: Process Consumption transactions (chronologically)
    sorted_consumptions = sort_transactions_by_date(consumptions, 'consumption')

    for row in sorted_consumptions:
        item_id = get_item_id(row)
        qty = get_quantity(row, 'consumption')

        if item_id is None or qty <= 0:
            continue

        # Resolve DesID from ItemID via Receive mapping
        des_id = resolve_des_id(row, item_id_to_des_id)
        if des_id is None:
            # Cannot process Consumption without DesID resolution
            continue

        # Ensure item balance exists
        if des_id not in item_balances:
            item_balances[des_id] = {
                'desID': des_id,
                'description': f'Item {des_id}',
                'eid': 0,
                'essentialName': 'Unknown Category',
                'totalReceived': 0.0,
                'totalIssued': 0.0,
                'totalConsumed': 0.0,
                'mainStoreSoh': 0.0,
                'subStoreSoh': 0.0,
                'combinedSoh': 0.0,
                'lots': []
            }

        item = item_balances[des_id]

        # Always add to totalConsumed
        item['totalConsumed'] += qty

        # Only deduct from sub store if this ItemID was issued to sub store
        if item_id in sub_store_item_ids:
            item['subStoreSoh'] -= qty

            # Update lot-level sub store balance
            lot_key = (des_id, item_id)
            if lot_key in lot_balances:
                lot_balances[lot_key]['subStoreSoh'] -= qty

    # Step 5: Populate lots and calculate combined SOH
    for des_id, item in item_balances.items():
        # Find all lots for this item
        item_lots = []

        for (lot_des_id, lot_item_id), lot_balance in lot_balances.items():
            if lot_des_id == des_id:
                # Calculate lot quantity
                lot_qty = lot_balance['mainStoreSoh'] + lot_balance['subStoreSoh']

                item_lots.append({
                    'itemID': lot_balance['itemID'],
                    'lotNo': lot_balance['lotNo'],
                    'exDate': lot_balance['exDate'],
                    'rawExDate': lot_balance['rawExDate'],
                    'remark': lot_balance['remark'],
                    'mainStoreSoh': lot_balance['mainStoreSoh'],
                    'subStoreSoh': lot_balance['subStoreSoh'],
                    'quantity': lot_qty
                })

        item['lots'] = item_lots

        # Calculate combined SOH
        item['combinedSoh'] = item['mainStoreSoh'] + item['subStoreSoh']

    return item_balances
