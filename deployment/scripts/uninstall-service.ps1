#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Uninstall the LAN Dashboard Windows service.

.DESCRIPTION
    This script stops and uninstalls the LAN Dashboard service, with options to
    clean up service files and log files.

.PARAMETER InstallPath
    The installation directory. Defaults to the repository root.

.PARAMETER KeepLogs
    If specified, preserves log files after uninstallation.

.PARAMETER RemoveServiceFiles
    If specified, removes the service installation directory entirely.

.EXAMPLE
    .\uninstall-service.ps1
    Uninstall service, keep service files and logs

.EXAMPLE
    .\uninstall-service.ps1 -RemoveServiceFiles
    Uninstall service and remove all service files (keeps logs)

.EXAMPLE
    .\uninstall-service.ps1 -RemoveServiceFiles -KeepLogs:$false
    Uninstall service and remove everything including logs

.NOTES
    Requires Administrator privileges.
#>

param(
    [Parameter(Mandatory=$false)]
    [string]$InstallPath,

    [Parameter(Mandatory=$false)]
    [switch]$KeepLogs = $true,

    [Parameter(Mandatory=$false)]
    [switch]$RemoveServiceFiles = $false
)

# Error handling
$ErrorActionPreference = "Stop"

# Determine installation path
if (-not $InstallPath) {
    # Default to repository root (two levels up from scripts directory)
    $InstallPath = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
}

$InstallPath = $InstallPath.TrimEnd('\')

Write-Host "LAN Dashboard Service Uninstallation" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Installation Path: $InstallPath" -ForegroundColor Yellow
Write-Host ""

# Service directory
$serviceInstallDir = Join-Path $InstallPath "service"
$winswExe = Join-Path $serviceInstallDir "LANDashboardService.exe"

# Check if service exists
$service = Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue

if (-not $service) {
    Write-Host "Service 'LANDashboard' is not installed" -ForegroundColor Yellow

    # Check if service files exist
    if (Test-Path $serviceInstallDir) {
        Write-Host ""
        Write-Host "Service directory still exists: $serviceInstallDir" -ForegroundColor Gray
        if ($RemoveServiceFiles) {
            Write-Host "Removing service directory..." -ForegroundColor Gray
            Remove-Item -Path $serviceInstallDir -Recurse -Force
            Write-Host "✓ Service directory removed" -ForegroundColor Green
        } else {
            Write-Host "Use -RemoveServiceFiles to clean up" -ForegroundColor Gray
        }
    }

    exit 0
}

Write-Host "Current service status: $($service.Status)" -ForegroundColor Gray
Write-Host ""

# Confirm uninstallation
Write-Host "This will uninstall the LAN Dashboard service." -ForegroundColor Yellow
if ($RemoveServiceFiles) {
    Write-Host "Service files will be REMOVED." -ForegroundColor Red
}
if (-not $KeepLogs) {
    Write-Host "Log files will be DELETED." -ForegroundColor Red
}
Write-Host ""
$response = Read-Host "Continue with uninstallation? (y/N)"
if ($response -ne 'y' -and $response -ne 'Y') {
    Write-Host "Uninstallation cancelled" -ForegroundColor Yellow
    exit 0
}

Write-Host ""

# Stop service if running
if ($service.Status -eq 'Running') {
    Write-Host "Stopping service..." -ForegroundColor Cyan
    try {
        Stop-Service -Name "LANDashboard" -Force
        Start-Sleep -Seconds 2

        $service = Get-Service -Name "LANDashboard"
        if ($service.Status -eq 'Stopped') {
            Write-Host "✓ Service stopped" -ForegroundColor Green
        } else {
            Write-Host "WARNING: Service status: $($service.Status)" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "ERROR: Failed to stop service" -ForegroundColor Red
        Write-Host $_.Exception.Message -ForegroundColor Red
        Write-Host ""
        Write-Host "You may need to stop the service manually before uninstalling" -ForegroundColor Yellow
        exit 1
    }
} else {
    Write-Host "Service is already stopped" -ForegroundColor Gray
}

Write-Host ""

# Uninstall service
Write-Host "Uninstalling service..." -ForegroundColor Cyan

if (-not (Test-Path $winswExe)) {
    Write-Host "ERROR: WinSW executable not found: $winswExe" -ForegroundColor Red
    Write-Host "Service may need to be removed manually using: sc.exe delete LANDashboard" -ForegroundColor Yellow
    exit 1
}

Push-Location $serviceInstallDir
try {
    & .\LANDashboardService.exe uninstall
    if ($LASTEXITCODE -ne 0) {
        Write-Host "WARNING: Uninstall returned exit code: $LASTEXITCODE" -ForegroundColor Yellow
    } else {
        Write-Host "✓ Service uninstalled" -ForegroundColor Green
    }
} catch {
    Write-Host "ERROR: Failed to uninstall service" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Pop-Location
    exit 1
} finally {
    Pop-Location
}

Start-Sleep -Seconds 2

# Verify service is gone
$serviceCheck = Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue
if ($serviceCheck) {
    Write-Host "WARNING: Service still appears in service list" -ForegroundColor Yellow
    Write-Host "Status: $($serviceCheck.Status)" -ForegroundColor Yellow
} else {
    Write-Host "✓ Service removed from system" -ForegroundColor Green
}

Write-Host ""

# Clean up files if requested
if ($RemoveServiceFiles) {
    Write-Host "Cleaning up service files..." -ForegroundColor Cyan

    # Optionally preserve logs
    $logsDir = Join-Path $serviceInstallDir "logs"
    $tempLogsBackup = $null

    if ($KeepLogs -and (Test-Path $logsDir)) {
        $tempLogsBackup = Join-Path $env:TEMP "LANDashboard_logs_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        Write-Host "Backing up logs to: $tempLogsBackup" -ForegroundColor Gray
        Copy-Item -Path $logsDir -Destination $tempLogsBackup -Recurse -Force
    }

    # Remove service directory
    if (Test-Path $serviceInstallDir) {
        Remove-Item -Path $serviceInstallDir -Recurse -Force
        Write-Host "✓ Service directory removed" -ForegroundColor Green
    }

    # Restore logs if requested
    if ($KeepLogs -and $tempLogsBackup) {
        $logsBackupDir = Join-Path $InstallPath "deployment\service_logs_backup"
        if (-not (Test-Path $logsBackupDir)) {
            New-Item -ItemType Directory -Path $logsBackupDir -Force | Out-Null
        }
        $finalLogsPath = Join-Path $logsBackupDir "logs_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        Move-Item -Path $tempLogsBackup -Destination $finalLogsPath -Force
        Write-Host "✓ Logs preserved at: $finalLogsPath" -ForegroundColor Green
    }
} else {
    Write-Host "Service files preserved at: $serviceInstallDir" -ForegroundColor Gray
    Write-Host "Use -RemoveServiceFiles to remove them" -ForegroundColor Gray
}

Write-Host ""
Write-Host "Uninstallation complete!" -ForegroundColor Green
