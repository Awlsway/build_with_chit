"""Unit tests for WP-05C Cross-Check Services (60 CCID rules).

Tests all 60 cross-check rules (CCIDs 1-71 excluding gaps: 15, 21, 22, 34-36, 43-47).

Categories:
- MIS validation rules (CCIDs 1-50, 64-71)
- MIS-LMIS reconciliation rules (CCIDs 51-63)
"""

import pytest
import re
from pathlib import Path
from app.services.cross_checks.engine import run_check, run_all_checks, _RULE_REGISTRY
from app.services.data_sources.snapshot import DataSnapshot, create_snapshot_with_mis, create_snapshot_with_lmis
from app.repositories.access_ado import ROOT


@pytest.fixture(scope='module')
def test_passwords():
    """Get MIS and LMIS passwords from source."""
    # Read password from D:\LAN source file (Phase 1 approach)
    source = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
    password = re.search(r'password: "([^"]+)"', source).group(1)
    return password, password


@pytest.fixture(scope='module')
def test_data(test_passwords):
    """Load MIS and LMIS test data using Phase 1 proven approach."""
    from app.repositories.access_ado import read_full_pair

    mis_password, lmis_password = test_passwords
    mis_path = ROOT / '.private/inputs/MY6.accdb'
    lmis_path = ROOT / '.private/inputs/LMY6.accdb'

    if not mis_path.exists():
        pytest.skip(f"MIS test database not found: {mis_path}")
    if not lmis_path.exists():
        pytest.skip(f"LMIS test database not found: {lmis_path}")

    tables, evidence = read_full_pair(str(mis_path), str(lmis_path), mis_password, lmis_password)
    return tables, evidence


@pytest.fixture
def mis_snapshot(test_data):
    """Create snapshot with MIS data only."""
    tables, evidence = test_data
    mis_data = tables['mis']
    mis_evidence = evidence['mis']

    return create_snapshot_with_mis(
        version=1,
        mis_data=mis_data,
        mis_evidence=mis_evidence
    )


@pytest.fixture
def full_snapshot(test_data):
    """Create snapshot with both MIS and LMIS data."""
    from app.services.data_sources.snapshot import create_snapshot_with_pair

    tables, evidence = test_data
    mis_data = tables['mis']
    lmis_data = tables['lmis']
    mis_evidence = evidence['mis']
    lmis_evidence = evidence['lmis']

    # Create snapshot with both MIS and LMIS
    return create_snapshot_with_pair(
        version=1,
        mis_data=mis_data,
        lmis_data=lmis_data,
        mis_evidence=mis_evidence,
        lmis_evidence=lmis_evidence
    )


class TestEngineInfrastructure:
    """Test cross-check engine infrastructure."""

    def test_all_60_rules_registered(self):
        """Verify all 60 CCIDs are registered (1-71 excluding gaps)."""
        expected_ccids = set(range(1, 72)) - {15, 21, 22, 34, 35, 36, 43, 44, 45, 46, 47}
        assert len(expected_ccids) == 60, "Should have exactly 60 CCIDs"

        registered_ccids = set(_RULE_REGISTRY.keys())
        assert registered_ccids == expected_ccids, (
            f"Registered CCIDs don't match expected. "
            f"Missing: {expected_ccids - registered_ccids}, "
            f"Extra: {registered_ccids - expected_ccids}"
        )

    def test_run_all_checks_structure(self, mis_snapshot):
        """Verify run_all_checks returns correct structure."""
        result = run_all_checks(mis_snapshot, year=2026, period='annual')

        assert 'checks' in result
        assert 'summary' in result
        assert 'timestamp' in result

        assert isinstance(result['checks'], list)
        assert len(result['checks']) == 60

        summary = result['summary']
        assert 'totalChecks' in summary
        assert 'passed' in summary
        assert 'failed' in summary
        assert 'errors' in summary
        assert 'totalFailures' in summary
        assert summary['totalChecks'] == 60

    def test_run_single_check(self, mis_snapshot):
        """Verify run_check works for individual CCID."""
        result = run_check(1, mis_snapshot, year=2026, period='annual')

        assert 'ccid' in result
        assert 'description' in result
        assert 'category' in result
        assert 'status' in result
        assert 'failureCount' in result
        assert 'failures' in result

        assert result['ccid'] == 1
        assert result['status'] in ['pass', 'fail', 'error']

    def test_run_check_invalid_ccid(self, mis_snapshot):
        """Verify error raised for unregistered CCID."""
        with pytest.raises(ValueError, match="CCID 999 not implemented"):
            run_check(999, mis_snapshot)


class TestMISContactRules:
    """Test MIS contact/registration rules (CCIDs 1-14, 16-20, 23-33, 37-42, 48-50)."""

    def test_ccid_01_service_at_registered_date(self, mis_snapshot):
        """CCID 1: Not get Service at Registered Date."""
        result = run_check(1, mis_snapshot, year=2026)

        assert result['ccid'] == 1
        assert result['description'] == "Not get Service at Registered Date"
        assert result['category'] == "MIS - Contact"
        assert result['status'] in ['pass', 'fail']

        if result['status'] == 'fail':
            assert result['failureCount'] > 0
            assert len(result['failures']) == result['failureCount']
            # Verify clue format
            assert 'clue' in result['failures'][0]
            assert 'Client' in result['failures'][0]['clue']

    def test_ccid_02_no_condom_distributed(self, mis_snapshot):
        """CCID 2: No Condom Distributed."""
        result = run_check(2, mis_snapshot, year=2026)

        assert result['ccid'] == 2
        assert result['description'] == "No Condom Distributed"
        assert result['category'] == "MIS - Distribution"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_03_no_syringe_distributed(self, mis_snapshot):
        """CCID 3: No NS(3cc,1cc,LDS) Distributed."""
        result = run_check(3, mis_snapshot, year=2026)

        assert result['ccid'] == 3
        assert result['description'] == "No NS(3cc,1cc,LDS) Distributed"
        assert result['category'] == "MIS - Distribution"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_04_b_testing_to_positive(self, mis_snapshot):
        """CCID 4: B testing to previously B Positive or Vaccinated."""
        result = run_check(4, mis_snapshot, year=2026)

        assert result['ccid'] == 4
        assert result['description'] == "B testing to previously B Positive or Vaccinated"
        assert result['category'] == "MIS - Hep B"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_05_c_testing_to_positive(self, mis_snapshot):
        """CCID 5: C testing to previously C Positive."""
        result = run_check(5, mis_snapshot, year=2026)

        assert result['ccid'] == 5
        assert result['description'] == "C testing to previously C Positive"
        assert result['category'] == "MIS - Hep C"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_06_hiv_testing_to_positive(self, mis_snapshot):
        """CCID 6: HIV testing to previously HIV Positive."""
        result = run_check(6, mis_snapshot, year=2026)

        assert result['ccid'] == 6
        assert result['description'] == "HIV testing to previously HIV Positive"
        assert result['category'] == "MIS - HIV and ART"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_07_art_no_code(self, mis_snapshot):
        """CCID 7: ART still taking but no ART Code."""
        result = run_check(7, mis_snapshot, year=2026)

        assert result['ccid'] == 7
        assert result['description'] == "ART still taking but no ART Code"
        assert result['category'] == "MIS - HIV and ART"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_08_mmt_no_code(self, mis_snapshot):
        """CCID 8: MMT Still taking but no MMT Code."""
        result = run_check(8, mis_snapshot, year=2026)

        assert result['ccid'] == 8
        assert result['description'] == "MMT Still taking but no MMT Code"
        assert result['category'] == "MIS - Methadone"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_09_table_differences(self, mis_snapshot):
        """CCID 9: Risk, Age, Gender and Township difference among tables."""
        result = run_check(9, mis_snapshot, year=2026)

        assert result['ccid'] == 9
        assert result['description'] == "Risk, Age, Gender and Township difference among tables"
        assert result['category'] == "MIS - Contact"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_10_plha_tb_screening(self, mis_snapshot):
        """CCID 10: PLHA who need HIV/TB Screening."""
        result = run_check(10, mis_snapshot, year=2026)

        assert result['ccid'] == 10
        assert result['description'] == "PLHA who need HIV/TB Screening"
        assert result['category'] == "MIS - TB & HIV/TB"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_11_no_tb_screening(self, mis_snapshot):
        """CCID 11: Registered but no TB screening."""
        result = run_check(11, mis_snapshot, year=2026)

        assert result['ccid'] == 11
        assert result['description'] == "Registered but no TB screening"
        assert result['category'] == "MIS - TB & HIV/TB"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_12_b_testing_count_mismatch(self, mis_snapshot):
        """CCID 12: Count of B testing in Service different with count in Testing & Results."""
        result = run_check(12, mis_snapshot, year=2026)

        assert result['ccid'] == 12
        assert result['description'] == "Count of B testing in Service different with count of B testing in Testing & Results"
        assert result['category'] == "MIS - Hep B"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_13_c_testing_count_mismatch(self, mis_snapshot):
        """CCID 13: Count of C testing in Service different with count in Testing & Results."""
        result = run_check(13, mis_snapshot, year=2026)

        assert result['ccid'] == 13
        assert result['description'] == "Count of C testing in Service different with count of C testing inTesting & Results"
        assert result['category'] == "MIS - Hep C"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_14_hiv_testing_count_mismatch(self, mis_snapshot):
        """CCID 14: Count of HIV testing in Service different with count in Testing & Results."""
        result = run_check(14, mis_snapshot, year=2026)

        assert result['ccid'] == 14
        assert result['description'] == "Count of HIV testing in Service different with count of HIV testing in Testing & Results"
        assert result['category'] == "MIS - HIV and ART"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_16_multiple_hiv_positive(self, mis_snapshot):
        """CCID 16: Multiple HIV Positive."""
        result = run_check(16, mis_snapshot, year=2026)

        assert result['ccid'] == 16
        assert result['status'] in ['pass', 'fail']

    def test_ccid_17_multiple_hbv_positive(self, mis_snapshot):
        """CCID 17: Multiple Hep B Positive."""
        result = run_check(17, mis_snapshot, year=2026)

        assert result['ccid'] == 17
        assert result['status'] in ['pass', 'fail']

    def test_ccid_18_multiple_hcv_positive(self, mis_snapshot):
        """CCID 18: Multiple Hep C Positive."""
        result = run_check(18, mis_snapshot, year=2026)

        assert result['ccid'] == 18
        assert result['status'] in ['pass', 'fail']

    def test_ccid_19_hiv_result_mismatch(self, mis_snapshot):
        """CCID 19: HIV Result mismatch."""
        result = run_check(19, mis_snapshot, year=2026)

        assert result['ccid'] == 19
        assert result['status'] in ['pass', 'fail']

    def test_ccid_20_hbv_result_mismatch(self, mis_snapshot):
        """CCID 20: Hep B Result mismatch."""
        result = run_check(20, mis_snapshot, year=2026)

        assert result['ccid'] == 20
        assert result['status'] in ['pass', 'fail']

    def test_ccid_23_hcv_result_mismatch(self, mis_snapshot):
        """CCID 23: Hep C Result mismatch."""
        result = run_check(23, mis_snapshot, year=2026)

        assert result['ccid'] == 23
        assert result['status'] in ['pass', 'fail']

    def test_ccid_24_syphilis_result_mismatch(self, mis_snapshot):
        """CCID 24: Syphilis Result mismatch."""
        result = run_check(24, mis_snapshot, year=2026)

        assert result['ccid'] == 24
        assert result['status'] in ['pass', 'fail']

    def test_ccid_25_hiv_referral_date_mismatch(self, mis_snapshot):
        """CCID 25: HIV+ Referral date mismatch."""
        result = run_check(25, mis_snapshot, year=2026)

        assert result['ccid'] == 25
        assert result['status'] in ['pass', 'fail']

    def test_ccid_26_hbv_referral_date_mismatch(self, mis_snapshot):
        """CCID 26: Hep B+ Referral date mismatch."""
        result = run_check(26, mis_snapshot, year=2026)

        assert result['ccid'] == 26
        assert result['status'] in ['pass', 'fail']

    def test_ccid_27_hcv_referral_date_mismatch(self, mis_snapshot):
        """CCID 27: Hep C+ Referral date mismatch."""
        result = run_check(27, mis_snapshot, year=2026)

        assert result['ccid'] == 27
        assert result['status'] in ['pass', 'fail']

    def test_ccid_28_syphilis_referral_date_mismatch(self, mis_snapshot):
        """CCID 28: Syphilis+ Referral date mismatch."""
        result = run_check(28, mis_snapshot, year=2026)

        assert result['ccid'] == 28
        assert result['status'] in ['pass', 'fail']

    def test_ccid_29_hiv_positive_no_referral(self, mis_snapshot):
        """CCID 29: HIV+ but no referral."""
        result = run_check(29, mis_snapshot, year=2026)

        assert result['ccid'] == 29
        assert result['status'] in ['pass', 'fail']

    def test_ccid_30_hbv_positive_no_referral(self, mis_snapshot):
        """CCID 30: Hep B+ but no referral."""
        result = run_check(30, mis_snapshot, year=2026)

        assert result['ccid'] == 30
        assert result['status'] in ['pass', 'fail']

    def test_ccid_31_hcv_positive_no_referral(self, mis_snapshot):
        """CCID 31: Hep C+ but no referral."""
        result = run_check(31, mis_snapshot, year=2026)

        assert result['ccid'] == 31
        assert result['status'] in ['pass', 'fail']

    def test_ccid_32_syphilis_positive_no_referral(self, mis_snapshot):
        """CCID 32: Syphilis+ but no referral."""
        result = run_check(32, mis_snapshot, year=2026)

        assert result['ccid'] == 32
        assert result['status'] in ['pass', 'fail']

    def test_ccid_33_duplicate_ccode(self, mis_snapshot):
        """CCID 33: Duplicate CCode."""
        result = run_check(33, mis_snapshot, year=2026)

        assert result['ccid'] == 33
        assert result['status'] in ['pass', 'fail']

    def test_ccid_37_new_client_previous_hiv(self, mis_snapshot):
        """CCID 37: New Client but Previous HIV Status filled."""
        result = run_check(37, mis_snapshot, year=2026)

        assert result['ccid'] == 37
        assert result['status'] in ['pass', 'fail']

    def test_ccid_38_new_client_previous_hbv(self, mis_snapshot):
        """CCID 38: New Client but Previous Hep B Status filled."""
        result = run_check(38, mis_snapshot, year=2026)

        assert result['ccid'] == 38
        assert result['status'] in ['pass', 'fail']

    def test_ccid_39_new_client_previous_hcv(self, mis_snapshot):
        """CCID 39: New Client but Previous Hep C Status filled."""
        result = run_check(39, mis_snapshot, year=2026)

        assert result['ccid'] == 39
        assert result['status'] in ['pass', 'fail']

    def test_ccid_40_inconsistent_risk_category(self, mis_snapshot):
        """CCID 40: Inconsistent Risk Category."""
        result = run_check(40, mis_snapshot, year=2026)

        assert result['ccid'] == 40
        assert result['status'] in ['pass', 'fail']

    def test_ccid_41_age_mismatch(self, mis_snapshot):
        """CCID 41: Age mismatch between Client and Service."""
        result = run_check(41, mis_snapshot, year=2026)

        assert result['ccid'] == 41
        assert result['status'] in ['pass', 'fail']

    def test_ccid_42_gender_mismatch(self, mis_snapshot):
        """CCID 42: Gender mismatch between Client and Service."""
        result = run_check(42, mis_snapshot, year=2026)

        assert result['ccid'] == 42
        assert result['status'] in ['pass', 'fail']

    def test_ccid_48_service_date_before_registration(self, mis_snapshot):
        """CCID 48: Service date before registration date."""
        result = run_check(48, mis_snapshot, year=2026)

        assert result['ccid'] == 48
        assert result['status'] in ['pass', 'fail']

    def test_ccid_49_testing_date_before_service(self, mis_snapshot):
        """CCID 49: Testing date before service date."""
        result = run_check(49, mis_snapshot, year=2026)

        assert result['ccid'] == 49
        assert result['status'] in ['pass', 'fail']

    def test_ccid_50_referral_date_before_testing(self, mis_snapshot):
        """CCID 50: Referral date before testing date."""
        result = run_check(50, mis_snapshot, year=2026)

        assert result['ccid'] == 50
        assert result['status'] in ['pass', 'fail']


class TestMISLMISReconciliationRules:
    """Test MIS-LMIS reconciliation rules (CCIDs 51-63)."""

    def test_ccid_51_condom_reconciliation(self, full_snapshot):
        """CCID 51: different between MIS and LMIS (Determine)."""
        result = run_check(51, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 51
        assert result['description'] == "different between MIS and LMIS (Determine)"
        assert result['category'] == "MIS-LMIS Reconciliation"
        assert result['status'] in ['pass', 'fail']

    def test_ccid_52_syringe_3cc_reconciliation(self, full_snapshot):
        """CCID 52: MIS NS 3cc vs LMIS."""
        result = run_check(52, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 52
        assert result['status'] in ['pass', 'fail']

    def test_ccid_53_syringe_1cc_reconciliation(self, full_snapshot):
        """CCID 53: MIS NS 1cc vs LMIS."""
        result = run_check(53, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 53
        assert result['status'] in ['pass', 'fail']

    def test_ccid_54_syringe_lds_reconciliation(self, full_snapshot):
        """CCID 54: MIS NS LDS vs LMIS."""
        result = run_check(54, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 54
        assert result['status'] in ['pass', 'fail']

    def test_ccid_55_hiv_test_reconciliation(self, full_snapshot):
        """CCID 55: MIS HIV testing vs LMIS."""
        result = run_check(55, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 55
        assert result['status'] in ['pass', 'fail']

    def test_ccid_56_hbv_test_reconciliation(self, full_snapshot):
        """CCID 56: MIS Hep B testing vs LMIS."""
        result = run_check(56, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 56
        assert result['status'] in ['pass', 'fail']

    def test_ccid_57_hcv_test_reconciliation(self, full_snapshot):
        """CCID 57: MIS Hep C testing vs LMIS."""
        result = run_check(57, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 57
        assert result['status'] in ['pass', 'fail']

    def test_ccid_58_syphilis_test_reconciliation(self, full_snapshot):
        """CCID 58: MIS Syphilis testing vs LMIS."""
        result = run_check(58, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 58
        assert result['status'] in ['pass', 'fail']

    def test_ccid_59_methadone_reconciliation(self, full_snapshot):
        """CCID 59: MIS Methadone vs LMIS."""
        result = run_check(59, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 59
        assert result['status'] in ['pass', 'fail']

    def test_ccid_60_art_hiv_reconciliation(self, full_snapshot):
        """CCID 60: MIS ART (HIV) vs LMIS."""
        result = run_check(60, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 60
        assert result['status'] in ['pass', 'fail']

    def test_ccid_61_art_hbv_reconciliation(self, full_snapshot):
        """CCID 61: MIS ART (Hep B) vs LMIS."""
        result = run_check(61, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 61
        assert result['status'] in ['pass', 'fail']

    def test_ccid_62_art_hcv_reconciliation(self, full_snapshot):
        """CCID 62: MIS ART (Hep C) vs LMIS."""
        result = run_check(62, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 62
        assert result['status'] in ['pass', 'fail']

    def test_ccid_63_pep_reconciliation(self, full_snapshot):
        """CCID 63: MIS PEP vs LMIS."""
        result = run_check(63, full_snapshot, year=2026, reconciliation_month='2026-05')

        assert result['ccid'] == 63
        assert result['status'] in ['pass', 'fail']

    def test_reconciliation_requires_month(self, full_snapshot):
        """Reconciliation rules should handle missing month gracefully."""
        # Without reconciliation_month, reconciliation rules should return pass with 0 failures
        result = run_check(51, full_snapshot, year=2026)
        assert result['status'] == 'pass'
        assert result['failureCount'] == 0


class TestMISAdditionalRules:
    """Test additional MIS validation rules (CCIDs 64-71)."""

    def test_ccid_64_missing_township(self, mis_snapshot):
        """CCID 64: Missing Township."""
        result = run_check(64, mis_snapshot, year=2026)

        assert result['ccid'] == 64
        assert result['status'] in ['pass', 'fail']

    def test_ccid_65_invalid_risk_combination(self, mis_snapshot):
        """CCID 65: Invalid Risk combination."""
        result = run_check(65, mis_snapshot, year=2026)

        assert result['ccid'] == 65
        assert result['status'] in ['pass', 'fail']

    def test_ccid_66_service_without_distribution(self, mis_snapshot):
        """CCID 66: Service without any distribution."""
        result = run_check(66, mis_snapshot, year=2026)

        assert result['ccid'] == 66
        assert result['status'] in ['pass', 'fail']

    def test_ccid_67_testing_without_counseling(self, mis_snapshot):
        """CCID 67: Testing without pre/post counseling."""
        result = run_check(67, mis_snapshot, year=2026)

        assert result['ccid'] == 67
        assert result['status'] in ['pass', 'fail']

    def test_ccid_68_positive_without_confirmation(self, mis_snapshot):
        """CCID 68: Positive result without confirmation testing."""
        result = run_check(68, mis_snapshot, year=2026)

        assert result['ccid'] == 68
        assert result['status'] in ['pass', 'fail']

    def test_ccid_69_art_without_positive(self, mis_snapshot):
        """CCID 69: ART provided without positive result."""
        result = run_check(69, mis_snapshot, year=2026)

        assert result['ccid'] == 69
        assert result['status'] in ['pass', 'fail']

    def test_ccid_70_nap_retesting_sequence(self, mis_snapshot):
        """CCID 70: NAP retesting sequence validation."""
        result = run_check(70, mis_snapshot, year=2026)

        assert result['ccid'] == 70
        assert result['status'] in ['pass', 'fail']

    def test_ccid_71_duplicate_hiv_testing(self, mis_snapshot):
        """CCID 71: Second/later HIV testing for NAP retesting."""
        result = run_check(71, mis_snapshot, year=2026)

        assert result['ccid'] == 71
        assert result['status'] in ['pass', 'fail']


class TestPeriodHandling:
    """Test period-specific handling across rules."""

    def test_annual_period(self, mis_snapshot):
        """Test checks with annual period."""
        result = run_all_checks(mis_snapshot, year=2026, period='annual')
        assert result['summary']['totalChecks'] == 60

    def test_jan_jun_period(self, mis_snapshot):
        """Test checks with Jan-Jun period."""
        result = run_all_checks(mis_snapshot, year=2026, period='jan-jun')
        assert result['summary']['totalChecks'] == 60

    def test_jul_dec_period(self, mis_snapshot):
        """Test checks with Jul-Dec period."""
        result = run_all_checks(mis_snapshot, year=2026, period='jul-dec')
        assert result['summary']['totalChecks'] == 60

    def test_different_years(self, mis_snapshot):
        """Test checks respect year parameter."""
        result_2026 = run_all_checks(mis_snapshot, year=2026)
        result_2025 = run_all_checks(mis_snapshot, year=2025)

        # Both should run, but may have different failure counts
        assert result_2026['summary']['totalChecks'] == 60
        assert result_2025['summary']['totalChecks'] == 60


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_empty_snapshot(self):
        """Test with empty snapshot (no data loaded)."""
        from app.services.data_sources.snapshot import create_empty_snapshot

        empty_snapshot = create_empty_snapshot(version=1)
        result = run_all_checks(empty_snapshot, year=2026)

        # All rules should pass with no data (no violations found)
        assert result['summary']['totalChecks'] == 60
        assert result['summary']['passed'] == 60

    def test_check_result_structure(self, mis_snapshot):
        """Verify every check returns proper structure."""
        result = run_all_checks(mis_snapshot, year=2026)

        for check in result['checks']:
            assert 'ccid' in check
            assert 'description' in check
            assert 'category' in check
            assert 'status' in check
            assert 'failureCount' in check
            assert 'failures' in check

            assert isinstance(check['ccid'], int)
            assert isinstance(check['description'], str)
            assert isinstance(check['category'], str)
            assert check['status'] in ['pass', 'fail', 'error']
            assert isinstance(check['failureCount'], int)
            assert isinstance(check['failures'], list)

            # Failure count must match failures list length
            assert check['failureCount'] == len(check['failures'])

            # Each failure must have a clue
            for failure in check['failures']:
                assert 'clue' in failure
                assert isinstance(failure['clue'], str)

    def test_reconciliation_month_format(self, full_snapshot):
        """Test reconciliation rules with different month formats."""
        # Valid format
        result1 = run_check(51, full_snapshot, year=2026, reconciliation_month='2026-05')
        assert result1['status'] in ['pass', 'fail']

        # No month (should pass with 0 failures)
        result2 = run_check(51, full_snapshot, year=2026, reconciliation_month=None)
        assert result2['status'] == 'pass'

        # Invalid format (should handle gracefully)
        result3 = run_check(51, full_snapshot, year=2026, reconciliation_month='invalid')
        assert result3['status'] == 'pass'  # No matching records


class TestIntegrationWithWP05AAndWP05B:
    """Test integration scenarios with clinical and logistics services."""

    def test_cross_checks_use_clinical_data(self, mis_snapshot):
        """Verify cross-checks can access clinical tables."""
        # Rules that check Client table
        result = run_check(1, mis_snapshot, year=2026)
        assert result['ccid'] == 1

        # Rules that check Service table
        result = run_check(2, mis_snapshot, year=2026)
        assert result['ccid'] == 2

        # Rules that check HIV table
        result = run_check(7, mis_snapshot, year=2026)
        assert result['ccid'] == 7

    def test_cross_checks_use_logistics_data(self, full_snapshot):
        """Verify reconciliation rules access LMIS tables."""
        # Condom reconciliation
        result = run_check(51, full_snapshot, year=2026, reconciliation_month='2026-05')
        assert result['ccid'] == 51
        assert result['category'] == "MIS-LMIS Reconciliation"

        # Syringe reconciliation
        result = run_check(52, full_snapshot, year=2026, reconciliation_month='2026-05')
        assert result['ccid'] == 52

    def test_all_checks_complete_successfully(self, full_snapshot):
        """Verify all 60 checks complete without errors."""
        result = run_all_checks(full_snapshot, year=2026, reconciliation_month='2026-05')

        # Should have no errors (checks may pass or fail, but not error)
        assert result['summary']['errors'] == 0

        # Total should be passed + failed = 60
        total_decided = result['summary']['passed'] + result['summary']['failed']
        assert total_decided == 60
