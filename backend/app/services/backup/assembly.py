"""Archive assembly service for creating SQLite backup containers.

This module handles:
1. Creating SQLite container with proper schema (manifest, files, chunks)
2. Writing manifest JSON with backup metadata
3. Chunking captured files into 1 MB pieces
4. Storing chunks in database

The resulting SQLite database is then encrypted by the crypto service.
"""

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from .archive_format import (
    ARCHIVE_SCHEMA_SQL,
    ARCHIVE_ID,
    CHUNK_SIZE,
    FORMAT_VERSION,
    FORMAT_IDENTIFIER,
    ArchiveManifest,
    FileMetadata,
    GroupPresence
)
from .snapshot import CapturedFile


logger = logging.getLogger(__name__)


class AssemblyError(Exception):
    """Base exception for archive assembly operations."""
    pass


class AssemblyService:
    """Service for assembling backup archives from captured files."""

    def __init__(self, dashboard_id: str, application_version: str):
        """Initialize assembly service.

        Args:
            dashboard_id: UUID identifying this dashboard instance
            application_version: Version string of the application
        """
        self.dashboard_id = dashboard_id
        self.application_version = application_version

    def create_container(
        self,
        container_path: Path,
        captured_files: List[CapturedFile],
        outreach_schema_version: int = 1
    ) -> None:
        """Create SQLite container with manifest and file chunks.

        Args:
            container_path: Path where SQLite container should be created
            captured_files: List of files to include in archive
            outreach_schema_version: Outreach database schema version

        Raises:
            AssemblyError: If container creation fails
        """
        try:
            logger.info(f"Creating archive container: {container_path}")

            # Remove existing container if present
            if container_path.exists():
                container_path.unlink()
                logger.info(f"Removed existing container: {container_path}")

            # Create SQLite database
            conn = sqlite3.connect(str(container_path))
            conn.execute(f"PRAGMA application_id = {ARCHIVE_ID}")

            try:
                # Create schema
                conn.executescript(ARCHIVE_SCHEMA_SQL)
                logger.info("Created archive schema")

                # Build manifest
                manifest = self._build_manifest(
                    captured_files,
                    outreach_schema_version
                )

                # Write manifest
                self._write_manifest(conn, manifest)
                logger.info("Wrote manifest to container")

                # Write files metadata
                self._write_files_metadata(conn, captured_files)
                logger.info(f"Wrote {len(captured_files)} file entries")

                # Chunk and store files
                self._chunk_and_store_files(conn, captured_files)
                logger.info("Chunked and stored all files")

                conn.commit()

                logger.info(
                    f"Container created successfully: {container_path.stat().st_size} bytes"
                )

            finally:
                conn.close()

        except Exception as e:
            raise AssemblyError(f"Failed to create container: {e}")

    def _build_manifest(
        self,
        captured_files: List[CapturedFile],
        outreach_schema_version: int
    ) -> ArchiveManifest:
        """Build manifest from captured files.

        Args:
            captured_files: List of captured files
            outreach_schema_version: Outreach schema version

        Returns:
            ArchiveManifest instance
        """
        # Generate backup ID
        backup_id = str(uuid.uuid4())

        # Determine which groups are present
        groups_present = set(f.group for f in captured_files)
        group_presence = GroupPresence(
            mis="mis" in groups_present,
            lmis="lmis" in groups_present,
            accounts="accounts" in groups_present,
            documents="documents" in groups_present,
            supervision="supervision" in groups_present,
            registry="registry" in groups_present,
            outreach="outreach" in groups_present
        )

        # Build file metadata list
        files = [
            FileMetadata(
                name=f.relative_name,
                size=f.size,
                sha256=f.sha256
            )
            for f in captured_files
        ]

        # Create manifest
        manifest = ArchiveManifest(
            format=FORMAT_IDENTIFIER,
            version=FORMAT_VERSION,
            backup_id=backup_id,
            dashboard_id=self.dashboard_id,
            application_version=self.application_version,
            created_at=datetime.now(timezone.utc).isoformat(),
            outreach_schema=outreach_schema_version,
            groups=group_presence,
            files=files
        )

        logger.info(f"Built manifest for backup {backup_id}")
        logger.info(f"Groups present: {', '.join(groups_present)}")
        logger.info(f"Files: {len(files)}")

        return manifest

    def _write_manifest(self, conn: sqlite3.Connection, manifest: ArchiveManifest) -> None:
        """Write manifest to container.

        Args:
            conn: SQLite connection
            manifest: Manifest to write

        Raises:
            AssemblyError: If write fails
        """
        try:
            manifest_json = json.dumps(manifest.to_dict(), indent=2)

            conn.execute(
                "INSERT INTO manifest (id, json) VALUES (1, ?)",
                (manifest_json,)
            )

        except Exception as e:
            raise AssemblyError(f"Failed to write manifest: {e}")

    def _write_files_metadata(
        self,
        conn: sqlite3.Connection,
        captured_files: List[CapturedFile]
    ) -> None:
        """Write file metadata entries to container.

        Args:
            conn: SQLite connection
            captured_files: List of captured files

        Raises:
            AssemblyError: If write fails
        """
        try:
            for captured in captured_files:
                conn.execute(
                    "INSERT INTO files (name, size, sha256) VALUES (?, ?, ?)",
                    (captured.relative_name, captured.size, captured.sha256)
                )

        except Exception as e:
            raise AssemblyError(f"Failed to write file metadata: {e}")

    def _chunk_and_store_files(
        self,
        conn: sqlite3.Connection,
        captured_files: List[CapturedFile]
    ) -> None:
        """Chunk files and store in container.

        Each file is split into CHUNK_SIZE (1 MB) chunks and stored
        with sequence numbers.

        Args:
            conn: SQLite connection
            captured_files: List of captured files

        Raises:
            AssemblyError: If chunking/storage fails
        """
        for captured in captured_files:
            try:
                logger.info(f"Chunking file: {captured.relative_name}")

                # Read from source path
                file_path = captured.source_path

                sequence = 0
                with open(file_path, 'rb') as f:
                    while True:
                        chunk = f.read(CHUNK_SIZE)
                        if not chunk:
                            break

                        conn.execute(
                            "INSERT INTO chunks (name, sequence, bytes) VALUES (?, ?, ?)",
                            (captured.relative_name, sequence, chunk)
                        )

                        sequence += 1

                logger.info(
                    f"Stored {sequence} chunks for {captured.relative_name}"
                )

            except Exception as e:
                raise AssemblyError(
                    f"Failed to chunk file {captured.relative_name}: {e}"
                )

    def read_manifest_from_container(self, container_path: Path) -> ArchiveManifest:
        """Read manifest from existing container.

        Args:
            container_path: Path to SQLite container

        Returns:
            ArchiveManifest instance

        Raises:
            AssemblyError: If read fails
        """
        try:
            conn = sqlite3.connect(str(container_path))
            try:
                cursor = conn.execute("SELECT json FROM manifest WHERE id = 1")
                row = cursor.fetchone()

                if not row:
                    raise AssemblyError("Manifest not found in container")

                manifest_json = row[0]
                manifest_dict = json.loads(manifest_json)

                return ArchiveManifest.from_dict(manifest_dict)

            finally:
                conn.close()

        except Exception as e:
            raise AssemblyError(f"Failed to read manifest: {e}")

    def reconstruct_file_from_chunks(
        self,
        container_path: Path,
        file_name: str,
        output_path: Path
    ) -> None:
        """Reconstruct a file from its chunks in the container.

        Args:
            container_path: Path to SQLite container
            file_name: Name of file to reconstruct
            output_path: Where to write reconstructed file

        Raises:
            AssemblyError: If reconstruction fails
        """
        try:
            logger.info(f"Reconstructing {file_name} from container")

            conn = sqlite3.connect(str(container_path))
            try:
                # Ensure output directory exists
                output_path.parent.mkdir(parents=True, exist_ok=True)

                with open(output_path, 'wb') as f:
                    # Read chunks in sequence order
                    cursor = conn.execute(
                        "SELECT bytes FROM chunks WHERE name = ? ORDER BY sequence",
                        (file_name,)
                    )

                    chunk_count = 0
                    for row in cursor:
                        f.write(row[0])
                        chunk_count += 1

                    if chunk_count == 0:
                        raise AssemblyError(
                            f"No chunks found for file: {file_name}"
                        )

                    logger.info(
                        f"Reconstructed {file_name} from {chunk_count} chunks"
                    )

            finally:
                conn.close()

        except Exception as e:
            raise AssemblyError(f"Failed to reconstruct file {file_name}: {e}")
