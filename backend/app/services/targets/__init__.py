"""Target services - compare clinical results against targets.

Main entry point for target comparisons, achievement calculations,
and remaining target calculations.

Per PHASE_05.md WP-05D:
- Year-specific targets (no silent fallback)
- Achievement calculation: actual / target × 100
- Remaining calculation: max(0, target - actual)
- Township/alias mappings and Mx-ID relationships
"""

from .definitions import (
    TargetDefinition,
    TargetRegistry,
    load_targets_from_csv,
    get_target_registry,
    reset_target_registry
)

from .comparisons import (
    compare_kpi_against_target,
    compare_batch_against_targets,
    compare_all_kpis_against_targets,
    generate_target_summary,
    filter_comparisons_by_status,
    filter_comparisons_by_category
)

from .helpers import (
    calculate_achievement_percentage,
    calculate_remaining_target,
    get_period_target,
    determine_achievement_status
)

__all__ = [
    # Definitions
    'TargetDefinition',
    'TargetRegistry',
    'load_targets_from_csv',
    'get_target_registry',
    'reset_target_registry',
    # Comparisons
    'compare_kpi_against_target',
    'compare_batch_against_targets',
    'compare_all_kpis_against_targets',
    'generate_target_summary',
    'filter_comparisons_by_status',
    'filter_comparisons_by_category',
    # Helpers
    'calculate_achievement_percentage',
    'calculate_remaining_target',
    'get_period_target',
    'determine_achievement_status',
]
