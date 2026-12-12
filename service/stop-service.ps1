# Stop LAN Dashboard Windows Service

#Requires -RunAsAdministrator

param(
    [string]$ServicePath = "$PSScriptRoot",
    [string]$WinSWExe = "$ServicePath\lan-dashboard-service.exe"
)

$ErrorActionPreference = "Stop"

Write-Host "=== Stopping LAN Dashboard Service ===" -ForegroundColor Cyan
Write-Host ""

# Check if running as administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "ERROR: This script must be run as Administrator" -ForegroundColor Red
    exit 1
}

# Check if service exists
$service = Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue
if (-not $service) {
    Write-Host "ERROR: Service 'LANDashboard' is not installed" -ForegroundColor Red
    exit 1
}

# Check current status
Write-Host "Current status: $($service.Status)" -ForegroundColor Cyan

if ($service.Status -eq 'Stopped') {
    Write-Host "Service is already stopped" -ForegroundColor Gray
    exit 0
}

# Stop the service
Write-Host ""
Write-Host "Stopping service..." -ForegroundColor Cyan
try {
    if (Test-Path $WinSWExe) {
        & $WinSWExe stop
    } else {
        Stop-Service -Name "LANDashboard"
    }

    # Wait for service to stop
    Start-Sleep -Seconds 3

    # Verify service is stopped
    $service = Get-Service -Name "LANDashboard"
    if ($service.Status -eq 'Stopped') {
        Write-Host "Service stopped successfully!" -ForegroundColor Green
    } else {
        Write-Host "WARNING: Service status is: $($service.Status)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "ERROR: Failed to stop service" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
