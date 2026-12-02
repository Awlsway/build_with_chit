"""Unit tests for Logistics Batch 3: Alerts & Expiry Tracking.

Tests expiry window calculation, severity determination, and alert generation.
"""

import pytest
from datetime import datetime
from backend.app.services.logistics.expiry import (
    get_six_month_window,
    calculate_months_until_expiry,
    determine_expiry_severity,
    format_expiry_message,
    track_expiry_for_item,
    track_expiry
)
from backend.app.services.logistics.alerts import (
    generate_low_stock_alerts,
    generate_expiry_alerts,
    generate_all_alerts,
    filter_alerts_by_severity,
    filter_alerts_by_type,
    get_critical_alerts,
    get_high_alerts,
    get_warning_alerts,
    get_medium_alerts,
    get_low_stock_alerts,
    get_expiry_alerts,
    sort_alerts_by_severity,
    get_alert_summary
)


# ============================================================================
# Test Fixtures: Mock Data
# ============================================================================

@pytest.fixture
def mock_item_with_lots():
    """Mock item with multiple lots having various expiry dates."""
    return {
        'desID': 101,
        'description': 'Paracetamol 500mg',
        'eid': 1,
        'essentialName': 'Essential Medicines',
        'combinedSoh': 500.0,
        'mos': 2.5,
        'status': 'optimal',
        'lots': [
            {
                'itemID': 1001,
                'lotNo': 'LOT-EXPIRED',
                'exDate': '2025-12-01',
                'rawExDate': datetime(2025, 12, 1),
                'quantity': 50.0
            },
            {
                'itemID': 1002,
                'lotNo': 'LOT-HIGH',
                'exDate': '2026-03-15',
                'rawExDate': datetime(2026, 3, 15),  # ~2 months from Jan 15
                'quantity': 100.0
            },
            {
                'itemID': 1003,
                'lotNo': 'LOT-MEDIUM',
                'exDate': '2026-06-15',
                'rawExDate': datetime(2026, 6, 15),  # ~5 months from Jan 15
                'quantity': 150.0
            },
            {
                'itemID': 1004,
                'lotNo': 'LOT-OK',
                'exDate': '2026-09-15',
                'rawExDate': datetime(2026, 9, 15),  # ~8 months from Jan 15
                'quantity': 200.0
            }
        ]
    }


@pytest.fixture
def mock_item_balances_with_mos():
    """Mock item_balances with MOS calculations for low stock alerts."""
    return {
        101: {  # Critical stock
            'desID': 101,
            'description': 'Critical Item A',
            'eid': 1,
            'essentialName': 'Category A',
            'combinedSoh': 10.0,
            'mos': 0.5,
            'status': 'critical',
            'lots': []
        },
        102: {  # Warning stock
            'desID': 102,
            'description': 'Warning Item B',
            'eid': 1,
            'essentialName': 'Category A',
            'combinedSoh': 30.0,
            'mos': 1.5,
            'status': 'warning',
            'lots': []
        },
        103: {  # Optimal stock
            'desID': 103,
            'description': 'Optimal Item C',
            'eid': 1,
            'essentialName': 'Category A',
            'combinedSoh': 100.0,
            'mos': 5.0,
            'status': 'optimal',
            'lots': []
        }
    }


@pytest.fixture
def mock_item_balances_with_expiry():
    """Mock item_balances with lots having expiry dates."""
    return {
        201: {
            'desID': 201,
            'description': 'Aspirin 100mg',
            'eid': 1,
            'essentialName': 'Essential Medicines',
            'combinedSoh': 150.0,
            'mos': 3.0,
            'status': 'optimal',
            'lots': [
                {
                    'itemID': 2001,
                    'lotNo': 'ASP-001',
                    'exDate': '2025-12-01',
                    'rawExDate': datetime(2025, 12, 1),  # Expired
                    'quantity': 50.0
                },
                {
                    'itemID': 2002,
                    'lotNo': 'ASP-002',
                    'exDate': '2026-03-01',
                    'rawExDate': datetime(2026, 3, 1),  # ~1.5 months (high)
                    'quantity': 100.0
                }
            ]
        },
        202: {
            'desID': 202,
            'description': 'Ibuprofen 200mg',
            'eid': 1,
            'essentialName': 'Essential Medicines',
            'combinedSoh': 200.0,
            'mos': 4.0,
            'status': 'optimal',
            'lots': [
                {
                    'itemID': 2003,
                    'lotNo': 'IBU-001',
                    'exDate': '2026-06-15',
                    'rawExDate': datetime(2026, 6, 15),  # ~5 months (medium)
                    'quantity': 200.0
                }
            ]
        },
        203: {
            'desID': 203,
            'description': 'Vitamin C 500mg',
            'eid': 1,
            'essentialName': 'Essential Medicines',
            'combinedSoh': 300.0,
            'mos': 5.0,
            'status': 'optimal',
            'lots': [
                {
                    'itemID': 2004,
                    'lotNo': 'VIT-001',
                    'exDate': '2027-01-15',
                    'rawExDate': datetime(2027, 1, 15),  # ~12 months (no alert)
                    'quantity': 300.0
                }
            ]
        }
    }


# ============================================================================
# Expiry Module Tests
# ============================================================================

class TestSixMonthWindow:
    """Test six-month expiry window calculation."""

    def test_basic_calculation(self):
        """Test basic six-month window calculation."""
        ref = datetime(2026, 1, 15)
        window = get_six_month_window(ref)

        assert window.year == 2026
        assert window.month == 7
        assert window.day == 31
        assert window.hour == 23
        assert window.minute == 59
        assert window.second == 59

    def test_year_boundary_crossing(self):
        """Test calculation crossing year boundary."""
        ref = datetime(2026, 12, 15)
        window = get_six_month_window(ref)

        assert window.year == 2027
        assert window.month == 6
        assert window.day == 30  # June has 30 days
        assert window.hour == 23
        assert window.minute == 59

    def test_february_handling(self):
        """Test calculation from February (handles short month)."""
        ref = datetime(2026, 2, 15)
        window = get_six_month_window(ref)

        assert window.year == 2026
        assert window.month == 8
        assert window.day == 31  # August has 31 days

    def test_leap_year_february(self):
        """Test calculation crossing leap year February."""
        ref = datetime(2024, 8, 15)  # 2024 is leap year
        window = get_six_month_window(ref)

        assert window.year == 2025
        assert window.month == 2
        assert window.day == 28  # 2025 is not leap year

    def test_end_of_month(self):
        """Test calculation from end of month."""
        ref = datetime(2026, 1, 31)
        window = get_six_month_window(ref)

        assert window.year == 2026
        assert window.month == 7
        assert window.day == 31


class TestMonthsCalculation:
    """Test months until expiry calculation."""

    def test_exact_two_months(self):
        """Test calculation for approximately 2 months."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2026, 3, 15)  # Exactly 2 months (60 days)
        months = calculate_months_until_expiry(exp, ref)

        assert months == 2

    def test_negative_months(self):
        """Test calculation for expired items (negative months)."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2025, 12, 1)  # 45 days ago
        months = calculate_months_until_expiry(exp, ref)

        assert months < 0

    def test_six_months(self):
        """Test calculation for approximately 6 months."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2026, 7, 15)  # ~6 months
        months = calculate_months_until_expiry(exp, ref)

        assert months == 6

    def test_one_year(self):
        """Test calculation for approximately 1 year."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2027, 1, 15)  # 365 days
        months = calculate_months_until_expiry(exp, ref)

        assert months == 12


class TestExpirySeverity:
    """Test expiry severity determination."""

    def test_expired_item(self):
        """Test expired item returns critical."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2025, 12, 1)
        window = get_six_month_window(ref)

        severity = determine_expiry_severity(exp, ref, window)

        assert severity == "critical"

    def test_expired_today(self):
        """Test item expiring today is critical."""
        ref = datetime(2026, 1, 15, 12, 0, 0)
        exp = datetime(2026, 1, 15, 0, 0, 0)  # Same day, earlier time

        severity = determine_expiry_severity(exp, ref)

        assert severity == "critical"

    def test_high_risk_two_months(self):
        """Test high risk for 2 months remaining."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2026, 3, 15)  # ~2 months
        window = get_six_month_window(ref)

        severity = determine_expiry_severity(exp, ref, window)

        assert severity == "high"

    def test_high_risk_three_months(self):
        """Test high risk for exactly 3 months remaining."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2026, 4, 16)  # ~3 months (91 days)
        window = get_six_month_window(ref)

        severity = determine_expiry_severity(exp, ref, window)

        assert severity == "high"

    def test_medium_risk_five_months(self):
        """Test medium risk for 5 months remaining."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2026, 6, 15)  # ~5 months
        window = get_six_month_window(ref)

        severity = determine_expiry_severity(exp, ref, window)

        assert severity == "medium"

    def test_no_alert_beyond_six_months(self):
        """Test no alert for items beyond 6 months."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2026, 9, 15)  # ~8 months
        window = get_six_month_window(ref)

        severity = determine_expiry_severity(exp, ref, window)

        assert severity is None

    def test_auto_calculate_window(self):
        """Test severity determination without pre-calculated window."""
        ref = datetime(2026, 1, 15)
        exp = datetime(2026, 3, 15)

        # Don't pass window - should calculate internally
        severity = determine_expiry_severity(exp, ref)

        assert severity == "high"


class TestExpiryMessageFormatting:
    """Test expiry message formatting."""

    def test_expired_message(self):
        """Test expired item message format."""
        message = format_expiry_message(
            "Paracetamol 500mg",
            "LOT-001",
            "2025-12-01",
            "critical"
        )

        assert "Expired on 2025-12-01" in message
        assert "LOT-001" in message

    def test_high_risk_message(self):
        """Test high risk message format."""
        message = format_expiry_message(
            "Aspirin 100mg",
            "LOT-002",
            "2026-03-15",
            "high",
            2
        )

        assert "Expiry warning!" in message
        assert "2026-03-15" in message
        assert "2 months" in message

    def test_medium_risk_message(self):
        """Test medium risk message format."""
        message = format_expiry_message(
            "Ibuprofen 200mg",
            "LOT-003",
            "2026-06-15",
            "medium",
            5
        )

        assert "Expiry warning!" in message
        assert "2026-06-15" in message
        assert "5 months" in message


class TestExpiryTracking:
    """Test expiry tracking for items."""

    def test_track_expiry_for_item(self, mock_item_with_lots):
        """Test adding expiry tracking to item lots."""
        ref = datetime(2026, 1, 15)

        result = track_expiry_for_item(mock_item_with_lots, ref)

        # Check that expiry fields were added to lots
        lots = result['lots']
        assert len(lots) == 4

        # Expired lot
        assert lots[0]['expirySeverity'] == 'critical'
        assert lots[0]['monthsUntilExpiry'] < 0

        # High risk lot
        assert lots[1]['expirySeverity'] == 'high'
        assert lots[1]['monthsUntilExpiry'] <= 3

        # Medium risk lot
        assert lots[2]['expirySeverity'] == 'medium'
        assert lots[2]['monthsUntilExpiry'] > 3

        # No alert lot
        assert lots[3]['expirySeverity'] is None

    def test_track_expiry_all_items(self, mock_item_balances_with_expiry):
        """Test tracking expiry for all items in item_balances."""
        ref = datetime(2026, 1, 15)

        result = track_expiry(mock_item_balances_with_expiry, ref)

        # Check that all items have expiry tracking
        for des_id, item in result.items():
            for lot in item['lots']:
                assert 'expirySeverity' in lot
                assert 'monthsUntilExpiry' in lot

    def test_track_expiry_no_date(self):
        """Test tracking expiry for lot without expiry date."""
        item = {
            'desID': 999,
            'description': 'Test Item',
            'lots': [
                {
                    'itemID': 9999,
                    'lotNo': 'LOT-NO-DATE',
                    'exDate': '',
                    'rawExDate': None,
                    'quantity': 100.0
                }
            ]
        }

        result = track_expiry_for_item(item)

        assert result['lots'][0]['expirySeverity'] is None
        assert result['lots'][0]['monthsUntilExpiry'] is None


# ============================================================================
# Alerts Module Tests
# ============================================================================

class TestLowStockAlerts:
    """Test low stock alert generation."""

    def test_generate_low_stock_alerts(self, mock_item_balances_with_mos):
        """Test generating low stock alerts from MOS."""
        alerts = generate_low_stock_alerts(mock_item_balances_with_mos)

        # Should have 2 alerts: 1 critical, 1 warning
        assert len(alerts) == 2

        # Find critical alert
        critical = [a for a in alerts if a['severity'] == 'critical']
        assert len(critical) == 1
        assert critical[0]['type'] == 'low_stock'
        assert 'Critical Item A' in critical[0]['message']
        assert critical[0]['itemInfo']['mos'] == 0.5

        # Find warning alert
        warning = [a for a in alerts if a['severity'] == 'warning']
        assert len(warning) == 1
        assert warning[0]['type'] == 'low_stock'
        assert 'Warning Item B' in warning[0]['message']
        assert warning[0]['itemInfo']['mos'] == 1.5

    def test_low_stock_alert_structure(self, mock_item_balances_with_mos):
        """Test low stock alert has correct structure."""
        alerts = generate_low_stock_alerts(mock_item_balances_with_mos)
        alert = alerts[0]

        # Check required fields
        assert 'severity' in alert
        assert 'type' in alert
        assert alert['type'] == 'low_stock'
        assert 'message' in alert
        assert 'itemInfo' in alert

        # Check itemInfo structure
        item_info = alert['itemInfo']
        assert 'desID' in item_info
        assert 'description' in item_info
        assert 'eid' in item_info
        assert 'essentialName' in item_info
        assert 'combinedSoh' in item_info
        assert 'mos' in item_info

    def test_no_low_stock_alerts_all_optimal(self):
        """Test no alerts when all items are optimal."""
        item_balances = {
            101: {
                'desID': 101,
                'description': 'Optimal Item',
                'eid': 1,
                'essentialName': 'Category A',
                'combinedSoh': 100.0,
                'mos': 5.0,
                'status': 'optimal',
                'lots': []
            }
        }

        alerts = generate_low_stock_alerts(item_balances)

        assert len(alerts) == 0


class TestExpiryAlerts:
    """Test expiry alert generation."""

    def test_generate_expiry_alerts(self, mock_item_balances_with_expiry):
        """Test generating expiry alerts."""
        ref = datetime(2026, 1, 15)
        alerts = generate_expiry_alerts(mock_item_balances_with_expiry, ref)

        # Should have 3 alerts: 1 critical, 1 high, 1 medium
        # (Vitamin C is beyond 6 months, so no alert)
        assert len(alerts) == 3

        # Count by severity
        critical = [a for a in alerts if a['severity'] == 'critical']
        high = [a for a in alerts if a['severity'] == 'high']
        medium = [a for a in alerts if a['severity'] == 'medium']

        assert len(critical) == 1  # Aspirin LOT-001 (expired)
        assert len(high) == 1      # Aspirin LOT-002 (~1.5 months)
        assert len(medium) == 1    # Ibuprofen LOT-001 (~5 months)

    def test_expiry_alert_structure(self, mock_item_balances_with_expiry):
        """Test expiry alert has correct structure."""
        ref = datetime(2026, 1, 15)
        alerts = generate_expiry_alerts(mock_item_balances_with_expiry, ref)
        alert = alerts[0]

        # Check required fields
        assert 'severity' in alert
        assert 'type' in alert
        assert alert['type'] == 'expiry'
        assert 'message' in alert
        assert 'itemInfo' in alert
        assert 'lotInfo' in alert

        # Check lotInfo structure
        lot_info = alert['lotInfo']
        assert 'itemID' in lot_info
        assert 'lotNo' in lot_info
        assert 'exDate' in lot_info
        assert 'lotBalance' in lot_info
        assert 'monthsUntilExpiry' in lot_info

    def test_no_expiry_alerts_all_ok(self):
        """Test no expiry alerts when all lots are beyond 6 months."""
        item_balances = {
            301: {
                'desID': 301,
                'description': 'Long Expiry Item',
                'eid': 1,
                'essentialName': 'Category A',
                'combinedSoh': 100.0,
                'lots': [
                    {
                        'itemID': 3001,
                        'lotNo': 'LOT-LONG',
                        'exDate': '2027-01-15',
                        'rawExDate': datetime(2027, 1, 15),  # 12 months away
                        'quantity': 100.0
                    }
                ]
            }
        }

        ref = datetime(2026, 1, 15)
        alerts = generate_expiry_alerts(item_balances, ref)

        assert len(alerts) == 0

    def test_expiry_alerts_skip_no_date(self):
        """Test that lots without expiry dates are skipped."""
        item_balances = {
            401: {
                'desID': 401,
                'description': 'No Date Item',
                'eid': 1,
                'essentialName': 'Category A',
                'combinedSoh': 100.0,
                'lots': [
                    {
                        'itemID': 4001,
                        'lotNo': 'LOT-NO-DATE',
                        'exDate': '',
                        'rawExDate': None,
                        'quantity': 100.0
                    }
                ]
            }
        }

        ref = datetime(2026, 1, 15)
        alerts = generate_expiry_alerts(item_balances, ref)

        assert len(alerts) == 0


class TestCombinedAlerts:
    """Test combined alert generation."""

    def test_generate_all_alerts(self, mock_item_balances_with_mos, mock_item_balances_with_expiry):
        """Test generating all alerts (low stock + expiry)."""
        # Merge mock data
        combined = {**mock_item_balances_with_mos, **mock_item_balances_with_expiry}

        ref = datetime(2026, 1, 15)
        alerts = generate_all_alerts(combined, ref)

        # Should have both low stock and expiry alerts
        low_stock = [a for a in alerts if a['type'] == 'low_stock']
        expiry = [a for a in alerts if a['type'] == 'expiry']

        assert len(low_stock) == 2  # From mock_item_balances_with_mos
        assert len(expiry) == 3     # From mock_item_balances_with_expiry
        assert len(alerts) == 5


class TestAlertFiltering:
    """Test alert filtering functions."""

    @pytest.fixture
    def mixed_alerts(self):
        """Mock alerts with mixed severities and types."""
        return [
            {'severity': 'critical', 'type': 'low_stock', 'message': 'Critical 1'},
            {'severity': 'critical', 'type': 'expiry', 'message': 'Critical 2'},
            {'severity': 'high', 'type': 'expiry', 'message': 'High 1'},
            {'severity': 'warning', 'type': 'low_stock', 'message': 'Warning 1'},
            {'severity': 'medium', 'type': 'expiry', 'message': 'Medium 1'},
        ]

    def test_filter_by_severity(self, mixed_alerts):
        """Test filtering alerts by severity."""
        critical = filter_alerts_by_severity(mixed_alerts, 'critical')
        assert len(critical) == 2

        high = filter_alerts_by_severity(mixed_alerts, 'high')
        assert len(high) == 1

        warning = filter_alerts_by_severity(mixed_alerts, 'warning')
        assert len(warning) == 1

        medium = filter_alerts_by_severity(mixed_alerts, 'medium')
        assert len(medium) == 1

    def test_filter_by_type(self, mixed_alerts):
        """Test filtering alerts by type."""
        low_stock = filter_alerts_by_type(mixed_alerts, 'low_stock')
        assert len(low_stock) == 2

        expiry = filter_alerts_by_type(mixed_alerts, 'expiry')
        assert len(expiry) == 3

    def test_get_critical_alerts(self, mixed_alerts):
        """Test get critical alerts helper."""
        critical = get_critical_alerts(mixed_alerts)
        assert len(critical) == 2
        assert all(a['severity'] == 'critical' for a in critical)

    def test_get_high_alerts(self, mixed_alerts):
        """Test get high alerts helper."""
        high = get_high_alerts(mixed_alerts)
        assert len(high) == 1
        assert all(a['severity'] == 'high' for a in high)

    def test_get_warning_alerts(self, mixed_alerts):
        """Test get warning alerts helper."""
        warning = get_warning_alerts(mixed_alerts)
        assert len(warning) == 1
        assert all(a['severity'] == 'warning' for a in warning)

    def test_get_medium_alerts(self, mixed_alerts):
        """Test get medium alerts helper."""
        medium = get_medium_alerts(mixed_alerts)
        assert len(medium) == 1
        assert all(a['severity'] == 'medium' for a in medium)

    def test_get_low_stock_alerts(self, mixed_alerts):
        """Test get low stock alerts helper."""
        low_stock = get_low_stock_alerts(mixed_alerts)
        assert len(low_stock) == 2
        assert all(a['type'] == 'low_stock' for a in low_stock)

    def test_get_expiry_alerts(self, mixed_alerts):
        """Test get expiry alerts helper."""
        expiry = get_expiry_alerts(mixed_alerts)
        assert len(expiry) == 3
        assert all(a['type'] == 'expiry' for a in expiry)

    def test_sort_alerts_by_severity(self, mixed_alerts):
        """Test sorting alerts by severity."""
        sorted_alerts = sort_alerts_by_severity(mixed_alerts)

        # Check order: critical > high > warning > medium
        assert sorted_alerts[0]['severity'] == 'critical'
        assert sorted_alerts[1]['severity'] == 'critical'
        assert sorted_alerts[2]['severity'] == 'high'
        assert sorted_alerts[3]['severity'] == 'warning'
        assert sorted_alerts[4]['severity'] == 'medium'

    def test_get_alert_summary(self, mixed_alerts):
        """Test alert summary generation."""
        summary = get_alert_summary(mixed_alerts)

        assert summary['total'] == 5
        assert summary['bySeverity']['critical'] == 2
        assert summary['bySeverity']['high'] == 1
        assert summary['bySeverity']['warning'] == 1
        assert summary['bySeverity']['medium'] == 1
        assert summary['byType']['low_stock'] == 2
        assert summary['byType']['expiry'] == 3


# ============================================================================
# Integration Tests
# ============================================================================

class TestBatch03Integration:
    """Integration tests combining Batches 1-3."""

    def test_full_pipeline(self):
        """Test full pipeline: item_balances → expiry tracking → alerts."""
        # Mock complete item_balances with MOS and lots
        item_balances = {
            501: {
                'desID': 501,
                'description': 'Complete Item',
                'eid': 1,
                'essentialName': 'Test Category',
                'combinedSoh': 50.0,
                'mos': 0.8,  # Critical stock
                'status': 'critical',
                'lots': [
                    {
                        'itemID': 5001,
                        'lotNo': 'LOT-EXP-SOON',
                        'exDate': '2026-03-01',
                        'rawExDate': datetime(2026, 3, 1),  # ~1.5 months (high)
                        'quantity': 50.0
                    }
                ]
            }
        }

        ref = datetime(2026, 1, 15)

        # Generate all alerts
        all_alerts = generate_all_alerts(item_balances, ref)

        # Should have 2 alerts: 1 low stock (critical) + 1 expiry (high)
        assert len(all_alerts) == 2

        low_stock = get_low_stock_alerts(all_alerts)
        expiry_alerts = get_expiry_alerts(all_alerts)

        assert len(low_stock) == 1
        assert len(expiry_alerts) == 1

        # Check low stock alert
        assert low_stock[0]['severity'] == 'critical'
        assert low_stock[0]['itemInfo']['mos'] == 0.8

        # Check expiry alert
        assert expiry_alerts[0]['severity'] == 'high'
        assert expiry_alerts[0]['lotInfo']['lotNo'] == 'LOT-EXP-SOON'
