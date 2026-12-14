# LAN Dashboard Installation Scripts

**Phase 10 WP-10C: Installation Scripts**  
**Last Updated:** December 13, 2026

This directory contains PowerShell scripts for installing, updating, and uninstalling the LAN Dashboard application.

---

## Contents

- [Prerequisites](#prerequisites)
- [Scripts Overview](#scripts-overview)
- [Installation](#installation)
- [Updating](#updating)
- [Uninstallation](#uninstallation)
- [Configuration Template](#configuration-template)
- [Database Initialization](#database-initialization)
- [Common Scenarios](#common-scenarios)
- [Troubleshooting](#troubleshooting)

---

## Prerequisites

### System Requirements

- **Operating System:** Windows 10, Windows 11, Windows Server 2019, or Windows Server 2022
- **Administrator Rights:** All scripts require Administrator privileges
- **.NET Framework:** 4.6.1 or later (required by WinSW service wrapper)
- **ACE Driver:** Microsoft Access Database Engine 2016 (x64)

### ACE Driver Installation

The Microsoft Access Database Engine (ACE) driver is **required** to read Access database files.

**Download:** https://www.microsoft.com/en-us/download/details.aspx?id=54920

**Important Notes:**
- Download the **x64 version** (AccessDatabaseEngine_X64.exe)
- If you have 32-bit Office installed, you may need to use the `/passive` flag:
  ```
  AccessDatabaseEngine_X64.exe /passive
  ```
- The installation script will check for ACE and provide instructions if not found

### Build Outputs Required

Before running installation scripts, ensure build outputs exist:

- **Backend:** `backend/dist/lan-dashboard/` (PyInstaller output)
- **Frontend:** `frontend/dist/` (Vite build output)
- **WinSW:** `dist/KscPhase1-DashboardTest/service-wrapper/WinSW.NET461.exe`

See `docs/deployment/` for build instructions.

---

## Scripts Overview

| Script | Purpose | Requires Admin |
|--------|---------|----------------|
| `install.ps1` | Install LAN Dashboard | ✓ |
| `update.ps1` | Update existing installation | ✓ |
| `uninstall.ps1` | Remove LAN Dashboard | ✓ |
| `init-databases.ps1` | Initialize application databases | ✓ |

---

## Installation

### Interactive Installation

The simplest way to install is to run the script without parameters:

```powershell
# Open PowerShell as Administrator
cd deployment\scripts
.\install.ps1
```

The script will:
1. Validate system prerequisites
2. Prompt for installation directory
3. Prompt for MIS and LMIS database paths
4. Prompt for default reporting year
5. Copy application files
6. Create configuration
7. Initialize databases
8. Configure Windows service
9. Create firewall rules
10. Create desktop and start menu shortcuts

### Unattended Installation

For automated deployment, provide all parameters:

```powershell
.\install.ps1 `
    -InstallPath "C:\Program Files\LAN Dashboard" `
    -MISPath "D:\databases\MIS.accdb" `
    -LMISPath "D:\databases\LMIS.accdb" `
    -ReportingYear 2026 `
    -Unattended
```

### Custom Installation Path

```powershell
.\install.ps1 -InstallPath "D:\LAN Dashboard"
```

### Post-Installation Steps

1. **Start the service** (if not started during installation):
   ```powershell
   Start-Service LANDashboard
   ```

2. **Access the dashboard:**
   - Open browser: https://localhost:8000
   - Accept self-signed certificate warning (development only)

3. **Complete first-admin setup:**
   - Create the first administrator account
   - This is required on first run

4. **Configure backup password:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\scripts"
   .\configure-backup.ps1
   ```

---

## Updating

### Interactive Update

```powershell
# Open PowerShell as Administrator
cd deployment\scripts
.\update.ps1
```

The script will:
1. Detect installation path automatically
2. Create backup of current installation
3. Stop the service
4. Replace application files
5. Preserve all user data and configuration
6. Run database migrations (if needed)
7. Restart the service

### Update Specific Installation

```powershell
.\update.ps1 -InstallPath "C:\Program Files\LAN Dashboard"
```

### Update Without Backup (Not Recommended)

```powershell
.\update.ps1 -SkipBackup
```

**Warning:** Skipping backup is not recommended. If the update fails, you will not be able to restore the previous version automatically.

### Automated Update

```powershell
.\update.ps1 -Force
```

This skips confirmation prompts but still creates a backup.

### After Update

1. **Verify service is running:**
   ```powershell
   Get-Service LANDashboard
   ```

2. **Check service logs** (if issues):
   ```
   C:\Program Files\LAN Dashboard\logs\
   ```

3. **Access dashboard:**
   - https://localhost:8000

### Rollback After Failed Update

If the update fails, you can restore from the automatic backup:

1. **Stop the service:**
   ```powershell
   Stop-Service LANDashboard
   ```

2. **Restore backend:**
   ```powershell
   $backup = "C:\Program Files\LAN Dashboard\backups\update-YYYY-MM-DD_HHMMSS"
   $install = "C:\Program Files\LAN Dashboard"
   
   Remove-Item "$install\backend" -Recurse -Force
   Copy-Item "$backup\backend" -Destination "$install\backend" -Recurse
   ```

3. **Restore configuration:**
   ```powershell
   Copy-Item "$backup\config.toml" -Destination $install -Force
   ```

4. **Restart service:**
   ```powershell
   Start-Service LANDashboard
   ```

---

## Uninstallation

### Interactive Uninstallation

```powershell
# Open PowerShell as Administrator
cd deployment\scripts
.\uninstall.ps1
```

The script will:
1. Detect installation path automatically
2. Prompt whether to keep user data
3. Stop and remove the service
4. Remove firewall rules
5. Remove shortcuts and start menu entries
6. Remove application files

### Uninstall and Keep Data

To preserve user accounts, documents, and backups:

```powershell
.\uninstall.ps1 -KeepData
```

This removes the application but keeps:
- User accounts and permissions (`.private/accounts.db`)
- Supervision records (`.private/supervision.db`)
- Client documents (`.private/documents/`)
- Backup archives (`.private/backups/`)
- Outreach data (`.private/outreach.db`)

### Uninstall Specific Installation

```powershell
.\uninstall.ps1 -InstallPath "C:\Program Files\LAN Dashboard"
```

### Automated Uninstallation

```powershell
.\uninstall.ps1 -Force
```

This skips confirmation prompts.

### Complete Removal

To remove everything including data:

```powershell
.\uninstall.ps1 -Force
# When prompted, choose 'N' for "Keep user data?"
```

### Manual Cleanup (If Script Fails)

If uninstallation script fails, remove components manually:

1. **Remove service:**
   ```powershell
   sc.exe delete LANDashboard
   ```

2. **Remove firewall rule:**
   ```powershell
   Remove-NetFirewallRule -Name "LANDashboard-HTTP"
   ```

3. **Delete installation directory:**
   ```powershell
   Remove-Item "C:\Program Files\LAN Dashboard" -Recurse -Force
   ```

4. **Remove shortcuts:**
   - Desktop: `C:\Users\Public\Desktop\LAN Dashboard.url`
   - Start Menu: `C:\ProgramData\Microsoft\Windows\Start Menu\Programs\LAN Dashboard\`

---

## Configuration Template

The `config.template.toml` file is used during installation to generate the runtime configuration.

**Template variables:**
- `{{MIS_PATH}}` - Path to MIS database
- `{{LMIS_PATH}}` - Path to LMIS database
- `{{STORAGE_ROOT}}` - Application data directory
- `{{REPORTING_YEAR}}` - Default reporting year

**Generated file:** `<InstallPath>/config.toml`

### Manual Configuration

After installation, you can edit `config.toml` directly:

```toml
[source]
mis_path = "D:/databases/MIS.accdb"
lmis_path = "D:/databases/LMIS.accdb"

[storage]
root = "C:/Program Files/LAN Dashboard/.private"

[app]
reporting_year = 2026
adapter = "ado-ace16"
```

**Important:**
- Use forward slashes (`/`) or escape backslashes (`\\`) in paths
- Never store passwords in `config.toml`
- Use environment variables for passwords:
  - `LAN_MIS_PASSWORD` - MIS database password
  - `LAN_LMIS_PASSWORD` - LMIS database password

After editing, restart the service:
```powershell
Restart-Service LANDashboard
```

---

## Database Initialization

The `init-databases.ps1` script creates all required SQLite databases.

### Usage

```powershell
.\init-databases.ps1 -InstallPath "C:\Program Files\LAN Dashboard"
```

### With Verification

```powershell
.\init-databases.ps1 -InstallPath "C:\Program Files\LAN Dashboard" -Verify
```

### Databases Created

| Database | Purpose |
|----------|---------|
| `accounts.db` | User accounts and authentication |
| `audit.db` | Audit logs and security events |
| `supervision.db` | Supervision records and collaborative editing |
| `outreach.db` | Outreach phone data and device trust |
| `backup-catalog.db` | Backup archive tracking |
| `documents-metadata.db` | Document metadata and access control |

### Manual Initialization

If the script fails, you can initialize databases manually:

```powershell
cd "C:\Program Files\LAN Dashboard\backend"
$env:PYTHONPATH = "C:\Program Files\LAN Dashboard\backend"
python -m app.setup.database_init "C:\Program Files\LAN Dashboard\.private"
```

---

## Common Scenarios

### Scenario 1: Fresh Installation

```powershell
# 1. Ensure ACE driver is installed
# 2. Build backend and frontend
# 3. Run installation
.\install.ps1

# 4. Start service (if not auto-started)
Start-Service LANDashboard

# 5. Access dashboard
Start-Process "https://localhost:8000"

# 6. Complete first-admin setup in browser
# 7. Configure backup password
cd "C:\Program Files\LAN Dashboard\scripts"
.\configure-backup.ps1
```

### Scenario 2: Update to New Version

```powershell
# 1. Build new backend and frontend versions
# 2. Run update script
.\update.ps1

# Service is automatically restarted
# Access dashboard at https://localhost:8000
```

### Scenario 3: Move Installation to New Server

```powershell
# On old server:
# 1. Stop service
Stop-Service LANDashboard

# 2. Copy .private directory and config.toml to new server

# On new server:
# 1. Install LAN Dashboard
.\install.ps1

# 2. Stop service
Stop-Service LANDashboard

# 3. Replace .private directory and config.toml with copied versions
# 4. Start service
Start-Service LANDashboard
```

### Scenario 4: Reinstall After Corruption

```powershell
# 1. Backup user data
Copy-Item "C:\Program Files\LAN Dashboard\.private" -Destination "C:\Backup\.private" -Recurse

# 2. Uninstall
.\uninstall.ps1 -Force

# 3. Reinstall
.\install.ps1

# 4. Stop service
Stop-Service LANDashboard

# 5. Restore user data
Remove-Item "C:\Program Files\LAN Dashboard\.private" -Recurse -Force
Copy-Item "C:\Backup\.private" -Destination "C:\Program Files\LAN Dashboard\.private" -Recurse

# 6. Start service
Start-Service LANDashboard
```

---

## Troubleshooting

### Installation Fails: "ACE driver not found"

**Problem:** Microsoft Access Database Engine is not installed.

**Solution:**
1. Download from: https://www.microsoft.com/en-us/download/details.aspx?id=54920
2. Install AccessDatabaseEngine_X64.exe
3. If you have 32-bit Office: `AccessDatabaseEngine_X64.exe /passive`
4. Run installation script again

### Installation Fails: ".NET Framework 4.6.1 required"

**Problem:** .NET Framework is too old or not installed.

**Solution:**
1. Download from: https://dotnet.microsoft.com/download/dotnet-framework
2. Install .NET Framework 4.8 (recommended)
3. Reboot if prompted
4. Run installation script again

### Service Won't Start After Update

**Problem:** Service fails to start after update.

**Solution:**
1. Check service logs: `C:\Program Files\LAN Dashboard\logs\`
2. Check Windows Event Viewer: Applications and Services Logs → Windows Service
3. Restore from backup (see "Rollback After Failed Update" section)
4. If still failing, reinstall completely

### "Path does not exist" Error

**Problem:** Script cannot find MIS or LMIS database.

**Solution:**
1. Verify database file path is correct
2. Ensure network paths are accessible
3. Check file permissions
4. Use UNC paths for network drives: `\\server\share\database.accdb`

### Service Installed But Not Visible

**Problem:** Service was created but doesn't appear in Services.

**Solution:**
1. Refresh Services console (F5)
2. Check service manually:
   ```powershell
   Get-Service LANDashboard
   ```
3. If not found, reinstall service:
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\lan-dashboard-service.exe install
   ```

### Firewall Rule Not Created

**Problem:** Firewall rule creation failed.

**Solution:**
Create manually:
```powershell
New-NetFirewallRule -Name "LANDashboard-HTTP" `
    -DisplayName "LAN Dashboard (HTTP)" `
    -Direction Inbound `
    -Action Allow `
    -Protocol TCP `
    -LocalPort 8000 `
    -Profile Any `
    -Enabled True
```

### Database Initialization Fails

**Problem:** init-databases.ps1 fails with Python error.

**Solution:**
1. Ensure Python 3.8+ is installed and in PATH
2. Check Python version: `python --version`
3. Try manual initialization:
   ```powershell
   cd "C:\Program Files\LAN Dashboard\backend"
   $env:PYTHONPATH = "C:\Program Files\LAN Dashboard\backend"
   python -m app.setup.database_init "C:\Program Files\LAN Dashboard\.private"
   ```

### Cannot Access Dashboard After Installation

**Problem:** Browser shows connection error at https://localhost:8000.

**Solution:**
1. Check service is running:
   ```powershell
   Get-Service LANDashboard
   ```
2. If stopped, start it:
   ```powershell
   Start-Service LANDashboard
   ```
3. Check service logs for errors
4. Verify firewall rule exists
5. Try different browser
6. Check if port 8000 is already in use:
   ```powershell
   netstat -ano | findstr :8000
   ```

### "Access Denied" During Installation

**Problem:** Permission errors during file copy.

**Solution:**
1. Ensure running as Administrator
2. Check destination folder permissions
3. Disable antivirus temporarily (if blocking)
4. Close any applications that might have files open

---

## Support

For additional help:

- **Documentation:** `C:\Program Files\LAN Dashboard\docs\`
- **Service Logs:** `C:\Program Files\LAN Dashboard\logs\`
- **Configuration:** `C:\Program Files\LAN Dashboard\config.toml`

---

## Version History

- **1.0** (December 13, 2026) - Initial release with Phase 10 WP-10C
  - install.ps1: Interactive and unattended installation
  - update.ps1: Safe updates with automatic backup
  - uninstall.ps1: Clean removal with optional data preservation
  - init-databases.ps1: Database initialization
  - config.template.toml: Configuration template
