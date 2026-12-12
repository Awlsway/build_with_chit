# Configuration Reference

**Phase 10: Installation & Packaging**  
**Last Updated:** December 11, 2026

---

## Overview

The LAN Dashboard uses TOML-based configuration with environment variable overrides. This document provides a complete reference for all configuration options.

**Configuration Precedence:**
1. Environment variables (highest priority)
2. config.toml file
3. Built-in defaults (lowest priority)

---

## Configuration File Location

**Development:**
- `D:\LAN2\config.toml`

**Production (Installed):**
- `C:\Program Files\LANDashboard\config.toml`
- Or: `<installation_directory>\config.toml`

**Loading Behavior:**
- If config.toml is missing, application uses built-in defaults
- Invalid core settings (year, adapter) cause startup failure with error message
- Missing/invalid source paths leave application running with diagnostics available

---

## Configuration Sections

### [app] - Core Application Settings

#### reporting_year

**Type:** Integer  
**Required:** No  
**Default:** 2026  
**Valid Range:** 2020-2050  
**Environment Override:** `LAN_REPORTING_YEAR`

The reporting year used for clinical KPI calculations, logistics reports, and targets.

**Example:**
```toml
[app]
reporting_year = 2026
```

**Environment Override:**
```bash
# Windows Command Prompt
set LAN_REPORTING_YEAR=2027

# PowerShell
$env:LAN_REPORTING_YEAR = "2027"

# System-wide (requires admin)
setx LAN_REPORTING_YEAR "2027" /M
```

**Runtime Behavior:**
- Can be changed at runtime by administrators through the UI
- Changes affect all subsequent calculations
- Does not require service restart

---

#### adapter

**Type:** String  
**Required:** No  
**Default:** "ado-ace16"  
**Valid Values:** "ado-ace16", "pyodbc-diagnostic"  
**Environment Override:** `LAN_ADAPTER`

The database access adapter for reading MIS/LMIS databases.

**Options:**
- **"ado-ace16"** (Production) - Uses ADO with Microsoft Access Database Engine 16.0
  - Requires: Microsoft Access Database Engine installed
  - Performance: Optimized for production
  - Use when: Normal operation
  
- **"pyodbc-diagnostic"** (Troubleshooting) - Uses pyodbc for diagnostics
  - Requires: ODBC driver configured
  - Performance: Slower, diagnostic output
  - Use when: Troubleshooting database connectivity issues

**Example:**
```toml
[app]
adapter = "ado-ace16"
```

**Validation:**
- Invalid adapter values cause startup failure
- Error message lists valid options

---

### [source] - Database Source Configuration

#### mis_path

**Type:** String (file path)  
**Required:** No (application runs without it, shows diagnostics)  
**Default:** None  
**Environment Override:** `LAN_MIS_PATH`

Path to the MIS (Management Information System) Access database file.

**Formats:**
- Local path: `C:\Data\MIS\current.accdb`
- Network UNC: `\\fileserver\shared\MIS\current.accdb`
- Relative path: `./test-data/MIS/current.accdb` (development only)

**Requirements:**
- Must be Microsoft Access database (.accdb or .mdb)
- Must be accessible by service account
- Must have required tables (see SYSTEM_REQUIREMENTS.md)

**Example:**
```toml
[source]
mis_path = "C:\\ProgramData\\LANDashboard\\data\\MIS\\current.accdb"
```

**Environment Override:**
```bash
set LAN_MIS_PATH=\\fileserver\shared\MIS\current.accdb
```

---

#### mis_password

**Type:** String  
**Required:** Only if MIS database is password-protected  
**Default:** "" (empty string)  
**Environment Override:** `LAN_MIS_PASSWORD` (REQUIRED method)

Password for MIS database.

**SECURITY REQUIREMENT:**
- **MUST NOT** be set in config.toml
- **MUST** use environment variable `LAN_MIS_PASSWORD`
- Attempting to set in TOML causes startup failure

**Setting Environment Variable:**

```bash
# Windows Service (via service configuration)
# See INSTALLATION_GUIDE.md section "Service Account Setup"

# PowerShell (current session)
$env:LAN_MIS_PASSWORD = "YourPassword"

# System-wide (requires admin, persists across reboots)
setx LAN_MIS_PASSWORD "YourPassword" /M
```

**Security Notes:**
- Passwords are redacted in logs when `redact_secrets = true`
- Never commit passwords to version control
- Use strong passwords (12+ characters, mixed case, numbers, symbols)

---

#### lmis_path

**Type:** String (file path)  
**Required:** No  
**Default:** None  
**Environment Override:** `LAN_LMIS_PATH`

Path to the LMIS (Logistics Management Information System) Access database file.

Same format and requirements as `mis_path`.

**Example:**
```toml
[source]
lmis_path = "C:\\ProgramData\\LANDashboard\\data\\LMIS\\current.accdb"
```

---

#### lmis_password

**Type:** String  
**Required:** Only if LMIS database is password-protected  
**Default:** "" (empty string)  
**Environment Override:** `LAN_LMIS_PASSWORD` (REQUIRED method)

Password for LMIS database.

Same security requirements and setup as `mis_password`.

---

### [server] - Web Server Configuration

#### host

**Type:** String (IP address)  
**Required:** No  
**Default:** "127.0.0.1"  
**Valid Values:** IP address or "0.0.0.0"

The network interface to bind the web server to.

**Options:**
- **"127.0.0.1"** (Recommended for production) - Localhost only
  - Only accessible from the same machine
  - Requires reverse proxy (IIS, nginx) for external access
  - Most secure option
  
- **"0.0.0.0"** (Development/Testing) - All network interfaces
  - Accessible from other machines on the network
  - Use only in trusted networks
  - Configure firewall rules

**Example:**
```toml
[server]
host = "127.0.0.1"
port = 8000
```

---

#### port

**Type:** Integer  
**Required:** No  
**Default:** 8000  
**Valid Range:** 1-65535 (avoid 1-1024 without admin rights)

The TCP port for the web server.

**Considerations:**
- Default 8000 is standard for development servers
- Ensure port is not already in use
- Configure firewall to allow inbound connections
- If changing, update reverse proxy configuration

**Example:**
```toml
[server]
port = 8080  # Alternative port
```

---

#### session_timeout

**Type:** Integer (seconds)  
**Required:** No  
**Default:** 900 (15 minutes)  
**Recommended Range:** 600-1800 (10-30 minutes)

Time before inactive user sessions expire.

**Security Considerations:**
- Shorter timeout = more secure, but less convenient
- Longer timeout = more convenient, but higher risk if workstation left unattended
- Balance based on your security requirements

**Example:**
```toml
[server]
session_timeout = 1200  # 20 minutes
```

---

#### session_renewal_throttle

**Type:** Integer (seconds)  
**Required:** No  
**Default:** 300 (5 minutes)

Minimum time between session renewals (reduces database writes).

**Behavior:**
- Sessions auto-renew on user activity
- Throttle prevents renewal on every request
- Should be less than session_timeout

**Example:**
```toml
[server]
session_renewal_throttle = 300  # 5 minutes
```

---

### [storage] - Application Data Storage

#### state_root

**Type:** String (directory path)  
**Required:** No  
**Default:** `./.private` (relative to application root)  
**Environment Override:** `LAN_STORAGE_ROOT`

Root directory for all application data storage.

**Contains:**
- accounts.db (user accounts, roles, permissions)
- audit.db (audit log entries)
- supervision.db (supervision records)
- outreach.db (mobile device data)
- documents/ (uploaded documents)
- backups/ (encrypted backup archives)

**Requirements:**
- Service account must have read/write access
- Minimum 500 MB free space (more for backups)
- Should be on a drive with regular backups
- Performance: SSD recommended for database files

**Production Example:**
```toml
[storage]
state_root = "C:\\ProgramData\\LANDashboard\\.private"
```

**Directory Structure Created:**
```
C:\ProgramData\LANDashboard\.private\
├── accounts.db
├── audit.db
├── supervision.db
├── outreach.db
├── documents\
│   ├── metadata.db
│   └── <uploaded files>
└── backups\
    ├── catalog.db
    └── *.lanbackup
```

---

#### accounts_db

**Type:** String (file path)  
**Required:** No  
**Default:** `<state_root>/accounts.db`  
**Environment Override:** `LAN_ACCOUNTS_DB`

Path to user accounts database.

**When to Override:**
- Need accounts database on different drive
- Separate backup schedule for user accounts
- Storage isolation requirements

**Example:**
```toml
[storage]
state_root = "C:\\ProgramData\\LANDashboard\\.private"
accounts_db = "D:\\SecureStorage\\lan-accounts.db"
```

---

#### audit_db

**Type:** String (file path)  
**Required:** No  
**Default:** `<state_root>/audit.db`

Path to audit log database.

**When to Override:**
- Compliance requires audit logs on separate storage
- High-volume audit logs need dedicated disk

---

### [logging] - Diagnostic Logging

#### level

**Type:** String  
**Required:** No  
**Default:** "INFO"  
**Valid Values:** "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"

Logging verbosity level.

**Levels:**
- **DEBUG** - Very detailed, includes SQL queries, intermediate calculations
  - Use when: Troubleshooting issues
  - Warning: Large log files, may contain sensitive data
  
- **INFO** - Standard operational logs
  - Use when: Normal production operation
  - Includes: Startup, shutdown, user actions, errors
  
- **WARNING** - Only warnings and errors
  - Use when: Quiet production, only interested in problems
  
- **ERROR** - Only errors
  - Use when: Minimal logging
  
- **CRITICAL** - Only critical failures
  - Use when: Production with external log aggregation

**Example:**
```toml
[logging]
level = "INFO"
```

---

#### log_dir

**Type:** String (directory path)  
**Required:** No  
**Default:** `./logs` (relative to application root)

Directory for log files.

**Files Created:**
- `lan-dashboard.log` - Main application log
- `lan-dashboard.log.1` - Rotated log (previous)
- `lan-dashboard.log.2` - Older rotated log

**Rotation:**
- Automatic rotation at 10 MB per file
- Keeps 8 historical files
- Total maximum: ~80 MB

**Requirements:**
- Service account must have write access
- Monitor disk space
- Include in backup schedule

**Example:**
```toml
[logging]
log_dir = "C:\\ProgramData\\LANDashboard\\logs"
```

---

#### redact_secrets

**Type:** Boolean  
**Required:** No  
**Default:** true  
**Recommended:** true (production)

Redact passwords, tokens, and sensitive data from logs.

**When true:**
- Passwords shown as `***`
- Database connection strings show paths but not passwords
- Session tokens redacted
- Audit log entries preserve data integrity

**When false:**
- Full data logged (troubleshooting only)
- Risk of password exposure in logs
- Not recommended for production

**Example:**
```toml
[logging]
redact_secrets = true
```

---

## Environment Variables Summary

Complete list of environment variables for overriding configuration:

| Variable | Section | Setting | Example |
|----------|---------|---------|---------|
| `LAN_REPORTING_YEAR` | app | reporting_year | `2027` |
| `LAN_ADAPTER` | app | adapter | `ado-ace16` |
| `LAN_MIS_PATH` | source | mis_path | `C:\Data\MIS\current.accdb` |
| `LAN_MIS_PASSWORD` | source | mis_password | `SecurePassword123` |
| `LAN_LMIS_PATH` | source | lmis_path | `C:\Data\LMIS\current.accdb` |
| `LAN_LMIS_PASSWORD` | source | lmis_password | `SecurePassword456` |
| `LAN_STORAGE_ROOT` | storage | state_root | `C:\ProgramData\LANDashboard\.private` |
| `LAN_ACCOUNTS_DB` | storage | accounts_db | `D:\Secure\accounts.db` |

**Setting Environment Variables (Windows):**

```powershell
# Current session only
$env:LAN_REPORTING_YEAR = "2027"

# User-level (persists for current user)
[System.Environment]::SetEnvironmentVariable("LAN_REPORTING_YEAR", "2027", "User")

# System-level (persists for all users, requires admin)
[System.Environment]::SetEnvironmentVariable("LAN_REPORTING_YEAR", "2027", "Machine")

# Or use setx command
setx LAN_REPORTING_YEAR "2027" /M
```

---

## Configuration Validation

**On Startup:**
- Core settings validated (year range, adapter value)
- Storage paths checked (created if missing)
- Database connectivity tested (source paths only if configured)
- Configuration errors logged with specific guidance

**Validation Errors:**
- Invalid `reporting_year`: Application fails to start
- Invalid `adapter`: Application fails to start
- Invalid `mis_path`/`lmis_path`: Application starts, diagnostics available
- Passwords in TOML: Application fails to start (security requirement)

**Validation Success:**
- Logs configuration summary (paths, not passwords)
- Confirms database connectivity
- Ready to serve requests

---

## Common Configuration Scenarios

### Scenario 1: Development Environment

```toml
[app]
reporting_year = 2026
adapter = "ado-ace16"

[source]
mis_path = "D:/LAN2/test-data/MIS/current.accdb"
lmis_path = "D:/LAN2/test-data/LMIS/current.accdb"
# Passwords via environment variables

[server]
host = "127.0.0.1"
port = 8000

[storage]
state_root = "D:/LAN2/.private"

[logging]
level = "DEBUG"
log_dir = "D:/LAN2/logs"
redact_secrets = false  # Development only
```

### Scenario 2: Production - Single Server

```toml
[app]
reporting_year = 2026
adapter = "ado-ace16"

[source]
mis_path = "C:\\ProgramData\\LANDashboard\\data\\MIS\\current.accdb"
lmis_path = "C:\\ProgramData\\LANDashboard\\data\\LMIS\\current.accdb"
# Passwords via environment variables (required)

[server]
host = "127.0.0.1"
port = 8000
session_timeout = 900

[storage]
state_root = "C:\\ProgramData\\LANDashboard\\.private"

[logging]
level = "INFO"
log_dir = "C:\\ProgramData\\LANDashboard\\logs"
redact_secrets = true
```

### Scenario 3: Production - Network Databases

```toml
[app]
reporting_year = 2026
adapter = "ado-ace16"

[source]
mis_path = "\\\\fileserver\\HealthData\\MIS\\current.accdb"
lmis_path = "\\\\fileserver\\HealthData\\LMIS\\current.accdb"
# Passwords via environment variables

[server]
host = "127.0.0.1"
port = 8000

[storage]
state_root = "C:\\ProgramData\\LANDashboard\\.private"

[logging]
level = "INFO"
log_dir = "C:\\ProgramData\\LANDashboard\\logs"
redact_secrets = true
```

---

## Troubleshooting Configuration Issues

### Issue: Application won't start

**Check:**
1. Config file syntax (valid TOML)
2. reporting_year in valid range (2020-2050)
3. adapter is valid value
4. Passwords NOT in config.toml

**Solution:**
- Fix syntax errors
- Correct invalid values
- Move passwords to environment variables

### Issue: Can't access databases

**Check:**
1. mis_path and lmis_path correct
2. Files exist and are accessible
3. Service account has read permissions
4. Network paths accessible from service context
5. Passwords set in environment variables

**Solution:**
- Verify paths
- Test file access as service account
- Check network connectivity
- Confirm passwords correct

### Issue: Changes not taking effect

**Restart required for:**
- All config.toml changes
- Environment variable changes

**No restart required for:**
- reporting_year changes via UI

**Solution:**
- Restart Windows service: `net stop LANDashboard && net start LANDashboard`

---

## See Also

- [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md) - Complete installation instructions
- [SYSTEM_REQUIREMENTS.md](SYSTEM_REQUIREMENTS.md) - Hardware and software prerequisites
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues and solutions
- [ADMINISTRATOR_MANUAL.md](ADMINISTRATOR_MANUAL.md) - Daily operations guide
