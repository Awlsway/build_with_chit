# Target Services (WP-05D)

Target management system for comparing clinical KPI results against targets and calculating achievement percentages.

## Overview

The Target Services module provides:

- **Target Definitions**: Load and manage year-specific targets from CSV
- **Comparisons**: Compare actual clinical results against targets
- **Achievement Calculations**: Calculate achievement percentages (actual / target × 100)
- **Remaining Calculations**: Calculate remaining targets (clamped to zero)
- **Township/Alias Mappings**: Support for geographic and matrix ID relationships
- **Period Support**: Annual, semester (Jan-Jun, Jul-Dec), and monthly targets

## Key Features

### Year-Specific Targets (No Fallback)

Per PHASE_05.md WP-05D specification, targets are **strictly year-specific** with **no silent fallback** to other years.

```python
from app.services.targets import get_target_registry

registry = get_target_registry()

# Get target for 2026 - returns target if available
target_2026 = registry.get_target(r_no=1, year=2026)

# Get target for 2027 - returns None if not defined (NO FALLBACK)
target_2027 = registry.get_target(r_no=1, year=2027)  # None
```

### Achievement Calculation

Achievement percentage can exceed 100% when actual exceeds target:

```python
from app.services.targets import calculate_achievement_percentage
from decimal import Decimal

# Target met exactly
achievement = calculate_achievement_percentage(500, Decimal('500'))
# Result: 100.0

# Target exceeded
achievement = calculate_achievement_percentage(600, Decimal('500'))
# Result: 120.0

# Below target
achievement = calculate_achievement_percentage(400, Decimal('500'))
# Result: 80.0
```

### Remaining Target Calculation

Remaining target is clamped to zero (never negative):

```python
from app.services.targets import calculate_remaining_target
from decimal import Decimal

# Below target
remaining = calculate_remaining_target(400, Decimal('500'))
# Result: 100.0

# Target exceeded - clamped to zero
remaining = calculate_remaining_target(600, Decimal('500'))
# Result: 0.0 (never negative)
```

## Usage

### Compare Single KPI Against Target

```python
from app.services.targets import compare_kpi_against_target
from app.services.data_sources.snapshot import DataSnapshot

# Assume we have a snapshot with MIS data
result = compare_kpi_against_target(
    r_no=1,
    snapshot=snapshot,
    year=2026,
    period='annual'
)

print(f"KPI: {result['kpi_name']}")
print(f"Actual: {result['actual']}")
print(f"Target: {result['target']}")
print(f"Achievement: {result['achievement_pct']:.2f}%")
print(f"Remaining: {result['remaining']}")
print(f"Status: {result['status']}")
```

### Compare Multiple KPIs (Batch)

```python
from app.services.targets import compare_batch_against_targets

results = compare_batch_against_targets(
    r_nos=[1, 2, 3, 4, 5],
    snapshot=snapshot,
    year=2026,
    period='annual'
)

for r_no, comparison in results.items():
    print(f"R.No {r_no}: {comparison['status']}")
```

### Generate Summary Report

```python
from app.services.targets import (
    compare_all_kpis_against_targets,
    generate_target_summary
)

# Compare all KPIs
comparisons = compare_all_kpis_against_targets(
    snapshot=snapshot,
    year=2026,
    period='annual'
)

# Generate summary
summary = generate_target_summary(comparisons)

print(f"Total KPIs: {summary['total_kpis']}")
print(f"With Targets: {summary['with_targets']}")
print(f"Met: {summary['met']}")
print(f"Exceeded: {summary['exceeded']}")
print(f"Below: {summary['below']}")
```

### Filter Comparisons

```python
from app.services.targets import (
    filter_comparisons_by_status,
    filter_comparisons_by_category
)

# Filter by status
below_target = filter_comparisons_by_status(comparisons, 'below')
exceeded_target = filter_comparisons_by_status(comparisons, 'exceeded')

# Filter by category
reach_kpis = filter_comparisons_by_category(comparisons, 'Reach')
hts_kpis = filter_comparisons_by_category(comparisons, 'HTS')
```

## Target CSV Format

Place target definitions in `backend/resources/target.csv`:

```csv
r_no,mx_id,indicator_name,township,alias,2026,2026_S1,2026_S2,2027,2027_S1,2027_S2
1,1,PWID Reach,Yangon,YGN,500,250,250,600,300,300
2,2,PWID New Reach,Yangon,YGN,300,150,150,350,175,175
3,3,PWUD Reach,Mandalay,MDY,200,100,100,250,125,125
```

### CSV Columns

- `r_no`: KPI R.No identifier (1-98)
- `mx_id`: Matrix ID
- `indicator_name`: Indicator display name
- `township`: Township name (optional)
- `alias`: Township alias (optional)
- Year columns (e.g., `2026`, `2027`): Annual targets
- Semester columns (e.g., `2026_S1`, `2026_S2`): Semester-specific targets
  - `2026_S1`: Jan-Jun 2026 target
  - `2026_S2`: Jul-Dec 2026 target

### Column Mapping

Per PHASE_05.md specification:
- CSV column `"2026"` → internal field `total2026` (annual target)
- CSV column `"2026_S1"` → internal field `semester1_target`
- CSV column `"2026_S2"` → internal field `semester2_target`

## Monthly Targets

Monthly targets are calculated from semester targets:

**Monthly Target = Semester Target ÷ 6**

```python
from app.services.targets import TargetDefinition
from decimal import Decimal

target = TargetDefinition(
    r_no=1,
    mx_id=1,
    indicator_name="PWID Reach",
    year=2026,
    semester1_target=Decimal('300')
)

# Calculate monthly target for Jan-Jun
monthly = target.get_monthly_target(semester=1)
# Result: Decimal('50')  (300 / 6)
```

## Comparison Result Structure

Each comparison returns a dictionary with:

```python
{
    'r_no': 1,
    'kpi_name': 'PWID Reach',
    'category': 'Reach',
    'year': 2026,
    'period': 'annual',
    'actual': 885,              # Actual value from clinical calculation
    'target': 900.0,            # Target value
    'achievement_pct': 98.33,   # Achievement percentage (can exceed 100%)
    'remaining': 15.0,          # Remaining target (never negative)
    'status': 'below',          # 'exceeded', 'met', 'below', or 'no_target'
    'township': 'Yangon',       # Township mapping
    'alias': 'YGN',             # Township alias
    'mx_id': 1                  # Matrix ID
}
```

## Achievement Status

Status is determined from achievement percentage:

- `'exceeded'`: Achievement > 100%
- `'met'`: Achievement = 100%
- `'below'`: Achievement < 100%
- `'no_target'`: No target defined for this KPI/year/period
- `'unknown'`: Achievement could not be calculated

## Integration with Clinical Services

Target services integrate seamlessly with WP-05A Clinical Services:

```python
from app.services.clinical import calculate_kpi
from app.services.targets import compare_kpi_against_target

# Option 1: Use comparison function (calculates clinical + compares)
result = compare_kpi_against_target(r_no=1, snapshot=snapshot, year=2026)

# Option 2: Calculate clinical separately, then compare manually
clinical_result = calculate_kpi(1, snapshot, period='annual', year=2026)
actual_value = clinical_result['value']
# ... then compare against target ...
```

## Testing

The module includes comprehensive test coverage:

- **31 unit tests**: Test definitions, calculations, and helpers
- **10 integration tests**: Test with actual WP-05A clinical results
- **Total: 41 tests** ✅ (exceeds 20+ requirement)

Run tests:

```bash
# Unit tests
pytest backend/tests/unit/test_targets.py -v

# Integration tests
pytest backend/tests/integration/test_targets_integration.py -v

# All target tests
pytest backend/tests -k "target" -v
```

## API Integration (Future - WP-05F)

Target data will be exposed through the API in WP-05F:

```python
# GET /api/data endpoint will include target comparisons
{
    "clinical": { ... },
    "targets": {
        "comparisons": [ ... ],
        "summary": { ... }
    }
}
```

## Error Handling

The module handles various edge cases:

- **No target defined**: Returns `status='no_target'`, allows actual calculation
- **Zero target**: Returns `achievement=None` for nonzero actual (division by zero)
- **Missing data**: Returns `None` for calculations that cannot be performed
- **Invalid year**: No fallback, returns `None` (year-specific)

## Dependencies

- **WP-05A Clinical Services**: For actual KPI calculations
- **WP-04 Data Sources**: For DataSnapshot and MIS data access
- **Python Decimal**: For precise target value handling

## Best Practices

1. **Year-Specific Targets**: Always define targets for each year explicitly
2. **Semester Targets**: Define semester targets when monthly reporting is needed
3. **Township Mappings**: Include township/alias data for geographic analysis
4. **CSV Maintenance**: Keep target CSV updated for each reporting year
5. **Testing**: Verify targets against clinical results before deployment

## See Also

- PHASE_05.md: WP-05D specifications
- WP-05A Clinical Services: Source of actual values
- WP-05F Integration: API exposure (future work)
