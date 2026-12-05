"""Integration tests for Target Services with Clinical KPIs (WP-05D + WP-05A).

Tests target comparisons using actual clinical calculations from WP-05A.

Per PHASE_05.md WP-05D:
- Integration tests with WP-05A clinical results
- Compare against Phase 1 baseline (R.No 1)
- Test all periods (annual, jan-jun, jul-dec)
"""

import pytest
import tempfile
from pathlib import Path
from decimal import Decimal
from app.services.targets import (
    compare_kpi_against_target,
    compare_batch_against_targets,
    generate_target_summary,
    filter_comparisons_by_status,
    filter_comparisons_by_category,
    load_targets_from_csv,
    reset_target_registry
)


@pytest.fixture(scope='module')
def snapshot():
    """Create snapshot with test data (reuses clinical KPI test fixture)."""
    import re
    from pathlib import Path
    from app.repositories.access_ado import ROOT, read_full_pair
    from app.services.data_sources.snapshot import create_snapshot_with_mis

    # Read password from D:\LAN source file (Phase 1 approach)
    source = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
    password = re.search(r'password: "([^"]+)"', source).group(1)

    mis_path = ROOT / '.private/inputs/MY6.accdb'
    lmis_path = ROOT / '.private/inputs/LMY6.accdb'

    if not mis_path.exists():
        pytest.skip(f"Test database not found: {mis_path}")

    if not lmis_path.exists():
        pytest.skip(f"LMIS test database not found: {lmis_path}")

    tables, evidence = read_full_pair(mis_path, lmis_path, password, password)

    return create_snapshot_with_mis(
        version=1,
        mis_data=tables['mis'],
        mis_evidence=evidence['mis']
    )


@pytest.fixture
def sample_targets():
    """Create sample target CSV for testing."""
    # Create targets that align with Phase 1 baseline
    # R.No 1 (PWID Reach): Phase 1 baseline is 885 annual
    # Set target to 900 so we can test below-target scenario
    csv_content = """r_no,mx_id,indicator_name,township,alias,2026,2026_S1,2026_S2
1,1,PWID Reach,Yangon,YGN,900,750,150
2,2,PWID New Reach,Yangon,YGN,300,150,150
3,3,PWUD Reach,Yangon,YGN,200,100,100
"""

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write(csv_content)
        temp_path = Path(f.name)

    return temp_path


@pytest.fixture(autouse=True)
def reset_registry():
    """Reset target registry before/after each test."""
    reset_target_registry()
    yield
    reset_target_registry()


class TestCompareKPIAgainstTarget:
    """Test comparing single KPI against target."""

    def test_compare_r_no_1_annual_with_target(self, snapshot, sample_targets):
        """Test R.No 1 comparison against target (annual).

        Phase 1 baseline: 885
        Target: 900
        Expected achievement: 885 / 900 * 100 = 98.33%
        Expected remaining: 900 - 885 = 15
        """
        # Load targets
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        # Register globally
        from app.services.targets.definitions import _global_registry
        import app.services.targets.definitions as defs
        defs._global_registry = registry

        # Compare
        result = compare_kpi_against_target(
            r_no=1,
            snapshot=snapshot,
            year=2026,
            period='annual'
        )

        assert result['r_no'] == 1
        assert result['actual'] == 885  # Phase 1 baseline
        assert result['target'] == 900.0
        assert result['status'] == 'below'
        assert result['remaining'] == 15.0

        # Check achievement percentage
        achievement = result['achievement_pct']
        assert achievement is not None
        assert 98.0 < achievement < 99.0  # ~98.33%

    def test_compare_r_no_1_jan_jun_with_target(self, snapshot, sample_targets):
        """Test R.No 1 comparison against target (Jan-Jun).

        Phase 1 baseline: 719
        Target: 750
        Expected achievement: 719 / 750 * 100 = 95.87%
        """
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        import app.services.targets.definitions as defs
        defs._global_registry = registry

        result = compare_kpi_against_target(
            r_no=1,
            snapshot=snapshot,
            year=2026,
            period='jan-jun'
        )

        assert result['actual'] == 719  # Phase 1 baseline
        assert result['target'] == 750.0
        assert result['status'] == 'below'

        achievement = result['achievement_pct']
        assert 95.0 < achievement < 96.0

    def test_compare_r_no_1_jul_dec_with_target(self, snapshot, sample_targets):
        """Test R.No 1 comparison against target (Jul-Dec).

        Phase 1 baseline: 166
        Target: 150
        Expected: EXCEEDED (166 > 150)
        Expected achievement: 166 / 150 * 100 = 110.67%
        Expected remaining: 0 (clamped)
        """
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        import app.services.targets.definitions as defs
        defs._global_registry = registry

        result = compare_kpi_against_target(
            r_no=1,
            snapshot=snapshot,
            year=2026,
            period='jul-dec'
        )

        assert result['actual'] == 166  # Phase 1 baseline
        assert result['target'] == 150.0
        assert result['status'] == 'exceeded'
        assert result['remaining'] == 0.0  # Clamped to zero

        achievement = result['achievement_pct']
        assert achievement > 110.0  # ~110.67%

    def test_compare_kpi_without_target(self, snapshot):
        """Test comparison when no target is defined."""
        # Set empty registry (no targets loaded)
        from app.services.targets.definitions import TargetRegistry
        import app.services.targets.definitions as defs
        defs._global_registry = TargetRegistry()  # Empty registry

        result = compare_kpi_against_target(
            r_no=1,
            snapshot=snapshot,
            year=2026,
            period='annual'
        )

        assert result['r_no'] == 1
        assert result['actual'] == 885  # Still calculates actual
        assert result['target'] is None
        assert result['status'] == 'no_target'
        assert result['achievement_pct'] is None
        assert result['remaining'] is None

    def test_compare_wrong_year_no_fallback(self, snapshot, sample_targets):
        """Test that wrong year does NOT fall back to available year.

        Per PHASE_05.md WP-05D: Year-specific targets (no silent fallback)
        """
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        import app.services.targets.definitions as defs
        defs._global_registry = registry

        # Targets are for 2026, but we request 2027
        result = compare_kpi_against_target(
            r_no=1,
            snapshot=snapshot,
            year=2027,  # Wrong year
            period='annual'
        )

        # Should have no target (no fallback to 2026)
        # Actual will be 0 because test data is from 2026, not 2027
        assert result['target'] is None
        assert result['status'] == 'no_target'
        # The key point: target is None (no fallback), regardless of actual value


class TestCompareBatchAgainstTargets:
    """Test batch comparison."""

    def test_compare_multiple_kpis(self, snapshot, sample_targets):
        """Test comparing multiple KPIs in batch."""
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        import app.services.targets.definitions as defs
        defs._global_registry = registry

        results = compare_batch_against_targets(
            r_nos=[1, 2, 3],
            snapshot=snapshot,
            year=2026,
            period='annual'
        )

        assert len(results) == 3
        assert 1 in results
        assert 2 in results
        assert 3 in results

        # R.No 1 should have actual value
        assert results[1]['actual'] == 885


class TestGenerateTargetSummary:
    """Test target summary generation."""

    def test_summary_with_mixed_statuses(self, snapshot, sample_targets):
        """Test generating summary with mixed achievement statuses."""
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        import app.services.targets.definitions as defs
        defs._global_registry = registry

        # Compare batch
        results = compare_batch_against_targets(
            r_nos=[1, 2, 3],
            snapshot=snapshot,
            year=2026,
            period='annual'
        )

        # Convert to list for summary
        comparisons = list(results.values())

        summary = generate_target_summary(comparisons)

        assert summary['total_kpis'] == 3
        assert summary['with_targets'] > 0
        assert 'by_category' in summary


class TestFilterComparisons:
    """Test filtering comparison results."""

    def test_filter_by_status_below(self, snapshot, sample_targets):
        """Test filtering comparisons by 'below' status."""
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        import app.services.targets.definitions as defs
        defs._global_registry = registry

        results = compare_batch_against_targets(
            r_nos=[1, 2, 3],
            snapshot=snapshot,
            year=2026,
            period='annual'
        )

        comparisons = list(results.values())
        below_target = filter_comparisons_by_status(comparisons, 'below')

        # Should have at least R.No 1 (885 vs 900)
        assert len(below_target) > 0

    def test_filter_by_category(self, snapshot, sample_targets):
        """Test filtering comparisons by category."""
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        import app.services.targets.definitions as defs
        defs._global_registry = registry

        results = compare_batch_against_targets(
            r_nos=[1, 2, 3],
            snapshot=snapshot,
            year=2026,
            period='annual'
        )

        comparisons = list(results.values())
        reach_kpis = filter_comparisons_by_category(comparisons, 'Reach')

        # R.No 1, 3 are Reach category
        assert len(reach_kpis) >= 1


class TestTownshipAndAliasMapping:
    """Test township/alias mapping in comparisons."""

    def test_comparison_includes_township_data(self, snapshot, sample_targets):
        """Test that comparison includes township and alias from target."""
        from app.services.targets.definitions import load_targets_from_csv
        registry = load_targets_from_csv(sample_targets)

        import app.services.targets.definitions as defs
        defs._global_registry = registry

        result = compare_kpi_against_target(
            r_no=1,
            snapshot=snapshot,
            year=2026,
            period='annual'
        )

        assert result['township'] == 'Yangon'
        assert result['alias'] == 'YGN'
        assert result['mx_id'] == 1
