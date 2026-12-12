# Phase 9 UAT - Quick Execution Guide

**Your Guide:** I'll walk you through each test step-by-step  
**Estimated Time:** 3-4 hours total  
**Current Status:** Starting UAT

---

## Before You Start

### Quick Checklist
- [ ] Is the LAN Dashboard service running?
- [ ] Can you access the dashboard in your browser?
- [ ] Do you have administrator access?
- [ ] Is there at least 2 GB free disk space?

**To check service:**
```powershell
Get-Service "LAN-Dashboard"
```

**To start the application:**
```powershell
cd D:\LAN2\backend
python -m uvicorn app.main_v2:app --reload
```

---

## UAT Scenario 1: Password Setup (15 minutes)

### What We're Testing
Can you set up a backup password through the browser?

### Steps

**1. Open the Dashboard**
- Open browser: `http://localhost:8000`
- Log in as administrator

**2. Find the Backups Dialog**
- Look for account menu (top-right)
- Click "Backups" or "Backup Settings"
- **What do you see?**
  - [ ] "Setup Required" message?
  - [ ] "Setup Backup Password" button?

**3. Set Up Password**
- Click "Setup Backup Password"
- Enter password: `Test@Backup2026!` (at least 12 characters)
- Confirm password: `Test@Backup2026!`
- Click Save
- **Result:**
  - [ ] Success message shown?
  - [ ] Any error messages?

**4. Verify Password File Created**
```powershell
# Check if credential file exists
Test-Path .\.private\backup-credential.bin
# Should return: True

# Check file is binary (not text)
Get-Content .\.private\backup-credential.bin -Encoding Byte -TotalCount 20
# Should show binary data, not readable text
```

### ✅ PASS Criteria
- Password setup succeeds
- Credential file exists
- File is binary (encrypted)
- No plaintext password visible

### 📸 Evidence Needed
- Screenshot of success message
- Note: Does credential file exist? YES/NO

---

## UAT Scenario 2: Manual Backup (20 minutes)

### What We're Testing
Can you trigger a backup manually and does it complete?

### Steps

**1. Trigger Backup**
- In Backups dialog, click "Back Up Now"
- **What happens?**
  - [ ] Shows progress indicator?
  - [ ] Any error messages?
  - [ ] How long does it take?

**2. Wait for Completion**
- Watch progress messages
- Note completion time: _____ minutes
- **Result:**
  - [ ] Success message shown?
  - [ ] "Backup failed" message?

**3. Check Backup File Created**
```powershell
# List backup files
Get-ChildItem .\.private\backups\*.enc

# Check latest backup
Get-ChildItem .\.private\backups\*.enc | Sort-Object LastWriteTime -Descending | Select-Object -First 1 | Format-List Name, Length, LastWriteTime
```

**What you should see:**
- File name like: `backup-20261211-153045.enc`
- File size: probably 10-100 MB (depends on your data)
- Date: just created (within last few minutes)

**4. Check Backup History**
- Refresh Backups dialog
- **What do you see in backup history?**
  - [ ] Latest backup listed?
  - [ ] Shows date and size?
  - [ ] Status: "Completed"?

### ✅ PASS Criteria
- Backup completes without errors
- Archive file created in `.private/backups/`
- File size is reasonable
- Backup appears in history

### 📸 Evidence Needed
- Screenshot of backup progress
- Screenshot of backup history
- Note completion time: _____ minutes
- Note file size: _____ MB

---

## UAT Scenario 3: Scheduled Backup (Optional - takes time)

### What We're Testing
Does the daily 17:00 backup trigger automatically?

### Steps

**This test requires waiting until 5:00 PM (17:00) local time.**

**Option A: Wait for scheduled time**
- Leave dashboard running
- Wait until 17:00
- Check if backup triggers automatically

**Option B: Test manually (simulate)**
```python
# Test scheduler in Python
cd D:\LAN2\backend
python -c "
from app.services.backup.scheduler import BackupScheduler
from app.services.backup.job_state import JobState
import tempfile, os

temp_fd, temp_path = tempfile.mkstemp(suffix='.db')
os.close(temp_fd)
os.unlink(temp_path)

job_state = JobState(db_path=temp_path)
scheduler = BackupScheduler(job_state=job_state)
scheduler.start(schedule_hour=17, schedule_minute=0)

print('Scheduler started, next run at 17:00')
scheduler.stop()
"
```

### ✅ PASS Criteria
- Scheduler starts without errors
- Shows next run at 17:00

**You can skip this for now if pressed for time.**

---

## UAT Scenario 4: Catalog & History (10 minutes)

### What We're Testing
Does the backup catalog track backups correctly?

### Steps

**1. Create Multiple Backups**
- Trigger 2-3 manual backups
- Wait a few minutes between each
- **Result:** Should have 3+ backups in history

**2. Check Catalog Database**
```powershell
# Check catalog exists
Test-Path .\.private\backup-catalog.db

# View catalog entries (optional - requires SQLite)
# sqlite3 .\.private\backup-catalog.db "SELECT backup_id, filename, created_at FROM backups;"
```

**3. View History in Browser**
- Open Backups dialog
- **What do you see?**
  - [ ] Multiple backups listed?
  - [ ] Each shows date, size, status?
  - [ ] Can you distinguish between them?

### ✅ PASS Criteria
- Multiple backups appear in history
- Each has unique timestamp
- Sizes are reasonable
- All show "Completed" status

### 📸 Evidence Needed
- Screenshot of backup history with multiple entries

---

## UAT Scenario 5: Archive Validation (15 minutes)

### What We're Testing
Can we validate an archive is correct without restoring it?

### Steps

**1. Find Latest Backup**
```powershell
# Get latest backup path
$latest = Get-ChildItem .\.private\backups\*.enc | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$latest.FullName
# Copy this path for next step
```

**2. Run Check Command**
```powershell
cd D:\LAN2\backend
python scripts\lan-restore.py check "$($latest.FullName)"
```

**When prompted, enter password:** `Test@Backup2026!`

**What should happen:**
- Archive opens successfully
- Shows validation checks:
  - ✓ Magic header valid
  - ✓ Archive structure valid
  - ✓ Manifest readable
  - ✓ SQLite databases intact
  - ✓ File counts correct

**3. Test Wrong Password**
```powershell
python scripts\lan-restore.py check "$($latest.FullName)"
# When prompted, enter wrong password: WrongPassword123!
```

**Expected:** Should fail with "Wrong password or corrupted archive"

### ✅ PASS Criteria
- Check succeeds with correct password
- Shows all validation checks passing
- Fails cleanly with wrong password
- No data corruption detected

### 📸 Evidence Needed
- Screenshot of successful validation output
- Note: Did wrong password fail correctly? YES/NO

---

## STOP HERE for Basic UAT

**You've now tested the core backup functionality:**
- ✅ Password setup
- ✅ Manual backup creation
- ✅ Catalog tracking
- ✅ Archive validation

**Remaining scenarios (restore operations) should ONLY be done in a test environment, NOT on your production system.**

---

## Want to Continue? (Advanced)

The remaining scenarios test:
- **UAT-6:** Restore drill (requires test environment)
- **UAT-7:** Device reconciliation after restore
- **UAT-8:** Rollback capability
- **UAT-9:** Retention policy (requires 20+ backups)
- **UAT-10:** Performance testing

**⚠️ WARNING:** Restore operations should NOT be tested on production data!

---

## Record Your Results

For each scenario you completed, note:
- [ ] **PASS** - Worked as expected
- [ ] **FAIL** - Had errors (note what happened)
- [ ] **SKIPPED** - Didn't test

### UAT-01: Password Setup
**Result:** [ ] PASS / [ ] FAIL / [ ] SKIPPED  
**Notes:** _______________________________________________

### UAT-02: Manual Backup  
**Result:** [ ] PASS / [ ] FAIL / [ ] SKIPPED  
**Notes:** _______________________________________________

### UAT-03: Scheduled Backup
**Result:** [ ] PASS / [ ] FAIL / [ ] SKIPPED  
**Notes:** _______________________________________________

### UAT-04: Catalog & History
**Result:** [ ] PASS / [ ] FAIL / [ ] SKIPPED  
**Notes:** _______________________________________________

### UAT-05: Archive Validation
**Result:** [ ] PASS / [ ] FAIL / [ ] SKIPPED  
**Notes:** _______________________________________________

---

## Next Steps

After completing these tests, let me know:
1. Which tests passed?
2. Which tests failed (and what error)?
3. Any questions or issues?

Then we can decide whether to:
- Accept Phase 9 as complete
- Fix any issues found
- Proceed with restore testing (in test environment)

Ready to start with **UAT-01: Password Setup**?
