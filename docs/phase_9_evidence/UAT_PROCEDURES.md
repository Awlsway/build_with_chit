# Phase 9 UAT Procedures

**Phase:** 9 - Complete Dashboard Backup/Restore  
**Work Package:** WP-09E - Integration Testing & UAT  
**Date:** December 2026

---

## Overview

This document provides step-by-step User Acceptance Testing (UAT) procedures for Phase 9 backup/restore functionality. Each test maps to acceptance criteria in the Phase 9 execution plan.

---

## UAT Test Environment

### Prerequisites

- [ ] Windows environment with dashboard installed
- [ ] Service running under standard account
- [ ] DPAPI available (Windows native)
- [ ] At least 2 GB free disk space
- [ ] PowerShell 5.1 or later
- [ ] Administrator access for setup
- [ ] Browser for dashboard access

### Test Data Requirements

- Active MIS/LMIS data sources
- Configured identity store with users
- Some audit history
- Configuration settings

---

## UAT-01: Backup Password Setup

**Acceptance Criteria:** AC-9.1 - Password setup and DPAPI protection

### Test Steps

1. **Initial Setup**
   - [ ] Log in as administrator
   - [ ] Navigate to Backups dialog
   - [ ] Verify "Setup Required" message displayed

2. **Set Password**
   - [ ] Click "Setup Backup Password"
   - [ ] Enter password: `Test@Backup2026!` (minimum 12 characters)
   - [ ] Click "Save"
   - [ ] Verify success message

3. **Verify DPAPI Protection**
   - [ ] Check credential file exists: `C:\ProgramData\LANDashboard\backup-credential.bin`
   - [ ] Verify file is binary (not plaintext)
   - [ ] Open file in text editor - should NOT contain password in plaintext

4. **Verify Setup Status**
   - [ ] Refresh Backups dialog
   - [ ] Verify "Configured" status shown
   - [ ] Verify "Last backup: Never" initially

**Expected Results:**
- ✅ Password setup succeeds
- ✅ Credential file created with DPAPI protection
- ✅ No plaintext password in file
- ✅ Status shows "Configured"

**Evidence Required:**
- Screenshot: Setup dialog
- Screenshot: Success message
- File listing showing credential file exists
- Hex dump of credential file (redacted)

---

## UAT-02: Manual Backup Trigger

**Acceptance Criteria:** AC-9.2 - Manual backup trigger and progress

### Test Steps

1. **Trigger Backup**
   - [ ] Click "Backup Now" button
   - [ ] Verify confirmation dialog appears
   - [ ] Click "Start Backup"
   - [ ] Observe progress indicator

2. **Monitor Progress**
   - [ ] Verify progress messages update
   - [ ] Wait for completion (expect 1-3 minutes)
   - [ ] Verify success notification

3. **Verify Archive Created**
   - [ ] Check archive directory: `C:\ProgramData\LANDashboard\backups\`
   - [ ] Verify `.lanbackup` file exists
   - [ ] Check file size (should be 10-100 MB typically)
   - [ ] Check filename format: `backup-YYYYMMDD-HHMMSS.lanbackup`

4. **Verify Catalog Entry**
   - [ ] Open Backups dialog
   - [ ] Verify backup listed in history
   - [ ] Check displayed information: date, size, status

**Expected Results:**
- ✅ Backup completes successfully
- ✅ Archive file created with correct format
- ✅ Catalog entry appears in history
- ✅ File size reasonable for data volume

**Evidence Required:**
- Screenshot: Backup progress
- Screenshot: Success notification
- Screenshot: Backup history list
- File listing of backup directory
- Archive file size

---

## UAT-03: Archive Encryption Verification

**Acceptance Criteria:** AC-9.3 - Archive encrypted with AES-256-GCM

### Test Steps

1. **Locate Archive**
   - [ ] Find latest `.lanbackup` file
   - [ ] Note file path and size

2. **Verify Not Plaintext**
   - [ ] Open file in text editor
   - [ ] Verify content is binary/encrypted (not readable text)
   - [ ] Should NOT see: database table names, user data, plaintext JSON

3. **Verify Archive Header**
   - [ ] Run: `python backend/scripts/verify-archive.py <archive-path>`
   - [ ] Verify magic bytes: `LANBACK!`
   - [ ] Verify version: `1`
   - [ ] Verify manifest parsed successfully

4. **Test Wrong Password**
   - [ ] Attempt to decrypt with wrong password (use test script)
   - [ ] Verify decryption fails with authentication error
   - [ ] Verify no data exposed

**Expected Results:**
- ✅ Archive content is encrypted (not plaintext)
- ✅ Header format correct
- ✅ Wrong password rejected cleanly
- ✅ No sensitive data visible in hex dump

**Evidence Required:**
- Hex dump of first 1000 bytes (redacted)
- Archive header verification output
- Wrong password test output

---

## UAT-04: Automatic Scheduled Backups

**Acceptance Criteria:** AC-9.4 - Automatic backups run on schedule

### Test Steps

1. **Configure Schedule**
   - [ ] Open Backups settings
   - [ ] Set schedule: "Daily at 2:00 AM"
   - [ ] Save configuration
   - [ ] Verify schedule shown in UI

2. **Wait for Scheduled Run** (or simulate)
   - [ ] Option A: Wait until 2:00 AM next day
   - [ ] Option B: Adjust system clock to 2:00 AM (test only)
   - [ ] Verify backup starts automatically
   - [ ] Verify notification sent (if enabled)

3. **Verify Automatic Backup**
   - [ ] Check new archive created
   - [ ] Verify catalog updated
   - [ ] Check log files for scheduled execution

**Expected Results:**
- ✅ Schedule configured successfully
- ✅ Backup runs automatically at scheduled time
- ✅ Archive created without manual intervention
- ✅ Logs show scheduled execution

**Evidence Required:**
- Screenshot: Schedule configuration
- Log excerpt showing scheduled run
- New archive file listing with timestamp

---

## UAT-05: Retention Policy Application

**Acceptance Criteria:** AC-9.5 - Retention policy keeps correct backups

### Test Steps

1. **Create Multiple Backups**
   - [ ] Create 20+ backups over several days (or use test data)
   - [ ] Verify all backups listed in history

2. **Verify Retention Policy**
   - [ ] Check retention settings: 14 daily + 8 weekly + 6 monthly
   - [ ] Trigger retention prune (after new backup)
   - [ ] Observe which backups kept/deleted

3. **Verify Correct Buckets**
   - [ ] Check daily bucket: Last 14 days
   - [ ] Check weekly bucket: Last 8 weeks
   - [ ] Check monthly bucket: Last 6 months
   - [ ] Verify old backups beyond policy deleted

4. **Check Disk Space**
   - [ ] Verify old archives removed from disk
   - [ ] Verify catalog updated (marked as deleted)
   - [ ] Check disk space freed

**Expected Results:**
- ✅ Retention policy applied correctly
- ✅ Correct backups kept per bucket rules
- ✅ Old backups pruned automatically
- ✅ Disk space freed

**Evidence Required:**
- Backup history before/after retention
- Retention policy report
- Disk space before/after

---

## UAT-06: Backup Verification

**Acceptance Criteria:** AC-9.6 - Backup integrity verification

### Test Steps

1. **Automatic Verification**
   - [ ] Trigger backup
   - [ ] Verify post-backup verification runs
   - [ ] Check verification result: PASS

2. **Manual Verification**
   - [ ] Select backup from history
   - [ ] Click "Verify" button
   - [ ] Observe verification process
   - [ ] Check result: PASS or FAIL

3. **Verify Checks**
   - [ ] SHA-256 hash matches
   - [ ] Archive format valid
   - [ ] Manifest complete
   - [ ] Can decrypt header

4. **Corrupt Archive Test** (destructive - use copy)
   - [ ] Copy archive to test location
   - [ ] Corrupt archive (modify bytes)
   - [ ] Run verification on corrupted copy
   - [ ] Verify verification FAILS appropriately

**Expected Results:**
- ✅ Automatic verification runs after backup
- ✅ Manual verification available
- ✅ Valid archives pass verification
- ✅ Corrupted archives fail verification

**Evidence Required:**
- Screenshot: Verification in progress
- Screenshot: Verification pass result
- Screenshot: Verification fail result (corrupted test)
- Verification report

---

## UAT-07: Restore Check (Dry Run)

**Acceptance Criteria:** AC-9.7 - Restore check validates archive

### Test Steps

1. **Run Restore Check**
   - [ ] Open command prompt as administrator
   - [ ] Run: `lan-restore.exe check <backup-id>`
   - [ ] Enter password when prompted
   - [ ] Observe check process

2. **Verify Check Steps**
   - [ ] Archive exists: ✓
   - [ ] Archive readable: ✓
   - [ ] Password correct: ✓
   - [ ] Manifest valid: ✓
   - [ ] All stores present: ✓
   - [ ] No fatal issues: ✓

3. **Review Compatibility**
   - [ ] Check dashboard version compatibility
   - [ ] Check schema version compatibility
   - [ ] Review warnings (if any)

4. **Review Report**
   - [ ] Check detailed report output
   - [ ] Verify "READY TO RESTORE" or issues listed
   - [ ] Save report for evidence

**Expected Results:**
- ✅ Check completes without errors
- ✅ All validations pass
- ✅ Compatibility confirmed
- ✅ Report generated

**Evidence Required:**
- Full check command output
- Restore check report
- Any warnings or compatibility notes

---

## UAT-08: Security Verification

**Acceptance Criteria:** AC-9.8 - Security requirements met

### Test Steps

1. **Password Never Logged**
   - [ ] Trigger backup with logging at DEBUG level
   - [ ] Search log files for password string
   - [ ] Verify password NOT in logs

2. **Password Not in Process Args**
   - [ ] Run backup
   - [ ] Check task manager / process list
   - [ ] Verify password not visible in command line

3. **DPAPI Binding**
   - [ ] Check credential file ownership
   - [ ] Verify service account access
   - [ ] Verify other users cannot read (if testable)

4. **Archive Tampering Detection**
   - [ ] Copy archive
   - [ ] Modify 1 byte in copy
   - [ ] Attempt to decrypt modified archive
   - [ ] Verify authentication error (not silent corruption)

5. **TLS for Password Entry**
   - [ ] Open backup setup page
   - [ ] Verify HTTPS connection
   - [ ] Check certificate valid
   - [ ] Verify no mixed content

**Expected Results:**
- ✅ Password never in logs
- ✅ Password never in process arguments
- ✅ DPAPI protection verified
- ✅ Tampering detected
- ✅ HTTPS used for password entry

**Evidence Required:**
- Log file excerpts (search results for password string)
- Process list screenshot
- Tampering test output
- HTTPS certificate screenshot

---

## UAT-09: Performance Verification

**Acceptance Criteria:** AC-9.9 - Performance targets met

### Test Steps

1. **Measure Backup Time**
   - [ ] Note data size (MIS + LMIS + stores)
   - [ ] Trigger backup
   - [ ] Record start time
   - [ ] Record end time
   - [ ] Calculate duration

2. **Verify Targets**
   - [ ] Small dataset (<100 MB): < 2 minutes
   - [ ] Medium dataset (100-500 MB): < 10 minutes
   - [ ] Large dataset (>500 MB): Note actual time

3. **Measure Resource Usage**
   - [ ] Check CPU usage during backup
   - [ ] Check memory usage during backup
   - [ ] Check disk I/O
   - [ ] Verify service remains responsive

4. **UI Responsiveness**
   - [ ] Access other dashboard features during backup
   - [ ] Verify no blocking or freezing
   - [ ] Check API response times

**Expected Results:**
- ✅ Backup time within targets
- ✅ Resource usage reasonable
- ✅ Dashboard remains responsive
- ✅ No service interruption

**Evidence Required:**
- Backup duration measurements
- Resource usage graphs/screenshots
- Performance test results

---

## UAT-10: Native Windows Operation

**Acceptance Criteria:** AC-9.10 - Native Windows integration

### Test Steps

1. **Run Native Verification Script**
   - [ ] Open PowerShell as administrator
   - [ ] Run: `.\verify-native-windows.ps1`
   - [ ] Review all checks

2. **Verify Service Account**
   - [ ] Check service runs as standard account (not SYSTEM)
   - [ ] Verify account has minimal permissions
   - [ ] Check DPAPI uses service account context

3. **Verify File ACLs**
   - [ ] Check backup directory ACLs
   - [ ] Check credential file ACLs
   - [ ] Verify service account: Read/Write
   - [ ] Verify Administrators: Full control
   - [ ] Verify others: No access

4. **Verify Windows Integration**
   - [ ] Check Windows Event Log entries
   - [ ] Verify service installed correctly
   - [ ] Check service recovery settings
   - [ ] Verify service starts automatically

**Expected Results:**
- ✅ Native verification script passes all checks
- ✅ Service account appropriate
- ✅ ACLs configured correctly
- ✅ Windows integration proper

**Evidence Required:**
- Native verification script output
- Service account details
- ACL listings
- Event log excerpts

---

## Acceptance Sign-Off

### Test Summary

| UAT Test | Status | Date | Tester | Notes |
|----------|--------|------|--------|-------|
| UAT-01: Password Setup | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-02: Manual Backup | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-03: Encryption | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-04: Scheduled Backups | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-05: Retention Policy | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-06: Verification | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-07: Restore Check | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-08: Security | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-09: Performance | ☐ PASS ☐ FAIL | _____ | _____ | _____ |
| UAT-10: Native Windows | ☐ PASS ☐ FAIL | _____ | _____ | _____ |

### Overall Result

☐ **ACCEPTED** - All tests pass, Phase 9 ready for deployment  
☐ **ACCEPTED WITH ISSUES** - Minor issues documented, acceptable for deployment  
☐ **REJECTED** - Major issues found, remediation required

### Sign-Off

**Project Owner:** _________________________ Date: _______

**Developer:** _________________________ Date: _______

### Notes and Issues

```
[Document any issues, observations, or follow-up items here]
```

---

## Evidence Archive

All evidence collected during UAT should be archived in:

```
docs/phase_9_evidence/uat_run_YYYYMMDD/
├── screenshots/
├── logs/
├── reports/
├── measurements/
└── summary.md
```

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Owner:** Project Team
