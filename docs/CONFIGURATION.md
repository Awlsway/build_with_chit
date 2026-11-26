# LAN Dashboard - Configuration Guide

## Overview

The LAN Dashboard uses a layered configuration system with clear precedence:

1. **Environment variables** (highest priority)
2. **config.toml file** 
3. **Safe defaults** (lowest priority)

## Starting the Application (Phase 2)

### Development
```powershell
# Using Phase 2 configuration system
python -m backend.start

# With custom port
python -m backend.start --port 8080

# With HTTPS
python -m backend.start --certfile cert.pem --keyfile key.pem
```

### Phase 1 Entry Point (Legacy)
Phase 1 entry point still available at `backend/app/entry.py` but uses hardcoded settings.
Use `backend/start.py` for Phase 2 configuration system.

## Configuration File

Create a `config.toml` file in the project root (optional):

```toml
[app]
reporting_year = 2026
adapter = "ado-ace16"

[storage]
root = ".private"
```

See `config.toml.example` for a complete template.

## Environment Variables

### Core Application Settings

- `LAN_REPORTING_YEAR` - Reporting year (integer 2020-2050, default: 2026)
- `LAN_ADAPTER` - Access adapter ("ado-ace16" or "pyodbc-diagnostic", default: "ado-ace16")

### Storage Paths

- `LAN_STORAGE_ROOT` - Root directory for writable stores (default: `.private/`)
- `LAN_ACCOUNTS_DB` - Custom accounts database path (default: `{storage_root}/accounts.db`)

### Source Paths (Sensitive - Use Environment Only)

**Never put passwords in config.toml**. Use environment variables:

- `LAN_MIS_PATH` - Path to MIS database
- `LAN_MIS_PASSWORD` - MIS database password (if required)
- `LAN_LMIS_PATH` - Path to LMIS database  
- `LAN_LMIS_PASSWORD` - LMIS database password (if required)

## Examples

### Development Setup

```bash
# Windows PowerShell
$env:LAN_REPORTING_YEAR = "2026"
$env:LAN_MIS_PATH = "D:/test_data/mis.accdb"
$env:LAN_LMIS_PATH = "D:/test_data/lmis.accdb"

# Linux/Mac
export LAN_REPORTING_YEAR=2026
export LAN_MIS_PATH=/home/user/test_data/mis.accdb
export LAN_LMIS_PATH=/home/user/test_data/lmis.accdb
```

### Production Setup

Create `config.toml`:
```toml
[app]
reporting_year = 2027
adapter = "ado-ace16"

[storage]
root = "C:/ProgramData/LANDashboard/data"
```

Set environment variables for sensitive paths:
```powershell
$env:LAN_MIS_PATH = "C:/Data/MIS_2027.accdb"
$env:LAN_MIS_PASSWORD = "SecurePassword123"
$env:LAN_LMIS_PATH = "C:/Data/LMIS_2027.accdb"
```

## Configuration Errors

### Invalid Core Settings

Invalid `reporting_year` or `adapter` cause **controlled startup refusal** with clear error messages.

Example:
```
ValueError: reporting_year must be integer 2020-2050, got 2019
```

### Missing/Invalid Source Paths

Missing or invalid source paths leave **application and login available**. The `/api/data` endpoint returns:

```json
{
  "code": "source_not_configured",
  "message": "MIS/LMIS source paths not configured"
}
```

This allows administrators to log in and configure sources through the UI (Phase 4).

## State Persistence

- **Accounts** - Persist across restart (SQLite database)
- **Sessions** - Memory only, cleared on restart
- **Source data** - Memory only, reloaded from configured paths
- **Configuration** - Loaded at startup (no dynamic reload)

## Schema Versioning

Accounts database uses schema versioning. If a newer schema version is detected, the application refuses to start with:

```
RuntimeError: Accounts database schema v2 is newer than supported v1.
Cannot downgrade. Use newer application version or restore from backup.
```

This prevents silent data corruption from version mismatches.
