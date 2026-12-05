"""Unit tests for Clinical KPIs Batch 8 (R.No 71-80).

Tests TB treat aggregate, HIV-TB referrals, HIV-TB treatment, and NS distribution.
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


class TestRNo71OVPTBTreat:
    """R.No 71: OVP TB treat - Aggregate."""

    def test_r_no_71_equals_sum_of_components(self, snapshot):
        """R.No 71 must equal R.No 69 + R.No 70."""
        r_no_69 = calculate_kpi(69, snapshot, period='annual', year=2026)
        r_no_70 = calculate_kpi(70, snapshot, period='annual', year=2026)
        r_no_71 = calculate_kpi(71, snapshot, period='annual', year=2026)

        expected = r_no_69['value'] + r_no_70['value']
        assert r_no_71['value'] == expected, \
            f"R.No 71 ({r_no_71['value']}) should equal R.No 69 ({r_no_69['value']}) + R.No 70 ({r_no_70['value']}) = {expected}"

    def test_r_no_71_annual(self, snapshot):
        """R.No 71 counts OVP TB treatment."""
        result = calculate_kpi(71, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'tb_treat_ovp'
        assert result['category'] == 'TB treat'


class TestRNo72PWIDHIVTBRefer:
    """R.No 72: PWID HIV-TB refer."""

    def test_r_no_72_annual(self, snapshot):
        """R.No 72 counts HIV-TB referrals for PWID."""
        result = calculate_kpi(72, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hiv_tb_refer_pwid'
        assert result['category'] == 'HIV-TB refer'

    def test_r_no_72_has_breakdown(self, snapshot):
        """R.No 72 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(72, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_72_cannot_exceed_reach(self, snapshot):
        """R.No 72 (HIV-TB referrals) should not exceed PWID reach."""
        r_no_1 = calculate_kpi(1, snapshot, period='annual', year=2026)
        r_no_72 = calculate_kpi(72, snapshot, period='annual', year=2026)
        assert r_no_72['value'] <= r_no_1['value']


class TestRNo73PWUDHIVTBRefer:
    """R.No 73: PWUD HIV-TB refer."""

    def test_r_no_73_annual(self, snapshot):
        """R.No 73 counts HIV-TB referrals for PWUD."""
        result = calculate_kpi(73, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hiv_tb_refer_pwud'
        assert result['category'] == 'HIV-TB refer'

    def test_r_no_73_has_breakdown(self, snapshot):
        """R.No 73 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(73, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']

    def test_r_no_73_cannot_exceed_reach(self, snapshot):
        """R.No 73 (HIV-TB referrals) should not exceed PWUD reach."""
        r_no_3 = calculate_kpi(3, snapshot, period='annual', year=2026)
        r_no_73 = calculate_kpi(73, snapshot, period='annual', year=2026)
        assert r_no_73['value'] <= r_no_3['value']


class TestRNo74OtherHIVTBRefer:
    """R.No 74: SP/PT/FM/other HIV-TB refer."""

    def test_r_no_74_annual(self, snapshot):
        """R.No 74 counts HIV-TB referrals for Other."""
        result = calculate_kpi(74, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hiv_tb_refer_other'
        assert result['category'] == 'HIV-TB refer'

    def test_r_no_74_has_breakdown(self, snapshot):
        """R.No 74 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(74, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']

    def test_r_no_74_cannot_exceed_reach(self, snapshot):
        """R.No 74 (HIV-TB referrals) should not exceed Other reach."""
        r_no_4 = calculate_kpi(4, snapshot, period='annual', year=2026)
        r_no_74 = calculate_kpi(74, snapshot, period='annual', year=2026)
        assert r_no_74['value'] <= r_no_4['value']


class TestRNo75OVPHIVTBRefer:
    """R.No 75: OVP HIV-TB refer - Aggregate."""

    def test_r_no_75_equals_sum_of_components(self, snapshot):
        """R.No 75 must equal R.No 73 + R.No 74."""
        r_no_73 = calculate_kpi(73, snapshot, period='annual', year=2026)
        r_no_74 = calculate_kpi(74, snapshot, period='annual', year=2026)
        r_no_75 = calculate_kpi(75, snapshot, period='annual', year=2026)

        expected = r_no_73['value'] + r_no_74['value']
        assert r_no_75['value'] == expected, \
            f"R.No 75 ({r_no_75['value']}) should equal R.No 73 ({r_no_73['value']}) + R.No 74 ({r_no_74['value']}) = {expected}"

    def test_r_no_75_annual(self, snapshot):
        """R.No 75 counts OVP HIV-TB referrals."""
        result = calculate_kpi(75, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hiv_tb_refer_ovp'
        assert result['category'] == 'HIV-TB refer'


class TestRNo76PWIDHIVTBTreat:
    """R.No 76: PWID HIV-TB treat."""

    def test_r_no_76_annual(self, snapshot):
        """R.No 76 counts HIV-TB treatment for PWID."""
        result = calculate_kpi(76, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hiv_tb_treat_pwid'
        assert result['category'] == 'HIV-TB treat'

    def test_r_no_76_has_breakdown(self, snapshot):
        """R.No 76 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(76, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']

    def test_r_no_76_cannot_exceed_referrals(self, snapshot):
        """R.No 76 (treatment) should not exceed R.No 72 (referrals)."""
        r_no_72 = calculate_kpi(72, snapshot, period='annual', year=2026)
        r_no_76 = calculate_kpi(76, snapshot, period='annual', year=2026)
        # Treatment can be <= referrals (some may not receive treatment)
        assert r_no_76['value'] <= r_no_72['value'] or r_no_72['value'] == 0


class TestRNo77PWUDHIVTBTreat:
    """R.No 77: PWUD HIV-TB treat."""

    def test_r_no_77_annual(self, snapshot):
        """R.No 77 counts HIV-TB treatment for PWUD."""
        result = calculate_kpi(77, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hiv_tb_treat_pwud'
        assert result['category'] == 'HIV-TB treat'

    def test_r_no_77_has_breakdown(self, snapshot):
        """R.No 77 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(77, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']

    def test_r_no_77_cannot_exceed_referrals(self, snapshot):
        """R.No 77 (treatment) should not exceed R.No 73 (referrals)."""
        r_no_73 = calculate_kpi(73, snapshot, period='annual', year=2026)
        r_no_77 = calculate_kpi(77, snapshot, period='annual', year=2026)
        assert r_no_77['value'] <= r_no_73['value'] or r_no_73['value'] == 0


class TestRNo78OtherHIVTBTreat:
    """R.No 78: SP/PT/FM/other HIV-TB treat."""

    def test_r_no_78_annual(self, snapshot):
        """R.No 78 counts HIV-TB treatment for Other."""
        result = calculate_kpi(78, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hiv_tb_treat_other'
        assert result['category'] == 'HIV-TB treat'

    def test_r_no_78_has_breakdown(self, snapshot):
        """R.No 78 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(78, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']

    def test_r_no_78_cannot_exceed_referrals(self, snapshot):
        """R.No 78 (treatment) should not exceed R.No 74 (referrals)."""
        r_no_74 = calculate_kpi(74, snapshot, period='annual', year=2026)
        r_no_78 = calculate_kpi(78, snapshot, period='annual', year=2026)
        assert r_no_78['value'] <= r_no_74['value'] or r_no_74['value'] == 0


class TestRNo79OVPHIVTBTreat:
    """R.No 79: OVP HIV-TB treat - Aggregate."""

    def test_r_no_79_equals_sum_of_components(self, snapshot):
        """R.No 79 must equal R.No 77 + R.No 78."""
        r_no_77 = calculate_kpi(77, snapshot, period='annual', year=2026)
        r_no_78 = calculate_kpi(78, snapshot, period='annual', year=2026)
        r_no_79 = calculate_kpi(79, snapshot, period='annual', year=2026)

        expected = r_no_77['value'] + r_no_78['value']
        assert r_no_79['value'] == expected, \
            f"R.No 79 ({r_no_79['value']}) should equal R.No 77 ({r_no_77['value']}) + R.No 78 ({r_no_78['value']}) = {expected}"

    def test_r_no_79_annual(self, snapshot):
        """R.No 79 counts OVP HIV-TB treatment."""
        result = calculate_kpi(79, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hiv_tb_treat_ovp'
        assert result['category'] == 'HIV-TB treat'

    def test_r_no_79_cannot_exceed_referrals(self, snapshot):
        """R.No 79 (treatment) should not exceed R.No 75 (referrals)."""
        r_no_75 = calculate_kpi(75, snapshot, period='annual', year=2026)
        r_no_79 = calculate_kpi(79, snapshot, period='annual', year=2026)
        assert r_no_79['value'] <= r_no_75['value'] or r_no_75['value'] == 0


class TestRNo80NSDistribute:
    """R.No 80: NS distribute."""

    def test_r_no_80_annual(self, snapshot):
        """R.No 80 sums needle/syringe distribution."""
        result = calculate_kpi(80, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'ns_distribute'
        assert result['category'] == 'NS distribute'

    def test_r_no_80_is_integer(self, snapshot):
        """R.No 80 returns integer count of needles/syringes."""
        result = calculate_kpi(80, snapshot, period='annual', year=2026)
        assert isinstance(result['value'], int)

    def test_r_no_80_has_breakdown_structure(self, snapshot):
        """R.No 80 has breakdown structure (but empty for NS)."""
        result = calculate_kpi(80, snapshot, period='annual', year=2026)
        assert 'breakdown' in result
        assert 'gender' in result['breakdown']
        assert 'ageGroup' in result['breakdown']
        assert 'servicePoint' in result['breakdown']
        assert 'riskGroup' in result['breakdown']


class TestPeriodFiltering:
    """Test period filtering across all Batch 8 KPIs."""

    def test_annual_vs_semiannual(self, snapshot):
        """Annual should equal or exceed sum of semi-annual periods."""
        # Test for a few representative KPIs
        for kpi_no in [72, 76, 80]:
            annual = calculate_kpi(kpi_no, snapshot, period='annual', year=2026)
            jan_jun = calculate_kpi(kpi_no, snapshot, period='jan-jun', year=2026)
            jul_dec = calculate_kpi(kpi_no, snapshot, period='jul-dec', year=2026)

            # Annual should be >= sum of semi-annual (accounting for potential overlap)
            semiannual_sum = jan_jun['value'] + jul_dec['value']
            assert annual['value'] >= semiannual_sum, \
                f"R.No {kpi_no}: Annual ({annual['value']}) < sum of semi-annual ({semiannual_sum})"
