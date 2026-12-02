"""Unit tests for Clinical KPIs Batch 09 (R.No 81-90).

Tests NS returns, condom distribution, OST referrals (MMT/BPN),
overdose management, and HE service indicators.

Test Structure:
- R.No 81: NS return (sum of 3 columns from 02IService)
- R.No 82: Condom (sum from 02IService)
- R.No 83: MMT referrals (count from 03RService, Service=1)
- R.No 84: BPN referrals (count from 03RService, Service=18)
- R.No 85: Overdose (count from 02IService, PHC=4)
- R.No 86: PSEA Training (sessions + participants from 04HEService, Service=12)
- R.No 87: PSEA Session (sessions + participants from 04HEService, Service=18)
- R.No 88: YPO Supervision (count from 04HEService, Service=17)
- R.No 89: HE Session (count from 04HEService, Service=1)
- R.No 90: PE Training (count from 04HEService, Service=2)
"""

import pytest
from datetime import datetime
from backend.app.services.clinical.kpis.batch_09 import (
    calculate_r_no_81,
    calculate_r_no_82,
    calculate_r_no_83,
    calculate_r_no_84,
    calculate_r_no_85,
    calculate_r_no_86,
    calculate_r_no_87,
    calculate_r_no_88,
    calculate_r_no_89,
    calculate_r_no_90,
)


class MockSnapshot:
    """Mock DataSnapshot for testing."""

    def __init__(self, mis_data):
        self.mis_data = mis_data


class TestRNo81NSReturn:
    """Test R.No 81: NS return calculation."""

    def test_ns_return_sum_all_columns(self):
        """Test summing all three NS return columns."""
        snapshot = MockSnapshot({
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-03-15', 'NSReturn_3cc': 10, 'NR 1cc': 5, 'NSReturnlds': 3},
                {'CCode': '20260002', 'ISDate': '2026-04-20', 'NSReturn_3cc': 8, 'NR 1cc': 4, 'NSReturnlds': 2},
                {'CCode': '20260003', 'ISDate': '2026-05-10', 'NSReturn_3cc': 12, 'NR 1cc': 6, 'NSReturnlds': 4},
            ]
        })

        result = calculate_r_no_81(snapshot, period='annual', year=2026)

        # Total: (10+5+3) + (8+4+2) + (12+6+4) = 18 + 14 + 22 = 54
        assert result['value'] == 54
        assert result['id'] == 'ns_return'
        assert result['category'] == 'NS return'

    def test_ns_return_handles_none_values(self):
        """Test handling of None/missing values."""
        snapshot = MockSnapshot({
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-03-15', 'NSReturn_3cc': 10, 'NR 1cc': None, 'NSReturnlds': 3},
                {'CCode': '20260002', 'ISDate': '2026-04-20', 'NSReturn_3cc': None, 'NR 1cc': 5, 'NSReturnlds': None},
                {'CCode': '20260003', 'ISDate': '2026-05-10', 'NSReturn_3cc': 8, 'NR 1cc': 4, 'NSReturnlds': 2},
            ]
        })

        result = calculate_r_no_81(snapshot, period='annual', year=2026)

        # Total: (10+0+3) + (0+5+0) + (8+4+2) = 13 + 5 + 14 = 32
        assert result['value'] == 32

    def test_ns_return_period_filtering(self):
        """Test filtering by period (jan-jun)."""
        snapshot = MockSnapshot({
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-03-15', 'NSReturn_3cc': 10, 'NR 1cc': 5, 'NSReturnlds': 3},
                {'CCode': '20260002', 'ISDate': '2026-07-20', 'NSDate': 8, 'NR 1cc': 4, 'NSReturnlds': 2},  # Jul-Dec
                {'CCode': '20260003', 'ISDate': '2026-05-10', 'NSReturn_3cc': 12, 'NR 1cc': 6, 'NSReturnlds': 4},
            ]
        })

        result = calculate_r_no_81(snapshot, period='jan-jun', year=2026)

        # Only first and third records: (10+5+3) + (12+6+4) = 18 + 22 = 40
        assert result['value'] == 40


class TestRNo82Condom:
    """Test R.No 82: Condom distribution calculation."""

    def test_condom_sum(self):
        """Test summing condom distribution."""
        snapshot = MockSnapshot({
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-03-15', 'Condom': 50},
                {'CCode': '20260002', 'ISDate': '2026-04-20', 'Condom': 30},
                {'CCode': '20260003', 'ISDate': '2026-05-10', 'Condom': 45},
            ]
        })

        result = calculate_r_no_82(snapshot, period='annual', year=2026)

        # Total: 50 + 30 + 45 = 125
        assert result['value'] == 125
        assert result['id'] == 'condom'
        assert result['category'] == 'Condom'

    def test_condom_handles_none_values(self):
        """Test handling of None/missing values."""
        snapshot = MockSnapshot({
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-03-15', 'Condom': 50},
                {'CCode': '20260002', 'ISDate': '2026-04-20', 'Condom': None},
                {'CCode': '20260003', 'ISDate': '2026-05-10', 'Condom': 45},
            ]
        })

        result = calculate_r_no_82(snapshot, period='annual', year=2026)

        # Total: 50 + 0 + 45 = 95
        assert result['value'] == 95

    def test_condom_period_filtering(self):
        """Test filtering by period (jul-dec)."""
        snapshot = MockSnapshot({
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-03-15', 'Condom': 50},  # Jan-Jun
                {'CCode': '20260002', 'ISDate': '2026-08-20', 'Condom': 30},  # Jul-Dec
                {'CCode': '20260003', 'ISDate': '2026-09-10', 'Condom': 45},  # Jul-Dec
            ]
        })

        result = calculate_r_no_82(snapshot, period='jul-dec', year=2026)

        # Only second and third: 30 + 45 = 75
        assert result['value'] == 75


class TestRNo83MMT:
    """Test R.No 83: MMT referrals calculation."""

    def test_mmt_count(self):
        """Test counting MMT referrals (Service=1)."""
        snapshot = MockSnapshot({
            '01Client': [
                {'CCode': '20260001', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
                {'CCode': '20260002', 'Risk1': 2, 'Sex': 2, 'SPoint': 2},
                {'CCode': '20260003', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
            ],
            '03RService': [
                {'CCode': '20260001', 'Service': 1, 'DateFr': '2026-03-15'},  # MMT
                {'CCode': '20260002', 'Service': 1, 'DateFr': '2026-04-20'},  # MMT
                {'CCode': '20260003', 'Service': 2, 'DateFr': '2026-05-10'},  # ART (not MMT)
            ]
        })

        result = calculate_r_no_83(snapshot, period='annual', year=2026)

        # Count: 2 MMT referrals (Service=1)
        assert result['value'] == 2
        assert result['id'] == 'mmt'
        assert result['category'] == 'MMT'

    def test_mmt_period_filtering(self):
        """Test filtering by period."""
        snapshot = MockSnapshot({
            '01Client': [
                {'CCode': '20260001', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
                {'CCode': '20260002', 'Risk1': 2, 'Sex': 2, 'SPoint': 2},
            ],
            '03RService': [
                {'CCode': '20260001', 'Service': 1, 'DateFr': '2026-03-15'},  # Jan-Jun
                {'CCode': '20260002', 'Service': 1, 'DateFr': '2026-08-20'},  # Jul-Dec
            ]
        })

        result = calculate_r_no_83(snapshot, period='jan-jun', year=2026)

        # Only first record
        assert result['value'] == 1


class TestRNo84BPN:
    """Test R.No 84: BPN referrals calculation."""

    def test_bpn_count(self):
        """Test counting BPN referrals (Service=18)."""
        snapshot = MockSnapshot({
            '01Client': [
                {'CCode': '20260001', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
                {'CCode': '20260002', 'Risk1': 2, 'Sex': 2, 'SPoint': 2},
                {'CCode': '20260003', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
            ],
            '03RService': [
                {'CCode': '20260001', 'Service': 18, 'DateFr': '2026-03-15'},  # BPN
                {'CCode': '20260002', 'Service': 18, 'DateFr': '2026-04-20'},  # BPN
                {'CCode': '20260003', 'Service': 1, 'DateFr': '2026-05-10'},   # MMT (not BPN)
            ]
        })

        result = calculate_r_no_84(snapshot, period='annual', year=2026)

        # Count: 2 BPN referrals (Service=18)
        assert result['value'] == 2
        assert result['id'] == 'bpn'
        assert result['category'] == 'BPN'

    def test_bpn_period_filtering(self):
        """Test filtering by period."""
        snapshot = MockSnapshot({
            '01Client': [
                {'CCode': '20260001', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
                {'CCode': '20260002', 'Risk1': 2, 'Sex': 2, 'SPoint': 2},
            ],
            '03RService': [
                {'CCode': '20260001', 'Service': 18, 'DateFr': '2026-03-15'},  # Jan-Jun
                {'CCode': '20260002', 'Service': 18, 'DateFr': '2026-09-20'},  # Jul-Dec
            ]
        })

        result = calculate_r_no_84(snapshot, period='jul-dec', year=2026)

        # Only second record
        assert result['value'] == 1


class TestRNo85Overdose:
    """Test R.No 85: Overdose case management calculation."""

    def test_overdose_count(self):
        """Test counting overdose cases (PHC=4)."""
        snapshot = MockSnapshot({
            '01Client': [
                {'CCode': '20260001', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
                {'CCode': '20260002', 'Risk1': 2, 'Sex': 2, 'SPoint': 2},
                {'CCode': '20260003', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
            ],
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-03-15', 'PHC': 4},  # Overdose
                {'CCode': '20260002', 'ISDate': '2026-04-20', 'PHC': 4},  # Overdose
                {'CCode': '20260003', 'ISDate': '2026-05-10', 'PHC': 1},  # Not overdose
            ]
        })

        result = calculate_r_no_85(snapshot, period='annual', year=2026)

        # Count: 2 overdose cases (PHC=4)
        assert result['value'] == 2
        assert result['id'] == 'overdose'
        assert result['category'] == 'Overdose'

    def test_overdose_period_filtering(self):
        """Test filtering by period."""
        snapshot = MockSnapshot({
            '01Client': [
                {'CCode': '20260001', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
                {'CCode': '20260002', 'Risk1': 2, 'Sex': 2, 'SPoint': 2},
            ],
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-02-15', 'PHC': 4},  # Jan-Jun
                {'CCode': '20260002', 'ISDate': '2026-10-20', 'PHC': 4},  # Jul-Dec
            ]
        })

        result = calculate_r_no_85(snapshot, period='jan-jun', year=2026)

        # Only first record
        assert result['value'] == 1


class TestRNo86PSEATraining:
    """Test R.No 86: PSEA Training (sessions + participants)."""

    def test_psea_training_sessions_and_participants(self):
        """Test counting sessions and participants."""
        snapshot = MockSnapshot({
            '04HEService': [
                {'Service': 12, 'Male': 10, 'Female': 8},   # PSEA training
                {'Service': 12, 'Male': 5, 'Female': 7},    # PSEA training
                {'Service': 1, 'Male': 20, 'Female': 15},   # Not PSEA training
            ]
        })

        result = calculate_r_no_86(snapshot, period='annual', year=2026)

        # Sessions: 2, Participants: (10+8) + (5+7) = 18 + 12 = 30
        # Total: 2 + 30 = 32
        assert result['value'] == 32
        assert result['id'] == 'psea_training'
        assert result['category'] == 'Training'
        assert result['components']['sessions'] == 2
        assert result['components']['participants'] == 30

    def test_psea_training_handles_none_values(self):
        """Test handling of None/missing participant values."""
        snapshot = MockSnapshot({
            '04HEService': [
                {'Service': 12, 'Male': 10, 'Female': None},
                {'Service': 12, 'Male': None, 'Female': 7},
                {'Service': 12, 'Male': 5, 'Female': 5},
            ]
        })

        result = calculate_r_no_86(snapshot, period='annual', year=2026)

        # Sessions: 3, Participants: (10+0) + (0+7) + (5+5) = 10 + 7 + 10 = 27
        # Total: 3 + 27 = 30
        assert result['value'] == 30
        assert result['components']['sessions'] == 3
        assert result['components']['participants'] == 27


class TestRNo87PSEASession:
    """Test R.No 87: PSEA Session (sessions + participants)."""

    def test_psea_session_sessions_and_participants(self):
        """Test counting sessions and participants."""
        snapshot = MockSnapshot({
            '04HEService': [
                {'Service': 18, 'Male': 15, 'Female': 12},  # PSEA session
                {'Service': 18, 'Male': 8, 'Female': 10},   # PSEA session
                {'Service': 12, 'Male': 20, 'Female': 15},  # Not PSEA session (training)
            ]
        })

        result = calculate_r_no_87(snapshot, period='annual', year=2026)

        # Sessions: 2, Participants: (15+12) + (8+10) = 27 + 18 = 45
        # Total: 2 + 45 = 47
        assert result['value'] == 47
        assert result['id'] == 'psea_session'
        assert result['category'] == 'Session'
        assert result['components']['sessions'] == 2
        assert result['components']['participants'] == 45

    def test_psea_session_handles_none_values(self):
        """Test handling of None/missing participant values."""
        snapshot = MockSnapshot({
            '04HEService': [
                {'Service': 18, 'Male': 15, 'Female': None},
                {'Service': 18, 'Male': None, 'Female': 10},
            ]
        })

        result = calculate_r_no_87(snapshot, period='annual', year=2026)

        # Sessions: 2, Participants: (15+0) + (0+10) = 15 + 10 = 25
        # Total: 2 + 25 = 27
        assert result['value'] == 27
        assert result['components']['sessions'] == 2
        assert result['components']['participants'] == 25


class TestRNo88YPOSupervision:
    """Test R.No 88: YPO Supervision calculation."""

    def test_ypo_supervision_count(self):
        """Test counting YPO supervision sessions."""
        snapshot = MockSnapshot({
            '04HEService': [
                {'Service': 17},  # YPO supervision
                {'Service': 17},  # YPO supervision
                {'Service': 1},   # Not YPO supervision
                {'Service': 17},  # YPO supervision
            ]
        })

        result = calculate_r_no_88(snapshot, period='annual', year=2026)

        # Count: 3 YPO supervision sessions
        assert result['value'] == 3
        assert result['id'] == 'ypo_supervision'
        assert result['category'] == 'Supervision'


class TestRNo89HESession:
    """Test R.No 89: HE Session calculation."""

    def test_he_session_count(self):
        """Test counting HE/IEC/BCC sessions."""
        snapshot = MockSnapshot({
            '04HEService': [
                {'Service': 1},   # HE session
                {'Service': 1},   # HE session
                {'Service': 2},   # Not HE session (PE training)
                {'Service': 1},   # HE session
            ]
        })

        result = calculate_r_no_89(snapshot, period='annual', year=2026)

        # Count: 3 HE sessions
        assert result['value'] == 3
        assert result['id'] == 'he_session'
        assert result['category'] == 'Session'


class TestRNo90PETraining:
    """Test R.No 90: PE Training calculation."""

    def test_pe_training_count(self):
        """Test counting PE training sessions."""
        snapshot = MockSnapshot({
            '04HEService': [
                {'Service': 2},   # PE training
                {'Service': 1},   # Not PE training (HE session)
                {'Service': 2},   # PE training
                {'Service': 2},   # PE training
            ]
        })

        result = calculate_r_no_90(snapshot, period='annual', year=2026)

        # Count: 3 PE training sessions
        assert result['value'] == 3
        assert result['id'] == 'pe_training'
        assert result['category'] == 'Training'


class TestBatch09Integration:
    """Integration tests for Batch 09."""

    def test_all_batch_9_calculations(self):
        """Test that all R.No 81-90 calculations run without error."""
        snapshot = MockSnapshot({
            '01Client': [
                {'CCode': '20260001', 'Risk1': 1, 'Sex': 1, 'SPoint': 1},
                {'CCode': '20260002', 'Risk1': 2, 'Sex': 2, 'SPoint': 2},
            ],
            '02IService': [
                {'CCode': '20260001', 'ISDate': '2026-03-15', 'NSReturn_3cc': 10, 'NR 1cc': 5, 'NSReturnlds': 3, 'Condom': 50, 'PHC': 4},
                {'CCode': '20260002', 'ISDate': '2026-04-20', 'NSReturn_3cc': 8, 'NR 1cc': 4, 'NSReturnlds': 2, 'Condom': 30, 'PHC': 1},
            ],
            '03RService': [
                {'CCode': '20260001', 'Service': 1, 'DateFr': '2026-03-15'},   # MMT
                {'CCode': '20260002', 'Service': 18, 'DateFr': '2026-04-20'},  # BPN
            ],
            '04HEService': [
                {'Service': 12, 'Male': 10, 'Female': 8},   # PSEA training
                {'Service': 18, 'Male': 15, 'Female': 12},  # PSEA session
                {'Service': 17},                             # YPO supervision
                {'Service': 1},                              # HE session
                {'Service': 2},                              # PE training
            ]
        })

        # Run all calculations
        results = []
        results.append(calculate_r_no_81(snapshot))
        results.append(calculate_r_no_82(snapshot))
        results.append(calculate_r_no_83(snapshot))
        results.append(calculate_r_no_84(snapshot))
        results.append(calculate_r_no_85(snapshot))
        results.append(calculate_r_no_86(snapshot))
        results.append(calculate_r_no_87(snapshot))
        results.append(calculate_r_no_88(snapshot))
        results.append(calculate_r_no_89(snapshot))
        results.append(calculate_r_no_90(snapshot))

        # Verify all returned valid results
        assert len(results) == 10
        for result in results:
            assert 'id' in result
            assert 'name' in result
            assert 'category' in result
            assert 'value' in result
            assert 'breakdown' in result
            assert isinstance(result['value'], int)
