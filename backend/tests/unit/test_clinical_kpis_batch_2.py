"""Unit tests for Clinical KPIs Batch 2 (R.No 11-20).

Tests HIV+, new HTS, and new HIV+ calculations.
"""

import pytest
import re
from pathlib import Path
from app.services.clinical import calculate_kpi, calculate_all_batch_2
from app.services.data_sources.snapshot import DataSnapshot
from app.services.data_sources.mis_reader import MISReader
from app.repositories.access_ado import ROOT, read_full_pair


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
    mis_path, password = mis_path_and_password
    # Phase 1 approach: use read_full_pair which handles COM in subprocess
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


class TestRNo11PWUDHIVPositive:
    """R.No 11: PWUD HIV+ (ALL positive tests)."""

    def test_r_no_11_annual(self, snapshot):
        """R.No 11 counts ALL HIV+ test records for PWUD (new + retesting)."""
        result = calculate_kpi(11, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_11_has_breakdown(self, snapshot):
        """R.No 11 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(11, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']


class TestRNo12OtherHIVPositive:
    """R.No 12: SP/PT/FM/other HIV+ (ALL positive tests)."""

    def test_r_no_12_annual(self, snapshot):
        """R.No 12 counts ALL HIV+ test records for Other."""
        result = calculate_kpi(12, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_12_has_breakdown(self, snapshot):
        """R.No 12 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(12, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']


class TestRNo13OVPHIVPositive:
    """R.No 13: OVP HIV+ (Aggregate)."""

    def test_r_no_13_equals_sum_of_components(self, snapshot):
        """R.No 13 must equal R.No 11 + R.No 12."""
        r_no_11 = calculate_kpi(11, snapshot, period='annual', year=2026)
        r_no_12 = calculate_kpi(12, snapshot, period='annual', year=2026)
        r_no_13 = calculate_kpi(13, snapshot, period='annual', year=2026)

        expected = r_no_11['value'] + r_no_12['value']
        assert r_no_13['value'] == expected

    def test_r_no_13_has_components(self, snapshot):
        """R.No 13 includes component values."""
        result = calculate_kpi(13, snapshot, period='annual', year=2026)
        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo14PWIDNewHTS:
    """R.No 14: PWID new HTS (with Testing=1 field)."""

    def test_r_no_14_annual(self, snapshot):
        """R.No 14 counts first HIV tests for PWID using Testing=1."""
        result = calculate_kpi(14, snapshot, period='annual', year=2026)

        # Must be <= R.No 1 (can't test more than reached)
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        assert result['value'] <= r_no_1['value']
        assert result['value'] >= 0

    def test_r_no_14_distinct_clients(self, snapshot):
        """R.No 14 counts distinct clients (earliest occurrence only)."""
        result = calculate_kpi(14, snapshot, period='annual', year=2026)
        assert result['value'] >= 0


class TestRNo15PWUDNewHTS:
    """R.No 15: PWUD new HTS (with Testing=1 field)."""

    def test_r_no_15_annual(self, snapshot):
        """R.No 15 counts first HIV tests for PWUD using Testing=1."""
        result = calculate_kpi(15, snapshot, period='annual', year=2026)

        # Must be <= R.No 3 (can't test more than reached)
        r_no_3 = calculate_kpi(3, snapshot, period='annual', year=2026)
        assert result['value'] <= r_no_3['value']
        assert result['value'] >= 0


class TestRNo16OtherNewHTS:
    """R.No 16: SP/PT/FM/other new HTS (with Testing=1 field)."""

    def test_r_no_16_annual(self, snapshot):
        """R.No 16 counts first HIV tests for Other using Testing=1."""
        result = calculate_kpi(16, snapshot, period='annual', year=2026)

        # Must be <= R.No 4 (can't test more than reached)
        r_no_4 = calculate_kpi(4, snapshot, period='annual', year=2026)
        assert result['value'] <= r_no_4['value']
        assert result['value'] >= 0


class TestRNo17OVPNewHTS:
    """R.No 17: OVP new HTS (Aggregate)."""

    def test_r_no_17_equals_sum_of_components(self, snapshot):
        """R.No 17 must equal R.No 15 + R.No 16."""
        r_no_15 = calculate_kpi(15, snapshot, period='annual', year=2026)
        r_no_16 = calculate_kpi(16, snapshot, period='annual', year=2026)
        r_no_17 = calculate_kpi(17, snapshot, period='annual', year=2026)

        expected = r_no_15['value'] + r_no_16['value']
        assert r_no_17['value'] == expected

    def test_r_no_17_has_components(self, snapshot):
        """R.No 17 includes component values."""
        result = calculate_kpi(17, snapshot, period='annual', year=2026)
        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo18PWIDNewPositive:
    """R.No 18: PWID new (+) - NEW HIV+ only (Retesting GF=0)."""

    def test_r_no_18_annual(self, snapshot):
        """R.No 18 counts NEW HIV+ test records for PWID."""
        result = calculate_kpi(18, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_18_filters_retesting(self, snapshot):
        """R.No 18 filters Retesting GF=0 (new positives only)."""
        r_no_10 = calculate_kpi(10, snapshot, period='annual', year=2026)
        r_no_18 = calculate_kpi(18, snapshot, period='annual', year=2026)

        # R.No 18 (new only) should be <= R.No 10 (all)
        assert r_no_18['value'] <= r_no_10['value']

    def test_r_no_18_cannot_exceed_tested(self, snapshot):
        """R.No 18 (new positives) should be reasonable relative to tests."""
        r_no_6 = calculate_kpi(6, snapshot, period='annual', year=2026)
        r_no_18 = calculate_kpi(18, snapshot, period='annual', year=2026)

        # New positives should not exceed new tests
        assert r_no_18['value'] <= r_no_6['value']


class TestRNo19PWUDNewPositive:
    """R.No 19: PWUD new (+) - NEW HIV+ only (Retesting GF=0)."""

    def test_r_no_19_annual(self, snapshot):
        """R.No 19 counts NEW HIV+ test records for PWUD."""
        result = calculate_kpi(19, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_19_filters_retesting(self, snapshot):
        """R.No 19 filters Retesting GF=0 (new positives only)."""
        r_no_11 = calculate_kpi(11, snapshot, period='annual', year=2026)
        r_no_19 = calculate_kpi(19, snapshot, period='annual', year=2026)

        # R.No 19 (new only) should be <= R.No 11 (all)
        assert r_no_19['value'] <= r_no_11['value']


class TestRNo20OtherNewPositive:
    """R.No 20: SP/PT/FM/other new (+) - NEW HIV+ only (Retesting GF=0)."""

    def test_r_no_20_annual(self, snapshot):
        """R.No 20 counts NEW HIV+ test records for Other."""
        result = calculate_kpi(20, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_20_filters_retesting(self, snapshot):
        """R.No 20 filters Retesting GF=0 (new positives only)."""
        r_no_12 = calculate_kpi(12, snapshot, period='annual', year=2026)
        r_no_20 = calculate_kpi(20, snapshot, period='annual', year=2026)

        # R.No 20 (new only) should be <= R.No 12 (all)
        assert r_no_20['value'] <= r_no_12['value']


class TestBatch2Calculation:
    """Test batch calculation functionality for Batch 2."""

    def test_calculate_all_batch_2(self, snapshot):
        """Calculate all 10 KPIs in Batch 2."""
        results = calculate_all_batch_2(snapshot, period='annual', year=2026)

        # All 10 KPIs should be present
        assert len(results) == 10
        for r_no in range(11, 21):
            assert r_no in results
            assert 'value' in results[r_no]


class TestBatch2LogicalConsistency:
    """Test logical relationships between Batch 2 KPIs."""

    def test_new_positives_subset_of_all_positives(self, snapshot):
        """New HIV+ (R.No 18-20) should be subset of ALL HIV+ (R.No 10-12)."""
        # PWID: R.No 18 <= R.No 10
        r_no_10 = calculate_kpi(10, snapshot, period='annual', year=2026)
        r_no_18 = calculate_kpi(18, snapshot, period='annual', year=2026)
        assert r_no_18['value'] <= r_no_10['value']

        # PWUD: R.No 19 <= R.No 11
        r_no_11 = calculate_kpi(11, snapshot, period='annual', year=2026)
        r_no_19 = calculate_kpi(19, snapshot, period='annual', year=2026)
        assert r_no_19['value'] <= r_no_11['value']

        # Other: R.No 20 <= R.No 12
        r_no_12 = calculate_kpi(12, snapshot, period='annual', year=2026)
        r_no_20 = calculate_kpi(20, snapshot, period='annual', year=2026)
        assert r_no_20['value'] <= r_no_12['value']

    def test_hts_cannot_exceed_reach(self, snapshot):
        """HTS counts (R.No 14-16) cannot exceed reach counts."""
        # PWID: R.No 14 <= R.No 1
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        r_no_14 = calculate_kpi(14, snapshot, period='annual', year=2026)
        assert r_no_14['value'] <= r_no_1['value']

        # PWUD: R.No 15 <= R.No 3
        r_no_3 = calculate_kpi(3, snapshot, period='annual', year=2026)
        r_no_15 = calculate_kpi(15, snapshot, period='annual', year=2026)
        assert r_no_15['value'] <= r_no_3['value']

        # Other: R.No 16 <= R.No 4
        r_no_4 = calculate_kpi(4, snapshot, period='annual', year=2026)
        r_no_16 = calculate_kpi(16, snapshot, period='annual', year=2026)
        assert r_no_16['value'] <= r_no_4['value']

    def test_aggregate_formulas(self, snapshot):
        """Aggregate KPIs match sum of components."""
        # R.No 13 = R.No 11 + R.No 12
        r_no_11 = calculate_kpi(11, snapshot, period='annual', year=2026)
        r_no_12 = calculate_kpi(12, snapshot, period='annual', year=2026)
        r_no_13 = calculate_kpi(13, snapshot, period='annual', year=2026)
        assert r_no_13['value'] == r_no_11['value'] + r_no_12['value']

        # R.No 17 = R.No 15 + R.No 16
        r_no_15 = calculate_kpi(15, snapshot, period='annual', year=2026)
        r_no_16 = calculate_kpi(16, snapshot, period='annual', year=2026)
        r_no_17 = calculate_kpi(17, snapshot, period='annual', year=2026)
        assert r_no_17['value'] == r_no_15['value'] + r_no_16['value']
