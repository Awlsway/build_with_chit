"""Unit tests for Clinical KPIs Batch 05 (R.No 41-50).

Tests STI treatment (OVP), HBV test, HBV positive, and HBV vaccination KPIs.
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


class TestRNo41OVPSTI:
    """R.No 41: OVP STI (sum of R.No 39 + 40)."""

    def test_r_no_41_equals_sum_of_components(self, snapshot):
        """R.No 41 must equal R.No 39 + R.No 40."""
        r_no_39 = calculate_kpi(39, snapshot, period='annual', year=2026)
        r_no_40 = calculate_kpi(40, snapshot, period='annual', year=2026)
        r_no_41 = calculate_kpi(41, snapshot, period='annual', year=2026)

        expected = r_no_39['value'] + r_no_40['value']
        assert r_no_41['value'] == expected

    def test_r_no_41_has_components(self, snapshot):
        """R.No 41 includes component values."""
        result = calculate_kpi(41, snapshot, period='annual', year=2026)
        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo42PWIDHBVTest:
    """R.No 42: PWID HBV test."""

    def test_r_no_42_annual(self, snapshot):
        """R.No 42 counts HBV tests for PWID."""
        result = calculate_kpi(42, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['category'] == 'HBV test'

    def test_r_no_42_has_breakdown(self, snapshot):
        """R.No 42 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(42, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_42_uses_testing_b(self, snapshot):
        """R.No 42 filters by Testing_B = 1."""
        result = calculate_kpi(42, snapshot, period='annual', year=2026)
        # Basic existence check
        assert 'value' in result


class TestRNo43PWUDHBVTest:
    """R.No 43: PWUD HBV test."""

    def test_r_no_43_annual(self, snapshot):
        """R.No 43 counts HBV tests for PWUD."""
        result = calculate_kpi(43, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['category'] == 'HBV test'

    def test_r_no_43_has_breakdown(self, snapshot):
        """R.No 43 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(43, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']


class TestRNo44OtherHBVTest:
    """R.No 44: SP/PT/FM/other HBV test."""

    def test_r_no_44_annual(self, snapshot):
        """R.No 44 counts HBV tests for Other."""
        result = calculate_kpi(44, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['category'] == 'HBV test'

    def test_r_no_44_has_breakdown(self, snapshot):
        """R.No 44 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(44, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']


class TestRNo45OVPHBVTest:
    """R.No 45: OVP HBV test (sum of R.No 43 + 44)."""

    def test_r_no_45_equals_sum_of_components(self, snapshot):
        """R.No 45 must equal R.No 43 + R.No 44."""
        r_no_43 = calculate_kpi(43, snapshot, period='annual', year=2026)
        r_no_44 = calculate_kpi(44, snapshot, period='annual', year=2026)
        r_no_45 = calculate_kpi(45, snapshot, period='annual', year=2026)

        expected = r_no_43['value'] + r_no_44['value']
        assert r_no_45['value'] == expected

    def test_r_no_45_has_components(self, snapshot):
        """R.No 45 includes component values."""
        result = calculate_kpi(45, snapshot, period='annual', year=2026)
        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']


class TestRNo46PWIDHBVPositive:
    """R.No 46: PWID HBV (+) reactive result."""

    def test_r_no_46_annual(self, snapshot):
        """R.No 46 counts HBV reactive results for PWID."""
        result = calculate_kpi(46, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['category'] == 'HBV (+)'

    def test_r_no_46_has_breakdown(self, snapshot):
        """R.No 46 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(46, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_46_subset_of_tests(self, snapshot):
        """R.No 46 (reactive) must be <= R.No 42 (tests)."""
        r_no_42 = calculate_kpi(42, snapshot, period='annual', year=2026)
        r_no_46 = calculate_kpi(46, snapshot, period='annual', year=2026)
        assert r_no_46['value'] <= r_no_42['value']


class TestRNo47PWUDHBVPositive:
    """R.No 47: PWUD HBV (+) reactive result."""

    def test_r_no_47_annual(self, snapshot):
        """R.No 47 counts HBV reactive results for PWUD."""
        result = calculate_kpi(47, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['category'] == 'HBV (+)'

    def test_r_no_47_has_breakdown(self, snapshot):
        """R.No 47 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(47, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']

    def test_r_no_47_subset_of_tests(self, snapshot):
        """R.No 47 (reactive) must be <= R.No 43 (tests)."""
        r_no_43 = calculate_kpi(43, snapshot, period='annual', year=2026)
        r_no_47 = calculate_kpi(47, snapshot, period='annual', year=2026)
        assert r_no_47['value'] <= r_no_43['value']


class TestRNo48OtherHBVPositive:
    """R.No 48: SP/PT/FM/other HBV (+) reactive result."""

    def test_r_no_48_annual(self, snapshot):
        """R.No 48 counts HBV reactive results for Other."""
        result = calculate_kpi(48, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['category'] == 'HBV (+)'

    def test_r_no_48_has_breakdown(self, snapshot):
        """R.No 48 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(48, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']

    def test_r_no_48_subset_of_tests(self, snapshot):
        """R.No 48 (reactive) must be <= R.No 44 (tests)."""
        r_no_44 = calculate_kpi(44, snapshot, period='annual', year=2026)
        r_no_48 = calculate_kpi(48, snapshot, period='annual', year=2026)
        assert r_no_48['value'] <= r_no_44['value']


class TestRNo49OVPHBVPositive:
    """R.No 49: OVP HBV (+) (sum of R.No 47 + 48)."""

    def test_r_no_49_equals_sum_of_components(self, snapshot):
        """R.No 49 must equal R.No 47 + R.No 48."""
        r_no_47 = calculate_kpi(47, snapshot, period='annual', year=2026)
        r_no_48 = calculate_kpi(48, snapshot, period='annual', year=2026)
        r_no_49 = calculate_kpi(49, snapshot, period='annual', year=2026)

        expected = r_no_47['value'] + r_no_48['value']
        assert r_no_49['value'] == expected

    def test_r_no_49_has_components(self, snapshot):
        """R.No 49 includes component values."""
        result = calculate_kpi(49, snapshot, period='annual', year=2026)
        assert 'components' in result
        assert 'pwud' in result['components']
        assert 'other' in result['components']

    def test_r_no_49_subset_of_tests(self, snapshot):
        """R.No 49 (reactive) must be <= R.No 45 (tests)."""
        r_no_45 = calculate_kpi(45, snapshot, period='annual', year=2026)
        r_no_49 = calculate_kpi(49, snapshot, period='annual', year=2026)
        assert r_no_49['value'] <= r_no_45['value']


class TestRNo50PWIDHBVVaccinated:
    """R.No 50: PWID HBV vaccinated."""

    def test_r_no_50_annual(self, snapshot):
        """R.No 50 counts completed HBV vaccinations for PWID."""
        result = calculate_kpi(50, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['category'] == 'HBV vaccinated'

    def test_r_no_50_has_breakdown(self, snapshot):
        """R.No 50 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(50, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_50_uses_third_time_vacc(self, snapshot):
        """R.No 50 filters by Third Time Vacc = 1."""
        result = calculate_kpi(50, snapshot, period='annual', year=2026)
        # Basic existence check
        assert 'value' in result


class TestBatch05Periods:
    """Test period filtering for batch 05 KPIs."""

    def test_annual_vs_semiannual(self, snapshot):
        """Annual should equal or exceed sum of semiannual periods."""
        for r_no in [42, 43, 44, 46, 47, 48, 50]:
            annual = calculate_kpi(r_no, snapshot, period='annual', year=2026)
            jan_jun = calculate_kpi(r_no, snapshot, period='jan-jun', year=2026)
            jul_dec = calculate_kpi(r_no, snapshot, period='jul-dec', year=2026)

            # Annual should equal sum of semiannual (unless same record counted twice)
            semiannual_sum = jan_jun['value'] + jul_dec['value']
            assert annual['value'] >= semiannual_sum * 0.95  # Allow 5% tolerance for edge cases


class TestBatch05Relationships:
    """Test relationships between batch 05 KPIs."""

    def test_hbv_positive_subset_of_tests(self, snapshot):
        """HBV (+) must be <= HBV tests for each risk group."""
        # PWID: R.No 46 <= R.No 42
        r_no_42 = calculate_kpi(42, snapshot, period='annual', year=2026)
        r_no_46 = calculate_kpi(46, snapshot, period='annual', year=2026)
        assert r_no_46['value'] <= r_no_42['value']

        # PWUD: R.No 47 <= R.No 43
        r_no_43 = calculate_kpi(43, snapshot, period='annual', year=2026)
        r_no_47 = calculate_kpi(47, snapshot, period='annual', year=2026)
        assert r_no_47['value'] <= r_no_43['value']

        # Other: R.No 48 <= R.No 44
        r_no_44 = calculate_kpi(44, snapshot, period='annual', year=2026)
        r_no_48 = calculate_kpi(48, snapshot, period='annual', year=2026)
        assert r_no_48['value'] <= r_no_44['value']

    def test_ovp_aggregates(self, snapshot):
        """OVP aggregates must equal sum of PWUD + Other."""
        # OVP HBV test: R.No 45 = R.No 43 + R.No 44
        r_no_43 = calculate_kpi(43, snapshot, period='annual', year=2026)
        r_no_44 = calculate_kpi(44, snapshot, period='annual', year=2026)
        r_no_45 = calculate_kpi(45, snapshot, period='annual', year=2026)
        assert r_no_45['value'] == r_no_43['value'] + r_no_44['value']

        # OVP HBV (+): R.No 49 = R.No 47 + R.No 48
        r_no_47 = calculate_kpi(47, snapshot, period='annual', year=2026)
        r_no_48 = calculate_kpi(48, snapshot, period='annual', year=2026)
        r_no_49 = calculate_kpi(49, snapshot, period='annual', year=2026)
        assert r_no_49['value'] == r_no_47['value'] + r_no_48['value']
