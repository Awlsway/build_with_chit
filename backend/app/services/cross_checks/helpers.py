"""Helper functions for cross-check validation.

Shared utilities used across all 60 CCID rules.
"""

from datetime import datetime
from typing import Dict, List, Any, Set, Optional
from ..reach import parse_date


# Testing_for code constants (from Phase 5 Cross-Check Specifications)
HIV_TESTING_CODES = {1, 3, 5, 7, 12, 15, 16, 18}
HBV_TESTING_CODES = {2, 3, 6, 7, 13, 15, 17, 18}
HCV_TESTING_CODES = {4, 5, 6, 7, 14, 16, 17, 18}
SYPHILIS_TESTING_CODES = {11, 12, 13, 14, 15, 16, 17, 18}


def build_client_map(clients: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Build a map of CCode -> client record for fast lookups.

    Args:
        clients: List of records from 01Client table

    Returns:
        Dict mapping CCode to client record
    """
    client_map = {}
    for client in clients:
        ccode = client.get('CCode')
        if ccode:
            client_map[ccode] = client
    return client_map


def build_remark_exclusion_set(test_logs: List[Dict[str, Any]]) -> Set[str]:
    """Build set of CCodes to exclude based on Remark starting with 'H'.

    Used by CCIDs 6, 16, 19, 70 to exclude certain HIV-related checks.

    Args:
        test_logs: Records from 05HIV table

    Returns:
        Set of CCodes with Remark starting with 'H'
    """
    excluded = set()
    for log in test_logs:
        remark = log.get('Remark')
        ccode = log.get('CCode')
        if remark and ccode:
            remark_str = str(remark).strip().upper()
            if remark_str.startswith('H'):
                excluded.add(ccode)
    return excluded


def is_date_in_period(
    date_value: Any,
    year: int,
    period: str = 'annual'
) -> bool:
    """Check if date is within reporting period.

    Args:
        date_value: Date to check (various formats)
        year: Reporting year
        period: One of 'annual', 'jan-jun', 'jul-dec'

    Returns:
        True if date is within period
    """
    parsed = parse_date(date_value)
    if not parsed:
        return False

    if parsed.year != year:
        return False

    if period == 'annual':
        return True
    elif period == 'jan-jun':
        return 1 <= parsed.month <= 6
    elif period == 'jul-dec':
        return 7 <= parsed.month <= 12

    return False


def is_in_reconciliation_month(
    date_value: Any,
    reconciliation_month: str
) -> bool:
    """Check if date is within reconciliation month.

    Used by CCIDs 51-63 for MIS-LMIS reconciliation.

    Args:
        date_value: Date to check
        reconciliation_month: Format "YYYY-MM" (e.g., "2026-05")

    Returns:
        True if date is in reconciliation month
    """
    if not reconciliation_month:
        return False

    parsed = parse_date(date_value)
    if not parsed:
        return False

    # Parse reconciliation month
    try:
        parts = reconciliation_month.split('-')
        target_year = int(parts[0])
        target_month = int(parts[1])
    except (ValueError, IndexError):
        return False

    return parsed.year == target_year and parsed.month == target_month


def is_hiv_testing_code(testing_for: Any) -> bool:
    """Check if Testing_for code is an HIV test.

    Args:
        testing_for: Testing_for value from 05HIV

    Returns:
        True if code is in HIV testing set
    """
    if not testing_for:
        return False
    try:
        code = int(testing_for)
        return code in HIV_TESTING_CODES
    except (ValueError, TypeError):
        return False


def is_hbv_testing_code(testing_for: Any) -> bool:
    """Check if Testing_for code is a Hepatitis B test.

    Args:
        testing_for: Testing_for value from 05HIV

    Returns:
        True if code is in HBV testing set
    """
    if not testing_for:
        return False
    try:
        code = int(testing_for)
        return code in HBV_TESTING_CODES
    except (ValueError, TypeError):
        return False


def is_hcv_testing_code(testing_for: Any) -> bool:
    """Check if Testing_for code is a Hepatitis C test.

    Args:
        testing_for: Testing_for value from 05HIV

    Returns:
        True if code is in HCV testing set
    """
    if not testing_for:
        return False
    try:
        code = int(testing_for)
        return code in HCV_TESTING_CODES
    except (ValueError, TypeError):
        return False


def is_syphilis_testing_code(testing_for: Any) -> bool:
    """Check if Testing_for code is a Syphilis test.

    Args:
        testing_for: Testing_for value from 05HIV

    Returns:
        True if code is in Syphilis testing set
    """
    if not testing_for:
        return False
    try:
        code = int(testing_for)
        return code in SYPHILIS_TESTING_CODES
    except (ValueError, TypeError):
        return False


def get_lmis_qty(
    consumptions: List[Dict[str, Any]],
    descriptions: List[Dict[str, Any]],
    include_keywords: List[str],
    exclude_keywords: Optional[List[str]] = None
) -> float:
    """Get LMIS quantity by keyword matching in descriptions.

    Used by CCIDs 51-54, 58, 62-63.

    Args:
        consumptions: Records from 7Consumption table
        descriptions: Records from 2Description table
        include_keywords: Keywords to search for in Description (case-insensitive)
        exclude_keywords: Keywords that exclude the item if present

    Returns:
        Total ConQty for matching items
    """
    exclude_keywords = exclude_keywords or []

    # Build set of matching DesIDs
    matching_des_ids = set()

    for desc in descriptions:
        description = desc.get('Description', '')
        des_id = desc.get('DesID')

        if not description or not des_id:
            continue

        desc_lower = str(description).lower()

        # Check if any include keyword matches
        has_include = any(kw.lower() in desc_lower for kw in include_keywords)
        if not has_include:
            continue

        # Check if any exclude keyword matches
        has_exclude = any(kw.lower() in desc_lower for kw in exclude_keywords)
        if has_exclude:
            continue

        matching_des_ids.add(des_id)

    # Sum ConQty for matching items
    total_qty = 0.0
    for consumption in consumptions:
        des_id = consumption.get('DesID')
        con_qty = consumption.get('ConQty', 0)

        if des_id in matching_des_ids:
            try:
                total_qty += float(con_qty)
            except (ValueError, TypeError):
                pass

    return total_qty


def get_lmis_qty_by_essential(
    consumptions: List[Dict[str, Any]],
    descriptions: List[Dict[str, Any]],
    essentials: List[Dict[str, Any]],
    essential_id: int,
    required_otype: Optional[int] = None,
    include_keywords: Optional[List[str]] = None,
    exclude_keywords: Optional[List[str]] = None
) -> float:
    """Get LMIS quantity by Essential ID with optional keyword filtering.

    Used by CCIDs 55-57, 59-61.

    Args:
        consumptions: Records from 7Consumption table
        descriptions: Records from 2Description table
        essentials: Records from 3Essential table (or Essential)
        essential_id: EID to match (e.g., 1=Syringe, 6=HBV, 7=HCV, 8=Syphilis)
        required_otype: If set, only include consumptions with this Otype
        include_keywords: If set, description must contain one of these
        exclude_keywords: If set, description must NOT contain any of these

    Returns:
        Total ConQty for matching items
    """
    include_keywords = include_keywords or []
    exclude_keywords = exclude_keywords or []

    # Build EID map: ItemID -> EID
    eid_map = {}
    for ess in essentials:
        item_id = ess.get('ItemID')
        eid = ess.get('EID')
        if item_id is not None and eid is not None:
            eid_map[item_id] = eid

    # Build ItemID -> DesID map from descriptions
    itemid_to_desid = {}
    desid_to_description = {}
    for desc in descriptions:
        item_id = desc.get('ItemID')
        des_id = desc.get('DesID')
        description = desc.get('Description', '')

        if item_id is not None and des_id is not None:
            itemid_to_desid[item_id] = des_id
            desid_to_description[des_id] = str(description)

    # Find matching DesIDs
    matching_des_ids = set()

    for item_id, des_id in itemid_to_desid.items():
        # Check EID
        eid = eid_map.get(item_id)
        if eid != essential_id:
            continue

        # Check keywords if specified
        if include_keywords or exclude_keywords:
            description = desid_to_description.get(des_id, '')
            desc_lower = description.lower()

            # Must contain at least one include keyword
            if include_keywords:
                has_include = any(kw.lower() in desc_lower for kw in include_keywords)
                if not has_include:
                    continue

            # Must NOT contain any exclude keyword
            if exclude_keywords:
                has_exclude = any(kw.lower() in desc_lower for kw in exclude_keywords)
                if has_exclude:
                    continue

        matching_des_ids.add(des_id)

    # Sum ConQty for matching items with Otype filter
    total_qty = 0.0
    for consumption in consumptions:
        des_id = consumption.get('DesID')
        con_qty = consumption.get('ConQty', 0)
        otype = consumption.get('Otype')

        if des_id not in matching_des_ids:
            continue

        # Check Otype if required
        if required_otype is not None and otype != required_otype:
            continue

        try:
            total_qty += float(con_qty)
        except (ValueError, TypeError):
            pass

    return total_qty


def dates_within_tolerance(
    date1: Any,
    date2: Any,
    tolerance_hours: float = 24.0
) -> bool:
    """Check if two dates are within tolerance hours of each other.

    Used by CCIDs 25-28 for referral date matching.

    Args:
        date1: First date
        date2: Second date
        tolerance_hours: Maximum difference in hours (default 24)

    Returns:
        True if dates are within tolerance
    """
    parsed1 = parse_date(date1)
    parsed2 = parse_date(date2)

    if not parsed1 or not parsed2:
        return False

    diff_seconds = abs((parsed1 - parsed2).total_seconds())
    diff_hours = diff_seconds / 3600.0

    return diff_hours <= tolerance_hours


def format_date_for_display(date_value: Any) -> str:
    """Format date for display in clues.

    Args:
        date_value: Date to format

    Returns:
        Formatted date string or original value if not parseable
    """
    parsed = parse_date(date_value)
    if parsed:
        return parsed.strftime('%Y-%m-%d')
    return str(date_value) if date_value else ''
