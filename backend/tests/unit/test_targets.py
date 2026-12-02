"""Unit tests for Target Services (WP-05D).

Tests target definitions, comparisons, achievement calculations,
and remaining target calculations.

Per PHASE_05.md WP-05D:
- Year-specific targets (no silent fallback)
- Achievement: actual / target × 100 (can exceed 100%)
- Remaining: max(0, target - actual) (never negative)
- Monthly target: semester target / 6
- 20+ unit tests required
"""

import pytest
import tempfile
from pathlib import Path
from decimal import Decimal
from app.services.targets import (
    TargetDefinition,
    TargetRegistry,
    load_targets_from_csv,
    calculate_achievement_percentage,
    calculate_remaining_target,
    get_period_target,
    determine_achievement_status,
    reset_target_registry
)


class TestTargetDefinition:
    """Test TargetDefinition class."""

    def test_create_target_definition(self):
        """Test creating a target definition."""
        target = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500'),
            semester1_target=Decimal('250'),
            semester2_target=Decimal('250'),
            township="Township A",
            alias="Alias A"
        )

        assert target.r_no == 1
        assert target.mx_id == 1
        assert target.year == 2026
        assert target.annual_target == Decimal('500')
        assert target.semester1_target == Decimal('250')
        assert target.semester2_target == Decimal('250')

    def test_monthly_target_semester_1(self):
        """Test monthly target calculation for semester 1 (Jan-Jun).

        Per PHASE_05.md WP-05D: Monthly target = semester target / 6
        """
        target = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            semester1_target=Decimal('300'),
            semester2_target=Decimal('200')
        )

        monthly = target.get_monthly_target(semester=1)

        # 300 / 6 = 50
        assert monthly == Decimal('50')

    def test_monthly_target_semester_2(self):
        """Test monthly target calculation for semester 2 (Jul-Dec).

        Per PHASE_05.md WP-05D: Monthly target = semester target / 6
        """
        target = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            semester1_target=Decimal('300'),
            semester2_target=Decimal('180')
        )

        monthly = target.get_monthly_target(semester=2)

        # 180 / 6 = 30
        assert monthly == Decimal('30')

    def test_monthly_target_no_semester_target(self):
        """Test monthly target when semester target not set."""
        target = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500')
        )

        monthly = target.get_monthly_target(semester=1)

        # No semester target, should return None
        assert monthly is None

    def test_to_dict(self):
        """Test converting target to dictionary."""
        target = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500')
        )

        result = target.to_dict()

        assert result['r_no'] == 1
        assert result['mx_id'] == 1
        assert result['year'] == 2026
        assert result['annual_target'] == 500.0


class TestTargetRegistry:
    """Test TargetRegistry class."""

    def test_register_and_get_target(self):
        """Test registering and retrieving targets."""
        registry = TargetRegistry()

        target = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500')
        )

        registry.register(target)

        retrieved = registry.get_target(r_no=1, year=2026)

        assert retrieved is not None
        assert retrieved.r_no == 1
        assert retrieved.year == 2026

    def test_year_specific_no_fallback(self):
        """Test year-specific targets with NO silent fallback.

        Per PHASE_05.md WP-05D: Year-specific targets (no silent fallback to other years)
        """
        registry = TargetRegistry()

        # Register target for 2026
        target_2026 = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500')
        )
        registry.register(target_2026)

        # Try to get target for 2027 - should return None (NO FALLBACK)
        target_2027 = registry.get_target(r_no=1, year=2027)

        assert target_2027 is None, "Must not fall back to other years"

    def test_multiple_years_same_r_no(self):
        """Test storing targets for same R.No but different years."""
        registry = TargetRegistry()

        target_2026 = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500')
        )

        target_2027 = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2027,
            annual_target=Decimal('600')
        )

        registry.register(target_2026)
        registry.register(target_2027)

        retrieved_2026 = registry.get_target(r_no=1, year=2026)
        retrieved_2027 = registry.get_target(r_no=1, year=2027)

        assert retrieved_2026.annual_target == Decimal('500')
        assert retrieved_2027.annual_target == Decimal('600')

    def test_get_targets_for_year(self):
        """Test getting all targets for a specific year."""
        registry = TargetRegistry()

        for r_no in [1, 2, 3]:
            target = TargetDefinition(
                r_no=r_no,
                mx_id=r_no,
                indicator_name=f"KPI {r_no}",
                year=2026,
                annual_target=Decimal('100')
            )
            registry.register(target)

        targets_2026 = registry.get_targets_for_year(2026)

        assert len(targets_2026) == 3
        assert all(t.year == 2026 for t in targets_2026)

    def test_has_targets_for_year(self):
        """Test checking if targets exist for a year."""
        registry = TargetRegistry()

        target = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500')
        )
        registry.register(target)

        assert registry.has_targets_for_year(2026) is True
        assert registry.has_targets_for_year(2027) is False


class TestLoadTargetsFromCSV:
    """Test loading targets from CSV."""

    def test_load_valid_csv(self):
        """Test loading targets from a valid CSV file."""
        # Create temporary CSV
        csv_content = """r_no,mx_id,indicator_name,township,alias,2026,2026_S1,2026_S2
1,1,PWID Reach,Township A,Alias A,500,250,250
2,2,PWID New Reach,Township B,Alias B,300,150,150
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(csv_content)
            temp_path = Path(f.name)

        try:
            registry = load_targets_from_csv(temp_path)

            # Check R.No 1
            target_1 = registry.get_target(r_no=1, year=2026)
            assert target_1 is not None
            assert target_1.annual_target == Decimal('500')
            assert target_1.semester1_target == Decimal('250')
            assert target_1.semester2_target == Decimal('250')
            assert target_1.township == "Township A"

            # Check R.No 2
            target_2 = registry.get_target(r_no=2, year=2026)
            assert target_2 is not None
            assert target_2.annual_target == Decimal('300')

        finally:
            temp_path.unlink()

    def test_load_multiple_years(self):
        """Test loading targets for multiple years."""
        csv_content = """r_no,mx_id,indicator_name,2026,2027
1,1,PWID Reach,500,600
2,2,PWID New Reach,300,350
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(csv_content)
            temp_path = Path(f.name)

        try:
            registry = load_targets_from_csv(temp_path)

            # Check 2026
            target_2026 = registry.get_target(r_no=1, year=2026)
            assert target_2026.annual_target == Decimal('500')

            # Check 2027
            target_2027 = registry.get_target(r_no=1, year=2027)
            assert target_2027.annual_target == Decimal('600')

        finally:
            temp_path.unlink()

    def test_load_csv_file_not_found(self):
        """Test loading from non-existent file."""
        with pytest.raises(FileNotFoundError):
            load_targets_from_csv(Path("/nonexistent/target.csv"))


class TestAchievementPercentage:
    """Test achievement percentage calculation."""

    def test_achievement_met_exactly(self):
        """Test achievement when actual equals target (100%).

        Per PHASE_05.md WP-05D: actual / target × 100
        """
        achievement = calculate_achievement_percentage(
            actual=500,
            target=Decimal('500')
        )

        assert achievement == 100.0

    def test_achievement_exceeded(self):
        """Test achievement when actual exceeds target (>100%).

        Per PHASE_05.md WP-05D: values may exceed 100%
        """
        achievement = calculate_achievement_percentage(
            actual=600,
            target=Decimal('500')
        )

        assert achievement == 120.0

    def test_achievement_below(self):
        """Test achievement when actual is below target (<100%)."""
        achievement = calculate_achievement_percentage(
            actual=400,
            target=Decimal('500')
        )

        assert achievement == 80.0

    def test_achievement_zero_actual(self):
        """Test achievement when actual is zero."""
        achievement = calculate_achievement_percentage(
            actual=0,
            target=Decimal('500')
        )

        assert achievement == 0.0

    def test_achievement_zero_target_zero_actual(self):
        """Test achievement when both target and actual are zero."""
        achievement = calculate_achievement_percentage(
            actual=0,
            target=Decimal('0')
        )

        # If target is 0 and actual is also 0, consider it 100% achieved
        assert achievement == 100.0

    def test_achievement_zero_target_nonzero_actual(self):
        """Test achievement when target is zero but actual is not."""
        achievement = calculate_achievement_percentage(
            actual=100,
            target=Decimal('0')
        )

        # Undefined case - cannot divide by zero
        assert achievement is None

    def test_achievement_none_values(self):
        """Test achievement with None values."""
        assert calculate_achievement_percentage(None, Decimal('500')) is None
        assert calculate_achievement_percentage(500, None) is None


class TestRemainingTarget:
    """Test remaining target calculation."""

    def test_remaining_positive(self):
        """Test remaining when actual is below target.

        Per PHASE_05.md WP-05D: target - actual
        """
        remaining = calculate_remaining_target(
            actual=400,
            target=Decimal('500')
        )

        assert remaining == 100.0

    def test_remaining_zero_when_met(self):
        """Test remaining is zero when target is met exactly."""
        remaining = calculate_remaining_target(
            actual=500,
            target=Decimal('500')
        )

        assert remaining == 0.0

    def test_remaining_clamped_when_exceeded(self):
        """Test remaining is clamped to zero when target exceeded.

        Per PHASE_05.md WP-05D: clamped to zero (never negative)
        """
        remaining = calculate_remaining_target(
            actual=600,
            target=Decimal('500')
        )

        assert remaining == 0.0, "Remaining must never be negative"

    def test_remaining_none_values(self):
        """Test remaining with None values."""
        assert calculate_remaining_target(None, Decimal('500')) is None
        assert calculate_remaining_target(500, None) is None


class TestGetPeriodTarget:
    """Test getting target for specific periods."""

    def test_get_annual_target(self):
        """Test getting annual target."""
        target_def = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500'),
            semester1_target=Decimal('250'),
            semester2_target=Decimal('250')
        )

        result = get_period_target(target_def, 'annual')
        assert result == Decimal('500')

    def test_get_jan_jun_target(self):
        """Test getting Jan-Jun (semester 1) target."""
        target_def = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500'),
            semester1_target=Decimal('250'),
            semester2_target=Decimal('250')
        )

        result = get_period_target(target_def, 'jan-jun')
        assert result == Decimal('250')

    def test_get_jul_dec_target(self):
        """Test getting Jul-Dec (semester 2) target."""
        target_def = TargetDefinition(
            r_no=1,
            mx_id=1,
            indicator_name="PWID Reach",
            year=2026,
            annual_target=Decimal('500'),
            semester1_target=Decimal('250'),
            semester2_target=Decimal('250')
        )

        result = get_period_target(target_def, 'jul-dec')
        assert result == Decimal('250')


class TestDetermineAchievementStatus:
    """Test achievement status determination."""

    def test_status_met(self):
        """Test status when target is met exactly."""
        status = determine_achievement_status(100.0)
        assert status == 'met'

    def test_status_exceeded(self):
        """Test status when target is exceeded."""
        status = determine_achievement_status(120.0)
        assert status == 'exceeded'

    def test_status_below(self):
        """Test status when below target."""
        status = determine_achievement_status(80.0)
        assert status == 'below'

    def test_status_unknown(self):
        """Test status when achievement is None."""
        status = determine_achievement_status(None)
        assert status == 'unknown'


# Cleanup after tests
@pytest.fixture(autouse=True)
def reset_registry():
    """Reset target registry before/after each test."""
    reset_target_registry()
    yield
    reset_target_registry()
