<#
.SYNOPSIS
    Initialize LAN Dashboard databases for fresh installation

.DESCRIPTION
    Creates all required SQLite databases with correct schemas by calling
    the Python database initialization module. This script uses the actual
    initialization functions from the application code, ensuring schema
    consistency.

    Phase 10 WP-10E: Database Initialization

.PARAMETER InstallPath
    Installation directory (default: C:\Program Files\LAN Dashboard)

.PARAMETER PrivateDir
    Custom .private directory path (default: <InstallPath>\.private)

.PARAMETER DocumentsDir
    Custom documents directory path (default: <PrivateDir>\documents)

.PARAMETER Verify
    Verify databases after creation

.EXAMPLE
    .\init-databases.ps1
    Initialize databases in default location

.EXAMPLE
    .\init-databases.ps1 -InstallPath "D:\LAN2"
    Initialize databases in development location

.EXAMPLE
    .\init-databases.ps1 -Verify
    Initialize and verify databases

.NOTES
    This script requires Python and the backend application to be available.
    Safe to run multiple times (idempotent).
#>

param(
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",
    [string]$PrivateDir = "",
    [string]$DocumentsDir = "",
    [switch]$Verify
)

$ErrorActionPreference = "Stop"

# Color output functions
function Write-Success {
    param([string]$Message)
    Write-Host "✓ $Message" -ForegroundColor Green
}

function Write-Info {
    param([string]$Message)
    Write-Host "ℹ $Message" -ForegroundColor Cyan
}

function Write-Warning {
    param([string]$Message)
    Write-Host "⚠ $Message" -ForegroundColor Yellow
}

function Write-Failure {
    param([string]$Message)
    Write-Host "✗ $Message" -ForegroundColor Red
}

function Write-Header {
    param([string]$Message)
    Write-Host ""
    Write-Host ("=" * 60) -ForegroundColor Cyan
    Write-Host "  $Message" -ForegroundColor Cyan
    Write-Host ("=" * 60) -ForegroundColor Cyan
    Write-Host ""
}

# Main script
Write-Header "LAN Dashboard - Database Initialization"

# Validate installation path
if (-not (Test-Path $InstallPath)) {
    Write-Failure "Installation path not found: $InstallPath"
    Write-Info "Please ensure the application is installed or specify the correct path"
    exit 1
}

Write-Info "Installation path: $InstallPath"

# Determine private directory
if ([string]::IsNullOrWhiteSpace($PrivateDir)) {
    $PrivateDir = Join-Path $InstallPath ".private"
}

Write-Info "Private directory: $PrivateDir"

# Determine documents directory
if ([string]::IsNullOrWhiteSpace($DocumentsDir)) {
    $DocumentsDir = Join-Path $PrivateDir "documents"
}

Write-Info "Documents directory: $DocumentsDir"

# Create .private directory if it doesn't exist
if (-not (Test-Path $PrivateDir)) {
    Write-Info "Creating .private directory..."
    New-Item -ItemType Directory -Path $PrivateDir -Force | Out-Null
    Write-Success "Directory created"
}

# Find Python executable
Write-Host ""
Write-Info "Locating Python..."

$pythonExe = $null

# Try to find Python in various locations
$pythonCandidates = @(
    "python",
    "python3",
    "py"
)

foreach ($candidate in $pythonCandidates) {
    $found = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($found) {
        $pythonExe = $found.Source
        Write-Success "Found Python: $pythonExe"
        break
    }
}

if (-not $pythonExe) {
    Write-Failure "Python not found"
    Write-Host "Please ensure Python 3.8+ is installed and available in PATH"
    exit 1
}

# Verify Python version
$pythonVersion = & $pythonExe --version 2>&1
Write-Info "Python version: $pythonVersion"

# Find backend directory
$backendDir = Join-Path $InstallPath "backend"
if (-not (Test-Path $backendDir)) {
    Write-Failure "Backend directory not found: $backendDir"
    exit 1
}

Write-Info "Backend directory: $backendDir"

# Check if database_init module exists
$dbInitModule = Join-Path $backendDir "app\setup\database_init.py"
if (-not (Test-Path $dbInitModule)) {
    Write-Failure "Database initialization module not found: $dbInitModule"
    Write-Info "Please ensure the application is properly installed"
    exit 1
}

Write-Success "Database initialization module found"

# Run database initialization
Write-Host ""
Write-Header "Initializing Databases"

try {
    # Set PYTHONPATH to backend directory
    $env:PYTHONPATH = $backendDir

    # Build command arguments
    $args = @(
        "-m", "app.setup.database_init",
        $PrivateDir
    )

    if (-not [string]::IsNullOrWhiteSpace($DocumentsDir)) {
        $args += $DocumentsDir
    }

    Write-Info "Running: $pythonExe $($args -join ' ')"
    Write-Host ""

    # Run Python initialization
    & $pythonExe @args

    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Write-Failure "Database initialization failed with exit code: $LASTEXITCODE"
        exit $LASTEXITCODE
    }

    Write-Host ""
    Write-Success "Database initialization completed successfully"

} catch {
    Write-Host ""
    Write-Failure "Error during database initialization: $_"
    exit 1
}

# Verify databases if requested
if ($Verify) {
    Write-Host ""
    Write-Header "Verifying Databases"

    $databases = @(
        "accounts.db",
        "audit.db",
        "supervision.db",
        "outreach.db",
        "backup-catalog.db",
        "documents-metadata.db"
    )

    $allExist = $true

    foreach ($db in $databases) {
        $dbPath = Join-Path $PrivateDir $db
        if (Test-Path $dbPath) {
            $size = (Get-Item $dbPath).Length
            $sizeKB = [math]::Round($size / 1KB, 2)
            Write-Success "$db exists ($sizeKB KB)"
        } else {
            Write-Failure "$db not found"
            $allExist = $false
        }
    }

    # Check documents directory
    $docsPath = $DocumentsDir
    if (Test-Path $docsPath) {
        Write-Success "Documents directory exists"
    } else {
        Write-Failure "Documents directory not found"
        $allExist = $false
    }

    Write-Host ""
    if ($allExist) {
        Write-Success "All databases verified successfully"
    } else {
        Write-Failure "Some databases are missing"
        exit 1
    }
}

Write-Host ""
Write-Header "Initialization Complete"

Write-Host "Next steps:"
Write-Host "  1. Configure application settings in config.toml"
Write-Host "  2. Set up backup password with configure-backup.ps1"
Write-Host "  3. Start the service and complete first-admin setup"
Write-Host ""

exit 0
