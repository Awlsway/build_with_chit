# LAN Dashboard Service - Quick Reference

## Installation (One-Time Setup)

```powershell
# 1. Download WinSW
# From: https://github.com/winsw/winsw/releases
# Save as: service/lan-dashboard-service.exe

# 2. Install service (as Administrator)
cd D:\LAN2\service
.\install-service.ps1
```

## Daily Operations

### Start Service
```powershell
.\start-service.ps1
```

### Stop Service
```powershell
.\stop-service.ps1
```

### Check Status
```powershell
Get-Service -Name "LANDashboard"
```

### View Logs
```powershell
# Last 50 lines
Get-Content ..\logs\lan-dashboard-service.out.log -Tail 50

# Real-time monitoring
Get-Content ..\logs\lan-dashboard-service.out.log -Wait -Tail 10
```

## Troubleshooting

### Service won't start
1. Check backend exists: `Test-Path ..\backend\dist\lan-dashboard-backend.exe`
2. Check config exists: `Test-Path ..\backend\config.toml`
3. View error log: `Get-Content ..\logs\lan-dashboard-service.err.log -Tail 20`

### Can't access API
1. Check service is running: `Get-Service -Name "LANDashboard"`
2. Check firewall: `Get-NetFirewallRule -DisplayName "LAN Dashboard Backend"`
3. Test connection: `Test-NetConnection -ComputerName localhost -Port 8000`

## Uninstallation

```powershell
.\uninstall-service.ps1
```

## Service Details

- **Name:** LANDashboard
- **Port:** 8000 (HTTPS)
- **Auto-start:** Yes
- **Restart on failure:** Yes (after 1, 2, 5 minutes)
- **Logs:** ../logs/ (auto-rotates at 10 MB)

## Files

| File | Purpose |
|------|---------|
| `lan-dashboard-service.exe` | WinSW executable (download separately) |
| `lan-dashboard-service.xml` | Service configuration |
| `install-service.ps1` | Install service |
| `uninstall-service.ps1` | Remove service |
| `start-service.ps1` | Start service |
| `stop-service.ps1` | Stop service |

## Documentation

- **Full Guide:** `../docs/phase_10/SERVICE_CONFIGURATION.md`
- **WinSW Docs:** https://github.com/winsw/winsw

---

**Need Help?** See SERVICE_CONFIGURATION.md for detailed troubleshooting.
