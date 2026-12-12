<#
.SYNOPSIS
    LAN Dashboard Installation Verification Script
.DESCRIPTION
    Verifies that the LAN Dashboard installation is complete and functional.
.PARAMETER InstallPath
    Installation directory (default: C:\Program Files\LAN Dashboard)
.PARAMETER GenerateReport
    Generate detailed verification report
.EXAMPLE
    .\verify-installation.ps1
.EXAMPLE
    .\verify-installation.ps1 -GenerateReport
#>

param(
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",
    [switch]$GenerateReport
)

$ErrorActionPreference = "Continue"

# Script constants
$SERVICE_NAME = "LANDashboard"
$BACKEND_PORT = 8000
$HTTPS_PORT = 3443

# Verification results
$results = @{
    TotalChecks = 0
    Passed = 0
    Failed = 0
    Warnings = 0
    Checks = @()
}

# Color output functions
function Write-Success { param([string]$Message) Write-Host "✓ $Message" -ForegroundColor Green }
function Write-Info { param([string]$Message) Write-Host "ℹ $Message" -ForegroundColor Cyan }
function Write-Warning { param([string]$Message) Write-Host "⚠ $Message" -ForegroundColor Yellow }
function Write-Failure { param([string]$Message) Write-Host "✗ $Message" -ForegroundColor Red }

function Add-Check {
    param(
        [string]$Name,
        [string]$Status,  # Pass, Fail, Warning
        [string]$Message,
        [string]$Details = ""
    )

    $results.TotalChecks++

    switch ($Status) {
        "Pass" {
            Write-Success $Message
            $results.Passed++
        }
        "Fail" {
            Write-Failure $Message
            $results.Failed++
        }
        "Warning" {
            Write-Warning $Message
            $results.Warnings++
        }
    }

    $results.Checks += @{
        Name = $Name
        Status = $Status
        Message = $Message
        Details = $Details
        Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    }
}

# Banner
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "    LAN Dashboard Installation Verification" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# 1. Check installation directory
Write-Info "Checking installation directory..."
if (Test-Path $InstallPath) {
    Add-Check "Installation Directory" "Pass" "Installation directory exists: $InstallPath"
} else {
    Add-Check "Installation Directory" "Fail" "Installation directory not found: $InstallPath"
    Write-Host ""
    Write-Failure "Installation not found. Verification cannot continue."
    exit 1
}

# 2. Check required files
Write-Host ""
Write-Info "Checking required files..."

$requiredFiles = @{
    "Backend Executable" = "backend\lan-dashboard-backend.exe"
    "Frontend Index" = "frontend\index.html"
    "Service Wrapper" = "service\winsw.exe"
    "Service Config" = "service\lan-dashboard-service.xml"
    "Configuration" = "backend\config.toml"
}

foreach ($file in $requiredFiles.GetEnumerator()) {
    $filePath = Join-Path $InstallPath $file.Value
    if (Test-Path $filePath) {
        Add-Check $file.Key "Pass" "$($file.Key) found"
    } else {
        Add-Check $file.Key "Fail" "$($file.Key) missing: $($file.Value)"
    }
}

# 3. Check data directories
Write-Host ""
Write-Info "Checking data directories..."

$requiredDirs = @{
    "Private Directory" = ".private"
    "Backups Directory" = ".private\backups"
    "Documents Directory" = ".private\documents"
    "Logs Directory" = "logs"
}

foreach ($dir in $requiredDirs.GetEnumerator()) {
    $dirPath = Join-Path $InstallPath $dir.Value
    if (Test-Path $dirPath) {
        Add-Check $dir.Key "Pass" "$($dir.Key) exists"
    } else {
        Add-Check $dir.Key "Warning" "$($dir.Key) missing (will be created on first run)"
    }
}

# 4. Check databases
Write-Host ""
Write-Info "Checking databases..."

$requiredDbs = @(
    "accounts.db",
    "audit.db",
    "supervision.db",
    "outreach.db",
    "backup-catalog.db",
    "backup-jobs.db"
)

$privateDir = Join-Path $InstallPath ".private"
foreach ($db in $requiredDbs) {
    $dbPath = Join-Path $privateDir $db
    if (Test-Path $dbPath) {
        $dbSize = (Get-Item $dbPath).Length
        Add-Check "Database: $db" "Pass" "$db exists ($('{0:N0}' -f $dbSize) bytes)"
    } else {
        Add-Check "Database: $db" "Warning" "$db not found (will be created on first run)"
    }
}

# 5. Check configuration
Write-Host ""
Write-Info "Checking configuration..."

$configPath = Join-Path $InstallPath "backend\config.toml"
if (Test-Path $configPath) {
    $configContent = Get-Content $configPath -Raw

    # Check MIS/LMIS paths
    if ($configContent -match 'mis_path\s*=\s*"([^"]+)"') {
        $misPath = $matches[1]
        if (Test-Path $misPath) {
            Add-Check "MIS Database Path" "Pass" "MIS database found: $misPath"
        } else {
            Add-Check "MIS Database Path" "Warning" "MIS database not found: $misPath"
        }
    }

    if ($configContent -match 'lmis_path\s*=\s*"([^"]+)"') {
        $lmisPath = $matches[1]
        if (Test-Path $lmisPath) {
            Add-Check "LMIS Database Path" "Pass" "LMIS database found: $lmisPath"
        } else {
            Add-Check "LMIS Database Path" "Warning" "LMIS database not found: $lmisPath"
        }
    }

    # Check environment variables
    if ($env:LAN_MIS_PASSWORD) {
        Add-Check "MIS Password" "Pass" "LAN_MIS_PASSWORD environment variable is set"
    } else {
        Add-Check "MIS Password" "Warning" "LAN_MIS_PASSWORD environment variable not set"
    }

    if ($env:LAN_LMIS_PASSWORD) {
        Add-Check "LMIS Password" "Pass" "LAN_LMIS_PASSWORD environment variable is set"
    } else {
        Add-Check "LMIS Password" "Warning" "LAN_LMIS_PASSWORD environment variable not set"
    }
} else {
    Add-Check "Configuration File" "Fail" "config.toml not found"
}

# 6. Check Windows service
Write-Host ""
Write-Info "Checking Windows service..."

$service = Get-Service -Name $SERVICE_NAME -ErrorAction SilentlyContinue
if ($service) {
    Add-Check "Service Registration" "Pass" "Service '$SERVICE_NAME' is registered"

    if ($service.Status -eq 'Running') {
        Add-Check "Service Status" "Pass" "Service is running"
    } else {
        Add-Check "Service Status" "Warning" "Service is not running (Status: $($service.Status))"
    }

    if ($service.StartType -eq 'Automatic') {
        Add-Check "Service Startup" "Pass" "Service is set to start automatically"
    } else {
        Add-Check "Service Startup" "Warning" "Service startup type: $($service.StartType)"
    }
} else {
    Add-Check "Windows Service" "Fail" "Service '$SERVICE_NAME' is not registered"
}

# 7. Check firewall rules
Write-Host ""
Write-Info "Checking firewall rules..."

$backendRule = Get-NetFirewallRule -DisplayName "LAN Dashboard Backend (HTTP)" -ErrorAction SilentlyContinue
if ($backendRule) {
    Add-Check "Firewall: HTTP" "Pass" "Firewall rule exists for port $BACKEND_PORT"
} else {
    Add-Check "Firewall: HTTP" "Warning" "No firewall rule for port $BACKEND_PORT (may need manual configuration)"
}

$httpsRule = Get-NetFirewallRule -DisplayName "LAN Dashboard Phone Sync (HTTPS)" -ErrorAction SilentlyContinue
if ($httpsRule) {
    Add-Check "Firewall: HTTPS" "Pass" "Firewall rule exists for port $HTTPS_PORT"
} else {
    Add-Check "Firewall: HTTPS" "Warning" "No firewall rule for port $HTTPS_PORT"
}

# 8. Check backend connectivity
Write-Host ""
Write-Info "Checking backend connectivity..."

if ($service -and $service.Status -eq 'Running') {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$BACKEND_PORT/api/health" -TimeoutSec 5 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Add-Check "Backend Health" "Pass" "Backend is responding (HTTP $($response.StatusCode))"
        } else {
            Add-Check "Backend Health" "Warning" "Backend responded with HTTP $($response.StatusCode)"
        }
    } catch {
        Add-Check "Backend Health" "Warning" "Backend not responding: $($_.Exception.Message)"
    }

    # Check API endpoints
    try {
        $statusResponse = Invoke-WebRequest -Uri "http://localhost:$BACKEND_PORT/api/status" -TimeoutSec 5 -ErrorAction Stop
        if ($statusResponse.StatusCode -eq 200) {
            Add-Check "API Status" "Pass" "API status endpoint responding"
        }
    } catch {
        Add-Check "API Status" "Warning" "API status endpoint not responding (may require authentication)"
    }
} else {
    Add-Check "Backend Connectivity" "Warning" "Backend service is not running (connectivity checks skipped)"
}

# 9. Check first admin setup
Write-Host ""
Write-Info "Checking first admin setup..."

$accountsDb = Join-Path $privateDir "accounts.db"
if (Test-Path $accountsDb) {
    # Try to check if users exist (requires sqlite3)
    $sqlite = (Get-Command sqlite3 -ErrorAction SilentlyContinue).Source
    if ($sqlite) {
        $userCount = & $sqlite $accountsDb "SELECT COUNT(*) FROM users;" 2>&1
        if ($userCount -match '^\d+$' -and [int]$userCount -gt 0) {
            Add-Check "Admin Account" "Pass" "$userCount user account(s) exist"
        } else {
            Add-Check "Admin Account" "Warning" "No user accounts found (run first admin setup)"
        }
    } else {
        Add-Check "Admin Account" "Warning" "Cannot verify admin account (sqlite3 not found)"
    }
}

# 10. Check shortcuts
Write-Host ""
Write-Info "Checking shortcuts..."

$desktopPath = [Environment]::GetFolderPath("CommonDesktopDirectory")
$desktopShortcut = Join-Path $desktopPath "LAN Dashboard.lnk"
if (Test-Path $desktopShortcut) {
    Add-Check "Desktop Shortcut" "Pass" "Desktop shortcut exists"
} else {
    Add-Check "Desktop Shortcut" "Warning" "Desktop shortcut not found"
}

$startMenuPath = [Environment]::GetFolderPath("CommonStartMenu")
$programsPath = Join-Path $startMenuPath "Programs\LAN Dashboard"
if (Test-Path $programsPath) {
    Add-Check "Start Menu" "Pass" "Start menu entries exist"
} else {
    Add-Check "Start Menu" "Warning" "Start menu entries not found"
}

# Summary
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "    Verification Summary" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""
Write-Host "Total Checks:  $($results.TotalChecks)" -ForegroundColor Cyan
Write-Host "Passed:        $($results.Passed)" -ForegroundColor Green
Write-Host "Warnings:      $($results.Warnings)" -ForegroundColor Yellow
Write-Host "Failed:        $($results.Failed)" -ForegroundColor Red
Write-Host ""

# Overall status
if ($results.Failed -eq 0 -and $results.Warnings -eq 0) {
    Write-Host "✓ Installation is complete and healthy!" -ForegroundColor Green
    $exitCode = 0
} elseif ($results.Failed -eq 0) {
    Write-Host "⚠ Installation is functional but has warnings" -ForegroundColor Yellow
    Write-Host "Review warnings above and address any configuration issues" -ForegroundColor Yellow
    $exitCode = 0
} else {
    Write-Host "✗ Installation has critical issues that need attention" -ForegroundColor Red
    Write-Host "Review failed checks above" -ForegroundColor Red
    $exitCode = 1
}

# Recommendations
if ($results.Failed -gt 0 -or $results.Warnings -gt 0) {
    Write-Host ""
    Write-Host "Recommendations:" -ForegroundColor Yellow

    if ($results.Checks | Where-Object { $_.Name -like "*Password*" -and $_.Status -eq "Warning" }) {
        Write-Host "  • Set environment variables for database passwords"
    }

    if ($results.Checks | Where-Object { $_.Name -like "*Service*" -and $_.Status -ne "Pass" }) {
        Write-Host "  • Start the Windows service: Start-Service $SERVICE_NAME"
    }

    if ($results.Checks | Where-Object { $_.Name -like "*Admin*" -and $_.Status -eq "Warning" }) {
        Write-Host "  • Create first admin account: & '$InstallPath\scripts\init-database.ps1' -FirstAdminOnly"
    }

    if ($results.Checks | Where-Object { $_.Name -like "*Database Path*" -and $_.Status -eq "Warning" }) {
        Write-Host "  • Configure MIS/LMIS database paths: & '$InstallPath\scripts\configure.ps1'"
    }
}

# Generate report
if ($GenerateReport) {
    Write-Host ""
    Write-Info "Generating verification report..."

    $reportPath = Join-Path $InstallPath "logs\verification-report-$(Get-Date -Format 'yyyyMMdd-HHmmss').txt"
    $logsDir = Join-Path $InstallPath "logs"
    if (-not (Test-Path $logsDir)) {
        New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
    }

    $report = @"
LAN Dashboard Installation Verification Report
Generated: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")
Installation Path: $InstallPath

SUMMARY
-------
Total Checks:  $($results.TotalChecks)
Passed:        $($results.Passed)
Warnings:      $($results.Warnings)
Failed:        $($results.Failed)

DETAILED RESULTS
----------------
"@

    foreach ($check in $results.Checks) {
        $report += "`n[$($check.Status)] $($check.Name)"
        $report += "`n  $($check.Message)"
        if ($check.Details) {
            $report += "`n  Details: $($check.Details)"
        }
        $report += "`n"
    }

    $report | Out-File -FilePath $reportPath -Encoding UTF8
    Write-Success "Report saved: $reportPath"
}

Write-Host ""
exit $exitCode
