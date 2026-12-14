#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Install LAN Dashboard as a Windows service using WinSW.

.DESCRIPTION
    This script installs the LAN Dashboard backend as a Windows service that:
    - Runs as Local System account
    - Starts automatically before first logon
    - Restarts automatically on failure
    - Logs to rotating log files

.PARAMETER InstallPath
    The installation directory containing the backend executable.
    Defaults to the parent directory of this script (deployment root).

.EXAMPLE
    .\install-service.ps1
    Install service using default path (D:\LAN2)

.EXAMPLE
    .\install-service.ps1 -InstallPath "C:\Program Files\LANDashboard"
    Install service using custom path

.NOTES
    Requires Administrator privileges.
    Proven configuration from Phase 1 service testing (November 2026).
#>

param(
    [Parameter(Mandatory=$false)]
    [string]$InstallPath
)

# Error handling
$ErrorActionPreference = "Stop"

# Determine installation path
if (-not $InstallPath) {
    # Default to repository root (two levels up from scripts directory)
    $InstallPath = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
}

$InstallPath = $InstallPath.TrimEnd('\')

Write-Host "LAN Dashboard Service Installation" -ForegroundColor Cyan
Write-Host "===================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Installation Path: $InstallPath" -ForegroundColor Yellow
Write-Host ""

# Validate paths
$backendExe = Join-Path $InstallPath "backend\lan-dashboard.exe"
$serviceDir = Join-Path $InstallPath "deployment\service"
$winswSource = Join-Path $serviceDir "winsw.exe"
$xmlSource = Join-Path $serviceDir "lan-dashboard-service.xml"

Write-Host "Validating installation prerequisites..." -ForegroundColor Gray

if (-not (Test-Path $backendExe)) {
    Write-Host "ERROR: Backend executable not found: $backendExe" -ForegroundColor Red
    Write-Host "Run WP-10A build process first." -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $winswSource)) {
    Write-Host "ERROR: WinSW executable not found: $winswSource" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $xmlSource)) {
    Write-Host "ERROR: Service configuration XML not found: $xmlSource" -ForegroundColor Red
    exit 1
}

Write-Host "✓ All prerequisites found" -ForegroundColor Green
Write-Host ""

# Create service installation directory
$serviceInstallDir = Join-Path $InstallPath "service"
if (-not (Test-Path $serviceInstallDir)) {
    Write-Host "Creating service directory: $serviceInstallDir" -ForegroundColor Gray
    New-Item -ItemType Directory -Path $serviceInstallDir -Force | Out-Null
}

# Copy WinSW executable
$winswTarget = Join-Path $serviceInstallDir "LANDashboardService.exe"
Write-Host "Copying WinSW executable..." -ForegroundColor Gray
Copy-Item -Path $winswSource -Destination $winswTarget -Force

# Process XML configuration (replace %BASE% placeholder)
Write-Host "Configuring service XML..." -ForegroundColor Gray
$xmlContent = Get-Content $xmlSource -Raw
$xmlContent = $xmlContent -replace '%BASE%', $InstallPath
$xmlTarget = Join-Path $serviceInstallDir "LANDashboardService.xml"
$xmlContent | Set-Content -Path $xmlTarget -Encoding UTF8

# Validate XML syntax
Write-Host "Validating XML configuration..." -ForegroundColor Gray
try {
    [xml]$xmlDoc = Get-Content $xmlTarget
    Write-Host "✓ XML configuration valid" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Invalid XML configuration" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}

Write-Host ""

# Check if service already exists
$existingService = Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue
if ($existingService) {
    Write-Host "WARNING: Service 'LANDashboard' already exists" -ForegroundColor Yellow
    Write-Host "Current status: $($existingService.Status)" -ForegroundColor Yellow
    Write-Host ""
    $response = Read-Host "Uninstall existing service and reinstall? (y/N)"
    if ($response -eq 'y' -or $response -eq 'Y') {
        Write-Host "Stopping and uninstalling existing service..." -ForegroundColor Gray

        # Stop service if running
        if ($existingService.Status -eq 'Running') {
            Stop-Service -Name "LANDashboard" -Force -ErrorAction SilentlyContinue
            Start-Sleep -Seconds 2
        }

        # Uninstall using WinSW
        Push-Location $serviceInstallDir
        & .\LANDashboardService.exe uninstall
        Pop-Location
        Start-Sleep -Seconds 2
    } else {
        Write-Host "Installation cancelled" -ForegroundColor Yellow
        exit 0
    }
}

# Install service
Write-Host "Installing Windows service..." -ForegroundColor Cyan
Push-Location $serviceInstallDir
try {
    & .\LANDashboardService.exe install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Service installation failed (exit code: $LASTEXITCODE)" -ForegroundColor Red
        Pop-Location
        exit 1
    }
    Write-Host "✓ Service installed successfully" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Service installation failed" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Pop-Location
    exit 1
} finally {
    Pop-Location
}

Write-Host ""

# Start service
Write-Host "Starting service..." -ForegroundColor Cyan
try {
    Start-Service -Name "LANDashboard"
    Start-Sleep -Seconds 3

    # Verify service is running
    $service = Get-Service -Name "LANDashboard"
    if ($service.Status -eq 'Running') {
        Write-Host "✓ Service started successfully" -ForegroundColor Green
        Write-Host ""
        Write-Host "Service Details:" -ForegroundColor Cyan
        Write-Host "  Name:         $($service.Name)" -ForegroundColor Gray
        Write-Host "  Display Name: $($service.DisplayName)" -ForegroundColor Gray
        Write-Host "  Status:       $($service.Status)" -ForegroundColor Green
        Write-Host "  Start Type:   $($service.StartType)" -ForegroundColor Gray
        Write-Host ""
        Write-Host "Log files location: $serviceInstallDir\logs" -ForegroundColor Gray
        Write-Host ""
        Write-Host "Installation complete!" -ForegroundColor Green
        Write-Host ""
        Write-Host "The service will start automatically on system boot." -ForegroundColor Yellow
        Write-Host "Use service-control.ps1 to manage the service." -ForegroundColor Yellow
    } else {
        Write-Host "WARNING: Service installed but not running" -ForegroundColor Yellow
        Write-Host "Current status: $($service.Status)" -ForegroundColor Yellow
        Write-Host "Check log files in: $serviceInstallDir\logs" -ForegroundColor Yellow
    }
} catch {
    Write-Host "ERROR: Failed to start service" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host ""
    Write-Host "Service is installed but not running." -ForegroundColor Yellow
    Write-Host "Check log files in: $serviceInstallDir\logs" -ForegroundColor Yellow
    exit 1
}
