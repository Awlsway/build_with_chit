#Requires -RunAsAdministrator
<#
.SYNOPSIS
    LAN Dashboard Installation Script
.DESCRIPTION
    Installs the LAN Dashboard application as a Windows service with all required components.
.PARAMETER InstallPath
    Installation directory (default: C:\Program Files\LAN Dashboard)
.PARAMETER SkipFirewall
    Skip firewall rule configuration
.PARAMETER SkipShortcuts
    Skip desktop and start menu shortcuts
.EXAMPLE
    .\install.ps1
.EXAMPLE
    .\install.ps1 -InstallPath "D:\Applications\LAN Dashboard"
#>

param(
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",
    [switch]$SkipFirewall,
    [switch]$SkipShortcuts
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# Script constants
$SERVICE_NAME = "LANDashboard"
$SERVICE_DISPLAY_NAME = "LAN Dashboard"
$SERVICE_DESCRIPTION = "LAN Dashboard Backend Service - Health facility monitoring and reporting system"
$BACKEND_PORT = 8000
$HTTPS_PORT = 3443
$MIN_RAM_GB = 2
$MIN_DISK_MB = 500
$REQUIRED_NET_VERSION = 394254  # .NET Framework 4.6.1

# Color output functions
function Write-Success { param([string]$Message) Write-Host "✓ $Message" -ForegroundColor Green }
function Write-Info { param([string]$Message) Write-Host "ℹ $Message" -ForegroundColor Cyan }
function Write-Warning { param([string]$Message) Write-Host "⚠ $Message" -ForegroundColor Yellow }
function Write-Failure { param([string]$Message) Write-Host "✗ $Message" -ForegroundColor Red }

# Banner
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "    LAN Dashboard Installation" -ForegroundColor Cyan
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

# Validate system requirements
Write-Host ""
Write-Info "Validating system requirements..."

# Check Windows version
$osVersion = [System.Environment]::OSVersion.Version
$validOS = $false
if ($osVersion.Major -eq 10 -and $osVersion.Build -ge 10240) {
    Write-Success "Windows 10/11 detected (Build $($osVersion.Build))"
    $validOS = $true
} elseif ($osVersion.Major -eq 10 -and $osVersion.Build -ge 17763) {
    Write-Success "Windows Server 2019/2022 detected (Build $($osVersion.Build))"
    $validOS = $true
}

if (-not $validOS) {
    Write-Failure "Unsupported Windows version: $($osVersion.Major).$($osVersion.Minor) (Build $($osVersion.Build))"
    Write-Host "Required: Windows 10/11 or Windows Server 2019/2022"
    exit 1
}

# Check .NET Framework
$netVersion = Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full" -ErrorAction SilentlyContinue
if ($null -eq $netVersion -or $netVersion.Release -lt $REQUIRED_NET_VERSION) {
    Write-Failure ".NET Framework 4.6.1 or higher is required"
    Write-Host "Download from: https://dotnet.microsoft.com/download/dotnet-framework"
    exit 1
}
Write-Success ".NET Framework $($netVersion.Version) detected (Release $($netVersion.Release))"

# Check Microsoft Access Database Engine
$aceInstalled = $false
$aceKeys = @(
    "HKLM:\SOFTWARE\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE",
    "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE"
)
foreach ($key in $aceKeys) {
    if (Test-Path $key) {
        $aceInstalled = $true
        break
    }
}

if (-not $aceInstalled) {
    Write-Warning "Microsoft Access Database Engine not detected"
    Write-Host "The application requires Microsoft Access Database Engine 2016 (64-bit) to read MIS/LMIS databases."
    Write-Host "Download from: https://www.microsoft.com/en-us/download/details.aspx?id=54920"
    Write-Host ""
    $continue = Read-Host "Continue installation anyway? (y/N)"
    if ($continue -ne 'y' -and $continue -ne 'Y') {
        Write-Info "Installation cancelled"
        exit 0
    }
} else {
    Write-Success "Microsoft Access Database Engine detected"
}

# Check RAM
$totalRAM = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)
if ($totalRAM -lt $MIN_RAM_GB) {
    Write-Warning "Only ${totalRAM} GB RAM detected (minimum ${MIN_RAM_GB} GB recommended)"
} else {
    Write-Success "${totalRAM} GB RAM detected"
}

# Check disk space
$installDrive = Split-Path $InstallPath -Qualifier
$disk = Get-PSDrive $installDrive.TrimEnd(':') -ErrorAction SilentlyContinue
if ($null -eq $disk) {
    Write-Failure "Installation drive $installDrive not found"
    exit 1
}
$freeMB = [math]::Round($disk.Free / 1MB, 0)
if ($freeMB -lt $MIN_DISK_MB) {
    Write-Failure "Insufficient disk space: ${freeMB} MB available, ${MIN_DISK_MB} MB required"
    exit 1
}
Write-Success "${freeMB} MB disk space available"

# Confirm installation path
Write-Host ""
Write-Info "Installation directory: $InstallPath"
if (Test-Path $InstallPath) {
    Write-Warning "Directory already exists"
    $overwrite = Read-Host "Overwrite existing installation? This will stop the service if running. (y/N)"
    if ($overwrite -ne 'y' -and $overwrite -ne 'Y') {
        Write-Info "Installation cancelled"
        exit 0
    }

    # Stop service if running
    $existingService = Get-Service -Name $SERVICE_NAME -ErrorAction SilentlyContinue
    if ($existingService -and $existingService.Status -eq 'Running') {
        Write-Info "Stopping existing service..."
        Stop-Service -Name $SERVICE_NAME -Force
        Write-Success "Service stopped"
    }
} else {
    $confirm = Read-Host "Proceed with installation? (Y/n)"
    if ($confirm -eq 'n' -or $confirm -eq 'N') {
        Write-Info "Installation cancelled"
        exit 0
    }
}

# Determine source directory (where this script is located)
$sourceDir = Split-Path -Parent $PSCommandPath
$repoRoot = Split-Path -Parent $sourceDir

# Validate source files exist
Write-Host ""
Write-Info "Validating installation source files..."
$requiredFiles = @(
    "$repoRoot\backend\lan-dashboard-backend.exe",
    "$repoRoot\frontend\dist\index.html",
    "$repoRoot\service\winsw.exe",
    "$repoRoot\service\lan-dashboard-service.xml",
    "$repoRoot\config.production.toml"
)

$missingFiles = @()
foreach ($file in $requiredFiles) {
    if (-not (Test-Path $file)) {
        $missingFiles += $file
    }
}

if ($missingFiles.Count -gt 0) {
    Write-Failure "Missing required installation files:"
    foreach ($file in $missingFiles) {
        Write-Host "  - $file" -ForegroundColor Red
    }
    Write-Host ""
    Write-Host "Please ensure the application has been built and packaged correctly."
    exit 1
}
Write-Success "All required files found"

# Create installation directory
Write-Host ""
Write-Info "Creating installation directory..."
New-Item -ItemType Directory -Path $InstallPath -Force | Out-Null
Write-Success "Installation directory created"

# Copy backend files
Write-Info "Copying backend files..."
$backendDir = Join-Path $InstallPath "backend"
New-Item -ItemType Directory -Path $backendDir -Force | Out-Null
Copy-Item "$repoRoot\backend\lan-dashboard-backend.exe" $backendDir -Force
Write-Success "Backend files copied"

# Copy frontend files
Write-Info "Copying frontend files..."
$frontendDir = Join-Path $InstallPath "frontend"
New-Item -ItemType Directory -Path $frontendDir -Force | Out-Null
Copy-Item "$repoRoot\frontend\dist\*" $frontendDir -Recurse -Force
Write-Success "Frontend files copied"

# Copy service files
Write-Info "Copying service files..."
$serviceDir = Join-Path $InstallPath "service"
New-Item -ItemType Directory -Path $serviceDir -Force | Out-Null
Copy-Item "$repoRoot\service\winsw.exe" $serviceDir -Force
Copy-Item "$repoRoot\service\lan-dashboard-service.xml" $serviceDir -Force

# Update service XML with actual paths
$serviceXml = Join-Path $serviceDir "lan-dashboard-service.xml"
(Get-Content $serviceXml) | ForEach-Object {
    $_ -replace '{INSTALL_PATH}', $InstallPath
} | Set-Content $serviceXml

Write-Success "Service files copied"

# Copy scripts
Write-Info "Copying management scripts..."
$scriptsDir = Join-Path $InstallPath "scripts"
New-Item -ItemType Directory -Path $scriptsDir -Force | Out-Null
Copy-Item "$sourceDir\*.ps1" $scriptsDir -Force
Write-Success "Scripts copied"

# Create .private directory structure
Write-Info "Creating data directories..."
$privateDir = Join-Path $InstallPath ".private"
New-Item -ItemType Directory -Path $privateDir -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $privateDir "backups") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $privateDir "documents") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $privateDir "logs") -Force | Out-Null
Write-Success "Data directories created"

# Create configuration file
Write-Info "Creating configuration file..."
$configPath = Join-Path $backendDir "config.toml"
Copy-Item "$repoRoot\config.production.toml" $configPath -Force

# Update config.toml with installation paths
(Get-Content $configPath) | ForEach-Object {
    $_ -replace 'D:/LAN2/.private', (Join-Path $InstallPath ".private").Replace('\', '/') `
       -replace 'D:/LAN2/logs', (Join-Path $InstallPath "logs").Replace('\', '/') `
       -replace 'D:/LAN2/.private/documents', (Join-Path $privateDir "documents").Replace('\', '/')
} | Set-Content $configPath

Write-Success "Configuration file created: $configPath"
Write-Warning "IMPORTANT: Edit config.toml to set MIS/LMIS database paths and other settings"

# Initialize databases
Write-Info "Initializing databases..."
& "$scriptsDir\init-database.ps1" -InstallPath $InstallPath -NoFirstAdmin
if ($LASTEXITCODE -ne 0) {
    Write-Failure "Database initialization failed"
    exit 1
}
Write-Success "Databases initialized"

# Install Windows service
Write-Host ""
Write-Info "Installing Windows service..."
$winsw = Join-Path $serviceDir "winsw.exe"
$serviceXml = Join-Path $serviceDir "lan-dashboard-service.xml"

# Check if service already exists
$existingService = Get-Service -Name $SERVICE_NAME -ErrorAction SilentlyContinue
if ($existingService) {
    Write-Info "Uninstalling existing service..."
    & $winsw uninstall $serviceXml
    Start-Sleep -Seconds 2
}

# Install service
& $winsw install $serviceXml
if ($LASTEXITCODE -ne 0) {
    Write-Failure "Service installation failed"
    exit 1
}

# Configure service to restart on failure
sc.exe failure $SERVICE_NAME reset= 86400 actions= restart/60000/restart/60000/restart/60000 | Out-Null
Write-Success "Windows service installed: $SERVICE_NAME"

# Configure firewall rules
if (-not $SkipFirewall) {
    Write-Host ""
    Write-Info "Configuring firewall rules..."

    # Backend port
    $ruleName = "LAN Dashboard Backend (HTTP)"
    $existingRule = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
    if ($existingRule) {
        Remove-NetFirewallRule -DisplayName $ruleName
    }
    New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -Protocol TCP -LocalPort $BACKEND_PORT -Action Allow | Out-Null
    Write-Success "Firewall rule created: Port $BACKEND_PORT (HTTP)"

    # HTTPS port for phone sync
    $httpsRuleName = "LAN Dashboard Phone Sync (HTTPS)"
    $existingHttpsRule = Get-NetFirewallRule -DisplayName $httpsRuleName -ErrorAction SilentlyContinue
    if ($existingHttpsRule) {
        Remove-NetFirewallRule -DisplayName $httpsRuleName
    }
    New-NetFirewallRule -DisplayName $httpsRuleName -Direction Inbound -Protocol TCP -LocalPort $HTTPS_PORT -Action Allow | Out-Null
    Write-Success "Firewall rule created: Port $HTTPS_PORT (HTTPS)"
}

# Create shortcuts
if (-not $SkipShortcuts) {
    Write-Host ""
    Write-Info "Creating shortcuts..."

    $WshShell = New-Object -ComObject WScript.Shell

    # Desktop shortcut
    $desktopPath = [Environment]::GetFolderPath("CommonDesktopDirectory")
    $shortcutPath = Join-Path $desktopPath "LAN Dashboard.lnk"
    $shortcut = $WshShell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = "http://localhost:$BACKEND_PORT"
    $shortcut.IconLocation = "C:\Windows\System32\imageres.dll,1"
    $shortcut.Description = "LAN Dashboard - Health Facility Monitoring"
    $shortcut.Save()
    Write-Success "Desktop shortcut created"

    # Start menu entry
    $startMenuPath = [Environment]::GetFolderPath("CommonStartMenu")
    $programsPath = Join-Path $startMenuPath "Programs\LAN Dashboard"
    New-Item -ItemType Directory -Path $programsPath -Force | Out-Null

    $startShortcut = Join-Path $programsPath "LAN Dashboard.lnk"
    $shortcut = $WshShell.CreateShortcut($startShortcut)
    $shortcut.TargetPath = "http://localhost:$BACKEND_PORT"
    $shortcut.IconLocation = "C:\Windows\System32\imageres.dll,1"
    $shortcut.Description = "LAN Dashboard - Health Facility Monitoring"
    $shortcut.Save()

    # Admin console shortcut
    $adminShortcut = Join-Path $programsPath "Configuration.lnk"
    $shortcut = $WshShell.CreateShortcut($adminShortcut)
    $shortcut.TargetPath = "notepad.exe"
    $shortcut.Arguments = "`"$configPath`""
    $shortcut.IconLocation = "C:\Windows\System32\imageres.dll,70"
    $shortcut.Description = "Edit LAN Dashboard Configuration"
    $shortcut.Save()

    Write-Success "Start menu entries created"
}

# Start service
Write-Host ""
Write-Info "Starting service..."
Start-Service -Name $SERVICE_NAME
Start-Sleep -Seconds 3

$service = Get-Service -Name $SERVICE_NAME
if ($service.Status -eq 'Running') {
    Write-Success "Service started successfully"
} else {
    Write-Warning "Service failed to start (Status: $($service.Status))"
    Write-Host "Check logs in: $(Join-Path $InstallPath 'logs')"
}

# Installation summary
Write-Host ""
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host "    Installation Complete!" -ForegroundColor Green
Write-Host "═══════════════════════════════════════════════════════" -ForegroundColor Green
Write-Host ""
Write-Host "Installation Path:    $InstallPath" -ForegroundColor Cyan
Write-Host "Configuration File:   $configPath" -ForegroundColor Cyan
Write-Host "Service Name:         $SERVICE_NAME" -ForegroundColor Cyan
Write-Host "Web Interface:        http://localhost:$BACKEND_PORT" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "  1. Edit configuration file to set MIS/LMIS database paths"
Write-Host "  2. Set environment variables for database passwords:"
Write-Host "     - LAN_MIS_PASSWORD"
Write-Host "     - LAN_LMIS_PASSWORD"
Write-Host "  3. Restart the service: Restart-Service $SERVICE_NAME"
Write-Host "  4. Create first admin account: & '$scriptsDir\init-database.ps1' -FirstAdminOnly"
Write-Host "  5. Access the dashboard at http://localhost:$BACKEND_PORT"
Write-Host ""
Write-Host "To verify installation: & '$scriptsDir\verify-installation.ps1'" -ForegroundColor Cyan
Write-Host "To uninstall: & '$scriptsDir\uninstall.ps1'" -ForegroundColor Cyan
Write-Host ""

exit 0
