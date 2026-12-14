# Phase 10: Installation & Packaging - System Design Document

**Project:** LAN Dashboard Rebuild  
**Phase:** 10 of 12  
**Document Version:** 1.0  
**Date:** December 2026  
**Status:** Implementation Complete - Design Documentation

---

## Document Purpose

This document provides a comprehensive system design for Phase 10 (Installation & Packaging), documenting the architecture, design decisions, and implementation strategy used to transform the LAN Dashboard from a development codebase into a production-ready Windows deployment package.

**Audience:** Project Owner, System Administrators, Future Developers

**Scope:** Covers deployment packaging, installation automation, service configuration, and operational procedures.

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Deployment Package Structure](#2-deployment-package-structure)
3. [Installation Flow Design](#3-installation-flow-design)
4. [Configuration Management Design](#4-configuration-management-design)
5. [Service Installation Strategy](#5-service-installation-strategy)
6. [Prerequisites Handling Strategy](#6-prerequisites-handling-strategy)
7. [Database Initialization Design](#7-database-initialization-design)
8. [Error Handling and Rollback Design](#8-error-handling-and-rollback-design)
9. [Update/Upgrade Strategy](#9-updateupgrade-strategy)
10. [Uninstall Design](#10-uninstall-design)
11. [Security Design](#11-security-design)
12. [Design Decisions Summary](#12-design-decisions-summary)
13. [Open Questions](#13-open-questions)

---

## 1. Architecture Overview

### 1.1 High-Level Architecture

The LAN Dashboard deployment package consists of three primary components bundled together:

```
┌─────────────────────────────────────────────────────────────────┐
│                    LAN Dashboard Deployment                      │
│                                                                   │
│  ┌────────────────┐  ┌────────────────┐  ┌──────────────────┐  │
│  │   Frontend     │  │   Backend      │  │  Windows Service │  │
│  │   (Static)     │  │  (PyInstaller) │  │     (WinSW)      │  │
│  │                │  │                │  │                  │  │
│  │  React SPA     │◄─┤  FastAPI       │◄─┤  Service Wrapper │  │
│  │  ~320KB gzip   │  │  Python 3.11   │  │  Auto-restart    │  │
│  │  3 chunks      │  │  50-100 MB     │  │  Log rotation    │  │
│  └────────────────┘  └────────────────┘  └──────────────────┘  │
│          │                   │                     │             │
│          └───────────────────┴─────────────────────┘             │
│                              │                                   │
│                              ▼                                   │
│                    ┌──────────────────┐                          │
│                    │  External Data   │                          │
│                    │                  │                          │
│                    │  MIS (Access)    │                          │
│                    │  LMIS (Access)   │                          │
│                    │  (Read-Only)     │                          │
│                    └──────────────────┘                          │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 Component Interaction

```
User Browser ──HTTPS──► Backend (FastAPI) ──ADO/ACE──► MIS/LMIS Databases
     │                       │                              (Read-Only)
     │                       │
     │                       ├──SQLite──► Application Databases
     │                       │              - accounts.db
     │                       │              - audit.db
     │                       │              - supervision.db
     │                       │              - outreach.db
     │                       │              - backup-catalog.db
     │                       │
     └──Static Files─────────┘
         (Served by FastAPI)
```

### 1.3 Deployment Model

**Single-Machine Deployment:**
- All components run on one Windows machine
- Backend runs as Windows service (automatic startup)
- Frontend served as static files from backend
- Databases stored in protected `.private/` directory
- Port 8000 (HTTPS) exposed to local network

**Key Design Principle:** Self-contained deployment requiring minimal external dependencies.

---

## 2. Deployment Package Structure

### 2.1 Complete File Manifest

```
lan-dashboard/                                  [Installation Root]
│
├── backend/                                    [Backend Application]
│   ├── dist/                                   [PyInstaller Output]
│   │   └── lan-dashboard/                      [Bundled Executable Directory]
│   │       ├── lan-dashboard.exe               [Main Executable - 50-100 MB]
│   │       ├── _internal/                      [Bundled Dependencies]
│   │       │   ├── python311.dll               [Python Runtime]
│   │       │   ├── *.pyd                       [Extension Modules]
│   │       │   ├── app/                        [Application Code]
│   │       │   │   └── schemas/                [JSON Schemas]
│   │       │   └── resources/                  [Static Resources]
│   │       │       └── target.csv              [Target Data]
│   │       └── base_library.zip                [Standard Library]
│   │
│   ├── config.toml                             [Configuration File - 190 lines]
│   ├── .private/                               [Application Data - Protected]
│   │   ├── accounts.db                         [User Accounts - SQLite]
│   │   ├── audit.db                            [Audit Log - SQLite]
│   │   ├── supervision.db                      [Supervision Records - SQLite]
│   │   ├── outreach.db                         [Outreach Data - SQLite]
│   │   ├── backup_catalog.db                   [Backup Metadata - SQLite]
│   │   ├── backup_jobs.db                      [Scheduled Jobs - SQLite]
│   │   └── backups/                            [Encrypted Backup Archives]
│   │       └── *.encrypted                     [AES-256-GCM Archives]
│   │
│   └── documents/                              [Document Storage - Protected]
│       └── [user-uploaded files]
│
├── frontend/                                   [Frontend Application]
│   └── dist/                                   [Production Build - ~1 MB uncompressed]
│       ├── index.html                          [Entry Point]
│       └── assets/                             [Optimized Assets]
│           ├── index-[hash].js                 [Main Bundle - 200 KB]
│           ├── vendor-react-[hash].js          [React Core - 150 KB]
│           ├── vendor-charts-[hash].js         [Recharts - 250 KB]
│           ├── vendor-xlsx-[hash].js           [Excel Export - 400 KB]
│           └── index-[hash].css                [Tailwind CSS - 50 KB]
│
├── service/                                    [Windows Service Configuration]
│   ├── lan-dashboard-service.exe               [WinSW Executable - Download]
│   ├── lan-dashboard-service.xml               [Service Config - 150 lines]
│   ├── install-service.ps1                     [Service Installer - 250 lines]
│   ├── uninstall-service.ps1                   [Service Uninstaller - 150 lines]
│   ├── start-service.ps1                       [Start Script - 100 lines]
│   ├── stop-service.ps1                        [Stop Script - 80 lines]
│   ├── QUICK_REFERENCE.md                      [Quick Commands]
│   └── README.md                               [Service Documentation]
│
├── scripts/                                    [Installation & Management Scripts]
│   ├── install.ps1                             [Main Installer - 600 lines]
│   ├── uninstall.ps1                           [Uninstaller - 350 lines]
│   ├── init-database.ps1                       [Database Setup - 400 lines]
│   ├── configure.ps1                           [Configuration Wizard - 300 lines]
│   ├── verify-installation.ps1                 [Verification - 400 lines]
│   ├── build-frontend.ps1                      [Frontend Builder - 150 lines]
│   └── protect-password.ps1                    [DPAPI Password Tool]
│
├── logs/                                       [Service Logs - Auto-created]
│   ├── lan-dashboard-service.out.log           [Standard Output]
│   ├── lan-dashboard-service.err.log           [Standard Error]
│   └── lan-dashboard-service.wrapper.log       [WinSW Wrapper Log]
│
├── docs/                                       [Documentation]
│   └── phase_10/                               [Phase 10 Documentation]
│       ├── INSTALLATION_GUIDE.md               [Installation Instructions - 500 lines]
│       ├── ADMINISTRATOR_MANUAL.md             [Operations Guide - 1000 lines]
│       ├── CONFIGURATION_REFERENCE.md          [Config Documentation - 700 lines]
│       ├── TROUBLESHOOTING.md                  [Problem Resolution - 900 lines]
│       ├── SYSTEM_REQUIREMENTS.md              [Prerequisites - 500 lines]
│       └── UPGRADE_GUIDE.md                    [Update Procedures - 700 lines]
│
├── config.production.toml                      [Production Config Template]
└── README.md                                   [Package Overview]
```

### 2.2 Size Estimates

| Component | Size (Uncompressed) | Size (Compressed) | Notes |
|-----------|-------------------|-------------------|-------|
| Backend Executable | 50-100 MB | N/A | PyInstaller bundle |
| Frontend Assets | ~1 MB | ~320 KB | Gzip compression |
| Service Scripts | ~50 KB | ~15 KB | PowerShell scripts |
| Documentation | ~500 KB | ~150 KB | Markdown files |
| Configuration | ~20 KB | ~5 KB | TOML templates |
| **Total Package** | **~55-105 MB** | **~52-102 MB** | Minimal compression benefit for .exe |

### 2.3 Runtime Storage Growth

| Component | Initial | After 1 Year | Growth Rate |
|-----------|---------|--------------|-------------|
| Application Databases | ~100 KB | ~10 MB | Depends on user activity |
| Audit Logs | ~10 KB | ~50 MB | ~4 MB/month (high activity) |
| Backups | 0 | ~500 MB | ~40 MB/month (daily backups) |
| Documents | 0 | Variable | User-dependent |
| Logs | 0 | ~80 MB | 10 MB max per file × 8 files |

**Total Storage Requirement:** 500 MB minimum, 2 GB recommended (includes growth)

### 2.4 Dependencies Between Components

```
Installation Scripts ──► Service Scripts ──► Backend Executable
        │                       │                    │
        │                       │                    ├──► Frontend (served)
        │                       │                    ├──► Configuration
        │                       │                    └──► Databases
        │                       │
        └──────────────────────► Firewall Rules
                                 Shortcuts
                                 Database Initialization
```

**Dependency Chain:**
1. Backend executable must exist before service installation
2. Configuration must exist before backend starts
3. Databases auto-initialize on first backend start
4. Frontend must be built before backend serves it
5. WinSW executable must be downloaded separately (not bundled)

---

## 3. Installation Flow Design

### 3.1 Installation Sequence Diagram

```
Administrator          install.ps1       Service        Backend      Databases    Firewall
     │                     │                │              │             │            │
     │──Run as Admin──────►│                │              │             │            │
     │                     │                │              │             │            │
     │                  ┌──┴──┐             │              │             │            │
     │                  │Check│             │              │             │            │
     │                  │Admin│             │              │             │            │
     │                  └──┬──┘             │              │             │            │
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │ Validate    │    │              │             │            │
     │                  │ System Reqs │    │              │             │            │
     │                  │ - Windows   │    │              │             │            │
     │                  │ - .NET      │    │              │             │            │
     │                  │ - ACE Driver│    │              │             │            │
     │                  │ - RAM/Disk  │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │◄────Prompt: Install Path────┤      │              │             │            │
     │──Enter Path─────────────────►│      │              │             │            │
     │◄────Prompt: MIS Path─────────┤      │              │             │            │
     │──Enter MIS Path─────────────►│      │              │             │            │
     │◄────Prompt: LMIS Path────────┤      │              │             │            │
     │──Enter LMIS Path────────────►│      │              │             │            │
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │Create        │    │              │             │            │
     │                  │Directories   │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │Copy Files    │    │              │             │            │
     │                  │- Backend     │    │              │             │            │
     │                  │- Frontend    │    │              │             │            │
     │                  │- Service     │    │              │             │            │
     │                  │- Scripts     │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │Run configure │    │              │             │            │
     │                  │.ps1          │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │◄────Admin Username/Password──────┤  │              │             │            │
     │──Enter Credentials──────────────►│  │              │             │            │
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │Run init-     │    │              │             │            │
     │                  │database.ps1  │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │                     │────────────────┼──────────────┼─────────────►│            │
     │                     │                │              │          ┌──┴────┐      │
     │                     │                │              │          │Create │      │
     │                     │                │              │          │Schema │      │
     │                     │                │              │          │Tables │      │
     │                     │                │              │          └──┬────┘      │
     │                     │◄───────────────┼──────────────┼─────────────┤            │
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │Run install-  │    │              │             │            │
     │                  │service.ps1   │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │                     │────────────────►│              │             │            │
     │                     │                ├─Install─────►│             │            │
     │                     │                ├─Set Auto────►│             │            │
     │                     │                ├─Start───────►│             │            │
     │                     │                │              ├─Load Config─►│            │
     │                     │                │              ├─Init DB─────►│            │
     │                     │                │              ├─Listen:8000──┤            │
     │                     │◄───────────────┤              │             │            │
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │Configure     │    │              │             │            │
     │                  │Firewall      │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │                     │────────────────┼──────────────┼─────────────┼────────────►│
     │                     │                │              │             │        ┌───┴────┐
     │                     │                │              │             │        │Allow   │
     │                     │                │              │             │        │Port    │
     │                     │                │              │             │        │8000    │
     │                     │                │              │             │        └───┬────┘
     │                     │◄───────────────┼──────────────┼─────────────┼────────────┤
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │Create        │    │              │             │            │
     │                  │Shortcuts     │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │                     │                │              │             │            │
     │                  ┌──┴──────────┐    │              │             │            │
     │                  │Run verify-   │    │              │             │            │
     │                  │installation  │    │              │             │            │
     │                  └──┬──────────┘    │              │             │            │
     │                     │────Test────────►│              │             │            │
     │                     │────Test────────┼──HTTP Check──►│             │            │
     │                     │◄───────────────┼──────────────┤             │            │
     │                     │                │              │             │            │
     │◄──Installation Summary──────────────┤              │             │            │
     │                     │                │              │             │            │
```

### 3.2 Detailed Installation Steps

#### Phase 1: Pre-Flight Checks (1-2 seconds)

**Administrator Verification:**
```powershell
if (-NOT ([Security.Principal.WindowsPrincipal]::IsInRole("Administrator"))) {
    Exit with error
}
```

**System Requirements Validation:**
1. **Windows Version Check**
   - Windows 10 Build ≥ 10240, OR
   - Windows 11 (any build), OR
   - Windows Server 2019/2022
   - Validation: `[System.Environment]::OSVersion.Version`
   - **Action on failure:** Exit with error message

2. **.NET Framework Check**
   - Minimum: .NET Framework 4.6.1 (Release 394254)
   - Validation: Registry key `HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full`
   - **Action on failure:** Exit with download link

3. **ACE Driver Check**
   - Required: Microsoft.ACE.OLEDB.16.0 provider
   - Validation: Registry keys for ACE Engine
   - **Action on failure:** Warning + installation instructions (not blocking)

4. **Hardware Requirements Check**
   - RAM: Minimum 2 GB available
   - Disk: Minimum 500 MB free space on target drive
   - CPU: Check core count (informational only)
   - **Action on failure:** Warning (not blocking for disk < 500 MB)

#### Phase 2: User Input Collection (Interactive)

**Installation Path:**
- Default: `C:\Program Files\LAN Dashboard`
- User can override with custom path
- Validation: Path must not exist or be empty
- Creates parent directories if needed

**MIS Database Path:**
- Prompt: "Enter path to MIS database (Access .mdb/.accdb)"
- Validation: File must exist and be readable
- Stored in config.toml as: `mis_db_path`

**LMIS Database Path:**
- Prompt: "Enter path to LMIS database (Access .mdb/.accdb)"
- Validation: File must exist and be readable
- Stored in config.toml as: `lmis_db_path`

**First Admin Account:**
- Delegated to `init-database.ps1` wizard
- Collects username and password
- Password hashed with bcrypt before storage

#### Phase 3: File Deployment (10-30 seconds)

**Directory Creation:**
```
$InstallPath/
├── backend/
├── frontend/
├── service/
├── scripts/
├── logs/
└── docs/
```

**File Copying:**
1. Backend executable and dependencies → `backend/dist/`
2. Frontend production build → `frontend/dist/`
3. Service configuration → `service/`
4. Management scripts → `scripts/`
5. Documentation → `docs/`

**Progress Indication:**
- File count and size shown during copy
- Estimated time displayed
- Errors logged and reported

#### Phase 4: Configuration Generation (5-10 seconds)

**Run configure.ps1:**
- Loads `config.production.toml` template
- Replaces placeholders:
  - `%INSTALL_PATH%` → actual installation path
  - `%MIS_PATH%` → user-provided MIS path (normalized)
  - `%LMIS_PATH%` → user-provided LMIS path (normalized)
- Writes final `config.toml` to `backend/`

**Configuration Validation:**
- TOML syntax check
- Path existence verification
- Port availability check (8000, 3443)

#### Phase 5: Database Initialization (10-20 seconds)

**Run init-database.ps1:**

1. **Create .private/ Directory**
   - Set restrictive permissions (Administrators + System only)
   - Hidden attribute applied

2. **Create SQLite Databases:**
   - `accounts.db` - User accounts and sessions
   - `audit.db` - Audit trail
   - `supervision.db` - Supervision records
   - `outreach.db` - Outreach phone data
   - `backup_catalog.db` - Backup metadata
   - `backup_jobs.db` - Scheduled job state

3. **Apply Schemas:**
   - Execute CREATE TABLE statements
   - Apply indexes and constraints
   - Set PRAGMA settings (WAL mode, foreign keys)

4. **First Admin Setup Wizard:**
   - Prompt for username (validation: 3-50 chars, alphanumeric + underscore)
   - Prompt for password (validation: 12+ chars, complexity requirements)
   - Hash password with bcrypt (cost factor 12)
   - Insert admin user with 'admin' role
   - Set first_setup_complete flag

#### Phase 6: Service Installation (5-10 seconds)

**Run install-service.ps1:**

1. **Verify WinSW Executable**
   - Check for `service/lan-dashboard-service.exe`
   - If missing: Error with download instructions

2. **Install Windows Service**
   ```powershell
   & .\lan-dashboard-service.exe install
   ```
   - Service Name: LANDashboard
   - Display Name: LAN Dashboard
   - Startup: Automatic
   - Recovery: Restart on failure (3 attempts)

3. **Configure Service**
   - Set to Automatic startup
   - Configure failure recovery actions
   - Verify service installed: `Get-Service LANDashboard`

4. **Start Service**
   - Start the service
   - Wait up to 30 seconds for startup
   - Verify HTTP endpoint responds: `https://localhost:8000/api/health`

#### Phase 7: Firewall Configuration (2-5 seconds)

**Configure Windows Firewall:**

```powershell
New-NetFirewallRule -DisplayName "LAN Dashboard Backend" `
                    -Direction Inbound `
                    -Protocol TCP `
                    -LocalPort 8000 `
                    -Action Allow `
                    -Profile Domain,Private

New-NetFirewallRule -DisplayName "LAN Dashboard HTTPS" `
                    -Direction Inbound `
                    -Protocol TCP `
                    -LocalPort 3443 `
                    -Action Allow `
                    -Profile Domain,Private
```

**Validation:**
- Verify rules created: `Get-NetFirewallRule`
- Test port accessibility from localhost

**Note:** Public profile NOT enabled for security

#### Phase 8: Shortcuts Creation (1-2 seconds)

**Desktop Shortcut:**
- Target: `https://localhost:8000`
- Icon: Custom dashboard icon (if provided)
- Name: "LAN Dashboard"

**Start Menu Shortcut:**
- Location: `%ProgramData%\Microsoft\Windows\Start Menu\Programs\LAN Dashboard\`
- Items:
  - LAN Dashboard (web link)
  - Configuration Guide (documentation)
  - Administrator Manual (documentation)
  - Uninstall (script)

#### Phase 9: Post-Installation Verification (5-10 seconds)

**Run verify-installation.ps1:**

Performs 30+ checks:
1. ✓ Service installed and running
2. ✓ Backend executable exists
3. ✓ Frontend files exist
4. ✓ Configuration file valid
5. ✓ All 6 databases created
6. ✓ Firewall rules configured
7. ✓ HTTP endpoint responding
8. ✓ Admin account created
9. ✓ Shortcuts created
10. ✓ Log files being written

**Output:** Color-coded pass/warning/fail report

#### Phase 10: Installation Summary

**Display to User:**
```
═══════════════════════════════════════════════════════
   Installation Complete
═══════════════════════════════════════════════════════

✓ Backend service installed and running
✓ Databases initialized
✓ Firewall configured
✓ Shortcuts created

Installation Path: C:\Program Files\LAN Dashboard
Service Status: Running
API Endpoint: https://localhost:8000

Next Steps:
1. Open browser: https://localhost:8000
2. Login with admin credentials
3. Configure MIS/LMIS connection (if needed)
4. Review Administrator Manual

═══════════════════════════════════════════════════════
```

**Total Installation Time:** 2-5 minutes (typical), 5-10 minutes (slow machines)

### 3.3 Error Handling at Each Phase

| Phase | Failure Scenario | Action | Rollback |
|-------|-----------------|--------|----------|
| Pre-Flight | Insufficient privileges | Exit with error message | None needed |
| Pre-Flight | Windows version unsupported | Exit with error message | None needed |
| Pre-Flight | .NET Framework missing | Exit with download link | None needed |
| Pre-Flight | ACE driver missing | Warning only, continue | None needed |
| User Input | Invalid path | Re-prompt | None needed |
| User Input | MIS/LMIS file not found | Re-prompt | None needed |
| File Deployment | Copy failure | Abort, delete partial files | Delete install directory |
| Configuration | Template not found | Abort | Delete install directory |
| Configuration | Invalid TOML | Abort | Delete install directory |
| Database Init | Schema error | Abort | Delete .private/ |
| Database Init | Permission denied | Abort | Delete .private/ |
| Service Install | WinSW not found | Abort with instructions | Delete install directory |
| Service Install | Service already exists | Uninstall old, reinstall | Service restored |
| Service Install | Service won't start | Detailed error, manual fix | Service removed |
| Firewall | Rule creation fails | Warning, continue | None (optional feature) |
| Verification | Service not responding | Warning, check logs | None |

### 3.4 Installation Modes

**Standard Mode (Default):**
- Interactive prompts
- Full validation
- Desktop and Start Menu shortcuts
- Firewall configuration
- Post-install verification

**Silent Mode (Future):**
```powershell
.\install.ps1 -Silent `
              -InstallPath "C:\Dashboard" `
              -MISPath "D:\Data\MIS.mdb" `
              -LMISPath "D:\Data\LMIS.mdb" `
              -AdminUser "admin" `
              -AdminPassword (Get-SecurePassword)
```
- No interactive prompts
- Uses provided parameters
- Logs to file
- Returns exit code (0 = success)

**Custom Mode:**
```powershell
.\install.ps1 -SkipFirewall -SkipShortcuts
```
- Skip optional components
- Useful for restricted environments

---

## 4. Configuration Management Design

### 4.1 Configuration Architecture

**Three-Layer Configuration:**

```
1. Defaults (Hardcoded)
        ↓
2. config.toml (File-based)
        ↓
3. Environment Variables (Runtime Override)
```

**Precedence:** Environment Variables > config.toml > Defaults

### 4.2 Configuration File Structure

**config.toml Layout:**

```toml
# LAN Dashboard Configuration
# Version: 2.0

[server]
host = "0.0.0.0"              # Bind to all interfaces
port = 8000                    # HTTPS port
debug = false                  # Production mode
log_level = "INFO"             # INFO | WARNING | ERROR

[security]
secret_key = "${SECRET_KEY}"   # Session encryption key (env var)
session_timeout = 3600         # 1 hour
bcrypt_rounds = 12             # Password hashing cost
enable_audit_log = true        # Audit all actions

[database]
mis_path = "%MIS_PATH%"        # Placeholder replaced during install
lmis_path = "%LMIS_PATH%"      # Placeholder replaced during install
connection_timeout = 30        # Seconds

[storage]
private_dir = ".private"       # Relative to backend/
documents_dir = "documents"    # Relative to backend/
max_upload_size = 52428800     # 50 MB

[backup]
schedule = "0 17 * * *"        # 5:00 PM daily (cron format)
retention_days = 90            # Keep backups for 90 days
password = "${BACKUP_PASSWORD}" # DPAPI-protected (env var)

[reporting]
year = 2024                    # Reporting year
enable_excel_export = true     # Allow Excel exports
enable_pdf_export = true       # Allow PDF exports

[outreach]
enabled = false                # Outreach phone integration
port = 3443                    # HTTPS port for phone sync
trust_on_first_use = true      # Device enrollment strategy
```

### 4.3 Placeholder Replacement Strategy

**During Installation:**

The `configure.ps1` script performs these replacements:

```powershell
$config = Get-Content "config.production.toml"
$config = $config -replace '%MIS_PATH%', $normalizedMISPath
$config = $config -replace '%LMIS_PATH%', $normalizedLMISPath
$config = $config -replace '%INSTALL_PATH%', $InstallPath
$config | Set-Content "config.toml"
```

**Path Normalization:**
- Convert backslashes to forward slashes (TOML compatibility)
- Escape special characters
- Validate path exists
- Convert to absolute path

**Example:**
```
Input:  D:\Data\MIS Database.mdb
Output: D:/Data/MIS Database.mdb
```

### 4.4 Environment Variable Substitution

**At Runtime:**

Backend reads environment variables using `${VAR_NAME}` syntax:

```python
def load_config(config_path: Path) -> Config:
    with open(config_path) as f:
        raw_toml = f.read()
    
    # Substitute environment variables
    pattern = r'\$\{([A-Z_]+)\}'
    def replacer(match):
        var_name = match.group(1)
        return os.getenv(var_name, match.group(0))
    
    expanded_toml = re.sub(pattern, replacer, raw_toml)
    return tomli.loads(expanded_toml)
```

**Common Environment Variables:**

| Variable | Purpose | Set By |
|----------|---------|--------|
| `SECRET_KEY` | Session encryption | First run (auto-generated) |
| `BACKUP_PASSWORD` | Backup encryption | DPAPI-protected storage |
| `MIS_PASSWORD` | MIS database password | Manual (if encrypted) |
| `LMIS_PASSWORD` | LMIS database password | Manual (if encrypted) |
| `LAN_DASHBOARD_ENV` | Environment indicator | Service XML |

### 4.5 Configuration Validation

**Validation Rules:**

1. **Server Configuration:**
   - Port must be 1-65535
   - Host must be valid IP or hostname
   - Log level must be valid enum

2. **Database Paths:**
   - Must be absolute paths
   - Files must exist
   - Must be .mdb or .accdb extension
   - Must be readable

3. **Storage Paths:**
   - Must be relative to backend directory
   - Directories created if missing
   - Must have write permissions

4. **Backup Configuration:**
   - Schedule must be valid cron expression
   - Retention days must be positive integer
   - Password must be set (via DPAPI)

5. **Reporting Year:**
   - Must be 2020-2030 range
   - Defaults to current year if invalid

**Validation Timing:**
- During installation (configure.ps1)
- At backend startup (before serving requests)
- When configuration is reloaded (manual trigger)

### 4.6 Configuration Updates

**How to Update Configuration:**

1. **Stop Service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\stop-service.ps1
   ```

2. **Edit config.toml:**
   ```powershell
   notepad "C:\Program Files\LAN Dashboard\backend\config.toml"
   ```

3. **Validate (Optional):**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\scripts"
   .\verify-installation.ps1
   ```

4. **Start Service:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\service"
   .\start-service.ps1
   ```

**Configuration Reload:** Requires service restart (no hot-reload)

### 4.7 Sensitive Data Handling

**Credentials in Configuration:**

**Method 1: Environment Variables (Recommended)**
```toml
backup_password = "${BACKUP_PASSWORD}"
```

**Method 2: DPAPI Protection**
```powershell
# Protect password
.\scripts\protect-password.ps1 -Password "MySecretPassword"
# Output: Protected string stored in registry/file

# Service reads protected string and decrypts with DPAPI
```

**Security Properties:**
- Passwords never in plaintext in config.toml
- DPAPI credentials tied to Windows user account
- Service account must be same account that protected credentials
- Not portable between machines/users

---

## 5. Service Installation Strategy

### 5.1 Service Architecture

**WinSW (Windows Service Wrapper) Overview:**

```
Windows SCM ──► WinSW ──► Backend Executable ──► FastAPI Application
  (Service         (Wrapper)     (Python)           (HTTP Server)
   Control
   Manager)
```

**Why WinSW:**
- ✅ No code changes to backend required
- ✅ XML-based configuration (easy to modify)
- ✅ Automatic restart on failure
- ✅ Log rotation built-in
- ✅ Service account support
- ✅ Dependency management
- ✅ Proven in Phase 1

**Alternative Considered:** NSSM (Non-Sucking Service Manager)
- **Decision:** Stuck with WinSW (Phase 1 proven, documentation exists)

### 5.2 Service Configuration Details

**lan-dashboard-service.xml:**

```xml
<service>
  <id>LANDashboard</id>
  <name>LAN Dashboard</name>
  <description>LAN Dashboard Backend Service</description>
  
  <!-- Executable Configuration -->
  <executable>%BASE%\..\backend\dist\lan-dashboard\lan-dashboard.exe</executable>
  <arguments>--config "%BASE%\..\backend\config.toml"</arguments>
  <workingdirectory>%BASE%\..\backend</workingdirectory>
  
  <!-- Startup -->
  <startmode>Automatic</startmode>
  <delayedAutoStart>false</delayedAutoStart>
  
  <!-- Logging -->
  <log mode="roll-by-size">
    <sizeThreshold>10240</sizeThreshold> <!-- 10 MB -->
    <keepFiles>8</keepFiles>
  </log>
  
  <!-- Failure Recovery -->
  <onfailure action="restart" delay="1 min"/>
  <onfailure action="restart" delay="2 min"/>
  <onfailure action="restart" delay="5 min"/>
  <onfailure action="none"/>
  <resetfailure>1 day</resetfailure>
  
  <!-- Environment Variables -->
  <env name="PYTHONUNBUFFERED" value="1"/>
  <env name="LAN_DASHBOARD_ENV" value="production"/>
  
  <!-- Service Account (commented by default) -->
  <!--
  <serviceaccount>
    <domain>DOMAIN</domain>
    <user>ServiceAccount</user>
    <password>%SERVICE_PASSWORD%</password>
  </serviceaccount>
  -->
</service>
```

### 5.3 Service Account Strategy

**Decision: Local System by Default, Custom Account for Production**

#### Option 1: Local System Account (DEFAULT)

**Advantages:**
- ✅ No configuration needed
- ✅ Works immediately
- ✅ Full system access
- ✅ Suitable for development/testing

**Disadvantages:**
- ⚠️ Excessive privileges (security risk)
- ⚠️ Runs with SYSTEM identity
- ⚠️ No audit trail for account
- ⚠️ Not recommended for production

**When to Use:** Development, testing, single-user machines

#### Option 2: Custom Service Account (RECOMMENDED FOR PRODUCTION)

**Setup Process:**

1. **Create Dedicated Account:**
   ```powershell
   # Create local account
   $password = ConvertTo-SecureString "ComplexPassword123!" -AsPlainText -Force
   New-LocalUser -Name "LANDashboardService" `
                 -Password $password `
                 -Description "LAN Dashboard Service Account" `
                 -PasswordNeverExpires
   ```

2. **Grant Required Permissions:**
   ```powershell
   # Installation directory (Read/Write)
   $acl = Get-Acl "C:\Program Files\LAN Dashboard"
   $rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
       "LANDashboardService", "FullControl", "ContainerInherit,ObjectInherit", "None", "Allow"
   )
   $acl.SetAccessRule($rule)
   Set-Acl "C:\Program Files\LAN Dashboard" $acl
   
   # MIS/LMIS databases (Read)
   icacls "D:\Data\MIS.mdb" /grant "LANDashboardService:(R)"
   icacls "D:\Data\LMIS.mdb" /grant "LANDashboardService:(R)"
   ```

3. **Grant "Log on as a service" Right:**
   - Via Local Security Policy (secpol.msc)
   - Or via PowerShell with carbon/NTRights utility

4. **Configure Service XML:**
   ```xml
   <serviceaccount>
     <domain>.</domain>  <!-- Local account -->
     <user>LANDashboardService</user>
     <password>ComplexPassword123!</password>
   </serviceaccount>
   ```

**Advantages:**
- ✅ Principle of least privilege
- ✅ Clear audit trail
- ✅ Limited blast radius if compromised
- ✅ Industry best practice

**Disadvantages:**
- ⚠️ Requires manual setup
- ⚠️ Password management needed
- ⚠️ Permissions must be explicitly granted

**When to Use:** Production deployments, multi-user environments, security-conscious organizations

#### Option 3: Domain Account (ENTERPRISE)

For domain-joined machines:
```xml
<serviceaccount>
  <domain>CONTOSO</domain>
  <user>svc_landashboard</user>
  <password>%SERVICE_PASSWORD%</password>
</serviceaccount>
```

**Benefits:** Centralized account management, Group Policy control, domain auditing

### 5.4 Service Startup and Shutdown

**Startup Sequence:**

```
1. Windows Boot
        ↓
2. SCM starts LANDashboard service (Automatic)
        ↓
3. WinSW launches lan-dashboard.exe
        ↓
4. Backend reads config.toml
        ↓
5. Backend connects to databases
        ↓
6. Backend loads MIS/LMIS data (background)
        ↓
7. Backend starts FastAPI server on port 8000
        ↓
8. Service reports "Running" to SCM
```

**Startup Timeout:** 30 seconds (configurable in service XML)

**Graceful Shutdown Sequence:**

```
1. Administrator runs: stop-service.ps1
        ↓
2. Script sends STOP to service
        ↓
3. WinSW sends SIGTERM to backend
        ↓
4. Backend receives signal
        ↓
5. Backend stops accepting new requests
        ↓
6. Backend completes in-flight requests (up to 30s)
        ↓
7. Backend closes database connections
        ↓
8. Backend exits with code 0
        ↓
9. WinSW reports "Stopped" to SCM
```

**Force Kill:** If backend doesn't exit within 30 seconds, WinSW forcibly terminates it

### 5.5 Service Monitoring and Health Checks

**Built-in Health Endpoint:**

```
GET https://localhost:8000/api/health
Response: {"status": "healthy", "version": "2.0", "uptime": 3600}
```

**Service Status Check:**
```powershell
# Check Windows service status
Get-Service -Name "LANDashboard"

# Check HTTP endpoint
Invoke-WebRequest -Uri "https://localhost:8000/api/health" -UseBasicParsing
```

**Automated Monitoring Script (Recommended):**

Create scheduled task to run every 5 minutes:
```powershell
$service = Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue
if ($null -eq $service -or $service.Status -ne 'Running') {
    # Send alert
    # Log to Windows Event Log
    # Attempt restart
    Start-Service -Name "LANDashboard"
}
```

---

## 6. Prerequisites Handling Strategy

### 6.1 ACE Driver Prerequisite (CRITICAL)

**Challenge:** Microsoft Access Database Engine required for MIS/LMIS reading

**Phase 1 Context:**
- ACE driver documented as service/server-side use limitation
- Owner accepted risk of using ACE in service context
- Must NOT auto-install (license compliance)
- Must detect and guide user

#### 6.1.1 Detection Logic

**Registry Check:**

```powershell
function Test-ACEDriverInstalled {
    $aceKeys = @(
        "HKLM:\SOFTWARE\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE",
        "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE"
    )
    
    foreach ($key in $aceKeys) {
        if (Test-Path $key) {
            return $true
        }
    }
    return $false
}
```

**Functional Validation (Optional):**

```python
# Attempt to open test MDB file
import win32com.client
conn = win32com.client.Dispatch("ADODB.Connection")
conn.ConnectionString = "Provider=Microsoft.ACE.OLEDB.16.0;Data Source=test.mdb"
try:
    conn.Open()
    return True
except:
    return False
```

#### 6.1.2 Installation Guidance

**If ACE NOT Detected:**

Display message:
```
⚠ Microsoft Access Database Engine (ACE) not detected

This component is REQUIRED to read MIS/LMIS databases.

Download: Microsoft 365 Access Runtime (x64)
URL: https://www.microsoft.com/en-us/download/details.aspx?id=50040

IMPORTANT:
1. Download the 64-bit version (x64)
2. Close Microsoft Office applications before installing
3. If you have 32-bit Office installed, you CANNOT install 64-bit ACE
   (and vice versa)

Installation will continue, but the service will NOT function
until ACE is installed.

Would you like to:
1. Continue installation (you will install ACE later)
2. Exit and install ACE now
```

**Office Compatibility Check:**

```powershell
# Check for existing Office installation
$office32 = Test-Path "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Office"
$office64 = Test-Path "HKLM:\SOFTWARE\Microsoft\Office\16.0\Word"

if ($office32) {
    Write-Warning "32-bit Office detected. You need 32-bit ACE Runtime."
}
if ($office64) {
    Write-Warning "64-bit Office detected. You need 64-bit ACE Runtime."
}
```

**Known Issue:** Cannot install both 32-bit and 64-bit ACE on same machine

#### 6.1.3 Offline Installation Support

**Problem:** Target machines may not have internet access

**Solution:** Include ACE installer in deployment package

**License Compliance:**
- Review Microsoft 365 Access Runtime license terms
- Verify redistribution rights
- Include official license notice
- Document that ACE is Microsoft software, not ours

**Package Structure:**
```
lan-dashboard/
├── prerequisites/
│   ├── AccessDatabaseEngine_X64.exe  [Download from Microsoft]
│   ├── ACE_LICENSE.txt               [Microsoft license]
│   └── README.md                     [Installation instructions]
```

**Installer Prompt:**
```
ACE Driver not found.

Install from included package?
└─ prerequisites/AccessDatabaseEngine_X64.exe

[Y] Install Now  [N] Skip (manual install later)
```

**Automated Installation (Optional):**
```powershell
if (-not (Test-ACEDriverInstalled)) {
    $acePath = "$PSScriptRoot\..\prerequisites\AccessDatabaseEngine_X64.exe"
    if (Test-Path $acePath) {
        Write-Info "Installing Microsoft Access Database Engine..."
        Start-Process -FilePath $acePath -ArgumentList "/quiet" -Wait
    }
}
```

**Decision Required:** Whether to include ACE installer in package (license compliance)

### 6.2 .NET Framework Prerequisite

**Requirement:** .NET Framework 4.6.1+ (for WinSW)

**Detection:**
```powershell
$netVersion = Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full" -ErrorAction SilentlyContinue
if ($null -eq $netVersion -or $netVersion.Release -lt 394254) {
    Write-Error ".NET Framework 4.6.1 or higher is required"
    Write-Host "Download: https://dotnet.microsoft.com/download/dotnet-framework"
    exit 1
}
```

**Handling:**
- **Detection:** Registry check (fast, reliable)
- **Action on failure:** Exit with error and download link
- **Auto-install:** NO (requires Windows Update or manual download)
- **Offline support:** User must download installer

**Why .NET 4.6.1:**
- Pre-installed on Windows 10 (Build 10586+) and Server 2016+
- Unlikely to be missing on target systems
- Required by WinSW 2.x

### 6.3 Hardware Prerequisites

**RAM Check:**
```powershell
$totalRAM = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB
if ($totalRAM -lt 2) {
    Write-Warning "Only $([math]::Round($totalRAM, 1)) GB RAM detected. Minimum 2 GB recommended."
    Write-Warning "Performance may be degraded."
}
```

**Disk Space Check:**
```powershell
$drive = Split-Path $InstallPath -Qualifier
$freeSpace = (Get-PSDrive $drive.TrimEnd(':')).Free / 1MB
if ($freeSpace -lt 500) {
    Write-Warning "Only $([math]::Round($freeSpace, 0)) MB free on $drive. Minimum 500 MB recommended."
}
```

**Action:** Warning only (not blocking)

### 6.4 Browser Compatibility

**Supported Browsers:**
- Chrome 90+ (recommended)
- Edge 90+ (Chromium-based)
- Firefox 88+
- Safari 14+ (macOS)

**Detection:** Not performed during installation (runtime check in frontend)

**Handling:** Browser compatibility message shown in UI if unsupported browser detected

### 6.5 Prerequisite Summary Table

| Prerequisite | Required? | Auto-Detect? | Auto-Install? | Action on Missing |
|--------------|-----------|--------------|---------------|-------------------|
| Windows 10/11/Server 2019+ | Yes | ✓ | No | Exit with error |
| .NET Framework 4.6.1+ | Yes | ✓ | No | Exit with download link |
| ACE Driver (x64) | Yes | ✓ | Optional* | Warning, guide user |
| RAM ≥ 2 GB | Recommended | ✓ | N/A | Warning only |
| Disk ≥ 500 MB | Recommended | ✓ | N/A | Warning only |
| Modern Browser | Recommended | No | N/A | Runtime warning |

*Auto-install only if redistributable rights confirmed and installer included

---

## 7. Database Initialization Design

### 7.1 Database Architecture

**Six SQLite Databases:**

```
.private/
├── accounts.db          [User accounts, sessions, roles]
├── audit.db             [Audit trail for all actions]
├── supervision.db       [Supervision visit records]
├── outreach.db          [Outreach phone data]
├── backup_catalog.db    [Backup metadata and history]
└── backup_jobs.db       [Scheduled job state]
```

**Design Decision:** Separate databases for modularity and performance

**Alternative Considered:** Single database with multiple schemas
- **Rejected:** SQLite doesn't support schemas; separate files provide better isolation

### 7.2 Initialization Sequence

```
init-database.ps1
        ↓
Create .private/ directory
        ↓
Set restrictive permissions
        ↓
For each database:
   ├─ Create SQLite file
   ├─ Apply schema (CREATE TABLE)
   ├─ Apply indexes
   ├─ Apply constraints
   ├─ Set PRAGMA settings
   └─ Verify schema version
        ↓
First admin setup wizard
        ↓
Insert first admin user
        ↓
Set first_setup_complete flag
```

### 7.3 Schema Application

**Example: accounts.db Schema**

```sql
-- Schema version tracking
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'officer', 'assistant', 'guest')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_login TEXT,
    is_active INTEGER NOT NULL DEFAULT 1
);

-- Sessions table
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT NOT NULL,
    ip_address TEXT,
    user_agent TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions(expires_at);

-- PRAGMA settings
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;
PRAGMA synchronous = NORMAL;

-- Insert schema version
INSERT INTO schema_version (version) VALUES (1);
```

**Schema Application Process:**

```powershell
function Initialize-Database {
    param([string]$DatabasePath, [string]$SchemaSQL)
    
    # Create database file
    $null = New-Item -Path $DatabasePath -ItemType File -Force
    
    # Execute schema SQL
    $sqliteExe = "sqlite3.exe"  # Requires SQLite CLI or use .NET library
    & $sqliteExe $DatabasePath $SchemaSQL
    
    # Verify schema version
    $version = & $sqliteExe $DatabasePath "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1;"
    if ($version -ne 1) {
        throw "Schema initialization failed for $DatabasePath"
    }
}
```

### 7.4 First Admin Setup

**Wizard Flow:**

```
Display welcome message
        ↓
Prompt for username
   ├─ Validation: 3-50 chars, alphanumeric + underscore
   ├─ Validation: Not reserved keywords
   └─ Validation: Unique in database
        ↓
Prompt for password
   ├─ Validation: 12+ characters
   ├─ Validation: Mix of upper, lower, digit, special
   └─ Confirm password (must match)
        ↓
Hash password with bcrypt (cost 12)
        ↓
Insert into users table with role='admin'
        ↓
Set first_setup_complete flag
        ↓
Display success message with credentials reminder
```

**Password Hashing:**

```python
import bcrypt

password = "user_input_password"
salt = bcrypt.gensalt(rounds=12)  # Cost factor 12
password_hash = bcrypt.hashpw(password.encode('utf-8'), salt)
```

**Security Considerations:**
- Bcrypt with cost factor 12 (industry standard)
- Salt generated automatically by bcrypt
- Password never stored in plaintext
- Password validation enforces complexity

### 7.5 Database Permissions

**File System Permissions:**

```powershell
# .private/ directory accessible only by Administrators and Service Account
$acl = Get-Acl ".private"
$acl.SetAccessRuleProtection($true, $false)  # Disable inheritance

# Add Administrators (Full Control)
$adminRule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    "BUILTIN\Administrators", "FullControl", "ContainerInherit,ObjectInherit", "None", "Allow"
)
$acl.AddAccessRule($adminRule)

# Add System (Full Control)
$systemRule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    "NT AUTHORITY\SYSTEM", "FullControl", "ContainerInherit,ObjectInherit", "None", "Allow"
)
$acl.AddAccessRule($systemRule)

# Add Service Account (if custom account used)
if ($ServiceAccount) {
    $serviceRule = New-Object System.Security.AccessControl.FileSystemAccessRule(
        $ServiceAccount, "Modify", "ContainerInherit,ObjectInherit", "None", "Allow"
    )
    $acl.AddAccessRule($serviceRule)
}

Set-Acl ".private" $acl
```

**Hidden Attribute:**
```powershell
(Get-Item ".private").Attributes += "Hidden"
```

### 7.6 Database Migration Strategy (Future)

**Version Tracking:**

Each database tracks its schema version:
```sql
SELECT MAX(version) FROM schema_version;
```

**Migration Process (Future Phases):**

```python
def migrate_database(db_path: Path, target_version: int):
    current_version = get_schema_version(db_path)
    
    for version in range(current_version + 1, target_version + 1):
        migration_sql = load_migration_script(f"migrate_{version}.sql")
        execute_sql(db_path, migration_sql)
        update_schema_version(db_path, version)
```

**Migration Scripts Naming:**
```
migrations/
├── accounts_migrate_002.sql
├── accounts_migrate_003.sql
├── audit_migrate_002.sql
└── ...
```

### 7.7 Error Recovery

**Database Creation Failures:**

| Failure | Cause | Recovery |
|---------|-------|----------|
| Permission denied | Insufficient rights | Re-run as Administrator |
| Disk full | No space | Free up space, retry |
| File locked | Another process | Stop service, retry |
| Schema error | Invalid SQL | Report bug, manual fix |
| Corruption | Disk error | Delete .private/, reinitialize |

**Recovery Script:**

```powershell
# Reset all databases (DESTRUCTIVE)
function Reset-Databases {
    param([switch]$Confirm)
    
    if (-not $Confirm) {
        $answer = Read-Host "This will DELETE all data. Type 'DELETE' to confirm"
        if ($answer -ne 'DELETE') {
            Write-Host "Aborted"
            return
        }
    }
    
    Stop-Service -Name "LANDashboard"
    Remove-Item ".private\*.db" -Force
    & .\init-database.ps1
    Start-Service -Name "LANDashboard"
}
```

---

## 8. Error Handling and Rollback Design

### 8.1 Error Categories

**Category 1: Pre-Flight Errors (Before Any Changes)**
- Insufficient privileges
- Unsupported Windows version
- Missing prerequisites (.NET)
- **Action:** Exit immediately, no rollback needed

**Category 2: User Input Errors**
- Invalid paths
- Files not found
- Weak passwords
- **Action:** Re-prompt, no rollback needed

**Category 3: File Operation Errors**
- Copy failures
- Permission denied
- Disk full
- **Action:** Abort, rollback partial installation

**Category 4: Configuration Errors**
- Invalid TOML syntax
- Path validation failures
- Port conflicts
- **Action:** Abort, rollback installation

**Category 5: Service Installation Errors**
- WinSW not found
- Service already exists
- Service won't start
- **Action:** Partial rollback (remove service, keep files for diagnostics)

**Category 6: Post-Install Errors**
- Verification failures
- Health check failures
- **Action:** Report only, no rollback (installation technically succeeded)

### 8.2 Rollback Strategy

**Rollback Decision Tree:**

```
Error occurred?
    │
    ├─ No files copied yet? ──► Exit (no rollback)
    │
    ├─ Files partially copied? ──► Delete installation directory
    │
    ├─ Service installed? ──► Uninstall service + delete files
    │
    ├─ Service running? ──► Stop + uninstall service + delete files
    │
    └─ Verification failed? ──► Log error, NO rollback
```

**Rollback Implementation:**

```powershell
function Invoke-Rollback {
    param(
        [string]$InstallPath,
        [string]$ServiceName,
        [string]$Reason
    )
    
    Write-Warning "Installation failed: $Reason"
    Write-Warning "Rolling back changes..."
    
    try {
        # Stop service if running
        $service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
        if ($service -and $service.Status -eq 'Running') {
            Write-Info "Stopping service..."
            Stop-Service -Name $ServiceName -Force
        }
        
        # Uninstall service if installed
        if ($service) {
            Write-Info "Uninstalling service..."
            $winsw = "$InstallPath\service\lan-dashboard-service.exe"
            if (Test-Path $winsw) {
                & $winsw uninstall
            }
        }
        
        # Remove firewall rules
        Write-Info "Removing firewall rules..."
        Remove-NetFirewallRule -DisplayName "LAN Dashboard*" -ErrorAction SilentlyContinue
        
        # Delete installation directory
        if (Test-Path $InstallPath) {
            Write-Info "Deleting installation directory..."
            Remove-Item -Path $InstallPath -Recurse -Force -ErrorAction Continue
        }
        
        # Remove shortcuts
        Remove-Item "$env:PUBLIC\Desktop\LAN Dashboard.lnk" -ErrorAction SilentlyContinue
        Remove-Item "$env:ProgramData\Microsoft\Windows\Start Menu\Programs\LAN Dashboard" -Recurse -ErrorAction SilentlyContinue
        
        Write-Success "Rollback complete"
        Write-Host ""
        Write-Host "Please resolve the error and try again."
        
    } catch {
        Write-Error "Rollback failed: $_"
        Write-Error "Manual cleanup may be required"
    }
}
```

### 8.3 Transaction-Like Behavior

**Pseudo-Transaction Pattern:**

```powershell
$rollbackActions = @()

try {
    # Action 1: Create directory
    New-Item -Path $InstallPath -ItemType Directory
    $rollbackActions += { Remove-Item $InstallPath -Recurse -Force }
    
    # Action 2: Copy files
    Copy-Item -Path "source\*" -Destination $InstallPath -Recurse
    # Rollback inherits from previous action
    
    # Action 3: Install service
    & $winsw install
    $rollbackActions += { & $winsw uninstall }
    
    # Action 4: Start service
    Start-Service -Name $ServiceName
    # No specific rollback (service uninstall covers this)
    
    # Success - clear rollback actions
    $rollbackActions = @()
    
} catch {
    Write-Error "Installation failed: $_"
    
    # Execute rollback actions in reverse order
    for ($i = $rollbackActions.Count - 1; $i -ge 0; $i--) {
        try {
            & $rollbackActions[$i]
        } catch {
            Write-Warning "Rollback action failed: $_"
        }
    }
    
    exit 1
}
```

### 8.4 Logging Strategy

**Installation Log File:**

Location: `$env:TEMP\lan-dashboard-install-{timestamp}.log`

**Log Format:**
```
[2026-12-11 14:30:00] [INFO] Starting installation
[2026-12-11 14:30:01] [INFO] Validated system requirements
[2026-12-11 14:30:02] [INFO] Creating directory: C:\Program Files\LAN Dashboard
[2026-12-11 14:30:05] [INFO] Copied 1,234 files (87.5 MB)
[2026-12-11 14:30:10] [INFO] Database initialization complete
[2026-12-11 14:30:12] [INFO] Service installed successfully
[2026-12-11 14:30:15] [INFO] Service started successfully
[2026-12-11 14:30:17] [INFO] Installation complete
```

**Error Logging:**
```
[2026-12-11 14:30:12] [ERROR] Service installation failed
[2026-12-11 14:30:12] [ERROR] Exception: Access denied
[2026-12-11 14:30:12] [INFO] Starting rollback...
[2026-12-11 14:30:13] [INFO] Deleted installation directory
[2026-12-11 14:30:13] [INFO] Rollback complete
```

**Log Preservation:**
- Logs kept even after successful installation
- User can review logs later for diagnostics
- Logs include full command output for debugging

### 8.5 Partial Installation Recovery

**Scenario:** User cancels installation mid-process (Ctrl+C)

**Handling:**
```powershell
# Trap Ctrl+C
trap {
    Write-Warning "Installation interrupted by user"
    $response = Read-Host "Rollback changes? (Y/N)"
    if ($response -eq 'Y') {
        Invoke-Rollback -InstallPath $InstallPath -ServiceName $SERVICE_NAME -Reason "User cancelled"
    } else {
        Write-Warning "Partial installation left in place. Run uninstall.ps1 to clean up."
    }
    exit 1
}
```

---

## 9. Update/Upgrade Strategy

### 9.1 Update Architecture

**Update Model:** In-Place Replacement

```
Detect existing installation
        ↓
Backup current installation
        ↓
Stop service
        ↓
Replace files (keep configuration and data)
        ↓
Migrate databases (if schema changed)
        ↓
Start service
        ↓
Verify functionality
```

### 9.2 Version Detection

**Check for Existing Installation:**

```powershell
function Get-InstalledVersion {
    $servicePath = "C:\Program Files\LAN Dashboard"
    
    if (-not (Test-Path $servicePath)) {
        return $null  # Not installed
    }
    
    # Check version from backend executable
    $exePath = "$servicePath\backend\dist\lan-dashboard\lan-dashboard.exe"
    if (Test-Path $exePath) {
        $version = (Get-Item $exePath).VersionInfo.FileVersion
        return $version
    }
    
    # Fallback: check config file for version
    $configPath = "$servicePath\backend\config.toml"
    if (Test-Path $configPath) {
        $config = Get-Content $configPath
        if ($config -match 'version\s*=\s*"([^"]+)"') {
            return $matches[1]
        }
    }
    
    return "unknown"
}
```

**Version Comparison:**

```powershell
$currentVersion = Get-InstalledVersion
$newVersion = "2.0.0"

if ($currentVersion -eq $null) {
    # Fresh installation
    & .\install.ps1
} elseif ($currentVersion -eq $newVersion) {
    Write-Host "Already up to date (v$newVersion)"
} elseif ($currentVersion -lt $newVersion) {
    # Upgrade
    & .\upgrade.ps1 -FromVersion $currentVersion -ToVersion $newVersion
} else {
    Write-Error "Downgrade not supported"
}
```

### 9.3 Upgrade Process

**upgrade.ps1 Script:**

```powershell
param(
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",
    [string]$FromVersion,
    [string]$ToVersion
)

# Step 1: Verify running as Administrator
if (-NOT ([Security.Principal.WindowsPrincipal]::IsInRole("Administrator"))) {
    Write-Error "Must run as Administrator"
    exit 1
}

# Step 2: Backup current installation
Write-Info "Creating backup..."
$backupPath = "$env:USERPROFILE\Documents\LAN Dashboard Backups\backup-$FromVersion-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
New-Item -Path $backupPath -ItemType Directory -Force
Copy-Item -Path "$InstallPath\backend\config.toml" -Destination "$backupPath\" -Force
Copy-Item -Path "$InstallPath\backend\.private" -Destination "$backupPath\" -Recurse -Force
Write-Success "Backup created: $backupPath"

# Step 3: Stop service
Write-Info "Stopping service..."
& "$InstallPath\service\stop-service.ps1"
Start-Sleep -Seconds 5

# Step 4: Replace files
Write-Info "Updating files..."

# Replace backend executable
Remove-Item "$InstallPath\backend\dist\lan-dashboard" -Recurse -Force
Copy-Item ".\backend\dist\lan-dashboard" -Destination "$InstallPath\backend\dist\" -Recurse -Force

# Replace frontend
Remove-Item "$InstallPath\frontend\dist" -Recurse -Force
Copy-Item ".\frontend\dist" -Destination "$InstallPath\frontend\" -Recurse -Force

# Update service scripts (keep service config intact)
Copy-Item ".\service\*.ps1" -Destination "$InstallPath\service\" -Force

# Update management scripts
Copy-Item ".\scripts\*.ps1" -Destination "$InstallPath\scripts\" -Force

# DO NOT replace:
# - config.toml (user configuration)
# - .private/ (databases)
# - documents/ (user data)
# - logs/ (historical logs)

# Step 5: Database migrations (if needed)
if (Test-Path ".\migrations\migrate_$FromVersion_to_$ToVersion.ps1") {
    Write-Info "Running database migrations..."
    & ".\migrations\migrate_$FromVersion_to_$ToVersion.ps1" -DatabasePath "$InstallPath\backend\.private"
}

# Step 6: Start service
Write-Info "Starting service..."
& "$InstallPath\service\start-service.ps1"
Start-Sleep -Seconds 10

# Step 7: Verify
Write-Info "Verifying installation..."
& "$InstallPath\scripts\verify-installation.ps1"

Write-Success "Upgrade complete: v$FromVersion → v$ToVersion"
Write-Host ""
Write-Host "Backup location: $backupPath"
Write-Host "If you encounter issues, run: .\rollback.ps1 -BackupPath '$backupPath'"
```

### 9.4 Database Migration

**Migration Scripts:**

```powershell
# migrations/migrate_1.0_to_2.0.ps1

param([string]$DatabasePath)

$databases = @(
    "$DatabasePath\accounts.db",
    "$DatabasePath\audit.db"
)

foreach ($db in $databases) {
    Write-Info "Migrating $db..."
    
    # Example migration: Add new column
    sqlite3.exe $db "ALTER TABLE users ADD COLUMN email TEXT;"
    
    # Update schema version
    sqlite3.exe $db "INSERT INTO schema_version (version) VALUES (2);"
}
```

**Migration Safety:**
- Always backup before migration
- Migrations are idempotent (can run multiple times)
- Schema version tracked to prevent duplicate migrations
- Each migration script is version-specific

### 9.5 Rollback After Failed Upgrade

**rollback.ps1 Script:**

```powershell
param([string]$BackupPath)

Write-Warning "Rolling back to previous version..."

# Stop service
& "C:\Program Files\LAN Dashboard\service\stop-service.ps1"

# Restore configuration
Copy-Item "$BackupPath\config.toml" -Destination "C:\Program Files\LAN Dashboard\backend\" -Force

# Restore databases
Remove-Item "C:\Program Files\LAN Dashboard\backend\.private" -Recurse -Force
Copy-Item "$BackupPath\.private" -Destination "C:\Program Files\LAN Dashboard\backend\" -Recurse -Force

# Note: Executables NOT rolled back (would need to keep old version)
# Recommend keeping previous version installer for true rollback

# Start service
& "C:\Program Files\LAN Dashboard\service\start-service.ps1"

Write-Success "Rollback complete"
```

### 9.6 Upgrade Compatibility Matrix

| From Version | To Version | Migration Required? | Breaking Changes? | Notes |
|--------------|------------|---------------------|-------------------|-------|
| 1.0 | 2.0 | Yes | No | Database schema changes |
| 2.0 | 2.1 | No | No | Minor update, no DB changes |
| 2.1 | 3.0 | Yes | Yes | Configuration format changed |

**Breaking Change Handling:**
- Document all breaking changes
- Provide migration guide
- Show warning before upgrade
- Require explicit confirmation

---

## 10. Uninstall Design

### 10.1 Uninstall Options

**Standard Uninstall (Keep Data):**
- Remove service
- Remove executables
- Remove firewall rules
- Remove shortcuts
- **Keep:** Configuration, databases, documents, logs

**Complete Uninstall (Remove All):**
- Everything in standard uninstall
- **Also remove:** Configuration, databases, documents, logs

### 10.2 Uninstall Process

**uninstall.ps1 Flow:**

```
Check Administrator privileges
        ↓
Confirm uninstallation
        ↓
Ask: Keep data or remove all?
        ↓
Stop service (if running)
        ↓
Uninstall service
        ↓
Remove firewall rules
        ↓
Remove shortcuts
        ↓
Optionally backup data to Documents
        ↓
Remove installation directory
        ↓
Display uninstall summary
```

### 10.3 Data Preservation

**Default Behavior:** Keep data

**Backup Before Removal:**

```powershell
if (-not $KeepData) {
    $confirm = Read-Host "This will DELETE all data including databases and documents. Type 'DELETE' to confirm"
    if ($confirm -ne 'DELETE') {
        Write-Host "Uninstall cancelled"
        exit 0
    }
    
    # Offer to backup first
    $backup = Read-Host "Create backup before removal? (Y/N)"
    if ($backup -eq 'Y') {
        $backupPath = "$env:USERPROFILE\Documents\LAN Dashboard Backups\final-backup-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        New-Item -Path $backupPath -ItemType Directory -Force
        Copy-Item -Path "$InstallPath\backend\config.toml" -Destination "$backupPath\" -Force
        Copy-Item -Path "$InstallPath\backend\.private" -Destination "$backupPath\" -Recurse -Force
        Copy-Item -Path "$InstallPath\backend\documents" -Destination "$backupPath\" -Recurse -Force
        Write-Success "Backup created: $backupPath"
    }
}
```

### 10.4 Clean Removal

**What Gets Removed:**

```powershell
# Service
& "$InstallPath\service\lan-dashboard-service.exe" uninstall

# Firewall rules
Remove-NetFirewallRule -DisplayName "LAN Dashboard*"

# Shortcuts
Remove-Item "$env:PUBLIC\Desktop\LAN Dashboard.lnk" -Force
Remove-Item "$env:ProgramData\Microsoft\Windows\Start Menu\Programs\LAN Dashboard" -Recurse -Force

# Installation directory
if ($KeepData) {
    # Remove everything except data
    Remove-Item "$InstallPath\backend\dist" -Recurse -Force
    Remove-Item "$InstallPath\frontend" -Recurse -Force
    Remove-Item "$InstallPath\service" -Recurse -Force
    Remove-Item "$InstallPath\scripts" -Recurse -Force
    # Keep: backend/config.toml, backend/.private, backend/documents, logs/
} else {
    # Remove everything
    Remove-Item $InstallPath -Recurse -Force
}

# Registry entries (if any were created)
Remove-Item "HKLM:\SOFTWARE\LAN Dashboard" -Recurse -Force -ErrorAction SilentlyContinue

# Environment variables (if any were set)
[Environment]::SetEnvironmentVariable("LAN_DASHBOARD_HOME", $null, "Machine")
```

### 10.5 Uninstall Verification

**Check for Leftovers:**

```powershell
function Test-CleanUninstall {
    $issues = @()
    
    # Check service
    if (Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue) {
        $issues += "Service still exists"
    }
    
    # Check firewall rules
    if (Get-NetFirewallRule -DisplayName "LAN Dashboard*" -ErrorAction SilentlyContinue) {
        $issues += "Firewall rules still exist"
    }
    
    # Check shortcuts
    if (Test-Path "$env:PUBLIC\Desktop\LAN Dashboard.lnk") {
        $issues += "Desktop shortcut still exists"
    }
    
    # Check installation directory (if complete removal)
    if (-not $KeepData -and (Test-Path $InstallPath)) {
        $issues += "Installation directory still exists"
    }
    
    if ($issues.Count -eq 0) {
        Write-Success "Uninstall verified - system clean"
    } else {
        Write-Warning "Uninstall issues detected:"
        $issues | ForEach-Object { Write-Warning "  - $_" }
    }
}
```

### 10.6 Reinstallation After Uninstall

**Fresh Installation:**
- Run install.ps1 normally
- Will create new databases
- Will prompt for new admin account

**Restoration from Backup:**
```powershell
# After fresh install, restore data
$backupPath = "$env:USERPROFILE\Documents\LAN Dashboard Backups\backup-20261211"

Stop-Service -Name "LANDashboard"
Copy-Item "$backupPath\config.toml" -Destination "C:\Program Files\LAN Dashboard\backend\" -Force
Copy-Item "$backupPath\.private" -Destination "C:\Program Files\LAN Dashboard\backend\" -Recurse -Force
Start-Service -Name "LANDashboard"
```

---

## 11. Security Design

### 11.1 Security Layers

**Defense in Depth:**

```
1. Network Layer
   ├─ Firewall rules (Windows Firewall)
   ├─ HTTPS only (no HTTP)
   └─ Local subnet only (not public)

2. Application Layer
   ├─ Session-based authentication
   ├─ HTTP-only secure cookies
   ├─ CSRF protection
   └─ Role-based access control (RBAC)

3. Data Layer
   ├─ Bcrypt password hashing
   ├─ DPAPI credential encryption
   ├─ AES-256-GCM backup encryption
   └─ Restricted file permissions

4. Audit Layer
   ├─ All identity events logged
   ├─ All data modifications logged
   └─ Secret redaction in logs
```

### 11.2 File System Security

**Directory Permissions:**

| Directory | Permissions | Rationale |
|-----------|-------------|-----------|
| Installation root | Administrators, Users (Read) | Public read for executables |
| backend/.private/ | Administrators, System, Service Account (Full) | Sensitive databases |
| backend/documents/ | Administrators, System, Service Account (Full) | User-uploaded files |
| backend/config.toml | Administrators (Full), Service Account (Read) | Contains paths, settings |
| logs/ | Administrators, System, Service Account (Full) | Service logs |
| service/ | Administrators (Full), Service Account (Read) | Service configuration |

**Permission Hardening Script:**

```powershell
function Set-SecurePermissions {
    param([string]$InstallPath)
    
    # .private/ - Restricted access
    $privatePath = "$InstallPath\backend\.private"
    $acl = Get-Acl $privatePath
    $acl.SetAccessRuleProtection($true, $false)  # Disable inheritance
    
    # Remove all inherited rules
    $acl.Access | ForEach-Object { $acl.RemoveAccessRule($_) }
    
    # Add explicit rules
    $adminRule = New-Object System.Security.AccessControl.FileSystemAccessRule(
        "BUILTIN\Administrators", "FullControl", "ContainerInherit,ObjectInherit", "None", "Allow"
    )
    $systemRule = New-Object System.Security.AccessControl.FileSystemAccessRule(
        "NT AUTHORITY\SYSTEM", "FullControl", "ContainerInherit,ObjectInherit", "None", "Allow"
    )
    
    $acl.AddAccessRule($adminRule)
    $acl.AddAccessRule($systemRule)
    
    Set-Acl $privatePath $acl
    
    # Hide directory
    (Get-Item $privatePath).Attributes += "Hidden"
}
```

### 11.3 Credential Management

**Password Security:**

1. **User Passwords (accounts.db):**
   - Hashed with bcrypt (cost factor 12)
   - Salted automatically by bcrypt
   - Never stored or logged in plaintext
   - Complexity requirements enforced

2. **Backup Password:**
   - Encrypted with Windows DPAPI
   - Tied to service account
   - Stored in environment variable (not config file)
   - Used for AES-256-GCM backup encryption

3. **MIS/LMIS Passwords (if encrypted databases):**
   - Via environment variables only
   - Never in config.toml
   - Consider DPAPI protection

**DPAPI Usage:**

```powershell
# Protect password
function Protect-Password {
    param([string]$PlainPassword)
    
    Add-Type -AssemblyName System.Security
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($PlainPassword)
    $protected = [System.Security.Cryptography.ProtectedData]::Protect(
        $bytes,
        $null,  # Optional entropy
        [System.Security.Cryptography.DataProtectionScope]::LocalMachine
    )
    return [Convert]::ToBase64String($protected)
}

# Unprotect password
function Unprotect-Password {
    param([string]$ProtectedPassword)
    
    Add-Type -AssemblyName System.Security
    $bytes = [Convert]::FromBase64String($ProtectedPassword)
    $unprotected = [System.Security.Cryptography.ProtectedData]::Unprotect(
        $bytes,
        $null,
        [System.Security.Cryptography.DataProtectionScope]::LocalMachine
    )
    return [System.Text.Encoding]::UTF8.GetString($unprotected)
}
```

**Limitation:** DPAPI credentials are machine-specific and user-specific. Not portable.

### 11.4 Network Security

**Firewall Configuration:**

```powershell
# Backend API - Private/Domain only
New-NetFirewallRule -DisplayName "LAN Dashboard Backend" `
                    -Direction Inbound `
                    -Protocol TCP `
                    -LocalPort 8000 `
                    -Action Allow `
                    -Profile Domain,Private `  # NOT Public
                    -RemoteAddress LocalSubnet  # Only local network

# Outreach HTTPS - Private/Domain only
New-NetFirewallRule -DisplayName "LAN Dashboard HTTPS" `
                    -Direction Inbound `
                    -Protocol TCP `
                    -LocalPort 3443 `
                    -Action Allow `
                    -Profile Domain,Private `
                    -RemoteAddress LocalSubnet
```

**TLS/HTTPS:**
- Self-signed certificate for development/testing
- Production should use proper CA-signed certificate
- TLS 1.2 minimum (configured in FastAPI)
- Strong cipher suites only

**Certificate Management:**

```toml
[server]
ssl_cert = "certs/server.crt"
ssl_key = "certs/server.key"
ssl_key_password = "${SSL_KEY_PASSWORD}"  # If key is encrypted
```

### 11.5 Audit Logging

**What Gets Logged:**

| Event Category | Examples | Logged To |
|----------------|----------|-----------|
| Authentication | Login, logout, failed login | audit.db |
| Authorization | Access denied, permission check | audit.db |
| User Management | Create user, delete user, role change | audit.db |
| Data Modification | Create/update/delete records | audit.db |
| Backup Operations | Backup created, restore performed | audit.db |
| Configuration Changes | Config reloaded, settings changed | audit.db + service logs |
| Security Events | Multiple failed logins, suspicious activity | audit.db + Windows Event Log |

**Audit Log Schema:**

```sql
CREATE TABLE audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL DEFAULT (datetime('now')),
    event_type TEXT NOT NULL,
    user_id INTEGER,
    username TEXT,
    ip_address TEXT,
    action TEXT NOT NULL,
    resource TEXT,
    details TEXT,  -- JSON
    result TEXT CHECK(result IN ('success', 'failure', 'denied')),
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

**Secret Redaction:**

```python
def redact_secrets(log_message: str) -> str:
    """Redact sensitive data from log messages"""
    patterns = [
        (r'password["\']?\s*[:=]\s*["\']([^"\']+)["\']', 'password=***REDACTED***'),
        (r'token["\']?\s*[:=]\s*["\']([^"\']+)["\']', 'token=***REDACTED***'),
        (r'secret["\']?\s*[:=]\s*["\']([^"\']+)["\']', 'secret=***REDACTED***'),
    ]
    
    for pattern, replacement in patterns:
        log_message = re.sub(pattern, replacement, log_message, flags=re.IGNORECASE)
    
    return log_message
```

### 11.6 Service Account Security

**Principle of Least Privilege:**

Custom service account should have ONLY:
- Read access to MIS/LMIS databases
- Read/write access to installation directory
- Read/write access to .private/ directory
- Network access on ports 8000, 3443
- Log on as a service right

**NOT needed:**
- Administrator privileges
- Access to other user directories
- Access to system directories
- Interactive logon rights
- Remote Desktop rights

**Security Checklist:**

- [ ] Service account password is strong (20+ chars, random)
- [ ] Password stored securely (not in plaintext anywhere)
- [ ] Account is not a member of Administrators group
- [ ] Account has explicit permissions (not inherited)
- [ ] Account is documented (name, purpose, owner)
- [ ] Account password rotation policy defined
- [ ] Account activity monitored in audit logs

### 11.7 Backup Security

**Encrypted Backups:**
- Algorithm: AES-256-GCM (authenticated encryption)
- Key derivation: Scrypt from backup password
- Password protected with DPAPI
- Archives cannot be decrypted without password

**Backup Storage:**
- Stored in .private/backups/ (restricted permissions)
- Filename includes timestamp (no sensitive data in filename)
- Old backups automatically deleted per retention policy
- Backups should be copied to separate storage (disaster recovery)

**Restore Security:**
- Requires backup password
- Requires administrator privileges (file permissions)
- Logged to audit trail
- Overwrites existing data (destructive)

---

## 12. Design Decisions Summary

### 12.1 Key Design Decisions

| # | Decision | Options Considered | Selected | Rationale | Owner Approval Needed? |
|---|----------|-------------------|----------|-----------|----------------------|
| 1 | Backend Packaging | (a) PyInstaller<br>(b) cx_Freeze<br>(c) Nuitka | **PyInstaller** | Mature, well-documented, Phase 1 proven | No (already proven) |
| 2 | Service Wrapper | (a) WinSW<br>(b) NSSM<br>(c) Custom .NET service | **WinSW** | Phase 1 proven, XML config, active project | No (Phase 1 decision) |
| 3 | Service Account | (a) Local System<br>(b) Custom account<br>(c) Domain account | **Local System (default)<br>Custom (production)** | Local System for ease; custom for security | No |
| 4 | ACE Driver Handling | (a) Auto-install<br>(b) Bundle installer<br>(c) Manual only | **(c) Manual only** | License compliance, Phase 1 requirement | **YES - Owner must confirm redistribution rights** |
| 5 | Installation Path | (a) Fixed path<br>(b) User-configurable | **(b) User-configurable** | Flexibility for different environments | No |
| 6 | Configuration Format | (a) TOML<br>(b) JSON<br>(c) INI<br>(d) XML | **(a) TOML** | Human-readable, comments, Phase 2 decision | No (already implemented) |
| 7 | Database Structure | (a) Single DB<br>(b) Multiple DBs | **(b) Multiple DBs** | Modularity, performance, Phase 3 decision | No (already implemented) |
| 8 | Update Strategy | (a) Full reinstall<br>(b) In-place update<br>(c) Side-by-side | **(b) In-place update** | Preserves data, familiar pattern | No |
| 9 | Uninstall Data | (a) Always keep<br>(b) Always remove<br>(c) Ask user | **(c) Ask user** | Flexibility, with safe default (keep) | No |
| 10 | Frontend Serving | (a) Separate web server<br>(b) Backend serves static | **(b) Backend serves** | Simpler deployment, one service | No |
| 11 | Installation UI | (a) PowerShell scripts<br>(b) GUI installer<br>(c) MSI package | **(a) PowerShell scripts** | Transparent, scriptable, automatable | No |
| 12 | Firewall Config | (a) Manual<br>(b) Auto-configure | **(b) Auto-configure** | Better user experience, fewer errors | No |
| 13 | Shortcuts | (a) Desktop only<br>(b) Start Menu only<br>(c) Both | **(c) Both** | User convenience, discoverability | No |
| 14 | Log Rotation | (a) Manual<br>(b) WinSW automatic<br>(c) Logrotate | **(b) WinSW automatic** | Built-in, reliable, no dependencies | No |
| 15 | Backup Password | (a) Plaintext in config<br>(b) DPAPI-protected<br>(c) External secret store | **(b) DPAPI-protected** | Windows-native, secure, no dependencies | No (Phase 9 decision) |

### 12.2 Decisions Requiring Owner Approval

**DECISION #4: ACE Driver Distribution**

**Question:** Can we include Microsoft 365 Access Runtime installer in deployment package?

**Current Status:** Phase 1 closure deferred this decision

**Options:**
1. **Include installer in package (requires license review)**
   - Pros: Offline installation possible, better user experience
   - Cons: Package size increases (~50 MB), license terms must allow redistribution
   - Action: Review Microsoft 365 Access Runtime license terms

2. **Provide download link only (current approach)**
   - Pros: No license concerns, smaller package
   - Cons: Requires internet, manual step, installation may fail

3. **Create offline deployment package separately**
   - Pros: Both options available
   - Cons: Two deployment packages to maintain

**Recommendation:** Option 2 (download link) until license review confirms redistribution rights

**Owner Decision Required:** YES - After reviewing Microsoft license terms

---

**DECISION #17: Code Signing**

**Question:** Should executables be code-signed?

**Context:** PyInstaller executables often trigger antivirus false positives

**Options:**
1. **Sign with code-signing certificate**
   - Pros: Reduces antivirus false positives, establishes trust, professional
   - Cons: Cost (~$300-500/year for certificate), setup complexity
   
2. **Do not sign**
   - Pros: No cost, simpler deployment
   - Cons: May be flagged by antivirus, less trust

**Recommendation:** Option 2 for Phase 10; Option 1 for production deployment

**Owner Decision Required:** YES - For production deployment

---

**DECISION #18: Remote Access**

**Question:** Should HTTPS be accessible from outside local network?

**Current Design:** Firewall rules allow only LocalSubnet

**Options:**
1. **Local network only (current)**
   - Pros: More secure, simpler setup
   - Cons: Remote access requires VPN
   
2. **Allow remote access with proper authentication**
   - Pros: Convenience for remote users
   - Cons: Increased attack surface, need proper TLS certificate

**Recommendation:** Option 1 (local only) with VPN for remote access

**Owner Decision Required:** YES - If remote access needed

---

### 12.3 Technical Debt and Limitations

**Known Limitations:**

1. **ACE Driver Service Use**
   - Status: Owner-accepted risk (Phase 1)
   - Impact: Microsoft does not fully support ACE in service context
   - Mitigation: Documented in all materials
   - Future: Consider alternative data access method if issues arise

2. **DPAPI Credential Portability**
   - Status: Inherent Windows limitation
   - Impact: Backup passwords not portable between machines/users
   - Mitigation: Document password reset procedure
   - Future: Consider external secret store (e.g., Azure Key Vault)

3. **PyInstaller Antivirus False Positives**
   - Status: Common issue with PyInstaller
   - Impact: May be flagged by some antivirus software
   - Mitigation: Document in troubleshooting guide, recommend code signing
   - Future: Code sign executables for production

4. **No Hot Configuration Reload**
   - Status: Design limitation
   - Impact: Service restart required for config changes
   - Mitigation: Document clearly, provide restart scripts
   - Future: Implement SIGHUP handler for config reload

5. **Single-Machine Deployment Only**
   - Status: Current scope
   - Impact: No load balancing, single point of failure
   - Mitigation: Regular backups, disaster recovery plan
   - Future: Consider multi-machine architecture if scaling needed

---

## 13. Open Questions

### 13.1 Questions for Owner

**Before UAT:**

1. **Installation Location:**
   - Prefer default (C:\Program Files\LAN Dashboard)?
   - Or custom location (e.g., D:\Applications)?
   - Should installer enforce specific location?

2. **Service Account:**
   - Use Local System for initial deployment?
   - Or create dedicated account immediately?
   - If dedicated account: local or domain?

3. **Testing Machines:**
   - Which Windows versions to test? (Windows 10, 11, Server 2019, Server 2022?)
   - How many machines for clean installation testing? (Minimum 2 required)
   - Virtual machines acceptable or physical hardware required?

4. **Backup Schedule:**
   - Keep default 5:00 PM daily backup?
   - Or adjust to different time/frequency?
   - Retention: 90 days acceptable?

5. **Code Signing:**
   - Proceed with unsigned executables for testing?
   - Budget available for code-signing certificate (~$400/year)?
   - Organization name for certificate?

6. **Remote Access:**
   - Dashboard accessible only from local network?
   - Or need remote access (requires proper TLS cert)?
   - If remote: VPN or direct internet access?

7. **ACE Driver:**
   - Wait for license review to include installer?
   - Or proceed with manual installation instructions only?
   - Timeline for license review?

8. **Documentation:**
   - Current 12+ documents sufficient?
   - Need additional training materials?
   - Need video tutorials?

**After UAT:**

9. **Production Deployment:**
   - Phased rollout (pilot first) or full deployment?
   - Deployment timeline?
   - Support plan during deployment?

10. **Post-Deployment:**
    - Monitoring requirements?
    - Backup verification frequency?
    - Update/patch schedule?

### 13.2 Technical Questions

**For Implementation:**

1. **WinSW Download:**
   - Include in repository or document download separately?
   - Which version? (v2.12.0 tested, v3.x available)

2. **Frontend Environment Variables:**
   - Build-time API endpoint configuration?
   - Or auto-detect based on hostname?

3. **Installation Logging:**
   - Current temp directory acceptable?
   - Or prefer installation directory?
   - Log retention policy?

4. **Error Reporting:**
   - Current console output sufficient?
   - Or need Windows Event Log integration?
   - Or email alerts for critical errors?

5. **Performance Monitoring:**
   - Built-in health endpoint sufficient?
   - Or need integration with monitoring tools (Nagios, Zabbix, etc.)?

### 13.3 Testing Questions

1. **Clean Machine Preparation:**
   - Create new VMs from scratch?
   - Or use existing clean snapshots?
   - Snapshot before each test for repeatability?

2. **Test Scenarios:**
   - Standard installation sufficient?
   - Or also test custom paths, different accounts, etc.?
   - Test upgrade path? (would require installing v1.0 first)

3. **Acceptance Criteria:**
   - 2 successful installations sufficient?
   - Or need more comprehensive testing?
   - Define specific UAT checklist?

---

## Appendices

### Appendix A: File Sizes Reference

| Component | Uncompressed | Compressed | Notes |
|-----------|--------------|------------|-------|
| Backend .exe | 50-100 MB | N/A | PyInstaller bundle |
| Frontend assets | ~1 MB | ~320 KB | Gzip compression |
| WinSW | ~1 MB | N/A | Download separately |
| Scripts | ~50 KB | ~15 KB | PowerShell |
| Documentation | ~500 KB | ~150 KB | Markdown |
| **Total Package** | **~55-105 MB** | **~52-102 MB** | Minimal benefit from compression |

### Appendix B: Port Reference

| Port | Protocol | Purpose | Firewall Profile |
|------|----------|---------|------------------|
| 8000 | HTTPS | Backend API | Domain, Private |
| 3443 | HTTPS | Outreach phone sync | Domain, Private |

### Appendix C: Service Recovery Actions

| Failure | Delay | Action |
|---------|-------|--------|
| First | 1 minute | Restart service |
| Second | 2 minutes | Restart service |
| Third | 5 minutes | Restart service |
| Fourth+ | None | Manual intervention required |

**Reset Period:** 1 day (24 hours without failure resets counter)

### Appendix D: Database Schema Versions

| Database | Current Version | Last Updated | Migration Required? |
|----------|----------------|--------------|---------------------|
| accounts.db | 1 | Phase 3 | No |
| audit.db | 1 | Phase 3 | No |
| supervision.db | 1 | Phase 7 | No |
| outreach.db | 1 | Phase 8 | No |
| backup_catalog.db | 1 | Phase 9 | No |
| backup_jobs.db | 1 | Phase 9 | No |

### Appendix E: Security Checklist

Pre-Deployment Security Review:

- [ ] All passwords stored as bcrypt hashes
- [ ] No plaintext credentials in configuration
- [ ] DPAPI used for backup password
- [ ] File permissions restricted on .private/
- [ ] Firewall rules configured (not Public profile)
- [ ] HTTPS enabled with valid certificate
- [ ] Service account follows least privilege
- [ ] Audit logging enabled
- [ ] Secret redaction in logs verified
- [ ] Session timeout configured (1 hour)
- [ ] Backup encryption enabled (AES-256-GCM)
- [ ] No sensitive data in log files
- [ ] Administrator manual reviewed
- [ ] Troubleshooting guide includes security notes
- [ ] ACE driver limitation documented

---

## Document Control

**Document Version:** 1.0  
**Created:** December 2026  
**Last Updated:** December 2026  
**Status:** Complete - Awaiting Owner Review  
**Next Review:** After Phase 10 UAT

**Approvals Required:**
- [ ] Owner review and approval
- [ ] ACE driver redistribution decision (#4)
- [ ] Code signing decision (#17)
- [ ] Remote access decision (#18)

**Related Documents:**
- PHASE_10_REQUIREMENTS.md
- PHASE_10_DELIVERABLES_REVIEW.md
- INSTALLATION_GUIDE.md
- ADMINISTRATOR_MANUAL.md
- CONFIGURATION_REFERENCE.md
- SERVICE_CONFIGURATION.md
- PHASE_1_CLOSURE.md

---

**END OF SYSTEM DESIGN DOCUMENT**