"""Target comparisons - actual vs target.

Compare actual clinical KPI results against targets and generate
comparison reports.

Per PHASE_05.md WP-05D:
- Compare clinical achievements with township mappings
- Year-specific targets (no silent fallback)
- Achievement and remaining calculations
- Semester/annual/monthly comparisons
"""

from typing import Dict, List, Optional
from decimal import Decimal
from ..data_sources.snapshot import DataSnapshot
from ..clinical import calculate_kpi, get_kpi_by_r_no
from .definitions import get_target_registry, TargetDefinition
from .helpers import (
    calculate_achievement_percentage,
    calculate_remaining_target,
    get_period_target,
    determine_achievement_status
)


def compare_kpi_against_target(
    r_no: int,
    snapshot: DataSnapshot,
    year: int,
    period: str = 'annual'
) -> Dict:
    """Compare a single KPI against its target.

    Args:
        r_no: KPI R.No identifier
        snapshot: DataSnapshot with MIS data
        year: Target year
        period: One of 'annual', 'jan-jun', 'jul-dec'

    Returns:
        Comparison dict with actual, target, achievement, remaining, status
    """
    # Get KPI metadata
    kpi_meta = get_kpi_by_r_no(r_no)
    if not kpi_meta:
        return {
            'r_no': r_no,
            'error': f'KPI R.No {r_no} not found in catalog'
        }

    # Calculate actual value
    try:
        actual_result = calculate_kpi(r_no, snapshot, period=period, year=year)
        actual_value = actual_result.get('value')
    except Exception as e:
        return {
            'r_no': r_no,
            'kpi_name': kpi_meta.get('indicator', f'R.No {r_no}'),
            'error': f'Failed to calculate KPI: {str(e)}'
        }

    # Get target definition
    registry = get_target_registry()
    target_def = registry.get_target(r_no, year)

    # Build comparison result
    result = {
        'r_no': r_no,
        'kpi_name': kpi_meta.get('indicator', f'R.No {r_no}'),
        'category': kpi_meta.get('category', 'Unknown'),
        'year': year,
        'period': period,
        'actual': actual_value,
        'target': None,
        'achievement_pct': None,
        'remaining': None,
        'status': 'no_target',
        'township': None,
        'alias': None,
        'mx_id': kpi_meta.get('mx_id')
    }

    # If no target defined, return with actual value only
    if not target_def:
        return result

    # Get target value for period
    target_value = get_period_target(target_def, period)

    if target_value is None:
        result['status'] = 'no_target'
        return result

    # Calculate achievement and remaining
    achievement_pct = calculate_achievement_percentage(actual_value, target_value)
    remaining = calculate_remaining_target(actual_value, target_value)
    status = determine_achievement_status(achievement_pct)

    # Update result
    result.update({
        'target': float(target_value),
        'achievement_pct': achievement_pct,
        'remaining': remaining,
        'status': status,
        'township': target_def.township,
        'alias': target_def.alias
    })

    return result


def compare_batch_against_targets(
    r_nos: List[int],
    snapshot: DataSnapshot,
    year: int,
    period: str = 'annual'
) -> Dict[int, Dict]:
    """Compare multiple KPIs against their targets.

    Args:
        r_nos: List of KPI R.No identifiers
        snapshot: DataSnapshot with MIS data
        year: Target year
        period: One of 'annual', 'jan-jun', 'jul-dec'

    Returns:
        Dict mapping R.No to comparison result
    """
    results = {}

    for r_no in r_nos:
        results[r_no] = compare_kpi_against_target(
            r_no, snapshot, year, period
        )

    return results


def compare_all_kpis_against_targets(
    snapshot: DataSnapshot,
    year: int,
    period: str = 'annual'
) -> List[Dict]:
    """Compare all implemented KPIs against their targets.

    Args:
        snapshot: DataSnapshot with MIS data
        year: Target year
        period: One of 'annual', 'jan-jun', 'jul-dec'

    Returns:
        List of comparison results
    """
    # Get all implemented KPIs (R.No 1-98)
    # For now, try all 98 and collect those that work
    results = []

    for r_no in range(1, 99):
        comparison = compare_kpi_against_target(r_no, snapshot, year, period)

        # Only include if no error
        if 'error' not in comparison:
            results.append(comparison)

    return results


def generate_target_summary(
    comparisons: List[Dict]
) -> Dict:
    """Generate summary statistics from target comparisons.

    Args:
        comparisons: List of comparison results

    Returns:
        Summary dict with counts and aggregates
    """
    summary = {
        'total_kpis': len(comparisons),
        'with_targets': 0,
        'without_targets': 0,
        'met': 0,
        'exceeded': 0,
        'below': 0,
        'total_actual': 0,
        'total_target': 0,
        'total_remaining': 0,
        'by_category': {}
    }

    for comp in comparisons:
        # Count targets
        if comp.get('target') is not None:
            summary['with_targets'] += 1
        else:
            summary['without_targets'] += 1

        # Count status
        status = comp.get('status', 'unknown')
        if status == 'met':
            summary['met'] += 1
        elif status == 'exceeded':
            summary['exceeded'] += 1
        elif status == 'below':
            summary['below'] += 1

        # Sum values
        if comp.get('actual') is not None:
            summary['total_actual'] += comp['actual']

        if comp.get('target') is not None:
            summary['total_target'] += comp['target']

        if comp.get('remaining') is not None:
            summary['total_remaining'] += comp['remaining']

        # By category
        category = comp.get('category', 'Unknown')
        if category not in summary['by_category']:
            summary['by_category'][category] = {
                'count': 0,
                'met': 0,
                'exceeded': 0,
                'below': 0
            }

        summary['by_category'][category]['count'] += 1

        if status == 'met':
            summary['by_category'][category]['met'] += 1
        elif status == 'exceeded':
            summary['by_category'][category]['exceeded'] += 1
        elif status == 'below':
            summary['by_category'][category]['below'] += 1

    return summary


def filter_comparisons_by_status(
    comparisons: List[Dict],
    status: str
) -> List[Dict]:
    """Filter comparisons by achievement status.

    Args:
        comparisons: List of comparison results
        status: Status to filter by ('met', 'exceeded', 'below', 'no_target')

    Returns:
        Filtered list of comparisons
    """
    return [
        comp for comp in comparisons
        if comp.get('status') == status
    ]


def filter_comparisons_by_category(
    comparisons: List[Dict],
    category: str
) -> List[Dict]:
    """Filter comparisons by KPI category.

    Args:
        comparisons: List of comparison results
        category: Category to filter by (e.g., 'Reach', 'HTS', 'HIV+')

    Returns:
        Filtered list of comparisons
    """
    return [
        comp for comp in comparisons
        if comp.get('category') == category
    ]
