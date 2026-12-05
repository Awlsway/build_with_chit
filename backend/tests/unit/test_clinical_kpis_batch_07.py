"""Unit tests for Clinical KPIs Batch 07 (R.No 61-70).

Tests HCV and TB referral/treatment calculations across risk groups.
"""

import pytest
from datetime import datetime
from backend.app.services.clinical.kpis.batch_07 import (
    calculate_r_no_61,
    calculate_r_no_62,
    calculate_r_no_63,
    calculate_r_no_64,
    calculate_r_no_65,
    calculate_r_no_66,
    calculate_r_no_67,
    calculate_r_no_68,
    calculate_r_no_69,
    calculate_r_no_70,
)


class MockSnapshot:
    """Mock DataSnapshot for testing."""

    def __init__(self, mis_data):
        self.mis_data = mis_data


@pytest.fixture
def sample_clients():
    """Sample client data with various risk groups."""
    return [
        {'CCode': 'C001', 'Risk1': 1, 'Sex': 1, 'YOB': 1990},  # PWID, Male
        {'CCode': 'C002', 'Risk1': 2, 'Sex': 2, 'YOB': 1985},  # PWUD, Female
        {'CCode': 'C003', 'Risk1': 3, 'Sex': 1, 'YOB': 1995},  # SP, Male
        {'CCode': 'C004', 'Risk1': 1, 'Sex': 2, 'YOB': 1992},  # PWID, Female
        {'CCode': 'C005', 'Risk1': 2, 'Sex': 1, 'YOB': 1988},  # PWUD, Male
        {'CCode': 'C006', 'Risk1': 4, 'Sex': 2, 'YOB': 1993},  # Other, Female
    ]


@pytest.fixture
def hcv_referral_data():
    """Sample HCV referral data (03RService with Service=15)."""
    return [
        # PWID HCV referrals
        {'CCode': 'C001', 'Service': 15, 'DateFr': datetime(2026, 3, 15), 'TreatmentDate': None},
        {'CCode': 'C004', 'Service': 15, 'DateFr': datetime(2026, 7, 10), 'TreatmentDate': datetime(2026, 8, 5)},
        # PWUD - not in this batch
        {'CCode': 'C002', 'Service': 15, 'DateFr': datetime(2026, 5, 20), 'TreatmentDate': None},
        # Other service codes (not HCV)
        {'CCode': 'C001', 'Service': 4, 'DateFr': datetime(2026, 4, 10), 'TreatmentDate': None},
    ]


@pytest.fixture
def tb_referral_data():
    """Sample TB referral data (03RService with Service=4)."""
    return [
        # PWID TB referrals
        {'CCode': 'C001', 'Service': 4, 'DateFr': datetime(2026, 2, 10), 'TreatmentDate': None},
        {'CCode': 'C004', 'Service': 4, 'DateFr': datetime(2026, 6, 15), 'TreatmentDate': datetime(2026, 7, 1)},
        # PWUD TB referrals
        {'CCode': 'C002', 'Service': 4, 'DateFr': datetime(2026, 3, 20), 'TreatmentDate': None},
        {'CCode': 'C005', 'Service': 4, 'DateFr': datetime(2026, 8, 10), 'TreatmentDate': datetime(2026, 9, 5)},
        # SP/PT/FM/other TB referrals
        {'CCode': 'C003', 'Service': 4, 'DateFr': datetime(2026, 4, 5), 'TreatmentDate': None},
        {'CCode': 'C006', 'Service': 4, 'DateFr': datetime(2026, 9, 12), 'TreatmentDate': datetime(2026, 10, 1)},
        # Other service codes (not TB)
        {'CCode': 'C001', 'Service': 15, 'DateFr': datetime(2026, 5, 10), 'TreatmentDate': None},
    ]


@pytest.fixture
def hepatitis_test_data():
    """Sample hepatitis test data for R.No 61 (depends on R.No 59, 60)."""
    return [
        # PWUD HCV(+) - R.No 59
        {'CCode': 'C002', 'Results': 1, 'Testing_for': 4, 'ISDate': datetime(2026, 4, 10)},
        {'CCode': 'C005', 'Results': 1, 'Testing_for': 4, 'ISDate': datetime(2026, 7, 15)},
        # SP/PT/FM/other HCV(+) - R.No 60
        {'CCode': 'C003', 'Results': 1, 'Testing_for': 4, 'ISDate': datetime(2026, 5, 20)},
        {'CCode': 'C006', 'Results': 1, 'Testing_for': 4, 'ISDate': datetime(2026, 8, 25)},
        # PWID HCV(+) - not part of OVP
        {'CCode': 'C001', 'Results': 1, 'Testing_for': 4, 'ISDate': datetime(2026, 3, 5)},
    ]


def test_r_no_61_ovp_hcv_positive_aggregate(sample_clients, hepatitis_test_data):
    """Test R.No 61: OVP HCV(+) - sum of R.No 59 + 60."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '05HIV': hepatitis_test_data,
    })

    result = calculate_r_no_61(snapshot, 'annual', 2026)

    # Should aggregate PWUD (2) + SP/PT/FM/other (2) = 4
    assert result['id'] == 'hcv_positive_ovp'
    assert result['name'] == 'HCV(+) (OVP)'
    assert result['category'] == 'HCV(+)'
    assert result['value'] == 4
    assert 'breakdown' in result


def test_r_no_62_pwid_hcv_refer(sample_clients, hcv_referral_data):
    """Test R.No 62: PWID HCV refer."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': hcv_referral_data,
    })

    result = calculate_r_no_62(snapshot, 'annual', 2026)

    # Should count 2 PWID HCV referrals (C001, C004)
    assert result['id'] == 'hcv_refer_pwid'
    assert result['name'] == 'HCV refer (PWID)'
    assert result['category'] == 'HCV refer'
    assert result['value'] == 2
    assert 'breakdown' in result


def test_r_no_63_pwid_hcv_treat(sample_clients, hcv_referral_data):
    """Test R.No 63: PWID HCV treat (TreatmentDate not null)."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': hcv_referral_data,
    })

    result = calculate_r_no_63(snapshot, 'annual', 2026)

    # Should count 1 PWID with TreatmentDate (C004)
    assert result['id'] == 'hcv_treat_pwid'
    assert result['name'] == 'HCV treat (PWID)'
    assert result['category'] == 'HCV treat'
    assert result['value'] == 1
    assert 'breakdown' in result


def test_r_no_64_pwid_tb_refer(sample_clients, tb_referral_data):
    """Test R.No 64: PWID TB refer."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_64(snapshot, 'annual', 2026)

    # Should count 2 PWID TB referrals (C001, C004)
    assert result['id'] == 'tb_refer_pwid'
    assert result['name'] == 'TB refer (PWID)'
    assert result['category'] == 'TB refer'
    assert result['value'] == 2
    assert 'breakdown' in result


def test_r_no_65_pwud_tb_refer(sample_clients, tb_referral_data):
    """Test R.No 65: PWUD TB refer."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_65(snapshot, 'annual', 2026)

    # Should count 2 PWUD TB referrals (C002, C005)
    assert result['id'] == 'tb_refer_pwud'
    assert result['name'] == 'TB refer (PWUD)'
    assert result['category'] == 'TB refer'
    assert result['value'] == 2
    assert 'breakdown' in result


def test_r_no_66_other_tb_refer(sample_clients, tb_referral_data):
    """Test R.No 66: SP/PT/FM/other TB refer."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_66(snapshot, 'annual', 2026)

    # Should count 2 other TB referrals (C003, C006)
    assert result['id'] == 'tb_refer_other'
    assert result['name'] == 'TB refer (SP/PT/FM/other)'
    assert result['category'] == 'TB refer'
    assert result['value'] == 2
    assert 'breakdown' in result


def test_r_no_67_ovp_tb_refer_aggregate(sample_clients, tb_referral_data):
    """Test R.No 67: OVP TB refer - sum of R.No 65 + 66."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_67(snapshot, 'annual', 2026)

    # Should aggregate PWUD (2) + SP/PT/FM/other (2) = 4
    assert result['id'] == 'tb_refer_ovp'
    assert result['name'] == 'TB refer (OVP)'
    assert result['category'] == 'TB refer'
    assert result['value'] == 4
    assert 'breakdown' in result


def test_r_no_68_pwid_tb_treat(sample_clients, tb_referral_data):
    """Test R.No 68: PWID TB treat (TreatmentDate not null)."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_68(snapshot, 'annual', 2026)

    # Should count 1 PWID with TreatmentDate (C004)
    assert result['id'] == 'tb_treat_pwid'
    assert result['name'] == 'TB treat (PWID)'
    assert result['category'] == 'TB treat'
    assert result['value'] == 1
    assert 'breakdown' in result


def test_r_no_69_pwud_tb_treat(sample_clients, tb_referral_data):
    """Test R.No 69: PWUD TB treat (TreatmentDate not null)."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_69(snapshot, 'annual', 2026)

    # Should count 1 PWUD with TreatmentDate (C005)
    assert result['id'] == 'tb_treat_pwud'
    assert result['name'] == 'TB treat (PWUD)'
    assert result['category'] == 'TB treat'
    assert result['value'] == 1
    assert 'breakdown' in result


def test_r_no_70_other_tb_treat(sample_clients, tb_referral_data):
    """Test R.No 70: SP/PT/FM/other TB treat (TreatmentDate not null)."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_70(snapshot, 'annual', 2026)

    # Should count 1 other with TreatmentDate (C006)
    assert result['id'] == 'tb_treat_other'
    assert result['name'] == 'TB treat (SP/PT/FM/other)'
    assert result['category'] == 'TB treat'
    assert result['value'] == 1
    assert 'breakdown' in result


def test_period_filtering_jan_jun(sample_clients, tb_referral_data):
    """Test period filtering for jan-jun."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_64(snapshot, 'jan-jun', 2026)

    # Should only count referrals in Jan-Jun (C001: Feb, C004: June)
    assert result['value'] == 2


def test_period_filtering_jul_dec(sample_clients, tb_referral_data):
    """Test period filtering for jul-dec."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    result = calculate_r_no_65(snapshot, 'jul-dec', 2026)

    # Should only count referrals in Jul-Dec (C005: Aug)
    assert result['value'] == 1


def test_treatment_vs_referral_count(sample_clients, tb_referral_data):
    """Test that treatment count <= referral count."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    # PWID
    refer_result = calculate_r_no_64(snapshot, 'annual', 2026)
    treat_result = calculate_r_no_68(snapshot, 'annual', 2026)
    assert treat_result['value'] <= refer_result['value']

    # PWUD
    refer_result = calculate_r_no_65(snapshot, 'annual', 2026)
    treat_result = calculate_r_no_69(snapshot, 'annual', 2026)
    assert treat_result['value'] <= refer_result['value']

    # Other
    refer_result = calculate_r_no_66(snapshot, 'annual', 2026)
    treat_result = calculate_r_no_70(snapshot, 'annual', 2026)
    assert treat_result['value'] <= refer_result['value']


def test_missing_client_data(hcv_referral_data):
    """Test handling of referrals with missing client data."""
    snapshot = MockSnapshot({
        '01Client': [],  # No clients
        '03RService': hcv_referral_data,
    })

    result = calculate_r_no_62(snapshot, 'annual', 2026)

    # Should return 0 when no matching clients
    assert result['value'] == 0


def test_null_treatment_date_exclusion(sample_clients):
    """Test that null TreatmentDate is excluded from treatment counts."""
    referrals = [
        {'CCode': 'C001', 'Service': 4, 'DateFr': datetime(2026, 3, 10), 'TreatmentDate': None},
        {'CCode': 'C004', 'Service': 4, 'DateFr': datetime(2026, 4, 15), 'TreatmentDate': None},
    ]

    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': referrals,
    })

    result = calculate_r_no_68(snapshot, 'annual', 2026)

    # Should return 0 when all TreatmentDates are null
    assert result['value'] == 0


def test_service_code_filtering(sample_clients):
    """Test that only correct service codes are counted."""
    mixed_services = [
        {'CCode': 'C001', 'Service': 4, 'DateFr': datetime(2026, 3, 10), 'TreatmentDate': None},   # TB
        {'CCode': 'C001', 'Service': 15, 'DateFr': datetime(2026, 3, 11), 'TreatmentDate': None},  # HCV
        {'CCode': 'C001', 'Service': 2, 'DateFr': datetime(2026, 3, 12), 'TreatmentDate': None},   # ART
        {'CCode': 'C004', 'Service': 4, 'DateFr': datetime(2026, 3, 13), 'TreatmentDate': None},   # TB
    ]

    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': mixed_services,
    })

    # TB referrals (Service=4)
    tb_result = calculate_r_no_64(snapshot, 'annual', 2026)
    assert tb_result['value'] == 2  # Only C001 and C004 with Service=4

    # HCV referrals (Service=15)
    hcv_result = calculate_r_no_62(snapshot, 'annual', 2026)
    assert hcv_result['value'] == 1  # Only C001 with Service=15


def test_aggregate_validation(sample_clients, tb_referral_data):
    """Test that aggregate KPIs sum component KPIs correctly."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    # R.No 67 should equal R.No 65 + R.No 66
    r65 = calculate_r_no_65(snapshot, 'annual', 2026)
    r66 = calculate_r_no_66(snapshot, 'annual', 2026)
    r67 = calculate_r_no_67(snapshot, 'annual', 2026)

    assert r67['value'] == r65['value'] + r66['value']


def test_risk_group_isolation(sample_clients, tb_referral_data):
    """Test that risk groups are properly isolated."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': tb_referral_data,
    })

    # Get all risk group counts
    pwid = calculate_r_no_64(snapshot, 'annual', 2026)
    pwud = calculate_r_no_65(snapshot, 'annual', 2026)
    other = calculate_r_no_66(snapshot, 'annual', 2026)

    # Total unique referrals in data
    total_tb_referrals = len([r for r in tb_referral_data if r.get('Service') == 4])

    # Sum of risk groups should equal total (no overlap)
    assert pwid['value'] + pwud['value'] + other['value'] == total_tb_referrals


def test_empty_data(sample_clients):
    """Test handling of empty referral data."""
    snapshot = MockSnapshot({
        '01Client': sample_clients,
        '03RService': [],
    })

    result = calculate_r_no_64(snapshot, 'annual', 2026)

    assert result['value'] == 0
    assert result['breakdown']['gender']['Male'] == 0
    assert result['breakdown']['gender']['Female'] == 0
