"""Unit tests for backup compatibility checking."""

import pytest
from app.services.backup.compatibility import (
    CompatibilityChecker,
    CompatibilityStatus,
    CompatibilityResult
)


class TestCompatibilityChecker:
    """Tests for CompatibilityChecker."""

    def test_format_version_compatible(self):
        """Test format version compatibility check - compatible."""
        checker = CompatibilityChecker()
        result = checker.check_format_version(1)

        assert result.status == CompatibilityStatus.COMPATIBLE
        assert "supported" in result.message.lower()
        assert result.details["archive_format"] == 1

    def test_format_version_incompatible(self):
        """Test format version compatibility check - incompatible."""
        checker = CompatibilityChecker()
        result = checker.check_format_version(999)

        assert result.status == CompatibilityStatus.INCOMPATIBLE
        assert "not supported" in result.message.lower()
        assert result.details["archive_format"] == 999

    def test_schema_version_compatible(self):
        """Test schema version compatibility check - compatible."""
        checker = CompatibilityChecker()
        result = checker.check_schema_version(1)

        assert result.status == CompatibilityStatus.COMPATIBLE
        assert "compatible" in result.message.lower()
        assert result.details["archive_schema"] == 1

    def test_schema_version_incompatible(self):
        """Test schema version compatibility check - incompatible."""
        checker = CompatibilityChecker()
        result = checker.check_schema_version(999)

        assert result.status == CompatibilityStatus.INCOMPATIBLE
        assert "not compatible" in result.message.lower()
        assert "migration" in result.message.lower()

    def test_application_version_exact_match(self):
        """Test application version check - exact match."""
        checker = CompatibilityChecker()
        result = checker.check_application_version("2.0.0")

        assert result.status == CompatibilityStatus.COMPATIBLE
        assert "matches" in result.message.lower()

    def test_application_version_different(self):
        """Test application version check - different version."""
        checker = CompatibilityChecker()
        result = checker.check_application_version("1.9.0")

        assert result.status == CompatibilityStatus.WARNING
        assert "version" in result.message.lower()
        assert result.details["archive_version"] == "1.9.0"

    def test_full_compatibility_all_pass(self):
        """Test full compatibility check - all checks pass."""
        checker = CompatibilityChecker()
        is_compatible, results = checker.check_full_compatibility(
            format_version=1,
            schema_version=1,
            app_version="2.0.0"
        )

        assert is_compatible is True
        assert len(results) == 3
        assert all(r.status != CompatibilityStatus.INCOMPATIBLE for r in results)

    def test_full_compatibility_format_fail(self):
        """Test full compatibility check - format version fails."""
        checker = CompatibilityChecker()
        is_compatible, results = checker.check_full_compatibility(
            format_version=999,
            schema_version=1,
            app_version="2.0.0"
        )

        assert is_compatible is False
        assert any(r.status == CompatibilityStatus.INCOMPATIBLE for r in results)

    def test_full_compatibility_schema_fail(self):
        """Test full compatibility check - schema version fails."""
        checker = CompatibilityChecker()
        is_compatible, results = checker.check_full_compatibility(
            format_version=1,
            schema_version=999,
            app_version="2.0.0"
        )

        assert is_compatible is False
        assert any(r.status == CompatibilityStatus.INCOMPATIBLE for r in results)

    def test_full_compatibility_with_warnings(self):
        """Test full compatibility check - compatible with warnings."""
        checker = CompatibilityChecker()
        is_compatible, results = checker.check_full_compatibility(
            format_version=1,
            schema_version=1,
            app_version="1.9.0"
        )

        assert is_compatible is True  # Warnings don't block compatibility
        assert any(r.status == CompatibilityStatus.WARNING for r in results)

    def test_compatibility_summary_compatible(self):
        """Test compatibility summary - fully compatible."""
        checker = CompatibilityChecker()
        _, results = checker.check_full_compatibility(1, 1, "2.0.0")
        summary = checker.get_compatibility_summary(results)

        assert summary["overall_status"] == "compatible"
        assert "fully compatible" in summary["overall_message"].lower()
        assert len(summary["checks"]) == 3

    def test_compatibility_summary_incompatible(self):
        """Test compatibility summary - incompatible."""
        checker = CompatibilityChecker()
        _, results = checker.check_full_compatibility(999, 999, "1.0.0")
        summary = checker.get_compatibility_summary(results)

        assert summary["overall_status"] == "incompatible"
        assert "cannot be restored" in summary["overall_message"].lower()

    def test_compatibility_summary_with_warnings(self):
        """Test compatibility summary - compatible with warnings."""
        checker = CompatibilityChecker()
        _, results = checker.check_full_compatibility(1, 1, "1.9.0")
        summary = checker.get_compatibility_summary(results)

        assert summary["overall_status"] == "compatible_with_warnings"
        assert "warnings" in summary["overall_message"].lower()

    def test_supported_format_versions(self):
        """Test that supported format versions is correctly defined."""
        checker = CompatibilityChecker()
        assert 1 in checker.SUPPORTED_FORMAT_VERSIONS
        assert isinstance(checker.SUPPORTED_FORMAT_VERSIONS, set)

    def test_supported_schema_versions(self):
        """Test that supported schema versions is correctly defined."""
        checker = CompatibilityChecker()
        assert 1 in checker.SUPPORTED_SCHEMA_VERSIONS
        assert isinstance(checker.SUPPORTED_SCHEMA_VERSIONS, set)
