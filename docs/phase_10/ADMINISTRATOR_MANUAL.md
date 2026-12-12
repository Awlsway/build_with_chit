# Administrator Manual

**Phase 10: Installation & Packaging**  
**Last Updated:** December 11, 2026

---

## Overview

This manual provides guidance for day-to-day administration of the LAN Dashboard system. It covers routine operations, user management, backup management, security best practices, and system maintenance.

**Target Audience:** System administrators, IT staff responsible for LAN Dashboard operation

---

## Table of Contents

1. [Daily Operations](#daily-operations)
2. [User Management](#user-management)
3. [Backup Management](#backup-management)
4. [Database Maintenance](#database-maintenance)
5. [Log Management](#log-management)
6. [Security Best Practices](#security-best-practices)
7. [Update Procedures](#update-procedures)
8. [Monitoring and Health Checks](#monitoring-and-health-checks)

---

## Daily Operations

### Starting the System

**Normal Operation:**
- Service starts automatically on Windows boot
- No manual intervention required

**Manual Start:**
```powershell
# Start service
Start-Service LANDashboard

# Verify service is running
Get-Service LANDashboard
```

**Verify System Health:**
1. Open browser: `http://localhost:8000` (from server)
2. Check data source status indicator (top of page when logged in)
3. Verify reports load correctly

---

### Stopping the System

**Planned Maintenance:**
```powershell
# Stop service gracefully
Stop-Service LANDashboard

# Wait for confirmation
Get-Service LANDashboard
# Should show Status: Stopped
```

**Emergency Stop:**
```powershell
# Force stop if service hangs
Stop-Service LANDashboard -Force

# Or kill process directly
Get-Process backend | Stop-Process -Force
```

---

### Restarting the System

**After Configuration Changes:**
```powershell
# Restart service
Restart-Service LANDashboard

# Monitor startup in logs
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" -Wait -Tail 20
```

**Schedule Restarts:**
```powershell
# Schedule weekly restart (Sunday 2:00 AM)
$action = New-ScheduledTaskAction -Execute "PowerShell.exe" `
    -Argument "-Command Restart-Service LANDashboard"
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 2:00AM
Register-ScheduledTask -TaskName "LAN Dashboard Weekly Restart" `
    -Action $action -Trigger $trigger -RunLevel Highest
```

---

## User Management

### Creating Users

**Via Web Interface (Recommended):**
1. Login as administrator
2. Navigate to **User Management** (top menu)
3. Click **Add User**
4. Fill in details:
   - Username (lowercase, no spaces)
   - Full name
   - Role (Admin or Officer)
   - Password (12+ characters)
5. Click **Create**

**Password Requirements:**
- Minimum 12 characters
- Must contain uppercase and lowercase letters
- Must contain at least one number
- No common passwords (e.g., "Password123")

---

### User Roles

#### Administrator
**Permissions:**
- Full system access
- Create/edit/delete users
- Configure reporting year
- Access all reports and data
- Manage backups
- View audit logs
- Upload/delete documents
- Manage supervision records

**When to Grant:**
- IT administrators
- System owners
- Trusted senior staff

#### Officer
**Permissions:**
- View all reports (read-only)
- Cannot modify users
- Cannot configure system
- Cannot manage backups
- Cannot delete documents
- Limited supervision access (view only)

**When to Grant:**
- General users
- Reporting staff
- Read-only access needs

---

### Resetting Passwords

**Administrator Resets Other User:**
1. Login as administrator
2. Navigate to **User Management**
3. Find user in list
4. Click **Reset Password**
5. Enter new password
6. Click **Save**
7. Notify user of new password (via secure channel)

**User Forgot Password:**
- Administrator must reset (no self-service password reset)
- User proves identity before reset
- Encourage user to change password after first login

**Administrator Forgot Password:**
- If other admin exists: That admin resets password
- If no other admin: See emergency recovery procedure

**Emergency Recovery (No Admins Available):**
```powershell
# WARNING: This deletes all users and requires first-admin setup

# 1. Stop service
Stop-Service LANDashboard

# 2. Backup accounts database
Copy-Item "C:\ProgramData\LANDashboard\.private\accounts.db" `
    "C:\ProgramData\LANDashboard\.private\accounts.db.backup"

# 3. Delete accounts database
Remove-Item "C:\ProgramData\LANDashboard\.private\accounts.db"

# 4. Restart service
Start-Service LANDashboard

# 5. Navigate to http://localhost:8000
# 6. Complete first-admin setup with new password

# Note: All previous users are lost. Recreate manually.
```

---

### Disabling Users

**Temporary Suspension:**
- Currently not supported (future feature)
- Workaround: Reset password to random value and don't share

**Permanent Removal:**
1. Navigate to **User Management**
2. Find user
3. Click **Delete**
4. Confirm deletion
5. User is removed from system (audit logs preserved)

---

### Viewing User Activity

**Audit Log Access:**
1. Login as administrator
2. Navigate to **Audit Log** (admin menu)
3. Filter by:
   - Username
   - Date range
   - Event type (login, logout, user created, etc.)

**Common Audit Events:**
- `identity.login.success` - Successful login
- `identity.login.failed` - Failed login attempt
- `identity.user.created` - New user created
- `identity.user.deleted` - User deleted
- `identity.password.changed` - Password changed
- `backup.created` - Backup created
- `backup.restored` - Backup restored

---

## Backup Management

### Configuring Backup Password

**First-Time Setup:**
1. Login as administrator
2. Navigate to **Backup** section
3. Click **Set Backup Password**
4. Enter strong password (12+ characters)
5. Confirm password
6. Click **Save**

**Security Notes:**
- Password is encrypted with Windows DPAPI
- Password is tied to Windows user account that set it
- Moving to different server requires password reset
- **Document password in secure location** (password manager, safe)

---

### Manual Backups

**Creating Backup:**
1. Navigate to **Backup** section
2. Click **Backup Now**
3. Wait for completion (10-30 seconds)
4. Verify success message

**Backup Contents:**
- User accounts database
- Audit log database
- Supervision records database
- Outreach data database
- Document metadata database
- Uploaded document files

**Backup Format:**
- Encrypted with AES-256-GCM
- Compressed (reduces size ~50%)
- File extension: `.lanbackup`
- Stored in: `C:\ProgramData\LANDashboard\.private\backups\`

---

### Scheduled Backups

**Default Schedule:**
- Daily at 5:00 PM (server time)
- Automatic, no intervention required

**Verify Scheduled Backup:**
1. Check **Backup History** section daily
2. Ensure new backup created each day
3. Check file size is reasonable (not 0 bytes)

**If Scheduled Backup Fails:**
- Check service is running: `Get-Service LANDashboard`
- Review logs for errors
- Run manual backup to test
- See [Troubleshooting Guide](TROUBLESHOOTING.md)

---

### Backup Retention

**Default Policy:**
- Keep last 20 backups
- Automatically deletes oldest when exceeding 20
- Approximately 20 days of history

**Managing Old Backups:**
1. Navigate to **Backup History**
2. Review backup list
3. Delete individual backups if needed:
   - Select backup
   - Click **Delete**
   - Confirm

**Recommended Retention:**
- Production: Keep 30 days (adjust policy)
- Monthly: Copy one backup off-site for archival
- Major changes: Create manual backup before/after

---

### Restoring from Backup

**Restore Procedure:**

⚠️ **WARNING:** Restore overwrites current data. All changes since backup will be lost.

1. **Before Restore:**
   - Create current backup (optional safety measure)
   - Notify users (restore requires brief downtime)
   - Document reason for restore

2. **Perform Restore:**
   - Navigate to **Backup** section
   - Select backup from history
   - Click **Restore**
   - Enter backup password
   - Confirm restore
   - Wait for completion (15-45 seconds)

3. **After Restore:**
   - Verify data restored correctly
   - Check all reports load
   - Notify users system is available
   - Review audit log for verification

**Restore Testing:**
- Recommend testing restore procedure quarterly
- Use test/development environment (not production)
- Verifies backups are working correctly

---

### Off-Site Backup Copies

**Monthly Archive Procedure:**
1. Navigate to **Backup History**
2. Select most recent backup
3. Note filename (e.g., `backup-2026-12-11-170000.lanbackup`)
4. Copy file to off-site location:
   ```powershell
   # Copy to network share
   Copy-Item "C:\ProgramData\LANDashboard\.private\backups\backup-*.lanbackup" `
       "\\fileserver\offsite-backups\LANDashboard\"
   
   # Or copy to external drive
   Copy-Item "C:\ProgramData\LANDashboard\.private\backups\backup-*.lanbackup" `
       "E:\Backups\LANDashboard\"
   ```
5. Verify copy completed successfully
6. Test restore from off-site copy (quarterly)

**Off-Site Storage Recommendations:**
- Different physical location than server
- Secure storage (encrypted drive or secure facility)
- Regular rotation (monthly copies for 12 months)
- Document backup password separately

---

## Database Maintenance

### Database File Locations

**Application Databases (SQLite):**
- Accounts: `C:\ProgramData\LANDashboard\.private\accounts.db`
- Audit Log: `C:\ProgramData\LANDashboard\.private\audit.db`
- Supervision: `C:\ProgramData\LANDashboard\.private\supervision.db`
- Outreach: `C:\ProgramData\LANDashboard\.private\outreach.db`
- Backup Catalog: `C:\ProgramData\LANDashboard\.private\backups\catalog.db`

**Source Databases (Access):**
- MIS: As configured in config.toml
- LMIS: As configured in config.toml

---

### Database Size Monitoring

**Check Database Sizes:**
```powershell
# Application databases
Get-ChildItem "C:\ProgramData\LANDashboard\.private\*.db" | 
    Select-Object Name, @{Name="Size(MB)";Expression={$_.Length/1MB}}

# Backup archives
Get-ChildItem "C:\ProgramData\LANDashboard\.private\backups\*.lanbackup" | 
    Measure-Object -Property Length -Sum | 
    Select-Object @{Name="Total(MB)";Expression={$_.Sum/1MB}}
```

**Expected Sizes:**
- accounts.db: 1-10 MB (depends on user count)
- audit.db: 10-100 MB (grows over time)
- supervision.db: 5-50 MB (depends on usage)
- outreach.db: 10-200 MB (depends on mobile data volume)
- Backup archives: 20-100 MB each

**When to Investigate:**
- Sudden size increases (10x growth)
- audit.db > 500 MB (consider archival)
- outreach.db > 1 GB (review retention)

---

### Database Optimization

**SQLite VACUUM (Reclaim Space):**
```powershell
# Stop service first
Stop-Service LANDashboard

# Vacuum databases (requires sqlite3.exe)
sqlite3 "C:\ProgramData\LANDashboard\.private\accounts.db" "VACUUM;"
sqlite3 "C:\ProgramData\LANDashboard\.private\audit.db" "VACUUM;"

# Restart service
Start-Service LANDashboard
```

**When to VACUUM:**
- After deleting many records
- Database performance degradation
- Disk space recovery needed

**Frequency:**
- Quarterly for most deployments
- Monthly if heavy usage

---

### Audit Log Archival

**Recommended Procedure:**
```powershell
# Stop service
Stop-Service LANDashboard

# Backup current audit.db
Copy-Item "C:\ProgramData\LANDashboard\.private\audit.db" `
    "C:\Archive\LANDashboard\audit-2026-Q4.db"

# Delete old entries (requires sqlite3.exe)
# Example: Keep only last 90 days
$cutoff = (Get-Date).AddDays(-90).ToString("yyyy-MM-dd")
sqlite3 "C:\ProgramData\LANDashboard\.private\audit.db" `
    "DELETE FROM audit_log WHERE timestamp < '$cutoff';"

# Optimize database
sqlite3 "C:\ProgramData\LANDashboard\.private\audit.db" "VACUUM;"

# Restart service
Start-Service LANDashboard
```

**Frequency:**
- Annually for most deployments
- Keep 1-2 years in active database
- Archive older years to separate files

---

## Log Management

### Log File Locations

**Application Logs:**
- Current: `C:\ProgramData\LANDashboard\logs\lan-dashboard.log`
- Rotated: `lan-dashboard.log.1` through `lan-dashboard.log.8`

**Service Logs:**
- WinSW Output: `C:\Program Files\LANDashboard\service\winsw.out.log`
- WinSW Errors: `C:\Program Files\LANDashboard\service\winsw.err.log`

---

### Log Rotation

**Automatic Rotation:**
- Triggers when log reaches 10 MB
- Keeps 8 historical files
- Total maximum: ~80 MB
- No manual intervention required

**Manual Cleanup (if needed):**
```powershell
# Delete old rotated logs
Remove-Item "C:\ProgramData\LANDashboard\logs\lan-dashboard.log.[6-8]"
```

---

### Reviewing Logs

**View Recent Logs:**
```powershell
# Last 50 lines
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" -Tail 50

# Follow log in real-time
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" -Wait -Tail 20
```

**Search for Errors:**
```powershell
# Find all errors
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" | 
    Select-String "ERROR"

# Find recent errors (today)
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" | 
    Select-String "ERROR" | 
    Where-Object {$_ -match (Get-Date -Format "yyyy-MM-dd")}
```

**Common Log Entries:**
- `INFO: Application starting` - Service startup
- `INFO: Data sources loaded` - Database connection successful
- `INFO: Backup completed` - Scheduled backup finished
- `WARNING: Session expired` - User session timeout (normal)
- `ERROR: Database connection failed` - Requires investigation

---

### Log Retention

**Recommended Practice:**
- Keep 90 days of logs on server
- Archive older logs to network storage
- Compress archived logs

**Monthly Archive Script:**
```powershell
# Archive logs older than 30 days
$archivePath = "\\fileserver\logs\LANDashboard\$(Get-Date -Format 'yyyy-MM')"
New-Item -ItemType Directory -Force -Path $archivePath

# Copy and compress
Get-ChildItem "C:\ProgramData\LANDashboard\logs\lan-dashboard.log.*" | 
    Where-Object {$_.LastWriteTime -lt (Get-Date).AddDays(-30)} | 
    ForEach-Object {
        Compress-Archive -Path $_.FullName -DestinationPath "$archivePath\$($_.Name).zip"
        Remove-Item $_.FullName
    }
```

---

## Security Best Practices

### Password Policies

**User Passwords:**
- Minimum 12 characters
- Complexity requirements enforced
- Change passwords quarterly
- No password reuse

**Backup Password:**
- Minimum 12 characters
- Store in password manager or secure safe
- Document separately from server
- Change annually or after staff turnover

---

### Account Security

**Administrator Accounts:**
- Create multiple admin accounts (redundancy)
- Use unique passwords for each admin
- Review admin list quarterly
- Remove ex-staff promptly

**Officer Accounts:**
- Grant minimum necessary access
- Review user list quarterly
- Remove inactive accounts
- Document account purpose

---

### Audit Log Monitoring

**Weekly Review:**
1. Check for failed login attempts
   ```sql
   SELECT * FROM audit_log 
   WHERE event_type = 'identity.login.failed'
   AND timestamp > datetime('now', '-7 days');
   ```
2. Review user creation/deletion events
3. Check backup success/failure
4. Investigate suspicious activity

**Alert Conditions:**
- Multiple failed logins (possible brute force)
- User account created outside business hours
- Backup failures
- Database connection errors

---

### Network Security

**Firewall Configuration:**
```powershell
# Restrict access to port 8000 to internal network only
New-NetFirewallRule -DisplayName "LAN Dashboard - Internal Only" `
    -Direction Inbound -LocalPort 8000 -Protocol TCP `
    -Action Allow -RemoteAddress 192.168.0.0/16 -Profile Domain,Private
```

**HTTPS Enforcement:**
- Configure reverse proxy (IIS, nginx)
- Obtain valid SSL certificate
- Redirect HTTP to HTTPS
- Use HSTS headers

---

### File System Security

**Permissions:**
```powershell
# Data directory: Service account only
icacls "C:\ProgramData\LANDashboard" /inheritance:r
icacls "C:\ProgramData\LANDashboard" /grant "LANDashboardService:(OI)(CI)F"
icacls "C:\ProgramData\LANDashboard" /grant "Administrators:(OI)(CI)F"

# Remove Users group access
icacls "C:\ProgramData\LANDashboard" /remove "Users"
```

**Backup Encryption:**
- Always use strong backup password
- Encrypt backup copies at rest
- Use encrypted channels for transfer (SMB3, SFTP)

---

## Update Procedures

### Applying Updates

**Before Update:**
1. **Review release notes** - Understand changes and requirements
2. **Create backup** - Full backup before update
3. **Schedule maintenance window** - Notify users of downtime
4. **Test on non-production** - If available

**Update Steps:**
```powershell
# 1. Create backup
# (Via web interface or manual backup command)

# 2. Stop service
Stop-Service LANDashboard

# 3. Backup current installation
Copy-Item "C:\Program Files\LANDashboard" `
    "C:\Program Files\LANDashboard.backup" -Recurse

# 4. Run update script
.\update.ps1 -Version "1.1.0"

# 5. Verify config.toml preserved
Get-Content "C:\Program Files\LANDashboard\config.toml"

# 6. Start service
Start-Service LANDashboard

# 7. Verify startup
Get-Service LANDashboard
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" -Tail 20

# 8. Test functionality
# - Login
# - Load reports
# - Create backup
```

**After Update:**
1. Verify all reports work
2. Check backup system operational
3. Review audit log for errors
4. Notify users system is available

---

### Rollback Procedure

**If Update Fails:**
```powershell
# 1. Stop service
Stop-Service LANDashboard

# 2. Restore previous version
Remove-Item "C:\Program Files\LANDashboard" -Recurse -Force
Copy-Item "C:\Program Files\LANDashboard.backup" `
    "C:\Program Files\LANDashboard" -Recurse

# 3. Restore from backup (if database changes)
# (Via web interface after service starts)

# 4. Start service
Start-Service LANDashboard

# 5. Verify functionality restored
```

---

## Monitoring and Health Checks

### Daily Checks

**Automated Monitoring Script:**
```powershell
# Save as: Check-LANDashboardHealth.ps1

# Check service status
$service = Get-Service LANDashboard
if ($service.Status -ne 'Running') {
    Write-Warning "Service is not running!"
    # Send alert email or notification
}

# Check recent errors in logs
$errors = Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" | 
    Select-String "ERROR" | 
    Where-Object {$_ -match (Get-Date -Format "yyyy-MM-dd")}

if ($errors.Count -gt 0) {
    Write-Warning "Errors found in logs: $($errors.Count)"
    $errors | Out-File "C:\Temp\dashboard-errors.txt"
}

# Check disk space
$drive = Get-PSDrive C
$freeGB = [math]::Round($drive.Free / 1GB, 2)
if ($freeGB -lt 5) {
    Write-Warning "Low disk space: $freeGB GB free"
}

# Check backup was created today
$todayBackup = Get-ChildItem "C:\ProgramData\LANDashboard\.private\backups" | 
    Where-Object {$_.LastWriteTime -gt (Get-Date).Date}

if ($todayBackup.Count -eq 0) {
    Write-Warning "No backup created today"
}
```

**Schedule Daily Check:**
```powershell
# Run health check daily at 6:00 AM
$action = New-ScheduledTaskAction -Execute "PowerShell.exe" `
    -Argument "-File C:\Scripts\Check-LANDashboardHealth.ps1"
$trigger = New-ScheduledTaskTrigger -Daily -At 6:00AM
Register-ScheduledTask -TaskName "LAN Dashboard Health Check" `
    -Action $action -Trigger $trigger
```

---

### Weekly Checks

- [ ] Review audit log for suspicious activity
- [ ] Check database sizes
- [ ] Verify backup history (7 backups for 7 days)
- [ ] Review user accounts (remove inactive)
- [ ] Check disk space trends

---

### Monthly Checks

- [ ] Review and archive old logs
- [ ] Off-site backup copy created
- [ ] Review security patches
- [ ] Update documentation (if procedures changed)
- [ ] Test backup restore (quarterly)

---

## Disaster Recovery

### Scenario: Server Failure

**Recovery Steps:**
1. Build new server (same OS version)
2. Install LAN Dashboard (see INSTALLATION_GUIDE.md)
3. Copy config.toml from old server
4. Restore from most recent backup
5. Set environment variables (passwords)
6. Start service and verify

---

### Scenario: Database Corruption

**Recovery Steps:**
1. Stop service
2. Identify corrupted database (check logs)
3. Remove corrupted database file
4. Restore from backup (restores all databases)
5. Start service
6. Verify data integrity

---

### Scenario: Forgotten Backup Password

**Recovery:**
- **No recovery possible** - Backups cannot be decrypted
- Prevention: Document password in multiple secure locations
- Future: Create new backups with new password

---

## Support and Resources

### Internal Documentation

- [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) - Configuration options
- [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md) - Hardware/software requirements
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues
- [UPGRADE_GUIDE.md](UPGRADE_GUIDE.md) - Version upgrade procedures

### Contact Information

- System Owner: [Contact Details]
- IT Support: [Contact Details]
- Vendor Support: [Contact Details]

---

**Last Updated:** December 11, 2026  
**Review Frequency:** Quarterly or after major updates
