# LAN Dashboard - Installation Guide

**Version:** 2.0  
**Last Updated:** December 2026  
**Audience:** System Administrators, IT Staff

---

## Table of Contents

1. [Introduction](#introduction)
2. [Before You Begin](#before-you-begin)
3. [System Requirements](#system-requirements)
4. [Prerequisites Installation](#prerequisites-installation)
5. [LAN Dashboard Installation](#lan-dashboard-installation)
6. [First-Time Setup](#first-time-setup)
7. [Verification](#verification)
8. [Troubleshooting](#troubleshooting)
9. [Next Steps](#next-steps)

---

## Introduction

This guide walks you through installing the LAN Dashboard on a Windows computer. The installation process takes approximately 10-15 minutes and requires administrator privileges.

**What you'll install:**
- LAN Dashboard backend service (runs automatically in the background)
- Web-based dashboard interface (accessed via browser)
- Database initialization
- Windows service configuration
- Firewall rules for network access

**Related Documentation:**
- [System Requirements](SYSTEM_REQUIREMENTS.md) - Detailed hardware and software requirements
- [Configuration Reference](CONFIGURATION_REFERENCE.md) - Configuration options after installation
- [Administrator Manual](ADMINISTRATOR_MANUAL.md) - Daily operations and management
- [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md) - Solutions to common problems

---

## Before You Begin

### What You'll Need

1. **Administrator Access:** You must be logged in as an administrator on the target Windows computer
2. **Installation Package:** The LAN Dashboard installation files (extracted from the distribution ZIP)
3. **MIS Database:** The path to your MIS database file (.mdb or .accdb)
4. **LMIS Database:** The path to your LMIS database file (.mdb or .accdb)
5. **15 Minutes:** Set aside uninterrupted time for installation

### Important Notes

⚠️ **ACE Driver Requirement:** The LAN Dashboard requires the Microsoft Access Database Engine (ACE) to read MIS/LMIS databases. This must be installed separately (see Prerequisites section).

⚠️ **Backup Recommendation:** If you're upgrading from an existing installation, back up your data first (see [Update Guide](UPDATE_GUIDE.md)).

⚠️ **Network Access:** The dashboard will be accessible on your local network via HTTPS on port 8000.

---

## System Requirements

### Quick Checklist

Before proceeding, verify your system meets these requirements:

- [ ] Windows 10 (Build 10240+), Windows 11, Windows Server 2019, or Windows Server 2022
- [ ] 64-bit operating system (x64 architecture)
- [ ] At least 2 GB of available RAM
- [ ] At least 500 MB of free disk space (2 GB recommended for data growth)
- [ ] .NET Framework 4.6.1 or higher
- [ ] Microsoft 365 Access Runtime (x64) or equivalent ACE driver
- [ ] Administrator privileges

**Detailed requirements:** See [System Requirements Document](SYSTEM_REQUIREMENTS.md)

---

## Prerequisites Installation

The LAN Dashboard requires two software components to be installed before you can proceed.

### 1. .NET Framework 4.6.1 or Higher

#### Check if Already Installed

Most modern Windows systems already have this installed. To check:

1. Press `Windows + R`
2. Type `regedit` and press Enter
3. Navigate to: `HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full`
4. Look for a `Release` value of `394254` or higher

If the key exists and the value is 394254 or higher, you already have .NET Framework 4.6.1+ installed.

#### Installation (if needed)

1. Download from: https://dotnet.microsoft.com/download/dotnet-framework
2. Run the installer
3. Follow the on-screen instructions
4. Restart your computer if prompted

**Note:** Windows 10 (version 1607+) and Windows Server 2016+ include .NET Framework 4.6.1 or higher by default.

---

### 2. Microsoft Access Database Engine (ACE) - REQUIRED

The ACE driver is **essential** for reading MIS and LMIS databases. Without it, the LAN Dashboard cannot function.

#### Check if Already Installed

Run this PowerShell command as Administrator:

```powershell
Test-Path "HKLM:\SOFTWARE\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE"
```

If it returns `True`, the ACE driver is installed. If it returns `False`, you need to install it.

#### Where to Download

**Recommended:** Microsoft 365 Access Runtime (x64)

Download from: https://www.microsoft.com/en-us/download/details.aspx?id=50040

⚠️ **Important:** Download the **64-bit (x64)** version, not the 32-bit version.

#### Installation Steps

1. **Close all Microsoft Office applications** (Word, Excel, PowerPoint, Access, etc.)

2. **Check for existing Office installations:**
   - If you have 32-bit Office installed, you **cannot** install 64-bit ACE (and vice versa)
   - If you have no Office installed, proceed with 64-bit ACE
   - If you have 64-bit Office installed, proceed with 64-bit ACE

3. **Download the installer:**
   - File name: `AccessDatabaseEngine_X64.exe` (approximately 30 MB)
   - Save to a location you can remember (e.g., your Downloads folder)

4. **Run the installer:**
   - Right-click the downloaded file
   - Select "Run as administrator"
   - Accept the license agreement
   - Click "Install"
   - Wait for installation to complete (1-2 minutes)

5. **Verify installation:**
   - Run the PowerShell check command again (from step "Check if Already Installed")
   - It should now return `True`

#### Offline Installation

If your target computer does not have internet access:

1. Download `AccessDatabaseEngine_X64.exe` on a computer with internet
2. Copy the file to a USB drive
3. Transfer to the target computer
4. Install as described above

#### Troubleshooting ACE Installation

**Problem:** "Another version is already installed"

**Solution:** You have a conflicting Office installation. Options:
- Use the same architecture (32-bit or 64-bit) for both Office and ACE
- Contact your IT administrator if you need different architectures

**Problem:** "Setup failed"

**Solution:**
1. Ensure all Office applications are closed
2. Restart your computer
3. Try installation again
4. If still failing, check Windows Event Viewer for error details

---

### Important Limitation Notice

⚠️ **Service Use of ACE Driver**

The LAN Dashboard uses the Microsoft Access Database Engine in a Windows service context. While this configuration works technically, Microsoft's documentation indicates that service/server-side use is not fully supported. This is a documented limitation that has been reviewed and accepted.

**What this means:**
- The dashboard will function correctly for reading MIS/LMIS databases
- Technical operation has been verified in Phase 1 testing
- Vendor support for this specific use case may be limited
- This does not violate license terms, but may not be covered by Microsoft support

**Owner Acknowledgment:** This limitation has been explicitly reviewed and accepted as a known operational constraint.

---

## LAN Dashboard Installation

Once prerequisites are installed, you can proceed with the main installation.

### Step 1: Extract Installation Files

1. Locate the LAN Dashboard distribution ZIP file (e.g., `lan-dashboard-2.0.zip`)
2. Right-click the ZIP file and select "Extract All..."
3. Choose an extraction location (e.g., `C:\Temp\lan-dashboard`)
4. Click "Extract"

**[Screenshot placeholder: Extraction dialog]**

### Step 2: Run Installation Script

1. Open the extracted folder
2. Navigate to the `scripts` subfolder
3. Right-click `install.ps1`
4. Select "Run with PowerShell"

**Alternative method (if right-click doesn't work):**

1. Open PowerShell as Administrator:
   - Press `Windows + X`
   - Select "Windows PowerShell (Admin)" or "Terminal (Admin)"
2. Navigate to the scripts folder:
   ```powershell
   cd "C:\Temp\lan-dashboard\scripts"
   ```
3. Run the installation script:
   ```powershell
   .\install.ps1
   ```

**[Screenshot placeholder: PowerShell window running install.ps1]**

### Step 3: Pre-Flight Checks

The installer will automatically check your system. You'll see:

```
═══════════════════════════════════════════════════════
   LAN Dashboard Installation
═══════════════════════════════════════════════════════

Checking system requirements...
✓ Administrator privileges confirmed
✓ Windows version: Windows 10 (Build 19045)
✓ .NET Framework: 4.8 (Release 528040)
✓ ACE Driver: Installed (Microsoft.ACE.OLEDB.16.0)
✓ Available RAM: 8.0 GB
✓ Free disk space: 125 GB

All checks passed. Ready to install.
```

If any checks fail, the installer will display an error message with instructions.

### Step 4: Choose Installation Location

**Default location:** `C:\Program Files\LAN Dashboard`

```
Enter installation path [C:\Program Files\LAN Dashboard]:
```

- Press `Enter` to use the default location
- Or type a custom path and press `Enter`

**Recommendation:** Use the default location unless you have a specific reason to change it.

### Step 5: Configure MIS Database Path

```
Enter path to MIS database (.mdb or .accdb):
```

Type the full path to your MIS database file. Examples:

- `D:\Data\MIS.accdb`
- `E:\Databases\Ministry_MIS.mdb`
- `\\Server\Share\MIS.accdb` (network path)

**Important:**
- The file must exist and be readable
- The service account will need Read permissions on this file
- Use the full path, not a relative path

### Step 6: Configure LMIS Database Path

```
Enter path to LMIS database (.mdb or .accdb):
```

Type the full path to your LMIS database file, similar to the MIS path.

### Step 7: Automatic Installation

The installer will now proceed automatically through these steps:

```
[1/8] Creating installation directories...
[2/8] Copying backend files (87.5 MB)...
[3/8] Copying frontend files (1.2 MB)...
[4/8] Generating configuration...
[5/8] Initializing databases...
[6/8] Installing Windows service...
[7/8] Configuring firewall...
[8/8] Creating shortcuts...

Installation complete!
```

This process typically takes 2-5 minutes depending on disk speed.

**[Screenshot placeholder: Installation progress]**

---

## First-Time Setup

After installation completes, you'll be prompted to create the first administrator account.

### Create Administrator Account

```
═══════════════════════════════════════════════════════
   First-Time Setup: Administrator Account
═══════════════════════════════════════════════════════

This account will have full access to the LAN Dashboard.

Enter username:
```

#### Username Requirements

- 3 to 50 characters
- Letters, numbers, and underscores only
- Cannot be: admin, root, system, administrator (unless explicitly desired)

**Example:** `jdoe` or `admin_user`

#### Password Requirements

```
Enter password (minimum 12 characters):
Confirm password:
```

Your password must meet these requirements:
- At least 12 characters long
- Mix of uppercase and lowercase letters
- At least one number
- At least one special character (!, @, #, $, etc.)

**Example of a strong password:** `Dashboard@2026!Secure`

⚠️ **Important:** Write down or save this password securely. You'll need it to log in. Password recovery requires database access.

#### Account Creation Confirmation

```
✓ Administrator account created successfully

Username: jdoe
Role: Administrator (full access)
```

---

## Verification

After installation, the installer automatically verifies the setup.

### Automatic Verification Checks

```
Running post-installation verification...

✓ Service installed: LANDashboard
✓ Service status: Running
✓ Backend executable exists
✓ Frontend files exist (index.html + 5 assets)
✓ Configuration file valid
✓ Database: accounts.db (initialized)
✓ Database: audit.db (initialized)
✓ Database: supervision.db (initialized)
✓ Database: outreach.db (initialized)
✓ Database: backup_catalog.db (initialized)
✓ Database: backup_jobs.db (initialized)
✓ Firewall rule: LAN Dashboard Backend (Enabled)
✓ HTTP endpoint responding: https://localhost:8000/api/health
✓ Admin account created: 1 user found

All verification checks passed!
```

### Manual Verification

If you want to manually verify the installation later:

1. **Check service status:**
   ```powershell
   Get-Service -Name "LANDashboard"
   ```
   
   Expected output: `Status: Running`

2. **Test HTTP endpoint:**
   ```powershell
   Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing
   ```
   
   Expected output: `StatusCode: 200`

3. **Open dashboard in browser:**
   - Open your browser (Chrome, Edge, or Firefox recommended)
   - Navigate to: `https://localhost:8000`
   - You should see the LAN Dashboard login page

**[Screenshot placeholder: Dashboard login page]**

---

## Installation Complete

### Installation Summary

```
═══════════════════════════════════════════════════════
   Installation Complete!
═══════════════════════════════════════════════════════

Installation Path: C:\Program Files\LAN Dashboard
Service Name: LANDashboard
Service Status: Running
API Endpoint: https://localhost:8000

Database Configuration:
- MIS Path: D:\Data\MIS.accdb
- LMIS Path: D:\Data\LMIS.accdb

Administrator Account: jdoe
```

### Access the Dashboard

1. **On this computer:**
   - Open your browser
   - Go to: `https://localhost:8000`
   - Login with the administrator credentials you created

2. **From another computer on your network:**
   - Find this computer's IP address (see below)
   - Go to: `https://[IP-ADDRESS]:8000`
   - Login with administrator credentials

**To find your IP address:**
```powershell
ipconfig | findstr IPv4
```

Look for the IPv4 Address under your active network adapter.

### Desktop Shortcut

A shortcut named "LAN Dashboard" has been created on your desktop. Double-click it to open the dashboard in your browser.

---

## Troubleshooting

### Installation Issues

#### "Must run as Administrator"

**Problem:** Installation script won't run

**Solution:**
1. Right-click PowerShell
2. Select "Run as administrator"
3. Run the install script again

#### "ACE Driver not detected"

**Problem:** Microsoft Access Database Engine not found

**Solution:**
1. Install Microsoft 365 Access Runtime (x64) as described in Prerequisites section
2. Restart the installation
3. See [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md) for detailed ACE troubleshooting

#### "Service installation failed"

**Problem:** Windows service won't install

**Solution:**
1. Check if service already exists: `Get-Service -Name "LANDashboard"`
2. If exists, run uninstall first: `.\uninstall.ps1`
3. Try installation again
4. Check installation log in `%TEMP%\lan-dashboard-install-*.log`

#### "Port 8000 already in use"

**Problem:** Another application is using port 8000

**Solution:**
1. Find what's using the port:
   ```powershell
   netstat -ano | findstr :8000
   ```
2. Stop the conflicting application
3. Or edit `config.toml` to use a different port (see [Configuration Reference](CONFIGURATION_REFERENCE.md))

#### "MIS/LMIS file not found"

**Problem:** Installer can't find database files

**Solution:**
1. Verify the file path is correct (use Windows Explorer to check)
2. Verify the file is not open in Microsoft Access
3. Check file permissions (service account needs Read access)
4. Use full path, not relative path

### Service Issues

#### Service won't start

**Solution:**
1. Check service status:
   ```powershell
   Get-Service -Name "LANDashboard"
   ```
2. Try starting manually:
   ```powershell
   Start-Service -Name "LANDashboard"
   ```
3. Check error logs in: `C:\Program Files\LAN Dashboard\logs\`
4. See [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md) for detailed diagnostics

#### Can't access dashboard from browser

**Solution:**
1. Verify service is running (see above)
2. Check Windows Firewall isn't blocking port 8000
3. Try accessing from localhost first: `https://localhost:8000`
4. Check browser console for errors (F12)
5. See [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md)

### Database Issues

#### "Cannot open MIS database"

**Solution:**
1. Verify ACE driver is installed (see Prerequisites)
2. Check MIS database file is not locked by another application
3. Verify service account has Read permissions on the MIS file
4. Check database file is not corrupted
5. See [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md) - MIS/LMIS Loading Failures section

---

## Next Steps

After successful installation:

1. **Log in to the dashboard**
   - Open `https://localhost:8000` in your browser
   - Use the administrator credentials you created

2. **Review configuration**
   - See [Configuration Reference](CONFIGURATION_REFERENCE.md) for all settings
   - Adjust reporting year if needed
   - Configure backup schedule

3. **Create additional user accounts**
   - See [Administrator Manual](ADMINISTRATOR_MANUAL.md) - User Administration section
   - Create accounts for other users (officers, assistants)
   - Assign appropriate roles and permissions

4. **Set up backups**
   - Configure backup password (see Administrator Manual)
   - Set backup schedule (default: daily at 5 PM)
   - Test backup and restore functionality

5. **Configure monthly data updates**
   - Learn how to replace MIS/LMIS database files each month
   - See [Update Guide](UPDATE_GUIDE.md) - Data Updates section

6. **Train users**
   - Share dashboard URL with users
   - Provide login credentials
   - Review user documentation (if available)

---

## Getting Help

### Documentation

- **[Configuration Reference](CONFIGURATION_REFERENCE.md)** - All configuration options
- **[Administrator Manual](ADMINISTRATOR_MANUAL.md)** - Operations guide
- **[Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md)** - Problem resolution
- **[System Requirements](SYSTEM_REQUIREMENTS.md)** - Hardware/software specs
- **[Update Guide](UPDATE_GUIDE.md)** - Updating dashboard and data

### Log Files

Installation and service logs are located at:
- Installation log: `%TEMP%\lan-dashboard-install-[timestamp].log`
- Service logs: `C:\Program Files\LAN Dashboard\logs\`

### Support

For installation support:
1. Review the [Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md)
2. Check log files for error messages
3. Contact your IT administrator or technical support team

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Part of:** LAN Dashboard Phase 10 Documentation Suite
