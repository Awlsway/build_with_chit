"""Unit tests for Logistics Batch 2 - Consumption & MOS.

Tests Average Monthly Consumption (AMC) and Months of Stock (MOS) calculations
following PHASE_05_LOGISTICS_SPECIFICATIONS.md lines 147-263.

Target: 20-25+ tests covering:
- AMC calculation and rounding
- AMC zero handling
- MOS calculation and rounding
- MOS zero average handling
- Stock status thresholds
- Essential-level aggregation
- Integration with Batch 1
"""

import pytest
from datetime import datetime
from app.services.logistics.consumption import (
    calculate_consumption,
    get_essential_consumption,
)
from app.services.logistics.mos import (
    calculate_mos,
    determine_stock_status,
    get_essential_mos,
    get_items_by_status,
    get_critical_items,
    get_warning_items,
    get_optimal_items,
)
from app.services.logistics.transaction_replay import replay_transactions
from app.services.logistics.helpers import (
    build_descriptions_map,
    build_essentials_map,
)


# ============================================================================
# Test Fixtures - Minimal Controlled Data
# ============================================================================

@pytest.fixture
def mock_item_balances():
    """Mock item balances from replay_transactions() with controlled values."""
    return {
        101: {
            'desID': 101,
            'description': '5ml Syringe',
            'eid': 1,
            'essentialName': 'Syringes',
            'totalReceived': 500.0,
            'totalIssued': 300.0,
            'totalConsumed': 120.0,  # AMC should be 20.0 (120 / 6)
            'mainStoreSoh': 200.0,
            'subStoreSoh': 0.0,
            'combinedSoh': 200.0,  # MOS should be 10.0 (200 / 20)
            'lots': []
        },
        102: {
            'desID': 102,
            'description': 'HIV Rapid Test',
            'eid': 2,
            'essentialName': 'HIV Test Kits',
            'totalReceived': 300.0,
            'totalIssued': 200.0,
            'totalConsumed': 125.0,  # AMC should be 20.8 (125 / 6 = 20.833... → 20.8)
            'mainStoreSoh': 50.0,
            'subStoreSoh': 50.0,
            'combinedSoh': 100.0,  # MOS should be 4.8 (100 / 20.8)
            'lots': []
        },
        103: {
            'desID': 103,
            'description': 'Male Condom',
            'eid': 3,
            'essentialName': 'Condoms',
            'totalReceived': 1000.0,
            'totalIssued': 800.0,
            'totalConsumed': 0.0,  # Zero consumption - AMC should be 0.0
            'mainStoreSoh': 100.0,
            'subStoreSoh': 100.0,
            'combinedSoh': 200.0,  # MOS should be 0.0 (zero average)
            'lots': []
        },
        104: {
            'desID': 104,
            'description': 'Paracetamol 500mg',
            'eid': 4,
            'essentialName': 'Pain Relief',
            'totalReceived': 500.0,
            'totalIssued': 480.0,
            'totalConsumed': 240.0,  # AMC should be 40.0 (240 / 6)
            'mainStoreSoh': 10.0,
            'subStoreSoh': 10.0,
            'combinedSoh': 20.0,  # MOS should be 0.5 (20 / 40) - CRITICAL
            'lots': []
        },
        105: {
            'desID': 105,
            'description': 'Cotton Wool',
            'eid': 5,
            'essentialName': 'Medical Supplies',
            'totalReceived': 200.0,
            'totalIssued': 150.0,
            'totalConsumed': 60.0,  # AMC should be 10.0 (60 / 6)
            'mainStoreSoh': 25.0,
            'subStoreSoh': 10.0,
            'combinedSoh': 35.0,  # MOS should be 3.5 (35 / 10) - OPTIMAL
            'lots': []
        },
        106: {
            'desID': 106,
            'description': 'Bandages',
            'eid': 5,
            'essentialName': 'Medical Supplies',
            'totalReceived': 150.0,
            'totalIssued': 120.0,
            'totalConsumed': 72.0,  # AMC should be 12.0 (72 / 6)
            'mainStoreSoh': 15.0,
            'subStoreSoh': 3.0,
            'combinedSoh': 18.0,  # MOS should be 1.5 (18 / 12) - WARNING
            'lots': []
        },
    }


@pytest.fixture
def essentials_data():
    """Minimal Essential table data."""
    return [
        {'EID': 1, 'EssentialName': 'Syringes'},
        {'EID': 2, 'EssentialName': 'HIV Test Kits'},
        {'EID': 3, 'EssentialName': 'Condoms'},
        {'EID': 4, 'EssentialName': 'Pain Relief'},
        {'EID': 5, 'EssentialName': 'Medical Supplies'},
    ]


@pytest.fixture
def descriptions_data():
    """Minimal 2Description table data."""
    return [
        {'DesID': 101, 'Description': '5ml Syringe', 'EID': 1},
        {'DesID': 102, 'Description': 'HIV Rapid Test', 'EID': 2},
        {'DesID': 103, 'Description': 'Male Condom', 'EID': 3},
        {'DesID': 104, 'Description': 'Paracetamol 500mg', 'EID': 4},
        {'DesID': 105, 'Description': 'Cotton Wool', 'EID': 5},
        {'DesID': 106, 'Description': 'Bandages', 'EID': 5},
    ]


# ============================================================================
# AMC Calculation Tests
# ============================================================================

class TestAMCCalculation:
    """Test Average Monthly Consumption calculations."""

    def test_amc_basic_calculation(self, mock_item_balances):
        """AMC = round((totalConsumed / 6) * 10) / 10"""
        result = calculate_consumption(mock_item_balances)

        # 120 / 6 = 20.0
        assert result[101]['averageConsumption'] == 20.0
        # 240 / 6 = 40.0
        assert result[104]['averageConsumption'] == 40.0
        # 60 / 6 = 10.0
        assert result[105]['averageConsumption'] == 10.0

    def test_amc_rounding_one_decimal_place(self, mock_item_balances):
        """AMC should round to exactly one decimal place."""
        result = calculate_consumption(mock_item_balances)

        # 125 / 6 = 20.833... → round(208.333...) / 10 = 208 / 10 = 20.8
        assert result[102]['averageConsumption'] == 20.8

        # 72 / 6 = 12.0
        assert result[106]['averageConsumption'] == 12.0

    def test_amc_zero_consumption(self, mock_item_balances):
        """AMC should be 0.0 when totalConsumed = 0."""
        result = calculate_consumption(mock_item_balances)

        # Zero consumption case
        assert result[103]['averageConsumption'] == 0.0

    def test_amc_custom_period(self, mock_item_balances):
        """AMC should work with custom period_months."""
        # Test with 3-month period
        result = calculate_consumption(mock_item_balances, period_months=3)

        # 120 / 3 = 40.0
        assert result[101]['averageConsumption'] == 40.0
        # 125 / 3 = 41.666... → 41.7
        assert result[102]['averageConsumption'] == 41.7

    def test_amc_preserves_original_fields(self, mock_item_balances):
        """AMC calculation should not modify original fields."""
        original_consumed = mock_item_balances[101]['totalConsumed']
        result = calculate_consumption(mock_item_balances)

        assert result[101]['totalConsumed'] == original_consumed
        assert result[101]['combinedSoh'] == 200.0
        assert 'averageConsumption' in result[101]

    def test_amc_rounding_edge_cases(self):
        """Test AMC rounding with edge case values."""
        item_balances = {
            201: {
                'desID': 201,
                'description': 'Item A',
                'eid': 1,
                'essentialName': 'Category A',
                'totalConsumed': 123.0,  # 123 / 6 = 20.5
                'combinedSoh': 100.0,
                'totalReceived': 200.0,
                'totalIssued': 100.0,
                'mainStoreSoh': 100.0,
                'subStoreSoh': 0.0,
                'lots': []
            },
            202: {
                'desID': 202,
                'description': 'Item B',
                'eid': 1,
                'essentialName': 'Category A',
                'totalConsumed': 127.0,  # 127 / 6 = 21.166... → 21.2
                'combinedSoh': 100.0,
                'totalReceived': 200.0,
                'totalIssued': 100.0,
                'mainStoreSoh': 100.0,
                'subStoreSoh': 0.0,
                'lots': []
            },
            203: {
                'desID': 203,
                'description': 'Item C',
                'eid': 1,
                'essentialName': 'Category A',
                'totalConsumed': 124.0,  # 124 / 6 = 20.666... → 20.7
                'combinedSoh': 100.0,
                'totalReceived': 200.0,
                'totalIssued': 100.0,
                'mainStoreSoh': 100.0,
                'subStoreSoh': 0.0,
                'lots': []
            },
        }

        result = calculate_consumption(item_balances)

        assert result[201]['averageConsumption'] == 20.5
        assert result[202]['averageConsumption'] == 21.2
        assert result[203]['averageConsumption'] == 20.7


class TestEssentialAMC:
    """Test essential-level AMC aggregation."""

    def test_essential_amc_aggregation(self, mock_item_balances):
        """Essential AMC should aggregate totalConsumed across items."""
        result = calculate_consumption(mock_item_balances)
        essential_consumption = get_essential_consumption(result)

        # EID 5 (Medical Supplies) has two items:
        # - Item 105: totalConsumed = 60.0
        # - Item 106: totalConsumed = 72.0
        # Total: 132.0 → AMC = 132 / 6 = 22.0
        assert essential_consumption[5]['totalConsumed'] == 132.0
        assert essential_consumption[5]['averageConsumption'] == 22.0
        assert essential_consumption[5]['itemCount'] == 2

    def test_essential_amc_single_item_category(self, mock_item_balances):
        """Essential with single item should match item AMC."""
        result = calculate_consumption(mock_item_balances)
        essential_consumption = get_essential_consumption(result)

        # EID 1 (Syringes) has one item: totalConsumed = 120.0
        assert essential_consumption[1]['totalConsumed'] == 120.0
        assert essential_consumption[1]['averageConsumption'] == 20.0
        assert essential_consumption[1]['itemCount'] == 1

    def test_essential_amc_zero_consumption(self, mock_item_balances):
        """Essential AMC should be 0.0 when all items have zero consumption."""
        result = calculate_consumption(mock_item_balances)
        essential_consumption = get_essential_consumption(result)

        # EID 3 (Condoms) has zero consumption
        assert essential_consumption[3]['averageConsumption'] == 0.0


# ============================================================================
# MOS Calculation Tests
# ============================================================================

class TestMOSCalculation:
    """Test Months of Stock calculations."""

    def test_mos_basic_calculation(self, mock_item_balances):
        """MOS = round((combinedSoh / averageConsumption) * 10) / 10"""
        # First calculate AMC
        with_amc = calculate_consumption(mock_item_balances)
        result = calculate_mos(with_amc)

        # Item 101: 200 / 20 = 10.0
        assert result[101]['mos'] == 10.0
        # Item 104: 20 / 40 = 0.5
        assert result[104]['mos'] == 0.5
        # Item 105: 35 / 10 = 3.5
        assert result[105]['mos'] == 3.5

    def test_mos_rounding_one_decimal_place(self, mock_item_balances):
        """MOS should round to exactly one decimal place."""
        with_amc = calculate_consumption(mock_item_balances)
        result = calculate_mos(with_amc)

        # Item 102: 100 / 20.8 = 4.8076... → round(48.076...) / 10 = 48 / 10 = 4.8
        assert result[102]['mos'] == 4.8
        # Item 106: 18 / 12 = 1.5
        assert result[106]['mos'] == 1.5

    def test_mos_zero_average_consumption(self, mock_item_balances):
        """MOS should be 0.0 when averageConsumption = 0 (prevents division by zero)."""
        with_amc = calculate_consumption(mock_item_balances)
        result = calculate_mos(with_amc)

        # Item 103: averageConsumption = 0, so MOS = 0
        assert result[103]['mos'] == 0.0

    def test_mos_zero_stock_positive_consumption(self):
        """MOS should be 0.0 when stock is zero but consumption is positive."""
        item_balances = {
            301: {
                'desID': 301,
                'description': 'Out of Stock Item',
                'eid': 1,
                'essentialName': 'Category A',
                'totalConsumed': 120.0,  # AMC = 20.0
                'combinedSoh': 0.0,  # No stock
                'totalReceived': 100.0,
                'totalIssued': 100.0,
                'mainStoreSoh': 0.0,
                'subStoreSoh': 0.0,
                'lots': []
            }
        }

        with_amc = calculate_consumption(item_balances)
        result = calculate_mos(with_amc)

        # 0 / 20.0 = 0.0
        assert result[301]['mos'] == 0.0

    def test_mos_preserves_amc_field(self, mock_item_balances):
        """MOS calculation should preserve averageConsumption field."""
        with_amc = calculate_consumption(mock_item_balances)
        result = calculate_mos(with_amc)

        assert result[101]['averageConsumption'] == 20.0
        assert 'mos' in result[101]
        assert 'status' in result[101]


# ============================================================================
# Stock Status Tests
# ============================================================================

class TestStockStatus:
    """Test stock status determination."""

    def test_status_critical_below_one_month(self):
        """MOS < 1.0 should be 'critical'."""
        assert determine_stock_status(0.0) == "critical"
        assert determine_stock_status(0.5) == "critical"
        assert determine_stock_status(0.9) == "critical"
        assert determine_stock_status(0.99) == "critical"

    def test_status_warning_one_to_two_months(self):
        """1.0 <= MOS < 2.0 should be 'warning'."""
        assert determine_stock_status(1.0) == "warning"
        assert determine_stock_status(1.5) == "warning"
        assert determine_stock_status(1.9) == "warning"
        assert determine_stock_status(1.99) == "warning"

    def test_status_optimal_two_months_or_more(self):
        """MOS >= 2.0 should be 'optimal'."""
        assert determine_stock_status(2.0) == "optimal"
        assert determine_stock_status(3.5) == "optimal"
        assert determine_stock_status(10.0) == "optimal"
        assert determine_stock_status(100.0) == "optimal"

    def test_status_boundary_values(self):
        """Test exact boundary values."""
        # Just below 1.0
        assert determine_stock_status(0.9999) == "critical"
        # Exactly 1.0
        assert determine_stock_status(1.0) == "warning"
        # Just below 2.0
        assert determine_stock_status(1.9999) == "warning"
        # Exactly 2.0
        assert determine_stock_status(2.0) == "optimal"

    def test_status_in_item_balances(self, mock_item_balances):
        """Status should be correctly assigned in item_balances."""
        with_amc = calculate_consumption(mock_item_balances)
        result = calculate_mos(with_amc)

        # Item 104: MOS = 0.5 → critical
        assert result[104]['status'] == "critical"
        # Item 106: MOS = 1.5 → warning
        assert result[106]['status'] == "warning"
        # Item 101: MOS = 10.0 → optimal
        assert result[101]['status'] == "optimal"
        # Item 105: MOS = 3.5 → optimal
        assert result[105]['status'] == "optimal"


# ============================================================================
# Status Filtering Tests
# ============================================================================

class TestStatusFiltering:
    """Test filtering items by stock status."""

    def test_get_critical_items(self, mock_item_balances):
        """Should return only items with critical status."""
        with_amc = calculate_consumption(mock_item_balances)
        with_mos = calculate_mos(with_amc)

        critical = get_critical_items(with_mos)

        # Item 104 has MOS = 0.5 (critical)
        # Item 103 has MOS = 0.0 (critical, zero consumption)
        assert len(critical) == 2
        assert 104 in critical
        assert 103 in critical

    def test_get_warning_items(self, mock_item_balances):
        """Should return only items with warning status."""
        with_amc = calculate_consumption(mock_item_balances)
        with_mos = calculate_mos(with_amc)

        warning = get_warning_items(with_mos)

        # Item 106 has MOS = 1.5 (warning)
        assert len(warning) == 1
        assert 106 in warning

    def test_get_optimal_items(self, mock_item_balances):
        """Should return only items with optimal status."""
        with_amc = calculate_consumption(mock_item_balances)
        with_mos = calculate_mos(with_amc)

        optimal = get_optimal_items(with_mos)

        # Items 101, 102, 105 have MOS >= 2.0 (optimal)
        assert len(optimal) == 3
        assert 101 in optimal
        assert 102 in optimal
        assert 105 in optimal


# ============================================================================
# Essential-Level MOS Tests
# ============================================================================

class TestEssentialMOS:
    """Test essential-level MOS aggregation."""

    def test_essential_mos_aggregation(self, mock_item_balances):
        """Essential MOS should use aggregated SOH and consumption."""
        with_amc = calculate_consumption(mock_item_balances)
        with_mos = calculate_mos(with_amc)

        essential_mos = get_essential_mos(with_mos)

        # EID 5 (Medical Supplies) has two items:
        # - Item 105: combinedSoh=35, totalConsumed=60
        # - Item 106: combinedSoh=18, totalConsumed=72
        # Total SOH: 53, Total Consumed: 132
        # AMC: 132 / 6 = 22.0
        # MOS: 53 / 22.0 = 2.409... → 2.4
        ess = essential_mos[5]
        assert ess['combinedSoh'] == 53.0
        assert ess['averageConsumption'] == 22.0
        assert ess['mos'] == 2.4
        assert ess['status'] == "optimal"
        assert ess['itemCount'] == 2

    def test_essential_mos_status(self, mock_item_balances):
        """Essential status should follow same thresholds."""
        with_amc = calculate_consumption(mock_item_balances)
        with_mos = calculate_mos(with_amc)

        essential_mos = get_essential_mos(with_mos)

        # Check various statuses
        for eid, ess in essential_mos.items():
            if ess['mos'] < 1.0:
                assert ess['status'] == "critical"
            elif ess['mos'] < 2.0:
                assert ess['status'] == "warning"
            else:
                assert ess['status'] == "optimal"


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegration:
    """Test full pipeline integration."""

    def test_full_pipeline_consumption_then_mos(self, mock_item_balances):
        """Test complete pipeline: item_balances → AMC → MOS."""
        # Step 1: Calculate AMC
        with_amc = calculate_consumption(mock_item_balances)

        # Verify AMC added
        assert 'averageConsumption' in with_amc[101]

        # Step 2: Calculate MOS
        with_mos = calculate_mos(with_amc)

        # Verify MOS and status added
        assert 'mos' in with_mos[101]
        assert 'status' in with_mos[101]

        # Verify all fields present
        item = with_mos[101]
        assert 'totalConsumed' in item
        assert 'combinedSoh' in item
        assert 'averageConsumption' in item
        assert 'mos' in item
        assert 'status' in item

    def test_integration_with_real_replay_data(self, essentials_data, descriptions_data):
        """Test integration with actual replay_transactions output."""
        # Build maps
        essentials_map = build_essentials_map(essentials_data)
        descriptions_map = build_descriptions_map(descriptions_data, essentials_map)

        # Create minimal transaction data
        receives = [
            {'DesID': 101, 'ItemID': 1001, 'Quantity': 500.0, 'RDate': '2026-01-15',
             'LotNo': 'LOT001', 'ExDate': '2027-12-31', 'Remark': ''},
            {'DesID': 102, 'ItemID': 1002, 'Quantity': 300.0, 'RDate': '2026-01-20',
             'LotNo': 'LOT002', 'ExDate': '2027-06-30', 'Remark': ''},
        ]

        issues = [
            {'ItemID': 1001, 'Quantity': 300.0, 'IssDate': '2026-02-01', 'IssTo': 5},
            {'ItemID': 1002, 'Quantity': 200.0, 'IssDate': '2026-02-05', 'IssTo': 5},
        ]

        consumptions = [
            {'ItemID': 1001, 'ConQty': 120.0, 'ConDate': '2026-02-15'},
            {'ItemID': 1002, 'ConQty': 125.0, 'ConDate': '2026-02-20'},
        ]

        # Replay transactions
        item_balances = replay_transactions(receives, issues, consumptions, descriptions_map)

        # Calculate AMC
        with_amc = calculate_consumption(item_balances)

        # Calculate MOS
        with_mos = calculate_mos(with_amc)

        # Verify results
        item_101 = with_mos[101]
        assert item_101['totalConsumed'] == 120.0
        assert item_101['averageConsumption'] == 20.0
        assert 'mos' in item_101
        assert 'status' in item_101

        item_102 = with_mos[102]
        assert item_102['totalConsumed'] == 125.0
        assert item_102['averageConsumption'] == 20.8

    def test_essential_level_full_pipeline(self, mock_item_balances):
        """Test essential-level calculations through full pipeline."""
        # Calculate item-level
        with_amc = calculate_consumption(mock_item_balances)
        with_mos = calculate_mos(with_amc)

        # Calculate essential-level
        essential_consumption = get_essential_consumption(with_mos)
        essential_mos = get_essential_mos(with_mos)

        # Verify essential-level has both AMC and MOS
        for eid in essential_mos:
            assert 'averageConsumption' in essential_mos[eid]
            assert 'mos' in essential_mos[eid]
            assert 'status' in essential_mos[eid]
            assert essential_mos[eid]['essentialName'] != 'Unknown Category'
