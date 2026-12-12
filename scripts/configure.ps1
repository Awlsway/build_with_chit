<#
.SYNOPSIS
    LAN Dashboard Configuration Wizard
.DESCRIPTION
    Interactive wizard to configure the LAN Dashboard application.
.PARAMETER InstallPath
    Installation directory (default: C:\Program Files\LAN Dashboard)
.PARAMETER NonInteractive
    Use default values without prompting
.EXAMPLE
    .\configure.ps1
.EXAMPLE
    .\configure.ps1 -InstallPath "D:\Applications\LAN Dashboard"
#>

param(
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",
    [switch]$NonInteractive
)

$ErrorActionPreference = "Stop"

# Color output functions
function Write-Success { param([string]$Message) Write-Host "✓ $Message" -ForegroundColor Green }
function Write-Info { param([string]$Message) Write-Host "ℹ $Message" -ForegroundColor Cyan }
function Write-Warning { param([string]$Message) Write-Host "⚠ $Message" -ForegroundColor Yellow }
function Write-Failure { param([string]$Message) Write-Host "✗ $Message" -ForegroundColor Red }

function Read-HostDefault {
    param(
        [string]$Prompt,
        [string]$Default
    )
    $value = Read-Host "$Prompt (default: $Default)"
    if ([string]::IsNullOrWhiteSpace($value)) {
        return $Default
    }
    return $value
}

function Test-FilePath {
    param([string]$Path, [string]$Description)

    if ([string]::IsNullOrWhiteSpace($Path)) {
        return $false
    }

    if (Test-Path $Path) {
        Write-Success "$Description found: $Path"
        return $true
    } else {
        Write-Warning "$Description not found: $Path"
        return $false
    }
}

# Banner
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "    LAN Dashboard Configuration Wizard" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# Validate installation
if (-not (Test-Path $InstallPath)) {
    Write-Failure "Installation not found at: $InstallPath"
    exit 1
}

$configPath = Join-Path $InstallPath "backend\config.toml"
if (-not (Test-Path $configPath)) {
    Write-Failure "Configuration file not found: $configPath"
    exit 1
}

Write-Info "Configuration file: $configPath"
Write-Host ""

# Backup existing configuration
$backupPath = "$configPath.backup." + (Get-Date -Format "yyyyMMdd-HHmmss")
Copy-Item $configPath $backupPath
Write-Info "Backup created: $backupPath"
Write-Host ""

# Configuration sections
$config = @{}

# Read current configuration
Write-Info "Reading current configuration..."
$currentConfig = Get-Content $configPath -Raw

# Parse TOML (simple key=value parsing for our purposes)
$currentConfig -split "`n" | ForEach-Object {
    if ($_ -match '^\s*(\w+)\s*=\s*(.+)$') {
        $key = $matches[1].Trim()
        $value = $matches[2].Trim().Trim('"')
        $config[$key] = $value
    }
}

# Interactive configuration
if (-not $NonInteractive) {
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host "  Application Settings" -ForegroundColor Yellow
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host ""

    # Reporting year
    $reportingYear = Read-HostDefault "Reporting year for calculations" $config['reporting_year']
    $config['reporting_year'] = $reportingYear

    # Data adapter
    Write-Host ""
    Write-Host "Data Access Adapter:" -ForegroundColor Yellow
    Write-Host "  1. ado-ace16 (Production - Recommended)"
    Write-Host "  2. pyodbc-diagnostic-only (Troubleshooting only)"
    $adapterChoice = Read-Host "Select adapter (1-2, default: 1)"
    if ($adapterChoice -eq "2") {
        $config['adapter'] = "pyodbc-diagnostic-only"
    } else {
        $config['adapter'] = "ado-ace16"
    }

    # MIS/LMIS database paths
    Write-Host ""
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host "  Source Database Paths" -ForegroundColor Yellow
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Enter full paths to your MIS and LMIS Access database files (.accdb or .mdb)"
    Write-Host ""

    # MIS path
    $misPath = Read-HostDefault "MIS database path" $config['mis_path']
    while (-not (Test-FilePath $misPath "MIS database")) {
        $retry = Read-Host "File not found. Enter correct path or 'skip' to configure later"
        if ($retry -eq 'skip') {
            Write-Warning "MIS path will need to be configured before first use"
            break
        }
        $misPath = $retry
    }
    $config['mis_path'] = $misPath.Replace('\', '/')

    # LMIS path
    $lmisPath = Read-HostDefault "LMIS database path" $config['lmis_path']
    while (-not (Test-FilePath $lmisPath "LMIS database")) {
        $retry = Read-Host "File not found. Enter correct path or 'skip' to configure later"
        if ($retry -eq 'skip') {
            Write-Warning "LMIS path will need to be configured before first use"
            break
        }
        $lmisPath = $retry
    }
    $config['lmis_path'] = $lmisPath.Replace('\', '/')

    # Server settings
    Write-Host ""
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host "  Server Configuration" -ForegroundColor Yellow
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host ""

    $host_ip = Read-HostDefault "Server host (use 0.0.0.0 to allow external access)" $config['host']
    $config['host'] = $host_ip

    $port = Read-HostDefault "Server port" $config['port']
    $config['port'] = $port

    # Security settings
    Write-Host ""
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host "  Security Settings" -ForegroundColor Yellow
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host ""

    $sessionTimeout = Read-HostDefault "Session timeout (seconds)" $config['session_timeout']
    $config['session_timeout'] = $sessionTimeout

    # Backup settings
    Write-Host ""
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host "  Backup Configuration" -ForegroundColor Yellow
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host ""

    Write-Host "Backup schedule:"
    Write-Host "  1. Daily at 5:00 PM (default)"
    Write-Host "  2. Daily at custom time"
    Write-Host "  3. Manual only (no automatic backups)"
    $backupChoice = Read-Host "Select option (1-3, default: 1)"

    # Note: Backup schedule is configured in the backend, not in config.toml
    # This would require additional implementation in the backend
    if ($backupChoice -eq "2") {
        $backupTime = Read-Host "Enter backup time (HH:MM format, 24-hour)"
        Write-Info "Note: Custom backup schedule requires backend configuration"
        Write-Host "Create a backup job using the admin interface after installation"
    } elseif ($backupChoice -eq "3") {
        Write-Info "Automatic backups disabled. Use manual backup triggers only."
    }

    # Logging
    Write-Host ""
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host "  Logging Configuration" -ForegroundColor Yellow
    Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
    Write-Host ""

    Write-Host "Log level:"
    Write-Host "  1. INFO (default)"
    Write-Host "  2. DEBUG (verbose)"
    Write-Host "  3. WARNING (errors and warnings only)"
    Write-Host "  4. ERROR (errors only)"
    $logChoice = Read-Host "Select log level (1-4, default: 1)"

    switch ($logChoice) {
        "2" { $config['level'] = "DEBUG" }
        "3" { $config['level'] = "WARNING" }
        "4" { $config['level'] = "ERROR" }
        default { $config['level'] = "INFO" }
    }
}

# Generate new config.toml
Write-Host ""
Write-Info "Generating configuration file..."

$privateDir = (Join-Path $InstallPath ".private").Replace('\', '/')
$docsDir = (Join-Path $InstallPath ".private\documents").Replace('\', '/')
$logsDir = (Join-Path $InstallPath "logs").Replace('\', '/')

$newConfig = @"
# LAN Dashboard Configuration
# Generated by configuration wizard: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")

[app]
# Reporting year for calculations
reporting_year = $($config['reporting_year'])

# Data access adapter
# Options: "ado-ace16" (production), "pyodbc-diagnostic-only" (troubleshooting)
adapter = "$($config['adapter'])"

[source]
# MIS and LMIS database paths
mis_path = "$($config['mis_path'])"
lmis_path = "$($config['lmis_path'])"

# Passwords: Use environment variables LAN_MIS_PASSWORD and LAN_LMIS_PASSWORD
# DO NOT put passwords in this file

[server]
# Server configuration
host = "$($config['host'])"
port = $($config['port'])

# Security settings
session_timeout = $($config['session_timeout'])  # seconds
session_renewal_throttle = 300  # 5 minutes

[storage]
# Application state storage
state_root = "$privateDir"

# Databases
accounts_db = "$privateDir/accounts.db"
audit_db = "$privateDir/audit.db"
supervision_db = "$privateDir/supervision.db"
outreach_db = "$privateDir/outreach.db"
backup_catalog_db = "$privateDir/backup-catalog.db"
backup_jobs_db = "$privateDir/backup-jobs.db"

# Document storage
documents_root = "$docsDir"
documents_db = "$docsDir/metadata.db"

# Backup storage
backup_root = "$privateDir/backups"

[logging]
# Logging configuration
level = "$($config['level'])"
log_dir = "$logsDir"

# Secret redaction (for security)
redact_secrets = true
"@

# Write configuration
$newConfig | Out-File -FilePath $configPath -Encoding UTF8
Write-Success "Configuration file updated"

# Environment variables reminder
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
Write-Host "  Environment Variables (Required)" -ForegroundColor Yellow
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Yellow
Write-Host ""
Write-Host "Database passwords must be set as environment variables:" -ForegroundColor Cyan
Write-Host ""
Write-Host "  LAN_MIS_PASSWORD    - Password for MIS database"
Write-Host "  LAN_LMIS_PASSWORD   - Password for LMIS database"
Write-Host ""
Write-Host "To set environment variables for the service:" -ForegroundColor Yellow
Write-Host ""
Write-Host "  1. Open System Properties > Advanced > Environment Variables"
Write-Host "  2. Add System Variables (not User Variables):"
Write-Host "     Variable: LAN_MIS_PASSWORD"
Write-Host "     Value: (your MIS database password)"
Write-Host ""
Write-Host "     Variable: LAN_LMIS_PASSWORD"
Write-Host "     Value: (your LMIS database password)"
Write-Host ""
Write-Host "  3. Restart the LAN Dashboard service after setting variables:"
Write-Host "     Restart-Service LANDashboard"
Write-Host ""

# Configuration summary
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host "  Configuration Complete!" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host ""
Write-Host "Configuration saved to: $configPath" -ForegroundColor Cyan
Write-Host "Backup saved to: $backupPath" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "  1. Set environment variables (LAN_MIS_PASSWORD, LAN_LMIS_PASSWORD)"
Write-Host "  2. Restart the service: Restart-Service LANDashboard"
Write-Host "  3. Verify installation: & '$InstallPath\scripts\verify-installation.ps1'"
Write-Host "  4. Access the dashboard: http://localhost:$($config['port'])"
Write-Host ""

exit 0
