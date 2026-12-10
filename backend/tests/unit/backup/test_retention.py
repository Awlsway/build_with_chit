"""Tests for backup retention policy.

Tests retention bucket classification and pruning decisions.
"""

import pytest
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

from app.services.backup.retention import (
    RetentionPolicy,
    apply_retention_policy,
    format_retention_report
)


def create_backup(backup_id: str, days_ago: int) -> Dict[str, Any]:
    """Create a test backup record.

    Args:
        backup_id: Backup identifier
        days_ago: How many days ago the backup was created

    Returns:
        Backup record dictionary
    """
    created_at = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return {
        'backup_id': backup_id,
        'created_at': created_at.isoformat(),
        'filename': f'/backups/{backup_id}.lanbackup',
        'file_size': 1024 * 1024 * 10,  # 10 MB
        'sha256_checksum': 'abc123'
    }


def create_backups_sequence(count: int, start_days_ago: int = 0) -> List[Dict[str, Any]]:
    """Create a sequence of daily backups.

    Args:
        count: Number of backups to create
        start_days_ago: Starting point (days ago)

    Returns:
        List of backup records
    """
    return [
        create_backup(f'backup-{i}', start_days_ago + i)
        for i in range(count)
    ]


class TestRetentionPolicyInitialization:
    """Test retention policy initialization."""

    def test_default_policy(self):
        """Test default retention policy values."""
        policy = RetentionPolicy()
        assert policy.daily_count == 14
        assert policy.weekly_count == 8
        assert policy.monthly_count == 6

    def test_custom_policy(self):
        """Test custom retention policy values."""
        policy = RetentionPolicy(daily_count=7, weekly_count=4, monthly_count=3)
        assert policy.daily_count == 7
        assert policy.weekly_count == 4
        assert policy.monthly_count == 3


class TestDailyBucketClassification:
    """Test daily bucket classification."""

    def test_classify_fewer_than_daily_count(self):
        """Test classification when fewer backups than daily count."""
        policy = RetentionPolicy(daily_count=14)
        backups = create_backups_sequence(10)

        result = policy.classify_backups(backups)

        assert len(result['daily']) == 10
        assert len(result['weekly']) == 0
        assert len(result['monthly']) == 0
        assert len(result['prunable']) == 0

    def test_classify_exactly_daily_count(self):
        """Test classification with exactly daily count backups."""
        policy = RetentionPolicy(daily_count=14)
        backups = create_backups_sequence(14)

        result = policy.classify_backups(backups)

        assert len(result['daily']) == 14
        assert len(result['weekly']) == 0
        assert len(result['monthly']) == 0
        assert len(result['prunable']) == 0

    def test_classify_more_than_daily_count(self):
        """Test classification with more than daily count backups."""
        policy = RetentionPolicy(daily_count=14)
        backups = create_backups_sequence(20)

        result = policy.classify_backups(backups)

        # First 14 should be in daily bucket
        assert len(result['daily']) == 14
        # Remaining should be classified into weekly/monthly/prunable
        assert len(result['daily']) + len(result['weekly']) + len(result['monthly']) + len(result['prunable']) == 20

    def test_daily_bucket_contains_newest(self):
        """Test that daily bucket contains the newest backups."""
        policy = RetentionPolicy(daily_count=5)
        backups = create_backups_sequence(10)

        result = policy.classify_backups(backups)

        # Daily bucket should have the first 5 (newest)
        assert len(result['daily']) == 5
        daily_ids = set(result['daily'])

        # Check that these are the newest backups
        for i in range(5):
            assert f'backup-{i}' in daily_ids


class TestWeeklyBucketClassification:
    """Test weekly bucket classification."""

    def test_weekly_one_per_week(self):
        """Test that weekly bucket keeps one backup per week."""
        policy = RetentionPolicy(daily_count=7, weekly_count=4)

        # Create backups for 11 weeks (7 daily + 4 weekly)
        backups = []
        for week in range(11):
            # One backup per week, 7 days apart
            backups.append(create_backup(f'backup-week-{week}', week * 7))

        result = policy.classify_backups(backups)

        # First 7 should be daily
        assert len(result['daily']) == 7

        # Next 4 weeks should be in weekly bucket
        assert len(result['weekly']) == 4

    def test_weekly_keeps_newest_per_week(self):
        """Test that weekly bucket keeps newest backup per week."""
        policy = RetentionPolicy(daily_count=0, weekly_count=2)

        # Create multiple backups in same week
        backups = [
            create_backup('backup-week1-day1', 7),
            create_backup('backup-week1-day2', 8),
            create_backup('backup-week1-day3', 9),
            create_backup('backup-week2-day1', 14),
            create_backup('backup-week2-day2', 15),
        ]

        result = policy.classify_backups(backups)

        # Should keep newest from each week
        assert len(result['weekly']) == 2
        weekly_ids = set(result['weekly'])

        # Newest from week 1 (day 7) and week 2 (day 14)
        assert 'backup-week1-day1' in weekly_ids
        assert 'backup-week2-day1' in weekly_ids

    def test_weekly_respects_count_limit(self):
        """Test that weekly bucket respects count limit."""
        policy = RetentionPolicy(daily_count=7, weekly_count=3)

        # Create 10 weeks of backups
        backups = [create_backup(f'backup-week-{w}', 7 + w * 7) for w in range(10)]

        result = policy.classify_backups(backups)

        # Should only keep 3 weekly backups
        assert len(result['weekly']) <= 3


class TestMonthlyBucketClassification:
    """Test monthly bucket classification."""

    def test_monthly_one_per_month(self):
        """Test that monthly bucket keeps one backup per month."""
        policy = RetentionPolicy(daily_count=14, weekly_count=4, monthly_count=6)

        # Create backups for 12 months
        backups = []
        for month in range(12):
            # One backup per month, 30 days apart
            backups.append(create_backup(f'backup-month-{month}', month * 30))

        result = policy.classify_backups(backups)

        # Should have monthly backups
        assert len(result['monthly']) >= 1

    def test_monthly_keeps_newest_per_month(self):
        """Test that monthly bucket keeps newest backup per month."""
        policy = RetentionPolicy(daily_count=0, weekly_count=0, monthly_count=2)

        # Create multiple backups in same month
        base_date = datetime(2024, 1, 1, tzinfo=timezone.utc)
        backups = [
            {
                'backup_id': 'backup-jan-01',
                'created_at': base_date.replace(day=1).isoformat(),
                'filename': '/backups/jan-01.lanbackup',
                'file_size': 1024,
                'sha256_checksum': 'abc'
            },
            {
                'backup_id': 'backup-jan-15',
                'created_at': base_date.replace(day=15).isoformat(),
                'filename': '/backups/jan-15.lanbackup',
                'file_size': 1024,
                'sha256_checksum': 'abc'
            },
            {
                'backup_id': 'backup-jan-30',
                'created_at': base_date.replace(day=30).isoformat(),
                'filename': '/backups/jan-30.lanbackup',
                'file_size': 1024,
                'sha256_checksum': 'abc'
            },
            {
                'backup_id': 'backup-feb-28',
                'created_at': base_date.replace(month=2, day=28).isoformat(),
                'filename': '/backups/feb-28.lanbackup',
                'file_size': 1024,
                'sha256_checksum': 'abc'
            }
        ]

        result = policy.classify_backups(backups)

        # Should keep newest from January and February
        assert len(result['monthly']) == 2
        monthly_ids = set(result['monthly'])

        # Should be the newest from each month
        assert 'backup-jan-30' in monthly_ids
        assert 'backup-feb-28' in monthly_ids

    def test_monthly_respects_count_limit(self):
        """Test that monthly bucket respects count limit."""
        policy = RetentionPolicy(daily_count=0, weekly_count=0, monthly_count=3)

        # Create 10 months of backups
        backups = [create_backup(f'backup-month-{m}', m * 30) for m in range(10)]

        result = policy.classify_backups(backups)

        # Should only keep 3 monthly backups
        assert len(result['monthly']) <= 3


class TestPrunableBackups:
    """Test prunable backup identification."""

    def test_prunable_beyond_all_buckets(self):
        """Test that old backups beyond all buckets are prunable."""
        policy = RetentionPolicy(daily_count=7, weekly_count=4, monthly_count=3)

        # Create 90 days of daily backups (way beyond retention)
        backups = create_backups_sequence(90)

        result = policy.classify_backups(backups)

        # Should have prunable backups
        assert len(result['prunable']) > 0

        # Total should equal input
        total = (len(result['daily']) + len(result['weekly']) +
                len(result['monthly']) + len(result['prunable']))
        assert total == 90

    def test_no_prunable_within_retention(self):
        """Test that no backups are prunable within retention period."""
        policy = RetentionPolicy(daily_count=14, weekly_count=8, monthly_count=6)

        # Create only 20 backups (within retention)
        backups = create_backups_sequence(20)

        result = policy.classify_backups(backups)

        # Should have no prunable backups
        assert len(result['prunable']) == 0

    def test_get_prunable_backups_method(self):
        """Test get_prunable_backups convenience method."""
        policy = RetentionPolicy(daily_count=5)

        backups = create_backups_sequence(10)
        prunable = policy.get_prunable_backups(backups)

        # Should have prunable IDs
        assert isinstance(prunable, list)
        assert all(isinstance(bid, str) for bid in prunable)


class TestRetentionEdgeCases:
    """Test edge cases in retention logic."""

    def test_empty_backup_list(self):
        """Test classification with empty backup list."""
        policy = RetentionPolicy()
        result = policy.classify_backups([])

        assert result['daily'] == []
        assert result['weekly'] == []
        assert result['monthly'] == []
        assert result['prunable'] == []

    def test_single_backup(self):
        """Test classification with single backup."""
        policy = RetentionPolicy()
        backups = [create_backup('backup-1', 0)]

        result = policy.classify_backups(backups)

        assert len(result['daily']) == 1
        assert len(result['weekly']) == 0
        assert len(result['monthly']) == 0
        assert len(result['prunable']) == 0

    def test_unsorted_input_handled(self):
        """Test that unsorted input is handled correctly."""
        policy = RetentionPolicy(daily_count=5)

        # Create backups in random order
        backups = [
            create_backup('backup-5', 5),
            create_backup('backup-1', 1),
            create_backup('backup-3', 3),
            create_backup('backup-2', 2),
            create_backup('backup-4', 4)
        ]

        result = policy.classify_backups(backups)

        # Should still classify correctly (newest should be in daily)
        assert len(result['daily']) == 5
        assert 'backup-1' in result['daily']  # Most recent


class TestRetentionStatus:
    """Test retention status queries."""

    def test_get_retention_status(self):
        """Test getting retention status for each backup."""
        policy = RetentionPolicy(daily_count=5, weekly_count=2, monthly_count=1)
        backups = create_backups_sequence(20)

        status = policy.get_retention_status(backups)

        # Should have status for all backups
        assert len(status) == 20

        # All statuses should be valid
        valid_statuses = {'daily', 'weekly', 'monthly', 'prunable'}
        assert all(s in valid_statuses for s in status.values())

    def test_should_prune_method(self):
        """Test should_prune convenience method."""
        policy = RetentionPolicy(daily_count=5)
        backups = create_backups_sequence(10)

        # Newest backups should not be prunable
        assert policy.should_prune('backup-0', backups) is False
        assert policy.should_prune('backup-4', backups) is False

        # Older backups should be prunable
        assert policy.should_prune('backup-9', backups) is True


class TestBucketSummary:
    """Test bucket summary generation."""

    def test_get_bucket_summary(self):
        """Test getting bucket summary with counts."""
        policy = RetentionPolicy(daily_count=10, weekly_count=5, monthly_count=3)
        backups = create_backups_sequence(30)

        summary = policy.get_bucket_summary(backups)

        assert 'total' in summary
        assert 'daily' in summary
        assert 'weekly' in summary
        assert 'monthly' in summary
        assert 'prunable' in summary
        assert 'buckets' in summary

        assert summary['total'] == 30
        assert summary['daily'] == 10

    def test_bucket_summary_contains_details(self):
        """Test that bucket summary contains detailed bucket info."""
        policy = RetentionPolicy(daily_count=5, weekly_count=2)
        backups = create_backups_sequence(15)

        summary = policy.get_bucket_summary(backups)

        # Should have bucket details
        assert 'buckets' in summary
        assert 'daily' in summary['buckets']
        assert 'weekly' in summary['buckets']
        assert 'monthly' in summary['buckets']

        # Daily should be a list of IDs
        assert isinstance(summary['buckets']['daily'], list)
        assert len(summary['buckets']['daily']) == 5


class TestApplyRetentionPolicy:
    """Test apply_retention_policy convenience function."""

    def test_apply_retention_returns_kept_and_prunable(self):
        """Test that apply_retention_policy returns two lists."""
        backups = create_backups_sequence(20)
        kept, prunable = apply_retention_policy(backups)

        assert isinstance(kept, list)
        assert isinstance(prunable, list)
        assert len(kept) + len(prunable) == 20

    def test_apply_retention_with_custom_policy(self):
        """Test applying custom retention policy."""
        policy = RetentionPolicy(daily_count=5, weekly_count=0, monthly_count=0)
        backups = create_backups_sequence(10)

        kept, prunable = apply_retention_policy(backups, policy)

        assert len(kept) == 5
        assert len(prunable) == 5


class TestFormatRetentionReport:
    """Test retention report formatting."""

    def test_format_retention_report(self):
        """Test formatting retention report."""
        backups = create_backups_sequence(20)
        report = format_retention_report(backups)

        assert isinstance(report, str)
        assert 'Backup Retention Summary' in report
        assert 'Total backups:' in report
        assert 'Daily bucket:' in report
        assert 'Weekly bucket:' in report
        assert 'Monthly bucket:' in report

    def test_format_report_with_custom_policy(self):
        """Test formatting report with custom policy."""
        policy = RetentionPolicy(daily_count=5, weekly_count=2, monthly_count=1)
        backups = create_backups_sequence(15)

        report = format_retention_report(backups, policy)

        assert isinstance(report, str)
        assert len(report) > 0


class TestRetentionConsistency:
    """Test consistency of retention classifications."""

    def test_all_backups_classified_once(self):
        """Test that each backup appears in exactly one bucket."""
        policy = RetentionPolicy()
        backups = create_backups_sequence(50)

        result = policy.classify_backups(backups)

        # Collect all classified backup IDs
        all_classified = (
            set(result['daily']) |
            set(result['weekly']) |
            set(result['monthly']) |
            set(result['prunable'])
        )

        # Should match input backup IDs
        input_ids = {b['backup_id'] for b in backups}
        assert all_classified == input_ids

    def test_no_duplicate_classifications(self):
        """Test that no backup appears in multiple buckets."""
        policy = RetentionPolicy()
        backups = create_backups_sequence(50)

        result = policy.classify_backups(backups)

        # Check for overlaps
        daily_set = set(result['daily'])
        weekly_set = set(result['weekly'])
        monthly_set = set(result['monthly'])
        prunable_set = set(result['prunable'])

        assert len(daily_set & weekly_set) == 0
        assert len(daily_set & monthly_set) == 0
        assert len(daily_set & prunable_set) == 0
        assert len(weekly_set & monthly_set) == 0
        assert len(weekly_set & prunable_set) == 0
        assert len(monthly_set & prunable_set) == 0
