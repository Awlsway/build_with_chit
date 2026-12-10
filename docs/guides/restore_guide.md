# LAN Dashboard Restore Operator Guide

**Version:** 1.0  
**Last Updated:** December 2026  
**Audience:** System Administrators, Database Administrators

---

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Safety and Risk Management](#safety-and-risk-management)
4. [Restore Process Overview](#restore-process-overview)
5. [Step-by-Step Restore Procedures](#step-by-step-restore-procedures)
6. [Rollback Procedures](#rollback-procedures)
7. [Post-Restore Verification](#post-restore-verification)
8. [Troubleshooting](#troubleshooting)
9. [Appendix: Command Reference](#appendix-command-reference)

---

## Overview

This guide provides comprehensive procedures for restoring the LAN Dashboard from encrypted backup archives. Restore operations are safety-critical and require careful execution following the documented procedures.

### When to Restore

Restore operations are needed when:
- Recovering from data corruption or loss
- Migrating to a new server
- Testing disaster recovery procedures
- Rolling back to a known-good state after failed updates
- Investigating historical data for audit purposes

### Restore Philosophy

The LAN Dashboard restore system is designed with multiple safety layers:

1. **Read-Only Validation** - Archives can be checked without touching live data
2. **Staged Extraction** - Archives are extracted to separate directories before switching
3. **Recovery Journal** - Every restore step is recorded for rollback
4. **Original Data Preservation** - Original data is archived before replacement
5. **Device Security** - All device credentials are retired after restore

---

## Prerequisites

### Administrator Access

**CRITICAL:** Restore operations require Windows Administrator privileges. Right-click Command Prompt and select "Run as administrator" before proceeding.

### Required Information

Before starting a restore, gather:

- **Archive file location** - Full path to the `.enc` backup archive
- **Decryption password** - The password used when the backup was created
- **Operator name** - Your name or ID for audit trail
- **Maintenance window** - Scheduled downtime (minimum 30 minutes)

### Service Dependencies

Identify services and applications that depend on the LAN Dashboard:
- Mobile applications with active sessions
- Scheduled report generation jobs
- Integration endpoints that query the API
- Monitoring systems expecting health checks

Notify stakeholders before beginning the restore.

### Backup Current State

**IMPORTANT:** Before restoring, create a fresh backup of the current system state. This provides an additional rollback option if the restore encounters unexpected issues.

```powershell
# Create current-state backup before restore
python backend/scripts/lan-backup.py create --priority high --reason "Pre-restore safety backup"
```

---

## Safety and Risk Management

### Understanding the Risks

Restore operations carry inherent risks:

**Data Loss Risk:**
- Current data newer than the archive will be replaced
- Uncommitted transactions will be lost
- Device enrollments will be invalidated

**Service Disruption:**
- Dashboard will be unavailable during restore (15-30 minutes typical)
- Mobile devices will need fresh enrollment
- API consumers will experience downtime

**Configuration Risk:**
- Restored configuration may not match current environment
- File paths may need adjustment for new server location
- Network settings may require reconfiguration

### Mitigation Strategies

The restore system implements multiple safety measures:

1. **Check Mode** - Validate archives without making changes
2. **Staging** - Extract and inspect before committing
3. **Confirmation Required** - Explicit operator confirmation before destructive operations
4. **Recovery Journal** - Automatic tracking of all changes for rollback
5. **Rollback Capability** - Return to original state if restore fails

---

## Restore Process Overview

The complete restore process consists of five phases:

```
1. Check (5 min)      → Validate archive integrity and compatibility
2. Stage (10 min)     → Extract archive to separate directory
3. Review (5 min)     → Inspect staged data and confirm restore plan
4. Restore (10 min)   → Stop service, switch data, retire devices
5. Verify (10 min)    → Validate restored system and resume service
```

### Decision Points

At each phase, operators make critical decisions:

- **After Check:** Is the archive valid and compatible?
- **After Stage:** Does the staged data match expectations?
- **Before Restore:** Confirm maintenance window and stakeholder notification
- **After Restore:** Verify system integrity before declaring success

---

## Step-by-Step Restore Procedures

### Phase 1: Check Archive (Read-Only)

Validate the backup archive without touching live system state.

**Purpose:** Verify archive integrity, password correctness, and compatibility before proceeding.

**Procedure:**

```powershell
# Navigate to application directory
cd D:\LAN2

# Check archive validity (read-only, safe to run)
python backend/scripts/lan-restore.py check "C:\Backups\lan-dashboard-20261201.enc"
```

**What to Review:**

- **Valid:** Archive passes all validation checks
- **Errors:** Any error messages indicate archive corruption or incompatibility
- **Warnings:** Compatibility warnings about version differences
- **Archive Information:**
  - Backup ID and creation timestamp
  - Format and schema versions
  - Application version
  - Data groups included (MIS, LMIS, Accounts, etc.)
  - File count and total size

**Decision:** Only proceed if validation shows "Valid: True" and no critical errors.

**If Validation Fails:**
- Verify correct password
- Check archive file integrity (compare checksum if available)
- Try alternate backup archive
- Contact backup administrator

### Phase 2: Stage Archive

Extract the archive to a separate staging directory without touching live data.

**Purpose:** Prepare the restore data and perform final inspection before committing.

**Procedure:**

```powershell
# Stage the archive (extracts to .private/restore-staging/)
python backend/scripts/lan-restore.py stage "C:\Backups\lan-dashboard-20261201.enc"

# If password prompt appears, enter the decryption password
# Password: ****************
```

**What Happens:**
1. Archive is decrypted and validated
2. Files extracted to `.private/restore-staging/<backup-id>/`
3. Checksums verified for all files
4. Staging metadata saved

**Expected Output:**
```
Archive staged successfully
Staging location: .private/restore-staging/backup-20261201-abc123
Backup ID: backup-20261201-abc123
Files extracted: 7

Next steps:
  1. Review staged changes: lan-restore.py review backup-20261201-abc123
  2. Execute restore: lan-restore.py restore backup-20261201-abc123
```

**What to Review:**
- All expected files extracted successfully
- No warnings about disk space or checksum mismatches
- Staging location accessible

### Phase 3: Review Staged Data

Inspect the staged data before committing to the restore.

**Purpose:** Final verification that staged data matches expectations.

**Procedure:**

```powershell
# Review staged archive
python backend/scripts/lan-restore.py review backup-20261201-abc123
```

**What to Review:**

**Archive Information:**
- Backup ID and creation date match expectations
- Application and schema versions compatible
- Data groups align with restore objectives

**Staged Files:**
- File count matches expected (typically 5-10 files)
- File sizes reasonable (accounts DB: ~1-10 MB, MIS/LMIS: ~50-500 MB)
- Directory structure matches expected layout:
  ```
  accounts/
    users.db
    sessions.db
  audit/
    events.db
  mis/
    current.accdb
  lmis/
    current.accdb
  documents/
    metadata.db
    files/...
  ```

**Critical Review Questions:**
1. Is this the correct backup archive for your restore objective?
2. Does the creation date align with the desired restore point?
3. Are all required data groups present?
4. Do file sizes match expectations (not suspiciously small)?

**Decision:** Only proceed if all review criteria are satisfied.

### Phase 4: Execute Restore

Perform the controlled data switch with safety mechanisms engaged.

**Purpose:** Replace current data with archived data while preserving rollback capability.

**Prerequisites:**
- Administrator privileges confirmed
- Maintenance window active
- Stakeholders notified
- Current state backup completed (recommended)

**Procedure:**

```powershell
# Stop the LAN Dashboard service
sc stop "LAN Dashboard"

# Wait for service to fully stop (check status)
sc query "LAN Dashboard"
# Confirm: STATE = STOPPED

# Execute restore with explicit operator identification
python backend/scripts/lan-restore.py restore backup-20261201-abc123 --operator "John.Smith"

# Confirmation prompt will appear:
# Type 'RESTORE' to confirm (or anything else to cancel): RESTORE
```

**What Happens:**

1. **Recovery Journal Created** - Current state captured
2. **Original Data Archived** - Copied to `.private/restore-rollback/`
3. **Configuration Updated** - Paths updated to point to staged data
4. **Device Credentials Retired** - All active enrollments invalidated
5. **Backup Password Preserved** - Existing password remains valid
6. **Journal Marked Complete** - Restore operation logged

**Expected Output:**
```
Data switch completed
  Enrollments retired: 15
  Pairing codes cancelled: 3

Restore completed successfully

Restore Instructions:
  • Start service to complete restore
  • Verify system functionality
  • Mobile devices require fresh enrollment
```

**Service Management:**

```powershell
# Start the service with restored data
sc start "LAN Dashboard"

# Verify service started successfully
sc query "LAN Dashboard"
# Confirm: STATE = RUNNING
```

**Critical Note:** Service must be fully stopped before executing restore. Running processes can cause data corruption.

### Phase 5: Post-Restore Verification

Verify the restored system before declaring success.

**Purpose:** Confirm system integrity and functionality after restore.

**Verification Checklist:**

**1. Service Health**
```powershell
# Check service status
sc query "LAN Dashboard"

# Check Windows Event Log for errors
eventvwr
# Navigate to: Windows Logs → Application
# Filter: Source = "LAN Dashboard"
```

**2. API Connectivity**
```powershell
# Test API health endpoint
curl https://localhost:8443/api/health
# Expected: {"status": "healthy"}

# Test authentication (create test session)
# Use web interface or API client
```

**3. Data Integrity**
- Log in with admin account from archive
- Verify MIS/LMIS data loads correctly
- Check clinical indicators display properly
- Confirm documents accessible (if restored)

**4. Configuration Validation**
```powershell
# Verify config paths
python -c "import toml; print(toml.load('config.toml'))"
# Check that paths point to correct restored data locations
```

**5. Device Status**
```powershell
# Verify devices retired
curl https://localhost:8443/api/devices/status
# Expected: All previous devices in "retired" status
```

**Success Criteria:**

- ✅ Service running without errors
- ✅ API responses return expected data
- ✅ Admin login successful
- ✅ MIS/LMIS data loads correctly
- ✅ No unexpected errors in logs
- ✅ Configuration paths correct

**If Verification Fails:** See [Rollback Procedures](#rollback-procedures) below.

---

## Rollback Procedures

If the restore encounters problems or verification fails, rollback returns the system to its original pre-restore state.

### When to Rollback

Rollback immediately if:
- Service fails to start after restore
- Data corruption detected
- Critical functionality missing
- Unexpected errors in logs
- Stakeholder requests cancellation

### Rollback Process

**Procedure:**

```powershell
# Stop the service
sc stop "LAN Dashboard"

# Execute rollback
python backend/scripts/lan-restore.py rollback

# Review rollback summary
# Confirm: Configuration restored, Data restored

# Start service with original data
sc start "LAN Dashboard"

# Verify service health
sc query "LAN Dashboard"
```

**What Happens:**

1. **Original Configuration Restored** - Config.toml reverted
2. **Original Data Restored** - Data copied back from rollback archive
3. **Staged Data Preserved** - Failed staging kept for investigation (by default)
4. **Recovery Journal Archived** - Journal preserved as evidence

**Expected Output:**
```
Rollback completed successfully

Rollback Summary:
  Configuration restored: True
  Data restored: True
  Staging removed: False

Failed staging preserved at: .private/restore-staging/backup-20261201-abc123_failed
Recovery journal preserved: .private/rollback-evidence/journal_xyz_20261201_143022.json

Manually start service to complete rollback
```

### Post-Rollback Actions

1. **Verify Original System** - Confirm system returned to working state
2. **Investigate Root Cause** - Review preserved journal and staging
3. **Document Incident** - Record what went wrong and why rollback was needed
4. **Plan Corrective Action** - Address root cause before retry

### Preserving Failed State

By default, rollback preserves the failed staging directory for investigation. To remove it:

```powershell
# Rollback and remove failed staging
python backend/scripts/lan-restore.py rollback --no-preserve-staging
```

---

## Post-Restore Operations

### Device Re-Enrollment

All mobile devices require fresh enrollment after restore:

**Operator Actions:**
1. Generate new pairing codes
2. Distribute codes to field staff
3. Instruct staff to complete enrollment process

**User Actions:**
1. Open LAN Dashboard mobile app
2. Enter new pairing code
3. Complete enrollment flow
4. Verify data sync

### Fresh Backup

Create a fresh backup after successful restore verification:

```powershell
# Create post-restore backup
python backend/scripts/lan-backup.py create --reason "Post-restore verification"
```

### Monitoring

Monitor system closely for 24-48 hours post-restore:
- Watch for unexpected errors
- Monitor performance metrics
- Track user feedback
- Verify scheduled jobs execute

---

## Troubleshooting

### Common Issues

**Issue: "Archive validation failed: Invalid magic header"**
- **Cause:** File corrupted or not a backup archive
- **Solution:** Verify file integrity, obtain fresh copy from backup storage

**Issue: "Decryption failed: Incorrect password"**
- **Cause:** Wrong password or password keyring issue
- **Solution:** Verify password with backup administrator, check password manager

**Issue: "Insufficient disk space"**
- **Cause:** Not enough space for staging
- **Solution:** Free disk space, clean old staging directories, use different drive

**Issue: "Service fails to start after restore"**
- **Cause:** Database corruption, configuration error, or file permission issue
- **Solution:** Check Windows Event Log, verify file permissions, execute rollback

**Issue: "Device credentials not retired"**
- **Cause:** Outreach database not in archive or reconciliation failed
- **Solution:** Manual reconciliation via API, check logs for errors

### Diagnostic Commands

```powershell
# Check restore status
python backend/scripts/lan-restore.py status

# List staged archives
# (Shows all currently staged archives ready for restore)

# Check recovery journal
# (Shows if rollback is available)

# View service logs
Get-Content -Tail 50 .private/logs/lan-dashboard.log

# Check disk space
Get-PSDrive C | Select-Object Used,Free
```

### Getting Help

If issues persist:
1. Review recovery journal: `.private/restore-journal.json`
2. Check Windows Event Log: Application → LAN Dashboard
3. Examine service logs: `.private/logs/`
4. Contact system administrator with diagnostic information

---

## Appendix: Command Reference

### Complete Command List

```powershell
# Validation (read-only, safe)
lan-restore.py check <archive> [--password PASSWORD]

# Staging (safe, no live data touched)
lan-restore.py stage <archive> [--password PASSWORD] [--force]

# Review (read-only)
lan-restore.py review <backup-id>

# Restore (requires confirmation, creates recovery journal)
lan-restore.py restore <backup-id> [--operator NAME]

# Rollback (requires confirmation, uses recovery journal)
lan-restore.py rollback [--no-preserve-staging]

# Status (read-only)
lan-restore.py status
```

### Exit Codes

- **0** - Success
- **1** - Error (see error message)
- **2** - Validation failed

### Password Handling

The restore tool accepts passwords in three ways (priority order):

1. **Command-line:** `--password "mypassword"` (not recommended, visible in process list)
2. **Configured password:** Reads from Windows Credential Manager (if set up)
3. **Interactive prompt:** Secure password entry (recommended)

---

## Document History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | December 2026 | Initial release for Phase 9 WP-09D |

---

## Related Documentation

- **Backup Admin Guide:** Complete backup system administration
- **Backup Operator Guide:** Day-to-day backup operations
- **Disaster Recovery Plan:** Organization-wide DR procedures
- **Security Operations:** Credential management and audit procedures

---

**END OF RESTORE OPERATOR GUIDE**
