# Start LAN Dashboard Windows Service

#Requires -RunAsAdministrator

param(
    [string]$ServicePath = "$PSScriptRoot",
    [string]$WinSWExe = "$ServicePath\lan-dashboard-service.exe"
)

$ErrorActionPreference = "Stop"

Write-Host "=== Starting LAN Dashboard Service ===" -ForegroundColor Cyan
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
    Write-Host "Run install-service.ps1 first" -ForegroundColor Yellow
    exit 1
}

# Check current status
Write-Host "Current status: $($service.Status)" -ForegroundColor Cyan

if ($service.Status -eq 'Running') {
    Write-Host "Service is already running!" -ForegroundColor Green
    Write-Host ""
    Write-Host "API should be available at: https://localhost:8000" -ForegroundColor Cyan
    exit 0
}

# Start the service
Write-Host ""
Write-Host "Starting service..." -ForegroundColor Cyan
try {
    if (Test-Path $WinSWExe) {
        & $WinSWExe start
    } else {
        Start-Service -Name "LANDashboard"
    }

    # Wait for service to start
    Start-Sleep -Seconds 3

    # Verify service is running
    $service = Get-Service -Name "LANDashboard"
    if ($service.Status -eq 'Running') {
        Write-Host "Service started successfully!" -ForegroundColor Green
        Write-Host ""
        Write-Host "API should be available at: https://localhost:8000" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "To check logs: Get-Content ..\logs\lan-dashboard-service.out.log -Tail 50" -ForegroundColor Gray
    } else {
        Write-Host "WARNING: Service status is: $($service.Status)" -ForegroundColor Yellow
        Write-Host "Check the logs for details" -ForegroundColor Yellow
    }
} catch {
    Write-Host "ERROR: Failed to start service" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host ""
    Write-Host "Check the service logs for details:" -ForegroundColor Yellow

    $logsPath = Join-Path (Split-Path $ServicePath -Parent) "logs"
    $logFile = Join-Path $logsPath "lan-dashboard-service.out.log"
    if (Test-Path $logFile) {
        Write-Host "Log file: $logFile" -ForegroundColor Gray
        Write-Host ""
        Write-Host "Last 20 lines of log:" -ForegroundColor Gray
        Get-Content $logFile -Tail 20
    }
    exit 1
}
