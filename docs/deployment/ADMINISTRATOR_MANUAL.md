# LAN Dashboard - Administrator Manual

**Version:** 2.0  
**Last Updated:** December 2026  
**Audience:** System Administrators, Database Administrators

---

## Table of Contents

1. [Introduction](#introduction)
2. [Service Management](#service-management)
3. [User Administration](#user-administration)
4. [Backup and Restore](#backup-and-restore)
5. [Database Maintenance](#database-maintenance)
6. [Log Management](#log-management)
7. [Security Administration](#security-administration)
8. [Monthly Data Updates](#monthly-data-updates)
9. [Dashboard Updates](#dashboard-updates)
10. [Performance Monitoring](#performance-monitoring)
11. [Common Administrative Tasks](#common-administrative-tasks)

---

## Introduction

This manual provides comprehensive guidance for day-to-day administration of the LAN Dashboard. As an administrator, you are responsible for:

- Managing the Windows service
- Creating and managing user accounts
- Performing backups and restores
- Maintaining databases and logs
- Applying monthly data updates
- Applying dashboard software updates
- Monitoring system health and performance

**Related Documentation:**
- [Configuration Reference](CONFIGURATION_REFERENCE.md) - Configuration options
- [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md) - Problem resolution
- [Update Guide](UPDATE_GUIDE.md) - Detailed update procedures

---

## Service Management

The LAN Dashboard runs as a Windows service named "LANDashboard" that starts automatically with Windows.

### Service Overview

**Service Name:** LANDashboard  
**Display Name:** LAN Dashboard  
**Startup Type:** Automatic  
**Service Account:** Local System (default) or custom account  
**Executable:** `C:\Program Files\LAN Dashboard\service\lan-dashboard-service.exe` (WinSW wrapper)

### Starting the Service

**Method 1: Using management script (Recommended)**

```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\start-service.ps1
```

The script will:
- Check if service is already running
- Start the service
- Wait for startup (up to 30 seconds)
- Verify HTTP endpoint is responding
- Display status

**Method 2: Using PowerShell**

```powershell
Start-Service -Name "LANDashboard"
```

**Method 3: Using Windows Services GUI**

1. Press `Windows + R`
2. Type `services.msc` and press Enter
3. Find "LAN Dashboard"
4. Right-click and select "Start"

**Expected output:**
```
Starting LAN Dashboard service...
Waiting for service to start...
✓ Service started successfully
✓ HTTP endpoint responding
Service status: Running
```

### Stopping the Service

**Method 1: Using management script (Recommended)**

```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\stop-service.ps1
```

**Method 2: Using PowerShell**

```powershell
Stop-Service -Name "LANDashboard"
```

**Method 3: Using Windows Services GUI**

1. Open Services (services.msc)
2. Find "LAN Dashboard"
3. Right-click and select "Stop"

**When to stop the service:**
- Before editing configuration files
- Before applying updates
- Before performing database maintenance
- When troubleshooting issues

⚠️ **Important:** Stopping the service makes the dashboard inaccessible to all users.

### Restarting the Service

**After configuration changes:**

```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\stop-service.ps1
.\start-service.ps1
```

**Quick restart:**

```powershell
Restart-Service -Name "LANDashboard"
```

### Checking Service Status

**Using PowerShell:**

```powershell
Get-Service -Name "LANDashboard"
```

**Output:**
```
Status   Name               DisplayName
------   ----               -----------
Running  LANDashboard       LAN Dashboard
```

**Detailed status:**

```powershell
Get-Service -Name "LANDashboard" | Select-Object *
```

**Check if endpoint is responding:**

```powershell
Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing
```

Expected: `StatusCode: 200`

### Service Startup Troubleshooting

**Service won't start:**

1. Check event logs:
   ```powershell
   Get-EventLog -LogName Application -Source "LANDashboard" -Newest 10
   ```

2. Check service logs:
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 50
   ```

3. Verify configuration file is valid
4. Check ACE driver is installed
5. Verify MIS/LMIS database paths are correct

See [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md) for detailed diagnostics.

---

## User Administration

Manage user accounts, roles, and permissions through the dashboard web interface or PowerShell.

### User Roles

| Role | Permissions | Typical Users |
|------|-------------|---------------|
| **Administrator** | Full access: user management, configuration, backups, all reports | IT administrators, database managers |
| **Officer** | View and generate reports, export data, manage supervision records | Health officers, program managers |
| **Assistant** | View reports, limited data entry | Data entry staff, assistants |
| **Guest** | Read-only access to basic reports | Visitors, stakeholders |

### Creating User Accounts

**Via Web Interface (Recommended):**

1. Log in as Administrator
2. Navigate to **Administration** → **Users**
3. Click **Add User**
4. Fill in user details:
   - Username (3-50 characters, alphanumeric + underscore)
   - Full name
   - Email (optional)
   - Role (select from dropdown)
   - Password (minimum 12 characters)
5. Click **Create User**

**[Screenshot placeholder: User creation form]**

**Via PowerShell (Advanced):**

```powershell
# Connect to database
$dbPath = "C:\Program Files\LAN Dashboard\backend\.private\accounts.db"
$conn = New-Object System.Data.SQLite.SQLiteConnection("Data Source=$dbPath")
$conn.Open()

# Hash password (requires bcrypt - example only)
$username = "jsmith"
$passwordHash = "..." # Use bcrypt with cost factor 12

# Insert user
$cmd = $conn.CreateCommand()
$cmd.CommandText = @"
INSERT INTO users (username, password_hash, role, created_at, is_active)
VALUES (@username, @hash, @role, datetime('now'), 1)
"@
$cmd.Parameters.AddWithValue("@username", $username)
$cmd.Parameters.AddWithValue("@hash", $passwordHash)
$cmd.Parameters.AddWithValue("@role", "officer")
$cmd.ExecuteNonQuery()

$conn.Close()
```

⚠️ **Note:** PowerShell method requires SQLite tools and proper password hashing. Web interface is strongly recommended.

### Password Requirements

All user passwords must meet these requirements:

- Minimum 12 characters
- At least one uppercase letter (A-Z)
- At least one lowercase letter (a-z)
- At least one digit (0-9)
- At least one special character (!@#$%^&*)

**Example valid passwords:**
- `Dashboard@2026!Secure`
- `MyP@ssw0rd12345`
- `Admin#User$2026`

### Resetting User Passwords

**Via Web Interface:**

1. Log in as Administrator
2. Navigate to **Administration** → **Users**
3. Find the user
4. Click **Reset Password**
5. Enter new password
6. Confirm password
7. Click **Save**

**Emergency password reset (if admin locked out):**

1. Stop the service
2. Access the accounts.db database directly (requires SQLite tools)
3. Update password_hash for admin user
4. Restart service

**Contact support or IT department for emergency resets.**

### Deactivating User Accounts

**To temporarily disable an account:**

1. Navigate to **Administration** → **Users**
2. Find the user
3. Click **Edit**
4. Uncheck **Active**
5. Click **Save**

Deactivated users cannot log in but their account data is preserved.

### Deleting User Accounts

⚠️ **Warning:** Deletion is permanent. Consider deactivating instead.

**To permanently delete:**

1. Navigate to **Administration** → **Users**
2. Find the user
3. Click **Delete**
4. Confirm deletion

**What happens:**
- User account is removed
- Active sessions are invalidated
- Audit log entries are preserved (linked to deleted user ID)

### Viewing Active Sessions

**To see who's currently logged in:**

1. Navigate to **Administration** → **Active Sessions**
2. View list showing:
   - Username
   - Login time
   - Last activity
   - IP address
   - Browser/device

**To terminate a session:**

1. Find the session
2. Click **Terminate**
3. User will be logged out immediately

### Role Changes

**To change a user's role:**

1. Navigate to **Administration** → **Users**
2. Find the user
3. Click **Edit**
4. Select new role from dropdown
5. Click **Save**

Changes take effect immediately (user may need to log out and back in to see new permissions).

---

## Backup and Restore

Regular backups are critical for data protection and disaster recovery.

### Backup Overview

**What is backed up:**
- All SQLite databases (accounts, audit, supervision, outreach, backup_catalog, backup_jobs)
- Uploaded documents
- Configuration file (config.toml)

**What is NOT backed up:**
- MIS and LMIS databases (source data, managed separately)
- Backend executable and frontend files (can be reinstalled)
- Log files (too large, archived separately if needed)

**Backup format:**
- Encrypted archive (.encrypted file)
- AES-256-GCM encryption
- Compressed (gzip)
- Password-protected

### Automatic Backups

**Default schedule:** Daily at 5:00 PM

**To check backup schedule:**

1. Open configuration file:
   ```powershell
   notepad "C:\Program Files\LAN Dashboard\backend\config.toml"
   ```

2. Find `[backup]` section:
   ```toml
   [backup]
   schedule = "0 17 * * *"  # 5:00 PM daily
   ```

**To change backup schedule:**

1. Stop the service
2. Edit config.toml (see [Configuration Reference](CONFIGURATION_REFERENCE.md) for cron syntax)
3. Start the service

**Examples:**
```toml
# Daily at 11:00 PM
schedule = "0 23 * * *"

# Weekdays at 6:00 PM
schedule = "0 18 * * 1-5"

# Twice daily: 12:00 PM and 6:00 PM
schedule = "0 12,18 * * *"

# Weekly on Sunday at 2:00 AM
schedule = "0 2 * * 0"
```

### Manual Backup

**Via Web Interface (Recommended):**

1. Log in as Administrator
2. Navigate to **Administration** → **Backup & Restore**
3. Click **Create Backup Now**
4. Wait for completion (progress bar shown)
5. Backup appears in catalog with timestamp

**Via PowerShell:**

```powershell
# Trigger backup API endpoint
$credentials = Get-Credential
Invoke-WebRequest -Uri "https://localhost:8000/api/admin/backup/create" `
                  -Method POST `
                  -Credential $credentials `
                  -UseBasicParsing
```

**Backup location:**
```
C:\Program Files\LAN Dashboard\backend\.private\backups\
```

**Backup filename format:**
```
backup-2026-12-11-170000.encrypted
```

### Viewing Backup Catalog

**Via Web Interface:**

1. Navigate to **Administration** → **Backup & Restore**
2. View list of all backups showing:
   - Date and time
   - Size
   - Status (complete, failed, corrupted)
   - Verification status

**Via PowerShell:**

```powershell
# List backup files
Get-ChildItem "C:\Program Files\LAN Dashboard\backend\.private\backups\*.encrypted" |
    Select-Object Name, Length, LastWriteTime |
    Format-Table -AutoSize
```

### Backup Retention

**Default retention:** 90 days

Old backups are automatically deleted according to the retention policy.

**To change retention:**

1. Edit config.toml:
   ```toml
   [backup]
   retention_days = 90  # Change this value
   ```

2. Restart service

**Recommended retention periods:**
- Minimum: 30 days
- Standard: 90 days (3 months)
- Extended: 180 days (6 months)
- Long-term: 365 days (1 year)

### Restoring from Backup

**Prerequisites:**
- Backup password (set during installation)
- Backup archive file (.encrypted)
- Administrator access
- Service stopped

**Restoration procedure:**

1. **Stop the service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\stop-service.ps1
   ```

2. **Run restore script:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\scripts"
   .\restore-backup.ps1 -BackupFile "path\to\backup-2026-12-11-170000.encrypted"
   ```

3. **Enter backup password when prompted**

4. **Confirm restoration:**
   ```
   This will REPLACE current data with backup from 2026-12-11 17:00:00.
   Current data will be backed up to .private/backups/pre-restore-backup-*.encrypted
   
   Continue? (Y/N):
   ```

5. **Wait for restoration:**
   ```
   Decrypting backup archive...
   Extracting files...
   Restoring accounts.db...
   Restoring audit.db...
   Restoring supervision.db...
   Restoring outreach.db...
   Restoring backup_catalog.db...
   Restoring backup_jobs.db...
   Restoring documents...
   
   ✓ Restoration complete
   ```

6. **Start the service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\start-service.ps1
   ```

7. **Verify restoration:**
   - Log in to dashboard
   - Check data is from expected time period
   - Verify user accounts
   - Review audit log

### Backup Verification

**To verify backup integrity:**

1. Navigate to **Administration** → **Backup & Restore**
2. Find the backup
3. Click **Verify**
4. System checks:
   - File is readable
   - Decryption succeeds (using password)
   - Archive contents are valid
   - All expected files present

**Status indicators:**
- ✓ **Valid** - Backup is good
- ⚠️ **Warning** - Backup readable but minor issues
- ✗ **Corrupted** - Backup cannot be restored

**Recommendation:** Verify at least one backup weekly.

### Off-Site Backup Storage

**For disaster recovery, copy backup files to another location:**

```powershell
# Copy to network share
$source = "C:\Program Files\LAN Dashboard\backend\.private\backups"
$destination = "\\FileServer\Backups\LAN-Dashboard"
Copy-Item "$source\*.encrypted" -Destination $destination
```

**Setup scheduled task:**

1. Open Task Scheduler
2. Create new task
3. Trigger: Daily after backup time (e.g., 6:00 PM)
4. Action: Run PowerShell script to copy backups
5. Run as: Administrator account

**Important:** Backup files are encrypted, but protect the backup password separately.

---

## Database Maintenance

The LAN Dashboard uses SQLite databases that require minimal maintenance.

### Database Locations

```
C:\Program Files\LAN Dashboard\backend\.private\
├── accounts.db          (User accounts and sessions)
├── audit.db             (Audit trail)
├── supervision.db       (Supervision records)
├── outreach.db          (Outreach phone data)
├── backup_catalog.db    (Backup metadata)
└── backup_jobs.db       (Scheduled job state)
```

### Database Sizes

**Typical sizes:**
- accounts.db: 100 KB - 2 MB
- audit.db: 1 MB - 100 MB (grows continuously)
- supervision.db: 500 KB - 50 MB
- outreach.db: 1 MB - 20 MB
- backup_catalog.db: 100 KB - 1 MB
- backup_jobs.db: 50 KB - 500 KB

**Check database sizes:**

```powershell
Get-ChildItem "C:\Program Files\LAN Dashboard\backend\.private\*.db" |
    Select-Object Name, @{Name="Size (MB)"; Expression={[math]::Round($_.Length/1MB, 2)}} |
    Format-Table -AutoSize
```

### Database Optimization

**When to optimize:**
- audit.db grows above 100 MB
- Performance degrades
- After bulk deletions
- Monthly maintenance

**Optimization procedure:**

1. **Stop the service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\stop-service.ps1
   ```

2. **Run vacuum on each database:**
   ```powershell
   # Requires SQLite3 command-line tool
   cd "C:\Program Files\LAN Dashboard\backend\.private"
   
   sqlite3 accounts.db "VACUUM;"
   sqlite3 audit.db "VACUUM;"
   sqlite3 supervision.db "VACUUM;"
   sqlite3 outreach.db "VACUUM;"
   sqlite3 backup_catalog.db "VACUUM;"
   sqlite3 backup_jobs.db "VACUUM;"
   ```

3. **Start the service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\start-service.ps1
   ```

**What VACUUM does:**
- Reclaims unused space
- Rebuilds indexes
- Defragments database
- Can reduce file size by 20-50% after deletions

### Audit Log Cleanup

**The audit log grows continuously.** Older entries can be archived or deleted.

**To archive old audit entries:**

```sql
-- Export entries older than 1 year to CSV
sqlite3 -header -csv audit.db "SELECT * FROM audit_log WHERE created_at < date('now', '-1 year')" > audit_archive_2025.csv

-- Delete old entries
sqlite3 audit.db "DELETE FROM audit_log WHERE created_at < date('now', '-1 year')"

-- Reclaim space
sqlite3 audit.db "VACUUM;"
```

**Recommendation:** Archive audit logs annually, retain current year + previous 2 years.

### Database Integrity Check

**To verify database integrity:**

```powershell
# Check each database
sqlite3 accounts.db "PRAGMA integrity_check;"
sqlite3 audit.db "PRAGMA integrity_check;"
sqlite3 supervision.db "PRAGMA integrity_check;"
sqlite3 outreach.db "PRAGMA integrity_check;"
```

**Expected output:** `ok`

**If corruption detected:**

1. Stop service immediately
2. Restore from latest good backup
3. Investigate cause (disk errors, power failure, service crash)

---

## Log Management

The dashboard generates multiple log files for monitoring and troubleshooting.

### Log File Locations

```
C:\Program Files\LAN Dashboard\logs\
├── lan-dashboard-service.out.log       (Standard output)
├── lan-dashboard-service.err.log       (Error output)
└── lan-dashboard-service.wrapper.log   (Service wrapper log)
```

### Log Rotation

**Automatic rotation:** Logs rotate when they reach 10 MB

**Retention:** 8 historical files kept (oldest automatically deleted)

**Configuration:** Defined in `service\lan-dashboard-service.xml`:

```xml
<log mode="roll-by-size">
  <sizeThreshold>10240</sizeThreshold> <!-- 10 MB -->
  <keepFiles>8</keepFiles>
</log>
```

### Viewing Logs

**View recent entries:**

```powershell
# Last 50 lines of error log
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 50

# Last 50 lines of output log
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.out.log" -Tail 50
```

**Monitor logs in real-time:**

```powershell
# Watch error log
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Wait -Tail 20
```

**Search logs for errors:**

```powershell
# Find all ERROR entries
Select-String -Path "C:\Program Files\LAN Dashboard\logs\*.log" -Pattern "ERROR"

# Find specific error
Select-String -Path "C:\Program Files\LAN Dashboard\logs\*.log" -Pattern "Database connection failed"
```

### Log Levels

Logs are written at different severity levels (configured in config.toml):

| Level | When Used | Example |
|-------|-----------|---------|
| DEBUG | Detailed diagnostic info | `DEBUG: Loading MIS table: tblFacilities` |
| INFO | Normal operations | `INFO: Service started successfully` |
| WARNING | Potential issues | `WARNING: Backup taking longer than usual` |
| ERROR | Operation failures | `ERROR: Cannot open MIS database` |
| CRITICAL | Service failures | `CRITICAL: Unhandled exception, service stopping` |

### Log Analysis

**Common log patterns to monitor:**

**Service startup:**
```
INFO: LAN Dashboard service starting
INFO: Configuration loaded from config.toml
INFO: Database connections established
INFO: MIS data loaded: 2,128 rows
INFO: LMIS data loaded: 1,543 rows
INFO: HTTP server started on port 8000
INFO: Service ready
```

**User login:**
```
INFO: User login: jdoe from 192.168.1.50
```

**Failed login:**
```
WARNING: Failed login attempt for user: jdoe from 192.168.1.50
```

**Error condition:**
```
ERROR: Cannot open MIS database at D:/Data/MIS.accdb
ERROR: COM operation failed (0x80040e4d): Provider not found
```

**Performance issue:**
```
WARNING: Request took 5.2 seconds (threshold: 2.0s)
WARNING: MIS database query slow: 3.1 seconds
```

### Log Archiving

**Manual log archive:**

```powershell
# Create archive of old logs
$date = Get-Date -Format "yyyy-MM-dd"
$source = "C:\Program Files\LAN Dashboard\logs"
$archive = "C:\Archives\LAN-Dashboard-Logs-$date.zip"
Compress-Archive -Path "$source\*.log" -DestinationPath $archive
```

**Automatic archiving (scheduled task):**

Create monthly task to archive and clear old logs.

---

## Security Administration

### Password Policies

**Current password requirements:**
- Minimum 12 characters
- Complexity: uppercase, lowercase, digit, special character
- No dictionary words
- No username in password

**To enforce stronger policies:**

Modify validation logic in backend code (requires development).

### Session Management

**Session timeout:** Default 1 hour (configurable)

**To change session timeout:**

1. Edit config.toml:
   ```toml
   [security]
   session_timeout = 3600  # seconds
   ```

2. Restart service

**To terminate all active sessions:**

1. Stop service (terminates all sessions)
2. Clear sessions table:
   ```sql
   sqlite3 accounts.db "DELETE FROM sessions;"
   ```
3. Start service

**Use case:** Security incident, mass password reset, policy change.

### Account Lockout

**Lockout after failed attempts:** 5 attempts (default)  
**Lockout duration:** 30 minutes (default)

**To unlock a locked account:**

1. Navigate to **Administration** → **Users**
2. Find locked user (marked with 🔒)
3. Click **Unlock**

**To change lockout settings:**

Edit config.toml:
```toml
[security]
max_login_attempts = 5
lockout_duration = 1800  # seconds
```

### Audit Log Review

**Regular audit log review is recommended for security monitoring.**

**Key events to monitor:**

1. **Failed login attempts:**
   ```sql
   SELECT * FROM audit_log 
   WHERE event_type = 'login_failed' 
   ORDER BY created_at DESC 
   LIMIT 50;
   ```

2. **User account changes:**
   ```sql
   SELECT * FROM audit_log 
   WHERE event_type IN ('user_created', 'user_deleted', 'role_changed')
   ORDER BY created_at DESC;
   ```

3. **Configuration changes:**
   ```sql
   SELECT * FROM audit_log 
   WHERE event_type = 'config_modified'
   ORDER BY created_at DESC;
   ```

4. **After-hours access:**
   ```sql
   SELECT * FROM audit_log 
   WHERE event_type = 'login' 
     AND CAST(strftime('%H', created_at) AS INTEGER) NOT BETWEEN 6 AND 18
   ORDER BY created_at DESC;
   ```

### HTTPS Certificate

**The dashboard uses HTTPS for secure connections.**

**Default certificate:** Self-signed (browser warning expected)

**To install proper certificate:**

1. Obtain SSL certificate from Certificate Authority
2. Convert to PFX format
3. Update service configuration to use certificate
4. Restart service

**Certificate location:** Configured in backend startup code (requires code modification for custom cert).

---

## Monthly Data Updates

**The MIS and LMIS databases must be updated monthly with new data.**

### Update Overview

**What to update:**
- MIS database (.accdb file) with current month's data
- LMIS database (.accdb file) with current month's data

**When to update:**
- Beginning of each month (after data entry for previous month is complete)
- Or according to your reporting cycle

**How long:** 5-10 minutes (depending on file sizes)

### Update Procedure

**Step 1: Obtain Updated Database Files**

Get the updated MIS.accdb and LMIS.accdb files from your data entry team.

**Verify files:**
- Files can be opened in Microsoft Access
- Data includes expected month/year
- File sizes are reasonable (not 0 bytes)

**Step 2: Backup Current Databases**

```powershell
# Create backup folder
$backupDate = Get-Date -Format "yyyy-MM-dd"
$backupPath = "D:\Data\Backups\$backupDate"
New-Item -Path $backupPath -ItemType Directory -Force

# Copy current databases
Copy-Item "D:\Data\MIS.accdb" -Destination "$backupPath\MIS-backup.accdb"
Copy-Item "D:\Data\LMIS.accdb" -Destination "$backupPath\LMIS-backup.accdb"
```

**Step 3: Stop the Service**

```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\stop-service.ps1
```

⚠️ **Important:** Service must be stopped. Files cannot be replaced while in use.

**Step 4: Replace Database Files**

```powershell
# Replace MIS database
Copy-Item "\\Source\Updated\MIS.accdb" -Destination "D:\Data\MIS.accdb" -Force

# Replace LMIS database
Copy-Item "\\Source\Updated\LMIS.accdb" -Destination "D:\Data\LMIS.accdb" -Force
```

**Step 5: Verify File Permissions**

```powershell
# Service account needs Read permission
icacls "D:\Data\MIS.accdb" /grant "LANDashboardService:(R)"
icacls "D:\Data\LMIS.accdb" /grant "LANDashboardService:(R)"
```

(Replace "LANDashboardService" with your actual service account if using custom account)

**Step 6: Start the Service**

```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\start-service.ps1
```

**Step 7: Verify Data Loading**

1. Check service logs for successful loading:
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.out.log" -Tail 50
   ```

2. Expected log entries:
   ```
   INFO: MIS data loaded: 2,245 rows (113 added since last load)
   INFO: LMIS data loaded: 1,687 rows (144 added since last load)
   INFO: Service ready
   ```

3. Open dashboard in browser
4. Check a report to verify new data appears
5. Verify row counts match expected values

**Step 8: Notify Users**

Send notification to users:
```
Subject: LAN Dashboard Updated with [Month] Data

The LAN Dashboard has been updated with data for [Month Year].

New data is now available in all reports and KPIs.

If you notice any discrepancies, please contact [your contact info].
```

### Update Troubleshooting

**Service won't start after update:**

1. Check error log:
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 50
   ```

2. Common issues:
   - **"File not found"** - Check database paths in config.toml
   - **"Access denied"** - Check file permissions
   - **"COM operation failed"** - Database may be corrupted, restore backup
   - **"Invalid database"** - File may not be Access format

3. If errors persist, restore backup:
   ```powershell
   Copy-Item "$backupPath\MIS-backup.accdb" -Destination "D:\Data\MIS.accdb" -Force
   Copy-Item "$backupPath\LMIS-backup.accdb" -Destination "D:\Data\LMIS.accdb" -Force
   ```

**Data doesn't appear in dashboard:**

1. Verify files were actually replaced (check LastWriteTime):
   ```powershell
   Get-Item "D:\Data\MIS.accdb" | Select-Object Name, LastWriteTime
   ```

2. Check row counts in log match expected values

3. Clear browser cache and refresh

4. Check reporting year in config.toml matches data year

---

## Dashboard Updates

**Dashboard software updates** (not data) apply fixes and new features.

### Update Types

1. **Data updates** - Monthly MIS/LMIS file replacement (see previous section)
2. **Program updates** - Dashboard software updates (this section)

### When to Update

**Program updates are released for:**
- Bug fixes
- Security patches
- New features
- KPI calculation changes
- Performance improvements

**Update frequency:** As released by development team (quarterly typical)

### Update Procedure

**Prerequisites:**
- Update package received from development team
- Administrator access
- 15-30 minutes of downtime acceptable

**See [Update Guide](UPDATE_GUIDE.md) for complete step-by-step procedure.**

**Quick summary:**

1. Create full backup (automated in update script)
2. Run update.ps1 script
3. Script automatically:
   - Backs up current installation
   - Stops service
   - Replaces backend and frontend files
   - Runs database migrations (if any)
   - Starts service
4. Verify functionality
5. Notify users

**Update script location:**
```
[update-package]\update.ps1
```

**Rollback procedure:**

If update fails, see [Update Guide](UPDATE_GUIDE.md) rollback section.

---

## Performance Monitoring

### Key Performance Indicators

**Monitor these metrics:**

1. **Service uptime**
2. **Request response times**
3. **Database query times**
4. **Memory usage**
5. **Disk space**
6. **Active user sessions**

### Checking Performance

**Service uptime:**

```powershell
(Get-Service -Name "LANDashboard").StartTime
```

**Memory usage:**

```powershell
Get-Process | Where-Object {$_.Name -like "*lan-dashboard*"} |
    Select-Object Name, @{Name="Memory (MB)"; Expression={[math]::Round($_.WorkingSet/1MB, 2)}}
```

**Typical memory:** 50-100 MB (may grow to 200 MB under load)

**Disk space:**

```powershell
$drive = (Get-Item "C:\Program Files\LAN Dashboard").PSDrive.Name
Get-PSDrive $drive | Select-Object Name, 
    @{Name="Used (GB)"; Expression={[math]::Round(($_.Used)/1GB, 2)}},
    @{Name="Free (GB)"; Expression={[math]::Round(($_.Free)/1GB, 2)}}
```

**Active sessions:**

Query database:
```sql
sqlite3 accounts.db "SELECT COUNT(*) FROM sessions WHERE expires_at > datetime('now');"
```

### Performance Baselines

**Phase 1 baseline measurements:**
- MIS encrypted file read: 0.734 seconds
- API request response: ~0.5 seconds
- Working set memory: ~54 MB
- Service startup time: 15-30 seconds

**When to investigate:**
- Memory usage > 200 MB sustained
- Request response > 2 seconds regularly
- Service startup > 60 seconds
- Disk space < 500 MB free

### Performance Optimization

**If performance degrades:**

1. **Optimize databases** (see Database Maintenance section)
2. **Clear old audit logs** (archive and delete)
3. **Restart service** (clears memory, reloads data)
4. **Check disk fragmentation** (defragment drive)
5. **Review log level** (DEBUG level slows performance)

---

## Common Administrative Tasks

### Task: Check System Health

**Daily quick check:**

```powershell
# Check service running
Get-Service -Name "LANDashboard"

# Check endpoint responding
Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing

# Check recent errors
Select-String -Path "C:\Program Files\LAN Dashboard\logs\*.log" -Pattern "ERROR" |
    Select-Object -Last 5
```

**Expected:** Service running, endpoint responds, no errors.

### Task: Monthly Maintenance

**Monthly checklist:**

- [ ] Review audit log for security events
- [ ] Check database sizes
- [ ] Verify backups are running
- [ ] Test a backup restore (quarterly)
- [ ] Check disk space
- [ ] Review user accounts (remove inactive)
- [ ] Update MIS/LMIS data files
- [ ] Check for dashboard software updates
- [ ] Review service logs for warnings
- [ ] Verify service auto-starts (reboot test)

### Task: User Reports Access Issues

**Troubleshooting steps:**

1. **Verify service is running**
2. **Check user account is active**
3. **Check session not expired**
4. **Verify network connectivity**
5. **Check firewall rules**
6. **Review error logs**
7. **Test from administrator account**

### Task: Preparing for Extended Downtime

**Before planned downtime:**

1. Create manual backup
2. Notify users via email
3. Stop service
4. Document reason and expected duration

**After downtime:**

1. Start service
2. Verify functionality
3. Check logs for errors
4. Notify users service is restored

---

## Getting Help

### Documentation

- **[Installation Guide](INSTALLATION_GUIDE.md)** - Installation procedures
- **[Configuration Reference](CONFIGURATION_REFERENCE.md)** - All configuration options
- **[Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md)** - Problem resolution
- **[Update Guide](UPDATE_GUIDE.md)** - Update procedures
- **[System Requirements](SYSTEM_REQUIREMENTS.md)** - System specifications

### Log Files

Always check logs first:
- `logs\lan-dashboard-service.err.log` - Errors
- `logs\lan-dashboard-service.out.log` - Standard output
- `logs\lan-dashboard-service.wrapper.log` - Service wrapper

### Support Contacts

Contact your IT department or technical support team for:
- Installation issues
- Configuration problems
- Performance concerns
- Security incidents
- Update assistance

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Part of:** LAN Dashboard Phase 10 Documentation Suite
