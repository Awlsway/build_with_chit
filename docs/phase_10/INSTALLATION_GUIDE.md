# LAN Dashboard Installation Guide

**Version:** 1.0  
**Date:** December 2026  
**For:** Phase 10 - Installation & Packaging

---

## Table of Contents

1. [System Requirements](#system-requirements)
2. [Pre-Installation Checklist](#pre-installation-checklist)
3. [Installation Steps](#installation-steps)
4. [Post-Installation Configuration](#post-installation-configuration)
5. [First Admin Setup](#first-admin-setup)
6. [Verification](#verification)
7. [Troubleshooting](#troubleshooting)
8. [Uninstallation](#uninstallation)
9. [Update Procedures](#update-procedures)

---

## System Requirements

### Operating System
- **Supported:**
  - Windows 10 (Build 10240 or later)
  - Windows 11
  - Windows Server 2019
  - Windows Server 2022
- **Architecture:** 64-bit only

### Software Prerequisites
- **.NET Framework 4.6.1 or higher**
  - Used by WinSW service wrapper
  - Download: https://dotnet.microsoft.com/download/dotnet-framework

- **Microsoft Access Database Engine 2016 (64-bit)**
  - Required for reading MIS/LMIS Access databases
  - Download: https://www.microsoft.com/en-us/download/details.aspx?id=54920
  - **Important:** Must be 64-bit version

### Hardware Requirements
- **RAM:** Minimum 2 GB (4 GB recommended)
- **Disk Space:** 500 MB for application, additional space for backups and logs
- **Network:** Ethernet or Wi-Fi connection (for multi-user access)

### User Permissions
- Administrator privileges required for installation
- Service can run under Local System or dedicated service account

---

## Pre-Installation Checklist

Before beginning installation, ensure you have:

- [ ] Administrator access to the target machine
- [ ] Installation package (extracted from distribution archive)
- [ ] Paths to MIS and LMIS database files
- [ ] Passwords for MIS and LMIS databases
- [ ] Decided on installation location (default: `C:\Program Files\LAN Dashboard`)
- [ ] Reviewed system requirements above
- [ ] Backed up any existing installation (if upgrading)

---

## Installation Steps

### Step 1: Extract Installation Package

1. Download the LAN Dashboard installation package
2. Extract to a temporary location (e.g., `C:\Temp\LAN-Dashboard-Install`)
3. Verify all files are present:
   - `backend\lan-dashboard-backend.exe`
   - `frontend\dist\` (folder with web files)
   - `service\winsw.exe` and `service\lan-dashboard-service.xml`
   - `scripts\*.ps1` (installation scripts)
   - `config.production.toml`

### Step 2: Run Installation Script

1. **Open PowerShell as Administrator:**
   - Press `Win + X`
   - Select "Windows PowerShell (Admin)" or "Terminal (Admin)"

2. **Navigate to installation package:**
   ```powershell
   cd C:\Temp\LAN-Dashboard-Install\scripts
   ```

3. **Run installation script:**
   ```powershell
   .\install.ps1
   ```

   **Custom installation path:**
   ```powershell
   .\install.ps1 -InstallPath "D:\Applications\LAN Dashboard"
   ```

   **Skip firewall configuration:**
   ```powershell
   .\install.ps1 -SkipFirewall
   ```

### Step 3: Monitor Installation Progress

The installation script will:
- ✓ Verify system requirements
- ✓ Check for required dependencies
- ✓ Create installation directory
- ✓ Copy application files
- ✓ Initialize databases
- ✓ Install Windows service
- ✓ Configure firewall rules
- ✓ Create shortcuts

**Expected Duration:** 2-5 minutes

### Step 4: Review Installation Summary

Upon completion, you'll see:
```
═══════════════════════════════════════════════════════
    Installation Complete!
═══════════════════════════════════════════════════════

Installation Path:    C:\Program Files\LAN Dashboard
Configuration File:   C:\Program Files\LAN Dashboard\backend\config.toml
Service Name:         LANDashboard
Web Interface:        http://localhost:8000
```

---

## Post-Installation Configuration

### Configure Database Paths

1. **Edit configuration file:**
   ```powershell
   notepad "C:\Program Files\LAN Dashboard\backend\config.toml"
   ```

2. **Update MIS/LMIS paths:**
   ```toml
   [source]
   mis_path = "D:/Data/MIS/current.accdb"
   lmis_path = "D:/Data/LMIS/current.accdb"
   ```

   **Important:** Use forward slashes (`/`) in paths, not backslashes.

3. **Save and close the file.**

**Alternative:** Run the configuration wizard:
```powershell
cd "C:\Program Files\LAN Dashboard\scripts"
.\configure.ps1
```

### Set Environment Variables for Database Passwords

**Method 1: System Properties (Recommended)**

1. Press `Win + Pause/Break` or search for "Environment Variables"
2. Click "Environment Variables"
3. Under "System variables", click "New"
4. Add two variables:
   - **Variable name:** `LAN_MIS_PASSWORD`  
     **Variable value:** (your MIS database password)
   - **Variable name:** `LAN_LMIS_PASSWORD`  
     **Variable value:** (your LMIS database password)
5. Click "OK" to save

**Method 2: PowerShell (Session-specific)**

```powershell
[Environment]::SetEnvironmentVariable("LAN_MIS_PASSWORD", "your-password", "Machine")
[Environment]::SetEnvironmentVariable("LAN_LMIS_PASSWORD", "your-password", "Machine")
```

**Security Note:** Never store passwords in config.toml or scripts.

### Restart the Service

After configuration changes, restart the service:

```powershell
Restart-Service LANDashboard
```

Verify service is running:
```powershell
Get-Service LANDashboard
```

Expected output:
```
Status   Name               DisplayName
------   ----               -----------
Running  LANDashboard       LAN Dashboard
```

---

## First Admin Setup

### Create First Administrator Account

**Option 1: Web Interface (Recommended)**

1. Open browser and navigate to: http://localhost:8000
2. You'll be redirected to the first-time setup page
3. Enter admin credentials:
   - **Username:** Choose a username (e.g., `admin`)
   - **Display Name:** Your full name
   - **Password:** Strong password (minimum 8 characters)
4. Click "Create Admin Account"
5. Login with your new credentials

**Option 2: Command Line**

```powershell
cd "C:\Program Files\LAN Dashboard\scripts"
.\init-database.ps1 -FirstAdminOnly
```

Follow the prompts to create the admin account.

---

## Verification

### Run Verification Script

```powershell
cd "C:\Program Files\LAN Dashboard\scripts"
.\verify-installation.ps1
```

This checks:
- ✓ Installation files
- ✓ Databases
- ✓ Configuration
- ✓ Windows service
- ✓ Firewall rules
- ✓ Backend connectivity
- ✓ Admin account

**Generate detailed report:**
```powershell
.\verify-installation.ps1 -GenerateReport
```

### Manual Verification

**1. Check Service Status:**
```powershell
Get-Service LANDashboard
```

**2. Access Web Interface:**
- Open browser: http://localhost:8000
- You should see the login page

**3. Test API Health:**
```powershell
Invoke-WebRequest http://localhost:8000/api/health
```

**4. Check Logs:**
```
C:\Program Files\LAN Dashboard\logs\
```

---

## Troubleshooting

### Service Won't Start

**Symptom:** Service shows "Stopped" status

**Solutions:**

1. **Check logs:**
   ```
   C:\Program Files\LAN Dashboard\logs\error.log
   ```

2. **Verify configuration:**
   - Ensure MIS/LMIS paths are correct
   - Check database passwords are set
   - Validate config.toml syntax

3. **Test backend manually:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\backend"
   .\lan-dashboard-backend.exe --config config.toml
   ```

4. **Check Windows Event Viewer:**
   - Open Event Viewer
   - Navigate to: Windows Logs > Application
   - Look for "LANDashboard" source

### Cannot Access Web Interface

**Symptom:** Browser shows "Connection refused" or "Cannot connect"

**Solutions:**

1. **Verify service is running:**
   ```powershell
   Get-Service LANDashboard
   ```

2. **Check firewall:**
   - Ensure port 8000 is allowed
   - Temporarily disable firewall to test

3. **Try different URL:**
   - http://localhost:8000
   - http://127.0.0.1:8000
   - http://[machine-name]:8000

4. **Check port conflicts:**
   ```powershell
   netstat -ano | findstr :8000
   ```

### Database Access Errors

**Symptom:** "Cannot connect to MIS/LMIS database" errors

**Solutions:**

1. **Verify database paths:**
   - Ensure files exist at configured paths
   - Check file permissions

2. **Check passwords:**
   - Verify environment variables are set
   - Restart service after setting variables

3. **Test Access Database Engine:**
   - Confirm 64-bit Access Database Engine is installed
   - Try opening database in Microsoft Access

4. **Check database file format:**
   - Supported: `.accdb` (Access 2007+) and `.mdb` (Access 2003)
   - Ensure files are not corrupted

### Permission Errors

**Symptom:** "Access denied" or permission errors

**Solutions:**

1. **Check service account permissions:**
   - Service runs as Local System by default
   - Grant read access to MIS/LMIS databases
   - Grant write access to `.private` directory

2. **Verify folder permissions:**
   ```powershell
   icacls "C:\Program Files\LAN Dashboard\.private"
   ```

3. **Run as different account:**
   - Open Services (services.msc)
   - Right-click LANDashboard service
   - Properties > Log On tab
   - Change service account if needed

### High Memory Usage

**Symptom:** Service consuming excessive RAM

**Solutions:**

1. **Check data loading:**
   - Large MIS/LMIS databases increase memory usage
   - Expected: 50-200 MB for typical datasets

2. **Review logs for errors:**
   - Look for repeated loading attempts
   - Check for memory leaks

3. **Restart service periodically:**
   - Set up scheduled task if needed

### Backup Failures

**Symptom:** Automatic backups not running or failing

**Solutions:**

1. **Check backup configuration:**
   - Verify backup schedule in admin interface
   - Ensure backup directory has write permissions

2. **Review backup logs:**
   ```
   C:\Program Files\LAN Dashboard\.private\backups\
   ```

3. **Test manual backup:**
   - Use admin interface to trigger manual backup
   - Check for error messages

---

## Uninstallation

### Complete Removal

**Warning:** This will remove all application files and optionally all data.

1. **Stop the service:**
   ```powershell
   Stop-Service LANDashboard
   ```

2. **Run uninstallation script:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\scripts"
   .\uninstall.ps1
   ```

3. **Choose data handling:**
   - Delete all data (default)
   - Keep user data: `.\uninstall.ps1 -KeepData`

### Preserve Data During Uninstallation

```powershell
.\uninstall.ps1 -KeepData
```

This will:
- Remove application files
- Remove Windows service
- **Backup user data** to: `Documents\LAN Dashboard Data Backup`
- Remove shortcuts and firewall rules

---

## Update Procedures

### In-Place Update

**Coming in future releases:** Automated update mechanism

**Current Manual Process:**

1. **Backup current data:**
   ```powershell
   Copy-Item "C:\Program Files\LAN Dashboard\.private" -Destination "C:\Backup\LAN-Data-Backup" -Recurse
   ```

2. **Stop service:**
   ```powershell
   Stop-Service LANDashboard
   ```

3. **Backup configuration:**
   ```powershell
   Copy-Item "C:\Program Files\LAN Dashboard\backend\config.toml" -Destination "C:\Backup\config.toml.backup"
   ```

4. **Replace backend executable:**
   - Download new version
   - Replace `lan-dashboard-backend.exe`

5. **Replace frontend files:**
   - Replace `frontend\dist\` contents

6. **Restore configuration:**
   - Review config.toml for new settings
   - Merge changes if needed

7. **Start service:**
   ```powershell
   Start-Service LANDashboard
   ```

8. **Verify:**
   ```powershell
   .\verify-installation.ps1
   ```

---

## Firewall Configuration

### Windows Firewall Rules

The installation creates two firewall rules:

1. **LAN Dashboard Backend (HTTP)** - Port 8000
   - Allows web interface access
   - Required for browser access

2. **LAN Dashboard Phone Sync (HTTPS)** - Port 3443
   - Allows phone synchronization
   - Required for Android QR scanning

### Manual Firewall Configuration

If installation skipped firewall setup:

```powershell
# Allow HTTP (port 8000)
New-NetFirewallRule -DisplayName "LAN Dashboard Backend (HTTP)" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow

# Allow HTTPS (port 3443)
New-NetFirewallRule -DisplayName "LAN Dashboard Phone Sync (HTTPS)" -Direction Inbound -Protocol TCP -LocalPort 3443 -Action Allow
```

### Third-Party Firewalls

If using third-party firewall software:
- Allow inbound TCP connections on port 8000
- Allow inbound TCP connections on port 3443
- Allow `lan-dashboard-backend.exe` through firewall

---

## Service Management

### Common Service Commands

**Start service:**
```powershell
Start-Service LANDashboard
```

**Stop service:**
```powershell
Stop-Service LANDashboard
```

**Restart service:**
```powershell
Restart-Service LANDashboard
```

**Check service status:**
```powershell
Get-Service LANDashboard
```

**View service details:**
```powershell
Get-Service LANDashboard | Select-Object *
```

### Configure Service Startup

**Set to automatic:**
```powershell
Set-Service -Name LANDashboard -StartupType Automatic
```

**Set to manual:**
```powershell
Set-Service -Name LANDashboard -StartupType Manual
```

**Disable:**
```powershell
Set-Service -Name LANDashboard -StartupType Disabled
```

---

## Support and Contact

For technical support:
- Review logs in `C:\Program Files\LAN Dashboard\logs\`
- Check Windows Event Viewer
- Review this guide's troubleshooting section

---

## Appendix: Directory Structure

```
C:\Program Files\LAN Dashboard\
├── backend\
│   ├── lan-dashboard-backend.exe     # Backend executable
│   └── config.toml                   # Configuration file
├── frontend\
│   └── dist\                         # Web interface files
│       ├── index.html
│       └── assets\
├── service\
│   ├── winsw.exe                     # Service wrapper
│   └── lan-dashboard-service.xml     # Service configuration
├── scripts\
│   ├── install.ps1                   # Installation script
│   ├── uninstall.ps1                 # Uninstallation script
│   ├── configure.ps1                 # Configuration wizard
│   ├── verify-installation.ps1       # Verification script
│   └── init-database.ps1             # Database initialization
├── .private\                         # User data (DO NOT DELETE)
│   ├── accounts.db                   # User accounts
│   ├── audit.db                      # Audit logs
│   ├── supervision.db                # Supervision records
│   ├── outreach.db                   # Outreach data
│   ├── backup-catalog.db             # Backup catalog
│   ├── backup-jobs.db                # Backup jobs
│   ├── backups\                      # Backup files
│   └── documents\                    # Document storage
└── logs\                             # Application logs
    ├── error.log
    ├── access.log
    └── verification-report-*.txt
```

---

## Appendix: Configuration Reference

### config.toml Structure

```toml
[app]
reporting_year = 2026                 # Fiscal/reporting year
adapter = "ado-ace16"                 # Database adapter

[source]
mis_path = "D:/Data/MIS/current.accdb"      # MIS database
lmis_path = "D:/Data/LMIS/current.accdb"    # LMIS database

[server]
host = "127.0.0.1"                    # Bind address (0.0.0.0 for all)
port = 8000                           # HTTP port

[server.security]
session_timeout = 900                 # 15 minutes
session_renewal_throttle = 300        # 5 minutes

[storage]
state_root = "C:/Program Files/LAN Dashboard/.private"
accounts_db = "C:/Program Files/LAN Dashboard/.private/accounts.db"
# ... other database paths ...

[logging]
level = "INFO"                        # DEBUG, INFO, WARNING, ERROR
log_dir = "C:/Program Files/LAN Dashboard/logs"
redact_secrets = true                 # Redact sensitive data in logs
```

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Phase:** 10 - Installation & Packaging
