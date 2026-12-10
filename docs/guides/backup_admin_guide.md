# Backup System Administrator Guide

**Version:** 1.0  
**Last Updated:** 10 December 2026  
**For:** System administrators performing restore and disaster recovery operations

---

## Overview

This guide covers advanced backup operations including restore procedures, rollback, disaster recovery, and system maintenance. These operations require elevated privileges and can affect system availability.

**⚠️ WARNING:** Restore operations replace current data. Always create a safety backup before restoring and verify restoration success before discarding old data.

---

## Table of Contents

1. [Restore Procedures](#restore-procedures)
2. [Rollback Procedures](#rollback-procedures)
3. [Device Reconciliation](#device-reconciliation)
4. [Disaster Recovery](#disaster-recovery)
5. [System Maintenance](#system-maintenance)
6. [Advanced Operations](#advanced-operations)

---

## Restore Procedures

### Pre-Restore Checklist

Before initiating any restore:

- [ ] **Create safety backup** of current state
- [ ] **Document current system state** (versions, configurations, recent changes)
- [ ] **Notify all users** of planned downtime
- [ ] **Verify backup archive** integrity with restore check tool
- [ ] **Confirm backup password** available
- [ ] **Schedule maintenance window** (allow 1-2 hours)
- [ ] **Coordinate with stakeholders** (users, management)
- [ ] **Have rollback plan ready** in case of issues

### Restore Check (Validation)

**Purpose:** Validate backup archive without extracting files.

**Tool:** `backup-restore-check.exe`

**Usage:**
```cmd
cd C:\LAN\Dashboard\tools
backup-restore-check.exe "path\to\backup.lanbackup"
```

**Interactive prompts:**
- Enter backup password when prompted
- Password is hidden during entry
- Tool validates archive and displays results

**Expected output:**
```
Archive validation: PASSED
Archive date: 2026-12-01 17:00:00
File count: 142
Total size: 487 MB
Encryption: AES-256-GCM
Integrity: Verified
```

**If validation fails:**
- Try different password if unsure
- Check archive file not corrupted (compare size/checksum)
- Select different backup archive
- Do NOT proceed with restore if validation fails

### Staged Restore Workflow

**Overview:** Restore consists of 4 phases:
1. **Stage** - Extract to staging directory
2. **Review** - Examine staged files before commit
3. **Switch** - Replace current files atomically
4. **Verify** - Confirm system operational

#### Phase 1: Stage

**Tool:** `backup-restore.exe stage`

```cmd
backup-restore.exe stage "path\to\backup.lanbackup" --staging-dir=".private\.restore-staging"
```

**What happens:**
1. Windows service stops
2. Database connections close
3. Archive extracted to staging directory
4. Files verified against archive manifest
5. Service remains stopped (do not restart yet)

**Staging directory:** `.private\.restore-staging\`
- Contains all files from backup
- Safe to review without affecting live system
- Automatically cleaned if restore aborted

**Validation checks during staging:**
- File count matches archive manifest
- Checksums validate for each file
- Database schemas valid
- No corruption detected

#### Phase 2: Review

**Manually review staged files** before committing:

```cmd
dir .private\.restore-staging
```

**Review checklist:**
- [ ] All expected databases present (identity.db, outreach.db, documents.db)
- [ ] Configuration files present (config.toml)
- [ ] Document files present if applicable
- [ ] File sizes reasonable
- [ ] Timestamps match backup date

**Compare with current system:**
```cmd
fc .private\.restore-staging\identity.db .private\identity.db
# (Files will differ - just verify both exist and are readable)
```

**Decision point:**
- **Proceed:** Continue to Phase 3 (Switch)
- **Abort:** Run `backup-restore.exe abort` to cleanup and restart service

#### Phase 3: Switch

**Tool:** `backup-restore.exe switch`

```cmd
backup-restore.exe switch
```

**What happens (atomic operation):**
1. Current files moved to `.backup\` (rollback location)
2. Staged files moved to production locations
3. File permissions set correctly
4. Windows service started
5. Health check performed

**If switch fails:**
- Automatic rollback triggered
- Previous files restored from `.backup\`
- Service restarted
- Error logged

**Expected output:**
```
Backing up current files... DONE
Switching to restored files... DONE
Starting service... DONE
Health check... PASSED
Restore complete.
```

#### Phase 4: Verify

**Immediately after switch, verify:**

1. **Service running:**
   ```cmd
   sc query LANDashboard
   ```
   Status should be "RUNNING"

2. **HTTPS accessible:**
   ```
   Open https://localhost:8443
   Should load login page
   ```

3. **Login works:**
   - Use administrator credentials
   - Should reach dashboard

4. **Data present:**
   - Check Reports tab
   - Verify data displays
   - Verify data matches backup date

5. **Functionality works:**
   - Navigate between tabs
   - Run a simple report
   - Verify no errors in browser console

**Post-verification:**
- Document verification results
- Notify users system is restored
- Monitor for issues over next few hours
- Create new backup of restored state

### Common Restore Scenarios

#### Scenario 1: Restore Last Night's Backup

**Use case:** Data corruption discovered today, need yesterday's data.

**Steps:**
1. Create safety backup
2. Identify yesterday's backup in catalog
3. Run restore check
4. Notify users of downtime (30 minutes)
5. Stage restore
6. Review staged files
7. Switch to restored files
8. Verify system operational
9. Document action

#### Scenario 2: Restore Week-Old Backup

**Use case:** Need to recover state from one week ago.

**Steps:**
1. Create safety backup
2. Identify target backup (1 week old)
3. Run restore check
4. **Important:** Review device reconciliation report
   - Devices created in past week will be retired
   - Users must re-enroll those devices
5. Notify users of downtime and device re-enrollment
6. Stage restore
7. Review staged files
8. Switch to restored files
9. Verify system operational
10. Handle device reconciliation
11. Document action and affected devices

#### Scenario 3: Restore from Different Machine

**Use case:** Disaster recovery to new hardware.

**Requirements:**
- Recovery password (not DPAPI-protected password)
- Backup archive file
- Fresh Windows Server installation
- Dashboard application installed

**Steps:**
1. Install Windows Server
2. Install Dashboard application
3. Run `backup-restore.exe --recovery-mode`
4. Enter recovery password when prompted
5. Select backup archive
6. Restore completes to new machine
7. Verify functionality
8. Configure new backup password (DPAPI protection)

---

## Rollback Procedures

### When to Rollback

Rollback restores the state before most recent restore operation.

**Triggers for rollback:**
- Restored data incorrect
- Application errors after restore
- Users report data issues
- Functionality broken

**Limitations:**
- Only available immediately after restore
- Changes made after restore will be lost
- Cannot rollback if `.backup\` directory removed

### Rollback Execution

**Tool:** `backup-rollback.exe`

```cmd
backup-rollback.exe
```

**Interactive prompts:**
```
WARNING: Rollback will restore previous state.
Any changes since restore will be LOST.
Continue? (yes/no):
```

**What happens:**
1. Service stops
2. Current (restored) files backed up to `.rollback\`
3. Files from `.backup\` restored to production
4. Service restarts
5. Health check performed

**Verification after rollback:**
- Same as restore verification
- System should be in pre-restore state
- Document rollback reason

### Rollback Limitations

⚠️ **Data Loss Warning:**
- Any data entered after restore is LOST
- User changes lost
- New records lost
- Configuration changes lost

**Best practice:** Only rollback if restoration clearly incorrect and minimal time elapsed since restore.

---

## Device Reconciliation

### What is Device Reconciliation?

When restoring an older backup, mobile devices enrolled after the backup date become invalid. The system retires these devices to prevent data inconsistencies.

### Identifying Affected Devices

**Before restore, run reconciliation report:**

```cmd
backup-restore.exe reconcile-report "path\to\backup.lanbackup"
```

**Output example:**
```
Backup date: 2026-11-20 17:00:00
Current date: 2026-12-10 10:30:00

Devices to be retired:
- Device ID: d7f3a2b4... (enrolled 2026-11-25) - Worker: John Doe
- Device ID: 9c82e1f6... (enrolled 2026-12-01) - Worker: Jane Smith
Total: 2 devices will be retired
```

### Communicating with Users

**Before restore, notify affected users:**

> "System restore scheduled for [DATE] at [TIME]. Your mobile device will need to be re-enrolled after restoration. Please contact administrator after system is restored to re-enroll your device."

### Post-Restore Device Re-Enrollment

**After restore, affected users must:**

1. Open Outreach mobile app
2. Attempt to sync (will fail with 401 error)
3. Contact administrator for new QR code
4. Scan new QR code to re-enroll
5. Sync successfully

**Administrator steps for re-enrollment:**
1. Navigate to Outreach > Devices
2. Find retired device
3. Click "Re-enroll"
4. Generate new QR code
5. Provide to user
6. Verify successful enrollment

---

## Disaster Recovery

### Scenario: Complete System Failure

**Situation:** Server hardware failure, need to restore to new machine.

**Prerequisites:**
- Backup archive files (from off-computer storage)
- Recovery password
- Dashboard installation media
- Windows Server license

**Recovery Steps:**

1. **Prepare new server:**
   - Install Windows Server
   - Configure network
   - Install required dependencies (Python, etc.)
   - Apply Windows updates

2. **Install Dashboard:**
   - Run installer: `LANDashboard-Setup.exe`
   - Select installation directory
   - Configure service account
   - Do NOT start service yet

3. **Restore from backup:**
   ```cmd
   cd C:\LAN\Dashboard
   backup-restore.exe --recovery-mode
   ```

4. **Enter recovery password:**
   - Use recovery password (not DPAPI password from old machine)
   - DPAPI password will not work on new machine

5. **Select backup archive:**
   - Point to backup file location
   - Latest backup recommended
   - Restoration begins automatically

6. **Verify restoration:**
   - Service should auto-start
   - Open https://localhost:8443
   - Login and verify data
   - Test functionality

7. **Configure new backups:**
   - Setup new DPAPI backup password
   - Configure schedule
   - Create first backup on new machine

8. **Document recovery:**
   - Recovery date/time
   - Backup used
   - Verification results
   - Any issues encountered

### Recovery Password vs DPAPI Password

**DPAPI Password (normal operation):**
- Protected by Windows DPAPI
- Machine and user-bound
- Cannot be used on different machine
- Automatically retrieved by application

**Recovery Password (disaster recovery):**
- Portable across machines
- Stored securely offline
- Entered manually during recovery
- Must be known by administrators

**Important:** Ensure recovery password is documented and stored securely offline.

---

## System Maintenance

### Backup Storage Management

**Location:** Configured in backup settings (default: `.private\backups\`)

**Monitoring:**
- Check disk space weekly
- Expect ~500 MB per backup
- 28 backups = ~14 GB
- Alert if free space < 20 GB

**Manual cleanup (if needed):**
```cmd
# View backup sizes
dir .private\backups\ /s

# Delete specific old backup (if retention not working)
# WARNING: Only delete if you understand implications
del .private\backups\backup-2026-01-15.lanbackup
```

### Catalog Database Maintenance

**Location:** `.private\backup-catalog.db`

**Health check:**
```cmd
backup-catalog.exe verify
```

**Rebuild catalog from archives:**
```cmd
backup-catalog.exe rebuild
```

**Export catalog for analysis:**
```cmd
backup-catalog.exe export --output=catalog-export.json
```

### Archive Verification

**Periodic verification recommended:**
- Monthly: Verify 3 random archives
- Quarterly: Perform test restore to separate environment
- Annually: Full disaster recovery drill

**Verification procedure:**
```cmd
backup-restore-check.exe "path\to\archive.lanbackup"
```

---

## Advanced Operations

### Off-Schedule Backup

Create backup outside normal schedule:

```cmd
backup-trigger.exe --manual
```

### Modify Retention Policy

**Warning:** Requires configuration file edit.

Edit `.private\backup-config.toml`:
```toml
[retention]
daily_keep = 14
weekly_keep = 8
monthly_keep = 6
```

### Export Backup Archive

To copy backup off-computer:

1. Identify archive: `.private\backups\backup-YYYY-MM-DD.lanbackup`
2. Copy to external drive or network location
3. Verify copy integrity (compare file size)
4. Store securely with recovery password
5. Document storage location

### Backup Encryption Re-Key

To change backup password:

1. Navigate to Backups dialog
2. Click "Change Password"
3. Enter current password
4. Enter new password
5. Confirm new password

**Note:** Old backups remain encrypted with old password. Keep old password documented until old backups expire from retention.

---

## Support Escalation

For issues beyond this guide:

1. Review Troubleshooting Guide
2. Check application logs: `.private\logs\backup.log`
3. Check Windows Event Log: Application > LANDashboard
4. Document exact error messages
5. Note steps taken
6. Contact technical support with documentation

---

## Critical Reminders

- ✅ Always create safety backup before restore
- ✅ Verify restoration success before deleting old data
- ✅ Document all restore operations
- ✅ Test restore procedure quarterly
- ✅ Keep recovery password secure and accessible
- ✅ Maintain off-computer backup copies
- ❌ Never restore without testing archive first
- ❌ Never delete `.backup\` directory until restore verified
- ❌ Never lose recovery password (unrecoverable)
