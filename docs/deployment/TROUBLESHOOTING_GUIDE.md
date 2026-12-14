# LAN Dashboard - Troubleshooting Guide

**Version:** 2.0  
**Last Updated:** December 2026  
**Audience:** System Administrators, IT Support Staff

---

## Table of Contents

1. [Introduction](#introduction)
2. [General Troubleshooting Approach](#general-troubleshooting-approach)
3. [Service Won't Start](#service-wont-start)
4. [Web Interface Not Accessible](#web-interface-not-accessible)
5. [MIS/LMIS Loading Failures](#mislmis-loading-failures)
6. [Performance Issues](#performance-issues)
7. [Backup Failures](#backup-failures)
8. [User Login Problems](#user-login-problems)
9. [Database Errors](#database-errors)
10. [Error Message Reference](#error-message-reference)
11. [Log Analysis](#log-analysis)
12. [Diagnostic Information Collection](#diagnostic-information-collection)
13. [Advanced Troubleshooting](#advanced-troubleshooting)

---

## Introduction

This guide provides systematic approaches to diagnose and resolve common problems with the LAN Dashboard. Each problem includes symptoms, causes, diagnostics, and solutions.

**Before You Begin:**
- Always check the service status first
- Review recent log files
- Note exact error messages
- Document what changed recently

**Related Documentation:**
- [Administrator Manual](ADMINISTRATOR_MANUAL.md) - Service and user management
- [Configuration Reference](CONFIGURATION_REFERENCE.md) - Configuration settings
- [Installation Guide](INSTALLATION_GUIDE.md) - Installation procedures

---

## General Troubleshooting Approach

### Step-by-Step Diagnostic Process

**1. Identify the problem:**
   - What's not working?
   - What's the error message?
   - When did it start?
   - What changed recently?

**2. Check service status:**
   ```powershell
   Get-Service -Name "LANDashboard"
   ```

**3. Review logs:**
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 50
   ```

**4. Test connectivity:**
   ```powershell
   Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing
   ```

**5. Apply solution from this guide**

**6. Verify resolution**

**7. Document solution for future reference**

### Quick Diagnostic Commands

**Copy and run this diagnostic script:**

```powershell
# LAN Dashboard Quick Diagnostics
Write-Host "`n=== LAN Dashboard Diagnostics ===" -ForegroundColor Cyan

# Service status
Write-Host "`nService Status:" -ForegroundColor Yellow
Get-Service -Name "LANDashboard" | Format-Table -AutoSize

# Process info
Write-Host "`nProcess Information:" -ForegroundColor Yellow
Get-Process | Where-Object {$_.Name -like "*lan-dashboard*"} | 
    Select-Object Name, Id, @{Name="Memory (MB)"; Expression={[math]::Round($_.WorkingSet/1MB, 2)}} |
    Format-Table -AutoSize

# Port check
Write-Host "`nPort 8000 Status:" -ForegroundColor Yellow
Test-NetConnection -ComputerName localhost -Port 8000 | 
    Select-Object ComputerName, RemotePort, TcpTestSucceeded |
    Format-Table -AutoSize

# Endpoint check
Write-Host "`nHTTP Endpoint:" -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "✓ Responding (Status: $($response.StatusCode))" -ForegroundColor Green
} catch {
    Write-Host "✗ Not responding: $_" -ForegroundColor Red
}

# Recent errors
Write-Host "`nRecent Errors:" -ForegroundColor Yellow
$errors = Select-String -Path "C:\Program Files\LAN Dashboard\logs\*.log" -Pattern "ERROR" | Select-Object -Last 5
if ($errors) {
    $errors | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
} else {
    Write-Host "  No recent errors" -ForegroundColor Green
}

# Disk space
Write-Host "`nDisk Space:" -ForegroundColor Yellow
$drive = (Get-Item "C:\Program Files\LAN Dashboard").PSDrive.Name
Get-PSDrive $drive | Select-Object Name, 
    @{Name="Free (GB)"; Expression={[math]::Round(($_.Free)/1GB, 2)}},
    @{Name="Used (GB)"; Expression={[math]::Round(($_.Used)/1GB, 2)}} |
    Format-Table -AutoSize

Write-Host "`n=== End Diagnostics ===`n" -ForegroundColor Cyan
```

---

## Service Won't Start

### Symptoms
- Service status shows "Stopped"
- `Start-Service` command fails
- Dashboard not accessible
- Error in Windows Event Log

### Common Causes
1. ACE driver not installed or wrong version
2. Configuration file errors
3. MIS/LMIS database files not found
4. Port already in use
5. File permissions issues
6. Corrupted database files

---

### Diagnostic Steps

**Check service status:**
```powershell
Get-Service -Name "LANDashboard"
```

**Try to start manually:**
```powershell
Start-Service -Name "LANDashboard"
```

**Check error log:**
```powershell
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 100
```

**Check Windows Event Log:**
```powershell
Get-EventLog -LogName Application -Source "LANDashboard" -Newest 10
```

---

### Solution 1: ACE Driver Missing or Wrong Version

**Error message in log:**
```
ERROR: COM operation failed (0x80040e4d): Provider 'Microsoft.ACE.OLEDB.16.0' is not registered
```

**Diagnosis:**
```powershell
# Check if ACE driver is installed
Test-Path "HKLM:\SOFTWARE\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE"
```

If returns `False`, ACE driver is not installed.

**Solution:**

1. Download Microsoft 365 Access Runtime (x64):
   https://www.microsoft.com/en-us/download/details.aspx?id=50040

2. Close all Microsoft Office applications

3. Run installer as Administrator

4. Restart the LAN Dashboard service:
   ```powershell
   Start-Service -Name "LANDashboard"
   ```

**Important:** You must install the 64-bit (x64) version. If you have 32-bit Office installed, you cannot install 64-bit ACE (and vice versa).

---

### Solution 2: Configuration File Errors

**Error message in log:**
```
ERROR: Failed to load configuration
ERROR: Invalid TOML syntax at line 15
```

**Diagnosis:**
```powershell
# Validate TOML syntax
cd "C:\Program Files\LAN Dashboard\scripts"
.\verify-installation.ps1
```

**Solution:**

1. Open configuration file:
   ```powershell
   notepad "C:\Program Files\LAN Dashboard\backend\config.toml"
   ```

2. Common TOML syntax errors:
   - Missing closing quote: `path = "D:/Data/MIS.accdb` (missing final `"`)
   - Backslashes instead of forward slashes: `"D:\Data"` should be `"D:/Data"`
   - Unquoted strings: `path = D:/Data` should be `path = "D:/Data"`
   - Invalid boolean: `True` should be `true`
   - Number in quotes: `port = "8000"` should be `port = 8000`

3. Fix errors and save

4. Restart service

**To restore default configuration:**
```powershell
Copy-Item "C:\Program Files\LAN Dashboard\config.production.toml" `
          -Destination "C:\Program Files\LAN Dashboard\backend\config.toml" -Force
```
Then re-run configuration wizard.

---

### Solution 3: Database Files Not Found

**Error message in log:**
```
ERROR: MIS database not found at: D:/Data/MIS.accdb
ERROR: Cannot open database file
```

**Diagnosis:**
```powershell
# Check if MIS file exists
$config = Get-Content "C:\Program Files\LAN Dashboard\backend\config.toml"
$misPath = ($config | Select-String 'mis_path = "(.+)"').Matches.Groups[1].Value
Test-Path $misPath.Replace('/', '\')
```

**Solution:**

1. Verify file exists:
   ```powershell
   Test-Path "D:\Data\MIS.accdb"
   ```

2. If file doesn't exist:
   - Locate correct MIS database file
   - Copy to expected location
   - Or update config.toml with correct path

3. If file exists but path is wrong in config:
   - Edit config.toml
   - Update `mis_path` with correct path
   - Use forward slashes: `"D:/Data/MIS.accdb"`

4. Check file permissions:
   ```powershell
   icacls "D:\Data\MIS.accdb"
   ```
   
   Service account needs Read permission.

5. Restart service

---

### Solution 4: Port Already in Use

**Error message in log:**
```
ERROR: Address already in use: 0.0.0.0:8000
ERROR: Failed to bind to port 8000
```

**Diagnosis:**
```powershell
# Find what's using port 8000
netstat -ano | findstr :8000
```

Output shows process ID (PID) in last column.

**Find process name:**
```powershell
Get-Process -Id [PID]
```

**Solution:**

**Option 1: Stop conflicting application**

If another application is using port 8000:
1. Stop that application
2. Start LAN Dashboard service

**Option 2: Change LAN Dashboard port**

1. Stop service (if running)

2. Edit config.toml:
   ```toml
   [server]
   port = 8080  # or another available port
   ```

3. Update firewall rule:
   ```powershell
   Remove-NetFirewallRule -DisplayName "LAN Dashboard Backend"
   New-NetFirewallRule -DisplayName "LAN Dashboard Backend" `
                       -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
   ```

4. Update shortcuts (users will need new URL: https://localhost:8080)

5. Start service

---

### Solution 5: File Permission Issues

**Error message in log:**
```
ERROR: Permission denied
ERROR: Access to path 'C:\Program Files\LAN Dashboard\backend\.private' is denied
```

**Diagnosis:**
```powershell
# Check permissions
Get-Acl "C:\Program Files\LAN Dashboard\backend\.private" | Format-List
```

**Solution:**

Grant service account access:

```powershell
# If running as Local System (default)
$path = "C:\Program Files\LAN Dashboard"
$acl = Get-Acl $path
$rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    "NT AUTHORITY\SYSTEM", "FullControl", "ContainerInherit,ObjectInherit", "None", "Allow"
)
$acl.SetAccessRule($rule)
Set-Acl $path $acl

# If running as custom service account
$serviceAccount = "LANDashboardService"  # Replace with actual account
$acl = Get-Acl $path
$rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    $serviceAccount, "Modify", "ContainerInherit,ObjectInherit", "None", "Allow"
)
$acl.SetAccessRule($rule)
Set-Acl $path $acl
```

---

### Solution 6: Corrupted Database Files

**Error message in log:**
```
ERROR: Database disk image is malformed
ERROR: SQLite error: file is encrypted or is not a database
```

**Diagnosis:**
```powershell
# Check database integrity
sqlite3 "C:\Program Files\LAN Dashboard\backend\.private\accounts.db" "PRAGMA integrity_check;"
```

**Solution:**

1. Stop service

2. Restore from backup:
   ```powershell
   cd "C:\Program Files\LAN Dashboard\scripts"
   .\restore-backup.ps1 -BackupFile "path\to\backup.encrypted"
   ```

3. If no backup available, reinitialize databases (⚠️ **loses data**):
   ```powershell
   cd "C:\Program Files\LAN Dashboard\scripts"
   .\init-database.ps1
   ```

4. Start service

---

## Web Interface Not Accessible

### Symptoms
- Browser shows "Cannot connect" or "Connection refused"
- Blank page or timeout
- SSL certificate error
- 404 Not Found

### Common Causes
1. Service not running
2. Firewall blocking port 8000
3. Incorrect URL
4. Browser issues
5. Network configuration

---

### Diagnostic Steps

**Check if service is running:**
```powershell
Get-Service -Name "LANDashboard"
```

**Check if port is listening:**
```powershell
Test-NetConnection -ComputerName localhost -Port 8000
```

**Check if endpoint responds:**
```powershell
Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing
```

**Check firewall:**
```powershell
Get-NetFirewallRule -DisplayName "LAN Dashboard*"
```

---

### Solution 1: Service Not Running

**Check status:**
```powershell
Get-Service -Name "LANDashboard"
```

If status is "Stopped", see [Service Won't Start](#service-wont-start) section.

---

### Solution 2: Firewall Blocking Connection

**Diagnosis:**
```powershell
# Check if firewall rule exists
Get-NetFirewallRule -DisplayName "LAN Dashboard Backend"

# Check if rule is enabled
Get-NetFirewallRule -DisplayName "LAN Dashboard Backend" | 
    Select-Object DisplayName, Enabled, Action
```

**Solution:**

**If rule is missing:**
```powershell
New-NetFirewallRule -DisplayName "LAN Dashboard Backend" `
                    -Direction Inbound -Protocol TCP -LocalPort 8000 `
                    -Action Allow -Profile Domain,Private
```

**If rule is disabled:**
```powershell
Enable-NetFirewallRule -DisplayName "LAN Dashboard Backend"
```

**If corporate firewall is blocking:**
Contact network administrator to allow port 8000.

---

### Solution 3: Incorrect URL

**Common URL mistakes:**

❌ `http://localhost:8000` (should be **https** not http)  
❌ `https://localhost:80` (wrong port)  
❌ `https://lan-dashboard:8000` (incorrect hostname)

✅ **Correct URLs:**
- From same computer: `https://localhost:8000`
- From other computers: `https://[IP-ADDRESS]:8000`

**Find computer's IP address:**
```powershell
Get-NetIPAddress -AddressFamily IPv4 | 
    Where-Object {$_.IPAddress -notlike "127.*"} |
    Select-Object IPAddress, InterfaceAlias
```

---

### Solution 4: SSL Certificate Warning

**Symptom:** Browser shows "Your connection is not private" or similar warning.

**Cause:** Dashboard uses self-signed certificate by default.

**Solution:**

**Option 1: Accept warning (temporary)**
1. Click "Advanced"
2. Click "Proceed to localhost (unsafe)"

**Option 2: Add certificate exception (permanent)**
1. In browser, go to `https://localhost:8000`
2. Click certificate error
3. Add permanent exception

**Option 3: Install proper certificate (production)**
Requires SSL certificate from trusted Certificate Authority (advanced configuration).

---

### Solution 5: Browser Issues

**Try different browser:**
- Chrome or Edge (recommended)
- Firefox
- Safari (macOS)

**Clear browser cache:**
- Chrome/Edge: Ctrl+Shift+Delete
- Firefox: Ctrl+Shift+Delete
- Select "Cached images and files"
- Clear

**Disable browser extensions:**
Temporarily disable ad blockers and privacy extensions.

**Try incognito/private mode:**
- Chrome: Ctrl+Shift+N
- Firefox: Ctrl+Shift+P
- Edge: Ctrl+Shift+N

---

## MIS/LMIS Loading Failures

### Symptoms
- Dashboard shows "No data available"
- Error message: "MIS data not loaded"
- Blank reports
- Zero row counts in logs

### Common Causes
1. ACE driver issues
2. Database file locked
3. Corrupted database file
4. Incorrect database path
5. Database password issues
6. File permission problems

---

### Diagnostic Steps

**Check service logs:**
```powershell
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 100 |
    Select-String "MIS|LMIS"
```

**Check database paths:**
```powershell
Get-Content "C:\Program Files\LAN Dashboard\backend\config.toml" |
    Select-String "mis_path|lmis_path"
```

**Verify files exist:**
```powershell
$config = Get-Content "C:\Program Files\LAN Dashboard\backend\config.toml" -Raw
if ($config -match 'mis_path = "(.+)"') {
    $misPath = $matches[1].Replace('/', '\')
    if (Test-Path $misPath) {
        Write-Host "✓ MIS file exists: $misPath" -ForegroundColor Green
        (Get-Item $misPath) | Select-Object Name, Length, LastWriteTime
    } else {
        Write-Host "✗ MIS file not found: $misPath" -ForegroundColor Red
    }
}
```

---

### Solution 1: COM Operation Failed (0x80040e4d)

**Error message:**
```
ERROR: COM operation failed (0x80040e4d)
ERROR: Provider 'Microsoft.ACE.OLEDB.16.0' is not registered on the local machine
```

**This is the most common MIS/LMIS error.**

**Cause:** ACE driver not installed or wrong version.

**Solution:** Install Microsoft 365 Access Runtime (x64)

See [Solution 1 under Service Won't Start](#solution-1-ace-driver-missing-or-wrong-version) for detailed steps.

---

### Solution 2: Database File Locked

**Error message:**
```
ERROR: Could not use ''; file already in use
ERROR: The Microsoft Access database engine cannot open or write to the file
```

**Cause:** Database file is open in Microsoft Access or another application.

**Diagnosis:**
```powershell
# Check if file is locked
$filePath = "D:\Data\MIS.accdb"
try {
    [IO.File]::OpenWrite($filePath).Close()
    Write-Host "File is not locked" -ForegroundColor Green
} catch {
    Write-Host "File is locked: $_" -ForegroundColor Red
}
```

**Solution:**

1. Close Microsoft Access if open

2. Find process locking file:
   ```powershell
   # Requires Handle utility (Sysinternals)
   handle.exe "MIS.accdb"
   ```

3. Close locking application

4. Restart LAN Dashboard service

---

### Solution 3: Corrupted Database File

**Error message:**
```
ERROR: Unrecognized database format
ERROR: Could not find file 'D:\Data\MIS.accdb'
ERROR: Not a valid password
```

**Diagnosis:**

Try opening file in Microsoft Access:
1. Open Microsoft Access
2. Try to open MIS.accdb
3. If error appears, file may be corrupted

**Solution:**

1. Obtain fresh copy of MIS database from data entry team

2. Replace corrupted file:
   ```powershell
   Stop-Service -Name "LANDashboard"
   Copy-Item "\\Source\MIS.accdb" -Destination "D:\Data\MIS.accdb" -Force
   Start-Service -Name "LANDashboard"
   ```

3. If file is password-protected and password is unknown:
   - Contact data entry team for password
   - Or remove password protection in Access
   - Update config.toml if password needed

---

### Solution 4: Incorrect Database Path

**Error message:**
```
ERROR: MIS database not found at: D:/Data/MIS.accdb
```

**Diagnosis:**
```powershell
# Check actual path
Get-Content "C:\Program Files\LAN Dashboard\backend\config.toml" |
    Select-String "mis_path"
```

**Solution:**

1. Find actual location of MIS.accdb:
   ```powershell
   Get-ChildItem -Path "D:\" -Filter "MIS.accdb" -Recurse -ErrorAction SilentlyContinue
   ```

2. Update config.toml with correct path:
   ```toml
   [database]
   mis_path = "D:/Correct/Path/MIS.accdb"
   ```

3. Restart service

---

## Performance Issues

### Symptoms
- Slow page loads (> 5 seconds)
- Dashboard freezes or hangs
- Timeout errors
- High CPU or memory usage

### Common Causes
1. Large database sizes
2. Insufficient memory
3. Disk fragmentation
4. Too many concurrent users
5. Network latency (network shares)
6. Database not optimized

---

### Diagnostic Steps

**Check resource usage:**
```powershell
# CPU and memory
Get-Process | Where-Object {$_.Name -like "*lan-dashboard*"} |
    Select-Object Name, CPU, @{Name="Memory (MB)"; Expression={[math]::Round($_.WorkingSet/1MB, 2)}}

# Disk space
Get-PSDrive C | Select-Object Used, Free
```

**Check database sizes:**
```powershell
Get-ChildItem "C:\Program Files\LAN Dashboard\backend\.private\*.db" |
    Select-Object Name, @{Name="Size (MB)"; Expression={[math]::Round($_.Length/1MB, 2)}} |
    Sort-Object "Size (MB)" -Descending
```

**Check active sessions:**
```powershell
sqlite3 "C:\Program Files\LAN Dashboard\backend\.private\accounts.db" `
    "SELECT COUNT(*) FROM sessions WHERE expires_at > datetime('now');"
```

---

### Solution 1: Optimize Databases

**Run VACUUM on all databases:**

```powershell
cd "C:\Program Files\LAN Dashboard\service"
.\stop-service.ps1

cd "C:\Program Files\LAN Dashboard\backend\.private"
sqlite3 accounts.db "VACUUM;"
sqlite3 audit.db "VACUUM;"
sqlite3 supervision.db "VACUUM;"
sqlite3 outreach.db "VACUUM;"
sqlite3 backup_catalog.db "VACUUM;"
sqlite3 backup_jobs.db "VACUUM;"

cd "C:\Program Files\LAN Dashboard\service"
.\start-service.ps1
```

**Expected improvement:** 20-50% size reduction, faster queries.

---

### Solution 2: Clean Up Audit Log

**Large audit.db slows performance.**

**Check audit log size:**
```powershell
(Get-Item "C:\Program Files\LAN Dashboard\backend\.private\audit.db").Length / 1MB
```

If > 100 MB, clean up old entries:

```powershell
# Archive entries older than 1 year
sqlite3 -header -csv audit.db "SELECT * FROM audit_log WHERE created_at < date('now', '-1 year')" > audit_archive_$(Get-Date -Format 'yyyy-MM-dd').csv

# Delete old entries
sqlite3 audit.db "DELETE FROM audit_log WHERE created_at < date('now', '-1 year')"

# Optimize
sqlite3 audit.db "VACUUM;"
```

---

### Solution 3: Restart Service

**Simple restart often improves performance:**

```powershell
Restart-Service -Name "LANDashboard"
```

**Effect:** Clears memory, reloads data, resets connections.

---

### Solution 4: Adjust Worker Threads

**For high-traffic installations:**

Edit config.toml:
```toml
[server]
workers = 8  # Increase from default 4
```

**Recommendation:** Set to number of CPU cores, up to 8.

---

### Solution 5: Move MIS/LMIS to Local Drive

**Network shares are slow.**

**Current setup:**
```toml
mis_path = "//fileserver/data/MIS.accdb"  # Network
```

**Improved setup:**
```toml
mis_path = "D:/Data/MIS.accdb"  # Local drive
```

**Steps:**
1. Copy MIS/LMIS files to local drive
2. Update config.toml paths
3. Restart service
4. Keep network copies as backup

**Expected improvement:** 2-5x faster database access.

---

## Backup Failures

### Symptoms
- Backup not created on schedule
- "Backup failed" error
- Backup file is 0 bytes
- Cannot restore backup

### Common Causes
1. Insufficient disk space
2. File permission issues
3. Backup password not set
4. Database locked during backup
5. Corrupted backup archive

---

### Diagnostic Steps

**Check recent backups:**
```powershell
Get-ChildItem "C:\Program Files\LAN Dashboard\backend\.private\backups\*.encrypted" |
    Select-Object Name, Length, LastWriteTime |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 10
```

**Check backup logs:**
```powershell
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" |
    Select-String "backup|Backup"
```

---

### Solution 1: Insufficient Disk Space

**Error message:**
```
ERROR: Backup failed: No space left on device
```

**Check disk space:**
```powershell
Get-PSDrive C | Select-Object @{Name="Free (GB)"; Expression={[math]::Round($_.Free/1GB, 2)}}
```

**Solution:**

1. Free up disk space:
   - Delete old backups manually (keep most recent)
   - Clean Windows temp files
   - Move backups to external drive

2. Reduce retention period:
   ```toml
   [backup]
   retention_days = 30  # Reduced from 90
   ```

---

### Solution 2: Backup Password Not Set

**Error message:**
```
ERROR: Backup password not configured
ERROR: BACKUP_PASSWORD environment variable not set
```

**Solution:**

Set backup password using DPAPI protection:

```powershell
cd "C:\Program Files\LAN Dashboard\scripts"
.\protect-password.ps1 -Password "YourSecureBackupPassword123!"
```

**Restart service after setting password.**

---

### Solution 3: Verify Backup Integrity

**Test if backup can be restored:**

```powershell
cd "C:\Program Files\LAN Dashboard\scripts"
.\verify-backup.ps1 -BackupFile "path\to\backup.encrypted"
```

**Manual verification:**
```powershell
# Try to decrypt (requires password)
openssl enc -d -aes-256-gcm -in backup.encrypted -out backup.tar.gz -pass pass:YourPassword
```

If decryption succeeds, backup is valid.

---

## User Login Problems

### Symptoms
- "Invalid username or password"
- "Account locked"
- Login page doesn't load
- Session expires immediately

### Solutions

**Problem: Invalid credentials**
- Verify username (case-sensitive)
- Verify password (case-sensitive)
- Check Caps Lock is off

**Problem: Account locked after failed attempts**

Reset lockout:
1. Log in as Administrator
2. Navigate to Administration → Users
3. Find locked user (🔒 icon)
4. Click "Unlock"

**Problem: Account disabled**

Enable account:
1. Administration → Users
2. Find user
3. Click Edit
4. Check "Active" checkbox
5. Save

**Problem: Forgot password**

Reset password:
1. Administrator resets via web interface
2. Or emergency reset (see Administrator Manual)

---

## Database Errors

### Error: "Database locked"

**Cause:** Another process has database open.

**Solution:**
```powershell
# Stop all processes accessing database
Stop-Service -Name "LANDashboard"

# Wait 10 seconds
Start-Sleep -Seconds 10

# Restart
Start-Service -Name "LANDashboard"
```

---

### Error: "Database disk image is malformed"

**Cause:** Database corruption.

**Solution:** Restore from backup (see Administrator Manual).

---

## Error Message Reference

### Complete Error Directory

| Error Code/Message | Cause | Solution | Section |
|-------------------|-------|----------|---------|
| **0x80040e4d** | ACE driver not installed | Install Microsoft 365 Access Runtime (x64) | [MIS/LMIS Loading](#solution-1-com-operation-failed-0x80040e4d) |
| "Provider not registered" | ACE driver missing | Install ACE driver | [Service Won't Start](#solution-1-ace-driver-missing-or-wrong-version) |
| "Address already in use" | Port 8000 conflict | Change port or stop conflicting app | [Service Won't Start](#solution-4-port-already-in-use) |
| "Database not found" | Incorrect path in config | Update mis_path/lmis_path | [MIS/LMIS Loading](#solution-4-incorrect-database-path) |
| "Permission denied" | File permissions | Grant service account access | [Service Won't Start](#solution-5-file-permission-issues) |
| "File already in use" | Database locked | Close locking application | [MIS/LMIS Loading](#solution-2-database-file-locked) |
| "Invalid TOML syntax" | Config file error | Fix TOML syntax | [Service Won't Start](#solution-2-configuration-file-errors) |
| "No space left on device" | Disk full | Free disk space | [Backup Failures](#solution-1-insufficient-disk-space) |
| "Database locked" | SQLite lock | Restart service | [Database Errors](#error-database-locked) |
| "Database malformed" | Corruption | Restore from backup | [Database Errors](#error-database-disk-image-is-malformed) |

---

## Log Analysis

### Reading Log Files

**Log locations:**
```
C:\Program Files\LAN Dashboard\logs\
├── lan-dashboard-service.out.log    # Standard output
├── lan-dashboard-service.err.log    # Errors
└── lan-dashboard-service.wrapper.log # Service wrapper
```

### Log Patterns

**Successful startup:**
```
INFO: LAN Dashboard service starting
INFO: Configuration loaded
INFO: MIS data loaded: 2,128 rows
INFO: LMIS data loaded: 1,543 rows
INFO: HTTP server started on port 8000
INFO: Service ready
```

**ACE driver error:**
```
ERROR: COM operation failed (0x80040e4d)
ERROR: Provider 'Microsoft.ACE.OLEDB.16.0' is not registered
```

**Database path error:**
```
ERROR: MIS database not found at: D:/Data/MIS.accdb
ERROR: FileNotFoundError: [Errno 2] No such file or directory
```

**Permission error:**
```
ERROR: Permission denied
ERROR: Access to path 'C:\Program Files\LAN Dashboard\backend\.private' is denied
```

**Port conflict:**
```
ERROR: Address already in use: 0.0.0.0:8000
ERROR: OSError: [WinError 10048] Only one usage of each socket address
```

### Log Analysis Commands

**Find all errors today:**
```powershell
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" |
    Select-String "ERROR" |
    Where-Object {$_.Line -match (Get-Date -Format "yyyy-MM-dd")}
```

**Count errors by type:**
```powershell
Get-Content "C:\Program Files\LAN Dashboard\logs\*.log" |
    Select-String "ERROR:" |
    ForEach-Object { ($_ -split "ERROR:")[1].Trim().Substring(0,50) } |
    Group-Object |
    Sort-Object Count -Descending |
    Select-Object Count, Name
```

---

## Diagnostic Information Collection

### For Support Requests

When contacting support, collect this information:

**1. System information:**
```powershell
# Save to file
$outputFile = "$env:USERPROFILE\Desktop\LAN-Dashboard-Diagnostics-$(Get-Date -Format 'yyyy-MM-dd-HHmmss').txt"

"=== LAN Dashboard Diagnostic Report ===" | Out-File $outputFile
"Generated: $(Get-Date)" | Out-File $outputFile -Append
"" | Out-File $outputFile -Append

"=== Windows Version ===" | Out-File $outputFile -Append
Get-CimInstance Win32_OperatingSystem | 
    Select-Object Caption, Version, BuildNumber | 
    Out-File $outputFile -Append

"=== Service Status ===" | Out-File $outputFile -Append
Get-Service -Name "LANDashboard" | Out-File $outputFile -Append

"=== Process Info ===" | Out-File $outputFile -Append
Get-Process | Where-Object {$_.Name -like "*lan-dashboard*"} | Out-File $outputFile -Append

"=== Recent Errors ===" | Out-File $outputFile -Append
Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 100 |
    Out-File $outputFile -Append

"=== Configuration (sanitized) ===" | Out-File $outputFile -Append
Get-Content "C:\Program Files\LAN Dashboard\backend\config.toml" |
    Where-Object {$_ -notmatch "password|secret|key"} |
    Out-File $outputFile -Append

Write-Host "Diagnostic report saved to: $outputFile"
```

**2. Screenshots:**
- Error messages
- Service status
- Browser error (if web interface issue)

**3. Timeline:**
- When did problem start?
- What changed before problem started?
- Error messages in chronological order

---

## Advanced Troubleshooting

### Manual Service Start (Debug Mode)

**To run backend directly for debugging:**

1. Stop service:
   ```powershell
   Stop-Service -Name "LANDashboard"
   ```

2. Run backend manually:
   ```powershell
   cd "C:\Program Files\LAN Dashboard\backend\dist\lan-dashboard"
   .\lan-dashboard.exe --config "..\..\config.toml"
   ```

3. Watch console output for errors

4. Press Ctrl+C to stop

5. Restart service when done

---

### Database Direct Access

**To query databases directly:**

```powershell
# User accounts
sqlite3 "C:\Program Files\LAN Dashboard\backend\.private\accounts.db" `
    "SELECT username, role, is_active FROM users;"

# Active sessions
sqlite3 "C:\Program Files\LAN Dashboard\backend\.private\accounts.db" `
    "SELECT user_id, created_at FROM sessions WHERE expires_at > datetime('now');"

# Audit log entries (last 10)
sqlite3 "C:\Program Files\LAN Dashboard\backend\.private\audit.db" `
    "SELECT created_at, event_type, username FROM audit_log ORDER BY created_at DESC LIMIT 10;"
```

---

### Network Troubleshooting

**Test from another computer:**

```powershell
# From another computer on same network
$serverIP = "192.168.1.100"  # Replace with actual IP
Test-NetConnection -ComputerName $serverIP -Port 8000
Invoke-WebRequest -Uri "https://${serverIP}:8000/api/health" -UseBasicParsing
```

**Check firewall on server:**
```powershell
# Temporarily disable firewall (testing only!)
Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled False

# Try accessing dashboard

# Re-enable firewall
Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled True
```

---

## Related Documentation

- **[Administrator Manual](ADMINISTRATOR_MANUAL.md)** - Service and user management
- **[Configuration Reference](CONFIGURATION_REFERENCE.md)** - All configuration options
- **[Installation Guide](INSTALLATION_GUIDE.md)** - Installation procedures
- **[System Requirements](SYSTEM_REQUIREMENTS.md)** - System specifications
- **[Update Guide](UPDATE_GUIDE.md)** - Update procedures

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Part of:** LAN Dashboard Phase 10 Documentation Suite
