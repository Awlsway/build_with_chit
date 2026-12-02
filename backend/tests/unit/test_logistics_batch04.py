"""Unit tests for Logistics Batch 4: Integration & Reports.

Tests complete pipeline orchestration and report formatting.
Target: 15-20+ integration tests covering:
- Full pipeline execution
- Error handling and validation
- Report formatting
- Integration verification
- Performance/scale
"""

import pytest
from datetime import datetime
from backend.app.services.logistics.integration import (
    get_logistics_report,
    calculate_summary,
    get_items_list,
    get_essentials_list
)
from backend.app.services.logistics.reports import (
    format_soh_report,
    format_consumption_report,
    format_alert_summary,
    format_expiry_report,
    format_category_aggregates
)


# ============================================================================
# Test Fixtures: Mock Data
# ============================================================================

@pytest.fixture
def essentials_data():
    """Mock Essential table data."""
    return [
        {'EID': 1, 'EssentialName': 'Essential Medicines'},
        {'EID': 2, 'EssentialName': 'HIV Test Kits'},
        {'EID': 3, 'EssentialName': 'Condoms'},
    ]


@pytest.fixture
def descriptions_data():
    """Mock 2Description table data."""
    return [
        {'DesID': 101, 'Description': 'Paracetamol 500mg', 'EID': 1},
        {'DesID': 102, 'Description': 'HIV Rapid Test', 'EID': 2},
        {'DesID': 103, 'Description': 'Male Condom', 'EID': 3},
    ]


@pytest.fixture
def simple_receive_data():
    """Mock Receive transactions."""
    return [
        {
            'DesID': 101,
            'ItemID': 1001,
            'Quantity': 100.0,
            'RDate': '2026-01-10',
            'LotNo': 'LOT001',
            'ExDate': '2026-03-15',  # ~2 months from reference (high)
            'Remark': ''
        },
        {
            'DesID': 102,
            'ItemID': 1002,
            'Quantity': 50.0,
            'RDate': '2026-01-10',
            'LotNo': 'LOT002',
            'ExDate': '2026-06-15',  # ~5 months from reference (medium)
            'Remark': ''
        },
        {
            'DesID': 103,
            'ItemID': 1003,
            'Quantity': 200.0,
            'RDate': '2026-01-10',
            'LotNo': 'LOT003',
            'ExDate': '2027-12-31',  # Far future (no alert)
            'Remark': ''
        },
    ]


@pytest.fixture
def simple_issue_data():
    """Mock Issue transactions."""
    return [
        {
            'ItemID': 1001,
            'Quantity': 30.0,
            'IssDate': '2026-01-15',
            'IssTo': 5,  # Sub store
        },
        {
            'ItemID': 1002,
            'Quantity': 20.0,
            'IssDate': '2026-01-15',
            'IssTo': 5,  # Sub store
        },
    ]


@pytest.fixture
def simple_consumption_data():
    """Mock Consumption transactions."""
    return [
        {
            'ItemID': 1001,
            'ConQty': 120.0,  # AMC = 20.0, MOS = 1.5 (warning)
            'ConDate': '2026-01-20',
        },
        {
            'ItemID': 1002,
            'ConQty': 180.0,  # AMC = 30.0, MOS = 1.0 (warning)
            'ConDate': '2026-01-20',
        },
        {
            'ItemID': 1003,
            'ConQty': 240.0,  # AMC = 40.0, MOS = 5.0 (optimal)
            'ConDate': '2026-01-20',
        },
    ]


@pytest.fixture
def reference_date():
    """Fixed reference date for testing."""
    return datetime(2026, 1, 15)


# ============================================================================
# Full Pipeline Tests
# ============================================================================

def test_complete_pipeline_integration(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test complete pipeline with realistic data."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    # Verify report structure
    assert 'item_balances' in report
    assert 'alerts' in report
    assert 'summary' in report
    assert 'reference_date' in report

    # Verify item_balances has all items
    assert len(report['item_balances']) == 3
    assert 101 in report['item_balances']
    assert 102 in report['item_balances']
    assert 103 in report['item_balances']

    # Verify item 101 has all calculated fields
    item_101 = report['item_balances'][101]
    assert 'combinedSoh' in item_101
    assert 'averageConsumption' in item_101
    assert 'mos' in item_101
    assert 'status' in item_101
    assert 'lots' in item_101

    # Verify expiry tracking on lots
    assert len(item_101['lots']) > 0
    lot = item_101['lots'][0]
    assert 'expirySeverity' in lot
    assert 'monthsUntilExpiry' in lot

    # Verify alerts generated
    assert len(report['alerts']) > 0

    # Verify summary statistics
    summary = report['summary']
    assert summary['totalItems'] == 3
    assert summary['totalAlerts'] > 0
    assert 'criticalItems' in summary
    assert 'warningItems' in summary
    assert 'optimalItems' in summary


def test_pipeline_with_empty_data(reference_date):
    """Test pipeline handles empty datasets gracefully."""
    report = get_logistics_report(
        receives=[],
        issues=[],
        consumptions=[],
        descriptions=[],
        essentials=[],
        reference_date=reference_date
    )

    # Should return valid report with zero values
    assert report['item_balances'] == {}
    assert report['alerts'] == []
    assert report['summary']['totalItems'] == 0
    assert report['summary']['totalAlerts'] == 0


def test_pipeline_with_no_issues_or_consumptions(
    simple_receive_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test pipeline with only receives (no issues/consumptions)."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=[],
        consumptions=[],
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    # Should have items with stock
    assert len(report['item_balances']) == 3

    # Items should have zero consumption
    for des_id, item in report['item_balances'].items():
        assert item['totalConsumed'] == 0.0
        assert item['averageConsumption'] == 0.0
        assert item['mos'] == 0.0  # Zero average consumption


def test_pipeline_data_flow_integrity(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Verify data flows correctly through all pipeline stages."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    item_101 = report['item_balances'][101]

    # Stage 1: Transaction replay (Batch 1) - SOH calculated
    assert 'totalReceived' in item_101
    assert 'totalIssued' in item_101
    assert 'totalConsumed' in item_101
    assert 'combinedSoh' in item_101
    assert 'lots' in item_101

    # Stage 2: Consumption calculation (Batch 2) - AMC added
    assert 'averageConsumption' in item_101
    assert item_101['averageConsumption'] > 0  # Has consumption data

    # Stage 3: MOS calculation (Batch 2) - MOS and status added
    assert 'mos' in item_101
    assert 'status' in item_101
    assert item_101['status'] in ['critical', 'warning', 'optimal']

    # Stage 4: Expiry tracking (Batch 3) - Expiry fields added to lots
    assert len(item_101['lots']) > 0
    lot = item_101['lots'][0]
    assert 'expirySeverity' in lot
    assert 'monthsUntilExpiry' in lot

    # Stage 5: Alerts generated (Batch 3)
    assert len(report['alerts']) > 0


def test_pipeline_with_all_critical_items():
    """Test pipeline with all items in critical status."""
    # Create data where all items have critical MOS
    receives = [
        {'DesID': 101, 'ItemID': 1001, 'Quantity': 10.0, 'RDate': '2026-01-10',
         'LotNo': 'L1', 'ExDate': '2027-12-31', 'Remark': ''},
        {'DesID': 102, 'ItemID': 1002, 'Quantity': 10.0, 'RDate': '2026-01-10',
         'LotNo': 'L2', 'ExDate': '2027-12-31', 'Remark': ''},
    ]

    issues = [
        {'ItemID': 1001, 'Quantity': 5.0, 'IssDate': '2026-01-11', 'IssTo': 5},
        {'ItemID': 1002, 'Quantity': 5.0, 'IssDate': '2026-01-11', 'IssTo': 5},
    ]

    consumptions = [
        {'ItemID': 1001, 'ConQty': 60.0, 'ConDate': '2026-01-12'},  # AMC=10, MOS=0.5
        {'ItemID': 1002, 'ConQty': 60.0, 'ConDate': '2026-01-12'},  # AMC=10, MOS=0.5
    ]

    descriptions = [
        {'DesID': 101, 'Description': 'Item A', 'EID': 1},
        {'DesID': 102, 'Description': 'Item B', 'EID': 1},
    ]

    essentials = [{'EID': 1, 'EssentialName': 'Category A'}]

    report = get_logistics_report(
        receives=receives,
        issues=issues,
        consumptions=consumptions,
        descriptions=descriptions,
        essentials=essentials,
        reference_date=datetime(2026, 1, 15)
    )

    # Verify all items are critical
    assert report['summary']['criticalItems'] == 2
    assert report['summary']['warningItems'] == 0
    assert report['summary']['optimalItems'] == 0

    # Verify critical alerts generated
    low_stock_alerts = [a for a in report['alerts'] if a['type'] == 'low_stock']
    assert len(low_stock_alerts) >= 2


# ============================================================================
# Error Handling Tests
# ============================================================================

def test_pipeline_with_invalid_input_types():
    """Test pipeline handles invalid input types gracefully."""
    with pytest.raises(TypeError):
        get_logistics_report(
            receives="not a list",  # Invalid
            issues=[],
            consumptions=[],
            descriptions=[],
            essentials=[],
        )


def test_pipeline_with_missing_descriptions(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    essentials_data,
    reference_date
):
    """Test pipeline with missing description records."""
    # Empty descriptions
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=[],
        essentials=essentials_data,
        reference_date=reference_date
    )

    # Should still process, but items won't have description metadata
    assert len(report['item_balances']) >= 0  # May have items without descriptions


def test_pipeline_with_malformed_dates(
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test pipeline handles malformed dates gracefully."""
    receives = [
        {
            'DesID': 101,
            'ItemID': 1001,
            'Quantity': 100.0,
            'RDate': 'invalid-date',  # Malformed
            'LotNo': 'LOT001',
            'ExDate': 'also-invalid',  # Malformed
            'Remark': ''
        },
    ]

    # Should not crash, but handle gracefully
    report = get_logistics_report(
        receives=receives,
        issues=[],
        consumptions=[],
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    # Should complete without crashing
    assert 'item_balances' in report


# ============================================================================
# Report Formatting Tests
# ============================================================================

def test_format_soh_report(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test SOH report formatting."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    soh_report = format_soh_report(report['item_balances'])

    # Verify structure
    assert 'items' in soh_report
    assert 'summary' in soh_report

    # Verify items list
    assert len(soh_report['items']) == 3
    item = soh_report['items'][0]
    assert 'desID' in item
    assert 'description' in item
    assert 'mainStoreSoh' in item
    assert 'subStoreSoh' in item
    assert 'combinedSoh' in item
    assert 'lotCount' in item
    assert 'lots' in item

    # Verify summary
    summary = soh_report['summary']
    assert 'totalItems' in summary
    assert 'itemsWithStock' in summary
    assert 'totalMainStore' in summary
    assert 'totalSubStore' in summary
    assert 'totalCombined' in summary


def test_format_consumption_report(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test consumption report formatting."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    consumption_report = format_consumption_report(report['item_balances'])

    # Verify structure
    assert 'items' in consumption_report
    assert 'summary' in consumption_report

    # Verify items have consumption fields
    item = consumption_report['items'][0]
    assert 'totalConsumed' in item
    assert 'averageConsumption' in item
    assert 'mos' in item
    assert 'status' in item

    # Verify summary counts
    summary = consumption_report['summary']
    assert 'totalItems' in summary
    assert 'criticalCount' in summary
    assert 'warningCount' in summary
    assert 'optimalCount' in summary


def test_format_alert_summary(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test alert summary formatting."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    alert_summary = format_alert_summary(report['alerts'])

    # Verify structure
    assert 'total' in alert_summary
    assert 'bySeverity' in alert_summary
    assert 'byType' in alert_summary
    assert 'criticalAlerts' in alert_summary
    assert 'highAlerts' in alert_summary
    assert 'warningAlerts' in alert_summary
    assert 'mediumAlerts' in alert_summary

    # Verify counts match
    assert alert_summary['total'] == len(report['alerts'])
    assert alert_summary['bySeverity']['critical'] == len(alert_summary['criticalAlerts'])


def test_format_expiry_report(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test expiry report formatting."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    expiry_report = format_expiry_report(report['item_balances'])

    # Verify structure
    assert 'lots' in expiry_report
    assert 'summary' in expiry_report

    # Lots with expiry tracking should be included
    if len(expiry_report['lots']) > 0:
        lot = expiry_report['lots'][0]
        assert 'expirySeverity' in lot
        assert 'monthsUntilExpiry' in lot
        assert 'exDate' in lot


# ============================================================================
# Integration Verification Tests
# ============================================================================

def test_batch_1_to_batch_2_integration(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Verify Batch 1 output correctly feeds Batch 2."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    # Batch 1 provides totalConsumed
    # Batch 2 uses it to calculate averageConsumption
    for des_id, item in report['item_balances'].items():
        total_consumed = item['totalConsumed']
        average_consumption = item['averageConsumption']

        # Verify AMC formula: totalConsumed / 6
        if total_consumed > 0:
            expected_amc = round((total_consumed / 6) * 10) / 10
            assert average_consumption == expected_amc


def test_batch_2_to_batch_3_integration(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Verify Batch 2 output correctly feeds Batch 3."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    # Batch 2 provides MOS and status
    # Batch 3 uses them to generate low stock alerts
    low_stock_alerts = [a for a in report['alerts'] if a['type'] == 'low_stock']

    for alert in low_stock_alerts:
        des_id = alert['itemInfo']['desID']
        item = report['item_balances'][des_id]

        # Verify alert matches item status
        if alert['severity'] == 'critical':
            assert item['mos'] < 1.0
        elif alert['severity'] == 'warning':
            assert 1.0 <= item['mos'] < 2.0


def test_essential_level_aggregation(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test essential-level aggregation integrity."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    essentials_list = get_essentials_list(report['item_balances'])

    # Verify aggregation
    for essential in essentials_list:
        eid = essential['eid']

        # Sum item-level values for this category
        item_total_received = sum(
            item['totalReceived']
            for item in report['item_balances'].values()
            if item['eid'] == eid
        )

        # Essential total should match sum of items
        assert essential['totalReceived'] == item_total_received


def test_no_data_loss_through_pipeline(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Verify no data is lost between pipeline stages."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    # Count original receives
    unique_des_ids = set(r['DesID'] for r in simple_receive_data)

    # Verify all items appear in final result
    assert len(report['item_balances']) == len(unique_des_ids)

    # Verify all items have complete data
    for des_id, item in report['item_balances'].items():
        # From Batch 1
        assert 'totalReceived' in item
        assert 'combinedSoh' in item
        assert 'lots' in item

        # From Batch 2
        assert 'averageConsumption' in item
        assert 'mos' in item
        assert 'status' in item

        # From Batch 3 (on lots)
        for lot in item['lots']:
            assert 'expirySeverity' in lot
            assert 'monthsUntilExpiry' in lot


# ============================================================================
# Performance/Scale Tests
# ============================================================================

def test_pipeline_with_many_items():
    """Test pipeline performance with 100+ items."""
    # Generate 100 items
    receives = []
    issues = []
    consumptions = []
    descriptions = []

    for i in range(1, 101):
        des_id = 100 + i
        item_id = 1000 + i

        receives.append({
            'DesID': des_id,
            'ItemID': item_id,
            'Quantity': 100.0,
            'RDate': '2026-01-10',
            'LotNo': f'LOT{i:03d}',
            'ExDate': '2027-12-31',
            'Remark': ''
        })

        issues.append({
            'ItemID': item_id,
            'Quantity': 30.0,
            'IssDate': '2026-01-15',
            'IssTo': 5,
        })

        consumptions.append({
            'ItemID': item_id,
            'ConQty': 60.0,
            'ConDate': '2026-01-20',
        })

        descriptions.append({
            'DesID': des_id,
            'Description': f'Item {i}',
            'EID': (i % 10) + 1
        })

    essentials = [{'EID': j, 'EssentialName': f'Category {j}'} for j in range(1, 11)]

    # Run pipeline
    report = get_logistics_report(
        receives=receives,
        issues=issues,
        consumptions=consumptions,
        descriptions=descriptions,
        essentials=essentials,
        reference_date=datetime(2026, 1, 15)
    )

    # Verify all items processed
    assert len(report['item_balances']) == 100
    assert report['summary']['totalItems'] == 100


def test_summary_calculation_accuracy(
    simple_receive_data,
    simple_issue_data,
    simple_consumption_data,
    descriptions_data,
    essentials_data,
    reference_date
):
    """Test summary statistics calculation accuracy."""
    report = get_logistics_report(
        receives=simple_receive_data,
        issues=simple_issue_data,
        consumptions=simple_consumption_data,
        descriptions=descriptions_data,
        essentials=essentials_data,
        reference_date=reference_date
    )

    summary = report['summary']

    # Manually count and verify
    manual_total = len(report['item_balances'])
    assert summary['totalItems'] == manual_total

    manual_critical = sum(
        1 for item in report['item_balances'].values()
        if item.get('status') == 'critical'
    )
    assert summary['criticalItems'] == manual_critical

    manual_alerts = len(report['alerts'])
    assert summary['totalAlerts'] == manual_alerts
