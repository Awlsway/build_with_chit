"""Target calculation helpers.

Helper functions for target comparisons, achievement percentages,
and remaining calculations.

Per PHASE_05.md WP-05D:
- Achievement calculation: actual / target × 100 (values may exceed 100%)
- Remaining calculation: clamped to zero (target - actual, never negative)
"""

from typing import Optional
from decimal import Decimal


def calculate_achievement_percentage(
    actual: Optional[float],
    target: Optional[Decimal]
) -> Optional[float]:
    """Calculate achievement percentage.

    Per PHASE_05.md WP-05D: actual / target × 100 (values may exceed 100%)

    Args:
        actual: Actual value achieved
        target: Target value

    Returns:
        Achievement percentage (can exceed 100%) or None if calculation not possible
    """
    if actual is None or target is None:
        return None

    if target == 0:
        # If target is 0 and actual is also 0, consider it 100% achieved
        # If target is 0 but actual > 0, consider it exceeded (use a large value)
        if actual == 0:
            return 100.0
        else:
            return None  # Undefined (can't divide by zero)

    # Calculate percentage: (actual / target) × 100
    achievement = (Decimal(str(actual)) / target) * Decimal('100')

    return float(achievement)


def calculate_remaining_target(
    actual: Optional[float],
    target: Optional[Decimal]
) -> Optional[float]:
    """Calculate remaining target value.

    Per PHASE_05.md WP-05D: target - actual, clamped to zero (never negative)

    Args:
        actual: Actual value achieved
        target: Target value

    Returns:
        Remaining target (never negative) or None if calculation not possible
    """
    if actual is None or target is None:
        return None

    # Remaining = target - actual, but never negative
    remaining = target - Decimal(str(actual))

    # Clamp to zero (never negative)
    if remaining < 0:
        return 0.0

    return float(remaining)


def get_period_target(
    target_def,
    period: str
) -> Optional[Decimal]:
    """Get target value for a specific period.

    Args:
        target_def: TargetDefinition object
        period: One of 'annual', 'jan-jun', 'jul-dec'

    Returns:
        Target value for the period or None if not available
    """
    if period == 'annual':
        return target_def.annual_target
    elif period == 'jan-jun':
        return target_def.semester1_target
    elif period == 'jul-dec':
        return target_def.semester2_target
    else:
        return None


def determine_achievement_status(
    achievement_pct: Optional[float],
    thresholds: Optional[dict] = None
) -> str:
    """Determine achievement status based on percentage.

    Args:
        achievement_pct: Achievement percentage
        thresholds: Optional custom thresholds (default: 100% = met, <100% = below, >100% = exceeded)

    Returns:
        Status string: 'exceeded', 'met', 'below', or 'unknown'
    """
    if achievement_pct is None:
        return 'unknown'

    # Default thresholds
    if thresholds is None:
        thresholds = {
            'met': 100.0,
            'exceeded': 100.0
        }

    if achievement_pct > thresholds['exceeded']:
        return 'exceeded'
    elif achievement_pct >= thresholds['met']:
        return 'met'
    else:
        return 'below'
