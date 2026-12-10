"""Integration tests for backup retention policy.

Tests retention logic integration with catalog, pruning after backups,
and complete retention workflow scenarios.

Phase E1: WP-09A Integration Testing
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, Mock

from app.services.backup.catalog import BackupCatalogService
from app.services.backup.retention import (
    RetentionPolicy,
    apply_retention_policy,
    format_retention_report
)


class TestRetentionPolicyIntegration:
    """Integration tests for retention policy with catalog."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="retention_integration_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def catalog(self, temp_dir):
        """Create catalog service."""
        catalog_path = temp_dir / "backup-catalog.db"
        return BackupCatalogService(catalog_path=catalog_path)

    def create_backup_record(self, backup_id: str, days_ago: int, temp_dir: Path):
        """Create a backup record for testing."""
        created_at = datetime.now(timezone.utc) - timedelta(days=days_ago)
        archive_path = temp_dir / f"{backup_id}.archive"

        # Create dummy archive file
        archive_path.write_bytes(b"dummy archive data")

        return {
            'backup_id': backup_id,
            'archive_path': str(archive_path),
            'created_at': created_at.isoformat(),
            'plaintext_size': 1024 * 1024,
            'archive_size': 2048,
            'plaintext_sha256': 'abc123def456',
            'manifest': {'version': '2.0.0'}
        }

    def test_retention_with_catalog_integration(self, catalog, temp_dir):
        """Test retention policy integrated with catalog."""
        # Create 20 backups over 30 days
        for i in range(20):
            record = self.create_backup_record(f"backup-{i:03d}", i, temp_dir)
            catalog.add_backup(**record)

        # Get all backups
        all_backups = catalog.list_backups()
        assert len(all_backups) == 20

        # Apply retention policy (14 daily + 8 weekly + 6 monthly)
        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # Should keep some, delete some
        assert len(to_keep) > 0
        assert len(to_delete) > 0
        assert len(to_keep) + len(to_delete) == 20

    def test_retention_buckets_correctly(self, catalog, temp_dir):
        """Test that retention buckets backups correctly."""
        # Create backups:
        # - 10 daily (last 10 days)
        # - 4 weekly (10, 17, 24, 31 days ago)
        # - 2 monthly (60, 90 days ago)

        backup_ages = [
            # Daily
            0, 1, 2, 3, 4, 5, 6, 7, 8, 9,
            # Weekly
            10, 17, 24, 31,
            # Monthly
            60, 90
        ]

        for i, days_ago in enumerate(backup_ages):
            record = self.create_backup_record(f"backup-{i:03d}", days_ago, temp_dir)
            catalog.add_backup(**record)

        all_backups = catalog.list_backups()

        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # All recent backups should be kept (within limits)
        assert len(to_keep) >= 10  # At least all daily

    def test_prune_after_successful_backup(self, catalog, temp_dir):
        """Test pruning after a successful backup."""
        # Create many old backups
        for i in range(30):
            record = self.create_backup_record(f"backup-old-{i:03d}", 30 + i, temp_dir)
            catalog.add_backup(**record)

        # Simulate new successful backup
        new_record = self.create_backup_record("backup-new-000", 0, temp_dir)
        catalog.add_backup(**new_record)

        # Apply retention
        all_backups = catalog.list_backups()
        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # Should delete excess old backups
        assert len(to_delete) > 0

        # New backup should be in keep list
        new_backup_ids = [b['backup_id'] for b in to_keep]
        assert "backup-new-000" in new_backup_ids

    def test_retention_respects_policy_limits(self, catalog, temp_dir):
        """Test that retention respects policy limits."""
        # Create 100 daily backups
        for i in range(100):
            record = self.create_backup_record(f"backup-{i:03d}", i, temp_dir)
            catalog.add_backup(**record)

        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        all_backups = catalog.list_backups()
        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # Should keep at most 14 daily + 8 weekly + 6 monthly = 28
        # (may be less if backups don't span enough time)
        assert len(to_keep) <= 28

    def test_retention_report_generation(self, catalog, temp_dir):
        """Test retention report generation."""
        # Create backups
        for i in range(20):
            record = self.create_backup_record(f"backup-{i:03d}", i, temp_dir)
            catalog.add_backup(**record)

        all_backups = catalog.list_backups()
        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # Generate report
        report = format_retention_report(to_keep, to_delete, policy)

        # Report should contain summary
        assert 'total' in report.lower() or 'keep' in report.lower()
        assert len(report) > 0

    def test_physical_file_deletion(self, catalog, temp_dir):
        """Test that retention can identify files for deletion."""
        # Create backups with real files
        backups = []
        for i in range(10):
            record = self.create_backup_record(f"backup-{i:03d}", 20 + i, temp_dir)
            catalog.add_backup(**record)
            backups.append(record)

        # Verify files exist
        for record in backups:
            assert Path(record['archive_path']).exists()

        # Apply retention
        all_backups = catalog.list_backups()
        policy = RetentionPolicy(
            daily_count=5,
            weekly_count=2,
            monthly_count=1
        )

        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # Should have some to delete
        if to_delete:
            # Files marked for deletion should exist
            for backup in to_delete:
                archive_path = Path(backup['archive_path'])
                assert archive_path.exists()

                # Simulate deletion
                archive_path.unlink()
                assert not archive_path.exists()


class TestRetentionEdgeCases:
    """Test edge cases in retention policy."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="retention_edge_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def catalog(self, temp_dir):
        """Create catalog service."""
        catalog_path = temp_dir / "backup-catalog.db"
        return BackupCatalogService(catalog_path=catalog_path)

    def test_empty_catalog(self, catalog):
        """Test retention with empty catalog."""
        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        all_backups = catalog.list_backups()
        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        assert len(to_keep) == 0
        assert len(to_delete) == 0

    def test_single_backup(self, catalog, temp_dir):
        """Test retention with single backup."""
        record = {
            'backup_id': 'backup-001',
            'archive_path': str(temp_dir / "backup-001.archive"),
            'created_at': datetime.now(timezone.utc).isoformat(),
            'plaintext_size': 1024,
            'archive_size': 2048,
            'plaintext_sha256': 'abc123',
            'manifest': {}
        }
        catalog.add_backup(**record)

        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        all_backups = catalog.list_backups()
        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # Single backup should always be kept
        assert len(to_keep) == 1
        assert len(to_delete) == 0

    def test_all_backups_same_day(self, catalog, temp_dir):
        """Test retention when all backups are from same day."""
        now = datetime.now(timezone.utc)

        for i in range(5):
            record = {
                'backup_id': f'backup-{i:03d}',
                'archive_path': str(temp_dir / f"backup-{i:03d}.archive"),
                'created_at': now.isoformat(),
                'plaintext_size': 1024,
                'archive_size': 2048,
                'plaintext_sha256': f'hash{i}',
                'manifest': {}
            }
            catalog.add_backup(**record)

        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        all_backups = catalog.list_backups()
        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # Should keep most recent from same day
        assert len(to_keep) >= 1

    def test_very_old_backups(self, catalog, temp_dir):
        """Test retention with very old backups."""
        # Create backups from 2 years ago
        for i in range(10):
            created_at = datetime.now(timezone.utc) - timedelta(days=365 * 2 + i * 30)
            record = {
                'backup_id': f'backup-old-{i:03d}',
                'archive_path': str(temp_dir / f"backup-old-{i:03d}.archive"),
                'created_at': created_at.isoformat(),
                'plaintext_size': 1024,
                'archive_size': 2048,
                'plaintext_sha256': f'hash{i}',
                'manifest': {}
            }
            catalog.add_backup(**record)

        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        all_backups = catalog.list_backups()
        to_keep, to_delete = apply_retention_policy(all_backups, policy)

        # Very old backups should mostly be deleted
        assert len(to_delete) > 0


class TestRetentionPerformance:
    """Test retention policy performance."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory."""
        temp_dir = tempfile.mkdtemp(prefix="retention_perf_")
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def catalog(self, temp_dir):
        """Create catalog service."""
        catalog_path = temp_dir / "backup-catalog.db"
        return BackupCatalogService(catalog_path=catalog_path)

    def test_large_catalog_performance(self, catalog, temp_dir):
        """Test retention with large catalog (500+ backups)."""
        import time

        # Create 500 backups
        for i in range(500):
            days_ago = i
            created_at = datetime.now(timezone.utc) - timedelta(days=days_ago)
            record = {
                'backup_id': f'backup-{i:04d}',
                'archive_path': str(temp_dir / f"backup-{i:04d}.archive"),
                'created_at': created_at.isoformat(),
                'plaintext_size': 1024,
                'archive_size': 2048,
                'plaintext_sha256': f'hash{i}',
                'manifest': {}
            }
            catalog.add_backup(**record)

        # Measure retention calculation time
        policy = RetentionPolicy(
            daily_count=14,
            weekly_count=8,
            monthly_count=6
        )

        all_backups = catalog.list_backups()

        start = time.time()
        to_keep, to_delete = apply_retention_policy(all_backups, policy)
        elapsed = time.time() - start

        # Should complete quickly even with 500 backups
        assert elapsed < 1.0, f"Retention calculation took {elapsed:.3f}s (target: <1.0s)"

        print(f"\nRetention calculation for 500 backups: {elapsed:.3f}s")
        print(f"Keep: {len(to_keep)}, Delete: {len(to_delete)}")
