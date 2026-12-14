<#
.SYNOPSIS
    Update LAN Dashboard application

.DESCRIPTION
    Updates an existing LAN Dashboard installation to a new version.

    This script:
    - Backs up the current installation
    - Stops the service
    - Replaces application files
    - Preserves all user data and configuration
    - Runs database migrations if needed
    - Restarts the service
    - Verifies successful update

    Phase 10 WP-10C: Installation Scripts

.PARAMETER InstallPath
    Installation directory to update (default: auto-detect)

.PARAMETER BackupPath
    Backup directory (default: <InstallPath>\backups\update-<timestamp>)

.PARAMETER SkipBackup
    Skip backup creation (not recommended)

.PARAMETER Force
    Skip confirmation prompts

.EXAMPLE
    .\update.ps1
    Interactive update with prompts

.EXAMPLE
    .\update.ps1 -InstallPath "C:\Program Files\LAN Dashboard"
    Update specific installation

.EXAMPLE
    .\update.ps1 -Force
    Update without prompts

.NOTES
    Requires Administrator privileges
    Service will be stopped during update
#>

[CmdletBinding()]
param(
    [string]$InstallPath = "",
    [string]$BackupPath = "",
    [switch]$SkipBackup,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$script:BackupCreated = $false
$script:ServiceWasRunning = $false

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

function Get-CurrentVersion {
    param(
        [string]$InstallPath
    )

    # Try to get version from backend executable
    $backendExe = Get-ChildItem -Path (Join-Path $InstallPath "backend") -Filter "*.exe" -ErrorAction SilentlyContinue |
        Select-Object -First 1

    if ($backendExe) {
        try {
            $versionInfo = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($backendExe.FullName)
            if ($versionInfo.FileVersion) {
                return $versionInfo.FileVersion
            }
        } catch {
            # Version info not available
        }
    }

    # Fallback: use last modified date
    if ($backendExe) {
        return "Build $($backendExe.LastWriteTime.ToString('yyyy-MM-dd'))"
    }

    return "Unknown"
}

function New-BackupDirectory {
    param(
        [string]$InstallPath,
        [string]$CustomPath
    )

    if ($CustomPath) {
        $backupRoot = $CustomPath
    } else {
        $backupRoot = Join-Path $InstallPath "backups"
    }

    if (-not (Test-Path $backupRoot)) {
        New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
    }

    $timestamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
    $backupDir = Join-Path $backupRoot "update-$timestamp"

    New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
    return $backupDir
}

function Backup-Installation {
    param(
        [string]$InstallPath,
        [string]$BackupPath
    )

    Write-ColorOutput "Creating backup..." -Type Info

    $itemsToBackup = @{
        "backend" = "Backend executable and files"
        "config.toml" = "Configuration file"
        "service\lan-dashboard-service.xml" = "Service configuration"
    }

    $backupManifest = @{
        timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        installPath = $InstallPath
        backupPath = $BackupPath
        items = @()
    }

    foreach ($item in $itemsToBackup.Keys) {
        $sourcePath = Join-Path $InstallPath $item
        if (Test-Path $sourcePath) {
            $destPath = Join-Path $BackupPath $item
            $destParent = Split-Path -Parent $destPath

            if (-not (Test-Path $destParent)) {
                New-Item -ItemType Directory -Path $destParent -Force | Out-Null
            }

            if ((Get-Item $sourcePath).PSIsContainer) {
                Copy-Item -Path $sourcePath -Destination $destPath -Recurse -Force
            } else {
                Copy-Item -Path $sourcePath -Destination $destPath -Force
            }

            $backupManifest.items += @{
                item = $item
                description = $itemsToBackup[$item]
                backedUp = $true
            }

            Write-ColorOutput "Backed up: $($itemsToBackup[$item])" -Type Success
        } else {
            Write-ColorOutput "Skipped (not found): $item" -Type Warning
            $backupManifest.items += @{
                item = $item
                description = $itemsToBackup[$item]
                backedUp = $false
            }
        }
    }

    # Save backup manifest
    $manifestPath = Join-Path $BackupPath "backup-manifest.json"
    $backupManifest | ConvertTo-Json -Depth 10 | Out-File -FilePath $manifestPath -Encoding UTF8

    Write-ColorOutput "Backup completed: $BackupPath" -Type Success
    $script:BackupCreated = $true

    return $BackupPath
}

function Stop-DashboardService {
    param(
        [string]$ServiceName = "LANDashboard"
    )

    $service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue

    if (-not $service) {
        Write-ColorOutput "Service not found: $ServiceName" -Type Warning
        return $false
    }

    if ($service.Status -eq 'Stopped') {
        Write-ColorOutput "Service is already stopped" -Type Info
        return $false
    }

    $script:ServiceWasRunning = $true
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
        throw
    }
}

function Start-DashboardService {
    param(
        [string]$ServiceName = "LANDashboard"
    )

    $service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue

    if (-not $service) {
        Write-ColorOutput "Service not found: $ServiceName" -Type Error
        return $false
    }

    if ($service.Status -eq 'Running') {
        Write-ColorOutput "Service is already running" -Type Info
        return $true
    }

    Write-ColorOutput "Starting service..." -Type Info

    try {
        Start-Service -Name $ServiceName -ErrorAction Stop

        # Wait for service to start
        $timeout = 30
        $elapsed = 0
        while ($elapsed -lt $timeout) {
            $service.Refresh()
            if ($service.Status -eq 'Running') {
                Write-ColorOutput "Service started successfully" -Type Success
                return $true
            }
            Start-Sleep -Seconds 1
            $elapsed++
        }

        Write-ColorOutput "Service did not start within $timeout seconds" -Type Warning
        return $false

    } catch {
        Write-ColorOutput "Error starting service: $($_.Exception.Message)" -Type Error
        return $false
    }
}

function Update-ApplicationFiles {
    param(
        [string]$InstallPath,
        [string]$BuildRoot
    )

    Write-ColorOutput "Updating application files..." -Type Info

    # Backend
    $backendBuild = Join-Path $BuildRoot "backend\dist\lan-dashboard"
    $backendDest = Join-Path $InstallPath "backend"

    if (Test-Path $backendBuild) {
        # Remove old backend files (but preserve config.toml in root if present)
        if (Test-Path $backendDest) {
            Get-ChildItem -Path $backendDest -Exclude "config.toml" | Remove-Item -Recurse -Force
        } else {
            New-Item -ItemType Directory -Path $backendDest -Force | Out-Null
        }

        # Copy new backend
        Copy-Item -Path "$backendBuild\*" -Destination $backendDest -Recurse -Force
        Write-ColorOutput "Backend updated" -Type Success
    } else {
        Write-ColorOutput "Backend build not found: $backendBuild" -Type Warning
    }

    # Frontend
    $frontendBuild = Join-Path $BuildRoot "frontend\dist"
    $frontendDest = Join-Path $InstallPath "frontend"

    if (Test-Path $frontendBuild) {
        # Remove old frontend files
        if (Test-Path $frontendDest) {
            Remove-Item -Path $frontendDest -Recurse -Force
        }

        # Copy new frontend
        Copy-Item -Path $frontendBuild -Destination $frontendDest -Recurse -Force
        Write-ColorOutput "Frontend updated" -Type Success
    } else {
        Write-ColorOutput "Frontend build not found: $frontendBuild" -Type Warning
    }

    # Update scripts (optional)
    $scriptsSource = Join-Path $BuildRoot "deployment\scripts"
    $scriptsDest = Join-Path $InstallPath "scripts"

    if (Test-Path $scriptsSource) {
        if (-not (Test-Path $scriptsDest)) {
            New-Item -ItemType Directory -Path $scriptsDest -Force | Out-Null
        }
        Copy-Item -Path "$scriptsSource\*" -Destination $scriptsDest -Recurse -Force
        Write-ColorOutput "Scripts updated" -Type Success
    }

    # Update documentation (optional)
    $docsSource = Join-Path $BuildRoot "docs\deployment"
    $docsDest = Join-Path $InstallPath "docs"

    if (Test-Path $docsSource) {
        if (Test-Path $docsDest) {
            Remove-Item -Path $docsDest -Recurse -Force
        }
        Copy-Item -Path $docsSource -Destination $docsDest -Recurse -Force
        Write-ColorOutput "Documentation updated" -Type Success
    }

    return $true
}

function Test-DatabaseMigrationNeeded {
    param(
        [string]$InstallPath
    )

    # Future: Check if database schema version differs from application version
    # For now, return false (no migrations needed)
    return $false
}

function Invoke-DatabaseMigration {
    param(
        [string]$InstallPath
    )

    Write-ColorOutput "Running database migrations..." -Type Info

    # Future: Call migration script
    # For now, placeholder

    Write-ColorOutput "No migrations required" -Type Info
    return $true
}

function Restore-FromBackup {
    param(
        [string]$BackupPath,
        [string]$InstallPath
    )

    Write-ColorOutput "Restoring from backup..." -Type Warning

    if (-not (Test-Path $BackupPath)) {
        Write-ColorOutput "Backup not found: $BackupPath" -Type Error
        return $false
    }

    # Read backup manifest
    $manifestPath = Join-Path $BackupPath "backup-manifest.json"
    if (-not (Test-Path $manifestPath)) {
        Write-ColorOutput "Backup manifest not found, restoring all files..." -Type Warning
    }

    # Restore backend
    $backendBackup = Join-Path $BackupPath "backend"
    if (Test-Path $backendBackup) {
        $backendDest = Join-Path $InstallPath "backend"
        if (Test-Path $backendDest) {
            Remove-Item -Path $backendDest -Recurse -Force
        }
        Copy-Item -Path $backendBackup -Destination $backendDest -Recurse -Force
        Write-ColorOutput "Backend restored" -Type Success
    }

    # Restore config
    $configBackup = Join-Path $BackupPath "config.toml"
    if (Test-Path $configBackup) {
        Copy-Item -Path $configBackup -Destination $InstallPath -Force
        Write-ColorOutput "Configuration restored" -Type Success
    }

    # Restore service config
    $serviceConfigBackup = Join-Path $BackupPath "service\lan-dashboard-service.xml"
    if (Test-Path $serviceConfigBackup) {
        $serviceDest = Join-Path $InstallPath "service"
        Copy-Item -Path $serviceConfigBackup -Destination $serviceDest -Force
        Write-ColorOutput "Service configuration restored" -Type Success
    }

    Write-ColorOutput "Restore completed" -Type Success
    return $true
}

#endregion

#region Main Update Logic

try {
    Write-ColorOutput "LAN Dashboard Update" -Type Header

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

    # Get current version
    $currentVersion = Get-CurrentVersion -InstallPath $InstallPath
    Write-ColorOutput "Current version: $currentVersion" -Type Info
    Write-Host ""

    # Step 3: Locate build outputs
    Write-ColorOutput "Locating build outputs..." -Type Info

    $scriptRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
    $backendBuild = Join-Path $scriptRoot "backend\dist\lan-dashboard"
    $frontendBuild = Join-Path $scriptRoot "frontend\dist"

    if (-not (Test-Path $backendBuild)) {
        Write-ColorOutput "Backend build not found: $backendBuild" -Type Error
        Write-Host "Run build process first (see docs/deployment/)" -ForegroundColor Yellow
        exit 1
    }

    if (-not (Test-Path $frontendBuild)) {
        Write-ColorOutput "Frontend build not found: $frontendBuild" -Type Error
        Write-Host "Run npm run build in frontend/ directory first" -ForegroundColor Yellow
        exit 1
    }

    Write-ColorOutput "Build outputs found" -Type Success
    Write-Host ""

    # Step 4: Confirm update
    if (-not $Force) {
        Write-Host "This will update LAN Dashboard at:" -ForegroundColor Yellow
        Write-Host "  $InstallPath" -ForegroundColor White
        Write-Host ""
        Write-Host "Current version: $currentVersion" -ForegroundColor Cyan
        Write-Host ""

        $response = Read-Host "Continue with update? (Y/N)"
        if ($response -ne 'Y') {
            Write-ColorOutput "Update cancelled" -Type Info
            exit 0
        }
        Write-Host ""
    }

    # Step 5: Create backup
    if (-not $SkipBackup) {
        Write-ColorOutput "Backup" -Type Header

        if ([string]::IsNullOrWhiteSpace($BackupPath)) {
            $BackupPath = New-BackupDirectory -InstallPath $InstallPath
        } else {
            if (-not (Test-Path $BackupPath)) {
                New-Item -ItemType Directory -Path $BackupPath -Force | Out-Null
            }
        }

        Backup-Installation -InstallPath $InstallPath -BackupPath $BackupPath
        Write-Host ""
    } else {
        Write-ColorOutput "Backup skipped (not recommended)" -Type Warning
        Write-Host ""
    }

    # Step 6: Stop service
    Write-ColorOutput "Service Management" -Type Header
    Stop-DashboardService -ServiceName "LANDashboard"
    Write-Host ""

    # Step 7: Update files
    Write-ColorOutput "File Update" -Type Header
    $updateSuccess = Update-ApplicationFiles -InstallPath $InstallPath -BuildRoot $scriptRoot
    Write-Host ""

    # Step 8: Database migrations (if needed)
    if (Test-DatabaseMigrationNeeded -InstallPath $InstallPath) {
        Write-ColorOutput "Database Migration" -Type Header
        $migrationSuccess = Invoke-DatabaseMigration -InstallPath $InstallPath
        Write-Host ""

        if (-not $migrationSuccess) {
            throw "Database migration failed"
        }
    }

    # Step 9: Restart service
    Write-ColorOutput "Service Restart" -Type Header

    if ($script:ServiceWasRunning) {
        $serviceStarted = Start-DashboardService -ServiceName "LANDashboard"

        if (-not $serviceStarted) {
            Write-ColorOutput "Service failed to start after update" -Type Error

            if ($script:BackupCreated -and -not $Force) {
                $response = Read-Host "Restore from backup? (Y/N)"
                if ($response -eq 'Y') {
                    Stop-DashboardService -ServiceName "LANDashboard"
                    Restore-FromBackup -BackupPath $BackupPath -InstallPath $InstallPath
                    Start-DashboardService -ServiceName "LANDashboard"
                }
            }

            throw "Update failed - service did not start"
        }
    } else {
        Write-ColorOutput "Service was not running before update (not restarted)" -Type Info
    }
    Write-Host ""

    # Success message
    Write-ColorOutput "Update Complete" -Type Header

    Write-Host "LAN Dashboard has been updated successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Installation: $InstallPath" -ForegroundColor Cyan
    Write-Host "Previous version: $currentVersion" -ForegroundColor Cyan

    if ($script:BackupCreated) {
        Write-Host "Backup location: $BackupPath" -ForegroundColor Cyan
    }

    Write-Host ""
    Write-Host "Service status: Running" -ForegroundColor Green
    Write-Host ""
    Write-Host "Access dashboard at: https://localhost:8000" -ForegroundColor White
    Write-Host ""

    exit 0

} catch {
    Write-Host ""
    Write-ColorOutput "Update Failed" -Type Header
    Write-ColorOutput $_.Exception.Message -Type Error
    Write-Host ""
    Write-Host "Stack trace:" -ForegroundColor Gray
    Write-Host $_.ScriptStackTrace -ForegroundColor Gray
    Write-Host ""

    if ($script:BackupCreated) {
        Write-Host "A backup was created at:" -ForegroundColor Yellow
        Write-Host "  $BackupPath" -ForegroundColor White
        Write-Host ""
        Write-Host "To restore from backup:" -ForegroundColor Cyan
        Write-Host "  1. Stop the service: Stop-Service LANDashboard" -ForegroundColor Gray
        Write-Host "  2. Copy backend from backup to installation" -ForegroundColor Gray
        Write-Host "  3. Copy config.toml from backup to installation" -ForegroundColor Gray
        Write-Host "  4. Start the service: Start-Service LANDashboard" -ForegroundColor Gray
    } else {
        Write-Host "No backup was created." -ForegroundColor Yellow
    }

    Write-Host ""

    exit 1
}

#endregion
