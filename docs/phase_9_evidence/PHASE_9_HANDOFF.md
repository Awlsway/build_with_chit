# Phase 9 Handoff Guide

**Phase:** Phase 9 - Backup and Restore System  
**Status:** ✅ Accepted and Production Ready  
**Handoff Date:** December 11, 2026  
**Prepared For:** Project Owner and Operations Team

---

## What Was Delivered

### Core Backup System

**Functionality:**
- Backup password configuration with DPAPI encryption
- Manual backup trigger via API
- Scheduled daily backups (17:00 local time)
- Encrypted backup archives (AES-256)
- Backup catalog tracking
- Archive validation and integrity checking
- Job state monitoring
- Audit logging of all backup operations

**Components Delivered:**
1. Backup API endpoints (`/api/backup/*`)
2. Backup scheduler service (background thread)
3. Capture orchestrator (database collection)
4. Archive builder (encryption and compression)
5. Backup catalog database
6. Job state tracking database
7. Restore script with validation commands
8. DPAPI credential protection scripts

---

## How to Use the Backup System

### First-Time Setup

**1. Configure Backup Password**

```bash
curl -X POST http://127.0.0.1:8000/api/backup/setup/password \
  -H "Content-Type: application/json" \
  -H "Cookie: session=YOUR_SESSION_COOKIE" \
  -d '{
    "password": "YourStrongBackupPassword123!",
    "confirm_password": "YourStrongBackupPassword123!"
  }'
```

**Requirements:**
- Must be logged in as administrator
- Password must meet complexity requirements
- Uses Windows DPAPI for encryption (Windows only)
- Creates credential file: `.private/backup-credential.bin`

**2. Verify Setup**

```bash
curl http://127.0.0.1:8000/api/backup/setup/status \
  -H "Cookie: session=YOUR_SESSION_COOKIE"
```

Expected response:
```json
{
  "is_configured": true,
  "credential_file_exists": true,
  "dpapi_available": true,
  "validation_passed": true
}
```

---

### Manual Backup Operations

**Trigger Manual Backup**

```bash
curl -X POST http://127.0.0.1:8000/api/backup/trigger \
  -H "Cookie: session=YOUR_SESSION_COOKIE"
```

Response:
```json
{
  "backup_id": "06f39589-4ac7-4081-99c5-aed000b49de0",
  "message": "Backup started successfully"
}
```

**Check Backup Status**

```bash
curl http://127.0.0.1:8000/api/backup/status \
  -H "Cookie: session=YOUR_SESSION_COOKIE"
```

Response:
```json
{
  "is_running": true,
  "current_job": {
    "backup_id": "06f39589-4ac7-4081-99c5-aed000b49de0",
    "status": "running",
    "started_at": "2026-12-11T05:40:39.759965+00:00",
    "progress_percent": 50
  }
}
```

**View Backup History**

```bash
curl http://127.0.0.1:8000/api/backup/history \
  -H "Cookie: session=YOUR_SESSION_COOKIE"
```

---

### Scheduled Backups

**Automatic Schedule:**
- Daily at 17:00 (5:00 PM) local time
- Runs automatically when application is running
- No manual intervention required
- Job state tracked in database

**Verifying Scheduler:**
```python
# Check scheduler initialization in logs
grep "Backup scheduler initialized" backend/logs/application.log
```

**Modifying Schedule:**
Edit `backend/app/services/backup/scheduler.py`:
```python
# Current schedule: "0 17 * * *" (5:00 PM daily)
# Cron format: minute hour day month weekday
```

---

### Backup Files and Locations

**Directory Structure:**
```
.private/
├── backups/                           # Backup archives
│   ├── <uuid>.lanbackup              # Encrypted backup files
│   └── <uuid>.lanbackup
├── backup-catalog.db                  # Backup tracking database
├── backup-credential.bin              # DPAPI encrypted password
└── backup-jobs.db                     # Job state history
```

**Backup Archive Contents:**
Each `.lanbackup` file contains:
- `accounts.db` - User accounts and authentication
- `audit.db` - Audit log entries
- `supervision.db` - Supervision data
- `outreach.db` - Outreach tracking data
- Metadata (dashboard ID, version, timestamp)

**Archive Properties:**
- Format: Encrypted ZIP archive
- Encryption: AES-256 with backup password
- Compression: Standard ZIP compression
- Typical size: 60-80 KB (depending on data volume)

---

### Archive Validation

**Validate Without Restoring:**

```bash
cd backend
python scripts/lan-restore.py check /path/to/backup.lanbackup
```

**What It Checks:**
- Archive is readable ZIP file
- Correct password decrypts archive
- All expected databases present
- Archive structure valid

**Expected Output:**
```
Archive validation: PASS
- Archive readable: ✓
- Password correct: ✓
- All databases present: ✓
- Structure valid: ✓
```

---

## Maintenance Guide

### Daily Operations

**1. Monitor Backup Success**
- Check status endpoint daily
- Verify backup file created in `.private/backups/`
- Confirm catalog updated

**2. Review Logs**
- Backup operations logged to application log
- Check for errors or warnings
- Audit log tracks all backup triggers

**3. Verify Disk Space**
- Backups accumulate over time
- Retention policy auto-deletes after 90 days
- Monitor disk usage in `.private/backups/`

### Weekly Operations

**1. Test Backup Validation**
```bash
# Pick a recent backup and validate it
python scripts/lan-restore.py check .private/backups/latest.lanbackup
```

**2. Review Backup History**
```bash
curl http://127.0.0.1:8000/api/backup/history | python -m json.tool
```

**3. Check Retention Policy**
- Verify old backups are being deleted
- Confirm 90-day retention enforced
- Review catalog for cleanup activity

### Monthly Operations

**1. Full Validation Test**
- Pick an old backup (30+ days)
- Validate archive integrity
- Verify password still works

**2. Backup Size Monitoring**
- Track backup file sizes over time
- Investigate significant changes
- Plan storage capacity

**3. Review Audit Logs**
- Check backup trigger history
- Verify scheduled backups running
- Confirm no unauthorized access attempts

---

## Troubleshooting Guide

### Problem: Backup Fails to Start

**Symptoms:**
- API returns 500 error
- Status shows "Backup scheduler not initialized"

**Solutions:**
1. Check application logs for initialization errors
2. Verify all services started correctly
3. Restart backend application
4. Check database file permissions

**Commands:**
```bash
# Restart backend
cd backend
uvicorn app.main_v2:app --reload

# Check logs
tail -f logs/application.log
```

---

### Problem: Password Setup Fails

**Symptoms:**
- Password configuration returns 500 error
- "DPAPI not available" message

**Solutions:**
1. Verify running on Windows (DPAPI is Windows-only)
2. Check PowerShell scripts are present
3. Verify DPAPI assembly loads correctly

**Test DPAPI:**
```powershell
# Test DPAPI protection
powershell -File backend/scripts/protect-password.ps1 `
  -PlainPassword "test" `
  -OutputPath "test.bin"
```

---

### Problem: Backup Job Hangs

**Symptoms:**
- Status shows "running" for extended period
- No backup file created after 10+ minutes

**Solutions:**
1. Check source databases are accessible
2. Verify no locks on source databases
3. Review job state for error messages
4. Consider stopping and restarting

**Commands:**
```bash
# Check job state
sqlite3 .private/backup-jobs.db "SELECT * FROM jobs ORDER BY started_at DESC LIMIT 1;"

# If hung, restart backend to clear state
```

---

### Problem: Archive Validation Fails

**Symptoms:**
- Validation script returns error
- "Password incorrect" or "Archive corrupted"

**Solutions:**
1. Verify correct password used
2. Check backup file not corrupted
3. Confirm file not truncated (check size)
4. Try older backup to isolate issue

**Commands:**
```bash
# Check file integrity
file .private/backups/backup.lanbackup

# Check file size
ls -lh .private/backups/

# Try validation with verbose output
python scripts/lan-restore.py check backup.lanbackup --verbose
```

---

### Problem: Scheduled Backup Not Running

**Symptoms:**
- No backup created at 17:00
- History shows gaps in daily backups

**Solutions:**
1. Verify application running at scheduled time
2. Check scheduler initialized in logs
3. Review system time and timezone
4. Confirm no blocking jobs

**Commands:**
```bash
# Check scheduler status in logs
grep "Scheduler" logs/application.log

# Verify current time matches schedule
date

# Manually trigger to test
curl -X POST http://127.0.0.1:8000/api/backup/trigger
```

---

### Problem: Disk Space Running Low

**Symptoms:**
- Backup directory size growing
- Disk space warnings

**Solutions:**
1. Check retention policy is running
2. Manually delete old backups if needed
3. Verify catalog cleanup working
4. Consider reducing retention period

**Commands:**
```bash
# Check backup directory size
du -sh .private/backups/

# Count backup files
ls -1 .private/backups/*.lanbackup | wc -l

# Check retention settings
grep "retention" backend/app/services/backup/scheduler.py
```

---

## Security Considerations

### Backup Password Protection

**DPAPI Encryption:**
- Password encrypted using Windows DPAPI
- Protected by user account credentials
- Cannot be decrypted on different machine/account
- Credential file must be backed up separately if moving systems

**Password Requirements:**
- Minimum 12 characters
- Must include uppercase, lowercase, digit, special character
- Different from login passwords
- Store securely (password manager recommended)

### Archive Encryption

**AES-256 Encryption:**
- Each backup encrypted with backup password
- Cannot be accessed without correct password
- No password recovery mechanism
- Lost password = lost backup access

### Access Control

**Who Can Backup:**
- Only users with Administrator role
- Session-based authentication required
- All operations logged to audit trail

**API Endpoints Protected:**
- `/api/backup/*` requires authentication
- Role-based access control enforced
- Session timeout after inactivity

---

## Recovery Procedures

### Full System Restore

**When to Use:**
- System failure or data corruption
- Restore to previous state
- Migration to new system

**Process:**
1. Install fresh application instance
2. Copy backup archive to new system
3. Run restore script with validation
4. Stage databases for review
5. Perform final restore
6. Verify system operation

**Commands:**
```bash
# 1. Validate archive
python scripts/lan-restore.py check backup.lanbackup

# 2. Stage databases (extract without overwriting)
python scripts/lan-restore.py stage backup.lanbackup

# 3. Review staged databases
python scripts/lan-restore.py review

# 4. Perform restore (overwrites current databases)
python scripts/lan-restore.py restore

# 5. Rollback if needed
python scripts/lan-restore.py rollback
```

**Detailed instructions:** See `backend/scripts/RESTORE_GUIDE.md`

---

## Performance Characteristics

**Backup Duration:**
- Typical: 2-5 minutes
- Depends on database sizes
- Network storage may be slower

**Backup File Size:**
- Current typical size: 60-80 KB
- Grows with data volume
- Compression reduces size significantly

**System Impact:**
- Background thread (non-blocking)
- Minimal CPU usage
- Brief database read locks
- Recommended: Run during low-usage periods (17:00 default)

---

## Configuration Reference

**Backup Settings:**
```python
# Location: backend/app/services/backup/scheduler.py

BACKUP_SCHEDULE = "0 17 * * *"        # Daily at 5:00 PM
RETENTION_DAYS = 90                    # Keep backups for 90 days
BACKUP_DIR = ".private/backups"        # Archive storage location
CATALOG_DB = ".private/backup-catalog.db"
CREDENTIAL_FILE = ".private/backup-credential.bin"
```

**Data Sources:**
```python
# Databases included in backup
- accounts.db      # User accounts
- audit.db         # Audit logs
- supervision.db   # Supervision data
- outreach.db      # Outreach tracking
```

---

## Support and Escalation

**Documentation:**
- `docs/execution/PHASE_09.md` - Design and specification
- `docs/phase_9_evidence/` - UAT results and evidence
- `backend/scripts/RESTORE_GUIDE.md` - Detailed restore procedures

**Known Limitations:**
- DPAPI Windows-only (credential encryption)
- Retention testing deferred (verify in production)
- Scheduled timing not UAT-verified (monitor first week)

**Production Monitoring:**
- Week 1: Verify scheduled backups run daily
- Month 1: Verify retention policy deletes old backups
- Ongoing: Monitor disk usage and backup success rate

---

## Success Criteria

**System is Working If:**
- ✅ Backup created daily at 17:00
- ✅ Backup files appear in `.private/backups/`
- ✅ Catalog tracking shows daily entries
- ✅ Archive validation passes
- ✅ File sizes reasonable and consistent
- ✅ Audit log shows backup operations
- ✅ No error messages in application log

**Raise Alert If:**
- ❌ No backup created for 2+ consecutive days
- ❌ Archive validation fails
- ❌ Disk space critically low
- ❌ Backup size dramatically different
- ❌ Errors in application log

---

## Handoff Checklist

**Owner Responsibilities:**
- ☐ Understand backup password importance
- ☐ Know how to trigger manual backup
- ☐ Monitor scheduled backup execution
- ☐ Review backup history weekly
- ☐ Store backup password securely
- ☐ Know recovery procedures location
- ☐ Escalate issues promptly

**System Administrator Responsibilities:**
- ☐ Monitor disk space usage
- ☐ Verify scheduled backups running
- ☐ Test backup validation monthly
- ☐ Review audit logs regularly
- ☐ Maintain backup password access
- ☐ Know troubleshooting procedures

**Operations Team Responsibilities:**
- ☐ Establish backup monitoring
- ☐ Create alerting rules
- ☐ Document local procedures
- ☐ Train backup operators
- ☐ Test restore procedures
- ☐ Maintain recovery documentation

---

## Contact Information

**Primary Contact:** Project Owner  
**Technical Support:** Claude Code (AI Assistant)  
**Documentation Location:** `D:/LAN2/docs/`

---

**Document Version:** 1.0  
**Last Updated:** December 11, 2026  
**Status:** Production Ready  
**Prepared By:** Claude Code

**End of Phase 9 Handoff Guide**
