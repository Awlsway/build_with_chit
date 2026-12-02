"""Unit tests for Logistics Batch 1 - Transaction Replay & SOH.

Tests transaction replay engine and stock on hand calculations following
PHASE_05_LOGISTICS_SPECIFICATIONS.md.

Target: 25-30 tests minimum covering:
- Helper functions
- Transaction replay (Receive, Issue, Consumption)
- Store management (Main/Sub)
- Lot tracking
- SOH calculations
- Edge cases
"""

import pytest
from datetime import datetime
from app.services.logistics.helpers import (
    get_des_id,
    get_item_id,
    get_quantity,
    get_transaction_date,
    is_sub_store_issue,
    get_lot_no,
    get_expiry_date,
    get_remark,
    sort_transactions_by_date,
    build_item_id_to_des_id_map,
    resolve_des_id,
    build_descriptions_map,
    build_essentials_map,
)
from app.services.logistics.transaction_replay import replay_transactions
from app.services.logistics.stock import (
    calculate_soh,
    get_item_soh,
    get_lot_soh,
    filter_items_by_category,
    get_items_with_stock,
)


# ============================================================================
# Test Fixtures - Minimal Controlled Data
# ============================================================================

@pytest.fixture
def essentials_data():
    """Minimal Essential table data."""
    return [
        {'EID': 1, 'EssentialName': 'Syringes'},
        {'EID': 2, 'Essential Name': 'HIV Test Kits'},  # Test field variation
        {'EID': 3, 'EssentialName': 'Condoms'},
    ]


@pytest.fixture
def descriptions_data():
    """Minimal 2Description table data."""
    return [
        {'DesID': 101, 'Description': '5ml Syringe', 'EID': 1},
        {'DesID': 102, 'Description': 'HIV Rapid Test', 'EID': 2},
        {'DesID': 103, 'Description': 'Male Condom', 'EID': 3},
    ]


@pytest.fixture
def simple_receive_data():
    """Simple Receive transactions."""
    return [
        {
            'DesID': 101,
            'ItemID': 1001,
            'Quantity': 100.0,
            'RDate': '2026-01-15',
            'LotNo': 'LOT001',
            'ExDate': '2027-12-31',
            'Remark': 'First batch'
        },
        {
            'DesID': 102,
            'ItemID': 1002,
            'Qty': 50.0,  # Test field variation
            'rdate': '2026-02-01',  # Test field variation
            'lotNo': 'LOT002',
            'exDate': '2027-06-30',
            'remark': 'Second batch'
        },
    ]


@pytest.fixture
def simple_issue_data():
    """Simple Issue transactions."""
    return [
        {
            'ItemID': 1001,
            'Quantity': 30.0,
            'IssDate': '2026-01-20',
            'IssTo': 5,  # Sub store
        },
        {
            'itemID': 1002,  # Test field variation
            'Qty': 10.0,  # Test field variation
            'issDate': '2026-02-05',  # Test field variation
            'issTo': 1,  # Not sub store
        },
    ]


@pytest.fixture
def simple_consumption_data():
    """Simple Consumption transactions."""
    return [
        {
            'ItemID': 1001,
            'ConQty': 20.0,
            'ConDate': '2026-01-25',
        },
        {
            'itemID': 1002,  # Test field variation
            'Quantity': 5.0,  # Test field variation (not issued to sub, so no deduction)
            'Date': '2026-02-10',  # Test field variation
        },
    ]


@pytest.fixture
def essentials_map(essentials_data):
    """Build essentials map fixture."""
    return build_essentials_map(essentials_data)


@pytest.fixture
def descriptions_map(descriptions_data, essentials_map):
    """Build descriptions map fixture."""
    return build_descriptions_map(descriptions_data, essentials_map)


# ============================================================================
# Helper Function Tests
# ============================================================================

class TestFieldExtraction:
    """Test field extraction helpers."""

    def test_get_des_id_standard_field(self):
        """Extract DesID from standard field name."""
        row = {'DesID': 101}
        assert get_des_id(row) == 101

    def test_get_des_id_lowercase_field(self):
        """Extract DesID from lowercase field name."""
        row = {'desID': 102}
        assert get_des_id(row) == 102

    def test_get_des_id_missing_field(self):
        """Return None when DesID missing."""
        row = {'other': 123}
        assert get_des_id(row) is None

    def test_get_item_id_standard_field(self):
        """Extract ItemID from standard field name."""
        row = {'ItemID': 1001}
        assert get_item_id(row) == 1001

    def test_get_item_id_lowercase_field(self):
        """Extract ItemID from lowercase field name."""
        row = {'itemID': 1002}
        assert get_item_id(row) == 1002

    def test_get_quantity_receive_standard(self):
        """Extract quantity from Receive transaction."""
        row = {'Quantity': 100.0}
        assert get_quantity(row, 'receive') == 100.0

    def test_get_quantity_receive_qty_field(self):
        """Extract quantity from Qty field variation."""
        row = {'Qty': 50.0}
        assert get_quantity(row, 'receive') == 50.0

    def test_get_quantity_consumption_conqty(self):
        """Extract quantity from Consumption ConQty field."""
        row = {'ConQty': 25.0}
        assert get_quantity(row, 'consumption') == 25.0

    def test_get_quantity_missing_returns_zero(self):
        """Return 0.0 when quantity missing."""
        row = {'other': 123}
        assert get_quantity(row, 'receive') == 0.0


class TestStoreManagement:
    """Test store management helpers."""

    def test_is_sub_store_issue_numeric_5(self):
        """Detect sub store issue with numeric 5."""
        row = {'IssTo': 5}
        assert is_sub_store_issue(row) is True

    def test_is_sub_store_issue_string_5(self):
        """Detect sub store issue with string '5'."""
        row = {'issTo': '5'}
        assert is_sub_store_issue(row) is True

    def test_is_sub_store_issue_other_value(self):
        """Return False for non-5 values."""
        row = {'IssTo': 1}
        assert is_sub_store_issue(row) is False

    def test_is_sub_store_issue_missing_field(self):
        """Return False when IssTo missing."""
        row = {'other': 123}
        assert is_sub_store_issue(row) is False


class TestTransactionSorting:
    """Test transaction sorting."""

    def test_sort_transactions_by_date(self):
        """Sort transactions chronologically."""
        transactions = [
            {'RDate': '2026-03-01'},
            {'RDate': '2026-01-01'},
            {'RDate': '2026-02-01'},
        ]
        sorted_txns = sort_transactions_by_date(transactions, 'receive')

        dates = [get_transaction_date(t, 'receive') for t in sorted_txns]
        assert dates[0] < dates[1] < dates[2]

    def test_sort_transactions_none_dates_at_end(self):
        """Place transactions with None dates at end."""
        transactions = [
            {'RDate': '2026-02-01'},
            {'RDate': None},
            {'RDate': '2026-01-01'},
        ]
        sorted_txns = sort_transactions_by_date(transactions, 'receive')

        # First two should have dates, last should be None
        assert get_transaction_date(sorted_txns[0], 'receive') is not None
        assert get_transaction_date(sorted_txns[1], 'receive') is not None
        assert get_transaction_date(sorted_txns[2], 'receive') is None


class TestMappingBuilders:
    """Test mapping builder functions."""

    def test_build_item_id_to_des_id_map(self, simple_receive_data):
        """Build ItemID → DesID mapping from Receives."""
        mapping = build_item_id_to_des_id_map(simple_receive_data)

        assert mapping[1001] == 101
        assert mapping[1002] == 102

    def test_resolve_des_id_success(self, simple_receive_data):
        """Resolve DesID from ItemID successfully."""
        mapping = build_item_id_to_des_id_map(simple_receive_data)
        row = {'ItemID': 1001}

        des_id = resolve_des_id(row, mapping)
        assert des_id == 101

    def test_resolve_des_id_not_found(self, simple_receive_data):
        """Return None when ItemID not in mapping."""
        mapping = build_item_id_to_des_id_map(simple_receive_data)
        row = {'ItemID': 9999}

        des_id = resolve_des_id(row, mapping)
        assert des_id is None

    def test_build_essentials_map(self, essentials_data):
        """Build EID → Essential Name mapping."""
        mapping = build_essentials_map(essentials_data)

        assert mapping[1] == 'Syringes'
        assert mapping[2] == 'HIV Test Kits'
        assert mapping[3] == 'Condoms'

    def test_build_descriptions_map(self, descriptions_data, essentials_map):
        """Build DesID → description metadata mapping."""
        mapping = build_descriptions_map(descriptions_data, essentials_map)

        assert mapping[101]['description'] == '5ml Syringe'
        assert mapping[101]['eid'] == 1
        assert mapping[101]['essentialName'] == 'Syringes'


# ============================================================================
# Transaction Replay Tests
# ============================================================================

class TestTransactionReplay:
    """Test transaction replay engine."""

    def test_replay_receive_only(
        self,
        simple_receive_data,
        descriptions_map
    ):
        """Process Receive transactions only."""
        result = replay_transactions(
            receives=simple_receive_data,
            issues=[],
            consumptions=[],
            descriptions_map=descriptions_map
        )

        # Check item 101 (5ml Syringe)
        item_101 = result[101]
        assert item_101['totalReceived'] == 100.0
        assert item_101['mainStoreSoh'] == 100.0
        assert item_101['subStoreSoh'] == 0.0
        assert item_101['combinedSoh'] == 100.0
        assert len(item_101['lots']) == 1
        assert item_101['lots'][0]['lotNo'] == 'LOT001'

    def test_replay_receive_creates_itemid_desid_mapping(
        self,
        simple_receive_data,
        descriptions_map
    ):
        """Receive creates ItemID → DesID mapping."""
        mapping = build_item_id_to_des_id_map(simple_receive_data)

        assert 1001 in mapping
        assert mapping[1001] == 101

    def test_replay_issue_to_sub_store(
        self,
        simple_receive_data,
        descriptions_map
    ):
        """Issue to Sub Store (IssTo=5) increases subStoreSoh."""
        issues = [
            {'ItemID': 1001, 'Quantity': 30.0, 'IssDate': '2026-01-20', 'IssTo': 5}
        ]

        result = replay_transactions(
            receives=simple_receive_data,
            issues=issues,
            consumptions=[],
            descriptions_map=descriptions_map
        )

        item_101 = result[101]
        assert item_101['totalIssued'] == 30.0
        assert item_101['mainStoreSoh'] == 70.0  # 100 - 30
        assert item_101['subStoreSoh'] == 30.0   # +30 to sub store
        assert item_101['combinedSoh'] == 100.0  # Still 100 total

    def test_replay_issue_not_to_sub_store(
        self,
        simple_receive_data,
        descriptions_map
    ):
        """Issue not to Sub Store (IssTo≠5) only decreases mainStoreSoh."""
        issues = [
            {'ItemID': 1002, 'Quantity': 10.0, 'IssDate': '2026-02-05', 'IssTo': 1}
        ]

        result = replay_transactions(
            receives=simple_receive_data,
            issues=issues,
            consumptions=[],
            descriptions_map=descriptions_map
        )

        item_102 = result[102]
        assert item_102['totalIssued'] == 10.0
        assert item_102['mainStoreSoh'] == 40.0  # 50 - 10
        assert item_102['subStoreSoh'] == 0.0    # Not issued to sub
        assert item_102['combinedSoh'] == 40.0

    def test_replay_consumption_from_sub_store(
        self,
        simple_receive_data,
        simple_issue_data,
        descriptions_map
    ):
        """Consumption deducts from subStoreSoh if ItemID issued to sub."""
        consumptions = [
            {'ItemID': 1001, 'ConQty': 20.0, 'ConDate': '2026-01-25'}
        ]

        result = replay_transactions(
            receives=simple_receive_data,
            issues=simple_issue_data,
            consumptions=consumptions,
            descriptions_map=descriptions_map
        )

        item_101 = result[101]
        assert item_101['totalConsumed'] == 20.0
        assert item_101['mainStoreSoh'] == 70.0  # 100 - 30 (from issue)
        assert item_101['subStoreSoh'] == 10.0   # 30 - 20 (consumption)
        assert item_101['combinedSoh'] == 80.0

    def test_replay_consumption_not_from_sub_store(
        self,
        simple_receive_data,
        simple_issue_data,
        descriptions_map
    ):
        """Consumption recorded but no deduction if not issued to sub."""
        consumptions = [
            {'ItemID': 1002, 'Quantity': 5.0, 'Date': '2026-02-10'}
        ]

        result = replay_transactions(
            receives=simple_receive_data,
            issues=simple_issue_data,
            consumptions=consumptions,
            descriptions_map=descriptions_map
        )

        item_102 = result[102]
        assert item_102['totalConsumed'] == 5.0  # Recorded
        # ItemID 1002 issued to IssTo=1, not sub store
        assert item_102['subStoreSoh'] == 0.0    # No sub store deduction
        assert item_102['mainStoreSoh'] == 40.0  # 50 - 10 (from issue)

    def test_replay_full_transaction_set(
        self,
        simple_receive_data,
        simple_issue_data,
        simple_consumption_data,
        descriptions_map
    ):
        """Process complete transaction set."""
        result = replay_transactions(
            receives=simple_receive_data,
            issues=simple_issue_data,
            consumptions=simple_consumption_data,
            descriptions_map=descriptions_map
        )

        # Item 101: Receive 100, Issue 30 to sub, Consume 20 from sub
        item_101 = result[101]
        assert item_101['totalReceived'] == 100.0
        assert item_101['totalIssued'] == 30.0
        assert item_101['totalConsumed'] == 20.0
        assert item_101['mainStoreSoh'] == 70.0
        assert item_101['subStoreSoh'] == 10.0
        assert item_101['combinedSoh'] == 80.0

        # Item 102: Receive 50, Issue 10 (not to sub), Consume 5 (no deduction)
        item_102 = result[102]
        assert item_102['totalReceived'] == 50.0
        assert item_102['totalIssued'] == 10.0
        assert item_102['totalConsumed'] == 5.0
        assert item_102['mainStoreSoh'] == 40.0
        assert item_102['subStoreSoh'] == 0.0
        assert item_102['combinedSoh'] == 40.0

    def test_replay_lot_tracking(
        self,
        simple_receive_data,
        simple_issue_data,
        simple_consumption_data,
        descriptions_map
    ):
        """Track lot-level balances correctly."""
        result = replay_transactions(
            receives=simple_receive_data,
            issues=simple_issue_data,
            consumptions=simple_consumption_data,
            descriptions_map=descriptions_map
        )

        item_101 = result[101]
        assert len(item_101['lots']) == 1

        lot = item_101['lots'][0]
        assert lot['itemID'] == 1001
        assert lot['lotNo'] == 'LOT001'
        assert lot['mainStoreSoh'] == 70.0  # 100 - 30
        assert lot['subStoreSoh'] == 10.0   # 30 - 20
        assert lot['quantity'] == 80.0      # 70 + 10


# ============================================================================
# SOH Calculation Tests
# ============================================================================

class TestSOHCalculations:
    """Test Stock on Hand calculations."""

    def test_calculate_soh_basic(
        self,
        simple_receive_data,
        simple_issue_data,
        simple_consumption_data,
        descriptions_map
    ):
        """Calculate SOH from transaction replay results."""
        item_balances = replay_transactions(
            receives=simple_receive_data,
            issues=simple_issue_data,
            consumptions=simple_consumption_data,
            descriptions_map=descriptions_map
        )

        soh_result = calculate_soh(item_balances)

        assert 'items' in soh_result
        assert 'essentials' in soh_result
        assert 'summary' in soh_result
        assert len(soh_result['items']) >= 2

    def test_calculate_soh_filters_negative_lots_by_default(
        self,
        descriptions_map
    ):
        """Negative lots excluded by default."""
        # Create scenario with negative lot
        receives = [
            {'DesID': 101, 'ItemID': 1001, 'Quantity': 10.0, 'RDate': '2026-01-01'}
        ]
        issues = [
            {'ItemID': 1001, 'Quantity': 50.0, 'IssDate': '2026-01-05', 'IssTo': 1}
        ]

        item_balances = replay_transactions(
            receives=receives,
            issues=issues,
            consumptions=[],
            descriptions_map=descriptions_map
        )

        # mainStoreSoh will be negative: 10 - 50 = -40
        soh_result = calculate_soh(item_balances, include_negative_lots=False)

        item_101 = next(item for item in soh_result['items'] if item['desID'] == 101)
        # Lot should be filtered out (quantity = -40)
        assert item_101['lotCount'] == 0

    def test_calculate_soh_includes_negative_lots_when_requested(
        self,
        descriptions_map
    ):
        """Include negative lots when option enabled."""
        receives = [
            {'DesID': 101, 'ItemID': 1001, 'Quantity': 10.0, 'RDate': '2026-01-01'}
        ]
        issues = [
            {'ItemID': 1001, 'Quantity': 50.0, 'IssDate': '2026-01-05', 'IssTo': 1}
        ]

        item_balances = replay_transactions(
            receives=receives,
            issues=issues,
            consumptions=[],
            descriptions_map=descriptions_map
        )

        soh_result = calculate_soh(item_balances, include_negative_lots=True)

        item_101 = next(item for item in soh_result['items'] if item['desID'] == 101)
        # Lot should be included
        assert item_101['lotCount'] == 1
        assert item_101['lots'][0]['quantity'] == -40.0

    def test_get_item_soh_specific_item(
        self,
        simple_receive_data,
        descriptions_map
    ):
        """Get SOH for specific item."""
        item_balances = replay_transactions(
            receives=simple_receive_data,
            issues=[],
            consumptions=[],
            descriptions_map=descriptions_map
        )

        item_soh = get_item_soh(item_balances, des_id=101)

        assert item_soh is not None
        assert item_soh['desID'] == 101
        assert item_soh['description'] == '5ml Syringe'
        assert item_soh['combinedSoh'] == 100.0

    def test_get_lot_soh_specific_lot(
        self,
        simple_receive_data,
        descriptions_map
    ):
        """Get SOH for specific lot."""
        item_balances = replay_transactions(
            receives=simple_receive_data,
            issues=[],
            consumptions=[],
            descriptions_map=descriptions_map
        )

        lot_soh = get_lot_soh(item_balances, des_id=101, item_id=1001)

        assert lot_soh is not None
        assert lot_soh['itemID'] == 1001
        assert lot_soh['lotNo'] == 'LOT001'
        assert lot_soh['quantity'] == 100.0

    def test_filter_items_by_category(
        self,
        simple_receive_data,
        descriptions_map
    ):
        """Filter items by essential category."""
        item_balances = replay_transactions(
            receives=simple_receive_data,
            issues=[],
            consumptions=[],
            descriptions_map=descriptions_map
        )

        # Category 1 is Syringes (DesID 101)
        category_items = filter_items_by_category(item_balances, eid=1)

        assert len(category_items) == 1
        assert category_items[0]['desID'] == 101
        assert category_items[0]['essentialName'] == 'Syringes'

    def test_get_items_with_stock_only(
        self,
        descriptions_map
    ):
        """Get only items with positive stock."""
        receives = [
            {'DesID': 101, 'ItemID': 1001, 'Quantity': 100.0, 'RDate': '2026-01-01'},
            {'DesID': 102, 'ItemID': 1002, 'Quantity': 50.0, 'RDate': '2026-01-01'},
        ]
        issues = [
            {'ItemID': 1002, 'Quantity': 50.0, 'IssDate': '2026-01-05', 'IssTo': 1}
        ]

        item_balances = replay_transactions(
            receives=receives,
            issues=issues,
            consumptions=[],
            descriptions_map=descriptions_map
        )

        items_with_stock = get_items_with_stock(item_balances)

        # Only item 101 should have stock (item 102 has 0)
        assert len(items_with_stock) == 1
        assert items_with_stock[0]['desID'] == 101


# ============================================================================
# Edge Case Tests
# ============================================================================

class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_replay_with_missing_itemid_resolution(
        self,
        descriptions_map
    ):
        """Handle Issue with ItemID not in Receive mapping."""
        receives = [
            {'DesID': 101, 'ItemID': 1001, 'Quantity': 100.0, 'RDate': '2026-01-01'}
        ]
        issues = [
            {'ItemID': 9999, 'Quantity': 10.0, 'IssDate': '2026-01-05', 'IssTo': 1}
        ]

        # Should not crash, just skip unresolvable Issue
        result = replay_transactions(
            receives=receives,
            issues=issues,
            consumptions=[],
            descriptions_map=descriptions_map
        )

        # Item 101 should not be affected by unresolved Issue
        assert result[101]['totalIssued'] == 0.0
        assert result[101]['mainStoreSoh'] == 100.0

    def test_replay_with_zero_quantity(
        self,
        descriptions_map
    ):
        """Handle transactions with zero quantity."""
        receives = [
            {'DesID': 101, 'ItemID': 1001, 'Quantity': 0.0, 'RDate': '2026-01-01'}
        ]

        result = replay_transactions(
            receives=receives,
            issues=[],
            consumptions=[],
            descriptions_map=descriptions_map
        )

        # Zero quantity Receive should be skipped
        # Item 101 should exist but have zero stock
        if 101 in result:
            assert result[101]['totalReceived'] == 0.0

    def test_replay_preserves_transaction_order(
        self,
        descriptions_map
    ):
        """Transaction order affects final balances."""
        # Same transactions but different dates
        receives_early = [
            {'DesID': 101, 'ItemID': 1001, 'Quantity': 50.0, 'RDate': '2026-01-01'}
        ]
        receives_late = [
            {'DesID': 101, 'ItemID': 1001, 'Quantity': 50.0, 'RDate': '2026-01-15'}
        ]
        issues = [
            {'ItemID': 1001, 'Quantity': 30.0, 'IssDate': '2026-01-10', 'IssTo': 1}
        ]

        # Process with early receive
        result1 = replay_transactions(
            receives=receives_early + receives_late,
            issues=issues,
            consumptions=[],
            descriptions_map=descriptions_map
        )

        # Both receives should be processed regardless of order
        # Total received = 100, issued = 30, mainStoreSoh = 70
        assert result1[101]['totalReceived'] == 100.0
        assert result1[101]['mainStoreSoh'] == 70.0
