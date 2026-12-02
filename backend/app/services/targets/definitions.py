"""Target definitions and loading.

Loads target data from resources/target.csv and provides access to
year-specific targets with township/alias mappings and Mx-ID relationships.

Per PHASE_05.md WP-05D:
- Year-specific targets (no silent fallback to other years)
- Column mapping: CSV "2026" → internal "total2026" field
- Township/alias mappings and Mx-ID relationships
- Semester/annual/monthly target support
"""

import csv
from typing import Dict, List, Optional
from pathlib import Path
from decimal import Decimal


class TargetDefinition:
    """Single target definition for a KPI."""

    def __init__(
        self,
        r_no: int,
        mx_id: int,
        indicator_name: str,
        year: int,
        annual_target: Optional[Decimal] = None,
        semester1_target: Optional[Decimal] = None,
        semester2_target: Optional[Decimal] = None,
        township: Optional[str] = None,
        alias: Optional[str] = None,
        metadata: Optional[Dict] = None
    ):
        """Initialize target definition.

        Args:
            r_no: KPI R.No identifier
            mx_id: Matrix ID
            indicator_name: Indicator display name
            year: Target year (e.g., 2026)
            annual_target: Annual target value
            semester1_target: Jan-Jun target value
            semester2_target: Jul-Dec target value
            township: Township name
            alias: Township alias
            metadata: Additional metadata
        """
        self.r_no = r_no
        self.mx_id = mx_id
        self.indicator_name = indicator_name
        self.year = year
        self.annual_target = annual_target
        self.semester1_target = semester1_target
        self.semester2_target = semester2_target
        self.township = township
        self.alias = alias
        self.metadata = metadata or {}

    def get_monthly_target(self, semester: int) -> Optional[Decimal]:
        """Get monthly target for a semester.

        Per PHASE_05.md WP-05D: Monthly target = semester target / 6

        Args:
            semester: 1 for Jan-Jun, 2 for Jul-Dec

        Returns:
            Monthly target value or None if semester target not set
        """
        semester_target = (
            self.semester1_target if semester == 1
            else self.semester2_target if semester == 2
            else None
        )

        if semester_target is None:
            return None

        # Monthly = semester / 6
        return semester_target / Decimal('6')

    def to_dict(self) -> Dict:
        """Convert to dictionary representation."""
        return {
            'r_no': self.r_no,
            'mx_id': self.mx_id,
            'indicator_name': self.indicator_name,
            'year': self.year,
            'annual_target': float(self.annual_target) if self.annual_target else None,
            'semester1_target': float(self.semester1_target) if self.semester1_target else None,
            'semester2_target': float(self.semester2_target) if self.semester2_target else None,
            'township': self.township,
            'alias': self.alias,
            'metadata': self.metadata
        }


class TargetRegistry:
    """Registry for target definitions."""

    def __init__(self):
        """Initialize empty registry."""
        self._targets: Dict[int, Dict[int, TargetDefinition]] = {}  # {year: {r_no: TargetDefinition}}

    def register(self, target: TargetDefinition) -> None:
        """Register a target definition.

        Args:
            target: Target definition to register
        """
        year = target.year
        if year not in self._targets:
            self._targets[year] = {}

        self._targets[year][target.r_no] = target

    def get_target(self, r_no: int, year: int) -> Optional[TargetDefinition]:
        """Get target for a specific R.No and year.

        Per PHASE_05.md WP-05D: Year-specific targets (no silent fallback to other years)

        Args:
            r_no: KPI R.No identifier
            year: Target year

        Returns:
            Target definition or None if not found (NO FALLBACK)
        """
        year_targets = self._targets.get(year)
        if not year_targets:
            return None

        return year_targets.get(r_no)

    def get_targets_for_year(self, year: int) -> List[TargetDefinition]:
        """Get all targets for a specific year.

        Args:
            year: Target year

        Returns:
            List of target definitions for that year
        """
        year_targets = self._targets.get(year, {})
        return list(year_targets.values())

    def has_targets_for_year(self, year: int) -> bool:
        """Check if targets exist for a specific year.

        Args:
            year: Target year

        Returns:
            True if targets exist for that year
        """
        return year in self._targets and len(self._targets[year]) > 0


def load_targets_from_csv(csv_path: Path) -> TargetRegistry:
    """Load targets from CSV file.

    Expected CSV structure (based on PHASE_05.md WP-05D specs):
    - r_no: KPI R.No
    - mx_id: Matrix ID
    - indicator_name: Indicator description
    - township: Township name (optional)
    - alias: Township alias (optional)
    - Year columns (e.g., "2026", "2027") for annual targets
    - Semester columns (e.g., "2026_S1", "2026_S2") for semester targets

    Per PHASE_05.md: Column mapping CSV "2026" → internal "total2026" field

    Args:
        csv_path: Path to target CSV file

    Returns:
        TargetRegistry with loaded targets

    Raises:
        FileNotFoundError: If CSV file not found
        ValueError: If CSV structure is invalid
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Target CSV not found: {csv_path}")

    registry = TargetRegistry()

    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        if not reader.fieldnames:
            raise ValueError("Target CSV has no headers")

        # Identify year columns (numeric columns like "2026", "2027")
        year_columns = [
            col for col in reader.fieldnames
            if col.isdigit() and len(col) == 4
        ]

        for row in reader:
            try:
                r_no = int(row['r_no'])
                mx_id = int(row['mx_id'])
                indicator_name = row.get('indicator_name', f'R.No {r_no}')
                township = row.get('township')
                alias = row.get('alias')

                # Process each year column
                for year_col in year_columns:
                    year = int(year_col)
                    annual_value = row.get(year_col)

                    # Skip if no target value for this year
                    if not annual_value or annual_value.strip() == '':
                        continue

                    annual_target = Decimal(annual_value)

                    # Look for semester columns (e.g., "2026_S1", "2026_S2")
                    semester1_col = f"{year_col}_S1"
                    semester2_col = f"{year_col}_S2"

                    semester1_target = None
                    semester2_target = None

                    if semester1_col in row and row[semester1_col]:
                        semester1_target = Decimal(row[semester1_col])

                    if semester2_col in row and row[semester2_col]:
                        semester2_target = Decimal(row[semester2_col])

                    # Create target definition
                    target = TargetDefinition(
                        r_no=r_no,
                        mx_id=mx_id,
                        indicator_name=indicator_name,
                        year=year,
                        annual_target=annual_target,
                        semester1_target=semester1_target,
                        semester2_target=semester2_target,
                        township=township,
                        alias=alias
                    )

                    registry.register(target)

            except (KeyError, ValueError) as e:
                # Skip invalid rows but log warning
                print(f"Warning: Skipping invalid target row: {e}")
                continue

    return registry


# Global registry instance
_global_registry: Optional[TargetRegistry] = None


def get_target_registry() -> TargetRegistry:
    """Get the global target registry.

    Lazy-loads from resources/target.csv on first call.

    Returns:
        Global target registry
    """
    global _global_registry

    if _global_registry is None:
        # Look for target.csv in resources directory
        resources_dir = Path(__file__).parent.parent.parent.parent / 'resources'
        target_csv = resources_dir / 'target.csv'

        if target_csv.exists():
            _global_registry = load_targets_from_csv(target_csv)
        else:
            # Return empty registry if no CSV found
            # (This allows the system to work without targets configured)
            _global_registry = TargetRegistry()

    return _global_registry


def reset_target_registry() -> None:
    """Reset global registry (for testing)."""
    global _global_registry
    _global_registry = None
