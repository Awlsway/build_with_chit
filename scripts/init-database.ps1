<#
.SYNOPSIS
    LAN Dashboard Database Initialization Script
.DESCRIPTION
    Creates and initializes all SQLite databases required by the LAN Dashboard application.
.PARAMETER InstallPath
    Installation directory (default: C:\Program Files\LAN Dashboard)
.PARAMETER FirstAdminOnly
    Only run first admin setup (skip database creation)
.PARAMETER NoFirstAdmin
    Skip first admin setup (only create databases)
.EXAMPLE
    .\init-database.ps1
.EXAMPLE
    .\init-database.ps1 -InstallPath "D:\Applications\LAN Dashboard"
.EXAMPLE
    .\init-database.ps1 -FirstAdminOnly
#>

param(
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",
    [switch]$FirstAdminOnly,
    [switch]$NoFirstAdmin
)

$ErrorActionPreference = "Stop"

# Color output functions
function Write-Success { param([string]$Message) Write-Host "✓ $Message" -ForegroundColor Green }
function Write-Info { param([string]$Message) Write-Host "ℹ $Message" -ForegroundColor Cyan }
function Write-Warning { param([string]$Message) Write-Host "⚠ $Message" -ForegroundColor Yellow }
function Write-Failure { param([string]$Message) Write-Host "✗ $Message" -ForegroundColor Red }

Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "    LAN Dashboard Database Initialization" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# Validate installation path
if (-not (Test-Path $InstallPath)) {
    Write-Failure "Installation path not found: $InstallPath"
    exit 1
}

$privateDir = Join-Path $InstallPath ".private"
if (-not (Test-Path $privateDir)) {
    Write-Info "Creating .private directory..."
    New-Item -ItemType Directory -Path $privateDir -Force | Out-Null
}

# Find Python or backend executable
$backendExe = Join-Path $InstallPath "backend\lan-dashboard-backend.exe"
$pythonExe = $null

if (Test-Path $backendExe) {
    Write-Info "Using backend executable: $backendExe"
} else {
    # Try to find Python
    $pythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $pythonExe) {
        $pythonExe = (Get-Command python3 -ErrorAction SilentlyContinue).Source
    }

    if (-not $pythonExe) {
        Write-Failure "Neither backend executable nor Python found"
        Write-Host "Please ensure the application is built or Python is installed"
        exit 1
    }
    Write-Info "Using Python: $pythonExe"
}

# Database schemas
$databases = @{
    "accounts.db" = @"
-- Accounts database schema (Phase 3)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    permissions TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    created_by TEXT,
    modified_at TEXT,
    modified_by TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    last_activity TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    ip_address TEXT,
    user_agent TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS first_admin_setup (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    is_complete INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT,
    admin_username TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires ON sessions(expires_at);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
"@

    "audit.db" = @"
-- Audit log database schema (Phase 3)
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    event_type TEXT NOT NULL,
    actor_id INTEGER,
    actor_username TEXT,
    target_type TEXT,
    target_id TEXT,
    action TEXT NOT NULL,
    result TEXT NOT NULL,
    details TEXT,
    ip_address TEXT,
    user_agent TEXT
);

CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_event_type ON audit_log(event_type);
CREATE INDEX IF NOT EXISTS idx_audit_actor ON audit_log(actor_id);
"@

    "supervision.db" = @"
-- Supervision database schema (Phase 7)
CREATE TABLE IF NOT EXISTS supervision_visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    facility_code TEXT NOT NULL,
    visit_date TEXT NOT NULL,
    supervisor_name TEXT NOT NULL,
    visit_type TEXT NOT NULL,
    findings TEXT,
    recommendations TEXT,
    follow_up_required INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    created_by TEXT NOT NULL,
    modified_at TEXT,
    modified_by TEXT
);

CREATE TABLE IF NOT EXISTS supervision_actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER NOT NULL,
    action_description TEXT NOT NULL,
    due_date TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    completed_at TEXT,
    notes TEXT,
    FOREIGN KEY (visit_id) REFERENCES supervision_visits(id)
);

CREATE INDEX IF NOT EXISTS idx_supervision_facility ON supervision_visits(facility_code);
CREATE INDEX IF NOT EXISTS idx_supervision_date ON supervision_visits(visit_date);
"@

    "outreach.db" = @"
-- Outreach database schema (Phase 8)
CREATE TABLE IF NOT EXISTS outreach_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_date TEXT NOT NULL,
    facility_code TEXT NOT NULL,
    outreach_type TEXT NOT NULL,
    team_members TEXT NOT NULL,
    location TEXT NOT NULL,
    services_provided TEXT,
    beneficiaries_reached INTEGER,
    notes TEXT,
    created_at TEXT NOT NULL,
    created_by TEXT NOT NULL,
    modified_at TEXT,
    modified_by TEXT
);

CREATE TABLE IF NOT EXISTS outreach_services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    service_type TEXT NOT NULL,
    male_count INTEGER DEFAULT 0,
    female_count INTEGER DEFAULT 0,
    child_count INTEGER DEFAULT 0,
    notes TEXT,
    FOREIGN KEY (session_id) REFERENCES outreach_sessions(id)
);

CREATE TABLE IF NOT EXISTS phone_devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT UNIQUE NOT NULL,
    device_name TEXT NOT NULL,
    credential_hash TEXT NOT NULL,
    last_sync TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    created_by TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_outreach_date ON outreach_sessions(session_date);
CREATE INDEX IF NOT EXISTS idx_outreach_facility ON outreach_sessions(facility_code);
CREATE INDEX IF NOT EXISTS idx_phone_devices_device_id ON phone_devices(device_id);
"@

    "backup-catalog.db" = @"
-- Backup catalog database schema (Phase 9)
CREATE TABLE IF NOT EXISTS backup_catalog (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    backup_id TEXT UNIQUE NOT NULL,
    created_at TEXT NOT NULL,
    backup_type TEXT NOT NULL,
    status TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    checksum_sha256 TEXT NOT NULL,
    is_encrypted INTEGER NOT NULL,
    scope TEXT NOT NULL,
    metadata TEXT,
    completed_at TEXT,
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_backup_created ON backup_catalog(created_at);
CREATE INDEX IF NOT EXISTS idx_backup_type ON backup_catalog(backup_type);
CREATE INDEX IF NOT EXISTS idx_backup_status ON backup_catalog(status);
"@

    "backup-jobs.db" = @"
-- Backup jobs database schema (Phase 9)
CREATE TABLE IF NOT EXISTS backup_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT UNIQUE NOT NULL,
    schedule_type TEXT NOT NULL,
    schedule_time TEXT,
    last_run TEXT,
    next_run TEXT,
    is_enabled INTEGER NOT NULL DEFAULT 1,
    backup_scope TEXT NOT NULL,
    retention_days INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    modified_at TEXT
);

CREATE TABLE IF NOT EXISTS backup_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL,
    backup_id TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    status TEXT NOT NULL,
    error_message TEXT,
    FOREIGN KEY (backup_id) REFERENCES backup_catalog(backup_id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_next_run ON backup_jobs(next_run);
CREATE INDEX IF NOT EXISTS idx_history_job ON backup_history(job_id);
"@
}

# Create databases
if (-not $FirstAdminOnly) {
    Write-Info "Creating databases..."

    foreach ($dbName in $databases.Keys) {
        $dbPath = Join-Path $privateDir $dbName

        if (Test-Path $dbPath) {
            Write-Warning "Database already exists: $dbName"
            continue
        }

        $schema = $databases[$dbName]
        $tempSqlFile = Join-Path $env:TEMP "$dbName.sql"
        $schema | Out-File -FilePath $tempSqlFile -Encoding UTF8

        # Use sqlite3 if available
        $sqlite = (Get-Command sqlite3 -ErrorAction SilentlyContinue).Source
        if ($sqlite) {
            & $sqlite $dbPath ".read $tempSqlFile"
            if ($LASTEXITCODE -eq 0) {
                Write-Success "Created: $dbName"
            } else {
                Write-Failure "Failed to create: $dbName"
                Remove-Item $tempSqlFile -ErrorAction SilentlyContinue
                exit 1
            }
        } else {
            # Fallback: Create empty database and hope the backend initializes it
            New-Item -ItemType File -Path $dbPath -Force | Out-Null
            Write-Warning "Created empty database: $dbName (sqlite3 not found, schema will be initialized on first run)"
        }

        Remove-Item $tempSqlFile -ErrorAction SilentlyContinue
    }

    Write-Success "All databases initialized"
}

# First admin setup
if (-not $NoFirstAdmin) {
    Write-Host ""
    Write-Info "First Admin Setup"
    Write-Host ""
    Write-Host "The LAN Dashboard requires at least one administrator account."
    Write-Host "This account will have full system access and can create additional users."
    Write-Host ""

    $username = Read-Host "Enter admin username"
    if ([string]::IsNullOrWhiteSpace($username)) {
        Write-Failure "Username cannot be empty"
        exit 1
    }

    $displayName = Read-Host "Enter admin display name (or press Enter to use username)"
    if ([string]::IsNullOrWhiteSpace($displayName)) {
        $displayName = $username
    }

    # Password input (secure)
    $password = Read-Host "Enter admin password" -AsSecureString
    $passwordConfirm = Read-Host "Confirm password" -AsSecureString

    # Convert SecureString to plain text for comparison
    $pwd1 = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($password))
    $pwd2 = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($passwordConfirm))

    if ($pwd1 -ne $pwd2) {
        Write-Failure "Passwords do not match"
        exit 1
    }

    if ($pwd1.Length -lt 8) {
        Write-Failure "Password must be at least 8 characters"
        exit 1
    }

    # Create first admin using backend API or direct database insert
    Write-Info "Creating admin account..."

    # For now, provide instructions - actual implementation requires backend to be running
    # or direct bcrypt hashing which is not available in PowerShell without external modules
    Write-Host ""
    Write-Warning "First admin creation requires the backend service to be running."
    Write-Host ""
    Write-Host "Please follow these steps:" -ForegroundColor Yellow
    Write-Host "  1. Start the LAN Dashboard service: Start-Service LANDashboard"
    Write-Host "  2. Navigate to: http://localhost:8000/setup"
    Write-Host "  3. Complete the first admin setup wizard"
    Write-Host "  4. Use the credentials you entered above:"
    Write-Host "     Username: $username"
    Write-Host "     Display Name: $displayName"
    Write-Host ""
    Write-Info "Alternatively, the backend will prompt for first admin setup on first access."
}

Write-Host ""
Write-Success "Database initialization complete"
Write-Host ""

exit 0
