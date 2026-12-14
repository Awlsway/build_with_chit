# LAN Dashboard - Configuration Reference

**Version:** 2.0  
**Last Updated:** December 2026  
**Audience:** System Administrators, IT Staff

---

## Table of Contents

1. [Introduction](#introduction)
2. [Configuration File Location](#configuration-file-location)
3. [Configuration Structure](#configuration-structure)
4. [Server Configuration](#server-configuration)
5. [Security Settings](#security-settings)
6. [Database Configuration](#database-configuration)
7. [Storage Settings](#storage-settings)
8. [Backup Configuration](#backup-configuration)
9. [Reporting Settings](#reporting-settings)
10. [Outreach Configuration](#outreach-configuration)
11. [Environment Variables](#environment-variables)
12. [Configuration Examples](#configuration-examples)
13. [Validation and Testing](#validation-and-testing)
14. [Security Best Practices](#security-best-practices)

---

## Introduction

The LAN Dashboard uses a TOML configuration file (`config.toml`) to control all aspects of its operation. This document provides a complete reference for all configuration options.

**Configuration Philosophy:**
- Sensible defaults for most settings
- Required settings must be explicitly configured during installation
- Optional settings can be left at defaults
- Environment variables can override file settings for sensitive data

**Related Documentation:**
- [Installation Guide](INSTALLATION_GUIDE.md) - Initial configuration during installation
- [Administrator Manual](ADMINISTRATOR_MANUAL.md) - Making configuration changes
- [System Requirements](SYSTEM_REQUIREMENTS.md) - System constraints affecting configuration

---

## Configuration File Location

**Primary configuration file:**
```
C:\Program Files\LAN Dashboard\backend\config.toml
```

**Template (reference only):**
```
C:\Program Files\LAN Dashboard\config.production.toml
```

⚠️ **Important:** Always edit `backend\config.toml`, not the template. The service reads the configuration from `backend\config.toml` only.

---

## Configuration Structure

The configuration file is organized into logical sections:

```toml
[server]      # HTTP server and API settings
[security]    # Authentication and encryption
[database]    # MIS/LMIS source connections
[storage]     # File storage paths and limits
[backup]      # Backup and archive settings
[reporting]   # Report generation options
[outreach]    # Phone integration (optional)
```

### File Format: TOML

TOML (Tom's Obvious, Minimal Language) is a simple configuration format.

**Basic syntax:**
```toml
# Comments start with hash
key = "string value"
number = 42
boolean = true
array = ["item1", "item2"]

[section]
nested_key = "value"
```

**Important TOML rules:**
- Strings must be in quotes: `"value"` not `value`
- Paths use forward slashes: `"D:/Data/file.mdb"` not `"D:\Data\file.mdb"`
- Booleans are lowercase: `true` and `false`, not `True` or `FALSE`
- Numbers have no quotes: `8000` not `"8000"`

---

## Server Configuration

Controls the HTTP server behavior and network settings.

### Section: `[server]`

```toml
[server]
host = "0.0.0.0"
port = 8000
debug = false
log_level = "INFO"
workers = 4
```

### Configuration Keys

#### `host`

**Type:** String  
**Default:** `"0.0.0.0"`  
**Description:** IP address the server binds to

**Valid values:**
- `"0.0.0.0"` - Listen on all network interfaces (recommended)
- `"127.0.0.1"` - Listen only on localhost (local access only)
- `"192.168.1.100"` - Listen on specific IP address

**Example:**
```toml
# Allow access from any network interface
host = "0.0.0.0"
```

**When to change:**
- Use `"127.0.0.1"` if you only want local access (testing/development)
- Use specific IP if server has multiple network interfaces

---

#### `port`

**Type:** Integer  
**Default:** `8000`  
**Range:** `1-65535` (practical range: `1024-65535`)  
**Description:** TCP port for HTTPS connections

**Example:**
```toml
# Standard configuration
port = 8000

# Alternative port if 8000 is in use
port = 8080
```

**When to change:**
- Port 8000 conflicts with another application
- Organizational policy requires different port
- Multiple dashboard instances on same machine

⚠️ **Important:** If you change the port, you must also:
1. Update firewall rules
2. Update shortcuts and bookmarks
3. Inform all users of the new URL

---

#### `debug`

**Type:** Boolean  
**Default:** `false`  
**Description:** Enable debug mode (verbose logging, detailed errors)

**Valid values:**
- `false` - Production mode (recommended)
- `true` - Debug mode (development/troubleshooting only)

**Example:**
```toml
# Production (recommended)
debug = false

# Development/troubleshooting
debug = true
```

**Debug mode effects:**
- Detailed error messages shown to users (security risk)
- More verbose logging (larger log files)
- Performance impact (slower)
- Stack traces displayed

⚠️ **Security Warning:** Never use `debug = true` in production. It exposes sensitive information.

---

#### `log_level`

**Type:** String  
**Default:** `"INFO"`  
**Description:** Minimum severity level for log messages

**Valid values:**
- `"DEBUG"` - Everything (very verbose)
- `"INFO"` - Informational messages (recommended)
- `"WARNING"` - Warnings and errors only
- `"ERROR"` - Errors only
- `"CRITICAL"` - Critical errors only

**Example:**
```toml
# Standard operation
log_level = "INFO"

# Troubleshooting
log_level = "DEBUG"

# Quiet (errors only)
log_level = "ERROR"
```

**Log levels explained:**
- **DEBUG:** Every operation, every request, every calculation
- **INFO:** Service starts, data loading, user logins, report generation
- **WARNING:** Deprecations, recoverable errors, performance issues
- **ERROR:** Failed operations, database errors, missing files
- **CRITICAL:** Service failures, fatal errors requiring restart

---

#### `workers`

**Type:** Integer  
**Default:** `4`  
**Range:** `1-16`  
**Description:** Number of worker threads for handling requests

**Example:**
```toml
# Standard (4 cores or fewer)
workers = 4

# High-traffic (8+ cores)
workers = 8

# Low-resource (2 cores or fewer)
workers = 2
```

**Recommendation:** Set to number of CPU cores, up to 8.

**Formula:** `min(CPU_CORES, 8)`

---

## Security Settings

Controls authentication, session management, and encryption.

### Section: `[security]`

```toml
[security]
secret_key = "${SECRET_KEY}"
session_timeout = 3600
bcrypt_rounds = 12
enable_audit_log = true
max_login_attempts = 5
lockout_duration = 1800
```

### Configuration Keys

#### `secret_key`

**Type:** String (via environment variable)  
**Default:** Auto-generated on first run  
**Description:** Encryption key for session cookies

**Example:**
```toml
secret_key = "${SECRET_KEY}"
```

**How it works:**
1. On first startup, backend generates a random 32-byte key
2. Key is stored securely (Windows Credential Manager or encrypted file)
3. Environment variable `SECRET_KEY` is set to this value
4. Configuration references `${SECRET_KEY}` to load it

⚠️ **Security Critical:** Never put the actual key in config.toml. Always use environment variable.

**Manual generation (if needed):**
```powershell
# Generate a secure random key
$bytes = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$key = [Convert]::ToBase64String($bytes)
Write-Host $key
```

---

#### `session_timeout`

**Type:** Integer  
**Default:** `3600` (1 hour)  
**Range:** `300-86400` (5 minutes to 24 hours)  
**Description:** Session expiration time in seconds

**Example:**
```toml
# 1 hour (default)
session_timeout = 3600

# 8 hour workday
session_timeout = 28800

# 30 minutes (high security)
session_timeout = 1800
```

**Common values:**
- `1800` - 30 minutes (high security)
- `3600` - 1 hour (balanced)
- `7200` - 2 hours (convenience)
- `28800` - 8 hours (all-day access)

**Effect:** Users are automatically logged out after this period of inactivity.

---

#### `bcrypt_rounds`

**Type:** Integer  
**Default:** `12`  
**Range:** `10-14`  
**Description:** Password hashing cost factor

**Example:**
```toml
# Standard security (recommended)
bcrypt_rounds = 12

# High security (slower logins)
bcrypt_rounds = 14

# Legacy systems (faster, less secure)
bcrypt_rounds = 10
```

**Cost factor explained:**
- Higher = more secure, but slower
- Each increment doubles computation time
- Bcrypt 12 = ~300ms per password check (acceptable)
- Bcrypt 14 = ~1.2s per password check (slow logins)

**Recommendation:** Keep at `12` unless you have specific security requirements.

---

#### `enable_audit_log`

**Type:** Boolean  
**Default:** `true`  
**Description:** Log all user actions to audit database

**Example:**
```toml
# Enable audit logging (recommended)
enable_audit_log = true

# Disable (not recommended)
enable_audit_log = false
```

**What is logged:**
- User logins and logouts
- Failed login attempts
- User account changes
- Data access and report generation
- Configuration changes
- Backup operations

**Storage:** Audit logs are stored in `audit.db` in the `.private/` directory.

**Recommendation:** Always keep enabled for security and compliance.

---

#### `max_login_attempts`

**Type:** Integer  
**Default:** `5`  
**Range:** `3-10`  
**Description:** Failed login attempts before account lockout

**Example:**
```toml
# Standard (5 attempts)
max_login_attempts = 5

# Strict (3 attempts)
max_login_attempts = 3
```

---

#### `lockout_duration`

**Type:** Integer  
**Default:** `1800` (30 minutes)  
**Range:** `300-3600` (5-60 minutes)  
**Description:** Account lockout duration in seconds after max failed attempts

**Example:**
```toml
# 30 minutes (default)
lockout_duration = 1800

# 15 minutes (lenient)
lockout_duration = 900

# 1 hour (strict)
lockout_duration = 3600
```

---

## Database Configuration

Specifies paths to MIS and LMIS source databases.

### Section: `[database]`

```toml
[database]
mis_path = "D:/Data/MIS.accdb"
lmis_path = "D:/Data/LMIS.accdb"
connection_timeout = 30
max_retries = 3
```

### Configuration Keys

#### `mis_path`

**Type:** String  
**Required:** Yes  
**Description:** Full path to MIS database file

**Example:**
```toml
# Local drive
mis_path = "D:/Data/MIS.accdb"

# Network share
mis_path = "//server/share/MIS.accdb"

# With spaces in path
mis_path = "D:/Health Data/MIS Database.accdb"
```

**Requirements:**
- Must be absolute path (not relative)
- File must exist and be readable
- Must be .mdb or .accdb file
- Use forward slashes, not backslashes
- Service account needs Read permission

---

#### `lmis_path`

**Type:** String  
**Required:** Yes  
**Description:** Full path to LMIS database file

**Example:**
```toml
lmis_path = "D:/Data/LMIS.accdb"
```

**Requirements:** Same as `mis_path`

---

#### `connection_timeout`

**Type:** Integer  
**Default:** `30`  
**Range:** `10-120` (seconds)  
**Description:** Maximum time to wait for database connection

**Example:**
```toml
# Standard
connection_timeout = 30

# Slow network/drive
connection_timeout = 60

# Fast local drive
connection_timeout = 15
```

---

#### `max_retries`

**Type:** Integer  
**Default:** `3`  
**Range:** `1-5`  
**Description:** Number of retry attempts for failed database operations

**Example:**
```toml
max_retries = 3
```

---

## Storage Settings

Controls file storage locations and limits.

### Section: `[storage]`

```toml
[storage]
private_dir = ".private"
documents_dir = "documents"
max_upload_size = 52428800
repository_quota_mb = 500
```

### Configuration Keys

#### `private_dir`

**Type:** String  
**Default:** `".private"`  
**Description:** Directory for SQLite databases (relative to backend/)

**Example:**
```toml
# Standard (relative path)
private_dir = ".private"

# Custom location (absolute path)
private_dir = "D:/LAN-Data/databases"
```

**Contains:**
- accounts.db
- audit.db
- supervision.db
- outreach.db
- backup_catalog.db
- backup_jobs.db

⚠️ **Security:** This directory has restricted permissions. Ensure new location is also secured.

---

#### `documents_dir`

**Type:** String  
**Default:** `"documents"`  
**Description:** Directory for uploaded documents (relative to backend/)

**Example:**
```toml
documents_dir = "documents"
```

---

#### `max_upload_size`

**Type:** Integer  
**Default:** `52428800` (50 MB)  
**Range:** `1048576` to `1073741824` (1 MB to 1 GB)  
**Description:** Maximum file upload size in bytes

**Example:**
```toml
# 50 MB (default)
max_upload_size = 52428800

# 100 MB
max_upload_size = 104857600

# 10 MB (restricted)
max_upload_size = 10485760
```

**Common values:**
- `10485760` - 10 MB
- `26214400` - 25 MB
- `52428800` - 50 MB
- `104857600` - 100 MB

---

#### `repository_quota_mb`

**Type:** Integer  
**Default:** `500`  
**Range:** `100-10000` (MB)  
**Description:** Maximum total storage for documents repository

**Example:**
```toml
# 500 MB (default)
repository_quota_mb = 500

# 1 GB
repository_quota_mb = 1000

# 2 GB
repository_quota_mb = 2000
```

**Effect:** Upload is rejected when repository exceeds this quota.

---

## Backup Configuration

Controls automatic backup creation and retention.

### Section: `[backup]`

```toml
[backup]
schedule = "0 17 * * *"
retention_days = 90
password = "${BACKUP_PASSWORD}"
compression_level = 6
```

### Configuration Keys

#### `schedule`

**Type:** String (cron expression)  
**Default:** `"0 17 * * *"` (5:00 PM daily)  
**Description:** Backup schedule in cron format

**Cron format:** `minute hour day month weekday`

**Examples:**
```toml
# Daily at 5:00 PM (default)
schedule = "0 17 * * *"

# Daily at 11:00 PM
schedule = "0 23 * * *"

# Every weekday at 6:00 PM
schedule = "0 18 * * 1-5"

# Twice daily: 12:00 PM and 6:00 PM
schedule = "0 12,18 * * *"

# Weekly on Sunday at 2:00 AM
schedule = "0 2 * * 0"

# First day of month at midnight
schedule = "0 0 1 * *"
```

**Cron syntax:**
- Minute: `0-59`
- Hour: `0-23` (24-hour format, local time)
- Day: `1-31`
- Month: `1-12`
- Weekday: `0-6` (0 = Sunday)
- `*` = every value
- `,` = list (e.g., `1,15` = 1st and 15th)
- `-` = range (e.g., `1-5` = Monday-Friday)

**Recommendation:** Schedule during off-hours (evening or weekend) to minimize performance impact.

---

#### `retention_days`

**Type:** Integer  
**Default:** `90`  
**Range:** `7-365`  
**Description:** Number of days to keep backup archives

**Example:**
```toml
# 90 days (default)
retention_days = 90

# 30 days (monthly backups)
retention_days = 30

# 1 year (long retention)
retention_days = 365
```

**Effect:** Backups older than this are automatically deleted.

---

#### `password`

**Type:** String (via environment variable)  
**Required:** Yes  
**Description:** Encryption password for backup archives

**Example:**
```toml
password = "${BACKUP_PASSWORD}"
```

**How to set:**
1. Use the DPAPI protection script:
   ```powershell
   cd "C:\Program Files\LAN Dashboard\scripts"
   .\protect-password.ps1 -Password "YourBackupPassword123!"
   ```

2. Script stores password securely and sets environment variable

⚠️ **Security Critical:** Never put backup password in plaintext in config.toml.

**Password requirements:**
- At least 16 characters
- Mix of letters, numbers, special characters
- Keep secure copy (needed for restore)

---

#### `compression_level`

**Type:** Integer  
**Default:** `6`  
**Range:** `0-9`  
**Description:** Gzip compression level (0=none, 9=maximum)

**Example:**
```toml
# Balanced (default)
compression_level = 6

# Maximum compression (slower)
compression_level = 9

# Fast backup (less compression)
compression_level = 3
```

**Trade-offs:**
- Higher = smaller backups, slower creation
- Lower = larger backups, faster creation
- Level 6 is good balance for most cases

---

## Reporting Settings

Controls report generation and export options.

### Section: `[reporting]`

```toml
[reporting]
year = 2024
enable_excel_export = true
enable_pdf_export = true
max_export_rows = 50000
```

### Configuration Keys

#### `year`

**Type:** Integer  
**Default:** `2024`  
**Range:** `2020-2030`  
**Description:** Reporting year for dashboard displays and calculations

**Example:**
```toml
# 2024 reporting year
year = 2024

# 2025 reporting year
year = 2025
```

**Effect:** All KPIs, targets, and reports use this year for calculations.

**When to change:** At the beginning of each calendar year (January).

---

#### `enable_excel_export`

**Type:** Boolean  
**Default:** `true`  
**Description:** Allow exporting reports to Excel format (.xlsx)

**Example:**
```toml
enable_excel_export = true
```

---

#### `enable_pdf_export`

**Type:** Boolean  
**Default:** `true`  
**Description:** Allow exporting reports to PDF format

**Example:**
```toml
enable_pdf_export = true
```

---

#### `max_export_rows`

**Type:** Integer  
**Default:** `50000`  
**Range:** `1000-100000`  
**Description:** Maximum rows allowed in a single export

**Example:**
```toml
# 50,000 rows (default)
max_export_rows = 50000

# 10,000 rows (limited)
max_export_rows = 10000

# 100,000 rows (large exports)
max_export_rows = 100000
```

**Purpose:** Prevent memory issues and timeout with very large exports.

---

## Outreach Configuration

Controls outreach phone integration (optional feature).

### Section: `[outreach]`

```toml
[outreach]
enabled = false
port = 3443
trust_on_first_use = true
max_devices = 10
```

### Configuration Keys

#### `enabled`

**Type:** Boolean  
**Default:** `false`  
**Description:** Enable outreach phone synchronization

**Example:**
```toml
# Disabled (default)
enabled = false

# Enabled
enabled = true
```

**Effect:** When enabled, phones can sync data to dashboard.

---

#### `port`

**Type:** Integer  
**Default:** `3443`  
**Range:** `1024-65535`  
**Description:** HTTPS port for phone connections

**Example:**
```toml
port = 3443
```

---

#### `trust_on_first_use`

**Type:** Boolean  
**Default:** `true`  
**Description:** Automatically trust new devices on first connection

**Example:**
```toml
trust_on_first_use = true
```

---

#### `max_devices`

**Type:** Integer  
**Default:** `10`  
**Range:** `1-50`  
**Description:** Maximum number of enrolled devices

**Example:**
```toml
max_devices = 10
```

---

## Environment Variables

Environment variables can override configuration file values and are used for sensitive data.

### How Environment Variables Work

Configuration file uses `${VARIABLE_NAME}` syntax to reference environment variables:

```toml
secret_key = "${SECRET_KEY}"
password = "${BACKUP_PASSWORD}"
```

At runtime, the backend substitutes these with actual values from environment.

### Standard Environment Variables

| Variable | Purpose | Set By | Example Value |
|----------|---------|--------|---------------|
| `SECRET_KEY` | Session encryption | Auto-generated on first run | `dGhpcyBpcyBhIHNlY3JldCBrZXkxMjM0NTY3ODkw...` |
| `BACKUP_PASSWORD` | Backup encryption | DPAPI protection script | (Protected, not visible) |
| `LAN_DASHBOARD_ENV` | Environment indicator | Service XML | `production` |
| `MIS_PASSWORD` | MIS database password (if encrypted) | Manual | (Protected) |
| `LMIS_PASSWORD` | LMIS database password (if encrypted) | Manual | (Protected) |

### Setting Environment Variables

#### For Windows Service (Recommended)

Edit `service\lan-dashboard-service.xml`:

```xml
<env name="SECRET_KEY" value="your-secret-key-here"/>
<env name="LAN_DASHBOARD_ENV" value="production"/>
```

Then restart service:
```powershell
Restart-Service -Name "LANDashboard"
```

#### System-Wide (Alternative)

```powershell
# Set permanent system environment variable (requires Admin)
[System.Environment]::SetEnvironmentVariable("SECRET_KEY", "value", "Machine")

# Restart service to pick up changes
Restart-Service -Name "LANDashboard"
```

#### User-Specific (Not Recommended for Service)

```powershell
# User-level variable (service won't see this)
[System.Environment]::SetEnvironmentVariable("SECRET_KEY", "value", "User")
```

⚠️ **Important:** Service accounts use system-level variables, not user-level.

---

## Configuration Examples

### Example 1: Standard Production Configuration

```toml
# LAN Dashboard Configuration
# Production Environment

[server]
host = "0.0.0.0"
port = 8000
debug = false
log_level = "INFO"
workers = 4

[security]
secret_key = "${SECRET_KEY}"
session_timeout = 3600
bcrypt_rounds = 12
enable_audit_log = true
max_login_attempts = 5
lockout_duration = 1800

[database]
mis_path = "D:/Data/MIS.accdb"
lmis_path = "D:/Data/LMIS.accdb"
connection_timeout = 30
max_retries = 3

[storage]
private_dir = ".private"
documents_dir = "documents"
max_upload_size = 52428800
repository_quota_mb = 500

[backup]
schedule = "0 17 * * *"
retention_days = 90
password = "${BACKUP_PASSWORD}"
compression_level = 6

[reporting]
year = 2024
enable_excel_export = true
enable_pdf_export = true
max_export_rows = 50000

[outreach]
enabled = false
port = 3443
trust_on_first_use = true
max_devices = 10
```

---

### Example 2: High-Security Configuration

```toml
[server]
host = "127.0.0.1"  # Local access only
port = 8000
debug = false
log_level = "INFO"
workers = 2

[security]
secret_key = "${SECRET_KEY}"
session_timeout = 1800  # 30 minutes
bcrypt_rounds = 14  # Stronger hashing
enable_audit_log = true
max_login_attempts = 3  # Stricter
lockout_duration = 3600  # 1 hour

[database]
mis_path = "D:/Data/MIS.accdb"
lmis_path = "D:/Data/LMIS.accdb"
connection_timeout = 30
max_retries = 3

[storage]
private_dir = ".private"
documents_dir = "documents"
max_upload_size = 10485760  # 10 MB only
repository_quota_mb = 250  # Limited

[backup]
schedule = "0 23 * * *"  # Daily at 11 PM
retention_days = 180  # 6 months
password = "${BACKUP_PASSWORD}"
compression_level = 9  # Maximum compression

[reporting]
year = 2024
enable_excel_export = true
enable_pdf_export = false  # Disabled
max_export_rows = 10000  # Limited

[outreach]
enabled = false
```

---

### Example 3: Network Share Database Configuration

```toml
[database]
# Network share paths
mis_path = "//fileserver/healthdata/MIS.accdb"
lmis_path = "//fileserver/healthdata/LMIS.accdb"
connection_timeout = 60  # Longer for network
max_retries = 5  # More retries for network issues

[storage]
# Custom storage on separate drive
private_dir = "E:/LAN-Dashboard/databases"
documents_dir = "E:/LAN-Dashboard/documents"
max_upload_size = 104857600  # 100 MB
repository_quota_mb = 2000  # 2 GB
```

---

## Validation and Testing

### Validate Configuration Syntax

```powershell
# Check TOML syntax
cd "C:\Program Files\LAN Dashboard\scripts"
.\verify-installation.ps1
```

### Test Configuration Changes

1. **Stop the service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\stop-service.ps1
   ```

2. **Edit configuration:**
   ```powershell
   notepad "C:\Program Files\LAN Dashboard\backend\config.toml"
   ```

3. **Validate (optional):**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\scripts"
   .\verify-installation.ps1
   ```

4. **Start the service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\start-service.ps1
   ```

5. **Verify service started:**
   ```powershell
   Get-Service -Name "LANDashboard"
   ```

6. **Check logs for errors:**
   ```powershell
   Get-Content "C:\Program Files\LAN Dashboard\logs\lan-dashboard-service.err.log" -Tail 50
   ```

### Common Validation Errors

| Error | Cause | Solution |
|-------|-------|----------|
| "Invalid TOML syntax" | Missing quote, comma, or bracket | Use TOML validator online |
| "Port already in use" | Another app using port | Change port number |
| "Database file not found" | Wrong path | Check path exists, use forward slashes |
| "Invalid log level" | Typo in log_level value | Use: DEBUG, INFO, WARNING, ERROR, CRITICAL |
| "Invalid cron expression" | Bad schedule format | Validate cron syntax |

---

## Security Best Practices

### 1. Protect Sensitive Values

✅ **DO:**
- Use environment variables for passwords and keys
- Use DPAPI protection for backup passwords
- Restrict config.toml file permissions to Administrators only

❌ **DON'T:**
- Put passwords in plaintext in config.toml
- Share configuration file (contains paths that may reveal infrastructure)
- Commit config.toml to version control

### 2. Set Restrictive File Permissions

```powershell
# Restrict config.toml to Administrators only
$acl = Get-Acl "C:\Program Files\LAN Dashboard\backend\config.toml"
$acl.SetAccessRuleProtection($true, $false)
$rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    "BUILTIN\Administrators", "FullControl", "Allow"
)
$acl.SetAccessRule($rule)
Set-Acl "C:\Program Files\LAN Dashboard\backend\config.toml" $acl
```

### 3. Regular Security Reviews

- Review `session_timeout` annually (adjust based on usage patterns)
- Review `max_login_attempts` after security incidents
- Review `enable_audit_log` - should always be `true`
- Review `debug` - should always be `false` in production

### 4. Backup Configuration

Before making changes:
```powershell
Copy-Item "C:\Program Files\LAN Dashboard\backend\config.toml" `
          "C:\Program Files\LAN Dashboard\backend\config.toml.backup"
```

---

## Related Documentation

- **[Installation Guide](INSTALLATION_GUIDE.md)** - Initial configuration setup
- **[Administrator Manual](ADMINISTRATOR_MANUAL.md)** - Configuration change procedures
- **[Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md)** - Configuration-related problems
- **[System Requirements](SYSTEM_REQUIREMENTS.md)** - System constraints
- **[Update Guide](UPDATE_GUIDE.md)** - Configuration preservation during updates

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Part of:** LAN Dashboard Phase 10 Documentation Suite
