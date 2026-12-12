# Uninstall LAN Dashboard Windows Service
# This script removes the LAN Dashboard service from Windows

#Requires -RunAsAdministrator

param(
    [string]$ServicePath = "$PSScriptRoot",
    [string]$WinSWExe = "$ServicePath\lan-dashboard-service.exe"
)

$ErrorActionPreference = "Stop"

Write-Host "=== LAN Dashboard Service Uninstallation ===" -ForegroundColor Cyan
Write-Host ""

# Check if running as administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "ERROR: This script must be run as Administrator" -ForegroundColor Red
    Write-Host "Please right-click and select 'Run as Administrator'" -ForegroundColor Yellow
    exit 1
}

# Check if WinSW executable exists
if (-not (Test-Path $WinSWExe)) {
    Write-Host "ERROR: WinSW executable not found at: $WinSWExe" -ForegroundColor Red
    exit 1
}

# Check if service exists
$service = Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue
if (-not $service) {
    Write-Host "Service 'LANDashboard' is not installed" -ForegroundColor Yellow
    exit 0
}

Write-Host "Service found: $($service.DisplayName)" -ForegroundColor Cyan
Write-Host "Current status: $($service.Status)" -ForegroundColor Cyan
Write-Host ""

# Confirm uninstallation
$response = Read-Host "Are you sure you want to uninstall the service? (y/n)"
if ($response -ne 'y' -and $response -ne 'Y') {
    Write-Host "Uninstallation cancelled" -ForegroundColor Yellow
    exit 0
}

# Stop the service if running
if ($service.Status -eq 'Running') {
    Write-Host ""
    Write-Host "Stopping service..." -ForegroundColor Cyan
    try {
        & $WinSWExe stop
        Start-Sleep -Seconds 3
        Write-Host "Service stopped" -ForegroundColor Green
    } catch {
        Write-Host "WARNING: Failed to stop service gracefully" -ForegroundColor Yellow
        Write-Host "Attempting forced stop..." -ForegroundColor Yellow
        Stop-Service -Name "LANDashboard" -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    }
}

# Uninstall the service
Write-Host ""
Write-Host "Uninstalling service..." -ForegroundColor Cyan
try {
    & $WinSWExe uninstall
    Start-Sleep -Seconds 2
    Write-Host "Service uninstalled successfully!" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Failed to uninstall service" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}

# Remove firewall rule
Write-Host ""
Write-Host "Removing firewall rule..." -ForegroundColor Cyan
$firewallRuleName = "LAN Dashboard Backend"
$existingRule = Get-NetFirewallRule -DisplayName $firewallRuleName -ErrorAction SilentlyContinue

if ($existingRule) {
    try {
        Remove-NetFirewallRule -DisplayName $firewallRuleName
        Write-Host "Firewall rule removed" -ForegroundColor Green
    } catch {
        Write-Host "WARNING: Failed to remove firewall rule" -ForegroundColor Yellow
        Write-Host "You may need to manually remove the rule from Windows Firewall" -ForegroundColor Yellow
    }
} else {
    Write-Host "No firewall rule found (already removed or never created)" -ForegroundColor Gray
}

# Ask about log files
Write-Host ""
$logsPath = Join-Path (Split-Path $ServicePath -Parent) "logs"
if (Test-Path $logsPath) {
    $response = Read-Host "Do you want to delete log files in $logsPath? (y/n)"
    if ($response -eq 'y' -or $response -eq 'Y') {
        try {
            Remove-Item -Path $logsPath -Recurse -Force
            Write-Host "Log files deleted" -ForegroundColor Green
        } catch {
            Write-Host "WARNING: Failed to delete log files" -ForegroundColor Yellow
        }
    } else {
        Write-Host "Log files preserved" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "=== Uninstallation Complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "The LAN Dashboard service has been removed from Windows" -ForegroundColor Cyan
Write-Host ""
