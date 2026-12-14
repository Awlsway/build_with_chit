<#
.SYNOPSIS
    Install LAN Dashboard application

.DESCRIPTION
    Interactive installation script for LAN Dashboard.

    This script:
    - Validates system prerequisites (Windows, .NET, ACE driver)
    - Prompts for installation paths and configuration
    - Copies application files from build outputs
    - Initializes databases
    - Configures Windows service
    - Creates shortcuts and firewall rules

    Phase 10 WP-10C: Installation Scripts

.PARAMETER InstallPath
    Installation directory (default: C:\Program Files\LAN Dashboard)

.PARAMETER Unattended
    Run in unattended mode (requires all parameters)

.PARAMETER MISPath
    Path to MIS database (required for unattended)

.PARAMETER LMISPath
    Path to LMIS database (required for unattended)

.PARAMETER ReportingYear
    Default reporting year (default: current year)

.EXAMPLE
    .\install.ps1
    Interactive installation with prompts

.EXAMPLE
    .\install.ps1 -InstallPath "D:\LAN Dashboard" -MISPath "D:\data\MIS.accdb" -LMISPath "D:\data\LMIS.accdb"
    Install to custom location with specified database paths

.NOTES
    Requires Administrator privileges
    Safe to run multiple times (will detect existing installation)
#>

[CmdletBinding()]
param(
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",
    [switch]$Unattended,
    [string]$MISPath = "",
    [string]$LMISPath = "",
    [int]$ReportingYear = 0
)

$ErrorActionPreference = "Stop"
$script:InstallSuccessful = $false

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

function Test-WindowsVersion {
    $os = Get-CimInstance Win32_OperatingSystem
    $version = [version]$os.Version

    # Windows 10 (10.0), Windows 11 (10.0.22000+), Server 2019 (10.0.17763), Server 2022 (10.0.20348)
    if ($version.Major -lt 10) {
        return $false
    }

    # Check for supported builds
    $supportedBuilds = @(
        @{ Name = "Windows 10"; MinBuild = 10240 },
        @{ Name = "Windows 11"; MinBuild = 22000 },
        @{ Name = "Windows Server 2019"; MinBuild = 17763 },
        @{ Name = "Windows Server 2022"; MinBuild = 20348 }
    )

    foreach ($build in $supportedBuilds) {
        if ($version.Build -ge $build.MinBuild) {
            Write-ColorOutput "Detected: $($os.Caption) (Build $($version.Build))" -Type Success
            return $true
        }
    }

    return $false
}

function Test-DotNetFramework {
    # Check for .NET Framework 4.6.1 or later (required by WinSW)
    $release = Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full' -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty Release -ErrorAction SilentlyContinue

    if (-not $release) {
        return $false
    }

    # .NET 4.6.1 = 394254, 4.8 = 528040
    if ($release -ge 394254) {
        $versionMap = @{
            528040 = "4.8"
            461808 = "4.7.2"
            461308 = "4.7.1"
            460798 = "4.7"
            394802 = "4.6.2"
            394254 = "4.6.1"
        }

        $detectedVersion = "4.6.1+"
        foreach ($ver in $versionMap.GetEnumerator() | Sort-Object -Property Key -Descending) {
            if ($release -ge $ver.Key) {
                $detectedVersion = $ver.Value
                break
            }
        }

        Write-ColorOutput ".NET Framework $detectedVersion detected (Release: $release)" -Type Success
        return $true
    }

    return $false
}

function Test-AceDriver {
    # Check registry for Microsoft.ACE.OLEDB.16.0 provider
    $aceKeys = @(
        'HKLM:\SOFTWARE\Classes\Microsoft.ACE.OLEDB.16.0',
        'HKLM:\SOFTWARE\Classes\CLSID\{3BE786A0-0366-4F5C-9434-25CF162E475E}',
        'HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\REGISTRY\MACHINE\Software\Classes\Microsoft.ACE.OLEDB.16.0'
    )

    foreach ($key in $aceKeys) {
        if (Test-Path $key) {
            Write-ColorOutput "Microsoft Access Database Engine (ACE) driver found" -Type Success
            return $true
        }
    }

    return $false
}

function Show-AceDriverInstructions {
    Write-ColorOutput "Microsoft Access Database Engine (ACE) driver is required but not found" -Type Error
    Write-Host ""
    Write-Host "The ACE driver is required to read Access database files (.accdb)." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Download and install from:" -ForegroundColor Cyan
    Write-Host "  https://www.microsoft.com/en-us/download/details.aspx?id=54920" -ForegroundColor White
    Write-Host ""
    Write-Host "Important:" -ForegroundColor Yellow
    Write-Host "  - Download the x64 version (AccessDatabaseEngine_X64.exe)" -ForegroundColor White
    Write-Host "  - If you have 32-bit Office installed, you may need to use /passive flag" -ForegroundColor White
    Write-Host "  - After installation, run this script again" -ForegroundColor White
    Write-Host ""

    if (-not $Unattended) {
        $response = Read-Host "Press Enter after installing ACE driver, or 'Q' to quit"
        if ($response -eq 'Q') {
            return $false
        }

        # Recheck
        if (Test-AceDriver) {
            return $true
        } else {
            Write-ColorOutput "ACE driver still not detected" -Type Error
            return $false
        }
    }

    return $false
}

function Get-ValidPath {
    param(
        [string]$Prompt,
        [string]$DefaultValue,
        [switch]$MustExist,
        [switch]$File,
        [switch]$Directory
    )

    while ($true) {
        if ($DefaultValue) {
            $input = Read-Host "$Prompt [$DefaultValue]"
            if ([string]::IsNullOrWhiteSpace($input)) {
                $input = $DefaultValue
            }
        } else {
            $input = Read-Host $Prompt
        }

        if ([string]::IsNullOrWhiteSpace($input)) {
            Write-ColorOutput "Path cannot be empty" -Type Warning
            continue
        }

        # Expand environment variables
        $expandedPath = [System.Environment]::ExpandEnvironmentVariables($input)

        if ($MustExist) {
            if (-not (Test-Path $expandedPath)) {
                Write-ColorOutput "Path does not exist: $expandedPath" -Type Warning
                continue
            }

            if ($File -and -not (Test-Path $expandedPath -PathType Leaf)) {
                Write-ColorOutput "Path is not a file: $expandedPath" -Type Warning
                continue
            }

            if ($Directory -and -not (Test-Path $expandedPath -PathType Container)) {
                Write-ColorOutput "Path is not a directory: $expandedPath" -Type Warning
                continue
            }
        }

        return $expandedPath
    }
}

function Copy-BuildFiles {
    param(
        [string]$Source,
        [string]$Destination,
        [string]$Description
    )

    Write-ColorOutput "Copying $Description..." -Type Info

    if (-not (Test-Path $Source)) {
        throw "Source not found: $Source"
    }

    if (-not (Test-Path $Destination)) {
        New-Item -ItemType Directory -Path $Destination -Force | Out-Null
    }

    # Copy all files recursively
    Copy-Item -Path "$Source\*" -Destination $Destination -Recurse -Force

    $fileCount = (Get-ChildItem -Path $Destination -Recurse -File).Count
    Write-ColorOutput "$Description copied ($fileCount files)" -Type Success
}

function New-ConfigFile {
    param(
        [string]$TemplatePath,
        [string]$OutputPath,
        [hashtable]$Variables
    )

    if (-not (Test-Path $TemplatePath)) {
        throw "Config template not found: $TemplatePath"
    }

    $content = Get-Content -Path $TemplatePath -Raw

    foreach ($key in $Variables.Keys) {
        $placeholder = "{{$key}}"
        $content = $content -replace [regex]::Escape($placeholder), $Variables[$key]
    }

    $content | Out-File -FilePath $OutputPath -Encoding UTF8 -Force
    Write-ColorOutput "Configuration file created: $OutputPath" -Type Success
}

function New-DesktopShortcut {
    param(
        [string]$TargetUrl,
        [string]$ShortcutName
    )

    $desktopPath = [Environment]::GetFolderPath("CommonDesktopDirectory")
    $shortcutPath = Join-Path $desktopPath "$ShortcutName.url"

    $content = @"
[InternetShortcut]
URL=$TargetUrl
IconIndex=0
"@

    $content | Out-File -FilePath $shortcutPath -Encoding ASCII -Force
    Write-ColorOutput "Desktop shortcut created" -Type Success
}

function New-StartMenuEntry {
    param(
        [string]$TargetUrl,
        [string]$FolderName,
        [string]$ShortcutName
    )

    $startMenuPath = [Environment]::GetFolderPath("CommonPrograms")
    $folderPath = Join-Path $startMenuPath $FolderName

    if (-not (Test-Path $folderPath)) {
        New-Item -ItemType Directory -Path $folderPath -Force | Out-Null
    }

    $shortcutPath = Join-Path $folderPath "$ShortcutName.url"

    $content = @"
[InternetShortcut]
URL=$TargetUrl
IconIndex=0
"@

    $content | Out-File -FilePath $shortcutPath -Encoding ASCII -Force
    Write-ColorOutput "Start menu entry created" -Type Success
}

function Add-FirewallRule {
    param(
        [string]$RuleName,
        [int]$Port,
        [string]$DisplayName
    )

    # Check if rule already exists
    $existingRule = Get-NetFirewallRule -Name $RuleName -ErrorAction SilentlyContinue

    if ($existingRule) {
        Write-ColorOutput "Firewall rule already exists: $DisplayName" -Type Info
        return
    }

    # Create new rule
    New-NetFirewallRule -Name $RuleName `
        -DisplayName $DisplayName `
        -Direction Inbound `
        -Action Allow `
        -Protocol TCP `
        -LocalPort $Port `
        -Profile Any `
        -Enabled True | Out-Null

    Write-ColorOutput "Firewall rule created for port $Port" -Type Success
}

function Install-WindowsService {
    param(
        [string]$ServicePath,
        [string]$ServiceName,
        [string]$DisplayName,
        [string]$Description
    )

    # Check if service already exists
    $existingService = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue

    if ($existingService) {
        Write-ColorOutput "Service already exists: $DisplayName" -Type Warning
        Write-ColorOutput "Use update.ps1 to update an existing installation" -Type Info
        return $false
    }

    # Install service using WinSW
    $serviceExe = Join-Path $ServicePath "lan-dashboard-service.exe"

    if (-not (Test-Path $serviceExe)) {
        throw "Service executable not found: $serviceExe"
    }

    # Run WinSW install command
    $installResult = & $serviceExe install

    if ($LASTEXITCODE -ne 0) {
        throw "Service installation failed with exit code: $LASTEXITCODE"
    }

    Write-ColorOutput "Windows service installed: $DisplayName" -Type Success
    return $true
}

function Start-InstalledService {
    param(
        [string]$ServiceName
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
    Start-Service -Name $ServiceName

    # Wait for service to start (max 30 seconds)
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
}

#endregion

#region Main Installation Logic

try {
    Write-ColorOutput "LAN Dashboard Installation" -Type Header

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

    # Step 2: Validate Windows version
    Write-ColorOutput "Validating Windows version..." -Type Info
    if (-not (Test-WindowsVersion)) {
        Write-ColorOutput "Unsupported Windows version" -Type Error
        Write-Host "LAN Dashboard requires Windows 10, Windows 11, Server 2019, or Server 2022" -ForegroundColor Yellow
        exit 1
    }
    Write-Host ""

    # Step 3: Check .NET Framework
    Write-ColorOutput "Checking .NET Framework..." -Type Info
    if (-not (Test-DotNetFramework)) {
        Write-ColorOutput ".NET Framework 4.6.1 or later is required" -Type Error
        Write-Host ""
        Write-Host "Download from: https://dotnet.microsoft.com/download/dotnet-framework" -ForegroundColor Yellow
        exit 1
    }
    Write-Host ""

    # Step 4: Check ACE driver
    Write-ColorOutput "Checking Microsoft Access Database Engine..." -Type Info
    if (-not (Test-AceDriver)) {
        if (-not (Show-AceDriverInstructions)) {
            Write-ColorOutput "Installation cannot proceed without ACE driver" -Type Error
            exit 1
        }
    }
    Write-Host ""

    # Step 5: Gather installation paths
    Write-ColorOutput "Configuration" -Type Header

    # Installation path
    if (-not $Unattended) {
        Write-Host "Installation directory (where application files will be copied):" -ForegroundColor Cyan
        $InstallPath = Get-ValidPath -Prompt "Install to" -DefaultValue $InstallPath
    }

    # Check if path already exists
    if (Test-Path $InstallPath) {
        $existingFiles = Get-ChildItem -Path $InstallPath -ErrorAction SilentlyContinue
        if ($existingFiles) {
            Write-ColorOutput "Installation directory already exists and is not empty" -Type Warning
            if (-not $Unattended) {
                $response = Read-Host "Continue with existing directory? (Y/N)"
                if ($response -ne 'Y') {
                    Write-ColorOutput "Installation cancelled" -Type Info
                    exit 0
                }
            }
        }
    }

    Write-ColorOutput "Installation path: $InstallPath" -Type Info
    Write-Host ""

    # MIS database path
    if (-not $Unattended) {
        Write-Host "MIS database file (must be an Access .accdb file):" -ForegroundColor Cyan
        $MISPath = Get-ValidPath -Prompt "MIS database path" -MustExist -File
    }

    if (-not (Test-Path $MISPath)) {
        Write-ColorOutput "MIS database not found: $MISPath" -Type Error
        exit 1
    }
    Write-ColorOutput "MIS database: $MISPath" -Type Info

    # LMIS database path
    if (-not $Unattended) {
        Write-Host "LMIS database file (must be an Access .accdb file):" -ForegroundColor Cyan
        $LMISPath = Get-ValidPath -Prompt "LMIS database path" -MustExist -File
    }

    if (-not (Test-Path $LMISPath)) {
        Write-ColorOutput "LMIS database not found: $LMISPath" -Type Error
        exit 1
    }
    Write-ColorOutput "LMIS database: $LMISPath" -Type Info

    # Reporting year
    if ($ReportingYear -eq 0) {
        if (-not $Unattended) {
            $currentYear = (Get-Date).Year
            $yearInput = Read-Host "Default reporting year [$currentYear]"
            if ([string]::IsNullOrWhiteSpace($yearInput)) {
                $ReportingYear = $currentYear
            } else {
                $ReportingYear = [int]$yearInput
            }
        } else {
            $ReportingYear = (Get-Date).Year
        }
    }
    Write-ColorOutput "Reporting year: $ReportingYear" -Type Info
    Write-Host ""

    # Step 6: Locate build outputs
    Write-ColorOutput "Locating build outputs..." -Type Info

    $scriptRoot = Split-Path -Parent $PSScriptRoot
    $backendBuild = Join-Path $scriptRoot "backend\dist\lan-dashboard"
    $frontendBuild = Join-Path $scriptRoot "frontend\dist"
    $winswSource = Join-Path $scriptRoot "dist\KscPhase1-DashboardTest\service-wrapper\WinSW.NET461.exe"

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

    if (-not (Test-Path $winswSource)) {
        Write-ColorOutput "WinSW executable not found: $winswSource" -Type Error
        exit 1
    }

    Write-ColorOutput "All build outputs found" -Type Success
    Write-Host ""

    # Step 7: Create installation directory structure
    Write-ColorOutput "File Installation" -Type Header

    $backendDest = Join-Path $InstallPath "backend"
    $frontendDest = Join-Path $InstallPath "frontend"
    $serviceDest = Join-Path $InstallPath "service"
    $scriptsDest = Join-Path $InstallPath "scripts"
    $docsDest = Join-Path $InstallPath "docs"

    # Copy backend
    Copy-BuildFiles -Source $backendBuild -Destination $backendDest -Description "Backend"

    # Copy frontend
    Copy-BuildFiles -Source $frontendBuild -Destination $frontendDest -Description "Frontend"

    # Copy WinSW and service configuration
    if (-not (Test-Path $serviceDest)) {
        New-Item -ItemType Directory -Path $serviceDest -Force | Out-Null
    }

    Copy-Item -Path $winswSource -Destination (Join-Path $serviceDest "lan-dashboard-service.exe") -Force
    Copy-Item -Path (Join-Path $scriptRoot "service\lan-dashboard-service.xml") -Destination $serviceDest -Force
    Write-ColorOutput "Service files copied" -Type Success

    # Copy scripts
    if (-not (Test-Path $scriptsDest)) {
        New-Item -ItemType Directory -Path $scriptsDest -Force | Out-Null
    }

    $deploymentScripts = Join-Path $scriptRoot "deployment\scripts"
    if (Test-Path $deploymentScripts) {
        Copy-Item -Path "$deploymentScripts\*" -Destination $scriptsDest -Recurse -Force
        Write-ColorOutput "Management scripts copied" -Type Success
    }

    # Copy documentation
    $docsSource = Join-Path $scriptRoot "docs\deployment"
    if (Test-Path $docsSource) {
        Copy-BuildFiles -Source $docsSource -Destination $docsDest -Description "Documentation"
    }

    Write-Host ""

    # Step 8: Create configuration file
    Write-ColorOutput "Creating configuration..." -Type Info

    $configTemplate = Join-Path $scriptRoot "deployment\config.template.toml"
    $configOutput = Join-Path $InstallPath "config.toml"
    $storageRoot = Join-Path $InstallPath ".private"

    # Normalize paths for TOML (forward slashes, escape backslashes)
    $misPathNormalized = $MISPath -replace '\\', '/'
    $lmisPathNormalized = $LMISPath -replace '\\', '/'
    $storageRootNormalized = $storageRoot -replace '\\', '/'

    $configVars = @{
        MIS_PATH = $misPathNormalized
        LMIS_PATH = $lmisPathNormalized
        STORAGE_ROOT = $storageRootNormalized
        REPORTING_YEAR = $ReportingYear
    }

    New-ConfigFile -TemplatePath $configTemplate -OutputPath $configOutput -Variables $configVars
    Write-Host ""

    # Step 9: Initialize databases
    Write-ColorOutput "Database Initialization" -Type Header

    $initScript = Join-Path $scriptsDest "init-databases.ps1"
    if (Test-Path $initScript) {
        & $initScript -InstallPath $InstallPath -Verify

        if ($LASTEXITCODE -ne 0) {
            throw "Database initialization failed"
        }
    } else {
        Write-ColorOutput "Database initialization script not found, skipping" -Type Warning
    }
    Write-Host ""

    # Step 10: Configure Windows service
    Write-ColorOutput "Service Configuration" -Type Header

    $serviceInstalled = Install-WindowsService `
        -ServicePath $serviceDest `
        -ServiceName "LANDashboard" `
        -DisplayName "LAN Dashboard" `
        -Description "LAN Dashboard Backend Service"

    if (-not $serviceInstalled) {
        Write-ColorOutput "Service configuration skipped (already exists)" -Type Info
    }
    Write-Host ""

    # Step 11: Configure firewall
    Write-ColorOutput "Configuring firewall..." -Type Info

    Add-FirewallRule `
        -RuleName "LANDashboard-HTTP" `
        -Port 8000 `
        -DisplayName "LAN Dashboard (HTTP)"

    Write-Host ""

    # Step 12: Create shortcuts
    Write-ColorOutput "Creating shortcuts..." -Type Info

    New-DesktopShortcut `
        -TargetUrl "https://localhost:8000" `
        -ShortcutName "LAN Dashboard"

    New-StartMenuEntry `
        -TargetUrl "https://localhost:8000" `
        -FolderName "LAN Dashboard" `
        -ShortcutName "LAN Dashboard"

    Write-Host ""

    # Step 13: Start service (optional)
    if (-not $Unattended) {
        $response = Read-Host "Start LAN Dashboard service now? (Y/N)"
        if ($response -eq 'Y') {
            Start-InstalledService -ServiceName "LANDashboard"
        }
    }

    # Mark installation as successful
    $script:InstallSuccessful = $true

    # Final message
    Write-ColorOutput "Installation Complete" -Type Header

    Write-Host "LAN Dashboard has been installed successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Installation directory: $InstallPath" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Yellow
    Write-Host "  1. If not already started, start the service:" -ForegroundColor White
    Write-Host "     Start-Service LANDashboard" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  2. Open your browser and navigate to:" -ForegroundColor White
    Write-Host "     https://localhost:8000" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  3. Complete first-admin setup (required on first run)" -ForegroundColor White
    Write-Host ""
    Write-Host "  4. Configure backup password:" -ForegroundColor White
    Write-Host "     .\scripts\configure-backup.ps1" -ForegroundColor Gray
    Write-Host ""
    Write-Host "For more information, see: $docsDest" -ForegroundColor Cyan
    Write-Host ""

    exit 0

} catch {
    Write-Host ""
    Write-ColorOutput "Installation Failed" -Type Header
    Write-ColorOutput $_.Exception.Message -Type Error
    Write-Host ""
    Write-Host "Stack trace:" -ForegroundColor Gray
    Write-Host $_.ScriptStackTrace -ForegroundColor Gray
    Write-Host ""

    if (-not $script:InstallSuccessful) {
        Write-Host "Installation was not completed successfully." -ForegroundColor Yellow
        Write-Host "Partial installation files may remain in: $InstallPath" -ForegroundColor Yellow
        Write-Host "You can safely delete this directory and try again." -ForegroundColor Yellow
        Write-Host ""
    }

    exit 1
}

#endregion
