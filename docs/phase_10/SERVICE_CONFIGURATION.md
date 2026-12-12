# LAN Dashboard Windows Service Configuration

**Phase 10 Part 2A Deliverable**  
**Date:** December 11, 2026  
**Status:** Complete

---

## Overview

This document describes the Windows Service configuration for the LAN Dashboard backend using WinSW (Windows Service Wrapper). The service allows the backend to run automatically on system startup and restart on failure.

---

## WinSW Overview

**WinSW (Windows Service Wrapper)** is a lightweight utility that wraps any executable as a Windows service without requiring .NET code in the application.

**Key Features:**
- XML-based configuration
- Automatic restart on failure
- Log rotation
- Service account configuration
- Dependency management
- No application code changes required

**Download:** https://github.com/winsw/winsw/releases  
**Recommended Version:** WinSW v2.12.0 or later  
**Requirements:** .NET Framework 4.6.1+

---

## Service Configuration

### Service Identity

| Property | Value |
|----------|-------|
| Service ID | `LANDashboard` |
| Display Name | `LAN Dashboard` |
| Description | LAN Dashboard Backend Service - Provides API and data processing for the LAN Dashboard web application |
| Startup Mode | Automatic |
| Port | 8000 (HTTPS) |

### File Structure

```
lan-dashboard/
├── service/
│   ├── lan-dashboard-service.exe        # WinSW executable (renamed)
│   ├── lan-dashboard-service.xml        # Service configuration
│   ├── install-service.ps1              # Installation script
│   ├── uninstall-service.ps1            # Uninstallation script
│   ├── start-service.ps1                # Start service script
│   └── stop-service.ps1                 # Stop service script
├── backend/
│   ├── dist/
│   │   └── lan-dashboard-backend.exe    # PyInstaller packaged backend
│   └── config.toml                      # Configuration file
└── logs/
    ├── lan-dashboard-service.out.log    # Service stdout log
    ├── lan-dashboard-service.err.log    # Service stderr log
    └── lan-dashboard-service.wrapper.log # WinSW wrapper log
```

---

## Configuration Details

### Executable Configuration

**Backend Executable:**
```
%BASE%\..\backend\dist\lan-dashboard-backend.exe
```

**Command-Line Arguments:**
```
--config "%BASE%\..\backend\config.toml"
```

**Working Directory:**
```
%BASE%\..\backend
```

The `%BASE%` variable refers to the directory containing the WinSW executable (`service/`).

### Logging Configuration

**Mode:** Roll-by-size  
**Size Threshold:** 10 MB per log file  
**Files Retained:** 8 historical files  
**Log Location:** `../logs/` (relative to service directory)

**Log Files:**
- `lan-dashboard-service.out.log` - Standard output
- `lan-dashboard-service.err.log` - Standard error
- `lan-dashboard-service.wrapper.log` - WinSW internal log

**Log Rotation:** Automatic when size exceeds 10 MB

### Failure Recovery

**Recovery Actions:**
1. **First failure:** Restart after 1 minute
2. **Second failure:** Restart after 2 minutes
3. **Third failure:** Restart after 5 minutes
4. **Fourth failure:** No action (requires manual intervention)

**Failure Counter Reset:** 1 day (after 24 hours without failure, counter resets)

### Environment Variables

```
PYTHONUNBUFFERED=1          # Disable Python output buffering
LAN_DASHBOARD_ENV=production # Environment indicator
```

### Service Account

**Default:** Local System account

**To use a custom account**, uncomment and configure in `lan-dashboard-service.xml`:

```xml
<serviceaccount>
  <domain>DOMAIN</domain>
  <user>ServiceAccount</user>
  <password>%SERVICE_PASSWORD%</password>
  <allowservicelogon>true</allowservicelogon>
</serviceaccount>
```

**Permissions Required:**
- Read/write access to backend directory
- Read access to MIS/LMIS database files
- Write access to logs directory
- Network access on port 8000

---

## Installation Instructions

### Prerequisites

1. **Windows Version:** Windows 10/11 or Windows Server 2019/2022
2. **.NET Framework:** 4.6.1 or later (usually pre-installed)
3. **Administrator Rights:** Required for service installation
4. **Backend Executable:** `backend/dist/lan-dashboard-backend.exe` must exist
5. **WinSW Executable:** Download from GitHub and place in `service/` directory

### Step 1: Download WinSW

1. Go to: https://github.com/winsw/winsw/releases
2. Download `WinSW-x64.exe` (for 64-bit Windows)
3. Place in `service/` directory
4. Rename to: `lan-dashboard-service.exe`

### Step 2: Run Installation Script

Open PowerShell as Administrator:

```powershell
cd D:\LAN2\service
.\install-service.ps1
```

**What the script does:**
1. Validates administrator privileges
2. Checks for WinSW executable and configuration
3. Checks for backend executable (warns if missing)
4. Uninstalls existing service if present
5. Creates logs directory
6. Installs the Windows service
7. Configures firewall rule (port 8000)
8. Sets service to automatic startup
9. Optionally starts the service

### Step 3: Verify Installation

```powershell
# Check service status
Get-Service -Name "LANDashboard"

# Check firewall rule
Get-NetFirewallRule -DisplayName "LAN Dashboard Backend"

# View recent logs
Get-Content ..\logs\lan-dashboard-service.out.log -Tail 50
```

---

## Service Management

### Start Service

**Using script:**
```powershell
.\start-service.ps1
```

**Using Windows commands:**
```powershell
net start LANDashboard
# or
Start-Service -Name "LANDashboard"
```

**Using WinSW directly:**
```powershell
.\lan-dashboard-service.exe start
```

### Stop Service

**Using script:**
```powershell
.\stop-service.ps1
```

**Using Windows commands:**
```powershell
net stop LANDashboard
# or
Stop-Service -Name "LANDashboard"
```

**Using WinSW directly:**
```powershell
.\lan-dashboard-service.exe stop
```

### Restart Service

```powershell
.\stop-service.ps1
.\start-service.ps1
```

Or:

```powershell
Restart-Service -Name "LANDashboard"
```

### Check Service Status

```powershell
Get-Service -Name "LANDashboard"
```

Output shows:
- **Running** - Service is active
- **Stopped** - Service is not running
- **Starting** - Service is starting up
- **Stopping** - Service is shutting down

### View Service Configuration

```powershell
Get-Service -Name "LANDashboard" | Select-Object *
```

---

## Uninstallation

### Run Uninstallation Script

```powershell
cd D:\LAN2\service
.\uninstall-service.ps1
```

**What the script does:**
1. Validates administrator privileges
2. Confirms uninstallation with user
3. Stops the service if running
4. Uninstalls the Windows service
5. Removes firewall rule
6. Optionally deletes log files

### Manual Uninstallation

If the script fails:

```powershell
# Stop service
.\lan-dashboard-service.exe stop

# Uninstall service
.\lan-dashboard-service.exe uninstall

# Remove firewall rule
Remove-NetFirewallRule -DisplayName "LAN Dashboard Backend"
```

---

## Troubleshooting

### Service Won't Start

**Check logs:**
```powershell
Get-Content ..\logs\lan-dashboard-service.out.log -Tail 50
Get-Content ..\logs\lan-dashboard-service.err.log -Tail 50
Get-Content ..\logs\lan-dashboard-service.wrapper.log -Tail 50
```

**Common issues:**
1. **Backend executable missing** - Run PyInstaller packaging first
2. **Configuration file invalid** - Check `backend/config.toml` syntax
3. **Port 8000 in use** - Another service using the port
4. **Database files inaccessible** - Check MIS/LMIS path permissions
5. **Missing dependencies** - Backend executable may be incomplete

**Verify backend executable:**
```powershell
Test-Path ..\backend\dist\lan-dashboard-backend.exe
```

**Verify configuration:**
```powershell
Test-Path ..\backend\config.toml
```

### Service Crashes Repeatedly

**Check failure recovery actions:**
```powershell
Get-Service -Name "LANDashboard" | Select-Object *
```

**Reset failure counter:**
```powershell
sc.exe failure LANDashboard reset=86400 actions=restart/60000/restart/120000/restart/300000
```

**Increase restart delays** if the backend needs more startup time (edit `lan-dashboard-service.xml`).

### Firewall Blocking Connections

**Check firewall rule:**
```powershell
Get-NetFirewallRule -DisplayName "LAN Dashboard Backend" | Format-List
```

**Manually create rule:**
```powershell
New-NetFirewallRule -DisplayName "LAN Dashboard Backend" `
                    -Direction Inbound `
                    -Protocol TCP `
                    -LocalPort 8000 `
                    -Action Allow `
                    -Profile Domain,Private
```

**Test port accessibility:**
```powershell
Test-NetConnection -ComputerName localhost -Port 8000
```

### Logs Not Rotating

**Check log directory permissions:**
```powershell
Get-Acl ..\logs
```

**Manually rotate logs:**
```powershell
.\stop-service.ps1
Move-Item ..\logs\lan-dashboard-service.out.log ..\logs\lan-dashboard-service.out.log.old
.\start-service.ps1
```

### Service Account Permissions

If using a custom service account, ensure it has:

1. **Log on as a service** right
2. **Read/write** access to backend directory
3. **Read** access to MIS/LMIS databases
4. **Write** access to logs directory

**Grant "Log on as a service" right:**
```powershell
# Using secpol.msc GUI:
# Local Policies > User Rights Assignment > Log on as a service > Add User
```

---

## Security Considerations

### Service Account

**Local System (default):**
- ✅ Full access to system resources
- ⚠️ Higher privilege than necessary
- ⚠️ Security risk if service is compromised

**Custom Account (recommended for production):**
- ✅ Principle of least privilege
- ✅ Limited permissions
- ✅ Better audit trail
- ⚠️ Requires explicit permission configuration

### Firewall Configuration

The installation script creates a firewall rule allowing inbound TCP connections on port 8000 for **Domain and Private** profiles only.

**Public profile is NOT allowed** by default for security.

To allow public access (not recommended):
```powershell
Set-NetFirewallRule -DisplayName "LAN Dashboard Backend" -Profile Any
```

### HTTPS Configuration

The backend uses HTTPS on port 8000. Ensure:
- Valid SSL certificate configured in `config.toml`
- Certificate private key protected
- Certificate not expired

---

## Monitoring

### Service Health Checks

**Check if service is running:**
```powershell
$service = Get-Service -Name "LANDashboard"
if ($service.Status -eq 'Running') {
    Write-Host "Service is healthy"
} else {
    Write-Host "Service is NOT running: $($service.Status)"
}
```

**Check API responsiveness:**
```powershell
Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing
```

### Log Monitoring

**Monitor logs in real-time:**
```powershell
Get-Content ..\logs\lan-dashboard-service.out.log -Wait -Tail 10
```

**Search for errors:**
```powershell
Select-String -Path ..\logs\lan-dashboard-service.err.log -Pattern "ERROR"
```

**Check log file sizes:**
```powershell
Get-ChildItem ..\logs\*.log | Select-Object Name, @{Name="SizeMB";Expression={$_.Length/1MB}}
```

### Automated Monitoring Script

Create `monitor-service.ps1`:

```powershell
$serviceName = "LANDashboard"
$service = Get-Service -Name $serviceName

if ($service.Status -ne 'Running') {
    # Send alert (email, event log, etc.)
    Write-EventLog -LogName Application -Source "LAN Dashboard" `
                   -EventId 1001 -EntryType Error `
                   -Message "LAN Dashboard service is not running"
    
    # Attempt restart
    Start-Service -Name $serviceName
}
```

---

## Advanced Configuration

### Modify Service Configuration

1. Stop the service
2. Edit `lan-dashboard-service.xml`
3. Restart the service (changes take effect immediately)

**No reinstallation needed** for configuration changes.

### Change Restart Delays

Edit the `<onfailure>` elements in `lan-dashboard-service.xml`:

```xml
<onfailure action="restart" delay="30 sec"/>  <!-- Change from 1 min -->
<onfailure action="restart" delay="1 min"/>   <!-- Change from 2 min -->
<onfailure action="restart" delay="2 min"/>   <!-- Change from 5 min -->
```

### Add Service Dependencies

If the backend requires network or other services, add dependencies:

```xml
<depend>Tcpip</depend>      <!-- TCP/IP Protocol Driver -->
<depend>Dnscache</depend>   <!-- DNS Client -->
<depend>LanmanServer</depend> <!-- Server service -->
```

### Change Log Retention

Edit log settings in `lan-dashboard-service.xml`:

```xml
<log mode="roll-by-size">
  <sizeThreshold>20480</sizeThreshold>  <!-- 20 MB -->
  <keepFiles>12</keepFiles>             <!-- Keep 12 files -->
</log>
```

---

## Testing Checklist

Before deploying to production:

- [ ] Service installs without errors
- [ ] Service starts successfully
- [ ] API responds on https://localhost:8000
- [ ] Service survives system reboot
- [ ] Firewall allows connections from other machines
- [ ] Logs are written correctly
- [ ] Log rotation works (create 10+ MB log file)
- [ ] Service restarts after crash simulation
- [ ] Service stops gracefully
- [ ] Service uninstalls cleanly

---

## References

- **WinSW GitHub:** https://github.com/winsw/winsw
- **WinSW Documentation:** https://github.com/winsw/winsw/blob/v3/docs/xml-config-file.md
- **Windows Services:** https://docs.microsoft.com/en-us/windows/win32/services/services

---

**Document Version:** 1.0  
**Last Updated:** December 11, 2026  
**Phase:** 10 Part 2A
