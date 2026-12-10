# Phase 9 UAT Procedures

**Phase:** Phase 9 - Backup and Recovery System  
**Work Package:** WP-09E - Integration Testing & UAT  
**Date:** [To be completed during UAT]  
**Tester:** [Project Owner]

---

## Overview

This document defines User Acceptance Testing (UAT) procedures for the Phase 9 Backup and Recovery System. UAT verifies that the backup system meets requirements and operates correctly in the target Windows environment.

## Prerequisites

- [ ] Phase 9 code integrated and deployed to test environment
- [ ] Test environment: Windows Server or Windows 10/11
- [ ] Standard user account configured (not Administrator)
- [ ] LAN Dashboard backend running as Windows service
- [ ] Browser access to dashboard (HTTPS)
- [ ] Access to `.private/` directory for verification
- [ ] PowerShell access for native Windows verification

## Test Environment Details

**Record environment details before starting UAT:**

- Windows Version: _______________
- Python Version: _______________
- Backend Version (Git SHA): _______________
- Service Account: _______________
- Backend URL: _______________

---

## Test Scenarios

### Scenario 1: Initial Password Setup

**Goal:** Configure backup encryption password via browser interface

**Prerequisites:**
- No backup password currently configured
- User logged in to dashboard

**Steps:**
1. Navigate to Backups section in dashboard
2. Observe "Password Not Configured" or similar message
3. Click "Setup Password" or "Configure Backup" button
4. Enter password meeting requirements:
   - Minimum 12 characters
   - Test password: `TestBackup2024!@#`
5. Confirm password by entering again
6. Submit form

**Expected Results:**
- ✅ Form validates password meets requirements
- ✅ Form validates passwords match
- ✅ Success message displayed
- ✅ Password stored with DPAPI protection
- ✅ No plaintext password visible in logs or files
- ✅ Dashboard shows "Password Configured" status

**Verification:**
```powershell
# Verify password protected file exists
Test-Path "D:\LAN2\.private\backup_password.dpapi"

# Verify plaintext not in file
Select-String -Path "D:\LAN2\.private\backup_password.dpapi" -Pattern "TestBackup2024"
# Should return nothing
```

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

### Scenario 2: Password Change

**Goal:** Change existing backup password

**Prerequisites:**
- Backup password already configured (from Scenario 1)

**Steps:**
1. Navigate to Backup Settings
2. Click "Change Password"
3. Enter current password: `TestBackup2024!@#`
4. Enter new password: `NewBackup2024!@#`
5. Confirm new password
6. Submit

**Expected Results:**
- ✅ Current password validated
- ✅ New password accepted
- ✅ Success message displayed
- ✅ Old password no longer works

**Verification:**
Attempt to trigger backup with old password - should fail

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

### Scenario 3: Manual Backup Trigger

**Goal:** Trigger backup manually via browser interface

**Prerequisites:**
- Backup password configured
- Dashboard running
- Sufficient disk space (check at least 100MB free)

**Steps:**
1. Navigate to Backups section
2. Click "Create Backup Now" or similar button
3. Observe progress indicator
4. Wait for completion (should be < 10 seconds for typical data)

**Expected Results:**
- ✅ Backup starts immediately
- ✅ Progress indicator shows activity
- ✅ Success message after completion
- ✅ New backup appears in backup list
- ✅ Backup has timestamp, ID, and size

**Verification:**
```powershell
# Verify backup file created
Get-ChildItem "D:\LAN2\.private\backups\" -Filter "*.backup" | 
    Sort-Object LastWriteTime -Descending | 
    Select-Object -First 1

# Verify catalog updated
Get-Content "D:\LAN2\.private\backups\catalog.json" | ConvertFrom-Json
```

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

### Scenario 4: Backup List Display

**Goal:** View list of available backups

**Prerequisites:**
- At least one backup completed (from Scenario 3)

**Steps:**
1. Navigate to Backups section
2. View backup history/list

**Expected Results:**
- ✅ All backups listed with:
  - Backup ID
  - Timestamp (readable format)
  - Size (human-readable)
  - Status (success/failed)
- ✅ List sorted by timestamp (newest first)
- ✅ Each backup has action buttons (restore, delete, etc.)

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

### Scenario 5: Backup Encryption Verification

**Goal:** Verify backup is encrypted and cannot be read without password

**Prerequisites:**
- At least one backup file exists

**Steps:**
1. Locate backup file in `.private/backups/`
2. Attempt to open with text editor
3. Attempt to open with SQLite browser
4. Verify file starts with LANBAK magic header

**Expected Results:**
- ✅ File is binary (not plaintext)
- ✅ SQLite tools cannot read it (not a database)
- ✅ Starts with `LANBAK` magic bytes
- ✅ No recognizable plaintext visible in hex editor

**Verification:**
```powershell
# Check magic header
$backup = Get-ChildItem "D:\LAN2\.private\backups\" -Filter "*.backup" | 
    Select-Object -First 1
$bytes = [System.IO.File]::ReadAllBytes($backup.FullName)
$magic = [System.Text.Encoding]::ASCII.GetString($bytes[0..5])
Write-Host "Magic header: $magic"
# Should show: LANBAK
```

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

### Scenario 6: Backup Catalog Persistence

**Goal:** Verify backup catalog persists across service restarts

**Prerequisites:**
- At least one backup in catalog

**Steps:**
1. Note current backup count and latest backup ID
2. Restart backend service:
   ```powershell
   Restart-Service LanDashboard
   ```
3. Wait for service to start (10-15 seconds)
4. Navigate to Backups section
5. Verify backup list

**Expected Results:**
- ✅ All backups still listed
- ✅ Backup count matches pre-restart
- ✅ Backup metadata unchanged

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

### Scenario 7: Security - Password Not in Logs

**Goal:** Verify password never appears in logs

**Prerequisites:**
- Logging enabled
- Recent backup operations performed

**Steps:**
1. Locate log files (check `backend/logs/` or Windows Event Log)
2. Search logs for password strings
3. Check recent backup operations in logs

**Expected Results:**
- ✅ Password never appears in plaintext
- ✅ Backup operations logged without password
- ✅ Error messages do not contain password

**Verification:**
```powershell
# Search all logs for test password
Get-ChildItem "D:\LAN2\backend\logs\" -Filter "*.log" -Recurse |
    Select-String -Pattern "TestBackup2024" -SimpleMatch
# Should return nothing
```

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

### Scenario 8: Security - DPAPI User Isolation

**Goal:** Verify DPAPI-protected password is user-scoped

**Prerequisites:**
- Backup password configured under service account
- Access to different user account (optional - may skip if not feasible)

**Steps:**
1. Note service account running backend
2. As different user, attempt to unprotect password file
3. Verify access denied

**Expected Results:**
- ✅ Password file protected by DPAPI
- ✅ Other users cannot decrypt password
- ✅ Only service account can access password

**Verification:**
```powershell
# Attempt to read DPAPI-protected data as different user
# This requires logging in as different user - may skip if not feasible
# Document current user:
whoami
```

**Result:** ⬜ PASS / ⬜ FAIL / ⬜ SKIP (not feasible)  
**Notes:**

---

### Scenario 9: Performance - Backup Speed

**Goal:** Measure backup performance with realistic data

**Prerequisites:**
- Application stores have realistic data
- At least 1MB total data in stores

**Steps:**
1. Note current time
2. Trigger manual backup
3. Note completion time
4. Record backup size

**Expected Results:**
- ✅ Backup completes in < 10 seconds for typical data (< 10MB)
- ✅ Encrypted backup size ≈ original size + overhead (< 10% larger)
- ✅ No memory leaks or excessive memory usage

**Measurements:**
- Start time: _______________
- End time: _______________
- Duration: _______________
- Original size: _______________
- Backup size: _______________

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

### Scenario 10: Error Handling - Wrong Password

**Goal:** Verify clear error when wrong password provided

**Prerequisites:**
- At least one backup exists

**Steps:**
1. Attempt to restore backup (Scenario 11) OR
2. Use CLI tool with wrong password
3. Observe error message

**Expected Results:**
- ✅ Clear error message indicating wrong password
- ✅ Operation fails safely (no corruption)
- ✅ Error logged appropriately

**Result:** ⬜ PASS / ⬜ FAIL  
**Notes:**

---

## Scenarios Requiring WP-09B/C/D Integration

**The following scenarios require work packages 09B, 09C, and 09D to be integrated. Mark as DEFERRED for now.**

### Scenario 11: Restore from Backup (DEFERRED)

**Status:** ⬜ DEFERRED - Requires WP-09D restore functionality

**Goal:** Restore data from backup archive

---

### Scenario 12: Scheduled Backup (DEFERRED)

**Status:** ⬜ DEFERRED - Requires WP-09C scheduling

**Goal:** Configure and verify scheduled backups

---

### Scenario 13: Retention Policy (DEFERRED)

**Status:** ⬜ DEFERRED - Requires WP-09C retention

**Goal:** Verify old backups are pruned per retention policy

---

## UAT Sign-Off

### Completed Scenarios

- Scenario 1: Initial Password Setup - ⬜ PASS / ⬜ FAIL
- Scenario 2: Password Change - ⬜ PASS / ⬜ FAIL
- Scenario 3: Manual Backup Trigger - ⬜ PASS / ⬜ FAIL
- Scenario 4: Backup List Display - ⬜ PASS / ⬜ FAIL
- Scenario 5: Backup Encryption - ⬜ PASS / ⬜ FAIL
- Scenario 6: Catalog Persistence - ⬜ PASS / ⬜ FAIL
- Scenario 7: Password Not in Logs - ⬜ PASS / ⬜ FAIL
- Scenario 8: DPAPI Isolation - ⬜ PASS / ⬜ FAIL / ⬜ SKIP
- Scenario 9: Backup Performance - ⬜ PASS / ⬜ FAIL
- Scenario 10: Error Handling - ⬜ PASS / ⬜ FAIL

### Overall Assessment

**Pass Count:** ___ / 10 (excluding deferred)  
**Fail Count:** ___ / 10  
**Skip Count:** ___ / 10

### Issues Found

1. 
2. 
3. 

### Recommendation

⬜ **ACCEPT** - All critical tests passed, Phase 9A ready for production  
⬜ **ACCEPT WITH RESERVATIONS** - Minor issues, can be addressed in Phase 9B  
⬜ **REJECT** - Critical issues found, requires fixes before acceptance

### Sign-Off

**Tester Name:** _______________  
**Date:** _______________  
**Signature:** _______________

**Project Owner Approval:** _______________  
**Date:** _______________

---

## Appendix: Test Data

### Sample Passwords for Testing

- Minimum valid: `TestPass1234` (12 chars)
- Strong password: `TestBackup2024!@#$%^&*()` (22 chars)
- Very long: `ThisIsAVeryLongPasswordForTestingPurposes123!@#` (47 chars)

### Expected File Locations

- Backup directory: `D:\LAN2\.private\backups\`
- Password file: `D:\LAN2\.private\backup_password.dpapi`
- Catalog: `D:\LAN2\.private\backups\catalog.json`
- Logs: `D:\LAN2\backend\logs\`

### PowerShell Quick Reference

```powershell
# Check service status
Get-Service LanDashboard

# View recent backups
Get-ChildItem "D:\LAN2\.private\backups\" -Filter "*.backup" |
    Sort-Object LastWriteTime -Descending |
    Select-Object Name, Length, LastWriteTime

# Check DPAPI file
Get-Item "D:\LAN2\.private\backup_password.dpapi" |
    Select-Object FullName, Length, LastWriteTime

# Search logs for password
Get-ChildItem "D:\LAN2\backend\logs\" -Recurse |
    Select-String -Pattern "TestBackup" -SimpleMatch
```
