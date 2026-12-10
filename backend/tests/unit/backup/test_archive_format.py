"""Tests for backup archive format specifications."""

import pytest
import json
from datetime import datetime, timezone

from app.services.backup.archive_format import (
    MAGIC,
    HEADER_SIZE,
    TAG_SIZE,
    CHUNK_SIZE,
    ARCHIVE_ID,
    SCRYPT_N,
    GCM_IV_SIZE,
    FORMAT_VERSION,
    FORMAT_IDENTIFIER,
    DataGroup,
    FileMetadata,
    GroupPresence,
    ArchiveManifest,
    validate_magic_header,
    parse_archive_header,
    create_archive_header,
    ARCHIVE_SCHEMA_SQL,
    CATALOG_SCHEMA_SQL
)


class TestConstants:
    """Test archive format constants."""

    def test_magic_header(self):
        """Test magic header constant."""
        assert MAGIC == b"KSCLAN01"
        assert len(MAGIC) == 8

    def test_header_size(self):
        """Test header size constant."""
        assert HEADER_SIZE == 36
        assert HEADER_SIZE == 8 + 16 + 12  # magic + salt + IV

    def test_tag_size(self):
        """Test GCM tag size."""
        assert TAG_SIZE == 16

    def test_chunk_size(self):
        """Test chunk size (1 MB)."""
        assert CHUNK_SIZE == 1024 * 1024

    def test_archive_id(self):
        """Test SQLite application ID."""
        assert ARCHIVE_ID == 0x4C414E42  # "LANB" in hex

    def test_scrypt_parameters(self):
        """Test scrypt parameters match old system."""
        assert SCRYPT_N == 32768
        assert SCRYPT_N == 2 ** 15

    def test_format_identifiers(self):
        """Test format identifiers."""
        assert FORMAT_VERSION == 1
        assert FORMAT_IDENTIFIER == "ksc-lan-data"


class TestMagicHeaderValidation:
    """Test magic header validation."""

    def test_validate_magic_header_valid(self):
        """Test validation with valid magic header."""
        data = MAGIC + b"extra data"

        assert validate_magic_header(data) is True

    def test_validate_magic_header_invalid(self):
        """Test validation with invalid magic header."""
        data = b"INVALID!" + b"extra data"

        assert validate_magic_header(data) is False

    def test_validate_magic_header_too_short(self):
        """Test validation with too-short data."""
        data = b"SHORT"

        assert validate_magic_header(data) is False

    def test_validate_magic_header_exact_length(self):
        """Test validation with exact magic length."""
        data = MAGIC

        assert validate_magic_header(data) is True


class TestHeaderParsing:
    """Test archive header parsing."""

    def test_parse_valid_header(self):
        """Test parsing valid header."""
        salt = b"0123456789abcdef"  # 16 bytes
        iv = b"012345678901"  # 12 bytes
        header = MAGIC + salt + iv

        magic, parsed_salt, parsed_iv = parse_archive_header(header)

        assert magic == MAGIC
        assert parsed_salt == salt
        assert parsed_iv == iv

    def test_parse_header_exact_size(self):
        """Test parsing header of exact size."""
        header = b"KSCLAN010123456789abcdef012345678901"
        assert len(header) == HEADER_SIZE

        magic, salt, iv = parse_archive_header(header)

        assert len(magic) == 8
        assert len(salt) == 16
        assert len(iv) == 12

    def test_parse_header_too_short(self):
        """Test that too-short header raises error."""
        short_header = b"KSCLAN01short"

        with pytest.raises(ValueError, match="Header too short"):
            parse_archive_header(short_header)

    def test_parse_header_invalid_magic(self):
        """Test that invalid magic raises error."""
        salt = b"0123456789abcdef"
        iv = b"012345678901"
        bad_header = b"BADMAGIC" + salt + iv

        with pytest.raises(ValueError, match="Invalid magic header"):
            parse_archive_header(bad_header)


class TestHeaderCreation:
    """Test archive header creation."""

    def test_create_header_valid(self):
        """Test creating valid header."""
        salt = b"0123456789abcdef"  # 16 bytes
        iv = b"012345678901"  # 12 bytes

        header = create_archive_header(salt, iv)

        assert len(header) == HEADER_SIZE
        assert header[:8] == MAGIC
        assert header[8:24] == salt
        assert header[24:36] == iv

    def test_create_header_invalid_salt_length(self):
        """Test that invalid salt length raises error."""
        bad_salt = b"short"
        iv = b"012345678901"

        with pytest.raises(ValueError, match="Salt must be 16 bytes"):
            create_archive_header(bad_salt, iv)

    def test_create_header_invalid_iv_length(self):
        """Test that invalid IV length raises error."""
        salt = b"0123456789abcdef"
        bad_iv = b"short"

        with pytest.raises(ValueError, match=f"IV must be {GCM_IV_SIZE} bytes"):
            create_archive_header(salt, bad_iv)


class TestFileMetadata:
    """Test FileMetadata data class."""

    def test_file_metadata_creation(self):
        """Test creating FileMetadata."""
        metadata = FileMetadata(
            name="accounts/users.db",
            size=12345,
            sha256="abc123"
        )

        assert metadata.name == "accounts/users.db"
        assert metadata.size == 12345
        assert metadata.sha256 == "abc123"


class TestGroupPresence:
    """Test GroupPresence data class."""

    def test_group_presence_defaults(self):
        """Test GroupPresence default values."""
        groups = GroupPresence()

        assert groups.mis is False
        assert groups.lmis is False
        assert groups.accounts is False
        assert groups.documents is False
        assert groups.supervision is False
        assert groups.registry is False
        assert groups.outreach is False

    def test_group_presence_custom_values(self):
        """Test GroupPresence with custom values."""
        groups = GroupPresence(
            mis=True,
            accounts=True,
            outreach=True
        )

        assert groups.mis is True
        assert groups.lmis is False
        assert groups.accounts is True
        assert groups.documents is False
        assert groups.outreach is True

    def test_group_presence_to_dict(self):
        """Test converting GroupPresence to dict."""
        groups = GroupPresence(mis=True, accounts=True)

        result = groups.to_dict()

        assert result["mis"]["present"] is True
        assert result["lmis"]["present"] is False
        assert result["accounts"]["present"] is True
        assert result["reviews"]["present"] is False  # Legacy field
        assert result["documents"]["present"] is False
        assert result["registry"]["present"] is False
        assert result["outreach"]["present"] is False

    def test_group_presence_from_dict(self):
        """Test creating GroupPresence from dict."""
        data = {
            "mis": {"present": True},
            "lmis": {"present": False},
            "accounts": {"present": True},
            "reviews": {"present": False},
            "documents": {"present": False},
            "registry": {"present": True},
            "outreach": {"present": False}
        }

        groups = GroupPresence.from_dict(data)

        assert groups.mis is True
        assert groups.lmis is False
        assert groups.accounts is True
        assert groups.registry is True
        assert groups.outreach is False

    def test_group_presence_round_trip(self):
        """Test GroupPresence serialization round-trip."""
        original = GroupPresence(
            mis=True,
            lmis=True,
            accounts=True,
            documents=False,
            supervision=True,
            registry=False,
            outreach=True
        )

        dict_form = original.to_dict()
        restored = GroupPresence.from_dict(dict_form)

        assert restored.mis == original.mis
        assert restored.lmis == original.lmis
        assert restored.accounts == original.accounts
        assert restored.documents == original.documents
        assert restored.supervision == original.supervision
        assert restored.registry == original.registry
        assert restored.outreach == original.outreach


class TestArchiveManifest:
    """Test ArchiveManifest data class."""

    def test_manifest_creation(self):
        """Test creating ArchiveManifest."""
        groups = GroupPresence(mis=True, accounts=True)
        files = [
            FileMetadata("accounts/users.db", 1000, "abc123"),
            FileMetadata("mis/data.txt", 2000, "def456")
        ]

        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="backup-001",
            dashboard_id="dash-001",
            application_version="1.0.0",
            created_at="2026-01-01T00:00:00Z",
            outreach_schema=1,
            groups=groups,
            files=files
        )

        assert manifest.format == "ksc-lan-data"
        assert manifest.version == 1
        assert manifest.backup_id == "backup-001"
        assert len(manifest.files) == 2

    def test_manifest_to_dict(self):
        """Test converting ArchiveManifest to dict."""
        groups = GroupPresence(mis=True, accounts=True)
        files = [FileMetadata("test.db", 1000, "abc123")]

        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="backup-001",
            dashboard_id="dash-001",
            application_version="1.0.0",
            created_at="2026-01-01T00:00:00Z",
            outreach_schema=1,
            groups=groups,
            files=files
        )

        result = manifest.to_dict()

        assert result["format"] == "ksc-lan-data"
        assert result["version"] == 1
        assert result["backupId"] == "backup-001"
        assert result["dashboardId"] == "dash-001"
        assert result["applicationVersion"] == "1.0.0"
        assert result["createdAt"] == "2026-01-01T00:00:00Z"
        assert result["outreachSchema"] == 1
        assert "groups" in result
        assert "files" in result
        assert len(result["files"]) == 1
        assert result["files"][0]["name"] == "test.db"

    def test_manifest_from_dict(self):
        """Test creating ArchiveManifest from dict."""
        data = {
            "format": "ksc-lan-data",
            "version": 1,
            "backupId": "backup-001",
            "dashboardId": "dash-001",
            "applicationVersion": "1.0.0",
            "createdAt": "2026-01-01T00:00:00Z",
            "outreachSchema": 1,
            "groups": {
                "mis": {"present": True},
                "lmis": {"present": False},
                "accounts": {"present": True},
                "reviews": {"present": False},
                "documents": {"present": False},
                "registry": {"present": False},
                "outreach": {"present": False}
            },
            "files": [
                {"name": "test.db", "size": 1000, "sha256": "abc123"}
            ]
        }

        manifest = ArchiveManifest.from_dict(data)

        assert manifest.format == "ksc-lan-data"
        assert manifest.version == 1
        assert manifest.backup_id == "backup-001"
        assert manifest.groups.mis is True
        assert manifest.groups.accounts is True
        assert len(manifest.files) == 1
        assert manifest.files[0].name == "test.db"

    def test_manifest_round_trip(self):
        """Test ArchiveManifest serialization round-trip."""
        original = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="backup-001",
            dashboard_id="dash-001",
            application_version="1.0.0",
            created_at="2026-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(mis=True, accounts=True, outreach=True),
            files=[
                FileMetadata("file1.db", 1000, "abc"),
                FileMetadata("file2.txt", 2000, "def")
            ]
        )

        dict_form = original.to_dict()
        restored = ArchiveManifest.from_dict(dict_form)

        assert restored.format == original.format
        assert restored.version == original.version
        assert restored.backup_id == original.backup_id
        assert restored.dashboard_id == original.dashboard_id
        assert restored.application_version == original.application_version
        assert restored.created_at == original.created_at
        assert restored.outreach_schema == original.outreach_schema
        assert restored.groups.mis == original.groups.mis
        assert len(restored.files) == len(original.files)

    def test_manifest_json_serializable(self):
        """Test that manifest dict is JSON-serializable."""
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="backup-001",
            dashboard_id="dash-001",
            application_version="1.0.0",
            created_at="2026-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(mis=True),
            files=[FileMetadata("test.db", 1000, "abc")]
        )

        dict_form = manifest.to_dict()

        # Should not raise
        json_str = json.dumps(dict_form)
        assert isinstance(json_str, str)

        # Should deserialize back
        parsed = json.loads(json_str)
        assert parsed["format"] == "ksc-lan-data"


class TestSchemaSQL:
    """Test SQL schema definitions."""

    def test_archive_schema_has_tables(self):
        """Test that archive schema defines required tables."""
        schema = ARCHIVE_SCHEMA_SQL

        assert "CREATE TABLE" in schema
        assert "manifest" in schema
        assert "files" in schema
        assert "chunks" in schema

    def test_catalog_schema_has_tables(self):
        """Test that catalog schema defines required tables."""
        schema = CATALOG_SCHEMA_SQL

        assert "CREATE TABLE" in schema
        assert "backups" in schema
        assert "verification_history" in schema
