"""Unit tests for Clinical KPIs Batch 10 (R.No 91-98).

Tests Active PE, ICG Session/Member, ART+MMT co-treatment,
and HIV co-infections (TB, HBV, HCV).
"""

import pytest
from datetime import datetime
from backend.app.services.clinical.kpis.batch_10 import (
    calculate_r_no_91,
    calculate_r_no_92,
    calculate_r_no_93,
    calculate_r_no_94,
    calculate_r_no_95,
    calculate_r_no_96,
    calculate_r_no_97,
    calculate_r_no_98,
)


class MockSnapshot:
    """Mock DataSnapshot for testing."""

    def __init__(self, mis_data):
        self.mis_data = mis_data


# Test R.No 91: Active PE


def test_r_no_91_active_pe_last_month_snapshot():
    """Test R.No 91: Counts distinct active PE in last month only."""
    snapshot = MockSnapshot({
        'PE': [
            {'PECode': 'PE001', 'Status': 1, 'PEDate': datetime(2026, 12, 15)},  # Active, Dec
            {'PECode': 'PE002', 'Status': 1, 'PEDate': datetime(2026, 12, 20)},  # Active, Dec
            {'PECode': 'PE003', 'Status': 0, 'PEDate': datetime(2026, 12, 10)},  # Inactive, Dec
            {'PECode': 'PE004', 'Status': 1, 'PEDate': datetime(2026, 11, 15)},  # Active, Nov (not last month)
            {'PECode': 'PE001', 'Status': 1, 'PEDate': datetime(2026, 12, 25)},  # Duplicate PE001
        ],
        '01Client': []
    })

    result = calculate_r_no_91(snapshot, 'annual', 2026)

    assert result['value'] == 2  # Only PE001 and PE002 (distinct, active, in Dec)
    assert result['id'] == 'active_pe'
    assert result['category'] == 'PE'


def test_r_no_91_jan_jun_period():
    """Test R.No 91: Last month for jan-jun is June."""
    snapshot = MockSnapshot({
        'PE': [
            {'PECode': 'PE001', 'Status': 1, 'PEDate': datetime(2026, 6, 15)},   # June (last month)
            {'PECode': 'PE002', 'Status': 1, 'PEDate': datetime(2026, 5, 20)},   # May (not last month)
            {'PECode': 'PE003', 'Status': 1, 'PEDate': datetime(2026, 6, 25)},   # June
        ],
        '01Client': []
    })

    result = calculate_r_no_91(snapshot, 'jan-jun', 2026)

    assert result['value'] == 2  # Only PE001 and PE003 in June


# Test R.No 92: ICG Session


def test_r_no_92_icg_session_count():
    """Test R.No 92: Counts ICG sessions (Service=6)."""
    snapshot = MockSnapshot({
        '04HEService': [
            {'CCode': 'C001', 'Service': 6, 'HEDate': datetime(2026, 3, 10)},
            {'CCode': 'C002', 'Service': 6, 'HEDate': datetime(2026, 4, 15)},
            {'CCode': 'C003', 'Service': 5, 'HEDate': datetime(2026, 3, 20)},  # Different service
            {'CCode': 'C001', 'Service': 6, 'HEDate': datetime(2026, 5, 5)},   # Another session
        ],
        '01Client': [
            {'CCode': 'C001', 'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},
            {'CCode': 'C002', 'Genders': 2, 'Age': 25, 'SPoint': 2, 'Risk1': 2},
            {'CCode': 'C003', 'Genders': 1, 'Age': 28, 'SPoint': 1, 'Risk1': 1},
        ]
    })

    result = calculate_r_no_92(snapshot, 'annual', 2026)

    assert result['value'] == 3  # 3 ICG sessions (Service=6)
    assert result['id'] == 'icg_session'
    assert result['category'] == 'ICG'


# Test R.No 93: ICG Member


def test_r_no_93_icg_member_last_month_snapshot():
    """Test R.No 93: Counts distinct active ICG members in last month only."""
    snapshot = MockSnapshot({
        'ICG': [
            {'ICGCode': 'ICG001', 'Status': 1, 'ICGDate': datetime(2026, 12, 15)},  # Active, Dec
            {'ICGCode': 'ICG002', 'Status': 1, 'ICGDate': datetime(2026, 12, 20)},  # Active, Dec
            {'ICGCode': 'ICG003', 'Status': 0, 'ICGDate': datetime(2026, 12, 10)},  # Inactive, Dec
            {'ICGCode': 'ICG004', 'Status': 1, 'ICGDate': datetime(2026, 11, 15)},  # Active, Nov (not last month)
            {'ICGCode': 'ICG001', 'Status': 1, 'ICGDate': datetime(2026, 12, 25)},  # Duplicate ICG001
        ],
        '01Client': []
    })

    result = calculate_r_no_93(snapshot, 'annual', 2026)

    assert result['value'] == 2  # Only ICG001 and ICG002 (distinct, active, in Dec)
    assert result['id'] == 'icg_member'
    assert result['category'] == 'ICG'


# Test R.No 94: ART+MMT


def test_r_no_94_art_mmt_cotreatment():
    """Test R.No 94: Counts clients on both ART and MMT."""
    snapshot = MockSnapshot({
        '03RService': [
            # Client C001: on both ART and MMT
            {'CCode': 'C001', 'Service': 2, 'TreatmentDate': datetime(2026, 3, 10), 'DateFr': datetime(2026, 3, 10)},  # ART
            {'CCode': 'C001', 'Service': 1, 'TreatmentDate': datetime(2026, 3, 15), 'DateFr': datetime(2026, 3, 15)},  # MMT
            # Client C002: on both ART and MMT
            {'CCode': 'C002', 'Service': 2, 'TreatmentDate': datetime(2026, 4, 5), 'DateFr': datetime(2026, 4, 5)},   # ART
            {'CCode': 'C002', 'Service': 1, 'TreatmentDate': datetime(2026, 4, 10), 'DateFr': datetime(2026, 4, 10)},  # MMT
            # Client C003: ART only
            {'CCode': 'C003', 'Service': 2, 'TreatmentDate': datetime(2026, 5, 1), 'DateFr': datetime(2026, 5, 1)},   # ART
            # Client C004: MMT only
            {'CCode': 'C004', 'Service': 1, 'TreatmentDate': datetime(2026, 6, 1), 'DateFr': datetime(2026, 6, 1)},   # MMT
            # Client C005: ART but no treatment date
            {'CCode': 'C005', 'Service': 2, 'TreatmentDate': None, 'DateFr': datetime(2026, 7, 1)},
        ],
        '01Client': [
            {'CCode': 'C001', 'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},
            {'CCode': 'C002', 'Genders': 2, 'Age': 35, 'SPoint': 2, 'Risk1': 2},
            {'CCode': 'C003', 'Genders': 1, 'Age': 28, 'SPoint': 1, 'Risk1': 1},
            {'CCode': 'C004', 'Genders': 2, 'Age': 32, 'SPoint': 2, 'Risk1': 2},
            {'CCode': 'C005', 'Genders': 1, 'Age': 27, 'SPoint': 1, 'Risk1': 1},
        ]
    })

    result = calculate_r_no_94(snapshot, 'annual', 2026)

    assert result['value'] == 2  # Only C001 and C002 on both ART and MMT
    assert result['id'] == 'art_mmt'
    assert result['category'] == 'ART+MMT'
    assert result['breakdown']['riskGroup']['PWID'] == 1  # C001
    assert result['breakdown']['riskGroup']['PWUD'] == 1  # C002


# Test R.No 95: HIV-TB Co-infection


def test_r_no_95_hiv_tb_coinfection():
    """Test R.No 95: Counts HIV-TB co-infection cases."""
    snapshot = MockSnapshot({
        '03RService': [
            {'CCode': 'C001', 'Service': 5, 'TreatmentDate': datetime(2026, 3, 10), 'DateFr': datetime(2026, 3, 10)},
            {'CCode': 'C002', 'Service': 5, 'TreatmentDate': datetime(2026, 4, 15), 'DateFr': datetime(2026, 4, 15)},
            {'CCode': 'C003', 'Service': 5, 'TreatmentDate': None, 'DateFr': datetime(2026, 5, 1)},  # No treatment
            {'CCode': 'C004', 'Service': 2, 'TreatmentDate': datetime(2026, 6, 1), 'DateFr': datetime(2026, 6, 1)},  # Different service
        ],
        '01Client': [
            {'CCode': 'C001', 'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},
            {'CCode': 'C002', 'Genders': 2, 'Age': 35, 'SPoint': 2, 'Risk1': 2},
            {'CCode': 'C003', 'Genders': 1, 'Age': 28, 'SPoint': 1, 'Risk1': 1},
            {'CCode': 'C004', 'Genders': 2, 'Age': 32, 'SPoint': 2, 'Risk1': 2},
        ]
    })

    result = calculate_r_no_95(snapshot, 'annual', 2026)

    assert result['value'] == 2  # C001 and C002 (Service=5 with TreatmentDate)
    assert result['id'] == 'hiv_tb_coinfection'
    assert result['category'] == 'Co-infection'


# Test R.No 96: HIV-HBV Co-infection


def test_r_no_96_hiv_hbv_coinfection_from_baseline():
    """Test R.No 96: Detects HIV-HBV co-infection from baseline status."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 1, 'Previous HBV Status': 1, 'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},  # Both baseline
            {'CCode': 'C002', 'Previous HTC Status': 1, 'Previous HBV Status': 0, 'Genders': 2, 'Age': 35, 'SPoint': 2, 'Risk1': 2},  # HIV only
            {'CCode': 'C003', 'Previous HTC Status': 0, 'Previous HBV Status': 1, 'Genders': 1, 'Age': 28, 'SPoint': 1, 'Risk1': 1},  # HBV only
        ],
        '05HIV': []
    })

    result = calculate_r_no_96(snapshot, 'annual', 2026)

    assert result['value'] == 1  # Only C001 has both
    assert result['id'] == 'hiv_hbv_coinfection'


def test_r_no_96_hiv_hbv_coinfection_from_tests():
    """Test R.No 96: Detects HIV-HBV co-infection from test results."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 0, 'Previous HBV Status': 0, 'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},
            {'CCode': 'C002', 'Previous HTC Status': 0, 'Previous HBV Status': 0, 'Genders': 2, 'Age': 35, 'SPoint': 2, 'Risk1': 2},
        ],
        '05HIV': [
            # C001: HIV positive test
            {'CCode': 'C001', 'Testing_for': 1, 'Results': 1, 'HDate': datetime(2026, 3, 10)},
            # C001: HBV positive test
            {'CCode': 'C001', 'Testing_for': 2, 'Results': 1, 'HDate': datetime(2026, 3, 15)},
            # C002: HIV positive only
            {'CCode': 'C002', 'Testing_for': 1, 'Results': 1, 'HDate': datetime(2026, 4, 5)},
        ]
    })

    result = calculate_r_no_96(snapshot, 'annual', 2026)

    assert result['value'] == 1  # Only C001 has both HIV+ and HBV+ tests


def test_r_no_96_hiv_hbv_mixed_sources():
    """Test R.No 96: Accepts mixed baseline and test results."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 1, 'Previous HBV Status': 0, 'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},  # HIV baseline
        ],
        '05HIV': [
            # C001: HBV positive test (HIV from baseline)
            {'CCode': 'C001', 'Testing_for': 2, 'Results': 1, 'HDate': datetime(2026, 3, 15)},
        ]
    })

    result = calculate_r_no_96(snapshot, 'annual', 2026)

    assert result['value'] == 1  # C001 has HIV (baseline) + HBV (test)


# Test R.No 97: HIV-HCV Co-infection


def test_r_no_97_hiv_hcv_coinfection_from_baseline():
    """Test R.No 97: Detects HIV-HCV co-infection from baseline status."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 1, 'Previous HCV Status': 1, 'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},  # Both baseline
            {'CCode': 'C002', 'Previous HTC Status': 1, 'Previous HCV Status': 0, 'Genders': 2, 'Age': 35, 'SPoint': 2, 'Risk1': 2},  # HIV only
            {'CCode': 'C003', 'Previous HTC Status': 0, 'Previous HCV Status': 1, 'Genders': 1, 'Age': 28, 'SPoint': 1, 'Risk1': 1},  # HCV only
        ],
        '05HIV': []
    })

    result = calculate_r_no_97(snapshot, 'annual', 2026)

    assert result['value'] == 1  # Only C001 has both
    assert result['id'] == 'hiv_hcv_coinfection'


def test_r_no_97_hiv_hcv_coinfection_from_tests():
    """Test R.No 97: Detects HIV-HCV co-infection from test results."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 0, 'Previous HCV Status': 0, 'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},
        ],
        '05HIV': [
            # C001: HIV positive test (Testing_for=1)
            {'CCode': 'C001', 'Testing_for': 1, 'Results': 1, 'HDate': datetime(2026, 3, 10)},
            # C001: HCV positive test (Testing_for=4)
            {'CCode': 'C001', 'Testing_for': 4, 'Results': 1, 'HDate': datetime(2026, 3, 20)},
        ]
    })

    result = calculate_r_no_97(snapshot, 'annual', 2026)

    assert result['value'] == 1  # C001 has both HIV+ and HCV+ tests


# Test R.No 98: HIV-HBV-HCV Triple Co-infection


def test_r_no_98_triple_coinfection_from_baseline():
    """Test R.No 98: Detects triple co-infection from baseline status."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 1, 'Previous HBV Status': 1, 'Previous HCV Status': 1,
             'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},  # All three baseline
            {'CCode': 'C002', 'Previous HTC Status': 1, 'Previous HBV Status': 1, 'Previous HCV Status': 0,
             'Genders': 2, 'Age': 35, 'SPoint': 2, 'Risk1': 2},  # Only HIV+HBV
            {'CCode': 'C003', 'Previous HTC Status': 1, 'Previous HBV Status': 0, 'Previous HCV Status': 1,
             'Genders': 1, 'Age': 28, 'SPoint': 1, 'Risk1': 1},  # Only HIV+HCV
        ],
        '05HIV': []
    })

    result = calculate_r_no_98(snapshot, 'annual', 2026)

    assert result['value'] == 1  # Only C001 has all three
    assert result['id'] == 'hiv_hbv_hcv_coinfection'


def test_r_no_98_triple_coinfection_from_tests():
    """Test R.No 98: Detects triple co-infection from test results."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 0, 'Previous HBV Status': 0, 'Previous HCV Status': 0,
             'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},
        ],
        '05HIV': [
            # C001: HIV positive test
            {'CCode': 'C001', 'Testing_for': 1, 'Results': 1, 'HDate': datetime(2026, 3, 10)},
            # C001: HBV positive test
            {'CCode': 'C001', 'Testing_for': 2, 'Results': 1, 'HDate': datetime(2026, 3, 15)},
            # C001: HCV positive test
            {'CCode': 'C001', 'Testing_for': 4, 'Results': 1, 'HDate': datetime(2026, 3, 20)},
        ]
    })

    result = calculate_r_no_98(snapshot, 'annual', 2026)

    assert result['value'] == 1  # C001 has all three infections


def test_r_no_98_triple_coinfection_mixed_sources():
    """Test R.No 98: Accepts mixed baseline and test results."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 1, 'Previous HBV Status': 0, 'Previous HCV Status': 1,
             'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},  # HIV and HCV from baseline
        ],
        '05HIV': [
            # C001: HBV positive test (HIV+HCV from baseline)
            {'CCode': 'C001', 'Testing_for': 2, 'Results': 1, 'HDate': datetime(2026, 3, 15)},
        ]
    })

    result = calculate_r_no_98(snapshot, 'annual', 2026)

    assert result['value'] == 1  # C001 has all three: HIV (baseline) + HBV (test) + HCV (baseline)


def test_r_no_98_no_triple_if_missing_one():
    """Test R.No 98: Requires all three infections."""
    snapshot = MockSnapshot({
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 1, 'Previous HBV Status': 1, 'Previous HCV Status': 0,
             'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},  # Missing HCV
            {'CCode': 'C002', 'Previous HTC Status': 1, 'Previous HBV Status': 0, 'Previous HCV Status': 1,
             'Genders': 2, 'Age': 35, 'SPoint': 2, 'Risk1': 2},  # Missing HBV
            {'CCode': 'C003', 'Previous HTC Status': 0, 'Previous HBV Status': 1, 'Previous HCV Status': 1,
             'Genders': 1, 'Age': 28, 'SPoint': 1, 'Risk1': 1},  # Missing HIV
        ],
        '05HIV': []
    })

    result = calculate_r_no_98(snapshot, 'annual', 2026)

    assert result['value'] == 0  # No client has all three


# Integration test


def test_batch_10_integration():
    """Integration test for all Batch 10 KPIs."""
    snapshot = MockSnapshot({
        'PE': [
            {'PECode': 'PE001', 'Status': 1, 'PEDate': datetime(2026, 12, 15)},
            {'PECode': 'PE002', 'Status': 1, 'PEDate': datetime(2026, 12, 20)},
        ],
        'ICG': [
            {'ICGCode': 'ICG001', 'Status': 1, 'ICGDate': datetime(2026, 12, 15)},
            {'ICGCode': 'ICG002', 'Status': 1, 'ICGDate': datetime(2026, 12, 20)},
            {'ICGCode': 'ICG003', 'Status': 1, 'ICGDate': datetime(2026, 12, 25)},
        ],
        '04HEService': [
            {'CCode': 'C001', 'Service': 6, 'HEDate': datetime(2026, 3, 10)},
            {'CCode': 'C002', 'Service': 6, 'HEDate': datetime(2026, 4, 15)},
        ],
        '03RService': [
            # C001: ART+MMT
            {'CCode': 'C001', 'Service': 2, 'TreatmentDate': datetime(2026, 3, 10), 'DateFr': datetime(2026, 3, 10)},
            {'CCode': 'C001', 'Service': 1, 'TreatmentDate': datetime(2026, 3, 15), 'DateFr': datetime(2026, 3, 15)},
            # C002: HIV-TB
            {'CCode': 'C002', 'Service': 5, 'TreatmentDate': datetime(2026, 4, 5), 'DateFr': datetime(2026, 4, 5)},
        ],
        '01Client': [
            {'CCode': 'C001', 'Previous HTC Status': 1, 'Previous HBV Status': 1, 'Previous HCV Status': 1,
             'Genders': 1, 'Age': 30, 'SPoint': 1, 'Risk1': 1},  # Triple co-infection
            {'CCode': 'C002', 'Previous HTC Status': 1, 'Previous HBV Status': 0, 'Previous HCV Status': 0,
             'Genders': 2, 'Age': 35, 'SPoint': 2, 'Risk1': 2},
        ],
        '05HIV': []
    })

    # Test all 8 KPIs
    r91 = calculate_r_no_91(snapshot, 'annual', 2026)
    r92 = calculate_r_no_92(snapshot, 'annual', 2026)
    r93 = calculate_r_no_93(snapshot, 'annual', 2026)
    r94 = calculate_r_no_94(snapshot, 'annual', 2026)
    r95 = calculate_r_no_95(snapshot, 'annual', 2026)
    r96 = calculate_r_no_96(snapshot, 'annual', 2026)
    r97 = calculate_r_no_97(snapshot, 'annual', 2026)
    r98 = calculate_r_no_98(snapshot, 'annual', 2026)

    # Verify results
    assert r91['value'] == 2  # 2 active PE
    assert r92['value'] == 2  # 2 ICG sessions
    assert r93['value'] == 3  # 3 active ICG members
    assert r94['value'] == 1  # 1 on ART+MMT (C001)
    assert r95['value'] == 1  # 1 HIV-TB (C002)
    assert r96['value'] == 1  # 1 HIV-HBV (C001)
    assert r97['value'] == 1  # 1 HIV-HCV (C001)
    assert r98['value'] == 1  # 1 triple co-infection (C001)

    # Verify all have correct structure
    for result in [r91, r92, r93, r94, r95, r96, r97, r98]:
        assert 'id' in result
        assert 'name' in result
        assert 'category' in result
        assert 'value' in result
        assert 'breakdown' in result
