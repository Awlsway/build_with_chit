"""Helper functions for logistics calculations.

Provides field extraction, date parsing, and sorting utilities for LMIS
transaction processing. Reuses proven date parsing from Phase 1.
"""

from typing import List, Dict, Any, Optional, Set
from datetime import datetime

# Reuse proven date parser from Phase 1
from ..reach import parse_date


def get_des_id(row: Dict[str, Any]) -> Optional[int]:
    """Extract DesID (item description ID) from row.

    Handles field name variations: DesID, desID.

    Args:
        row: Transaction or description record

    Returns:
        DesID as integer, or None if not found/invalid
    """
    value = row.get('DesID') or row.get('desID')
    if value is not None:
        try:
            return int(value)
        except (ValueError, TypeError):
            return None
    return None


def get_item_id(row: Dict[str, Any]) -> Optional[int]:
    """Extract ItemID (unique lot identifier) from row.

    Handles field name variations: ItemID, itemID.

    Args:
        row: Transaction record (Receive, Issue, or Consumption)

    Returns:
        ItemID as integer, or None if not found/invalid
    """
    value = row.get('ItemID') or row.get('itemID')
    if value is not None:
        try:
            return int(value)
        except (ValueError, TypeError):
            return None
    return None


def get_quantity(row: Dict[str, Any], transaction_type: str = 'receive') -> float:
    """Extract quantity from transaction row.

    Handles field name variations:
    - Receive: Quantity, Qty
    - Issue: Quantity, Qty
    - Consumption: ConQty, Quantity

    Args:
        row: Transaction record
        transaction_type: One of 'receive', 'issue', 'consumption'

    Returns:
        Quantity as float, defaults to 0.0 if not found/invalid
    """
    if transaction_type == 'consumption':
        # Consumption uses ConQty or Quantity
        value = row.get('ConQty') or row.get('Quantity')
    else:
        # Receive and Issue use Quantity or Qty
        value = row.get('Quantity') or row.get('Qty')

    if value is not None:
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0
    return 0.0


def get_transaction_date(row: Dict[str, Any], transaction_type: str = 'receive') -> Optional[datetime]:
    """Extract and parse transaction date from row.

    Handles field name variations:
    - Receive: RDate, rdate
    - Issue: IssDate, issDate
    - Consumption: ConDate, Date

    Args:
        row: Transaction record
        transaction_type: One of 'receive', 'issue', 'consumption'

    Returns:
        Parsed datetime, or None if not found/invalid
    """
    if transaction_type == 'receive':
        value = row.get('RDate') or row.get('rdate')
    elif transaction_type == 'issue':
        value = row.get('IssDate') or row.get('issDate')
    elif transaction_type == 'consumption':
        value = row.get('ConDate') or row.get('Date')
    else:
        return None

    return parse_date(value)


def get_iss_to(row: Dict[str, Any]) -> Optional[Any]:
    """Extract IssTo (destination store code) from Issue transaction.

    Handles field name variations: IssTo, issTo.

    Args:
        row: Issue transaction record

    Returns:
        IssTo value (may be int, str, or None)
    """
    return row.get('IssTo') or row.get('issTo')


def is_sub_store_issue(row: Dict[str, Any]) -> bool:
    """Check if Issue transaction is to Sub Store (IssTo = 5).

    Args:
        row: Issue transaction record

    Returns:
        True if IssTo = 5 (or "5"), False otherwise
    """
    iss_to = get_iss_to(row)
    if iss_to is None:
        return False

    # Handle both numeric and string "5"
    try:
        return int(iss_to) == 5
    except (ValueError, TypeError):
        return str(iss_to) == "5"


def get_lot_no(row: Dict[str, Any]) -> str:
    """Extract lot number from Receive transaction.

    Handles field name variations: LotNo, lotNo.

    Args:
        row: Receive transaction record

    Returns:
        Lot number as string, empty string if not found
    """
    value = row.get('LotNo') or row.get('lotNo')
    return str(value) if value is not None else ""


def get_expiry_date(row: Dict[str, Any]) -> Optional[datetime]:
    """Extract and parse expiry date from Receive transaction.

    Handles field name variations: ExDate, exDate.

    Args:
        row: Receive transaction record

    Returns:
        Parsed datetime, or None if not found/invalid
    """
    value = row.get('ExDate') or row.get('exDate')
    return parse_date(value)


def get_remark(row: Dict[str, Any]) -> str:
    """Extract remark from Receive transaction.

    Handles field name variations: Remark, remark.

    Args:
        row: Receive transaction record

    Returns:
        Remark as string, empty string if not found
    """
    value = row.get('Remark') or row.get('remark')
    return str(value) if value is not None else ""


def sort_transactions_by_date(
    transactions: List[Dict[str, Any]],
    transaction_type: str
) -> List[Dict[str, Any]]:
    """Sort transactions chronologically by date.

    Transactions without valid dates are placed at the end.

    Args:
        transactions: List of transaction records
        transaction_type: One of 'receive', 'issue', 'consumption'

    Returns:
        Sorted list of transactions
    """
    def sort_key(row: Dict[str, Any]) -> tuple:
        """Sort key: (has_date, date, original_index)"""
        date = get_transaction_date(row, transaction_type)
        if date is None:
            # Place None dates at the end
            return (1, datetime.max, 0)
        return (0, date, 0)

    return sorted(transactions, key=sort_key)


def build_item_id_to_des_id_map(receives: List[Dict[str, Any]]) -> Dict[int, int]:
    """Build ItemID → DesID mapping from Receive transactions.

    This mapping is CRITICAL for processing Issue and Consumption transactions,
    which only contain ItemID and must resolve DesID via this mapping.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md:
    "5Receive is the ONLY source of ItemID → DesID mapping"

    Args:
        receives: List of Receive transaction records

    Returns:
        Dictionary mapping ItemID to DesID
    """
    mapping = {}

    for row in receives:
        des_id = get_des_id(row)
        item_id = get_item_id(row)

        if des_id is not None and item_id is not None:
            mapping[item_id] = des_id

    return mapping


def resolve_des_id(
    row: Dict[str, Any],
    item_id_to_des_id: Dict[int, int]
) -> Optional[int]:
    """Resolve DesID from ItemID for Issue/Consumption transactions.

    Issue and Consumption transactions only contain ItemID.
    This function resolves the corresponding DesID using the mapping
    built from Receive transactions.

    Args:
        row: Issue or Consumption transaction record
        item_id_to_des_id: ItemID → DesID mapping from Receive transactions

    Returns:
        Resolved DesID, or None if ItemID not found in mapping
    """
    item_id = get_item_id(row)
    if item_id is None:
        return None

    return item_id_to_des_id.get(item_id)


def build_descriptions_map(
    descriptions: List[Dict[str, Any]],
    essentials_map: Dict[int, str]
) -> Dict[int, Dict[str, Any]]:
    """Build DesID → description metadata map.

    Combines 2Description records with Essential names from Essential table.

    Args:
        descriptions: List of records from 2Description table
        essentials_map: Map of EID → Essential Name from Essential table

    Returns:
        Dictionary mapping DesID to description metadata
    """
    descriptions_map = {}

    for row in descriptions:
        des_id = get_des_id(row)
        if des_id is None:
            continue

        # Extract EID
        eid_value = row.get('EID')
        try:
            eid = int(eid_value) if eid_value is not None else 0
        except (ValueError, TypeError):
            eid = 0

        # Get description
        description = row.get('Description', '')

        # Get essential name from essentials_map
        essential_name = essentials_map.get(eid, 'Unknown Category')

        descriptions_map[des_id] = {
            'desID': des_id,
            'description': str(description),
            'eid': eid,
            'essentialName': essential_name
        }

    return descriptions_map


def build_essentials_map(essentials: List[Dict[str, Any]]) -> Dict[int, str]:
    """Build EID → Essential Name map.

    Handles field name variations: EssentialName, Essential Name.

    Args:
        essentials: List of records from Essential table

    Returns:
        Dictionary mapping EID to Essential Name
    """
    essentials_map = {}

    for row in essentials:
        # Extract EID
        eid_value = row.get('EID')
        if eid_value is None:
            continue

        try:
            eid = int(eid_value)
        except (ValueError, TypeError):
            continue

        # Extract Essential Name (handle variations)
        name = row.get('EssentialName') or row.get('Essential Name') or 'Unknown Category'
        essentials_map[eid] = str(name)

    return essentials_map
