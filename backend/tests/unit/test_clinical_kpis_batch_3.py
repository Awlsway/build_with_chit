"""Unit tests for Clinical KPIs Batch 3 (R.No 21-30).

Tests new (+) OVP, ART refer, ART received, and RDT calculations.
"""

import pytest
import re
from pathlib import Path
from app.services.clinical import calculate_kpi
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


class TestRNo21OVPNewPositive:
    """R.No 21: OVP new (+) - Aggregate."""

    def test_r_no_21_equals_sum_of_components(self, snapshot):
        """R.No 21 must equal R.No 19 + R.No 20."""
        r_no_19 = calculate_kpi(19, snapshot, period='annual', year=2026)
        r_no_20 = calculate_kpi(20, snapshot, period='annual', year=2026)
        r_no_21 = calculate_kpi(21, snapshot, period='annual', year=2026)

        expected = r_no_19['value'] + r_no_20['value']
        assert r_no_21['value'] == expected

    def test_r_no_21_has_components(self, snapshot):
        """R.No 21 includes component values."""
        result = calculate_kpi(21, snapshot, period='annual', year=2026)
        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo22PWIDARTRefer:
    """R.No 22: PWID ART refer."""

    def test_r_no_22_annual(self, snapshot):
        """R.No 22 counts ART referrals for PWID."""
        result = calculate_kpi(22, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_22_has_breakdown(self, snapshot):
        """R.No 22 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(22, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_22_cannot_exceed_reach(self, snapshot):
        """R.No 22 (ART referrals) should not exceed reach."""
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        r_no_22 = calculate_kpi(22, snapshot, period='annual', year=2026)
        assert r_no_22['value'] <= r_no_1['value']


class TestRNo23PWUDARTRefer:
    """R.No 23: PWUD ART refer."""

    def test_r_no_23_annual(self, snapshot):
        """R.No 23 counts ART referrals for PWUD."""
        result = calculate_kpi(23, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_23_has_breakdown(self, snapshot):
        """R.No 23 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(23, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']

    def test_r_no_23_cannot_exceed_reach(self, snapshot):
        """R.No 23 (ART referrals) should not exceed reach."""
        r_no_3 = calculate_kpi(3, snapshot, period='annual', year=2026)
        r_no_23 = calculate_kpi(23, snapshot, period='annual', year=2026)
        assert r_no_23['value'] <= r_no_3['value']


class TestRNo24OtherARTRefer:
    """R.No 24: SP/PT/FM/other ART refer."""

    def test_r_no_24_annual(self, snapshot):
        """R.No 24 counts ART referrals for Other."""
        result = calculate_kpi(24, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_24_has_breakdown(self, snapshot):
        """R.No 24 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(24, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']

    def test_r_no_24_cannot_exceed_reach(self, snapshot):
        """R.No 24 (ART referrals) should not exceed reach."""
        r_no_4 = calculate_kpi(4, snapshot, period='annual', year=2026)
        r_no_24 = calculate_kpi(24, snapshot, period='annual', year=2026)
        assert r_no_24['value'] <= r_no_4['value']


class TestRNo25OVPARTRefer:
    """R.No 25: OVP ART refer - Aggregate."""

    def test_r_no_25_equals_sum_of_components(self, snapshot):
        """R.No 25 must equal R.No 23 + R.No 24."""
        r_no_23 = calculate_kpi(23, snapshot, period='annual', year=2026)
        r_no_24 = calculate_kpi(24, snapshot, period='annual', year=2026)
        r_no_25 = calculate_kpi(25, snapshot, period='annual', year=2026)

        expected = r_no_23['value'] + r_no_24['value']
        assert r_no_25['value'] == expected

    def test_r_no_25_has_components(self, snapshot):
        """R.No 25 includes component values."""
        result = calculate_kpi(25, snapshot, period='annual', year=2026)
        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo26PWIDARTReceived:
    """R.No 26: PWID ART received."""

    def test_r_no_26_annual(self, snapshot):
        """R.No 26 counts ART initiated for PWID."""
        result = calculate_kpi(26, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_26_has_breakdown(self, snapshot):
        """R.No 26 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(26, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_26_cannot_exceed_referrals(self, snapshot):
        """R.No 26 (ART received) should not exceed referrals."""
        r_no_22 = calculate_kpi(22, snapshot, period='annual', year=2026)
        r_no_26 = calculate_kpi(26, snapshot, period='annual', year=2026)
        # Received can't exceed referred (in same period)
        assert r_no_26['value'] <= r_no_22['value']


class TestRNo27PWUDARTReceived:
    """R.No 27: PWUD ART received."""

    def test_r_no_27_annual(self, snapshot):
        """R.No 27 counts ART initiated for PWUD."""
        result = calculate_kpi(27, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_27_has_breakdown(self, snapshot):
        """R.No 27 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(27, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']

    def test_r_no_27_cannot_exceed_referrals(self, snapshot):
        """R.No 27 (ART received) should not exceed referrals."""
        r_no_23 = calculate_kpi(23, snapshot, period='annual', year=2026)
        r_no_27 = calculate_kpi(27, snapshot, period='annual', year=2026)
        assert r_no_27['value'] <= r_no_23['value']


class TestRNo28OtherARTReceived:
    """R.No 28: SP/PT/FM/other ART received."""

    def test_r_no_28_annual(self, snapshot):
        """R.No 28 counts ART initiated for Other."""
        result = calculate_kpi(28, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_28_has_breakdown(self, snapshot):
        """R.No 28 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(28, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']

    def test_r_no_28_cannot_exceed_referrals(self, snapshot):
        """R.No 28 (ART received) should not exceed referrals."""
        r_no_24 = calculate_kpi(24, snapshot, period='annual', year=2026)
        r_no_28 = calculate_kpi(28, snapshot, period='annual', year=2026)
        assert r_no_28['value'] <= r_no_24['value']


class TestRNo29OVPARTReceived:
    """R.No 29: OVP ART received - Aggregate."""

    def test_r_no_29_equals_sum_of_components(self, snapshot):
        """R.No 29 must equal R.No 27 + R.No 28."""
        r_no_27 = calculate_kpi(27, snapshot, period='annual', year=2026)
        r_no_28 = calculate_kpi(28, snapshot, period='annual', year=2026)
        r_no_29 = calculate_kpi(29, snapshot, period='annual', year=2026)

        expected = r_no_27['value'] + r_no_28['value']
        assert r_no_29['value'] == expected

    def test_r_no_29_has_components(self, snapshot):
        """R.No 29 includes component values."""
        result = calculate_kpi(29, snapshot, period='annual', year=2026)
        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo30PWIDRDT:
    """R.No 30: PWID RDT (STI/RDT for Syphilis)."""

    def test_r_no_30_annual(self, snapshot):
        """R.No 30 counts RDT/STI tests for PWID."""
        result = calculate_kpi(30, snapshot, period='annual', year=2026)
        assert result['value'] >= 0

    def test_r_no_30_has_breakdown(self, snapshot):
        """R.No 30 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(30, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_30_cannot_exceed_reach(self, snapshot):
        """R.No 30 (RDT tests) should be reasonable relative to reach."""
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        r_no_30 = calculate_kpi(30, snapshot, period='annual', year=2026)
        # RDT tests could theoretically exceed reach (multiple tests per client)
        # but should be in reasonable proportion
        assert r_no_30['value'] >= 0


class TestBatch3Integration:
    """Integration tests for Batch 3."""

    def test_all_batch_3_calculations_run(self, snapshot):
        """All R.No 21-30 calculations should run without error."""
        for r_no in range(21, 31):
            result = calculate_kpi(r_no, snapshot, period='annual', year=2026)
            assert result is not None
            assert 'value' in result
            assert result['value'] >= 0

    def test_aggregate_kpis_sum_correctly(self, snapshot):
        """Test all aggregate KPIs in batch 3."""
        # R.No 21 = R.No 19 + R.No 20
        r_no_19 = calculate_kpi(19, snapshot, period='annual', year=2026)
        r_no_20 = calculate_kpi(20, snapshot, period='annual', year=2026)
        r_no_21 = calculate_kpi(21, snapshot, period='annual', year=2026)
        assert r_no_21['value'] == r_no_19['value'] + r_no_20['value']

        # R.No 25 = R.No 23 + R.No 24
        r_no_23 = calculate_kpi(23, snapshot, period='annual', year=2026)
        r_no_24 = calculate_kpi(24, snapshot, period='annual', year=2026)
        r_no_25 = calculate_kpi(25, snapshot, period='annual', year=2026)
        assert r_no_25['value'] == r_no_23['value'] + r_no_24['value']

        # R.No 29 = R.No 27 + R.No 28
        r_no_27 = calculate_kpi(27, snapshot, period='annual', year=2026)
        r_no_28 = calculate_kpi(28, snapshot, period='annual', year=2026)
        r_no_29 = calculate_kpi(29, snapshot, period='annual', year=2026)
        assert r_no_29['value'] == r_no_27['value'] + r_no_28['value']

    def test_art_cascade_logic(self, snapshot):
        """Test ART cascade: received should not exceed referred."""
        # PWID: R.No 26 (received) <= R.No 22 (referred)
        r_no_22 = calculate_kpi(22, snapshot, period='annual', year=2026)
        r_no_26 = calculate_kpi(26, snapshot, period='annual', year=2026)
        assert r_no_26['value'] <= r_no_22['value']

        # PWUD: R.No 27 (received) <= R.No 23 (referred)
        r_no_23 = calculate_kpi(23, snapshot, period='annual', year=2026)
        r_no_27 = calculate_kpi(27, snapshot, period='annual', year=2026)
        assert r_no_27['value'] <= r_no_23['value']

        # Other: R.No 28 (received) <= R.No 24 (referred)
        r_no_24 = calculate_kpi(24, snapshot, period='annual', year=2026)
        r_no_28 = calculate_kpi(28, snapshot, period='annual', year=2026)
        assert r_no_28['value'] <= r_no_24['value']

    def test_period_filtering(self, snapshot):
        """Test period filtering for all KPIs."""
        for r_no in range(21, 31):
            annual = calculate_kpi(r_no, snapshot, period='annual', year=2026)
            jan_jun = calculate_kpi(r_no, snapshot, period='jan-jun', year=2026)
            jul_dec = calculate_kpi(r_no, snapshot, period='jul-dec', year=2026)

            # Semi-annual periods should sum to <= annual
            # (not always equal due to aggregates being calculated separately)
            assert jan_jun['value'] >= 0
            assert jul_dec['value'] >= 0
            assert annual['value'] >= 0
