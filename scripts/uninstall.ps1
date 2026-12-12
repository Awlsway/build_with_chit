#Requires -RunAsAdministrator
<#
.SYNOPSIS
    LAN Dashboard Uninstallation Script
.DESCRIPTION
    Removes the LAN Dashboard Windows service, files, and optionally user data.
.PARAMETER InstallPath
    Installation directory (default: C:\Program Files\LAN Dashboard)
.PARAMETER KeepData
    Keep user data (.private directory) during uninstallation
.PARAMETER Silent
    Suppress confirmation prompts (use with caution)
.EXAMPLE
    .\uninstall.ps1
.EXAMPLE
    .\uninstall.ps1 -KeepData
.EXAMPLE
    .\uninstall.ps1 -InstallPath "D:\Applications\LAN Dashboard" -Silent
#>

param(
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",
    [switch]$KeepData,
    [switch]$Silent
)

$ErrorActionPreference = "Stop"

# Script constants
$SERVICE_NAME = "LANDashboard"
$BACKEND_PORT = 8000
$HTTPS_PORT = 3443

# Color output functions
function Write-Success { param([string]$Message) Write-Host "✓ $Message" -ForegroundColor Green }
function Write-Info { param([string]$Message) Write-Host "ℹ $Message" -ForegroundColor Cyan }
function Write-Warning { param([string]$Message) Write-Host "⚠ $Message" -ForegroundColor Yellow }
function Write-Failure { param([string]$Message) Write-Host "✗ $Message" -ForegroundColor Red }

# Banner
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "    LAN Dashboard Uninstallation" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# Check Administrator privileges
Write-Info "Checking administrator privileges..."
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Failure "This script must be run as Administrator"
    Write-Host ""
    Write-Host "Right-click PowerShell and select 'Run as Administrator', then run this script again."
    exit 1
}
Write-Success "Administrator privileges confirmed"

# Check if installation exists
if (-not (Test-Path $InstallPath)) {
    Write-Failure "Installation not found at: $InstallPath"
    exit 1
}

Write-Info "Found installation at: $InstallPath"

# Confirmation
if (-not $Silent) {
    Write-Host ""
    Write-Warning "This will remove the LAN Dashboard application from your system."
    if (-not $KeepData) {
        Write-Warning "User data (databases, backups, documents) will be DELETED."
        Write-Host ""
        Write-Host "To keep user data, run: .\uninstall.ps1 -KeepData" -ForegroundColor Yellow
    } else {
        Write-Info "User data will be preserved in: $(Join-Path $InstallPath '.private')"
    }
    Write-Host ""
    $confirm = Read-Host "Continue with uninstallation? (yes/N)"
    if ($confirm -ne 'yes') {
        Write-Info "Uninstallation cancelled"
        exit 0
    }
}

# Stop and remove Windows service
Write-Host ""
Write-Info "Removing Windows service..."
$service = Get-Service -Name $SERVICE_NAME -ErrorAction SilentlyContinue

if ($service) {
    if ($service.Status -eq 'Running') {
        Write-Info "Stopping service..."
        Stop-Service -Name $SERVICE_NAME -Force
        Start-Sleep -Seconds 2
        Write-Success "Service stopped"
    }

    # Uninstall using WinSW
    $winsw = Join-Path $InstallPath "service\winsw.exe"
    $serviceXml = Join-Path $InstallPath "service\lan-dashboard-service.xml"

    if (Test-Path $winsw) {
        Write-Info "Uninstalling service..."
        & $winsw uninstall $serviceXml 2>&1 | Out-Null
        Start-Sleep -Seconds 2
        Write-Success "Service uninstalled"
    } else {
        # Fallback: use sc.exe
        Write-Info "Uninstalling service (fallback method)..."
        sc.exe delete $SERVICE_NAME | Out-Null
        Start-Sleep -Seconds 2
        Write-Success "Service removed"
    }
} else {
    Write-Info "Service not found (may already be uninstalled)"
}

# Remove firewall rules
Write-Host ""
Write-Info "Removing firewall rules..."

$backendRule = Get-NetFirewallRule -DisplayName "LAN Dashboard Backend (HTTP)" -ErrorAction SilentlyContinue
if ($backendRule) {
    Remove-NetFirewallRule -DisplayName "LAN Dashboard Backend (HTTP)"
    Write-Success "Removed firewall rule: Port $BACKEND_PORT"
}

$httpsRule = Get-NetFirewallRule -DisplayName "LAN Dashboard Phone Sync (HTTPS)" -ErrorAction SilentlyContinue
if ($httpsRule) {
    Remove-NetFirewallRule -DisplayName "LAN Dashboard Phone Sync (HTTPS)"
    Write-Success "Removed firewall rule: Port $HTTPS_PORT"
}

# Remove desktop shortcut
Write-Host ""
Write-Info "Removing shortcuts..."
$desktopPath = [Environment]::GetFolderPath("CommonDesktopDirectory")
$desktopShortcut = Join-Path $desktopPath "LAN Dashboard.lnk"
if (Test-Path $desktopShortcut) {
    Remove-Item $desktopShortcut -Force
    Write-Success "Desktop shortcut removed"
}

# Remove Start menu entries
$startMenuPath = [Environment]::GetFolderPath("CommonStartMenu")
$programsPath = Join-Path $startMenuPath "Programs\LAN Dashboard"
if (Test-Path $programsPath) {
    Remove-Item $programsPath -Recurse -Force
    Write-Success "Start menu entries removed"
}

# Handle data directory
$privateDir = Join-Path $InstallPath ".private"
if (Test-Path $privateDir) {
    if ($KeepData) {
        Write-Host ""
        Write-Info "Preserving user data..."
        $backupLocation = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "LAN Dashboard Data Backup"

        if (-not $Silent) {
            Write-Host "User data will be moved to: $backupLocation"
            $confirmMove = Read-Host "Proceed? (Y/n)"
            if ($confirmMove -eq 'n' -or $confirmMove -eq 'N') {
                Write-Info "Data will remain at: $privateDir"
                Write-Warning "You must manually back up this data before deleting the installation directory"
                $KeepData = $false  # Don't move, don't delete
            }
        }

        if ($KeepData) {
            New-Item -ItemType Directory -Path $backupLocation -Force | Out-Null
            Copy-Item "$privateDir\*" $backupLocation -Recurse -Force
            Write-Success "User data backed up to: $backupLocation"
        }
    } else {
        Write-Info "User data will be deleted with installation"
    }
}

# Remove installation directory
Write-Host ""
Write-Info "Removing installation directory..."

try {
    if ($KeepData -and (Test-Path $privateDir)) {
        # Remove everything except .private
        Get-ChildItem $InstallPath -Exclude ".private" | ForEach-Object {
            Remove-Item $_.FullName -Recurse -Force
        }
        Write-Success "Installation files removed (data preserved at: $privateDir)"
        Write-Warning "Remove data manually when no longer needed"
    } else {
        # Remove everything
        Remove-Item $InstallPath -Recurse -Force
        Write-Success "Installation directory removed"
    }
} catch {
    Write-Failure "Failed to remove installation directory: $_"
    Write-Host "You may need to manually delete: $InstallPath"
}

# Clean up registry (if any service remnants)
$regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$SERVICE_NAME"
if (Test-Path $regPath) {
    Remove-Item $regPath -Recurse -Force -ErrorAction SilentlyContinue
}

# Completion summary
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host "    Uninstallation Complete!" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host ""

if ($KeepData) {
    $backupLocation = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "LAN Dashboard Data Backup"
    if (Test-Path $backupLocation) {
        Write-Host "User data backed up to: $backupLocation" -ForegroundColor Cyan
    } elseif (Test-Path $privateDir) {
        Write-Host "User data preserved at: $privateDir" -ForegroundColor Cyan
    }
} else {
    Write-Host "All files and data have been removed." -ForegroundColor Cyan
}

Write-Host ""
Write-Host "Thank you for using LAN Dashboard." -ForegroundColor Cyan
Write-Host ""

exit 0
