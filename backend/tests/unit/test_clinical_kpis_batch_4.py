"""Unit tests for Clinical KPIs Batch 4 (R.No 31-40).

Tests RDT (Syphilis testing), RDT (+) (Reactive results), and STI (Treatment) calculations.
"""

import pytest
import re
from pathlib import Path
from app.services.clinical import calculate_kpi, calculate_all_batch_4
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


class TestRNo31PWUDRDT:
    """R.No 31: PWUD RDT (Syphilis testing)."""

    def test_r_no_31_annual(self, snapshot):
        """R.No 31 counts Syphilis tests (Testing_for > 10) for PWUD."""
        result = calculate_kpi(31, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'rdt_pwud'
        assert result['category'] == 'RDT'

    def test_r_no_31_has_breakdown(self, snapshot):
        """R.No 31 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(31, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']

    def test_r_no_31_periods(self, snapshot):
        """R.No 31 supports all periods."""
        annual = calculate_kpi(31, snapshot, period='annual', year=2026)
        jan_jun = calculate_kpi(31, snapshot, period='jan-jun', year=2026)
        jul_dec = calculate_kpi(31, snapshot, period='jul-dec', year=2026)

        # Semi-annual should sum to annual
        assert annual['value'] == jan_jun['value'] + jul_dec['value']


class TestRNo32OtherRDT:
    """R.No 32: SP/PT/FM/other RDT (Syphilis testing)."""

    def test_r_no_32_annual(self, snapshot):
        """R.No 32 counts Syphilis tests for Other (Risk1 > 2)."""
        result = calculate_kpi(32, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'rdt_other'
        assert result['category'] == 'RDT'

    def test_r_no_32_has_breakdown(self, snapshot):
        """R.No 32 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(32, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']


class TestRNo33OVPRDT:
    """R.No 33: OVP RDT (Aggregate)."""

    def test_r_no_33_equals_sum_of_components(self, snapshot):
        """R.No 33 must equal R.No 31 + R.No 32."""
        r_no_31 = calculate_kpi(31, snapshot, period='annual', year=2026)
        r_no_32 = calculate_kpi(32, snapshot, period='annual', year=2026)
        r_no_33 = calculate_kpi(33, snapshot, period='annual', year=2026)

        expected = r_no_31['value'] + r_no_32['value']
        assert r_no_33['value'] == expected

    def test_r_no_33_breakdown_merges_correctly(self, snapshot):
        """R.No 33 breakdown merges PWUD and Other."""
        r_no_31 = calculate_kpi(31, snapshot, period='annual', year=2026)
        r_no_32 = calculate_kpi(32, snapshot, period='annual', year=2026)
        r_no_33 = calculate_kpi(33, snapshot, period='annual', year=2026)

        # Risk group breakdown should include both
        expected_pwud = r_no_31['breakdown']['riskGroup']['PWUD']
        expected_other = r_no_32['breakdown']['riskGroup']['Other']

        assert r_no_33['breakdown']['riskGroup']['PWUD'] == expected_pwud
        assert r_no_33['breakdown']['riskGroup']['Other'] == expected_other


class TestRNo34PWIDRDTPositive:
    """R.No 34: PWID RDT (+) (Reactive Syphilis result)."""

    def test_r_no_34_annual(self, snapshot):
        """R.No 34 counts reactive Syphilis tests for PWID."""
        result = calculate_kpi(34, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'rdt_positive_pwid'
        assert result['category'] == 'RDT (+)'

    def test_r_no_34_has_breakdown(self, snapshot):
        """R.No 34 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(34, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']


class TestRNo35PWUDRDTPositive:
    """R.No 35: PWUD RDT (+) (Reactive Syphilis result)."""

    def test_r_no_35_annual(self, snapshot):
        """R.No 35 counts reactive Syphilis tests for PWUD."""
        result = calculate_kpi(35, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'rdt_positive_pwud'
        assert result['category'] == 'RDT (+)'

    def test_r_no_35_has_breakdown(self, snapshot):
        """R.No 35 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(35, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']

    def test_r_no_35_cannot_exceed_tested(self, snapshot):
        """R.No 35 (reactive) must be <= R.No 31 (all tests)."""
        r_no_31 = calculate_kpi(31, snapshot, period='annual', year=2026)
        r_no_35 = calculate_kpi(35, snapshot, period='annual', year=2026)

        # Reactive results cannot exceed total tests
        assert r_no_35['value'] <= r_no_31['value']


class TestRNo36OtherRDTPositive:
    """R.No 36: SP/PT/FM/other RDT (+) (Reactive Syphilis result)."""

    def test_r_no_36_annual(self, snapshot):
        """R.No 36 counts reactive Syphilis tests for Other."""
        result = calculate_kpi(36, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'rdt_positive_other'
        assert result['category'] == 'RDT (+)'

    def test_r_no_36_has_breakdown(self, snapshot):
        """R.No 36 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(36, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']

    def test_r_no_36_cannot_exceed_tested(self, snapshot):
        """R.No 36 (reactive) must be <= R.No 32 (all tests)."""
        r_no_32 = calculate_kpi(32, snapshot, period='annual', year=2026)
        r_no_36 = calculate_kpi(36, snapshot, period='annual', year=2026)

        # Reactive results cannot exceed total tests
        assert r_no_36['value'] <= r_no_32['value']


class TestRNo37OVPRDTPositive:
    """R.No 37: OVP RDT (+) (Aggregate)."""

    def test_r_no_37_equals_sum_of_components(self, snapshot):
        """R.No 37 must equal R.No 35 + R.No 36."""
        r_no_35 = calculate_kpi(35, snapshot, period='annual', year=2026)
        r_no_36 = calculate_kpi(36, snapshot, period='annual', year=2026)
        r_no_37 = calculate_kpi(37, snapshot, period='annual', year=2026)

        expected = r_no_35['value'] + r_no_36['value']
        assert r_no_37['value'] == expected

    def test_r_no_37_cannot_exceed_tested(self, snapshot):
        """R.No 37 (reactive) must be <= R.No 33 (all tests)."""
        r_no_33 = calculate_kpi(33, snapshot, period='annual', year=2026)
        r_no_37 = calculate_kpi(37, snapshot, period='annual', year=2026)

        # Total reactive results cannot exceed total tests
        assert r_no_37['value'] <= r_no_33['value']


class TestRNo38PWIDSTI:
    """R.No 38: PWID STI (Syphilis treatment)."""

    def test_r_no_38_annual(self, snapshot):
        """R.No 38 counts Syphilis treatment (Syphilis_Tx=1) for PWID."""
        result = calculate_kpi(38, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'sti_pwid'
        assert result['category'] == 'STI'

    def test_r_no_38_has_breakdown(self, snapshot):
        """R.No 38 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(38, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_38_periods(self, snapshot):
        """R.No 38 supports all periods."""
        annual = calculate_kpi(38, snapshot, period='annual', year=2026)
        jan_jun = calculate_kpi(38, snapshot, period='jan-jun', year=2026)
        jul_dec = calculate_kpi(38, snapshot, period='jul-dec', year=2026)

        # Semi-annual should sum to annual
        assert annual['value'] == jan_jun['value'] + jul_dec['value']


class TestRNo39PWUDSTI:
    """R.No 39: PWUD STI (Syphilis treatment)."""

    def test_r_no_39_annual(self, snapshot):
        """R.No 39 counts Syphilis treatment for PWUD."""
        result = calculate_kpi(39, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'sti_pwud'
        assert result['category'] == 'STI'

    def test_r_no_39_has_breakdown(self, snapshot):
        """R.No 39 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(39, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']


class TestRNo40OtherSTI:
    """R.No 40: SP/PT/FM/other STI (Syphilis treatment)."""

    def test_r_no_40_annual(self, snapshot):
        """R.No 40 counts Syphilis treatment for Other."""
        result = calculate_kpi(40, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'sti_other'
        assert result['category'] == 'STI'

    def test_r_no_40_has_breakdown(self, snapshot):
        """R.No 40 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(40, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']


class TestBatch4Integration:
    """Integration tests for Batch 4."""

    def test_calculate_all_batch_4(self, snapshot):
        """calculate_all_batch_4 returns all 10 KPIs."""
        results = calculate_all_batch_4(snapshot, period='annual', year=2026)

        # Should have all 10 KPIs (R.No 31-40)
        assert len(results) == 10
        for r_no in range(31, 41):
            assert r_no in results
            assert 'value' in results[r_no]
            assert 'breakdown' in results[r_no]

    def test_all_batch_4_no_errors(self, snapshot):
        """All Batch 4 KPIs execute without errors."""
        results = calculate_all_batch_4(snapshot, period='annual', year=2026)

        for r_no, result in results.items():
            assert 'error' not in result, f"R.No {r_no} returned error: {result.get('error')}"

    def test_aggregate_kpis_consistency(self, snapshot):
        """Aggregate KPIs (33, 37) match sum of components."""
        results = calculate_all_batch_4(snapshot, period='annual', year=2026)

        # R.No 33 = R.No 31 + R.No 32
        assert results[33]['value'] == results[31]['value'] + results[32]['value']

        # R.No 37 = R.No 35 + R.No 36
        assert results[37]['value'] == results[35]['value'] + results[36]['value']

    def test_reactive_cannot_exceed_tested(self, snapshot):
        """Reactive results (RDT+) cannot exceed total tests (RDT)."""
        results = calculate_all_batch_4(snapshot, period='annual', year=2026)

        # PWUD: R.No 35 (reactive) <= R.No 31 (all tests)
        assert results[35]['value'] <= results[31]['value']

        # Other: R.No 36 (reactive) <= R.No 32 (all tests)
        assert results[36]['value'] <= results[32]['value']

        # OVP: R.No 37 (reactive) <= R.No 33 (all tests)
        assert results[37]['value'] <= results[33]['value']
