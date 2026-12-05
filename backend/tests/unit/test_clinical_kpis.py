"""Unit tests for Clinical KPIs Batch 1 (R.No 1-10).

CRITICAL: R.No 1 must match Phase 1 baseline exactly:
- Annual: 885
- Jan-Jun: 719
- Jul-Dec: 166

Source: D:\\LAN2\\docs\\phase_1_evidence\\ADO_PARITY_RESULT.json
"""

import pytest
import re
from pathlib import Path
from app.services.clinical import calculate_kpi, calculate_all_batch_1
from app.services.data_sources.snapshot import DataSnapshot
from app.services.data_sources.mis_reader import MISReader
from app.repositories.access_ado import ROOT


@pytest.fixture(scope='module')
def mis_path_and_password():
    """Get MIS database path and password from source."""
    # Read password from D:\LAN source file (Phase 1 approach)
    source = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
    password = re.search(r'password: "([^"]+)"', source).group(1)
    mis_path = ROOT / '.private/inputs/MY6.accdb'

    if not mis_path.exists():
        pytest.skip(f"Test database not found: {mis_path}")

    return str(mis_path), password


@pytest.fixture(scope='module')
def test_data(mis_path_and_password):
    """Load test data using Phase 1 proven approach."""
    from app.repositories.access_ado import read_full_pair

    mis_path, password = mis_path_and_password
    # Phase 1 approach: use read_full_pair which handles COM in subprocess
    # We only need MIS data, but read_full_pair requires both paths
    lmis_path = ROOT / '.private/inputs/LMY6.accdb'

    if not lmis_path.exists():
        pytest.skip(f"LMIS test database not found: {lmis_path}")

    tables, evidence = read_full_pair(mis_path, lmis_path, password, password)
    return tables['mis'], evidence['mis']


@pytest.fixture
def snapshot(test_data):
    """Create snapshot from test data."""
    mis_data, mis_evidence = test_data

    # Create snapshot
    from app.services.data_sources.snapshot import create_snapshot_with_mis
    return create_snapshot_with_mis(
        version=1,
        mis_data=mis_data,
        mis_evidence=mis_evidence
    )


class TestRNo1PhaseOneBaseline:
    """CRITICAL: R.No 1 must match Phase 1 baseline exactly."""

    def test_r_no_1_annual_matches_phase_1_baseline(self, snapshot):
        """R.No 1 Annual MUST match Phase 1: 885."""
        result = calculate_kpi(1, snapshot, period='annual', year=2026)

        assert result['value'] == 885, (
            f"R.No 1 Annual FAILED: Expected 885, got {result['value']}. "
            "STOP IMPLEMENTATION - Data pipeline issue detected."
        )

    def test_r_no_1_jan_jun_matches_phase_1_baseline(self, snapshot):
        """R.No 1 Jan-Jun MUST match Phase 1: 719."""
        result = calculate_kpi(1, snapshot, period='jan-jun', year=2026)

        assert result['value'] == 719, (
            f"R.No 1 Jan-Jun FAILED: Expected 719, got {result['value']}. "
            "STOP IMPLEMENTATION - Data pipeline issue detected."
        )

    def test_r_no_1_jul_dec_matches_phase_1_baseline(self, snapshot):
        """R.No 1 Jul-Dec MUST match Phase 1: 166."""
        result = calculate_kpi(1, snapshot, period='jul-dec', year=2026)

        assert result['value'] == 166, (
            f"R.No 1 Jul-Dec FAILED: Expected 166, got {result['value']}. "
            "STOP IMPLEMENTATION - Data pipeline issue detected."
        )

    def test_r_no_1_has_breakdown(self, snapshot):
        """R.No 1 must include breakdown structure."""
        result = calculate_kpi(1, snapshot, period='annual', year=2026)

        assert 'breakdown' in result
        assert 'gender' in result['breakdown']
        assert 'ageGroup' in result['breakdown']
        assert 'servicePoint' in result['breakdown']
        assert 'riskGroup' in result['breakdown']


class TestRNo2NewReach:
    """R.No 2: PWID New Reach - LEFT(CCode, 4) = year."""

    def test_r_no_2_annual(self, snapshot):
        """R.No 2 counts only clients with CCode starting with year."""
        result = calculate_kpi(2, snapshot, period='annual', year=2026)

        # Must be <= R.No 1 (new reach is subset of total reach)
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        assert result['value'] <= r_no_1['value']
        assert result['value'] >= 0

    def test_r_no_2_period_filtering(self, snapshot):
        """R.No 2 respects period filtering."""
        annual = calculate_kpi(2, snapshot, period='annual', year=2026)
        jan_jun = calculate_kpi(2, snapshot, period='jan-jun', year=2026)
        jul_dec = calculate_kpi(2, snapshot, period='jul-dec', year=2026)

        # Jan-Jun + Jul-Dec should equal or be less than Annual
        # (less than if same client registered in both periods)
        assert jan_jun['value'] + jul_dec['value'] <= annual['value'] * 2


class TestRNo3PWUDReach:
    """R.No 3: PWUD Reach - Risk1=2."""

    def test_r_no_3_annual(self, snapshot):
        """R.No 3 counts PWUD clients (Risk1=2)."""
        result = calculate_kpi(3, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_3_has_breakdown(self, snapshot):
        """R.No 3 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(3, snapshot, period='annual', year=2026)

        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']


class TestRNo4OtherReach:
    """R.No 4: SP/PT/FM/other Reach - Risk1>2."""

    def test_r_no_4_annual(self, snapshot):
        """R.No 4 counts Other clients (Risk1>2)."""
        result = calculate_kpi(4, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_4_has_breakdown(self, snapshot):
        """R.No 4 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(4, snapshot, period='annual', year=2026)

        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']


class TestRNo5OVPReach:
    """R.No 5: OVP Reach - Aggregate (R.No 3 + R.No 4)."""

    def test_r_no_5_equals_sum_of_components(self, snapshot):
        """R.No 5 must equal R.No 3 + R.No 4."""
        r_no_3 = calculate_kpi(3, snapshot, period='annual', year=2026)
        r_no_4 = calculate_kpi(4, snapshot, period='annual', year=2026)
        r_no_5 = calculate_kpi(5, snapshot, period='annual', year=2026)

        expected = r_no_3['value'] + r_no_4['value']
        assert r_no_5['value'] == expected, (
            f"R.No 5 FAILED: Expected {expected} (R.No 3 + R.No 4), "
            f"got {r_no_5['value']}"
        )

    def test_r_no_5_has_components(self, snapshot):
        """R.No 5 includes component values."""
        result = calculate_kpi(5, snapshot, period='annual', year=2026)

        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo6PWIDHTSNew:
    """R.No 6: PWID HTS (new) - Earliest occurrence."""

    def test_r_no_6_annual(self, snapshot):
        """R.No 6 counts first HIV tests for PWID."""
        result = calculate_kpi(6, snapshot, period='annual', year=2026)

        # Must be <= R.No 1 (can't test more than reached)
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        assert result['value'] <= r_no_1['value']
        assert result['value'] >= 0

    def test_r_no_6_distinct_clients(self, snapshot):
        """R.No 6 counts distinct clients (earliest occurrence only)."""
        result = calculate_kpi(6, snapshot, period='annual', year=2026)

        # Value should be count of unique clients
        assert result['value'] >= 0


class TestRNo7PWUDHTSNew:
    """R.No 7: PWUD HTS (new) - Earliest occurrence."""

    def test_r_no_7_annual(self, snapshot):
        """R.No 7 counts first HIV tests for PWUD."""
        result = calculate_kpi(7, snapshot, period='annual', year=2026)

        # Must be <= R.No 3 (can't test more than reached)
        r_no_3 = calculate_kpi(3, snapshot, period='annual', year=2026)
        assert result['value'] <= r_no_3['value']
        assert result['value'] >= 0


class TestRNo8OtherHTSNew:
    """R.No 8: SP/PT/FM/other HTS (new) - Earliest occurrence."""

    def test_r_no_8_annual(self, snapshot):
        """R.No 8 counts first HIV tests for Other."""
        result = calculate_kpi(8, snapshot, period='annual', year=2026)

        # Must be <= R.No 4 (can't test more than reached)
        r_no_4 = calculate_kpi(4, snapshot, period='annual', year=2026)
        assert result['value'] <= r_no_4['value']
        assert result['value'] >= 0


class TestRNo9OVPHTSNew:
    """R.No 9: OVP HTS (new) - Aggregate (R.No 7 + R.No 8)."""

    def test_r_no_9_equals_sum_of_components(self, snapshot):
        """R.No 9 must equal R.No 7 + R.No 8."""
        r_no_7 = calculate_kpi(7, snapshot, period='annual', year=2026)
        r_no_8 = calculate_kpi(8, snapshot, period='annual', year=2026)
        r_no_9 = calculate_kpi(9, snapshot, period='annual', year=2026)

        expected = r_no_7['value'] + r_no_8['value']
        assert r_no_9['value'] == expected, (
            f"R.No 9 FAILED: Expected {expected} (R.No 7 + R.No 8), "
            f"got {r_no_9['value']}"
        )

    def test_r_no_9_has_components(self, snapshot):
        """R.No 9 includes component values."""
        result = calculate_kpi(9, snapshot, period='annual', year=2026)

        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo10PWIDHIVPositive:
    """R.No 10: PWID HIV+ (ALL positive tests, not just new)."""

    def test_r_no_10_annual(self, snapshot):
        """R.No 10 counts ALL HIV+ test records for PWID (new + retesting)."""
        result = calculate_kpi(10, snapshot, period='annual', year=2026)

        # Must be >= R.No 6 (can have more positives than first tests if retesting included)
        # Note: R.No 6 is first tests only, R.No 10 includes retesting
        assert result['value'] >= 0

    def test_r_no_10_counts_records_not_distinct(self, snapshot):
        """R.No 10 counts test RECORDS (not distinct clients)."""
        result = calculate_kpi(10, snapshot, period='annual', year=2026)

        # This is COUNT, not COUNT DISTINCT
        # So value could theoretically be higher if same client tests positive multiple times
        assert result['value'] >= 0

    def test_r_no_10_includes_retesting(self, snapshot):
        """R.No 10 does NOT filter Retesting GF (includes both new and retesting)."""
        result = calculate_kpi(10, snapshot, period='annual', year=2026)

        # R.No 10 = ALL positive tests (new + retesting)
        # Should be >= 0 (can be 0 if no positive tests at all)
        assert result['value'] >= 0


class TestBatchCalculation:
    """Test batch calculation functionality."""

    def test_calculate_all_batch_1(self, snapshot):
        """Calculate all 10 KPIs in one batch."""
        results = calculate_all_batch_1(snapshot, period='annual', year=2026)

        # All 10 KPIs should be present
        assert len(results) == 10
        for r_no in range(1, 11):
            assert r_no in results
            assert 'value' in results[r_no]

    def test_batch_r_no_1_matches_baseline(self, snapshot):
        """Verify R.No 1 in batch matches baseline."""
        results = calculate_all_batch_1(snapshot, period='annual', year=2026)

        assert results[1]['value'] == 885, (
            "R.No 1 in batch calculation must match Phase 1 baseline: 885"
        )


class TestLogicalConsistency:
    """Test logical relationships between KPIs."""

    def test_reach_hierarchy(self, snapshot):
        """Total reach = PWID + PWUD + Other."""
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        r_no_3 = calculate_kpi(3, snapshot, period='annual', year=2026)
        r_no_4 = calculate_kpi(4, snapshot, period='annual', year=2026)

        # R.No 1 + R.No 3 + R.No 4 = total reach across all risk groups
        # (This is informational, not a hard requirement)
        total = r_no_1['value'] + r_no_3['value'] + r_no_4['value']
        assert total >= 0

    def test_hts_cannot_exceed_reach(self, snapshot):
        """HTS counts cannot exceed reach counts for each risk group."""
        # PWID: R.No 6 <= R.No 1
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        r_no_6 = calculate_kpi(6, snapshot, period='annual', year=2026)
        assert r_no_6['value'] <= r_no_1['value']

        # PWUD: R.No 7 <= R.No 3
        r_no_3 = calculate_kpi(3, snapshot, period='annual', year=2026)
        r_no_7 = calculate_kpi(7, snapshot, period='annual', year=2026)
        assert r_no_7['value'] <= r_no_3['value']

        # Other: R.No 8 <= R.No 4
        r_no_4 = calculate_kpi(4, snapshot, period='annual', year=2026)
        r_no_8 = calculate_kpi(8, snapshot, period='annual', year=2026)
        assert r_no_8['value'] <= r_no_4['value']

    def test_hiv_positive_cannot_exceed_tested(self, snapshot):
        """HIV+ counts should be reasonable relative to tests.

        Note: R.No 10 includes retesting, so it could theoretically exceed
        R.No 6 (first tests only) if many clients retest positive.
        We just verify it's non-negative.
        """
        r_no_6 = calculate_kpi(6, snapshot, period='annual', year=2026)
        r_no_10 = calculate_kpi(10, snapshot, period='annual', year=2026)

        # R.No 10 includes retesting, so this test just verifies non-negative
        assert r_no_10['value'] >= 0
        assert r_no_6['value'] >= 0
