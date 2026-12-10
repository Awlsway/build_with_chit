# Backup System Troubleshooting Guide

**Version:** 1.0  
**Last Updated:** 10 December 2026  
**For:** Administrators and support personnel

---

## Overview

This guide provides diagnostic procedures and solutions for common backup system issues. Issues are organized by symptom, with clear diagnostic steps and solutions.

**When to use this guide:**
- Backup failures
- Restore errors
- Password issues
- Performance problems
- System errors

**Escalation:** If issue persists after following this guide, contact technical support with diagnostic results.

---

## Quick Reference

| Symptom | Likely Cause | Quick Fix | Page |
|---------|--------------|-----------|------|
| Backup fails immediately | Password not configured | Setup password | [Link](#password-not-configured) |
| Backup fails during capture | Disk space insufficient | Free up space | [Link](#insufficient-disk-space) |
| Backup very slow | Large dataset or slow disk | Check performance | [Link](#slow-backup-performance) |
| Cannot trigger manual backup | Backup already running | Wait for completion | [Link](#backup-already-running) |
| Restore fails with password error | Wrong password | Verify password | [Link](#wrong-restore-password) |
| Service won't start after restore | File corruption | Rollback and retry | [Link](#service-wont-start-after-restore) |

---

## Password Issues

### Password Not Configured

**Symptom:**
- Cannot trigger backup
- Error: "Backup password not configured"
- Status shows "Password Configured: No"

**Cause:**
- Password setup never completed
- Credential file deleted
- DPAPI protection lost (machine change)

**Diagnosis:**
```cmd
# Check if credential file exists
dir .private\backup-credential.bin

# Check DPAPI availability
powershell -Command "Write-Output 'DPAPI available'"
```

**Solution:**

1. **Setup password** via Backups dialog:
   - Log in as administrator
   - Navigate to Backups
   - Click "Setup Password"
   - Enter strong password (12+ characters)
   - Save

2. **Verify setup:**
   - Status should show "Password Configured: Yes"
   - Trigger test backup

3. **If setup fails:**
   - Check DPAPI availability (Windows only)
   - Check file permissions on `.private/` directory
   - Check disk space
   - Review application logs

### Wrong Restore Password

**Symptom:**
- Restore check fails with "Decryption failed"
- Error: "Authentication failed"
- Cannot decrypt backup archive

**Cause:**
- Incorrect password entered
- Using DPAPI password instead of recovery password
- Backup created with different password
- Corrupted archive

**Diagnosis:**
```cmd
# Try restore check
backup-restore-check.exe backup-2026-12-10.lanbackup
# Enter password carefully
# Note exact error message
```

**Solution:**

1. **Verify password:**
   - Check password documentation
   - Try recovery password (not DPAPI password)
   - Ensure caps lock off
   - Retype carefully

2. **Check password history:**
   - Was password changed recently?
   - Use old password for old backups
   - Check password change log

3. **Try different backup:**
   - If one backup fails, try another
   - Corrupted archive vs wrong password

4. **If still failing:**
   - Contact backup operator for password verification
   - Review password custody logs
   - Consider password reset (lose old backups)

### Password Validation Failed

**Symptom:**
- Cannot setup new password
- Error: "Password does not meet requirements"
- Password rejected

**Cause:**
- Password too short (< 12 characters)
- Password too simple
- Special characters causing issues

**Solution:**

1. **Check requirements:**
   - Minimum 12 characters
   - Mix of letters, numbers recommended
   - Avoid very simple passwords

2. **Try different password:**
   - Use password generator
   - Avoid special characters if issues
   - Document chosen password immediately

3. **Example good passwords:**
   - `Dashboard-Backup-2026`
   - `LAN!Secure@Backup#99`
   - `Backup4LAN$December`

---

## Backup Failures

### Backup Already Running

**Symptom:**
- Cannot trigger manual backup
- Error: "Backup operation already in progress"
- Trigger button disabled

**Cause:**
- Scheduled backup running
- Previous backup not completed
- Background verification running

**Diagnosis:**
```cmd
# Check backup status
curl https://localhost:8443/api/backup/status
```

**Solution:**

1. **Wait for completion:**
   - Check Backups dialog for progress
   - Typical backup: 2-5 minutes
   - Wait for "Completed" status

2. **If stuck > 30 minutes:**
   - Check application logs
   - Check if service hung
   - Restart service if needed (admin only)

3. **After completion:**
   - Retry manual backup
   - Should succeed immediately

### Insufficient Disk Space

**Symptom:**
- Backup fails mid-process
- Error: "Insufficient disk space"
- Error: "Cannot write to file"

**Cause:**
- Backup destination disk full
- Requires ~2x dataset size free space
- Other files filling disk

**Diagnosis:**
```cmd
# Check free space
dir C:\ 
# or
wmic logicaldisk get name,freespace

# Check backup directory size
dir .private\backups\ /s
```

**Solution:**

1. **Free up space:**
   - Delete old backups manually (if retention not working)
   - Clean up temp files
   - Move other files to different drive
   - Need at least 2x dataset size free

2. **Modify backup location:**
   - Configure backup to different drive with more space
   - Update backup settings
   - Retry backup

3. **Check retention policy:**
   - Verify old backups being deleted
   - If not, manually enforce retention
   - Review retention settings

### Backup Verification Failed

**Symptom:**
- Backup completes but verification fails
- Error: "Archive verification failed"
- Error: "Checksum mismatch"

**Cause:**
- File corruption during backup
- Disk errors
- Memory errors
- Encryption/decryption issue

**Diagnosis:**
```cmd
# Check disk health
wmic diskdrive get status

# Try restore check
backup-restore-check.exe latest-backup.lanbackup

# Check application logs
type .private\logs\backup.log | findstr "ERROR"
```

**Solution:**

1. **Retry backup:**
   - Delete failed backup
   - Trigger new backup
   - Verify success

2. **If persists:**
   - Check disk health (run chkdsk)
   - Check RAM (run memory diagnostic)
   - Check system logs for hardware errors

3. **If hardware issue:**
   - Fix hardware problem first
   - Then retry backup
   - May need disk replacement

### Database Lock Error

**Symptom:**
- Backup fails during capture
- Error: "Database is locked"
- Error: "Cannot open database file"

**Cause:**
- Database in use during backup
- Write barrier not working correctly
- Long-running transaction
- Other process accessing database

**Diagnosis:**
```cmd
# Check for locks
# (Requires PowerShell)
Get-Process | Where-Object {$_.ProcessName -like "*python*"}
```

**Solution:**

1. **Retry during quiet period:**
   - Wait for active users to finish
   - Retry backup when system idle
   - Consider overnight backup

2. **Check write barrier:**
   - Verify middleware functioning
   - Check application logs
   - May need service restart

3. **Force release (admin only):**
   - Restart dashboard service
   - Databases will close
   - Retry backup immediately

---

## Restore Issues

### Service Won't Start After Restore

**Symptom:**
- Restore completes but service won't start
- Error: "Service failed to start"
- Application not accessible

**Cause:**
- Restored files corrupted
- Configuration mismatch
- Dependency missing
- Permissions incorrect

**Diagnosis:**
```cmd
# Check service status
sc query LANDashboard

# Try manual start
net start LANDashboard

# Check event log
eventvwr.msc
# Look in Application log for LANDashboard entries
```

**Solution:**

1. **Immediate: Rollback**
   ```cmd
   backup-rollback.exe
   ```
   - Restores previous state
   - Service should start
   - System functional

2. **After rollback, diagnose:**
   - Was backup archive corrupted?
   - Was wrong backup selected?
   - Was restore procedure correct?

3. **Retry restore:**
   - Validate archive first
   - Use different backup if needed
   - Follow procedure carefully

### Restored Data Incorrect

**Symptom:**
- Restore completes successfully
- Service starts
- But data is wrong (too old, missing records, etc.)

**Cause:**
- Wrong backup selected
- Backup older than expected
- Backup incomplete

**Diagnosis:**
1. **Check backup date:**
   - What date was backup created?
   - Does it match expectations?

2. **Check data timestamps:**
   - Look at MIS/LMIS data dates
   - Check reporting year
   - Verify record counts

3. **Review restore log:**
   - Which archive was used?
   - Was it correct archive?

**Solution:**

1. **If wrong backup:**
   - Rollback immediately
   - Select correct backup
   - Retry restore with correct archive

2. **If backup incomplete:**
   - Use different backup (newer or older)
   - Check backup verification results
   - May need to use older "known good" backup

3. **Document:**
   - Which backup was wrong
   - Which backup is correct
   - Update procedures to prevent recurrence

### Devices Won't Authenticate After Restore

**Symptom:**
- Mobile devices get 401 errors
- Outreach sync fails
- Devices shown as retired

**Cause:**
- **Expected behavior** when restoring old backup
- Devices enrolled after backup date are retired
- Device reconciliation working correctly

**Diagnosis:**
```cmd
# Check device reconciliation report
backup-restore.exe reconcile-report backup-2026-11-20.lanbackup
```

**Solution:**

1. **This is normal:**
   - Devices created after backup date must be retired
   - Prevents data inconsistency
   - Users must re-enroll

2. **Communicate with users:**
   - Notify affected users
   - Provide re-enrollment instructions
   - Generate new QR codes

3. **Re-enrollment procedure:**
   - User: Open app, attempt sync (fails)
   - Admin: Generate new QR code
   - User: Scan new QR code
   - User: Sync successfully

---

## Performance Issues

### Slow Backup Performance

**Symptom:**
- Backup takes > 10 minutes for typical dataset
- Progress bar moves slowly
- System sluggish during backup

**Cause:**
- Large dataset (> 500 MB)
- Slow disk (HDD vs SSD)
- High system load
- Encryption overhead on slow CPU

**Diagnosis:**
```cmd
# Check dataset size
dir .private\*.db /s
dir .private\documents\ /s

# Check disk type and speed
wmic diskdrive get model,mediatype

# Check CPU during backup
# (Open Task Manager, watch CPU %)
```

**Solution:**

1. **If dataset large (> 1 GB):**
   - This is expected
   - 1 GB takes ~5-10 minutes
   - Consider upgrade to SSD

2. **If disk slow:**
   - Upgrade to SSD (significant improvement)
   - Or accept longer backup time
   - Schedule during off-hours

3. **If CPU slow:**
   - Close other applications during backup
   - Schedule during low-usage periods
   - Consider hardware upgrade

4. **Verify completion:**
   - Even if slow, verify backup completes
   - Check verification passes
   - Slow but successful is acceptable

### High Memory Usage During Backup

**Symptom:**
- System memory usage spikes during backup
- Other applications slow down
- Out of memory errors

**Cause:**
- Large files being encrypted in memory
- Python memory management
- Insufficient RAM

**Diagnosis:**
```cmd
# Check memory usage
wmic OS get TotalVisibleMemorySize,FreePhysicalMemory

# Monitor during backup
# (Open Task Manager, watch Memory %)
```

**Solution:**

1. **If RAM < 4 GB:**
   - Upgrade RAM
   - Close other applications during backup
   - Acceptable to use swap, but slower

2. **If RAM > 4 GB:**
   - Should handle typical backup fine
   - Check for memory leaks (unusual)
   - Review application logs

3. **Workaround:**
   - Schedule backups during low-usage periods
   - Restart service before backup (clears memory)
   - Accept temporary performance impact

---

## System Errors

### DPAPI Not Available

**Symptom:**
- Cannot setup password
- Error: "DPAPI not available"
- Error: "Windows only feature"

**Cause:**
- Not running on Windows
- PowerShell not available
- Windows version incompatible

**Diagnosis:**
```cmd
# Check OS
systeminfo | findstr "OS Name"

# Check PowerShell
powershell -Command "Write-Output 'OK'"
```

**Solution:**

1. **Verify Windows:**
   - DPAPI requires Windows
   - Windows Server 2016+ recommended
   - Windows 10/11 also supported

2. **Verify PowerShell:**
   - Must be installed
   - Version 5.1+ required
   - Try: `powershell -Version 5.1`

3. **If running Linux:**
   - Backup system requires Windows
   - DPAPI unavailable on Linux
   - Cannot use password protection feature

### Catalog Database Corrupted

**Symptom:**
- Cannot view backup history
- Error: "Catalog database error"
- Backup list empty despite files present

**Cause:**
- Catalog database (.db file) corrupted
- Disk error
- Improper shutdown

**Diagnosis:**
```cmd
# Check catalog file
dir .private\backup-catalog.db

# Try catalog verify
backup-catalog.exe verify
```

**Solution:**

1. **Rebuild catalog:**
   ```cmd
   backup-catalog.exe rebuild
   ```
   - Scans all backup archives
   - Recreates catalog from archives
   - May take several minutes

2. **Verify rebuild:**
   - Check Backups dialog
   - History should be restored
   - Verify counts match archives

3. **If rebuild fails:**
   - Delete corrupted catalog
   - Create new empty catalog
   - New backups will populate catalog

### Certificate Errors After Restore

**Symptom:**
- HTTPS not working after restore
- Browser shows "Certificate Invalid"
- Cannot access dashboard

**Cause:**
- TLS certificate not restored correctly
- Certificate expired
- Certificate path wrong

**Diagnosis:**
```cmd
# Check certificate file
dir .private\*.pem
dir .private\*.key

# Check certificate expiration
# (Requires OpenSSL or PowerShell)
```

**Solution:**

1. **Verify certificate files restored:**
   - Check `.private/` directory
   - Should have cert.pem and key.pem
   - File permissions correct

2. **Regenerate certificate if needed:**
   - Run certificate generation script
   - Restart service
   - Accept new certificate in browser

3. **Temporary bypass:**
   - Use HTTP temporarily (not recommended)
   - Only for testing/emergency access
   - Restore HTTPS before production use

---

## Diagnostic Procedures

### Collecting Diagnostic Information

When contacting support, collect:

1. **Error messages** (exact text)
2. **Application logs:**
   ```cmd
   copy .private\logs\backup.log backup-log-%DATE%.txt
   ```

3. **Windows Event Log:**
   ```cmd
   wevtutil qe Application /q:"*[System[Provider[@Name='LANDashboard']]]" /f:text > event-log.txt
   ```

4. **System information:**
   ```cmd
   systeminfo > sysinfo.txt
   wmic diskdrive get model,size,status > diskinfo.txt
   ```

5. **Backup status:**
   ```cmd
   curl https://localhost:8443/api/backup/status > backup-status.json
   ```

6. **Steps to reproduce** (what you did before error occurred)

### Log Analysis

**Key log files:**
- `.private\logs\backup.log` - Backup operations
- `.private\logs\application.log` - General application
- Windows Event Log - System events

**What to look for:**
```
# Errors
type backup.log | findstr "ERROR"

# Warnings
type backup.log | findstr "WARN"

# Specific operation
type backup.log | findstr "2026-12-10"

# Password operations (should NOT show password value)
type backup.log | findstr "password"
```

### Performance Profiling

If backup slow:

1. **Time each phase:**
   - Start time
   - Capture complete time
   - Encryption complete time
   - Verification complete time
   - Total time

2. **Measure throughput:**
   - Dataset size / total time = MB/s
   - Compare to expected (10-50 MB/s typical)

3. **Identify bottleneck:**
   - Capture slow → Disk read speed
   - Encryption slow → CPU speed
   - Verification slow → Disk write speed

---

## Escalation

### When to Escalate

Escalate to technical support if:

- Issue persists after following this guide
- Data loss risk
- Cannot restore from backup
- Security concern
- Repeated failures

### What to Provide

**Required information:**
1. Diagnostic bundle (logs, system info)
2. Steps attempted
3. Results of diagnostic procedures
4. Impact assessment (users affected, data at risk)
5. Contact information

### Emergency Escalation

**Immediate escalation if:**
- Cannot restore from any backup
- Recovery password lost
- Data corruption detected
- Security breach suspected

**Emergency contacts:**
- System Administrator: [Phone]
- IT Manager: [Phone]
- Technical Support: [Phone]

---

## Prevention

### Best Practices to Avoid Issues

1. **Regular verification:**
   - Test backups monthly
   - Verify restoration quarterly
   - Check disk space weekly

2. **Proper documentation:**
   - Document password securely
   - Maintain off-computer copies
   - Keep procedure manuals updated

3. **Maintenance schedule:**
   - Clean up old logs
   - Monitor disk space
   - Update system regularly
   - Replace aging hardware

4. **Training:**
   - Train backup operators
   - Document procedures
   - Practice restore drills
   - Review troubleshooting guide

5. **Monitoring:**
   - Check backup completion daily
   - Monitor for failures
   - Review logs weekly
   - Act on warnings promptly

---

**Last Updated:** 10 December 2026  
**Version:** 1.0  
**Feedback:** Report inaccuracies or missing issues to documentation maintainer
