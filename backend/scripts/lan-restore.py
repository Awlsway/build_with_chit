#!/usr/bin/env python3
"""LAN Dashboard Restore CLI Tool.

This tool provides controlled restore operations for LAN Dashboard backups.
It requires Windows administrator privileges and coordinates:
- Archive validation
- Staging to separate directory
- Review and confirmation
- Service stop/start
- Data migration
- Device reconciliation
- Rollback if needed

Usage:
    lan-restore.py check <archive> [--password PASSWORD]
    lan-restore.py stage <archive> [--password PASSWORD] [--force]
    lan-restore.py review <backup-id>
    lan-restore.py restore <backup-id> [--operator NAME]
    lan-restore.py rollback [--preserve-staging]
    lan-restore.py status

Commands:
    check       - Validate archive (read-only, safe)
    stage       - Extract archive to staging directory
    review      - Show proposed changes from staged archive
    restore     - Execute controlled restore (requires confirmation)
    rollback    - Rollback failed restore to original state
    status      - Show restore/rollback status

Safety:
    - check mode never touches live state
    - Explicit confirmation required before restore
    - Recovery journal enables rollback
    - Original data preserved for rollback
"""

import sys
import argparse
import getpass
import json
from pathlib import Path
from typing import Optional

# Add backend directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.backup.restore_check import RestoreCheckService
from app.services.backup.restore_stage import RestoreStageService
from app.services.backup.restore_switch import RestoreSwitchService
from app.services.backup.restore_rollback import RestoreRollbackService
from app.services.backup.device_reconciliation import DeviceReconciliationService
from app.services.backup.password_setup import PasswordSetupService

# Force UTF-8 output on Windows to handle emoji characters
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


def print_header(title: str):
    """Print formatted section header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def print_error(message: str):
    """Print error message."""
    print(f"\n❌ ERROR: {message}\n", file=sys.stderr)


def print_success(message: str):
    """Print success message."""
    print(f"\n✅ {message}\n")


def print_warning(message: str):
    """Print warning message."""
    print(f"\n⚠️  WARNING: {message}\n")


def print_info(message: str):
    """Print info message."""
    print(f"ℹ️  {message}")


def check_admin_privileges() -> bool:
    """Check if running with administrator privileges.

    Returns:
        True if running as administrator, False otherwise
    """
    import ctypes
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except:
        return False


def get_password(archive_path: Path, cli_password: Optional[str]) -> str:
    """Get decryption password from CLI arg or prompt.

    Args:
        archive_path: Path to archive (for display)
        cli_password: Password from command line argument

    Returns:
        Password string
    """
    if cli_password:
        return cli_password

    # Try to get from password setup first
    password_service = PasswordSetupService()
    if password_service.is_password_configured():
        try:
            print_info("Using configured backup password")
            return password_service.get_backup_password()
        except Exception as e:
            print_warning(f"Could not load configured password: {e}")

    # Prompt for password
    print(f"\nArchive: {archive_path}")
    password = getpass.getpass("Enter decryption password: ")
    return password


def cmd_check(args):
    """Execute check command (read-only validation)."""
    print_header("Archive Validation (Read-Only)")

    archive_path = Path(args.archive).resolve()

    if not archive_path.exists():
        print_error(f"Archive not found: {archive_path}")
        return 1

    # Get password
    password = get_password(archive_path, args.password)

    # Validate archive
    print_info("Validating archive...")
    check_service = RestoreCheckService()

    try:
        result = check_service.validate_archive_file(archive_path, password)

        # Display results
        print("\n" + "-" * 70)
        if result.valid:
            print_success("Archive validation PASSED")
        else:
            print_error("Archive validation FAILED")

        # Show errors
        if result.errors:
            print("\nErrors:")
            for error in result.errors:
                print(f"  ❌ {error}")

        # Show warnings
        if result.warnings:
            print("\nWarnings:")
            for warning in result.warnings:
                print(f"  ⚠️  {warning}")

        # Show info
        if result.info:
            print("\nArchive Information:")
            for key, value in result.info.items():
                print(f"  {key}: {value}")

        return 0 if result.valid else 2

    except Exception as e:
        print_error(f"Validation failed: {e}")
        return 1


def cmd_stage(args):
    """Execute stage command (extract to staging directory)."""
    print_header("Stage Archive for Restore")

    archive_path = Path(args.archive).resolve()

    if not archive_path.exists():
        print_error(f"Archive not found: {archive_path}")
        return 1

    # Get password
    password = get_password(archive_path, args.password)

    # Stage archive
    print_info("Staging archive...")
    stage_service = RestoreStageService()

    try:
        result = stage_service.stage_archive(
            archive_path=archive_path,
            password=password,
            force=args.force
        )

        if result.success:
            print_success("Archive staged successfully")
            print(f"\nStaging location: {result.staging_path}")
            print(f"Backup ID: {result.manifest.backup_id}")
            print(f"Files extracted: {len(result.extracted_files)}")

            if result.warnings:
                print("\nWarnings:")
                for warning in result.warnings:
                    print(f"  ⚠️  {warning}")

            print("\nNext steps:")
            print("  1. Review staged changes: lan-restore.py review " + result.manifest.backup_id)
            print("  2. Execute restore: lan-restore.py restore " + result.manifest.backup_id)

            return 0
        else:
            print_error("Staging failed")
            return 1

    except Exception as e:
        print_error(f"Staging failed: {e}")
        return 1


def cmd_review(args):
    """Execute review command (show proposed changes)."""
    print_header("Review Staged Restore")

    backup_id = args.backup_id

    # Load staging metadata
    staging_path = Path(f".private/restore-staging/{backup_id}")
    metadata_path = staging_path / "staging_metadata.json"

    if not metadata_path.exists():
        print_error(f"Staged archive not found: {backup_id}")
        print_info("Run 'lan-restore.py stage <archive>' first")
        return 1

    try:
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)

        # Display staged information
        print("Staged Archive Information:")
        print(f"  Backup ID: {metadata['backup_id']}")
        print(f"  Created: {metadata['created_at']}")
        print(f"  Staged: {metadata['staged_at']}")
        print(f"  Format Version: {metadata['format_version']}")
        print(f"  Schema Version: {metadata['schema_version']}")
        print(f"  Application Version: {metadata['application_version']}")

        print("\nData Groups Included:")
        groups = metadata['groups']
        for group_name, group_data in groups.items():
            if group_data.get('present'):
                print(f"  ✓ {group_name}")

        print("\nFiles to be Restored:")
        print(f"  Total files: {metadata['file_count']}")

        # List files in staging directory
        print("\nStaged Files:")
        for item in sorted(staging_path.rglob("*")):
            if item.is_file() and item.name != "staging_metadata.json":
                rel_path = item.relative_to(staging_path)
                size = item.stat().st_size
                print(f"  {rel_path} ({size:,} bytes)")

        print("\n" + "=" * 70)
        print("⚠️  WARNING: Restore will replace current data with this archive")
        print("=" * 70)

        print("\nTo proceed:")
        print(f"  lan-restore.py restore {backup_id}")

        return 0

    except Exception as e:
        print_error(f"Review failed: {e}")
        return 1


def cmd_restore(args):
    """Execute restore command (controlled switch with confirmation)."""
    print_header("Execute Restore Operation")

    # Check administrator privileges
    if not check_admin_privileges():
        print_error("Administrator privileges required for restore")
        print_info("Run as Administrator: Right-click → Run as administrator")
        return 1

    backup_id = args.backup_id
    operator = args.operator or getpass.getuser()

    # Verify staged archive exists
    staging_path = Path(f".private/restore-staging/{backup_id}")
    if not staging_path.exists():
        print_error(f"Staged archive not found: {backup_id}")
        print_info("Run 'lan-restore.py stage <archive>' first")
        return 1

    # Load metadata
    metadata_path = staging_path / "staging_metadata.json"
    with open(metadata_path, 'r') as f:
        metadata = json.load(f)

    # Display restore plan
    print("Restore Plan:")
    print(f"  Backup ID: {backup_id}")
    print(f"  Created: {metadata['created_at']}")
    print(f"  Operator: {operator}")

    print("\n" + "=" * 70)
    print("⚠️  CRITICAL: This operation will:")
    print("  1. Stop the LAN Dashboard service")
    print("  2. Replace current data with archived data")
    print("  3. Retire all device enrollments (fresh enrollment required)")
    print("  4. Update configuration to new data locations")
    print("  5. Archive original data for rollback")
    print("=" * 70)

    # Require explicit confirmation
    confirm = input("\nType 'RESTORE' to confirm (or anything else to cancel): ")

    if confirm != "RESTORE":
        print_info("Restore cancelled")
        return 0

    # Execute restore
    try:
        # TODO: Stop service (requires service management)
        print_info("Service stop/start not yet implemented")
        print_info("Manually stop service before proceeding")

        # Execute switch
        print_info("Executing data switch...")
        switch_service = RestoreSwitchService()

        switch_result = switch_service.execute_switch(
            staging_path=staging_path,
            backup_id=backup_id,
            operator=operator
        )

        if switch_result.success:
            print_success("Data switch completed")

            # Reconcile devices
            print_info("Reconciling device enrollments...")
            device_service = DeviceReconciliationService()
            device_result = device_service.reconcile_devices_after_restore()

            print(f"  Enrollments retired: {device_result.enrollments_retired}")
            print(f"  Pairing codes cancelled: {device_result.pairing_codes_cancelled}")

            # Display instructions
            print("\nRestore Instructions:")
            for instruction in switch_result.instructions:
                print(f"  • {instruction}")

            if switch_result.warnings:
                print("\nWarnings:")
                for warning in switch_result.warnings:
                    print(f"  ⚠️  {warning}")

            print_success("Restore completed successfully")
            print_info("Manually start service to complete restore")

            return 0
        else:
            print_error("Restore failed")
            return 1

    except Exception as e:
        print_error(f"Restore failed: {e}")
        print_warning("Use 'lan-restore.py rollback' to restore original state")
        return 1


def cmd_rollback(args):
    """Execute rollback command (restore original state)."""
    print_header("Rollback to Original State")

    # Check administrator privileges
    if not check_admin_privileges():
        print_error("Administrator privileges required for rollback")
        return 1

    # Execute rollback
    print_info("Executing rollback...")
    rollback_service = RestoreRollbackService()

    try:
        result = rollback_service.execute_rollback(
            preserve_failed_staging=args.preserve_staging
        )

        if result.success:
            print_success("Rollback completed successfully")

            print("\nRollback Summary:")
            print(f"  Configuration restored: {result.config_restored}")
            print(f"  Data restored: {result.data_restored}")
            print(f"  Staging removed: {result.staging_removed}")

            if result.warnings:
                print("\nWarnings:")
                for warning in result.warnings:
                    print(f"  ⚠️  {warning}")

            if result.preserved_journal_path:
                print(f"\nRecovery journal preserved: {result.preserved_journal_path}")

            print_info("Manually start service to complete rollback")

            return 0
        else:
            print_error("Rollback failed")
            return 1

    except Exception as e:
        print_error(f"Rollback failed: {e}")
        return 1


def cmd_status(args):
    """Execute status command (show restore/rollback status)."""
    print_header("Restore Status")

    # Check for pending rollback
    rollback_service = RestoreRollbackService()
    rollback_status = rollback_service.get_rollback_status()

    if rollback_status:
        print("Pending Recovery Journal:")
        print(f"  Journal ID: {rollback_status['journal_id']}")
        print(f"  Created: {rollback_status['created_at']}")
        print(f"  Operator: {rollback_status['operator']}")
        print(f"  Backup ID: {rollback_status['backup_id']}")
        print(f"  Restore Completed: {rollback_status['restore_completed']}")
        print(f"  Rollback Data Available: {rollback_status['rollback_data_available']}")

        print_warning("Recovery journal exists - restore may be incomplete")
        print_info("Use 'lan-restore.py rollback' if restore failed")
    else:
        print_info("No pending recovery journal")

    # List staged archives
    stage_service = RestoreStageService()
    staged = stage_service.list_staged_archives()

    if staged:
        print("\nStaged Archives:")
        for archive in staged:
            print(f"  • {archive['backup_id']} (staged {archive['staged_at']})")
    else:
        print("\nNo staged archives")

    return 0


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="LAN Dashboard Restore Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Check command
    parser_check = subparsers.add_parser('check', help='Validate archive (read-only)')
    parser_check.add_argument('archive', help='Path to backup archive file')
    parser_check.add_argument('--password', help='Decryption password')

    # Stage command
    parser_stage = subparsers.add_parser('stage', help='Extract archive to staging')
    parser_stage.add_argument('archive', help='Path to backup archive file')
    parser_stage.add_argument('--password', help='Decryption password')
    parser_stage.add_argument('--force', action='store_true', help='Overwrite existing staging')

    # Review command
    parser_review = subparsers.add_parser('review', help='Review staged restore')
    parser_review.add_argument('backup_id', help='Backup ID to review')

    # Restore command
    parser_restore = subparsers.add_parser('restore', help='Execute restore (requires confirmation)')
    parser_restore.add_argument('backup_id', help='Backup ID to restore')
    parser_restore.add_argument('--operator', help='Operator name')

    # Rollback command
    parser_rollback = subparsers.add_parser('rollback', help='Rollback to original state')
    parser_rollback.add_argument('--preserve-staging', action='store_true',
                                help='Preserve failed staging for investigation')

    # Status command
    parser_status = subparsers.add_parser('status', help='Show restore status')

    # Parse arguments
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Execute command
    command_map = {
        'check': cmd_check,
        'stage': cmd_stage,
        'review': cmd_review,
        'restore': cmd_restore,
        'rollback': cmd_rollback,
        'status': cmd_status
    }

    return command_map[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
