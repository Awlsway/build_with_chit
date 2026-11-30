"""Unit tests for Clinical KPIs Batch 6 (R.No 51-60).

Tests Hepatitis B vaccination and Hepatitis C testing/reactive calculations.
"""

import pytest
import re
from pathlib import Path
from app.services.clinical import calculate_kpi
from app.services.data_sources.snapshot import DataSnapshot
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


class TestRNo51PWUDHBVVaccinated:
    """R.No 51: PWUD HBV vaccinated (Third Time Vacc = 1)."""

    def test_r_no_51_annual(self, snapshot):
        """R.No 51 counts PWUD with completed HBV vaccination."""
        result = calculate_kpi(51, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hbv_vaccinated_pwud'
        assert result['category'] == 'HBV vaccinated'

    def test_r_no_51_has_breakdown(self, snapshot):
        """R.No 51 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(51, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']


class TestRNo52OtherHBVVaccinated:
    """R.No 52: SP/PT/FM/other HBV vaccinated (Third Time Vacc = 1, Risk1 > 2)."""

    def test_r_no_52_annual(self, snapshot):
        """R.No 52 counts Other with completed HBV vaccination."""
        result = calculate_kpi(52, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hbv_vaccinated_other'
        assert result['category'] == 'HBV vaccinated'

    def test_r_no_52_has_breakdown(self, snapshot):
        """R.No 52 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(52, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']


class TestRNo53OVPHBVVaccinated:
    """R.No 53: OVP HBV vaccinated (Aggregate: R.No 51 + 52)."""

    def test_r_no_53_equals_sum_of_components(self, snapshot):
        """R.No 53 must equal R.No 51 + R.No 52."""
        r_no_51 = calculate_kpi(51, snapshot, period='annual', year=2026)
        r_no_52 = calculate_kpi(52, snapshot, period='annual', year=2026)
        r_no_53 = calculate_kpi(53, snapshot, period='annual', year=2026)

        expected = r_no_51['value'] + r_no_52['value']
        assert r_no_53['value'] == expected

    def test_r_no_53_breakdown_matches_sum(self, snapshot):
        """R.No 53 breakdown equals sum of component breakdowns."""
        r_no_51 = calculate_kpi(51, snapshot, period='annual', year=2026)
        r_no_52 = calculate_kpi(52, snapshot, period='annual', year=2026)
        r_no_53 = calculate_kpi(53, snapshot, period='annual', year=2026)

        # Check gender breakdown sums
        for gender in ['Male', 'Female', 'Other']:
            expected_gender = (
                r_no_51['breakdown']['gender'][gender] +
                r_no_52['breakdown']['gender'][gender]
            )
            assert r_no_53['breakdown']['gender'][gender] == expected_gender


class TestRNo54PWIDHCVTest:
    """R.No 54: PWID HCV test (Testing_C = 1)."""

    def test_r_no_54_annual(self, snapshot):
        """R.No 54 counts PWID who received HCV test."""
        result = calculate_kpi(54, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hcv_test_pwid'
        assert result['category'] == 'HCV test'

    def test_r_no_54_has_breakdown(self, snapshot):
        """R.No 54 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(54, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']


class TestRNo55PWUDHCVTest:
    """R.No 55: PWUD HCV test (Testing_C = 1)."""

    def test_r_no_55_annual(self, snapshot):
        """R.No 55 counts PWUD who received HCV test."""
        result = calculate_kpi(55, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hcv_test_pwud'
        assert result['category'] == 'HCV test'

    def test_r_no_55_has_breakdown(self, snapshot):
        """R.No 55 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(55, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']


class TestRNo56OtherHCVTest:
    """R.No 56: SP/PT/FM/other HCV test (Testing_C = 1, Risk1 > 2)."""

    def test_r_no_56_annual(self, snapshot):
        """R.No 56 counts Other who received HCV test."""
        result = calculate_kpi(56, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hcv_test_other'
        assert result['category'] == 'HCV test'

    def test_r_no_56_has_breakdown(self, snapshot):
        """R.No 56 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(56, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']


class TestRNo57OVPHCVTest:
    """R.No 57: OVP HCV test (Aggregate: R.No 55 + 56)."""

    def test_r_no_57_equals_sum_of_components(self, snapshot):
        """R.No 57 must equal R.No 55 + R.No 56."""
        r_no_55 = calculate_kpi(55, snapshot, period='annual', year=2026)
        r_no_56 = calculate_kpi(56, snapshot, period='annual', year=2026)
        r_no_57 = calculate_kpi(57, snapshot, period='annual', year=2026)

        expected = r_no_55['value'] + r_no_56['value']
        assert r_no_57['value'] == expected

    def test_r_no_57_breakdown_matches_sum(self, snapshot):
        """R.No 57 breakdown equals sum of component breakdowns."""
        r_no_55 = calculate_kpi(55, snapshot, period='annual', year=2026)
        r_no_56 = calculate_kpi(56, snapshot, period='annual', year=2026)
        r_no_57 = calculate_kpi(57, snapshot, period='annual', year=2026)

        # Check gender breakdown sums
        for gender in ['Male', 'Female', 'Other']:
            expected_gender = (
                r_no_55['breakdown']['gender'][gender] +
                r_no_56['breakdown']['gender'][gender]
            )
            assert r_no_57['breakdown']['gender'][gender] == expected_gender


class TestRNo58PWIDHCVPositive:
    """R.No 58: PWID HCV(+) (Results = 1, Testing_for = 4)."""

    def test_r_no_58_annual(self, snapshot):
        """R.No 58 counts PWID with reactive HCV result."""
        result = calculate_kpi(58, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hcv_positive_pwid'
        assert result['category'] == 'HCV(+)'

    def test_r_no_58_cannot_exceed_tested(self, snapshot):
        """R.No 58 HCV+ cannot exceed R.No 54 HCV tested."""
        r_no_54 = calculate_kpi(54, snapshot, period='annual', year=2026)
        r_no_58 = calculate_kpi(58, snapshot, period='annual', year=2026)

        # HCV+ should not exceed HCV tested
        assert r_no_58['value'] <= r_no_54['value']

    def test_r_no_58_has_breakdown(self, snapshot):
        """R.No 58 includes breakdown with PWID in riskGroup."""
        result = calculate_kpi(58, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWID'] == result['value']


class TestRNo59PWUDHCVPositive:
    """R.No 59: PWUD HCV(+) (Results = 1, Testing_for = 4)."""

    def test_r_no_59_annual(self, snapshot):
        """R.No 59 counts PWUD with reactive HCV result."""
        result = calculate_kpi(59, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hcv_positive_pwud'
        assert result['category'] == 'HCV(+)'

    def test_r_no_59_cannot_exceed_tested(self, snapshot):
        """R.No 59 HCV+ cannot exceed R.No 55 HCV tested."""
        r_no_55 = calculate_kpi(55, snapshot, period='annual', year=2026)
        r_no_59 = calculate_kpi(59, snapshot, period='annual', year=2026)

        # HCV+ should not exceed HCV tested
        assert r_no_59['value'] <= r_no_55['value']

    def test_r_no_59_has_breakdown(self, snapshot):
        """R.No 59 includes breakdown with PWUD in riskGroup."""
        result = calculate_kpi(59, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['PWUD'] == result['value']


class TestRNo60OtherHCVPositive:
    """R.No 60: SP/PT/FM/other HCV(+) (Results = 1, Testing_for = 4, Risk1 > 2)."""

    def test_r_no_60_annual(self, snapshot):
        """R.No 60 counts Other with reactive HCV result."""
        result = calculate_kpi(60, snapshot, period='annual', year=2026)
        assert result['value'] >= 0
        assert result['id'] == 'hcv_positive_other'
        assert result['category'] == 'HCV(+)'

    def test_r_no_60_cannot_exceed_tested(self, snapshot):
        """R.No 60 HCV+ cannot exceed R.No 56 HCV tested."""
        r_no_56 = calculate_kpi(56, snapshot, period='annual', year=2026)
        r_no_60 = calculate_kpi(60, snapshot, period='annual', year=2026)

        # HCV+ should not exceed HCV tested
        assert r_no_60['value'] <= r_no_56['value']

    def test_r_no_60_has_breakdown(self, snapshot):
        """R.No 60 includes breakdown with Other in riskGroup."""
        result = calculate_kpi(60, snapshot, period='annual', year=2026)
        if result['value'] > 0:
            assert result['breakdown']['riskGroup']['Other'] == result['value']


class TestBatch06Integration:
    """Integration tests for Batch 6 (R.No 51-60)."""

    def test_all_kpis_return_valid_structure(self, snapshot):
        """All R.No 51-60 return valid result structure."""
        for r_no in range(51, 61):
            result = calculate_kpi(r_no, snapshot, period='annual', year=2026)
            assert 'id' in result
            assert 'name' in result
            assert 'category' in result
            assert 'value' in result
            assert 'breakdown' in result
            assert isinstance(result['value'], int)
            assert result['value'] >= 0

    def test_aggregate_kpis_sum_correctly(self, snapshot):
        """Aggregate KPIs (R.No 53, 57) sum their components correctly."""
        # R.No 53 = R.No 51 + R.No 52
        r_no_51 = calculate_kpi(51, snapshot, period='annual', year=2026)
        r_no_52 = calculate_kpi(52, snapshot, period='annual', year=2026)
        r_no_53 = calculate_kpi(53, snapshot, period='annual', year=2026)
        assert r_no_53['value'] == r_no_51['value'] + r_no_52['value']

        # R.No 57 = R.No 55 + R.No 56
        r_no_55 = calculate_kpi(55, snapshot, period='annual', year=2026)
        r_no_56 = calculate_kpi(56, snapshot, period='annual', year=2026)
        r_no_57 = calculate_kpi(57, snapshot, period='annual', year=2026)
        assert r_no_57['value'] == r_no_55['value'] + r_no_56['value']

    def test_hcv_positive_does_not_exceed_tested(self, snapshot):
        """HCV positive counts do not exceed HCV tested counts."""
        # PWID: R.No 58 <= R.No 54
        r_no_54 = calculate_kpi(54, snapshot, period='annual', year=2026)
        r_no_58 = calculate_kpi(58, snapshot, period='annual', year=2026)
        assert r_no_58['value'] <= r_no_54['value']

        # PWUD: R.No 59 <= R.No 55
        r_no_55 = calculate_kpi(55, snapshot, period='annual', year=2026)
        r_no_59 = calculate_kpi(59, snapshot, period='annual', year=2026)
        assert r_no_59['value'] <= r_no_55['value']

        # Other: R.No 60 <= R.No 56
        r_no_56 = calculate_kpi(56, snapshot, period='annual', year=2026)
        r_no_60 = calculate_kpi(60, snapshot, period='annual', year=2026)
        assert r_no_60['value'] <= r_no_56['value']

    def test_risk_groups_sum_correctly(self, snapshot):
        """Risk group totals match across HCV testing (54+55+56) and positive (58+59+60)."""
        # HCV test: PWID + PWUD + Other
        r_no_54 = calculate_kpi(54, snapshot, period='annual', year=2026)
        r_no_55 = calculate_kpi(55, snapshot, period='annual', year=2026)
        r_no_56 = calculate_kpi(56, snapshot, period='annual', year=2026)
        total_tested = r_no_54['value'] + r_no_55['value'] + r_no_56['value']

        # HCV positive: PWID + PWUD + Other
        r_no_58 = calculate_kpi(58, snapshot, period='annual', year=2026)
        r_no_59 = calculate_kpi(59, snapshot, period='annual', year=2026)
        r_no_60 = calculate_kpi(60, snapshot, period='annual', year=2026)
        total_positive = r_no_58['value'] + r_no_59['value'] + r_no_60['value']

        # Total positive should not exceed total tested
        assert total_positive <= total_tested
