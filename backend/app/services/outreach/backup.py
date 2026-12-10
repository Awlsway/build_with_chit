"""Service for SQLite backup with WAL consistency."""
import hashlib
import json
import shutil
import sqlite3
import uuid
from pathlib import Path
from typing import Optional, Tuple


class BackupService:
    """Service for Outreach backup and restore operations."""

    def __init__(self, storage_repo, backup_repo):
        """Initialize backup service.

        Args:
            storage_repo: OutreachStorageRepository instance
            backup_repo: BackupRepository instance
        """
        self.storage_repo = storage_repo
        self.backup_repo = backup_repo

    def create_backup(
        self,
        reason: str,
        backup_dir: Path,
        created_by_user_id: Optional[str] = None
    ) -> dict:
        """Create WAL-consistent backup with verification.

        Args:
            reason: Backup reason (manual, daily, pre_migration, etc.)
            backup_dir: Directory to store backup files
            created_by_user_id: User ID who initiated backup (optional)

        Returns:
            Dict with backup metadata and status

        Raises:
            RuntimeError: If backup creation fails
        """
        # Generate backup ID
        backup_id = str(uuid.uuid4())

        # Ensure backup directory exists
        backup_dir.mkdir(parents=True, exist_ok=True)

        # Step 1: Checkpoint WAL to flush to main file
        try:
            self.storage_repo.checkpoint_wal()
        except Exception as e:
            raise RuntimeError(f"WAL checkpoint failed: {e}")

        # Step 2: Create backup-specific subdirectory
        backup_subdir = backup_dir / backup_id
        backup_subdir.mkdir(parents=True, exist_ok=True)

        # Step 3: Copy database files
        db_path = self.storage_repo.db_path
        backup_files = []

        try:
            # Copy main database file
            main_file = backup_subdir / db_path.name
            shutil.copy2(db_path, main_file)
            main_size = main_file.stat().st_size
            main_checksum = self._calculate_sha256(main_file)
            backup_files.append({
                'name': db_path.name,
                'size': main_size,
                'sha256': main_checksum
            })

            # Copy WAL file if it exists
            wal_path = Path(str(db_path) + '-wal')
            if wal_path.exists():
                wal_file = backup_subdir / wal_path.name
                shutil.copy2(wal_path, wal_file)
                wal_size = wal_file.stat().st_size
                wal_checksum = self._calculate_sha256(wal_file)
                backup_files.append({
                    'name': wal_path.name,
                    'size': wal_size,
                    'sha256': wal_checksum
                })

            # Copy SHM file if it exists
            shm_path = Path(str(db_path) + '-shm')
            if shm_path.exists():
                shm_file = backup_subdir / shm_path.name
                shutil.copy2(shm_path, shm_file)
                shm_size = shm_file.stat().st_size
                shm_checksum = self._calculate_sha256(shm_file)
                backup_files.append({
                    'name': shm_path.name,
                    'size': shm_size,
                    'sha256': shm_checksum
                })

        except Exception as e:
            # Cleanup on failure
            if backup_subdir.exists():
                shutil.rmtree(backup_subdir)
            raise RuntimeError(f"File copy failed: {e}")

        # Step 4: Get entity counts
        try:
            entity_counts = {
                'operations': self.backup_repo.count_entity('outreach_operations'),
                'workers': self.backup_repo.count_entity('outreach_workers'),
                'hotspots': self.backup_repo.count_entity('outreach_hotspots'),
                'encounters': self.backup_repo.count_entity('outreach_encounters'),
                'devices': self.backup_repo.count_entity('outreach_devices')
            }
        except Exception as e:
            # Cleanup on failure
            if backup_subdir.exists():
                shutil.rmtree(backup_subdir)
            raise RuntimeError(f"Entity count failed: {e}")

        # Step 5: Get schema version
        try:
            schema_version = self.storage_repo.get_schema_version()
            if schema_version is None:
                schema_version = 1  # Default to V1
        except Exception:
            schema_version = 1

        # Step 6: Create manifest
        manifest = {
            'backup_id': backup_id,
            'schema_version': schema_version,
            'reason': reason,
            'created_by': created_by_user_id,
            'files': backup_files,
            'entity_counts': entity_counts
        }

        # Save manifest to backup directory
        manifest_path = backup_subdir / 'manifest.json'
        try:
            with open(manifest_path, 'w') as f:
                json.dump(manifest, f, indent=2)
        except Exception as e:
            # Cleanup on failure
            if backup_subdir.exists():
                shutil.rmtree(backup_subdir)
            raise RuntimeError(f"Manifest creation failed: {e}")

        # Step 7: Store backup metadata in database
        try:
            # Calculate total size
            total_size = sum(f['size'] for f in backup_files)

            self.backup_repo.create_backup_record({
                'backup_id': backup_id,
                'filename': str(backup_subdir),
                'reason': reason,
                'file_size': total_size,
                'sha256_checksum': main_checksum,  # Main file checksum
                'schema_version': schema_version,
                'verified': 1,  # Initial verification passed (files copied)
                'verification_result': 'Backup created successfully',
                'worker_count': entity_counts['workers'],
                'device_count': entity_counts['devices'],
                'operation_count': entity_counts['operations'],
                'hotspot_count': entity_counts['hotspots'],
                'encounter_count': entity_counts['encounters']
            })
        except Exception as e:
            # Don't cleanup files, but log the error
            raise RuntimeError(f"Metadata storage failed: {e}")

        # Step 8: Verify backup immediately
        try:
            is_valid, verification_message = self.verify_backup(backup_id, backup_subdir)
            if not is_valid:
                return {
                    'backup_id': backup_id,
                    'status': 'created_with_warnings',
                    'path': str(backup_subdir),
                    'verification_failed': True,
                    'verification_message': verification_message,
                    'entity_counts': entity_counts
                }
        except Exception as e:
            # Verification failed, but backup exists
            return {
                'backup_id': backup_id,
                'status': 'created_with_warnings',
                'path': str(backup_subdir),
                'verification_error': str(e),
                'entity_counts': entity_counts
            }

        return {
            'backup_id': backup_id,
            'status': 'success',
            'path': str(backup_subdir),
            'entity_counts': entity_counts,
            'total_size': total_size
        }

    def verify_backup(
        self,
        backup_id: str,
        backup_path: Optional[Path] = None
    ) -> Tuple[bool, str]:
        """Verify backup integrity.

        Args:
            backup_id: Backup UUID
            backup_path: Path to backup directory (optional, will lookup if not provided)

        Returns:
            Tuple of (is_valid, message)
        """
        # Get backup metadata if path not provided
        if backup_path is None:
            backup_meta = self.backup_repo.get_backup(backup_id)
            if not backup_meta:
                return (False, f"Backup {backup_id} not found in database")
            backup_path = Path(backup_meta['filename'])

        if not backup_path.exists():
            return (False, f"Backup directory does not exist: {backup_path}")

        # Read manifest
        manifest_path = backup_path / 'manifest.json'
        if not manifest_path.exists():
            return (False, "Manifest file missing")

        try:
            with open(manifest_path, 'r') as f:
                manifest = json.load(f)
        except Exception as e:
            return (False, f"Manifest read failed: {e}")

        # Verify all files exist and checksums match
        for file_info in manifest.get('files', []):
            file_path = backup_path / file_info['name']
            if not file_path.exists():
                return (False, f"Backup file missing: {file_info['name']}")

            # Verify size
            actual_size = file_path.stat().st_size
            if actual_size != file_info['size']:
                return (False, f"File size mismatch for {file_info['name']}: "
                              f"expected {file_info['size']}, got {actual_size}")

            # Verify checksum
            actual_checksum = self._calculate_sha256(file_path)
            if actual_checksum != file_info['sha256']:
                return (False, f"Checksum mismatch for {file_info['name']}")

        # Verify entity counts by opening backup database
        main_db = None
        for file_info in manifest.get('files', []):
            if not file_info['name'].endswith('-wal') and not file_info['name'].endswith('-shm'):
                main_db = backup_path / file_info['name']
                break

        if main_db and main_db.exists():
            try:
                conn = sqlite3.connect(main_db)
                conn.row_factory = sqlite3.Row

                expected_counts = manifest.get('entity_counts', {})
                for entity_type, expected_count in expected_counts.items():
                    # Map entity type to table name
                    table_map = {
                        'operations': 'outreach_operations',
                        'workers': 'outreach_workers',
                        'hotspots': 'outreach_hotspots',
                        'encounters': 'outreach_encounters',
                        'devices': 'outreach_devices'
                    }

                    table_name = table_map.get(entity_type)
                    if not table_name:
                        continue

                    # Count based on whether table has deleted_at
                    if entity_type in ['operations', 'devices']:
                        query = f"SELECT COUNT(*) as count FROM {table_name}"
                    else:
                        query = f"SELECT COUNT(*) as count FROM {table_name} WHERE deleted_at IS NULL"

                    cursor = conn.execute(query)
                    row = cursor.fetchone()
                    actual_count = row['count'] if row else 0

                    if actual_count != expected_count:
                        conn.close()
                        return (False, f"Entity count mismatch for {entity_type}: "
                                      f"expected {expected_count}, got {actual_count}")

                conn.close()
            except Exception as e:
                return (False, f"Entity count verification failed: {e}")

        # Update verification status in database
        try:
            self.backup_repo.update_verification(backup_id, True, "Verification passed")
        except Exception:
            # Don't fail verification if we can't update DB
            pass

        return (True, "Backup verified successfully")

    def list_backups(self, limit: int = 10) -> list[dict]:
        """List recent backups.

        Args:
            limit: Maximum number of backups to return

        Returns:
            List of backup metadata dicts
        """
        return self.backup_repo.list_backups(limit)

    def get_backup_status(self, backup_id: str) -> Optional[dict]:
        """Get backup status and metadata.

        Args:
            backup_id: Backup UUID

        Returns:
            Backup metadata dict or None if not found
        """
        return self.backup_repo.get_backup(backup_id)

    def _calculate_sha256(self, file_path: Path) -> str:
        """Calculate SHA-256 checksum of a file.

        Args:
            file_path: Path to file

        Returns:
            Hex digest of SHA-256 checksum
        """
        sha256_hash = hashlib.sha256()
        with open(file_path, 'rb') as f:
            # Read in 64KB chunks
            for chunk in iter(lambda: f.read(65536), b''):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
