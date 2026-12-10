"""Archive format constants and data structures for backup system.

This module defines the encrypted archive format that must maintain compatibility
with the existing D:\\LAN backup system. Archives use SQLite containers with
AES-256-GCM encryption and scrypt key derivation.

Format Specification:
- SQLite container with 3 tables: manifest, files, chunks
- Magic header: "KSCLAN01" (8 bytes)
- Encryption: AES-256-GCM authenticated encryption
- Key derivation: scrypt(N=32768, r=8, p=1)
- Chunk size: 1 MB per chunk
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum


# Archive format constants (must match existing system)
MAGIC = b"KSCLAN01"
HEADER_SIZE = 36  # 8 (magic) + 16 (salt) + 12 (IV)
TAG_SIZE = 16  # GCM authentication tag
CHUNK_SIZE = 1024 * 1024  # 1 MB chunks
ARCHIVE_ID = 0x4C414E42  # "LANB" in hex - SQLite application_id

# Encryption constants
SCRYPT_N = 32768  # CPU/memory cost (2^15)
SCRYPT_R = 8  # Block size
SCRYPT_P = 1  # Parallelization
SCRYPT_DKLEN = 32  # Derived key length (256 bits for AES-256)
GCM_IV_SIZE = 12  # 96 bits (GCM standard)
GCM_TAG_SIZE = 16  # 128 bits authentication tag

# Format version
FORMAT_VERSION = 1
FORMAT_IDENTIFIER = "ksc-lan-data"


class DataGroup(str, Enum):
    """Data groups that can be included in backup archives."""
    MIS = "mis"
    LMIS = "lmis"
    ACCOUNTS = "accounts"
    DOCUMENTS = "documents"
    SUPERVISION = "supervision"
    REGISTRY = "registry"
    OUTREACH = "outreach"


@dataclass
class FileMetadata:
    """Metadata for a file in the archive."""
    name: str  # Virtual path in archive (e.g., "accounts/users.db")
    size: int  # Original file size in bytes
    sha256: str  # SHA-256 checksum for integrity verification


@dataclass
class GroupPresence:
    """Flags indicating which data groups are included in the archive."""
    mis: bool = False
    lmis: bool = False
    accounts: bool = False
    documents: bool = False
    supervision: bool = False
    registry: bool = False
    outreach: bool = False

    def to_dict(self) -> Dict[str, Dict[str, bool]]:
        """Convert to manifest JSON structure."""
        return {
            "mis": {"present": self.mis},
            "lmis": {"present": self.lmis},
            "accounts": {"present": self.accounts},
            "reviews": {"present": False},  # Legacy field, always false
            "documents": {"present": self.documents},
            "supervision": {"present": self.supervision},
            "registry": {"present": self.registry},
            "outreach": {"present": self.outreach}
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Dict[str, bool]]) -> 'GroupPresence':
        """Parse from manifest JSON structure."""
        return cls(
            mis=data.get("mis", {}).get("present", False),
            lmis=data.get("lmis", {}).get("present", False),
            accounts=data.get("accounts", {}).get("present", False),
            documents=data.get("documents", {}).get("present", False),
            supervision=data.get("supervision", {}).get("present", False),
            registry=data.get("registry", {}).get("present", False),
            outreach=data.get("outreach", {}).get("present", False)
        )


@dataclass
class ArchiveManifest:
    """Complete manifest structure for backup archive.

    This structure must match the existing system's manifest format exactly
    for compatibility with old archives.
    """
    # Required fields
    format: str  # Always "ksc-lan-data"
    version: int  # Format version (1)
    backup_id: str  # UUID or timestamp-based identifier
    dashboard_id: str  # Dashboard instance UUID
    application_version: str  # Source application version
    created_at: str  # ISO 8601 timestamp with timezone
    outreach_schema: int  # Outreach database schema version

    # Data group flags
    groups: GroupPresence

    # File list
    files: List[FileMetadata]

    def to_dict(self) -> dict:
        """Convert to manifest JSON structure for storage."""
        return {
            "format": self.format,
            "version": self.version,
            "backupId": self.backup_id,
            "dashboardId": self.dashboard_id,
            "applicationVersion": self.application_version,
            "createdAt": self.created_at,
            "outreachSchema": self.outreach_schema,
            "groups": self.groups.to_dict(),
            "files": [
                {
                    "name": f.name,
                    "size": f.size,
                    "sha256": f.sha256
                }
                for f in self.files
            ]
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'ArchiveManifest':
        """Parse manifest from JSON structure."""
        return cls(
            format=data["format"],
            version=data["version"],
            backup_id=data["backupId"],
            dashboard_id=data["dashboardId"],
            application_version=data["applicationVersion"],
            created_at=data["createdAt"],
            outreach_schema=data.get("outreachSchema", 1),
            groups=GroupPresence.from_dict(data["groups"]),
            files=[
                FileMetadata(
                    name=f["name"],
                    size=f["size"],
                    sha256=f["sha256"]
                )
                for f in data["files"]
            ]
        )


def validate_magic_header(data: bytes) -> bool:
    """Validate that archive data starts with correct magic header.

    Args:
        data: First bytes of archive file

    Returns:
        True if magic header is valid, False otherwise
    """
    if len(data) < len(MAGIC):
        return False
    return data[:len(MAGIC)] == MAGIC


def parse_archive_header(data: bytes) -> tuple[bytes, bytes, bytes]:
    """Parse archive header into components.

    Args:
        data: First HEADER_SIZE bytes of archive

    Returns:
        Tuple of (magic, salt, iv)

    Raises:
        ValueError: If header is too short or magic is invalid
    """
    if len(data) < HEADER_SIZE:
        raise ValueError(f"Header too short: {len(data)} < {HEADER_SIZE}")

    magic = data[0:8]
    salt = data[8:24]
    iv = data[24:36]

    if magic != MAGIC:
        raise ValueError(f"Invalid magic header: {magic} != {MAGIC}")

    return magic, salt, iv


def create_archive_header(salt: bytes, iv: bytes) -> bytes:
    """Create archive header from salt and IV.

    Args:
        salt: 16-byte salt for key derivation
        iv: 12-byte initialization vector for GCM

    Returns:
        36-byte header (magic + salt + IV)

    Raises:
        ValueError: If salt or IV have wrong length
    """
    if len(salt) != 16:
        raise ValueError(f"Salt must be 16 bytes, got {len(salt)}")
    if len(iv) != GCM_IV_SIZE:
        raise ValueError(f"IV must be {GCM_IV_SIZE} bytes, got {len(iv)}")

    return MAGIC + salt + iv


# SQLite schema for archive container
ARCHIVE_SCHEMA_SQL = """
-- Archive manifest (single row)
CREATE TABLE IF NOT EXISTS manifest (
    id INTEGER PRIMARY KEY CHECK(id=1),
    json TEXT NOT NULL
);

-- File metadata
CREATE TABLE IF NOT EXISTS files (
    name TEXT PRIMARY KEY,
    size INTEGER NOT NULL,
    sha256 TEXT NOT NULL
);

-- File chunks (1 MB each)
CREATE TABLE IF NOT EXISTS chunks (
    name TEXT NOT NULL,
    sequence INTEGER NOT NULL,
    bytes BLOB NOT NULL,
    PRIMARY KEY(name, sequence)
);
"""


# Catalog schema for backup catalog database
CATALOG_SCHEMA_SQL = """
-- Backup catalog entries
CREATE TABLE IF NOT EXISTS backups (
    backup_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    created_at TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    sha256_checksum TEXT NOT NULL,
    schema_version INTEGER NOT NULL,
    application_version TEXT,
    dashboard_id TEXT,
    verified INTEGER DEFAULT 0,
    verification_result TEXT,

    -- Entity counts for quick reference
    mis_present INTEGER DEFAULT 0,
    lmis_present INTEGER DEFAULT 0,
    accounts_count INTEGER DEFAULT 0,
    documents_count INTEGER DEFAULT 0,
    supervision_count INTEGER DEFAULT 0,
    registry_count INTEGER DEFAULT 0,
    outreach_count INTEGER DEFAULT 0
);

-- Backup verification history
CREATE TABLE IF NOT EXISTS verification_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    backup_id TEXT NOT NULL,
    verified_at TEXT NOT NULL,
    success INTEGER NOT NULL,
    result_message TEXT,
    FOREIGN KEY (backup_id) REFERENCES backups(backup_id)
);

-- Index for quick lookups
CREATE INDEX IF NOT EXISTS idx_backups_created
    ON backups(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_verification_backup
    ON verification_history(backup_id);
"""
