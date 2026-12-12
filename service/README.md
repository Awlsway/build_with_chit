# LAN Dashboard Service - README

## Quick Start Guide

This directory contains the Windows Service configuration for the LAN Dashboard backend.

### Prerequisites

1. Download WinSW from: https://github.com/winsw/winsw/releases
2. Save as: `lan-dashboard-service.exe` (in this directory)
3. Ensure backend is packaged: `backend/dist/lan-dashboard-backend.exe`

### Installation

```powershell
# Run as Administrator
.\install-service.ps1
```

### Service Management

```powershell
# Start service
.\start-service.ps1

# Stop service
.\stop-service.ps1

# Uninstall service
.\uninstall-service.ps1
```

### Files

- `lan-dashboard-service.xml` - Service configuration
- `install-service.ps1` - Installation script
- `uninstall-service.ps1` - Uninstallation script
- `start-service.ps1` - Start service script
- `stop-service.ps1` - Stop service script

### Documentation

See `../docs/phase_10/SERVICE_CONFIGURATION.md` for complete documentation.

### Service Details

- **Service Name:** LANDashboard
- **Display Name:** LAN Dashboard
- **Port:** 8000 (HTTPS)
- **Startup:** Automatic
- **Logs:** ../logs/

### Troubleshooting

View logs:
```powershell
Get-Content ..\logs\lan-dashboard-service.out.log -Tail 50
```

Check service status:
```powershell
Get-Service -Name "LANDashboard"
```

### Support

For detailed instructions and troubleshooting, see:
- `../docs/phase_10/SERVICE_CONFIGURATION.md`
