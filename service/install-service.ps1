# Install LAN Dashboard Windows Service
# This script installs the LAN Dashboard backend as a Windows service using WinSW

#Requires -RunAsAdministrator

param(
    [string]$ServicePath = "$PSScriptRoot",
    [string]$WinSWExe = "$ServicePath\lan-dashboard-service.exe",
    [string]$ConfigXml = "$ServicePath\lan-dashboard-service.xml"
)

$ErrorActionPreference = "Stop"

Write-Host "=== LAN Dashboard Service Installation ===" -ForegroundColor Cyan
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
    Write-Host ""
    Write-Host "Please download WinSW from: https://github.com/winsw/winsw/releases" -ForegroundColor Yellow
    Write-Host "Recommended version: WinSW v2.12.0 or later" -ForegroundColor Yellow
    Write-Host "Save it as: $WinSWExe" -ForegroundColor Yellow
    exit 1
}

# Check if configuration XML exists
if (-not (Test-Path $ConfigXml)) {
    Write-Host "ERROR: Configuration file not found at: $ConfigXml" -ForegroundColor Red
    exit 1
}

# Check if backend executable exists
$backendExe = Join-Path (Split-Path $ServicePath -Parent) "backend\dist\lan-dashboard-backend.exe"
if (-not (Test-Path $backendExe)) {
    Write-Host "WARNING: Backend executable not found at: $backendExe" -ForegroundColor Yellow
    Write-Host "Make sure to run PyInstaller packaging before starting the service" -ForegroundColor Yellow
    Write-Host ""
    Read-Host "Press Enter to continue anyway or Ctrl+C to cancel"
}

# Check if service already exists
$existingService = Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue
if ($existingService) {
    Write-Host "Service 'LANDashboard' already exists" -ForegroundColor Yellow
    Write-Host "Current status: $($existingService.Status)" -ForegroundColor Yellow
    Write-Host ""
    $response = Read-Host "Do you want to uninstall and reinstall? (y/n)"
    if ($response -eq 'y' -or $response -eq 'Y') {
        Write-Host "Uninstalling existing service..." -ForegroundColor Yellow
        & $WinSWExe uninstall
        Start-Sleep -Seconds 2
    } else {
        Write-Host "Installation cancelled" -ForegroundColor Yellow
        exit 0
    }
}

# Create logs directory if it doesn't exist
$logsPath = Join-Path (Split-Path $ServicePath -Parent) "logs"
if (-not (Test-Path $logsPath)) {
    Write-Host "Creating logs directory: $logsPath" -ForegroundColor Cyan
    New-Item -ItemType Directory -Path $logsPath -Force | Out-Null
}

# Install the service
Write-Host ""
Write-Host "Installing LAN Dashboard service..." -ForegroundColor Cyan
try {
    & $WinSWExe install
    Write-Host "Service installed successfully!" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Failed to install service" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}

# Configure firewall rule
Write-Host ""
Write-Host "Configuring Windows Firewall..." -ForegroundColor Cyan
$firewallRuleName = "LAN Dashboard Backend"
$existingRule = Get-NetFirewallRule -DisplayName $firewallRuleName -ErrorAction SilentlyContinue

if ($existingRule) {
    Write-Host "Firewall rule already exists, updating..." -ForegroundColor Yellow
    Remove-NetFirewallRule -DisplayName $firewallRuleName
}

try {
    New-NetFirewallRule -DisplayName $firewallRuleName `
                        -Direction Inbound `
                        -Protocol TCP `
                        -LocalPort 8000 `
                        -Action Allow `
                        -Profile Domain,Private `
                        -Description "Allow inbound connections to LAN Dashboard backend API" | Out-Null
    Write-Host "Firewall rule created successfully (port 8000)" -ForegroundColor Green
} catch {
    Write-Host "WARNING: Failed to create firewall rule" -ForegroundColor Yellow
    Write-Host "You may need to manually allow port 8000 in Windows Firewall" -ForegroundColor Yellow
}

# Set service to start automatically
Write-Host ""
Write-Host "Configuring service startup..." -ForegroundColor Cyan
try {
    Set-Service -Name "LANDashboard" -StartupType Automatic
    Write-Host "Service set to start automatically" -ForegroundColor Green
} catch {
    Write-Host "WARNING: Failed to set automatic startup" -ForegroundColor Yellow
}

# Display service information
Write-Host ""
Write-Host "=== Installation Complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "Service Name:        LANDashboard" -ForegroundColor Cyan
Write-Host "Display Name:        LAN Dashboard" -ForegroundColor Cyan
Write-Host "Status:              Installed (not started)" -ForegroundColor Cyan
Write-Host "Startup Type:        Automatic" -ForegroundColor Cyan
Write-Host "Port:                8000" -ForegroundColor Cyan
Write-Host "Logs Directory:      $logsPath" -ForegroundColor Cyan
Write-Host ""

# Ask if user wants to start the service now
$response = Read-Host "Do you want to start the service now? (y/n)"
if ($response -eq 'y' -or $response -eq 'Y') {
    Write-Host ""
    Write-Host "Starting service..." -ForegroundColor Cyan
    & "$PSScriptRoot\start-service.ps1"
} else {
    Write-Host ""
    Write-Host "To start the service later, run: .\start-service.ps1" -ForegroundColor Yellow
    Write-Host "Or use: net start LANDashboard" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Installation script completed" -ForegroundColor Green
