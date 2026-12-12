# Troubleshooting Guide

**Phase 10: Installation & Packaging**  
**Last Updated:** December 11, 2026

---

## Overview

This guide covers common issues encountered during installation, configuration, and operation of the LAN Dashboard system, along with their solutions.

---

## Table of Contents

1. [Installation Issues](#installation-issues)
2. [Service Issues](#service-issues)
3. [Database Connection Issues](#database-connection-issues)
4. [Authentication Issues](#authentication-issues)
5. [Backup Issues](#backup-issues)
6. [Performance Issues](#performance-issues)
7. [Browser/Frontend Issues](#browserfrontend-issues)
8. [Port Conflicts](#port-conflicts)
9. [Permission Errors](#permission-errors)
10. [Log File Locations](#log-file-locations)

---

## Installation Issues

### Issue: Installation script fails with "Access Denied"

**Symptoms:**
- PowerShell installation script fails
- Error: "Access to the path is denied"

**Causes:**
- Running without administrator privileges
- Antivirus blocking installation

**Solutions:**
1. Run PowerShell as Administrator:
   ```powershell
   # Right-click PowerShell → "Run as Administrator"
   cd C:\path\to\installer
   .\install.ps1
   ```

2. Temporarily disable antivirus (re-enable after installation)

3. Check User Account Control (UAC) settings

---

### Issue: .NET Framework not found

**Symptoms:**
- Installation fails with ".NET Framework 4.6.1 or later required"
- WinSW service won't start

**Solutions:**
1. Check installed .NET version:
   ```powershell
   Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full\' | 
       Get-ItemProperty -Name Version
   ```

2. Download and install .NET Framework 4.8:
   - Visit: https://dotnet.microsoft.com/download/dotnet-framework/net48
   - Install `ndp48-x86-x64-allos-enu.exe`
   - Reboot after installation

---

### Issue: Access Database Engine not installed

**Symptoms:**
- Backend fails to start
- Error: "Provider 'Microsoft.ACE.OLEDB.16.0' is not registered"

**Solutions:**
1. Check if ACE provider is installed:
   ```powershell
   Get-ChildItem "HKLM:\SOFTWARE\Classes\CLSID" | Where-Object {
       (Get-ItemProperty $_.PSPath).'(default)' -like '*ACE.OLEDB*'
   }
   ```

2. Download Microsoft Access Database Engine 2016 (64-bit):
   - Visit: https://www.microsoft.com/en-us/download/details.aspx?id=54920
   - Install `AccessDatabaseEngine_X64.exe`
   - **Important:** Must be 64-bit version

3. If 32-bit Office is installed:
   - Uninstall 32-bit Office first
   - Or use `/quiet` flag to force 64-bit runtime installation:
     ```cmd
     AccessDatabaseEngine_X64.exe /quiet
     ```

---

### Issue: Installation directory already exists

**Symptoms:**
- Installation script fails
- Error: "Directory already exists"

**Solutions:**
1. Uninstall previous installation:
   ```powershell
   .\uninstall.ps1
   ```

2. Manually remove directory (if uninstall fails):
   ```powershell
   # Backup data first!
   Remove-Item "C:\Program Files\LANDashboard" -Recurse -Force
   ```

3. Retry installation

---

## Service Issues

### Issue: Service won't start

**Symptoms:**
- Windows service shows "Stopped" status
- Error in Event Viewer: "Service failed to start"

**Causes:**
- Configuration errors
- Missing dependencies
- Port already in use
- Permission issues

**Solutions:**

1. **Check service status:**
   ```powershell
   Get-Service LANDashboard
   ```

2. **Check Event Viewer logs:**
   - Open Event Viewer (eventvwr.msc)
   - Navigate to Windows Logs → Application
   - Look for "LANDashboard" source entries
   - Review error messages

3. **Check configuration file:**
   ```powershell
   # Validate config.toml syntax
   Get-Content "C:\Program Files\LANDashboard\config.toml"
   ```

4. **Test backend manually:**
   ```powershell
   cd "C:\Program Files\LANDashboard"
   .\backend.exe --config config.toml
   # Watch for errors in console output
   ```

5. **Check port availability:**
   ```powershell
   # Check if port 8000 is in use
   netstat -ano | findstr :8000
   ```

6. **Review service logs:**
   ```powershell
   Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" -Tail 50
   ```

---

### Issue: Service starts but immediately stops

**Symptoms:**
- Service starts briefly then stops
- No error message visible

**Causes:**
- Application crashes on startup
- Invalid configuration
- Missing environment variables

**Solutions:**

1. **Check WinSW logs:**
   ```powershell
   Get-Content "C:\Program Files\LANDashboard\service\winsw.err.log"
   Get-Content "C:\Program Files\LANDashboard\service\winsw.out.log"
   ```

2. **Run backend in console mode:**
   ```powershell
   cd "C:\Program Files\LANDashboard"
   .\backend.exe
   # Watch for crash/error messages
   ```

3. **Check environment variables:**
   ```powershell
   # List service environment variables
   [System.Environment]::GetEnvironmentVariables("Machine")
   ```

4. **Validate reporting year:**
   ```toml
   # In config.toml, ensure:
   [app]
   reporting_year = 2026  # Must be 2020-2050
   ```

---

### Issue: Service won't stop

**Symptoms:**
- Service stuck in "Stopping" state
- Cannot restart or uninstall

**Solutions:**

1. **Force stop service:**
   ```powershell
   Stop-Service LANDashboard -Force
   ```

2. **Kill process if necessary:**
   ```powershell
   # Find process ID
   Get-Process | Where-Object {$_.ProcessName -like "*backend*"}
   
   # Kill process (replace PID with actual ID)
   Stop-Process -Id <PID> -Force
   ```

3. **Restart Windows if service won't respond**

---

### Issue: Service restarts frequently

**Symptoms:**
- Service crashes and restarts every few minutes
- Application logs show repeated errors

**Causes:**
- Database connection failures
- Memory issues
- Application bugs

**Solutions:**

1. **Check application logs for recurring errors:**
   ```powershell
   Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" | 
       Select-String "ERROR"
   ```

2. **Verify database connectivity** (see Database Connection Issues)

3. **Check available memory:**
   ```powershell
   Get-WmiObject Win32_OperatingSystem | 
       Select-Object FreePhysicalMemory
   ```

4. **Disable automatic restart temporarily:**
   - Open Services (services.msc)
   - Right-click LANDashboard → Properties
   - Recovery tab → Change "First failure" to "Take No Action"
   - Service will stay stopped on next crash (easier to diagnose)

---

## Database Connection Issues

### Issue: Cannot connect to MIS database

**Symptoms:**
- Error: "Could not connect to MIS database"
- Data source status shows "Failed"

**Solutions:**

1. **Verify database path:**
   ```powershell
   # Check path in config.toml
   Get-Content "C:\Program Files\LANDashboard\config.toml" | 
       Select-String "mis_path"
   
   # Verify file exists
   Test-Path "C:\Path\To\MIS\current.accdb"
   ```

2. **Check file permissions:**
   ```powershell
   # Service account must have Read access
   icacls "C:\Path\To\MIS\current.accdb"
   ```

3. **Test database password:**
   - Verify LAN_MIS_PASSWORD environment variable is set
   - Try opening database with Access using the password
   - Ensure password doesn't contain special characters that need escaping

4. **Check database file integrity:**
   - Open database in Microsoft Access
   - If corrupted, restore from backup
   - Compact and repair: Access → Database Tools → Compact and Repair

5. **Verify Access Database Engine installed** (see Installation Issues)

---

### Issue: "Provider not registered" error

**Symptoms:**
- Error: "Microsoft.ACE.OLEDB.16.0 provider is not registered"
- Cannot read Access databases

**Solutions:**

1. **Check adapter configuration:**
   ```toml
   # In config.toml, ensure:
   [app]
   adapter = "ado-ace16"  # Not "pyodbc-diagnostic"
   ```

2. **Install Access Database Engine 64-bit** (see Installation Issues)

3. **Verify architecture match:**
   - Application is 64-bit
   - Access Runtime must be 64-bit
   - Cannot mix 32-bit and 64-bit

---

### Issue: "Database is locked" error

**Symptoms:**
- Error: "Could not lock file"
- Database opens but data can't be read

**Causes:**
- Another user/application has exclusive lock
- .ldb/.laccdb lock file present

**Solutions:**

1. **Close other applications accessing database:**
   - Close Microsoft Access if open
   - Check for other LAN Dashboard instances

2. **Remove lock file:**
   ```powershell
   # Remove lock file (database must be closed first)
   Remove-Item "C:\Path\To\MIS\current.laccdb" -Force
   Remove-Item "C:\Path\To\MIS\current.ldb" -Force
   ```

3. **Grant lock file permissions:**
   - Service account needs write permission to database directory
   - Lock files are created in same directory as .accdb file

---

### Issue: Network path not accessible

**Symptoms:**
- Error: "Network path not found"
- Database on UNC path (\\server\share) won't open

**Solutions:**

1. **Test network path as service account:**
   ```powershell
   # Run as service account
   Test-Path "\\fileserver\shared\MIS\current.accdb"
   ```

2. **Map network drive (if UNC path fails):**
   ```powershell
   # Map persistent drive letter
   New-PSDrive -Name "M" -PSProvider FileSystem `
       -Root "\\fileserver\shared" -Persist
   
   # Update config.toml to use M:\MIS\current.accdb
   ```

3. **Grant service account network access:**
   - Service account must be domain account (not Local System)
   - Or use domain credentials for network authentication

4. **Check SMB protocol version:**
   ```powershell
   # Ensure SMB 2.0+ is enabled
   Get-SmbConnection
   ```

---

## Authentication Issues

### Issue: Cannot login (wrong password)

**Symptoms:**
- Login fails with "Invalid username or password"
- Correct password doesn't work

**Solutions:**

1. **Reset password (as administrator):**
   - Login as another admin user
   - Navigate to User Management
   - Reset password for locked-out user

2. **Reset first admin password (if no other admins):**
   ```powershell
   # Stop service
   Stop-Service LANDashboard
   
   # Delete accounts database (WARNING: Removes all users)
   Remove-Item "C:\ProgramData\LANDashboard\.private\accounts.db"
   
   # Restart service (triggers first-admin setup)
   Start-Service LANDashboard
   
   # Navigate to http://localhost:8000 to create new admin
   ```

---

### Issue: "Session expired" on every request

**Symptoms:**
- Logged in but immediately logged out
- Every page shows "Session expired"

**Causes:**
- Cookie configuration issues
- Time synchronization problems
- Browser blocking cookies

**Solutions:**

1. **Check browser cookie settings:**
   - Allow cookies for site
   - Disable third-party cookie blocking for site

2. **Verify system time:**
   ```powershell
   # Check system time
   Get-Date
   
   # Synchronize with time server
   w32tm /resync
   ```

3. **Check session timeout setting:**
   ```toml
   # In config.toml:
   [server]
   session_timeout = 900  # Must be > 0
   ```

4. **Clear browser cache and cookies:**
   - Chrome: Ctrl+Shift+Delete → Clear cookies
   - Edge: Ctrl+Shift+Delete → Clear cookies

---

### Issue: "Access Denied" for allowed operations

**Symptoms:**
- User has permission but gets "Access Denied"
- Operations fail despite correct role

**Solutions:**

1. **Verify user role:**
   - Login as admin
   - Check user's assigned role (Admin vs Officer)

2. **Check audit log:**
   ```sql
   -- Query audit database
   SELECT * FROM audit_log 
   WHERE username = 'problematic_user'
   ORDER BY timestamp DESC
   LIMIT 10;
   ```

3. **Logout and login again:**
   - Session may have stale permissions
   - Fresh login loads current permissions

---

## Backup Issues

### Issue: Backup fails with "Password not set"

**Symptoms:**
- Manual backup fails
- Error: "Backup password not configured"

**Solutions:**

1. **Configure backup password:**
   - Login as admin
   - Navigate to Backup section
   - Set backup password (12+ characters)
   - Password is encrypted with DPAPI

2. **Verify password stored:**
   ```powershell
   # Check if DPAPI-protected password file exists
   Test-Path "C:\ProgramData\LANDashboard\.private\backup_password.bin"
   ```

---

### Issue: Backup fails with "Insufficient disk space"

**Symptoms:**
- Backup operation fails
- Error: "Not enough space on disk"

**Solutions:**

1. **Check available disk space:**
   ```powershell
   Get-PSDrive C | Select-Object Used,Free
   ```

2. **Delete old backups:**
   - Navigate to Backup History
   - Delete older backups
   - Or increase retention policy

3. **Change backup location** (if disk full):
   ```toml
   # In config.toml, move backups to different drive:
   [storage]
   state_root = "D:\\LANDashboardData\\.private"
   ```

---

### Issue: Scheduled backup not running

**Symptoms:**
- Daily backup at 5:00 PM doesn't happen
- Backup history shows gap in dates

**Solutions:**

1. **Check service is running:**
   ```powershell
   Get-Service LANDashboard
   ```

2. **Verify system time:**
   - Scheduled backup uses server time
   - Check time zone settings

3. **Check backup logs:**
   ```powershell
   Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" | 
       Select-String "backup"
   ```

4. **Trigger manual backup to test:**
   - Navigate to Backup section
   - Click "Backup Now"
   - If manual works but scheduled doesn't, check Windows Task Scheduler

---

### Issue: Cannot restore backup (wrong password)

**Symptoms:**
- Restore fails with "Decryption failed"
- Error: "Invalid password or corrupted archive"

**Solutions:**

1. **Verify password:**
   - Use same password that was set when backup was created
   - Password is case-sensitive

2. **Test archive integrity:**
   ```powershell
   # Check file size (should be > 0 bytes)
   Get-Item "C:\ProgramData\LANDashboard\.private\backups\*.lanbackup" | 
       Select-Object Name, Length
   ```

3. **Try older backup:**
   - Current backup may be corrupted
   - Restore from previous day

4. **Check backup creation logs:**
   - Review logs from when backup was created
   - Look for encryption errors

---

## Performance Issues

### Issue: Slow report generation

**Symptoms:**
- Reports take 5+ seconds to load
- Browser shows "Loading..." for extended time

**Causes:**
- Large datasets
- Insufficient RAM
- Slow disk I/O

**Solutions:**

1. **Check database size:**
   ```powershell
   Get-Item "C:\Path\To\MIS\current.accdb" | Select-Object Length
   Get-Item "C:\Path\To\LMIS\current.accdb" | Select-Object Length
   ```

2. **Monitor CPU/RAM usage:**
   ```powershell
   # While generating report:
   Get-Process backend | Select-Object CPU, WorkingSet
   ```

3. **Move databases to SSD:**
   - Significant performance improvement
   - 5-10x faster than HDD

4. **Increase server RAM:**
   - Recommended: 8+ GB for large datasets

5. **Check log level:**
   ```toml
   # In config.toml, avoid DEBUG in production:
   [logging]
   level = "INFO"  # Not "DEBUG"
   ```

---

### Issue: High memory usage

**Symptoms:**
- Backend process uses 1+ GB RAM
- System becomes unresponsive

**Solutions:**

1. **Check memory usage:**
   ```powershell
   Get-Process backend | Select-Object WS -ExpandProperty WS
   ```

2. **Restart service:**
   ```powershell
   Restart-Service LANDashboard
   ```

3. **Reduce concurrent users:**
   - Limit simultaneous logins
   - Recommend 10-20 users per server

4. **Check for memory leaks:**
   - Monitor over time
   - If memory grows continuously, may be application bug

---

## Browser/Frontend Issues

### Issue: Blank page (white screen)

**Symptoms:**
- Browser shows blank white page
- No content loads

**Solutions:**

1. **Check browser console:**
   - Press F12 → Console tab
   - Look for JavaScript errors
   - Look for failed network requests

2. **Clear browser cache:**
   ```
   Chrome/Edge: Ctrl+Shift+Delete
   - Select "Cached images and files"
   - Clear data
   - Reload page (Ctrl+F5)
   ```

3. **Try different browser:**
   - Test in Chrome, Edge, Firefox
   - Isolates browser-specific issues

4. **Check frontend build:**
   ```powershell
   # Verify frontend files exist
   Test-Path "C:\Program Files\LANDashboard\frontend\dist\index.html"
   ```

---

### Issue: "Network Error" or "Failed to fetch"

**Symptoms:**
- Error: "Network request failed"
- Cannot load data

**Solutions:**

1. **Check backend service:**
   ```powershell
   Get-Service LANDashboard
   ```

2. **Test backend API:**
   ```powershell
   # From server:
   Invoke-WebRequest http://localhost:8000/api/health
   
   # From client:
   Invoke-WebRequest http://dashboard-server:8000/api/health
   ```

3. **Check firewall:**
   ```powershell
   # Verify port 8000 is allowed
   Get-NetFirewallRule | Where-Object {$_.LocalPort -eq 8000}
   ```

4. **Check network connectivity:**
   ```powershell
   # Ping server from client
   Test-Connection dashboard-server
   ```

---

### Issue: Charts not displaying

**Symptoms:**
- Reports load but charts are blank
- Text data appears, graphs don't

**Solutions:**

1. **Check browser console for errors:**
   - F12 → Console
   - Look for Recharts errors

2. **Verify data is present:**
   - Check if numerical data is showing
   - Charts require valid numbers

3. **Update browser:**
   - Ensure modern browser version
   - Chrome 90+, Edge 90+, Firefox 88+

---

## Port Conflicts

### Issue: Port 8000 already in use

**Symptoms:**
- Service won't start
- Error: "Address already in use"

**Solutions:**

1. **Find process using port 8000:**
   ```powershell
   netstat -ano | findstr :8000
   # Note the PID (last column)
   
   Get-Process -Id <PID>
   ```

2. **Stop conflicting process:**
   ```powershell
   Stop-Process -Id <PID> -Force
   ```

3. **Change backend port:**
   ```toml
   # In config.toml:
   [server]
   port = 8080  # Use different port
   ```

4. **Update frontend to use new port** (if changed)

---

## Permission Errors

### Issue: "Access to path denied" errors

**Symptoms:**
- Cannot write to log directory
- Cannot create database files
- Service fails to start

**Solutions:**

1. **Grant service account permissions:**
   ```powershell
   # Grant full control to data directory
   $acl = Get-Acl "C:\ProgramData\LANDashboard"
   $permission = "LANDashboardService","FullControl","ContainerInherit,ObjectInherit","None","Allow"
   $accessRule = New-Object System.Security.AccessControl.FileSystemAccessRule $permission
   $acl.SetAccessRule($accessRule)
   Set-Acl "C:\ProgramData\LANDashboard" $acl
   ```

2. **Run service as different account:**
   - Open Services (services.msc)
   - Right-click LANDashboard → Properties
   - Log On tab → Change account
   - Use account with necessary permissions

3. **Check directory exists:**
   ```powershell
   # Create directories if missing
   New-Item -ItemType Directory -Force -Path "C:\ProgramData\LANDashboard\.private"
   New-Item -ItemType Directory -Force -Path "C:\ProgramData\LANDashboard\logs"
   ```

---

## Log File Locations

### Application Logs

**Location:** `C:\ProgramData\LANDashboard\logs\lan-dashboard.log`

**View latest logs:**
```powershell
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" -Tail 50
```

**Search for errors:**
```powershell
Get-Content "C:\ProgramData\LANDashboard\logs\lan-dashboard.log" | 
    Select-String "ERROR"
```

---

### Windows Event Logs

**Location:** Event Viewer → Windows Logs → Application

**View from PowerShell:**
```powershell
Get-EventLog -LogName Application -Source LANDashboard -Newest 20
```

---

### Service Logs (WinSW)

**Locations:**
- `C:\Program Files\LANDashboard\service\winsw.out.log` - Standard output
- `C:\Program Files\LANDashboard\service\winsw.err.log` - Error output

**View:**
```powershell
Get-Content "C:\Program Files\LANDashboard\service\winsw.out.log" -Tail 20
Get-Content "C:\Program Files\LANDashboard\service\winsw.err.log" -Tail 20
```

---

## Getting Help

If issues persist after trying these solutions:

1. **Collect diagnostic information:**
   - Application logs (last 100 lines)
   - Windows Event Viewer errors
   - Service status output
   - Configuration file (remove passwords)
   - Database file sizes

2. **Contact support with:**
   - Detailed description of issue
   - Steps to reproduce
   - Error messages (exact text)
   - Diagnostic information from above

3. **Check documentation:**
   - [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md)
   - [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md)
   - [ADMINISTRATOR_MANUAL.md](ADMINISTRATOR_MANUAL.md)

---

## Common Error Messages Reference

| Error Message | Likely Cause | Solution Section |
|---------------|--------------|------------------|
| "Provider not registered" | Missing Access Database Engine | [Database Connection Issues](#database-connection-issues) |
| "Address already in use" | Port conflict | [Port Conflicts](#port-conflicts) |
| "Access to path denied" | Permission issues | [Permission Errors](#permission-errors) |
| "Invalid username or password" | Authentication failure | [Authentication Issues](#authentication-issues) |
| "Network path not found" | UNC path inaccessible | [Database Connection Issues](#database-connection-issues) |
| "Service failed to start" | Multiple causes | [Service Issues](#service-issues) |
| "Insufficient disk space" | Low disk space | [Backup Issues](#backup-issues) |
| "Session expired" | Cookie/time issues | [Authentication Issues](#authentication-issues) |
| "Failed to fetch" | Backend not running | [Browser/Frontend Issues](#browserfrontend-issues) |

---

**Last Updated:** December 11, 2026  
**For additional support, see ADMINISTRATOR_MANUAL.md**
