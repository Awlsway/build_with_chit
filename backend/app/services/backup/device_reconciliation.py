"""Device reconciliation service for post-restore operations.

After restoring archived data, existing device credentials and enrollments must
be reconciled to prevent old devices from resuming with rolled-back state.

Policy:
- Retire all restored active enrollments
- Cancel unused pairing codes
- Cancel outstanding renewal grants
- Preserve archived records for history
- Never import/activate keys from archive
- Require fresh enrollment post-restore

This prevents security issues from devices using old credentials against
restored data.
"""

from pathlib import Path
from typing import Optional, List, Dict
import logging
import sqlite3

from datetime import datetime, timezone


logger = logging.getLogger(__name__)


class DeviceReconciliationError(Exception):
    """Base exception for device reconciliation operations."""
    pass


class ReconciliationResult:
    """Result of device reconciliation operation."""

    def __init__(self):
        self.success = False
        self.enrollments_retired = 0
        self.pairing_codes_cancelled = 0
        self.renewal_grants_cancelled = 0
        self.warnings = []

    def to_dict(self) -> dict:
        """Convert to dictionary format."""
        return {
            "success": self.success,
            "enrollments_retired": self.enrollments_retired,
            "pairing_codes_cancelled": self.pairing_codes_cancelled,
            "renewal_grants_cancelled": self.renewal_grants_cancelled,
            "warnings": self.warnings
        }


class DeviceReconciliationService:
    """Service for reconciling device state after restore."""

    # Device and pairing status values (from Phase 8)
    DEVICE_STATUS_RETIRED = "retired"
    DEVICE_STATUS_ACTIVE = "active"
    PAIRING_STATUS_CANCELLED = "cancelled"
    PAIRING_STATUS_UNUSED = "unused"
    TRUST_STATUS_CANCELLED = "cancelled"

    def __init__(self, outreach_db_path: Optional[Path] = None):
        """Initialize device reconciliation service.

        Args:
            outreach_db_path: Path to Outreach database
                             (default: .private/outreach.db)
        """
        if outreach_db_path is None:
            self.outreach_db_path = Path(".private/outreach.db")
        else:
            self.outreach_db_path = Path(outreach_db_path)

    def reconcile_devices_after_restore(
        self,
        reason: str = "restored_from_archive"
    ) -> ReconciliationResult:
        """Reconcile all device state after restore.

        This method should be called after a restore completes successfully
        but before the service is started.

        Args:
            reason: Reason for reconciliation (logged in database)

        Returns:
            ReconciliationResult with reconciliation details

        Raises:
            DeviceReconciliationError: If reconciliation fails
        """
        result = ReconciliationResult()

        if not self.outreach_db_path.exists():
            logger.info("Outreach database not found, skipping device reconciliation")
            result.success = True
            return result

        try:
            # Connect to database
            conn = sqlite3.connect(self.outreach_db_path)
            conn.row_factory = sqlite3.Row

            # Step 1: Retire all active device enrollments
            logger.info("Retiring active device enrollments")
            enrollments_retired = self._retire_active_enrollments(conn, reason)
            result.enrollments_retired = enrollments_retired

            # Step 2: Cancel unused pairing codes
            logger.info("Cancelling unused pairing codes")
            pairing_codes_cancelled = self._cancel_unused_pairing_codes(conn, reason)
            result.pairing_codes_cancelled = pairing_codes_cancelled

            # Step 3: Cancel outstanding renewal grants
            logger.info("Cancelling outstanding renewal grants")
            renewal_grants_cancelled = self._cancel_renewal_grants(conn, reason)
            result.renewal_grants_cancelled = renewal_grants_cancelled

            # Commit changes
            conn.commit()
            conn.close()

            result.success = True
            logger.info(
                f"Device reconciliation completed: "
                f"{enrollments_retired} enrollments retired, "
                f"{pairing_codes_cancelled} pairing codes cancelled, "
                f"{renewal_grants_cancelled} renewal grants cancelled"
            )

        except Exception as e:
            logger.error(f"Device reconciliation failed: {e}")
            raise DeviceReconciliationError(f"Reconciliation failed: {e}")

        return result

    def _retire_active_enrollments(
        self,
        conn: sqlite3.Connection,
        reason: str
    ) -> int:
        """Retire all active device enrollments.

        Args:
            conn: Database connection
            reason: Reason for retirement

        Returns:
            Number of enrollments retired
        """
        try:
            # Check if devices table exists
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='devices'"
            )
            if not cursor.fetchone():
                logger.warning("Devices table not found")
                return 0

            # Retire all active devices
            cursor = conn.execute(f"""
                UPDATE devices
                SET status = ?,
                    retired_at = ?,
                    retirement_reason = ?
                WHERE status = ?
            """, (
                self.DEVICE_STATUS_RETIRED,
                self._get_timestamp(),
                reason,
                self.DEVICE_STATUS_ACTIVE
            ))

            retired_count = cursor.rowcount

            logger.info(f"Retired {retired_count} active device enrollments")
            return retired_count

        except Exception as e:
            logger.error(f"Failed to retire enrollments: {e}")
            raise

    def _cancel_unused_pairing_codes(
        self,
        conn: sqlite3.Connection,
        reason: str
    ) -> int:
        """Cancel all unused pairing codes.

        Args:
            conn: Database connection
            reason: Reason for cancellation

        Returns:
            Number of pairing codes cancelled
        """
        try:
            # Check if pairing_codes table exists
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='pairing_codes'"
            )
            if not cursor.fetchone():
                logger.warning("Pairing codes table not found")
                return 0

            # Cancel all unused pairing codes
            cursor = conn.execute(f"""
                UPDATE pairing_codes
                SET status = ?,
                    cancelled_at = ?,
                    cancellation_reason = ?
                WHERE status = ?
            """, (
                self.PAIRING_STATUS_CANCELLED,
                self._get_timestamp(),
                reason,
                self.PAIRING_STATUS_UNUSED
            ))

            cancelled_count = cursor.rowcount

            logger.info(f"Cancelled {cancelled_count} unused pairing codes")
            return cancelled_count

        except Exception as e:
            logger.error(f"Failed to cancel pairing codes: {e}")
            raise

    def _cancel_renewal_grants(
        self,
        conn: sqlite3.Connection,
        reason: str
    ) -> int:
        """Cancel all outstanding renewal grants.

        Args:
            conn: Database connection
            reason: Reason for cancellation

        Returns:
            Number of renewal grants cancelled
        """
        try:
            # Check if certificates table exists (renewal grants may be there)
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='certificates'"
            )
            if not cursor.fetchone():
                logger.warning("Certificates table not found")
                return 0

            # Cancel pending certificate renewals
            # This depends on the actual schema - adjust as needed
            cursor = conn.execute(f"""
                UPDATE certificates
                SET trust_status = ?,
                    revoked_at = ?,
                    revocation_reason = ?
                WHERE trust_status NOT IN (?, ?)
                  AND revoked_at IS NULL
            """, (
                self.TRUST_STATUS_CANCELLED,
                self._get_timestamp(),
                reason,
                self.TRUST_STATUS_CANCELLED,
                "revoked"
            ))

            cancelled_count = cursor.rowcount

            logger.info(f"Cancelled {cancelled_count} certificate renewals")
            return cancelled_count

        except Exception as e:
            logger.error(f"Failed to cancel renewal grants: {e}")
            raise

    def _get_timestamp(self) -> str:
        """Get current timestamp in ISO 8601 format."""
        return datetime.now(timezone.utc).isoformat()

    def get_device_status_summary(self) -> dict:
        """Get summary of device status.

        Returns:
            Dictionary with device status counts
        """
        if not self.outreach_db_path.exists():
            return {
                "outreach_db_exists": False,
                "total_devices": 0,
                "active_devices": 0,
                "retired_devices": 0
            }

        try:
            conn = sqlite3.connect(self.outreach_db_path)

            # Check if devices table exists
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='devices'"
            )
            if not cursor.fetchone():
                conn.close()
                return {
                    "outreach_db_exists": True,
                    "devices_table_exists": False,
                    "total_devices": 0
                }

            # Count devices by status
            cursor = conn.execute("""
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) as active,
                    SUM(CASE WHEN status = 'retired' THEN 1 ELSE 0 END) as retired
                FROM devices
            """)

            row = cursor.fetchone()
            conn.close()

            return {
                "outreach_db_exists": True,
                "devices_table_exists": True,
                "total_devices": row[0],
                "active_devices": row[1],
                "retired_devices": row[2]
            }

        except Exception as e:
            logger.error(f"Failed to get device status: {e}")
            return {
                "error": str(e)
            }
