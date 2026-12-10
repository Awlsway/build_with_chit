"""Backup retention policy management.

Implements retention buckets: daily, weekly, monthly, and prunable.
Provides classification and reporting for backup lifecycle management.
"""

from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple, Optional
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class RetentionPolicy:
    """Backup retention policy.

    Implements a tiered retention strategy:
    - Daily: Keep the N most recent backups
    - Weekly: Keep one backup per week for W weeks (after daily period)
    - Monthly: Keep one backup per month for M months (after weekly period)
    - Prunable: Everything older than the retention periods
    """

    def __init__(
        self,
        daily_count: int = 14,
        weekly_count: int = 8,
        monthly_count: int = 6
    ):
        """Initialize retention policy.

        Args:
            daily_count: Number of daily backups to keep (default: 14)
            weekly_count: Number of weekly backups to keep (default: 8)
            monthly_count: Number of monthly backups to keep (default: 6)
        """
        self.daily_count = daily_count
        self.weekly_count = weekly_count
        self.monthly_count = monthly_count

    def classify_backups(self, backups: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Classify backups into retention buckets.

        Args:
            backups: List of backup records with 'backup_id' and 'created_at'

        Returns:
            Dictionary with keys 'daily', 'weekly', 'monthly', 'prunable',
            each containing a list of backup_ids
        """
        if not backups:
            return {
                'daily': [],
                'weekly': [],
                'monthly': [],
                'prunable': []
            }

        # Sort by created_at (newest first)
        sorted_backups = sorted(
            backups,
            key=lambda b: datetime.fromisoformat(b['created_at'].replace('Z', '+00:00')),
            reverse=True
        )

        result = {
            'daily': [],
            'weekly': [],
            'monthly': [],
            'prunable': []
        }

        # Daily bucket: first N backups
        daily_backups = sorted_backups[:self.daily_count]
        result['daily'] = [b['backup_id'] for b in daily_backups]

        # Remaining backups for weekly/monthly/prunable classification
        remaining = sorted_backups[self.daily_count:]

        if not remaining:
            return result

        # Weekly bucket: one per ISO week
        weekly_buckets = defaultdict(list)
        for backup in remaining:
            created_dt = datetime.fromisoformat(backup['created_at'].replace('Z', '+00:00'))
            # ISO week: (year, week_number)
            week_key = created_dt.isocalendar()[:2]  # (year, week)
            weekly_buckets[week_key].append(backup)

        # Keep newest backup from each week (up to weekly_count weeks)
        weekly_weeks = sorted(weekly_buckets.keys(), reverse=True)[:self.weekly_count]
        weekly_backup_ids = []

        for week_key in weekly_weeks:
            # Get newest backup from this week (already sorted newest first)
            newest_in_week = weekly_buckets[week_key][0]
            weekly_backup_ids.append(newest_in_week['backup_id'])

        result['weekly'] = weekly_backup_ids

        # Monthly bucket: backups not in daily or weekly
        weekly_ids_set = set(weekly_backup_ids)
        remaining_for_monthly = [
            b for b in remaining
            if b['backup_id'] not in weekly_ids_set
        ]

        if remaining_for_monthly:
            monthly_buckets = defaultdict(list)
            for backup in remaining_for_monthly:
                created_dt = datetime.fromisoformat(backup['created_at'].replace('Z', '+00:00'))
                # Month key: (year, month)
                month_key = (created_dt.year, created_dt.month)
                monthly_buckets[month_key].append(backup)

            # Keep newest backup from each month (up to monthly_count months)
            monthly_months = sorted(monthly_buckets.keys(), reverse=True)[:self.monthly_count]
            monthly_backup_ids = []

            for month_key in monthly_months:
                # Get newest backup from this month
                newest_in_month = monthly_buckets[month_key][0]
                monthly_backup_ids.append(newest_in_month['backup_id'])

            result['monthly'] = monthly_backup_ids

            # Prunable: everything not in daily, weekly, or monthly
            monthly_ids_set = set(monthly_backup_ids)
            result['prunable'] = [
                b['backup_id'] for b in remaining_for_monthly
                if b['backup_id'] not in monthly_ids_set
            ]

        return result

    def get_prunable_backups(self, backups: List[Dict[str, Any]]) -> List[str]:
        """Get list of prunable backup IDs.

        Args:
            backups: List of backup records

        Returns:
            List of backup_ids that should be pruned
        """
        classification = self.classify_backups(backups)
        return classification['prunable']

    def get_retention_status(self, backups: List[Dict[str, Any]]) -> Dict[str, str]:
        """Get retention status for each backup.

        Args:
            backups: List of backup records

        Returns:
            Dictionary mapping backup_id to status
            ('daily', 'weekly', 'monthly', or 'prunable')
        """
        classification = self.classify_backups(backups)

        status = {}
        for bucket, backup_ids in classification.items():
            for backup_id in backup_ids:
                status[backup_id] = bucket

        return status

    def should_prune(self, backup_id: str, backups: List[Dict[str, Any]]) -> bool:
        """Check if a backup should be pruned.

        Args:
            backup_id: Backup identifier to check
            backups: List of all backup records

        Returns:
            True if backup should be pruned
        """
        prunable = self.get_prunable_backups(backups)
        return backup_id in prunable

    def get_bucket_summary(self, backups: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get summary of retention buckets.

        Args:
            backups: List of backup records

        Returns:
            Dictionary with:
            - total: Total number of backups
            - daily: Count of daily backups
            - weekly: Count of weekly backups
            - monthly: Count of monthly backups
            - prunable: Count of prunable backups
            - buckets: Detailed bucket contents (backup_ids per bucket)
        """
        classification = self.classify_backups(backups)

        return {
            'total': len(backups),
            'daily': len(classification['daily']),
            'weekly': len(classification['weekly']),
            'monthly': len(classification['monthly']),
            'prunable': len(classification['prunable']),
            'buckets': classification
        }


def apply_retention_policy(
    backups: List[Dict[str, Any]],
    policy: Optional[RetentionPolicy] = None
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Apply retention policy to backups.

    Args:
        backups: List of backup records
        policy: RetentionPolicy to apply (uses default if None)

    Returns:
        Tuple of (kept_backups, prunable_backups)
    """
    if policy is None:
        policy = RetentionPolicy()

    classification = policy.classify_backups(backups)

    # Backups to keep (daily + weekly + monthly)
    kept_ids = set(
        classification['daily'] +
        classification['weekly'] +
        classification['monthly']
    )

    kept_backups = [b for b in backups if b['backup_id'] in kept_ids]
    prunable_backups = [b for b in backups if b['backup_id'] in classification['prunable']]

    return kept_backups, prunable_backups


def format_retention_report(
    backups: List[Dict[str, Any]],
    policy: Optional[RetentionPolicy] = None
) -> str:
    """Format retention report as human-readable text.

    Args:
        backups: List of backup records
        policy: RetentionPolicy to use (uses default if None)

    Returns:
        Formatted text report
    """
    if policy is None:
        policy = RetentionPolicy()

    summary = policy.get_bucket_summary(backups)

    lines = [
        "=" * 60,
        "Backup Retention Summary",
        "=" * 60,
        "",
        f"Total backups: {summary['total']}",
        "",
        "Retention Buckets:",
        f"  Daily bucket:    {summary['daily']:3d} backups (keep {policy.daily_count} most recent)",
        f"  Weekly bucket:   {summary['weekly']:3d} backups (keep {policy.weekly_count} weeks)",
        f"  Monthly bucket:  {summary['monthly']:3d} backups (keep {policy.monthly_count} months)",
        f"  Prunable:        {summary['prunable']:3d} backups (can be deleted)",
        "",
    ]

    # Add bucket details
    if summary['buckets']['daily']:
        lines.append("Daily Backups:")
        for backup_id in summary['buckets']['daily'][:5]:  # Show first 5
            lines.append(f"  - {backup_id}")
        if len(summary['buckets']['daily']) > 5:
            lines.append(f"  ... and {len(summary['buckets']['daily']) - 5} more")
        lines.append("")

    if summary['buckets']['weekly']:
        lines.append("Weekly Backups:")
        for backup_id in summary['buckets']['weekly'][:3]:  # Show first 3
            lines.append(f"  - {backup_id}")
        if len(summary['buckets']['weekly']) > 3:
            lines.append(f"  ... and {len(summary['buckets']['weekly']) - 3} more")
        lines.append("")

    if summary['buckets']['monthly']:
        lines.append("Monthly Backups:")
        for backup_id in summary['buckets']['monthly'][:3]:  # Show first 3
            lines.append(f"  - {backup_id}")
        if len(summary['buckets']['monthly']) > 3:
            lines.append(f"  ... and {len(summary['buckets']['monthly']) - 3} more")
        lines.append("")

    if summary['buckets']['prunable']:
        lines.append(f"Prunable Backups: {len(summary['buckets']['prunable'])} total")
        lines.append("")

    lines.append("=" * 60)

    return "\n".join(lines)
