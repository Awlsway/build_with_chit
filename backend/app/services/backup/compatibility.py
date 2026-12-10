"""Compatibility checking for backup archive restore operations.

This module defines compatibility rules for restoring archives:
- Format versions that can be restored
- Schema versions that are compatible
- Application versions with breaking changes

Compatibility Matrix:
- Format version 1 archives can restore to format version 1 systems
- Schema versions must match exactly (or define upgrade paths)
- Application versions: document any breaking changes
"""

from dataclasses import dataclass
from typing import Optional, Tuple
from enum import Enum


class CompatibilityStatus(str, Enum):
    """Compatibility check result status."""
    COMPATIBLE = "compatible"
    INCOMPATIBLE = "incompatible"
    WARNING = "warning"


@dataclass
class CompatibilityResult:
    """Result of compatibility check."""
    status: CompatibilityStatus
    message: str
    details: Optional[dict] = None


class CompatibilityChecker:
    """Checks archive compatibility with current system."""

    # Current system versions
    CURRENT_FORMAT_VERSION = 1
    CURRENT_SCHEMA_VERSION = 1  # From Phase 8 Outreach schema
    CURRENT_APP_VERSION = "2.0.0"  # Placeholder - should come from config

    # Compatibility rules
    SUPPORTED_FORMAT_VERSIONS = {1}
    SUPPORTED_SCHEMA_VERSIONS = {1}

    def check_format_version(self, archive_format: int) -> CompatibilityResult:
        """Check if archive format version is compatible.

        Args:
            archive_format: Format version from archive manifest

        Returns:
            CompatibilityResult indicating compatibility status
        """
        if archive_format in self.SUPPORTED_FORMAT_VERSIONS:
            return CompatibilityResult(
                status=CompatibilityStatus.COMPATIBLE,
                message=f"Format version {archive_format} is supported",
                details={"archive_format": archive_format, "current_format": self.CURRENT_FORMAT_VERSION}
            )

        return CompatibilityResult(
            status=CompatibilityStatus.INCOMPATIBLE,
            message=f"Format version {archive_format} is not supported (current: {self.CURRENT_FORMAT_VERSION})",
            details={"archive_format": archive_format, "supported": list(self.SUPPORTED_FORMAT_VERSIONS)}
        )

    def check_schema_version(self, archive_schema: int) -> CompatibilityResult:
        """Check if archive schema version is compatible.

        Args:
            archive_schema: Outreach schema version from archive manifest

        Returns:
            CompatibilityResult indicating compatibility status
        """
        if archive_schema in self.SUPPORTED_SCHEMA_VERSIONS:
            return CompatibilityResult(
                status=CompatibilityStatus.COMPATIBLE,
                message=f"Schema version {archive_schema} is compatible",
                details={"archive_schema": archive_schema, "current_schema": self.CURRENT_SCHEMA_VERSION}
            )

        # Schema version mismatch may require migration
        return CompatibilityResult(
            status=CompatibilityStatus.INCOMPATIBLE,
            message=(
                f"Schema version {archive_schema} is not compatible with current version "
                f"{self.CURRENT_SCHEMA_VERSION}. Migration required."
            ),
            details={"archive_schema": archive_schema, "supported": list(self.SUPPORTED_SCHEMA_VERSIONS)}
        )

    def check_application_version(
        self,
        archive_app_version: str
    ) -> CompatibilityResult:
        """Check if archive application version is compatible.

        Args:
            archive_app_version: Application version from archive manifest

        Returns:
            CompatibilityResult with compatibility status

        Note:
            For Phase 9, we accept all version strings with a warning.
            Future phases may define breaking changes requiring specific handling.
        """
        # Simple version comparison - could be enhanced with semver parsing
        if archive_app_version == self.CURRENT_APP_VERSION:
            return CompatibilityResult(
                status=CompatibilityStatus.COMPATIBLE,
                message=f"Application version {archive_app_version} matches current version",
                details={"archive_version": archive_app_version, "current_version": self.CURRENT_APP_VERSION}
            )

        # Different versions get a warning but are allowed
        return CompatibilityResult(
            status=CompatibilityStatus.WARNING,
            message=(
                f"Archive created with version {archive_app_version}, "
                f"current version is {self.CURRENT_APP_VERSION}. "
                "Restore may succeed but verify functionality after restore."
            ),
            details={"archive_version": archive_app_version, "current_version": self.CURRENT_APP_VERSION}
        )

    def check_full_compatibility(
        self,
        format_version: int,
        schema_version: int,
        app_version: str
    ) -> Tuple[bool, list[CompatibilityResult]]:
        """Perform full compatibility check.

        Args:
            format_version: Archive format version
            schema_version: Outreach schema version
            app_version: Application version string

        Returns:
            Tuple of (is_compatible, list of check results)
            is_compatible is True only if all critical checks pass
        """
        results = []

        # Check format version (critical)
        format_result = self.check_format_version(format_version)
        results.append(format_result)

        # Check schema version (critical)
        schema_result = self.check_schema_version(schema_version)
        results.append(schema_result)

        # Check application version (warning only)
        app_result = self.check_application_version(app_version)
        results.append(app_result)

        # Compatible only if no INCOMPATIBLE results
        is_compatible = all(
            r.status != CompatibilityStatus.INCOMPATIBLE
            for r in results
        )

        return is_compatible, results

    def get_compatibility_summary(
        self,
        results: list[CompatibilityResult]
    ) -> dict:
        """Generate human-readable compatibility summary.

        Args:
            results: List of compatibility check results

        Returns:
            Summary dictionary with status and messages
        """
        has_incompatible = any(r.status == CompatibilityStatus.INCOMPATIBLE for r in results)
        has_warnings = any(r.status == CompatibilityStatus.WARNING for r in results)

        if has_incompatible:
            overall_status = "incompatible"
            overall_message = "Archive cannot be restored due to compatibility issues"
        elif has_warnings:
            overall_status = "compatible_with_warnings"
            overall_message = "Archive can be restored but has compatibility warnings"
        else:
            overall_status = "compatible"
            overall_message = "Archive is fully compatible with current system"

        return {
            "overall_status": overall_status,
            "overall_message": overall_message,
            "checks": [
                {
                    "status": r.status.value,
                    "message": r.message,
                    "details": r.details
                }
                for r in results
            ]
        }
