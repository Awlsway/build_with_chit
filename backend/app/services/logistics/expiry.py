"""Expiry tracking and severity determination for LMIS.

Provides expiry window calculation, severity determination, and lot-level
expiry tracking. Implements logic from PHASE_05_LOGISTICS_SPECIFICATIONS.md
lines 353-429.
"""

from typing import Dict, Any, Optional, Literal
from datetime import datetime, timedelta


# Type alias for expiry severity
ExpirySeverity = Literal["critical", "high", "medium"]


def get_six_month_window(reference_date: datetime) -> datetime:
    """Calculate the six-month expiry window limit.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 358-376:
    - Start: reference_date
    - End: Last moment of the 6th month from reference
    - Formula: reference_date.month + 7, day 0 (= last day of previous month)
    - Example: Jan 15, 2026 → Jul 31, 2026 23:59:59.999999

    Implementation note: Python datetime doesn't support day=0,
    so we calculate as first day of 7th month minus 1 day, then set to end of day.

    Args:
        reference_date: Starting date (default: today)

    Returns:
        datetime representing the last moment of the 6th month

    Example:
        >>> ref = datetime(2026, 1, 15)
        >>> window = get_six_month_window(ref)
        >>> window.year
        2026
        >>> window.month
        7
        >>> window.day
        31
    """
    # Calculate year and month offsets
    # +6 months gives us the 6th month, then +1 to get the 7th month's first day
    year = reference_date.year
    month = reference_date.month

    # Handle month overflow (e.g., month=12 + 7 = 19)
    year_offset = (month + 6) // 12
    target_month = ((month + 6) % 12) + 1
    target_year = year + year_offset

    # Get first day of the 7th month
    first_of_seventh = datetime(target_year, target_month, 1)

    # Subtract 1 day to get last day of 6th month
    last_of_sixth = first_of_seventh - timedelta(days=1)

    # Set to end of day: 23:59:59.999999
    six_months_limit = datetime(
        last_of_sixth.year,
        last_of_sixth.month,
        last_of_sixth.day,
        23, 59, 59, 999999
    )

    return six_months_limit


def calculate_months_until_expiry(
    expiry_date: datetime,
    reference_date: datetime
) -> int:
    """Calculate approximate months until expiry.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 404-414:
    - Formula: round((expiry_date - reference_date).days / 30.5)
    - Uses 30.5 as average month length
    - Rounds to nearest integer

    Args:
        expiry_date: Expiry date
        reference_date: Reference date (usually today)

    Returns:
        Months remaining (rounded to nearest integer)

    Example:
        >>> ref = datetime(2026, 1, 15)
        >>> exp = datetime(2026, 3, 15)  # ~2 months away
        >>> calculate_months_until_expiry(exp, ref)
        2
    """
    days_diff = (expiry_date - reference_date).days
    months_left = round(days_diff / 30.5)
    return months_left


def determine_expiry_severity(
    expiry_date: datetime,
    reference_date: datetime,
    six_months_limit: Optional[datetime] = None
) -> Optional[ExpirySeverity]:
    """Determine expiry severity level for a lot.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 379-399:

    1. Expired (Critical) - Lines 379-383:
       - Condition: expiry_date <= reference_date
       - Severity: "critical"

    2. High Risk - Lines 386-391:
       - Condition: months_left <= 3 and not expired
       - Severity: "high"

    3. Medium Risk - Lines 393-399:
       - Condition: within 6 months and months_left > 3 and not expired
       - Severity: "medium"

    4. No Alert:
       - Condition: expiry_date > six_months_limit
       - Severity: None

    Args:
        expiry_date: Lot expiry date
        reference_date: Reference date (usually today)
        six_months_limit: Pre-calculated 6-month window limit (optional)

    Returns:
        Severity level ("critical", "high", "medium"), or None if no alert needed

    Example:
        >>> ref = datetime(2026, 1, 15)
        >>> window = get_six_month_window(ref)
        >>> exp_past = datetime(2025, 12, 1)  # Expired
        >>> determine_expiry_severity(exp_past, ref, window)
        'critical'
        >>> exp_2mo = datetime(2026, 3, 15)  # 2 months (high)
        >>> determine_expiry_severity(exp_2mo, ref, window)
        'high'
        >>> exp_5mo = datetime(2026, 6, 15)  # 5 months (medium)
        >>> determine_expiry_severity(exp_5mo, ref, window)
        'medium'
        >>> exp_8mo = datetime(2026, 9, 15)  # 8 months (none)
        >>> determine_expiry_severity(exp_8mo, ref, window)
        None
    """
    # Calculate six_months_limit if not provided
    if six_months_limit is None:
        six_months_limit = get_six_month_window(reference_date)

    # Check 1: Expired? (Critical)
    if expiry_date <= reference_date:
        return "critical"

    # Check 2: Within six-month window?
    if expiry_date > six_months_limit:
        # Beyond 6 months - no alert needed
        return None

    # Within six months but not expired - check months remaining
    months_left = calculate_months_until_expiry(expiry_date, reference_date)

    # Check 3: High risk (3 months or less)?
    if months_left <= 3:
        return "high"

    # Check 4: Medium risk (more than 3 months but within 6 months)
    return "medium"


def format_expiry_message(
    item_description: str,
    lot_no: str,
    ex_date: str,
    severity: ExpirySeverity,
    months_left: Optional[int] = None
) -> str:
    """Format expiry alert message based on severity.

    Per PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 379-399:
    - Expired: "Expired on {exDate} (Lot: {lotNo})"
    - High/Medium: "Expiry warning! Expiring soon on {exDate} (~{monthsLeft} months left...)"

    Args:
        item_description: Item description
        lot_no: Lot number
        ex_date: Formatted expiry date string
        severity: Severity level
        months_left: Months remaining (for high/medium)

    Returns:
        Formatted alert message
    """
    if severity == "critical":
        return f"Expired on {ex_date} (Lot: {lot_no})"
    else:
        # High or medium
        months_text = f"~{months_left} months" if months_left is not None else "soon"
        return f"Expiry warning! Expiring soon on {ex_date} ({months_text} left...)"


def track_expiry_for_item(
    item: Dict[str, Any],
    reference_date: Optional[datetime] = None,
    six_months_limit: Optional[datetime] = None
) -> Dict[str, Any]:
    """Add expiry severity and months remaining to lots for an item.

    Modifies the item's lots in place, adding:
    - expirySeverity: "critical", "high", "medium", or None
    - monthsUntilExpiry: int (approximate months remaining)

    Args:
        item: Item dictionary with 'lots' list
        reference_date: Reference date (defaults to now)
        six_months_limit: Pre-calculated 6-month window (optional)

    Returns:
        Modified item dictionary (same reference, modified in place)
    """
    if reference_date is None:
        reference_date = datetime.now()

    if six_months_limit is None:
        six_months_limit = get_six_month_window(reference_date)

    for lot in item.get('lots', []):
        raw_ex_date = lot.get('rawExDate')

        if raw_ex_date:
            # Calculate severity
            severity = determine_expiry_severity(raw_ex_date, reference_date, six_months_limit)
            lot['expirySeverity'] = severity

            # Calculate months until expiry
            months_left = calculate_months_until_expiry(raw_ex_date, reference_date)
            lot['monthsUntilExpiry'] = months_left
        else:
            # No expiry date
            lot['expirySeverity'] = None
            lot['monthsUntilExpiry'] = None

    return item


def track_expiry(
    item_balances: Dict[int, Dict[str, Any]],
    reference_date: Optional[datetime] = None
) -> Dict[int, Dict[str, Any]]:
    """Add expiry tracking to all items in item_balances.

    Modifies item_balances in place, adding expiry fields to each lot.

    Args:
        item_balances: Result from replay_transactions() or calculate_mos()
        reference_date: Reference date (defaults to now)

    Returns:
        Modified item_balances (same reference, modified in place)
    """
    if reference_date is None:
        reference_date = datetime.now()

    # Pre-calculate six-month window once for efficiency
    six_months_limit = get_six_month_window(reference_date)

    for des_id, item in item_balances.items():
        track_expiry_for_item(item, reference_date, six_months_limit)

    return item_balances
