# LAN Dashboard Installation Test Script
# Phase 10 WP-10G: Clean Installation Testing
# Version 1.0
# Date: December 13, 2026
#
# Purpose: Automated verification of LAN Dashboard installation
# Usage: Run as Administrator after installation completes
#
# Returns: Exit code 0 if all tests pass, 1 if any critical test fails

#Requires -RunAsAdministrator

param(
    [Parameter(Mandatory=$false)]
    [string]$InstallPath = "C:\Program Files\LAN Dashboard",

    [Parameter(Mandatory=$false)]
    [switch]$Verbose,

    [Parameter(Mandatory=$false)]
    [switch]$ExportResults,

    [Parameter(Mandatory=$false)]
    [string]$OutputFile = "installation-test-results.json"
)

# Color output functions
function Write-TestHeader {
    param([string]$Message)
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host " $Message" -ForegroundColor Cyan
    Write-Host "========================================`n" -ForegroundColor Cyan
}

function Write-TestPass {
    param([string]$Message)
    Write-Host "  [PASS] $Message" -ForegroundColor Green
}

function Write-TestFail {
    param([string]$Message)
    Write-Host "  [FAIL] $Message" -ForegroundColor Red
}

function Write-TestWarn {
    param([string]$Message)
    Write-Host "  [WARN] $Message" -ForegroundColor Yellow
}

function Write-TestInfo {
    param([string]$Message)
    if ($Verbose) {
        Write-Host "  [INFO] $Message" -ForegroundColor Gray
    }
}

# Test result tracking
$script:TestResults = @{
    Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    InstallPath = $InstallPath
    MachineName = $env:COMPUTERNAME
    OSVersion = (Get-CimInstance Win32_OperatingSystem).Caption
    Tests = @()
    Summary = @{
        Total = 0
        Passed = 0
        Failed = 0
        Warnings = 0
    }
}

function Add-TestResult {
    param(
        [string]$Category,
        [string]$TestName,
        [string]$Status,  # Pass, Fail, Warn
        [string]$Message,
        [object]$Details = $null
    )

    $script:TestResults.Tests += @{
        Category = $Category
        TestName = $TestName
        Status = $Status
        Message = $Message
        Details = $Details
        Timestamp = Get-Date -Format "HH:mm:ss"
    }

    $script:TestResults.Summary.Total++
    switch ($Status) {
        "Pass" { $script:TestResults.Summary.Passed++ }
        "Fail" { $script:TestResults.Summary.Failed++ }
        "Warn" { $script:TestResults.Summary.Warnings++ }
    }
}

# Start testing
Write-Host "`n╔══════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   LAN Dashboard Installation Test Suite                     ║" -ForegroundColor Cyan
Write-Host "║   Phase 10 WP-10G: Clean Installation Verification          ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

Write-Host "Machine: $env:COMPUTERNAME" -ForegroundColor Gray
Write-Host "OS: $((Get-CimInstance Win32_OperatingSystem).Caption)" -ForegroundColor Gray
Write-Host "Install Path: $InstallPath" -ForegroundColor Gray
Write-Host "Test Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`n" -ForegroundColor Gray

# =============================================================================
# TEST CATEGORY 1: SYSTEM PREREQUISITES
# =============================================================================

Write-TestHeader "1. System Prerequisites"

# Test 1.1: .NET Framework
try {
    $netVersion = Get-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full" -ErrorAction Stop
    $version = $netVersion.Version

    if ($netVersion.Release -ge 394802) {  # 4.6.1 or later
        Write-TestPass ".NET Framework: $version (>= 4.6.1)"
        Add-TestResult -Category "Prerequisites" -TestName ".NET Framework" -Status "Pass" `
            -Message ".NET Framework $version installed" -Details @{ Version = $version; Release = $netVersion.Release }
    } else {
        Write-TestFail ".NET Framework: $version (< 4.6.1 required)"
        Add-TestResult -Category "Prerequisites" -TestName ".NET Framework" -Status "Fail" `
            -Message ".NET Framework version too old: $version"
    }
} catch {
    Write-TestFail ".NET Framework: Not found or not queryable"
    Add-TestResult -Category "Prerequisites" -TestName ".NET Framework" -Status "Fail" `
        -Message ".NET Framework not detected"
}

# Test 1.2: ACE Driver
try {
    # Check registry for ACE provider
    $aceKeys = @(
        "HKLM:\SOFTWARE\Microsoft\Office\ClickToRun\REGISTRY\MACHINE\Software\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE",
        "HKLM:\SOFTWARE\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE",
        "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE"
    )

    $aceFound = $false
    foreach ($key in $aceKeys) {
        if (Test-Path $key) {
            $aceFound = $true
            break
        }
    }

    if ($aceFound) {
        Write-TestPass "ACE Driver: Microsoft.ACE.OLEDB.16.0 provider available"
        Add-TestResult -Category "Prerequisites" -TestName "ACE Driver" -Status "Pass" `
            -Message "ACE provider registry key found"
    } else {
        Write-TestFail "ACE Driver: Microsoft.ACE.OLEDB.16.0 provider not found"
        Add-TestResult -Category "Prerequisites" -TestName "ACE Driver" -Status "Fail" `
            -Message "ACE provider not installed"
    }
} catch {
    Write-TestFail "ACE Driver: Error checking registry: $($_.Exception.Message)"
    Add-TestResult -Category "Prerequisites" -TestName "ACE Driver" -Status "Fail" `
        -Message "Error checking ACE driver: $($_.Exception.Message)"
}

# Test 1.3: Available Memory
try {
    $memory = Get-CimInstance Win32_ComputerSystem
    $totalMemoryGB = [math]::Round($memory.TotalPhysicalMemory / 1GB, 2)

    if ($totalMemoryGB -ge 2) {
        Write-TestPass "System Memory: $totalMemoryGB GB (>= 2 GB)"
        Add-TestResult -Category "Prerequisites" -TestName "System Memory" -Status "Pass" `
            -Message "$totalMemoryGB GB available" -Details @{ MemoryGB = $totalMemoryGB }
    } else {
        Write-TestWarn "System Memory: $totalMemoryGB GB (< 2 GB recommended)"
        Add-TestResult -Category "Prerequisites" -TestName "System Memory" -Status "Warn" `
            -Message "Only $totalMemoryGB GB available, 2 GB recommended"
    }
} catch {
    Write-TestWarn "System Memory: Unable to check"
    Add-TestResult -Category "Prerequisites" -TestName "System Memory" -Status "Warn" `
        -Message "Could not query system memory"
}

# Test 1.4: Available Disk Space
try {
    $drive = $InstallPath.Substring(0, 2)
    $disk = Get-PSDrive $drive.Replace(":", "")
    $freeSpaceGB = [math]::Round($disk.Free / 1GB, 2)

    if ($freeSpaceGB -ge 0.5) {
        Write-TestPass "Disk Space: $freeSpaceGB GB free on $drive (>= 0.5 GB)"
        Add-TestResult -Category "Prerequisites" -TestName "Disk Space" -Status "Pass" `
            -Message "$freeSpaceGB GB free" -Details @{ FreeSpaceGB = $freeSpaceGB; Drive = $drive }
    } else {
        Write-TestWarn "Disk Space: $freeSpaceGB GB free on $drive (< 0.5 GB recommended)"
        Add-TestResult -Category "Prerequisites" -TestName "Disk Space" -Status "Warn" `
            -Message "Only $freeSpaceGB GB free, 0.5 GB recommended"
    }
} catch {
    Write-TestWarn "Disk Space: Unable to check"
    Add-TestResult -Category "Prerequisites" -TestName "Disk Space" -Status "Warn" `
        -Message "Could not query disk space"
}

# =============================================================================
# TEST CATEGORY 2: FILES AND DIRECTORIES
# =============================================================================

Write-TestHeader "2. Files and Directories"

# Test 2.1: Installation directory
if (Test-Path $InstallPath) {
    Write-TestPass "Installation directory exists: $InstallPath"
    Add-TestResult -Category "Files" -TestName "Installation Directory" -Status "Pass" `
        -Message "Directory exists"
} else {
    Write-TestFail "Installation directory not found: $InstallPath"
    Add-TestResult -Category "Files" -TestName "Installation Directory" -Status "Fail" `
        -Message "Directory missing"
}

# Test 2.2: Backend executable
$backendExe = Join-Path $InstallPath "backend\lan-dashboard.exe"
if (Test-Path $backendExe) {
    $exeSize = (Get-Item $backendExe).Length / 1MB
    Write-TestPass "Backend executable exists: $([math]::Round($exeSize, 2)) MB"
    Add-TestResult -Category "Files" -TestName "Backend Executable" -Status "Pass" `
        -Message "Executable found" -Details @{ SizeMB = [math]::Round($exeSize, 2); Path = $backendExe }
} else {
    Write-TestFail "Backend executable not found: $backendExe"
    Add-TestResult -Category "Files" -TestName "Backend Executable" -Status "Fail" `
        -Message "Executable missing"
}

# Test 2.3: Frontend files
$frontendIndex = Join-Path $InstallPath "frontend\index.html"
if (Test-Path $frontendIndex) {
    Write-TestPass "Frontend files exist: index.html found"
    Add-TestResult -Category "Files" -TestName "Frontend Files" -Status "Pass" `
        -Message "index.html found"
} else {
    Write-TestFail "Frontend files missing: index.html not found"
    Add-TestResult -Category "Files" -TestName "Frontend Files" -Status "Fail" `
        -Message "index.html missing"
}

# Test 2.4: Configuration file
$configFile = Join-Path $InstallPath "config.toml"
if (Test-Path $configFile) {
    Write-TestPass "Configuration file exists: config.toml"
    Add-TestResult -Category "Files" -TestName "Configuration File" -Status "Pass" `
        -Message "config.toml found"

    # Try to read and validate basic structure
    try {
        $configContent = Get-Content $configFile -Raw
        if ($configContent -match '\[source\]' -and $configContent -match '\[storage\]') {
            Write-TestInfo "Configuration structure appears valid"
        } else {
            Write-TestWarn "Configuration file may be incomplete (missing sections)"
        }
    } catch {
        Write-TestWarn "Could not read configuration file"
    }
} else {
    Write-TestFail "Configuration file not found: config.toml"
    Add-TestResult -Category "Files" -TestName "Configuration File" -Status "Fail" `
        -Message "config.toml missing"
}

# Test 2.5: Service executable
$serviceExe = Join-Path $InstallPath "service\lan-dashboard-service.exe"
if (Test-Path $serviceExe) {
    Write-TestPass "Service wrapper exists: lan-dashboard-service.exe"
    Add-TestResult -Category "Files" -TestName "Service Wrapper" -Status "Pass" `
        -Message "WinSW executable found"
} else {
    Write-TestFail "Service wrapper not found: lan-dashboard-service.exe"
    Add-TestResult -Category "Files" -TestName "Service Wrapper" -Status "Fail" `
        -Message "WinSW executable missing"
}

# Test 2.6: Private directory
$privateDir = Join-Path $InstallPath ".private"
if (Test-Path $privateDir) {
    Write-TestPass "Private data directory exists: .private"
    Add-TestResult -Category "Files" -TestName "Private Directory" -Status "Pass" `
        -Message ".private directory found"
} else {
    Write-TestWarn "Private data directory not found (may be created on first run)"
    Add-TestResult -Category "Files" -TestName "Private Directory" -Status "Warn" `
        -Message ".private directory not yet created"
}

# Test 2.7: Log directory
$logDir = Join-Path $InstallPath "logs"
if (Test-Path $logDir) {
    Write-TestPass "Log directory exists: logs"
    Add-TestResult -Category "Files" -TestName "Log Directory" -Status "Pass" `
        -Message "logs directory found"
} else {
    Write-TestWarn "Log directory not found (may be created on first run)"
    Add-TestResult -Category "Files" -TestName "Log Directory" -Status "Warn" `
        -Message "logs directory not yet created"
}

# =============================================================================
# TEST CATEGORY 3: DATABASES
# =============================================================================

Write-TestHeader "3. Application Databases"

$databases = @(
    "accounts.db",
    "audit.db",
    "supervision.db",
    "outreach.db",
    "backup-catalog.db",
    "documents-metadata.db"
)

foreach ($db in $databases) {
    $dbPath = Join-Path $privateDir $db
    if (Test-Path $dbPath) {
        $dbSize = (Get-Item $dbPath).Length / 1KB
        Write-TestPass "Database exists: $db ($([math]::Round($dbSize, 2)) KB)"
        Add-TestResult -Category "Databases" -TestName $db -Status "Pass" `
            -Message "Database file found" -Details @{ SizeKB = [math]::Round($dbSize, 2) }
    } else {
        Write-TestWarn "Database not found: $db (may be created on first run)"
        Add-TestResult -Category "Databases" -TestName $db -Status "Warn" `
            -Message "Database not yet created"
    }
}

# =============================================================================
# TEST CATEGORY 4: WINDOWS SERVICE
# =============================================================================

Write-TestHeader "4. Windows Service"

# Test 4.1: Service exists
try {
    $service = Get-Service -Name "LANDashboard" -ErrorAction Stop

    Write-TestPass "Service installed: LANDashboard"
    Add-TestResult -Category "Service" -TestName "Service Installed" -Status "Pass" `
        -Message "Service found in Windows Services"

    # Test 4.2: Service status
    if ($service.Status -eq "Running") {
        Write-TestPass "Service status: Running"
        Add-TestResult -Category "Service" -TestName "Service Status" -Status "Pass" `
            -Message "Service is running" -Details @{ Status = $service.Status }
    } else {
        Write-TestFail "Service status: $($service.Status) (expected Running)"
        Add-TestResult -Category "Service" -TestName "Service Status" -Status "Fail" `
            -Message "Service not running: $($service.Status)"
    }

    # Test 4.3: Service startup type
    if ($service.StartType -eq "Automatic") {
        Write-TestPass "Service startup: Automatic"
        Add-TestResult -Category "Service" -TestName "Service Startup Type" -Status "Pass" `
            -Message "Auto-start enabled" -Details @{ StartType = $service.StartType }
    } else {
        Write-TestWarn "Service startup: $($service.StartType) (expected Automatic)"
        Add-TestResult -Category "Service" -TestName "Service Startup Type" -Status "Warn" `
            -Message "Startup type is $($service.StartType), not Automatic"
    }

} catch {
    Write-TestFail "Service not found: LANDashboard"
    Add-TestResult -Category "Service" -TestName "Service Installed" -Status "Fail" `
        -Message "Service not installed"
}

# Test 4.4: Service process
try {
    $process = Get-Process | Where-Object { $_.ProcessName -like "*lan-dashboard*" }
    if ($process) {
        $memoryMB = [math]::Round($process.WorkingSet64 / 1MB, 2)

        if ($memoryMB -ge 40 -and $memoryMB -le 80) {
            Write-TestPass "Service process: Running ($memoryMB MB, within 40-80 MB range)"
            Add-TestResult -Category "Service" -TestName "Service Process Memory" -Status "Pass" `
                -Message "Memory usage within expected range" -Details @{ MemoryMB = $memoryMB }
        } elseif ($memoryMB -lt 40) {
            Write-TestWarn "Service process: Running ($memoryMB MB, below expected 40-80 MB range)"
            Add-TestResult -Category "Service" -TestName "Service Process Memory" -Status "Warn" `
                -Message "Memory usage lower than expected: $memoryMB MB"
        } else {
            Write-TestWarn "Service process: Running ($memoryMB MB, above expected 40-80 MB range)"
            Add-TestResult -Category "Service" -TestName "Service Process Memory" -Status "Warn" `
                -Message "Memory usage higher than expected: $memoryMB MB"
        }
    } else {
        Write-TestWarn "Service process not found (service may not be fully started)"
        Add-TestResult -Category "Service" -TestName "Service Process" -Status "Warn" `
            -Message "Process not detected"
    }
} catch {
    Write-TestWarn "Could not check service process: $($_.Exception.Message)"
    Add-TestResult -Category "Service" -TestName "Service Process" -Status "Warn" `
        -Message "Error checking process"
}

# Test 4.5: Service logs
$serviceLog = Join-Path $InstallPath "logs\lan-dashboard.out.log"
if (Test-Path $serviceLog) {
    Write-TestPass "Service log file exists"
    Add-TestResult -Category "Service" -TestName "Service Logs" -Status "Pass" `
        -Message "Log file found"

    # Check for recent activity
    try {
        $logContent = Get-Content $serviceLog -Tail 20 -ErrorAction Stop
        if ($logContent -match "Uvicorn running" -or $logContent -match "Application startup complete") {
            Write-TestPass "Service log shows successful startup"
            Add-TestResult -Category "Service" -TestName "Service Log Content" -Status "Pass" `
                -Message "Startup messages found in log"
        } else {
            Write-TestWarn "Service log exists but no startup confirmation found"
            Add-TestResult -Category "Service" -TestName "Service Log Content" -Status "Warn" `
                -Message "No startup confirmation in recent log entries"
        }
    } catch {
        Write-TestWarn "Could not read service log"
        Add-TestResult -Category "Service" -TestName "Service Log Content" -Status "Warn" `
            -Message "Log file not readable"
    }
} else {
    Write-TestWarn "Service log file not found"
    Add-TestResult -Category "Service" -TestName "Service Logs" -Status "Warn" `
        -Message "Log file missing"
}

# =============================================================================
# TEST CATEGORY 5: NETWORK AND FIREWALL
# =============================================================================

Write-TestHeader "5. Network and Firewall"

# Test 5.1: Firewall rule
try {
    $firewallRule = Get-NetFirewallRule -Name "LANDashboard-HTTP" -ErrorAction Stop

    if ($firewallRule.Enabled -eq "True") {
        Write-TestPass "Firewall rule exists and enabled: LANDashboard-HTTP"
        Add-TestResult -Category "Network" -TestName "Firewall Rule" -Status "Pass" `
            -Message "Firewall rule configured" -Details @{ Enabled = $firewallRule.Enabled }
    } else {
        Write-TestWarn "Firewall rule exists but disabled"
        Add-TestResult -Category "Network" -TestName "Firewall Rule" -Status "Warn" `
            -Message "Firewall rule disabled"
    }
} catch {
    Write-TestWarn "Firewall rule not found: LANDashboard-HTTP"
    Add-TestResult -Category "Network" -TestName "Firewall Rule" -Status "Warn" `
        -Message "Firewall rule missing (may require manual configuration)"
}

# Test 5.2: Port 8000 listening
try {
    $listening = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction Stop

    if ($listening) {
        Write-TestPass "Port 8000 is listening"
        Add-TestResult -Category "Network" -TestName "Port Listening" -Status "Pass" `
            -Message "Service listening on port 8000"
    } else {
        Write-TestFail "Port 8000 is not listening"
        Add-TestResult -Category "Network" -TestName "Port Listening" -Status "Fail" `
            -Message "No process listening on port 8000"
    }
} catch {
    Write-TestFail "Could not check port 8000: $($_.Exception.Message)"
    Add-TestResult -Category "Network" -TestName "Port Listening" -Status "Fail" `
        -Message "Error checking port: $($_.Exception.Message)"
}

# =============================================================================
# TEST CATEGORY 6: API ENDPOINTS
# =============================================================================

Write-TestHeader "6. API Endpoints"

# Test 6.1: Health endpoint
try {
    $healthStart = Get-Date
    $healthResponse = Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing -TimeoutSec 10 -ErrorAction Stop
    $healthDuration = ((Get-Date) - $healthStart).TotalMilliseconds

    if ($healthResponse.StatusCode -eq 200) {
        Write-TestPass "Health endpoint: HTTP 200 ($([math]::Round($healthDuration, 0)) ms)"
        Add-TestResult -Category "API" -TestName "Health Endpoint" -Status "Pass" `
            -Message "Endpoint responsive" -Details @{ StatusCode = 200; ResponseTimeMs = [math]::Round($healthDuration, 0) }
    } else {
        Write-TestFail "Health endpoint: HTTP $($healthResponse.StatusCode)"
        Add-TestResult -Category "API" -TestName "Health Endpoint" -Status "Fail" `
            -Message "Unexpected status code: $($healthResponse.StatusCode)"
    }
} catch {
    Write-TestFail "Health endpoint: Not accessible - $($_.Exception.Message)"
    Add-TestResult -Category "API" -TestName "Health Endpoint" -Status "Fail" `
        -Message "Endpoint not accessible: $($_.Exception.Message)"
}

# Test 6.2: Discovery endpoint (MIS/LMIS status)
try {
    $discoveryStart = Get-Date
    $discoveryResponse = Invoke-WebRequest -Uri "http://localhost:8000/api/discovery" -UseBasicParsing -TimeoutSec 10 -ErrorAction Stop
    $discoveryDuration = ((Get-Date) - $discoveryStart).TotalMilliseconds

    if ($discoveryResponse.StatusCode -eq 200) {
        Write-TestPass "Discovery endpoint: HTTP 200 ($([math]::Round($discoveryDuration, 0)) ms)"

        # Try to parse JSON response
        try {
            $discoveryData = $discoveryResponse.Content | ConvertFrom-Json

            if ($discoveryData.mis_loaded -eq $true) {
                Write-TestPass "MIS data: Loaded ($($discoveryData.mis_row_count) rows)"
                Add-TestResult -Category "API" -TestName "MIS Data Loading" -Status "Pass" `
                    -Message "MIS loaded successfully" -Details @{ RowCount = $discoveryData.mis_row_count }
            } else {
                Write-TestFail "MIS data: Not loaded"
                Add-TestResult -Category "API" -TestName "MIS Data Loading" -Status "Fail" `
                    -Message "MIS data not loaded"
            }

            if ($discoveryData.lmis_loaded -eq $true) {
                Write-TestPass "LMIS data: Loaded ($($discoveryData.lmis_row_count) rows)"
                Add-TestResult -Category "API" -TestName "LMIS Data Loading" -Status "Pass" `
                    -Message "LMIS loaded successfully" -Details @{ RowCount = $discoveryData.lmis_row_count }
            } else {
                Write-TestFail "LMIS data: Not loaded"
                Add-TestResult -Category "API" -TestName "LMIS Data Loading" -Status "Fail" `
                    -Message "LMIS data not loaded"
            }
        } catch {
            Write-TestWarn "Discovery endpoint returned data but could not parse JSON"
            Add-TestResult -Category "API" -TestName "Discovery Endpoint" -Status "Warn" `
                -Message "Response not parseable as JSON"
        }
    } else {
        Write-TestFail "Discovery endpoint: HTTP $($discoveryResponse.StatusCode)"
        Add-TestResult -Category "API" -TestName "Discovery Endpoint" -Status "Fail" `
            -Message "Unexpected status code: $($discoveryResponse.StatusCode)"
    }
} catch {
    Write-TestWarn "Discovery endpoint: Not accessible (may require authentication)"
    Add-TestResult -Category "API" -TestName "Discovery Endpoint" -Status "Warn" `
        -Message "Endpoint requires authentication or not ready"
}

# =============================================================================
# TEST CATEGORY 7: SHORTCUTS AND UI
# =============================================================================

Write-TestHeader "7. Shortcuts and UI Elements"

# Test 7.1: Desktop shortcut
$desktopShortcut = Join-Path $env:PUBLIC "Desktop\LAN Dashboard.url"
if (Test-Path $desktopShortcut) {
    Write-TestPass "Desktop shortcut created"
    Add-TestResult -Category "UI" -TestName "Desktop Shortcut" -Status "Pass" `
        -Message "Shortcut exists"
} else {
    Write-TestWarn "Desktop shortcut not found"
    Add-TestResult -Category "UI" -TestName "Desktop Shortcut" -Status "Warn" `
        -Message "Shortcut missing"
}

# Test 7.2: Start Menu folder
$startMenuFolder = Join-Path $env:ProgramData "Microsoft\Windows\Start Menu\Programs\LAN Dashboard"
if (Test-Path $startMenuFolder) {
    Write-TestPass "Start Menu folder created"
    Add-TestResult -Category "UI" -TestName "Start Menu Folder" -Status "Pass" `
        -Message "Start Menu entry exists"
} else {
    Write-TestWarn "Start Menu folder not found"
    Add-TestResult -Category "UI" -TestName "Start Menu Folder" -Status "Warn" `
        -Message "Start Menu entry missing"
}

# =============================================================================
# TEST SUMMARY
# =============================================================================

Write-TestHeader "Test Summary"

Write-Host "Total Tests: $($script:TestResults.Summary.Total)" -ForegroundColor White
Write-Host "Passed: $($script:TestResults.Summary.Passed)" -ForegroundColor Green
Write-Host "Failed: $($script:TestResults.Summary.Failed)" -ForegroundColor Red
Write-Host "Warnings: $($script:TestResults.Summary.Warnings)" -ForegroundColor Yellow

# Calculate pass percentage
$passPercentage = 0
if ($script:TestResults.Summary.Total -gt 0) {
    $passPercentage = [math]::Round(($script:TestResults.Summary.Passed / $script:TestResults.Summary.Total) * 100, 1)
}

Write-Host "`nPass Rate: $passPercentage%" -ForegroundColor $(if ($passPercentage -ge 90) { "Green" } elseif ($passPercentage -ge 70) { "Yellow" } else { "Red" })

# Determine overall status
$overallStatus = "FAIL"
$criticalFailures = @()

foreach ($test in $script:TestResults.Tests) {
    if ($test.Status -eq "Fail") {
        # Check if this is a critical test
        $criticalTests = @(
            ".NET Framework",
            "ACE Driver",
            "Installation Directory",
            "Backend Executable",
            "Frontend Files",
            "Configuration File",
            "Service Installed",
            "Service Status",
            "Port Listening",
            "Health Endpoint"
        )

        if ($test.TestName -in $criticalTests) {
            $criticalFailures += $test.TestName
        }
    }
}

if ($criticalFailures.Count -eq 0) {
    $overallStatus = "PASS"
    Write-Host "`n╔══════════════════════════════════════════╗" -ForegroundColor Green
    Write-Host "║   INSTALLATION TEST: PASS                ║" -ForegroundColor Green
    Write-Host "╚══════════════════════════════════════════╝" -ForegroundColor Green
    Write-Host "`nAll critical tests passed. Installation appears functional." -ForegroundColor Green
} else {
    Write-Host "`n╔══════════════════════════════════════════╗" -ForegroundColor Red
    Write-Host "║   INSTALLATION TEST: FAIL                ║" -ForegroundColor Red
    Write-Host "╚══════════════════════════════════════════╝" -ForegroundColor Red
    Write-Host "`nCritical failures detected:" -ForegroundColor Red
    foreach ($failure in $criticalFailures) {
        Write-Host "  - $failure" -ForegroundColor Red
    }
}

$script:TestResults.OverallStatus = $overallStatus
$script:TestResults.CriticalFailures = $criticalFailures

# Export results if requested
if ($ExportResults) {
    try {
        $script:TestResults | ConvertTo-Json -Depth 10 | Out-File $OutputFile -Encoding UTF8
        Write-Host "`nTest results exported to: $OutputFile" -ForegroundColor Cyan
    } catch {
        Write-Host "`nFailed to export results: $($_.Exception.Message)" -ForegroundColor Red
    }
}

Write-Host ""

# Exit with appropriate code
if ($overallStatus -eq "PASS") {
    exit 0
} else {
    exit 1
}
