"""Backup capture orchestrator - coordinates multi-store snapshot operations.

This module orchestrates the complete backup capture process:
1. Validate password is configured
2. Activate write barrier to block mutations
3. Snapshot all configured data sources
4. Assemble files into SQLite container
5. Encrypt container with AES-256-GCM
6. Verify archive integrity
7. Publish to backup directory
8. Cleanup temporary workspace

The orchestrator ensures the barrier is always released, even on failure.
"""

import logging
import shutil
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from .archive_format import DataGroup, GroupPresence
from .assembly import AssemblyService
from .crypto import calculate_file_sha256, encrypt_archive
from .password_setup import PasswordSetupService
from .snapshot import SnapshotService, CapturedFile, SourceNotFoundError
from .verification import VerificationService
from app.middleware.backup_barrier import BackupWriteBarrier, get_write_barrier


logger = logging.getLogger(__name__)


class CaptureError(Exception):
    """Base exception for capture operations."""
    pass


class BarrierNotReleasedError(CaptureError):
    """Raised when write barrier fails to release properly."""
    pass


@dataclass
class DataSourceConfig:
    """Configuration for a data source to capture.

    Attributes:
        group: Which data group this belongs to
        enabled: Whether to capture this source
        required: Whether failure should abort backup
        source_paths: List of paths to capture (files or directories)
        capture_type: Type of capture ('sqlite', 'file', 'directory')
    """
    group: DataGroup
    enabled: bool
    required: bool
    source_paths: List[Path]
    capture_type: str  # 'sqlite', 'file', 'directory'


@dataclass
class CaptureResult:
    """Result of a backup capture operation.

    Attributes:
        success: Whether capture completed successfully
        backup_id: UUID of this backup (None if failed)
        archive_path: Path to encrypted archive (None if failed)
        archive_size: Size of archive in bytes
        archive_sha256: SHA-256 checksum of archive (None if failed)
        file_count: Number of files captured
        total_size: Total size of captured files before compression (bytes)
        captured_groups: Which data groups were captured
        errors: List of error messages
        duration_seconds: How long capture took
    """
    success: bool
    backup_id: Optional[str] = None
    archive_path: Optional[Path] = None
    archive_size: int = 0
    archive_sha256: Optional[str] = None
    file_count: int = 0
    total_size: int = 0
    captured_groups: Optional[GroupPresence] = None
    errors: List[str] = None
    duration_seconds: float = 0.0

    def __post_init__(self):
        if self.errors is None:
            self.errors = []
        if self.captured_groups is None:
            self.captured_groups = GroupPresence()


class CaptureOrchestrator:
    """Orchestrates complete backup capture process."""

    def __init__(
        self,
        dashboard_id: str,
        application_version: str,
        backup_dir: Path,
        credential_path: Optional[Path] = None,
        barrier: Optional[BackupWriteBarrier] = None
    ):
        """Initialize capture orchestrator.

        Args:
            dashboard_id: UUID identifying this dashboard instance
            application_version: Version string of application
            backup_dir: Directory where backups are stored
            credential_path: Path to DPAPI credential file (optional)
            barrier: Write barrier instance (uses global if None)
        """
        self.dashboard_id = dashboard_id
        self.application_version = application_version
        self.backup_dir = Path(backup_dir)
        self.barrier = barrier or get_write_barrier()

        # Ensure backup directory exists
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        # Initialize services
        self.password_service = PasswordSetupService(credential_path)

        logger.info(f"Initialized CaptureOrchestrator for dashboard {dashboard_id}")

    def capture_backup(
        self,
        configs: List[DataSourceConfig],
        outreach_schema_version: int
    ) -> CaptureResult:
        """Capture complete backup from configured sources.

        Steps:
        1. Validate password configured
        2. Activate write barrier
        3. Snapshot all enabled sources
        4. Assemble into container
        5. Encrypt container
        6. Verify archive
        7. Publish to backup directory
        8. Cleanup workspace

        The write barrier is always released, even on failure.

        Args:
            configs: List of data source configurations
            outreach_schema_version: Outreach database schema version

        Returns:
            CaptureResult with success status and details
        """
        import time
        start_time = time.time()

        result = CaptureResult(success=False)  # Initialize with failure, set to True on success
        workspace = None
        barrier_active = False

        try:
            # Step 1: Validate password configured
            if not self.password_service.is_password_configured():
                error = "Backup password not configured. Run password setup first."
                logger.error(error)
                result.errors.append(error)
                result.success = False
                return result

            # Validate we have sources to backup
            if not configs:
                error = "No data sources configured for backup"
                logger.error(error)
                result.errors.append(error)
                result.success = False
                return result

            # Step 2: Activate write barrier
            logger.info("Activating write barrier")
            self.barrier._activate()
            barrier_active = True

            # Step 3: Create workspace and snapshot sources
            workspace = Path(tempfile.mkdtemp(prefix="lan_backup_"))
            logger.info(f"Created workspace: {workspace}")

            snapshot_service = SnapshotService(workspace / "captured")
            captured_files: List[CapturedFile] = []
            captured_groups_set = set()

            for config in configs:
                if not config.enabled:
                    logger.info(f"Skipping disabled group: {config.group}")
                    continue

                try:
                    files = self._capture_source(snapshot_service, config)
                    captured_files.extend(files)

                    if files:
                        captured_groups_set.add(config.group)
                        logger.info(
                            f"Captured {len(files)} files from {config.group}"
                        )

                except SourceNotFoundError as e:
                    if config.required:
                        error = f"Required source not found: {config.group} - {e}"
                        logger.error(error)
                        result.errors.append(error)
                        result.success = False
                        return result
                    else:
                        logger.warning(
                            f"Optional source not found: {config.group} - {e}"
                        )

                except Exception as e:
                    error = f"Failed to capture {config.group}: {e}"
                    logger.error(error)
                    result.errors.append(error)

                    if config.required:
                        result.success = False
                        return result

            # Build captured groups presence
            result.captured_groups = GroupPresence(
                mis="mis" in captured_groups_set,
                lmis="lmis" in captured_groups_set,
                accounts="accounts" in captured_groups_set,
                documents="documents" in captured_groups_set,
                supervision="supervision" in captured_groups_set,
                registry="registry" in captured_groups_set,
                outreach="outreach" in captured_groups_set
            )
            result.file_count = len(captured_files)

            logger.info(f"Captured {len(captured_files)} total files")

            # Step 4: Assemble into container
            logger.info("Assembling SQLite container")
            container_path = workspace / "container.db"
            assembly_service = AssemblyService(
                self.dashboard_id,
                self.application_version
            )
            assembly_service.create_container(
                container_path,
                captured_files,
                outreach_schema_version
            )

            # Step 5: Encrypt container
            logger.info("Encrypting archive")
            password = self.password_service.get_backup_password()

            with open(container_path, 'rb') as f:
                container_data = f.read()

            encrypted_data = encrypt_archive(container_data, password)

            # Step 6: Write encrypted archive to temp location
            backup_id = str(uuid.uuid4())
            temp_archive = workspace / f"{backup_id}.lanbackup"

            with open(temp_archive, 'wb') as f:
                f.write(encrypted_data)

            archive_size = temp_archive.stat().st_size
            archive_sha256 = calculate_file_sha256(str(temp_archive))

            logger.info(
                f"Created encrypted archive: {archive_size} bytes, "
                f"SHA-256: {archive_sha256[:16]}..."
            )

            # Step 7: Verify archive
            logger.info("Verifying archive integrity")
            verification_workspace = workspace / "verify"
            verification_service = VerificationService(verification_workspace)

            # Read manifest from container for verification
            manifest = assembly_service.read_manifest_from_container(container_path)

            verification_result = verification_service.verify_archive(
                temp_archive,
                password,
                manifest
            )

            if not verification_result.success:
                error = f"Archive verification failed: {verification_result.errors}"
                logger.error(error)
                result.errors.append(error)
                result.success = False
                return result

            logger.info("Archive verification passed")

            # Step 8: Publish to backup directory
            final_path = self.backup_dir / f"{backup_id}.lanbackup"
            shutil.move(str(temp_archive), str(final_path))

            logger.info(f"Published backup to: {final_path}")

            # Build success result
            result.success = True
            result.backup_id = backup_id
            result.archive_path = final_path
            result.archive_size = archive_size
            result.archive_sha256 = archive_sha256

            return result

        except Exception as e:
            error = f"Capture failed: {e}"
            logger.error(error, exc_info=True)
            result.errors.append(error)
            result.success = False
            return result

        finally:
            # Always cleanup and release barrier
            duration = time.time() - start_time
            result.duration_seconds = duration

            if workspace and workspace.exists():
                try:
                    logger.info("Cleaning up workspace")
                    shutil.rmtree(workspace)
                except Exception as e:
                    logger.error(f"Failed to cleanup workspace: {e}")

            if barrier_active:
                logger.info("Releasing write barrier")
                self.barrier._deactivate()

            if result.success:
                logger.info(
                    f"Backup completed successfully in {duration:.2f}s: "
                    f"{result.backup_id}"
                )
            else:
                logger.error(
                    f"Backup failed after {duration:.2f}s: {result.errors}"
                )

    def _capture_source(
        self,
        snapshot_service: SnapshotService,
        config: DataSourceConfig
    ) -> List[CapturedFile]:
        """Capture files from a single data source.

        Args:
            snapshot_service: Service for capturing files
            config: Source configuration

        Returns:
            List of captured files

        Raises:
            SourceNotFoundError: If source doesn't exist
            Exception: If capture fails
        """
        captured = []

        for source_path in config.source_paths:
            if config.capture_type == 'sqlite':
                # Capture SQLite database with WAL checkpoint
                relative_name = f"{config.group}/{source_path.name}"
                captured_file = snapshot_service.capture_sqlite_database(
                    source_path,
                    relative_name,
                    config.group,
                    checkpoint=True
                )
                captured.append(captured_file)

            elif config.capture_type == 'file':
                # Capture single file (Access MDB, CSV, etc.)
                relative_name = f"{config.group}/{source_path.name}"
                captured_file = snapshot_service.capture_file(
                    source_path,
                    relative_name,
                    config.group
                )
                captured.append(captured_file)

            elif config.capture_type == 'directory':
                # Capture directory recursively
                relative_base = f"{config.group}"
                files = snapshot_service.capture_directory(
                    source_path,
                    relative_base,
                    config.group
                )
                captured.extend(files)

            else:
                raise ValueError(f"Unknown capture type: {config.capture_type}")

        return captured
