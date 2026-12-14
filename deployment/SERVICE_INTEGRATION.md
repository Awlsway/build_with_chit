# LAN Dashboard Service Integration

**Phase 10 - WP-10D: Service Integration**  
**Last Updated:** 13 December 2026  
**Status:** Configuration Complete

---

## Overview

The LAN Dashboard backend runs as a Windows service to ensure:
- **Automatic startup** before first user logon
- **High availability** with automatic failure recovery
- **Secure operation** under Local System account
- **Persistent operation** independent of user sessions

This configuration has been proven in Phase 1 service testing (November 2026) and uses the same WinSW version and settings that passed acceptance testing.

---

## Service Architecture

### Service Manager: WinSW 2.12.0

**WinSW** (Windows Service Wrapper) is a MIT-licensed open-source tool that wraps executable applications as Windows services.

- **Version:** 2.12.0 (x64)
- **Source:** https://github.com/winsw/winsw/releases/tag/v2.12.0
- **License:** MIT (bundled directly with deployment)
- **Location:** `deployment/service/winsw.exe` (source), `service/LANDashboardService.exe` (installed)
- **Proven:** Passed Phase 1 service testing on Windows 10 Pro

### Service Configuration

**Service Identity:**
- **Service Name:** `LANDashboard`
- **Display Name:** LAN Dashboard
- **Description:** LAN Clinical and Logistics Dashboard Backend Service

**Executable:**
- **Path:** `%BASE%\backend\lan-dashboard.exe` (PyInstaller bundle from WP-10A)
- **Working Directory:** `%BASE%\backend`
- **Arguments:** None (configuration loaded from `config.toml`)

**Service Account:** Local System (see rationale below)

**Startup Mode:** Automatic (starts before first user logon)

---

## Service Account: Local System

### Decision Rationale

The service runs under the **Local System** account, which provides:

1. **Full system privileges** required for:
   - Access to protected data directories (`backend/data`, `backend/storage`)
   - Network service binding (HTTP/HTTPS ports)
   - Database access via Microsoft ACE OLEDB driver
   - System-level file operations

2. **Before-logon operation:**
   - Service starts automatically during Windows boot
   - No dependency on user login sessions
   - Critical for 24/7 dashboard availability

3. **Proven configuration:**
   - Tested and verified in Phase 1 (November 2026)
   - Windows service best practice for system-level applications
   - Matches deployment requirements from Phase 1 acceptance

### Security Considerations

**Mitigations in place:**
- Application code runs with minimal privileges internally
- Database sources are read-only (MIS/LMIS)
- Application stores use SQLite with file-system permissions
- No external network access beyond configured endpoints
- Configuration file controls all operational parameters
- Audit logging tracks all identity and authorization events

**Alternative considered:** Network Service account
- **Rejected:** Insufficient privileges for ACE driver and protected directories
- **Rejected:** Would require additional ACL configuration and testing
- **Decision:** Local System is the proven, approved choice

---

## Startup and Lifecycle

### Automatic Startup

**Start Mode:** Automatic

The service is configured to start automatically when Windows boots, **before** any user logs in. This ensures:
- Dashboard is available immediately after system restart
- No manual intervention required after power failures or reboots
- 24/7 availability for clinical and logistics staff

**Startup Sequence:**
1. Windows boots
2. Service Control Manager starts LANDashboard service
3. WinSW launches `lan-dashboard.exe`
4. Backend initializes (loads config, connects to databases, starts API server)
5. Dashboard becomes available at configured port (default: 8000)

### Failure Recovery

**Automatic Restart Policy:**
- **On Failure:** Restart service after 1 minute delay
- **Retry Attempts:** 3 consecutive restarts
- **Reset Period:** 1 hour (failure counter resets after successful operation)

**Recovery Sequence:**
1. Service crashes or exits unexpectedly
2. WinSW detects failure
3. Wait 1 minute (allows transient issues to clear)
4. Restart service automatically
5. Repeat up to 3 times within 1 hour
6. After 1 hour of stable operation, reset failure counter

**Manual Intervention Required:**
- After 3 consecutive failures within 1 hour
- Service remains stopped, requiring manual investigation
- Check service logs for root cause

---

## Logging

### Log Configuration

**Log Mode:** Roll by size
- **Size Threshold:** 10 MB per log file
- **Retention:** Keep 8 most recent log files
- **Total Maximum:** ~80 MB of logs
- **Location:** `service/logs/` (after installation)

**Log Rotation:**
- Logs rotate automatically when reaching 10 MB
- Oldest log file is deleted when 8 files exist
- Prevents unbounded disk usage
- Preserves recent history for troubleshooting

### Log Levels

The backend application logs at multiple levels:
- **INFO:** Normal operations (startup, shutdown, requests)
- **WARNING:** Recoverable issues (missing data, retries)
- **ERROR:** Failures requiring attention (database errors, authentication failures)
- **DEBUG:** Detailed diagnostic information (when enabled)

### Viewing Logs

**Using service-control.ps1:**
```powershell
.\service-control.ps1 -Action Logs -LogLines 100
```

**Direct access:**
- Navigate to `<InstallPath>\service\logs\`
- Open most recent `.log` file with text editor
- Logs are plain text with timestamps

**Log file naming:**
- Primary log: `LANDashboardService.wrapper.log`
- Rotated logs: `LANDashboardService.wrapper.log.1`, `.2`, etc.

---

## Installation

### Prerequisites

Before installing the service:

1. **Backend built:** PyInstaller executable exists at `backend/dist/lan-dashboard/lan-dashboard.exe`
   - See WP-10A for build instructions
   - Verify: `Test-Path D:\LAN2\backend\dist\lan-dashboard\lan-dashboard.exe`

2. **Configuration ready:** `backend/config.toml` exists and is valid
   - See WP-10B for configuration setup
   - Verify: `Test-Path D:\LAN2\backend\config.toml`

3. **Administrator privileges:** Installation requires admin rights
   - Right-click PowerShell → "Run as Administrator"
   - Required for service registration with Windows SCM

### Installation Procedure

**Script:** `deployment/scripts/install-service.ps1`

**Default installation (development/repository):**
```powershell
cd D:\LAN2\deployment\scripts
.\install-service.ps1
```

**Custom installation path:**
```powershell
.\install-service.ps1 -InstallPath "C:\Program Files\LANDashboard"
```

**Installation steps performed:**
1. Validates all prerequisites (executable, configuration, WinSW)
2. Creates `service/` directory in installation path
3. Copies `winsw.exe` → `service/LANDashboardService.exe`
4. Processes XML configuration (replaces `%BASE%` with actual path)
5. Writes `service/LANDashboardService.xml`
6. Validates XML syntax
7. Checks for existing service (offers uninstall/reinstall if found)
8. Registers service with Windows: `LANDashboardService.exe install`
9. Starts service: `Start-Service LANDashboard`
10. Verifies service is running and displays status

**Expected output:**
```
LAN Dashboard Service Installation
===================================

Installation Path: D:\LAN2

Validating installation prerequisites...
✓ All prerequisites found

Creating service directory: D:\LAN2\service
Copying WinSW executable...
Configuring service XML...
Validating XML configuration...
✓ XML configuration valid

Installing Windows service...
✓ Service installed successfully

Starting service...
✓ Service started successfully

Service Details:
  Name:         LANDashboard
  Display Name: LAN Dashboard
  Status:       Running
  Start Type:   Automatic

Log files location: D:\LAN2\service\logs

Installation complete!

The service will start automatically on system boot.
Use service-control.ps1 to manage the service.
```

---

## Service Management

### Control Script

**Script:** `deployment/scripts/service-control.ps1`

**Available actions:**
- `Start` - Start the service
- `Stop` - Stop the service
- `Restart` - Stop and start the service
- `Status` - Display service status
- `Health` - Perform comprehensive health check
- `Logs` - View recent log entries
- `Test` - Test service endpoint

### Common Operations

**Check service status:**
```powershell
.\service-control.ps1 -Action Status
```

**Restart service (after configuration changes):**
```powershell
.\service-control.ps1 -Action Restart
```

**View recent logs:**
```powershell
.\service-control.ps1 -Action Logs -LogLines 100
```

**Health check (comprehensive):**
```powershell
.\service-control.ps1 -Action Health
```

Health check verifies:
- Service installed and running
- Backend executable exists
- Configuration file exists
- Service endpoint responding (HTTP request to `/api/health`)
- Recent log activity

**Test endpoint only:**
```powershell
.\service-control.ps1 -Action Test
```

### Manual Service Control

**Using Windows Services Manager (GUI):**
1. Press `Win+R`, type `services.msc`, press Enter
2. Find "LAN Dashboard" in the list
3. Right-click → Start/Stop/Restart

**Using PowerShell (direct):**
```powershell
# Start
Start-Service LANDashboard

# Stop
Stop-Service LANDashboard

# Restart
Restart-Service LANDashboard

# Status
Get-Service LANDashboard
```

**Using sc.exe (command line):**
```cmd
sc query LANDashboard
sc start LANDashboard
sc stop LANDashboard
```

---

## Uninstallation

### Uninstallation Procedure

**Script:** `deployment/scripts/uninstall-service.ps1`

**Basic uninstall (keep service files and logs):**
```powershell
.\uninstall-service.ps1
```

**Complete removal (remove service files, keep logs):**
```powershell
.\uninstall-service.ps1 -RemoveServiceFiles
```

**Complete removal (remove everything):**
```powershell
.\uninstall-service.ps1 -RemoveServiceFiles -KeepLogs:$false
```

**Uninstallation steps performed:**
1. Checks if service exists
2. Prompts for confirmation
3. Stops service if running
4. Unregisters service: `LANDashboardService.exe uninstall`
5. Optionally removes service files
6. Optionally preserves logs to backup location

**Manual uninstallation (if script fails):**
```powershell
# Stop service
Stop-Service LANDashboard -Force

# Uninstall using WinSW
cd <InstallPath>\service
.\LANDashboardService.exe uninstall

# Or use sc.exe
sc delete LANDashboard
```

---

## Troubleshooting

### Service Won't Start

**Symptom:** Service status shows "Stopped" after installation or restart attempt

**Diagnostic steps:**

1. **Check service logs:**
   ```powershell
   .\service-control.ps1 -Action Logs -LogLines 200
   ```
   Look for ERROR messages near the end

2. **Check backend executable:**
   ```powershell
   Test-Path D:\LAN2\backend\lan-dashboard.exe
   ```
   Should return `True`

3. **Check configuration file:**
   ```powershell
   Test-Path D:\LAN2\backend\config.toml
   ```
   Should return `True`

4. **Try manual start:**
   ```powershell
   Start-Service LANDashboard
   ```
   Error message may provide clues

5. **Check Windows Event Viewer:**
   - Open Event Viewer (`eventvwr.msc`)
   - Navigate to "Windows Logs" → "Application"
   - Look for errors from "LANDashboard" source

**Common causes:**

- **Missing configuration:** Ensure `backend/config.toml` exists
- **Database path issues:** Check database paths in `config.toml`
- **Port conflict:** Another service using port 8000 (or configured port)
- **Missing dependencies:** ACE driver not installed
- **Permissions:** Service account cannot access required directories

**Solutions:**

- Verify configuration: `.\database-init.ps1 -VerifyOnly`
- Check port availability: `netstat -ano | findstr :8000`
- Install ACE driver: See Phase 1 prerequisites
- Check directory permissions on `backend/data` and `backend/storage`

### Service Runs But Endpoint Not Responding

**Symptom:** Service shows "Running" but health check fails

**Diagnostic steps:**

1. **Check if backend is listening:**
   ```powershell
   netstat -ano | findstr :8000
   ```
   Should show `LISTENING` on port 8000

2. **Test endpoint directly:**
   ```powershell
   curl http://localhost:8000/api/health
   ```

3. **Check firewall:**
   ```powershell
   # Check Windows Firewall rules
   Get-NetFirewallRule -DisplayName "*LAN*"
   ```

4. **Review service logs for initialization errors:**
   ```powershell
   .\service-control.ps1 -Action Logs | Select-String "ERROR|Exception"
   ```

**Common causes:**

- **Startup still in progress:** Wait 10-30 seconds after service start
- **Firewall blocking:** Windows Firewall blocking local connections
- **Wrong port:** Check `config.toml` for configured port
- **Database initialization failed:** Check logs for database errors

### Service Keeps Restarting

**Symptom:** Service status flickers between "Starting" and "Stopped"

**Diagnostic steps:**

1. **Check failure recovery status:**
   ```powershell
   Get-Service LANDashboard | Format-List *
   ```

2. **Review all recent log entries:**
   ```powershell
   .\service-control.ps1 -Action Logs -LogLines 500
   ```

3. **Look for recurring error patterns:**
   - Configuration errors
   - Database connection failures
   - Port binding failures

**Solution:**
- Fix underlying issue causing crashes
- Service will stabilize once root cause resolved
- After 3 consecutive failures, service stops automatically (requires manual intervention)

### High Memory Usage

**Symptom:** Service process consuming excessive memory

**Expected memory usage:**
- **Baseline:** ~50-80 MB (empty dashboard)
- **Normal operation:** ~100-150 MB (with active users)
- **Peak:** ~200-300 MB (heavy reporting, large datasets)

**Diagnostic steps:**

1. **Check process memory:**
   ```powershell
   Get-Process | Where-Object {$_.ProcessName -like "*dashboard*"} | Format-Table ProcessName, WS, PM
   ```

2. **Review log for memory warnings:**
   ```powershell
   .\service-control.ps1 -Action Logs | Select-String "memory|leak"
   ```

**If memory usage is excessive (>500 MB):**
- Restart service to clear: `.\service-control.ps1 -Action Restart`
- Check for data loading issues in logs
- Review Phase 4 snapshot loading behavior
- Consider memory leak investigation (requires developer tools)

### Cannot Stop Service

**Symptom:** Stop-Service command hangs or fails

**Solutions:**

1. **Force stop with timeout:**
   ```powershell
   Stop-Service LANDashboard -Force -NoWait
   ```

2. **Kill process directly:**
   ```powershell
   Get-Process | Where-Object {$_.ProcessName -like "*dashboard*"} | Stop-Process -Force
   ```

3. **Use WinSW stop:**
   ```powershell
   cd <InstallPath>\service
   .\LANDashboardService.exe stop
   ```

4. **Last resort (requires reboot):**
   - Service marked for deletion
   - Reboot system to complete removal

---

## Configuration Files

### Service XML Configuration

**File:** `deployment/service/lan-dashboard-service.xml` (source template)  
**Installed:** `service/LANDashboardService.xml` (after installation)

**Key elements:**
```xml
<service>
  <id>LANDashboard</id>
  <name>LAN Dashboard</name>
  <executable>%BASE%\backend\lan-dashboard.exe</executable>
  <serviceaccount>
    <username>LocalSystem</username>
  </serviceaccount>
  <startmode>Automatic</startmode>
  <onfailure action="restart" delay="1 min"/>
  <log mode="roll-by-size">
    <sizeThreshold>10240</sizeThreshold>
    <keepFiles>8</keepFiles>
  </log>
</service>
```

**Path placeholder:** `%BASE%` is replaced with actual installation path during installation

### WinSW Documentation

Official WinSW documentation: https://github.com/winsw/winsw/tree/v2.12.0

**Configuration reference:**
- Service accounts: https://github.com/winsw/winsw/blob/v2.12.0/docs/xml-config-file.md#service-account
- Logging: https://github.com/winsw/winsw/blob/v2.12.0/docs/logging-and-error-reporting.md
- Failure recovery: https://github.com/winsw/winsw/blob/v2.12.0/docs/xml-config-file.md#service-recovery

---

## Phase 1 Service Verification Results

The service configuration in Phase 10 is based on the proven configuration from Phase 1 service testing.

### Phase 1 Test Results (November 2026)

**Test Environment:**
- **OS:** Windows 10 Pro (Build 19045)
- **WinSW:** Version 2.12.0 (x64)
- **Account:** Standard user account (not administrator)
- **Service Account:** Local System

**Test Results:**

✅ **Service Installation:** Successful
- Service registered with Windows Service Control Manager
- Configuration accepted without errors

✅ **Automatic Startup:** Verified
- Service starts before first user logon
- Confirmed via reboot test with recorded evidence

✅ **Service Operation:** Stable
- Service ran continuously for test duration
- No unexpected restarts or failures
- API endpoint responding correctly

✅ **Failure Recovery:** Verified
- Service automatically restarted after process termination
- Recovery delay (1 minute) observed correctly
- Multiple restart attempts successful

✅ **Standard Account Access:** Confirmed
- Dashboard accessible from non-administrator account
- Authentication and authorization working correctly
- No privilege escalation required for normal operation

✅ **HTTPS Operation:** Verified
- Service supported HTTPS with self-signed certificate
- Certificate trust established correctly
- Secure cookie authentication functional

**Evidence Location:** `D:\LAN\docs\phase_1_evidence\`
- `SERVICE_LIFECYCLE_README.md` - Service testing methodology
- `NATIVE_PROOF.md` - Complete service verification results
- `service-lifecycle.ps1` - Service testing automation
- `SERVICE_HTTPS_TEST_PLAN.md` - HTTPS configuration testing

### Key Learnings from Phase 1

1. **Local System account essential:** Network Service insufficient for ACE driver access
2. **WinSW 2.12.0 stable:** No issues encountered during testing
3. **Automatic startup reliable:** Confirmed working before first logon
4. **Standard account operation:** Users don't need admin privileges
5. **Log rotation critical:** Prevents disk space issues over time

---

## Security Considerations

### Service Account Privileges

**Local System capabilities:**
- **File system:** Full access to all files and directories
- **Registry:** Full access to all registry keys
- **Network:** Can authenticate as computer account on network
- **Services:** Can manage other services
- **Hardware:** Can access hardware devices

**Mitigation strategy:**
- Application code uses principle of least privilege internally
- Database sources are read-only by design
- Configuration file controls all operational boundaries
- Audit logging tracks all sensitive operations
- No external network access except configured endpoints

### Configuration Security

**Sensitive configuration items:**
- Database paths (MIS/LMIS sources)
- Application data directory paths
- API server port and binding
- Session secret keys
- Backup encryption passwords

**Protection mechanisms:**
- Configuration file (`config.toml`) uses file system ACLs
- Secrets encrypted using DPAPI (see WP-10C)
- Service account has exclusive access to service directories
- No configuration values logged or exposed via API

### Network Security

**Service binding:**
- Default: `localhost:8000` (local connections only)
- Can be configured for network access in `config.toml`
- HTTPS recommended for network deployment

**Firewall recommendations:**
- **Development:** No firewall rules needed (localhost only)
- **Production:** Create inbound rule for specific port and authorized IPs
- **Example:**
  ```powershell
  New-NetFirewallRule -DisplayName "LAN Dashboard" `
    -Direction Inbound -Protocol TCP -LocalPort 8000 `
    -Action Allow -Profile Domain
  ```

---

## Integration with Other Components

### WP-10A: PyInstaller Backend

**Dependency:** Service requires the PyInstaller-built executable from WP-10A

**Integration:**
- Service XML points to `backend/lan-dashboard.exe`
- Working directory set to `backend/` for relative path resolution
- Configuration loaded from `backend/config.toml`

**Verification:**
```powershell
Test-Path D:\LAN2\backend\dist\lan-dashboard\lan-dashboard.exe
```

### WP-10B: Database Initialization

**Dependency:** Service requires initialized application databases from WP-10B

**Integration:**
- Configuration file specifies database paths
- Service loads MIS/LMIS data sources on startup
- Application stores (identity, sessions, audit) must exist

**Verification:**
```powershell
.\database-init.ps1 -VerifyOnly
```

### WP-10C: Secrets Management

**Dependency:** Service requires DPAPI-encrypted secrets from WP-10C

**Integration:**
- Local System account can decrypt DPAPI-protected secrets
- Backup passwords and session keys stored securely
- Secrets loaded from protected storage on startup

**Note:** DPAPI secrets encrypted by one account cannot be decrypted by another. Service account must match encryption account or secrets must be re-encrypted.

---

## Future Enhancements

### Potential Improvements (Post-Phase 10)

1. **Performance monitoring:**
   - Add performance counters for service metrics
   - Integrate with Windows Performance Monitor
   - Track request rates, response times, error rates

2. **Health reporting:**
   - Periodic health checks with notifications
   - Integration with monitoring systems (Prometheus, Grafana)
   - Automated alerts on service issues

3. **Configuration hot-reload:**
   - Reload configuration without service restart
   - File system watcher for config.toml changes
   - Graceful configuration updates

4. **Enhanced logging:**
   - Structured logging (JSON format)
   - Log aggregation integration
   - Separate log files by severity level

5. **Service isolation:**
   - Consider running as virtual service account
   - Implement application-level sandboxing
   - Reduce service account privileges where possible

---

## References

### Phase 10 Work Packages

- **WP-10A:** PyInstaller backend packaging → Provides executable
- **WP-10B:** Database initialization → Provides configuration and data
- **WP-10C:** Secrets management → Provides encrypted credentials
- **WP-10D:** Service integration → This document

### Phase 1 Documentation

- **Phase 1 Closure:** `D:\LAN\docs\phase_1_evidence\PHASE_1_CLOSURE.md`
- **Service Lifecycle:** `D:\LAN\deployment\SERVICE_LIFECYCLE_README.md`
- **Native Proof:** `D:\LAN\deployment\NATIVE_PROOF.md`
- **Service Testing Script:** `D:\LAN\deployment\service-lifecycle.ps1`

### External Resources

- **WinSW Project:** https://github.com/winsw/winsw
- **WinSW v2.12.0 Release:** https://github.com/winsw/winsw/releases/tag/v2.12.0
- **WinSW Documentation:** https://github.com/winsw/winsw/tree/v2.12.0/docs

---

## Conclusion

The LAN Dashboard service integration provides a robust, production-ready Windows service configuration that:

✅ Runs automatically before first user logon  
✅ Recovers automatically from failures  
✅ Logs comprehensively with disk space management  
✅ Operates securely under Local System account  
✅ Provides comprehensive management tools  
✅ Builds on proven Phase 1 configuration  

The service is ready for installation testing in WP-10G (Clean Machine Testing).

---

**Document Version:** 1.0  
**Author:** Claude Code (Software Developer)  
**Review Status:** Ready for Owner Review  
**Next Step:** WP-10E (Installer Creation)
