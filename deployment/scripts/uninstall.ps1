<#
.SYNOPSIS
    Uninstall LAN Dashboard application

.DESCRIPTION
    Removes LAN Dashboard application from the system.

    This script:
    - Stops and removes the Windows service
    - Removes firewall rules
    - Removes shortcuts and start menu entries
    - Removes application files
    - Optionally preserves user data (.private directory and backups)

    Phase 10 WP-10C: Installation Scripts

.PARAMETER InstallPath
    Installation directory to remove (default: auto-detect or prompt)

.PARAMETER KeepData
    Keep user data (.private directory and backups)

.PARAMETER Force
    Skip confirmation prompts

.EXAMPLE
    .\uninstall.ps1
    Interactive uninstallation with prompts

.EXAMPLE
    .\uninstall.ps1 -KeepData
    Uninstall but preserve all user data

.EXAMPLE
    .\uninstall.ps1 -InstallPath "C:\Program Files\LAN Dashboard" -Force
    Uninstall from specific location without prompts

.NOTES
    Requires Administrator privileges
#>

[CmdletBinding()]
param(
    [string]$InstallPath = "",
    [switch]$KeepData,
    [switch]$Force
)

$ErrorActionPreference = "Stop"

#region Helper Functions

function Write-ColorOutput {
    param(
        [string]$Message,
        [ValidateSet('Success', 'Info', 'Warning', 'Error', 'Header')]
        [string]$Type = 'Info'
    )

    $symbols = @{
        Success = "✓"
        Info = "ℹ"
        Warning = "⚠"
        Error = "✗"
        Header = "═"
    }

    $colors = @{
        Success = "Green"
        Info = "Cyan"
        Warning = "Yellow"
        Error = "Red"
        Header = "Cyan"
    }

    if ($Type -eq 'Header') {
        Write-Host ""
        Write-Host ("═" * 70) -ForegroundColor $colors[$Type]
        Write-Host "  $Message" -ForegroundColor $colors[$Type]
        Write-Host ("═" * 70) -ForegroundColor $colors[$Type]
        Write-Host ""
    } else {
        Write-Host "$($symbols[$Type]) $Message" -ForegroundColor $colors[$Type]
    }
}

function Test-AdminPrivileges {
    $principal = [Security.Principal.WindowsPrincipal]::new(
        [Security.Principal.WindowsIdentity]::GetCurrent()
    )
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Find-InstallPath {
    # Try common installation locations
    $commonPaths = @(
        "C:\Program Files\LAN Dashboard",
        "D:\LAN Dashboard",
        "C:\LAN Dashboard"
    )

    foreach ($path in $commonPaths) {
        if (Test-Path $path) {
            # Verify it's a LAN Dashboard installation
            $serviceFile = Join-Path $path "service\lan-dashboard-service.exe"
            if (Test-Path $serviceFile) {
                return $path
            }
        }
    }

    return $null
}

function Stop-DashboardService {
    param(
        [string]$ServiceName = "LANDashboard"
    )

    $service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue

    if (-not $service) {
        Write-ColorOutput "Service not found: $ServiceName" -Type Info
        return $true
    }

    if ($service.Status -eq 'Stopped') {
        Write-ColorOutput "Service is already stopped" -Type Info
        return $true
    }

    Write-ColorOutput "Stopping service..." -Type Info

    try {
        Stop-Service -Name $ServiceName -Force -ErrorAction Stop

        # Wait for service to stop
        $timeout = 30
        $elapsed = 0
        while ($elapsed -lt $timeout) {
            $service.Refresh()
            if ($service.Status -eq 'Stopped') {
                Write-ColorOutput "Service stopped" -Type Success
                return $true
            }
            Start-Sleep -Seconds 1
            $elapsed++
        }

        Write-ColorOutput "Service did not stop within $timeout seconds" -Type Warning
        return $false

    } catch {
        Write-ColorOutput "Error stopping service: $($_.Exception.Message)" -Type Error
        return $false
    }
}

function Remove-DashboardService {
    param(
        [string]$ServiceName = "LANDashboard",
        [string]$ServicePath
    )

    $service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue

    if (-not $service) {
        Write-ColorOutput "Service not installed" -Type Info
        return $true
    }

    # Try using WinSW uninstall first
    if ($ServicePath) {
        $serviceExe = Join-Path $ServicePath "lan-dashboard-service.exe"
        if (Test-Path $serviceExe) {
            Write-ColorOutput "Uninstalling service using WinSW..." -Type Info
            try {
                & $serviceExe uninstall
                if ($LASTEXITCODE -eq 0) {
                    Write-ColorOutput "Service uninstalled" -Type Success
                    return $true
                }
            } catch {
                Write-ColorOutput "WinSW uninstall failed, trying sc.exe..." -Type Warning
            }
        }
    }

    # Fallback to sc.exe
    Write-ColorOutput "Removing service using sc.exe..." -Type Info
    $result = & sc.exe delete $ServiceName 2>&1

    if ($LASTEXITCODE -eq 0) {
        Write-ColorOutput "Service removed" -Type Success
        return $true
    } else {
        Write-ColorOutput "Failed to remove service: $result" -Type Error
        return $false
    }
}

function Remove-FirewallRule {
    param(
        [string]$RuleName
    )

    $rule = Get-NetFirewallRule -Name $RuleName -ErrorAction SilentlyContinue

    if (-not $rule) {
        Write-ColorOutput "Firewall rule not found: $RuleName" -Type Info
        return $true
    }

    Remove-NetFirewallRule -Name $RuleName -ErrorAction Stop
    Write-ColorOutput "Firewall rule removed: $RuleName" -Type Success
    return $true
}

function Remove-Shortcut {
    param(
        [string]$Path,
        [string]$Description
    )

    if (Test-Path $Path) {
        Remove-Item -Path $Path -Force
        Write-ColorOutput "$Description removed" -Type Success
        return $true
    } else {
        Write-ColorOutput "$Description not found" -Type Info
        return $false
    }
}

function Remove-ApplicationFiles {
    param(
        [string]$InstallPath,
        [bool]$KeepData
    )

    if (-not (Test-Path $InstallPath)) {
        Write-ColorOutput "Installation path not found: $InstallPath" -Type Warning
        return $false
    }

    $itemsToRemove = @(
        "backend",
        "frontend",
        "service",
        "scripts",
        "docs",
        "config.toml"
    )

    foreach ($item in $itemsToRemove) {
        $itemPath = Join-Path $InstallPath $item
        if (Test-Path $itemPath) {
            Remove-Item -Path $itemPath -Recurse -Force
            Write-ColorOutput "Removed: $item" -Type Success
        }
    }

    # Handle .private directory
    $privatePath = Join-Path $InstallPath ".private"
    if (Test-Path $privatePath) {
        if ($KeepData) {
            Write-ColorOutput "Preserved user data: .private\" -Type Info
        } else {
            Remove-Item -Path $privatePath -Recurse -Force
            Write-ColorOutput "Removed user data: .private\" -Type Success
        }
    }

    # Check if directory is empty
    $remainingItems = Get-ChildItem -Path $InstallPath -Force -ErrorAction SilentlyContinue
    if ($remainingItems.Count -eq 0) {
        Remove-Item -Path $InstallPath -Force
        Write-ColorOutput "Installation directory removed" -Type Success
    } else {
        Write-ColorOutput "Installation directory not empty (preserved files remain)" -Type Info
        Write-Host "  Remaining items: $($remainingItems.Count)" -ForegroundColor Gray
        if ($KeepData) {
            Write-Host "  Location: $InstallPath" -ForegroundColor Gray
        }
    }

    return $true
}

function Get-DataSize {
    param(
        [string]$Path
    )

    if (-not (Test-Path $Path)) {
        return 0
    }

    $size = (Get-ChildItem -Path $Path -Recurse -File -ErrorAction SilentlyContinue |
        Measure-Object -Property Length -Sum).Sum

    return [math]::Round($size / 1MB, 2)
}

#endregion

#region Main Uninstallation Logic

try {
    Write-ColorOutput "LAN Dashboard Uninstallation" -Type Header

    # Step 1: Check Administrator privileges
    Write-ColorOutput "Checking administrator privileges..." -Type Info
    if (-not (Test-AdminPrivileges)) {
        Write-ColorOutput "This script must be run as Administrator" -Type Error
        Write-Host ""
        Write-Host "Right-click PowerShell and select 'Run as Administrator', then run this script again." -ForegroundColor Yellow
        exit 1
    }
    Write-ColorOutput "Running as Administrator" -Type Success
    Write-Host ""

    # Step 2: Detect or prompt for installation path
    if ([string]::IsNullOrWhiteSpace($InstallPath)) {
        Write-ColorOutput "Detecting installation..." -Type Info
        $InstallPath = Find-InstallPath

        if ($InstallPath) {
            Write-ColorOutput "Found installation: $InstallPath" -Type Success

            if (-not $Force) {
                $response = Read-Host "Uninstall from this location? (Y/N)"
                if ($response -ne 'Y') {
                    Write-ColorOutput "Uninstallation cancelled" -Type Info
                    exit 0
                }
            }
        } else {
            Write-ColorOutput "Installation not found automatically" -Type Warning
            $InstallPath = Read-Host "Enter installation path"

            if (-not (Test-Path $InstallPath)) {
                Write-ColorOutput "Path does not exist: $InstallPath" -Type Error
                exit 1
            }
        }
    }

    Write-ColorOutput "Installation path: $InstallPath" -Type Info
    Write-Host ""

    # Step 3: Prompt for data preservation
    if (-not $KeepData -and -not $Force) {
        $privatePath = Join-Path $InstallPath ".private"
        if (Test-Path $privatePath) {
            $dataSize = Get-DataSize -Path $privatePath
            Write-Host "User data found: $dataSize MB" -ForegroundColor Yellow
            Write-Host "This includes:" -ForegroundColor White
            Write-Host "  - User accounts and permissions" -ForegroundColor Gray
            Write-Host "  - Supervision records" -ForegroundColor Gray
            Write-Host "  - Client documents" -ForegroundColor Gray
            Write-Host "  - Backup archives" -ForegroundColor Gray
            Write-Host ""

            $response = Read-Host "Keep user data? (Y/N)"
            $KeepData = ($response -eq 'Y')
        }
    }

    if ($KeepData) {
        Write-ColorOutput "User data will be preserved" -Type Info
    } else {
        Write-ColorOutput "User data will be removed" -Type Warning
    }
    Write-Host ""

    # Step 4: Final confirmation
    if (-not $Force) {
        Write-Host "This will uninstall LAN Dashboard from:" -ForegroundColor Yellow
        Write-Host "  $InstallPath" -ForegroundColor White
        Write-Host ""

        $response = Read-Host "Continue with uninstallation? (Y/N)"
        if ($response -ne 'Y') {
            Write-ColorOutput "Uninstallation cancelled" -Type Info
            exit 0
        }
        Write-Host ""
    }

    # Step 5: Stop service
    Write-ColorOutput "Service Management" -Type Header
    Stop-DashboardService -ServiceName "LANDashboard"
    Write-Host ""

    # Step 6: Remove service
    $servicePath = Join-Path $InstallPath "service"
    Remove-DashboardService -ServiceName "LANDashboard" -ServicePath $servicePath
    Write-Host ""

    # Step 7: Remove firewall rule
    Write-ColorOutput "Removing firewall rules..." -Type Info
    Remove-FirewallRule -RuleName "LANDashboard-HTTP"
    Write-Host ""

    # Step 8: Remove shortcuts
    Write-ColorOutput "Removing shortcuts..." -Type Info

    $desktopPath = [Environment]::GetFolderPath("CommonDesktopDirectory")
    $desktopShortcut = Join-Path $desktopPath "LAN Dashboard.url"
    Remove-Shortcut -Path $desktopShortcut -Description "Desktop shortcut"

    $startMenuPath = [Environment]::GetFolderPath("CommonPrograms")
    $startMenuFolder = Join-Path $startMenuPath "LAN Dashboard"
    if (Test-Path $startMenuFolder) {
        Remove-Item -Path $startMenuFolder -Recurse -Force
        Write-ColorOutput "Start menu folder removed" -Type Success
    }
    Write-Host ""

    # Step 9: Remove application files
    Write-ColorOutput "Removing application files..." -Type Info
    Remove-ApplicationFiles -InstallPath $InstallPath -KeepData $KeepData
    Write-Host ""

    # Success message
    Write-ColorOutput "Uninstallation Complete" -Type Header

    Write-Host "LAN Dashboard has been uninstalled successfully!" -ForegroundColor Green
    Write-Host ""

    if ($KeepData) {
        $privatePath = Join-Path $InstallPath ".private"
        if (Test-Path $privatePath) {
            Write-Host "User data preserved at:" -ForegroundColor Cyan
            Write-Host "  $privatePath" -ForegroundColor White
            Write-Host ""
            Write-Host "To completely remove all data, delete this directory manually." -ForegroundColor Yellow
        }
    } else {
        Write-Host "All application files and data have been removed." -ForegroundColor Cyan
    }

    Write-Host ""
    exit 0

} catch {
    Write-Host ""
    Write-ColorOutput "Uninstallation Failed" -Type Header
    Write-ColorOutput $_.Exception.Message -Type Error
    Write-Host ""
    Write-Host "Stack trace:" -ForegroundColor Gray
    Write-Host $_.ScriptStackTrace -ForegroundColor Gray
    Write-Host ""

    Write-Host "Some components may not have been removed." -ForegroundColor Yellow
    Write-Host "You may need to remove them manually:" -ForegroundColor Yellow
    Write-Host "  - Windows service (sc.exe delete LANDashboard)" -ForegroundColor Gray
    Write-Host "  - Firewall rule (Remove-NetFirewallRule -Name LANDashboard-HTTP)" -ForegroundColor Gray
    Write-Host "  - Installation directory ($InstallPath)" -ForegroundColor Gray
    Write-Host ""

    exit 1
}

#endregion
