"""Unit tests for archive verification service."""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

from app.services.backup.verification import (
    VerificationService,
    VerificationError,
    ChecksumMismatchError,
    IntegrityCheckError,
    FileVerification,
    VerificationResult
)
from app.services.backup.archive_format import (
    ArchiveManifest,
    FileMetadata,
    GroupPresence,
    DataGroup
)
from app.services.backup.assembly import AssemblyService
from app.services.backup.crypto import encrypt_archive, calculate_file_sha256
from app.services.backup.snapshot import CapturedFile, SnapshotService


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests."""
    temp = Path(tempfile.mkdtemp())
    yield temp
    if temp.exists():
        shutil.rmtree(temp)


@pytest.fixture
def verification_service(temp_dir):
    """Create verification service instance."""
    workspace = temp_dir / "verification_workspace"
    return VerificationService(workspace)


@pytest.fixture
def test_archive(temp_dir):
    """Create a test archive for verification."""
    # Create test files
    file1 = temp_dir / "file1.txt"
    file1.write_text("Test content 1")

    file2 = temp_dir / "file2.txt"
    file2.write_text("Test content 2")

    # Create captured files
    captured_files = [
        CapturedFile(
            source_path=file1,
            relative_name="test/file1.txt",
            size=file1.stat().st_size,
            sha256=calculate_file_sha256(str(file1)),
            group=DataGroup.ACCOUNTS
        ),
        CapturedFile(
            source_path=file2,
            relative_name="test/file2.txt",
            size=file2.stat().st_size,
            sha256=calculate_file_sha256(str(file2)),
            group=DataGroup.ACCOUNTS
        ),
    ]

    # Create container
    container_path = temp_dir / "container.db"
    assembly_service = AssemblyService("test-dashboard", "1.0.0")
    assembly_service.create_container(container_path, captured_files, 1)

    # Encrypt container
    with open(container_path, 'rb') as f:
        container_data = f.read()

    password = "test-password-123"
    encrypted_data = encrypt_archive(container_data, password)

    archive_path = temp_dir / "test.lanbackup"
    with open(archive_path, 'wb') as f:
        f.write(encrypted_data)

    # Read manifest for verification
    manifest = assembly_service.read_manifest_from_container(container_path)

    return {
        'archive_path': archive_path,
        'password': password,
        'manifest': manifest,
        'captured_files': captured_files
    }


class TestVerificationService:
    """Tests for VerificationService class."""

    def test_service_creates_workspace(self, temp_dir):
        """Service should create workspace directory."""
        workspace = temp_dir / "new_verification_workspace"
        assert not workspace.exists()

        service = VerificationService(workspace)

        assert workspace.exists()
        assert workspace.is_dir()

    def test_verify_archive_success(self, verification_service, test_archive):
        """Should successfully verify valid archive."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password'],
            test_archive['manifest']
        )

        assert isinstance(result, VerificationResult)
        assert result.success is True
        assert result.total_files == 2
        assert result.verified_files == 2
        assert result.failed_files == 0
        assert len(result.errors) == 0

    def test_verify_archive_wrong_password(self, verification_service, test_archive):
        """Verification with wrong password should fail."""
        with pytest.raises(VerificationError):
            verification_service.verify_archive(
                test_archive['archive_path'],
                "wrong-password",
                test_archive['manifest']
            )

    def test_verify_archive_nonexistent_file(self, verification_service, temp_dir):
        """Verifying non-existent archive should fail."""
        fake_archive = temp_dir / "nonexistent.lanbackup"

        with pytest.raises(VerificationError):
            verification_service.verify_archive(
                fake_archive,
                "password",
                None
            )

    def test_verify_archive_returns_manifest(self, verification_service, test_archive):
        """Verification result should include manifest."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password']
        )

        assert result.manifest is not None
        assert isinstance(result.manifest, ArchiveManifest)
        assert result.manifest.dashboard_id == "test-dashboard"

    def test_verify_archive_checks_all_files(self, verification_service, test_archive):
        """Verification should check all files in manifest."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password']
        )

        assert len(result.file_verifications) == 2
        assert all(isinstance(v, FileVerification) for v in result.file_verifications)

    def test_verify_file_checks_size(self, verification_service, test_archive):
        """Should verify file size matches expected."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password']
        )

        for verification in result.file_verifications:
            assert verification.size_matches is True
            assert verification.actual_size == verification.expected_size

    def test_verify_file_checks_checksum(self, verification_service, test_archive):
        """Should verify file checksum matches expected."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password']
        )

        for verification in result.file_verifications:
            assert verification.checksum_matches is True
            assert verification.actual_sha256 == verification.expected_sha256

    def test_verify_file_reconstructs_correctly(self, verification_service, test_archive):
        """Reconstructed files should match originals."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password']
        )

        # Check reconstructed files in workspace
        reconstructed_dir = verification_service.workspace / "reconstructed"

        for captured in test_archive['captured_files']:
            reconstructed_file = reconstructed_dir / captured.relative_name
            assert reconstructed_file.exists()

            # Content should match
            original_content = captured.source_path.read_text()
            reconstructed_content = reconstructed_file.read_text()
            assert reconstructed_content == original_content

    def test_compare_manifests_matching(self, verification_service):
        """Comparing identical manifests should produce no errors."""
        manifest = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(accounts=True),
            files=[
                FileMetadata(name="test.txt", size=100, sha256="a" * 64)
            ]
        )

        errors = verification_service._compare_manifests(manifest, manifest)

        assert len(errors) == 0

    def test_compare_manifests_format_mismatch(self, verification_service):
        """Format mismatch should be detected."""
        manifest1 = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[]
        )

        manifest2 = ArchiveManifest(
            format="wrong-format",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[]
        )

        errors = verification_service._compare_manifests(manifest1, manifest2)

        assert len(errors) > 0
        assert any("format" in e.lower() for e in errors)

    def test_compare_manifests_version_mismatch(self, verification_service):
        """Version mismatch should be detected."""
        manifest1 = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[]
        )

        manifest2 = ArchiveManifest(
            format="ksc-lan-data",
            version=2,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[]
        )

        errors = verification_service._compare_manifests(manifest1, manifest2)

        assert len(errors) > 0
        assert any("version" in e.lower() for e in errors)

    def test_compare_manifests_dashboard_id_mismatch(self, verification_service):
        """Dashboard ID mismatch should be detected."""
        manifest1 = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[]
        )

        manifest2 = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-456",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[]
        )

        errors = verification_service._compare_manifests(manifest1, manifest2)

        assert len(errors) > 0
        assert any("dashboard" in e.lower() for e in errors)

    def test_compare_manifests_missing_files(self, verification_service):
        """Missing files should be detected."""
        manifest1 = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[
                FileMetadata(name="file1.txt", size=100, sha256="a" * 64),
                FileMetadata(name="file2.txt", size=200, sha256="b" * 64)
            ]
        )

        manifest2 = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[
                FileMetadata(name="file1.txt", size=100, sha256="a" * 64)
            ]
        )

        errors = verification_service._compare_manifests(manifest1, manifest2)

        assert len(errors) > 0
        assert any("missing" in e.lower() for e in errors)

    def test_compare_manifests_extra_files(self, verification_service):
        """Extra files should be detected."""
        manifest1 = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[
                FileMetadata(name="file1.txt", size=100, sha256="a" * 64)
            ]
        )

        manifest2 = ArchiveManifest(
            format="ksc-lan-data",
            version=1,
            backup_id="test-123",
            dashboard_id="dash-123",
            application_version="1.0.0",
            created_at="2024-01-01T00:00:00Z",
            outreach_schema=1,
            groups=GroupPresence(),
            files=[
                FileMetadata(name="file1.txt", size=100, sha256="a" * 64),
                FileMetadata(name="file2.txt", size=200, sha256="b" * 64)
            ]
        )

        errors = verification_service._compare_manifests(manifest1, manifest2)

        assert len(errors) > 0
        assert any("extra" in e.lower() for e in errors)

    def test_cleanup_workspace(self, verification_service):
        """Should remove workspace and all contents."""
        # Create some files in workspace
        workspace = verification_service.workspace
        (workspace / "test_file.txt").write_text("test")

        assert workspace.exists()

        verification_service.cleanup_workspace()

        assert not workspace.exists()

    def test_cleanup_nonexistent_workspace_no_error(self, temp_dir):
        """Cleaning up non-existent workspace should not raise error."""
        workspace = temp_dir / "nonexistent_workspace"
        service = VerificationService(workspace)

        # Remove workspace manually
        if workspace.exists():
            shutil.rmtree(workspace)

        # Cleanup should not raise error
        service.cleanup_workspace()

    def test_get_workspace_path(self, verification_service):
        """Should return workspace path."""
        workspace = verification_service.get_workspace_path()
        assert isinstance(workspace, Path)
        assert workspace.exists()

    def test_verification_result_structure(self, verification_service, test_archive):
        """Verification result should have correct structure."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password']
        )

        assert hasattr(result, 'success')
        assert hasattr(result, 'manifest')
        assert hasattr(result, 'file_verifications')
        assert hasattr(result, 'errors')
        assert hasattr(result, 'total_files')
        assert hasattr(result, 'verified_files')
        assert hasattr(result, 'failed_files')

    def test_file_verification_structure(self, verification_service, test_archive):
        """FileVerification should have correct structure."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password']
        )

        verification = result.file_verifications[0]

        assert hasattr(verification, 'name')
        assert hasattr(verification, 'expected_size')
        assert hasattr(verification, 'actual_size')
        assert hasattr(verification, 'expected_sha256')
        assert hasattr(verification, 'actual_sha256')
        assert hasattr(verification, 'size_matches')
        assert hasattr(verification, 'checksum_matches')
        assert hasattr(verification, 'integrity_ok')

    def test_verification_without_expected_manifest(self, verification_service, test_archive):
        """Should verify without expected manifest (reads from archive)."""
        result = verification_service.verify_archive(
            test_archive['archive_path'],
            test_archive['password'],
            expected_manifest=None
        )

        assert result.success is True
        assert result.manifest is not None
