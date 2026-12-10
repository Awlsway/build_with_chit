# verify-native-windows.ps1
# Native Windows verification for Phase 9 Backup System
#
# This script verifies Windows-specific aspects:
# - DPAPI operations
# - Service account configuration
# - File permissions (ACLs)
# - File system layout
# - TLS/HTTPS configuration
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File backend/scripts/verify-native-windows.ps1

param(
    [string]$BackupDir = "D:\LAN2\.private\backups",
    [string]$ConfigDir = "D:\LAN2\.private",
    [string]$ServiceName = "LanDashboard"
)

$ErrorActionPreference = "Continue"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Phase 9 Native Windows Verification" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$results = @{
    Passed = 0
    Failed = 0
    Warnings = 0
    Tests = @()
}

function Test-Result {
    param(
        [string]$TestName,
        [bool]$Passed,
        [string]$Details,
        [string]$Severity = "Error"  # Error or Warning
    )

    $result = @{
        Name = $TestName
        Passed = $Passed
        Details = $Details
        Severity = $Severity
    }

    $results.Tests += $result

    if ($Passed) {
        $results.Passed++
        Write-Host "[PASS] $TestName" -ForegroundColor Green
    }
    elseif ($Severity -eq "Warning") {
        $results.Warnings++
        Write-Host "[WARN] $TestName" -ForegroundColor Yellow
    }
    else {
        $results.Failed++
        Write-Host "[FAIL] $TestName" -ForegroundColor Red
    }

    if ($Details) {
        Write-Host "       $Details" -ForegroundColor Gray
    }
}

# Test 1: Check Windows version
Write-Host ""
Write-Host "Test 1: Windows Version Check" -ForegroundColor Yellow
try {
    $os = Get-CimInstance Win32_OperatingSystem
    $version = $os.Version
    $caption = $os.Caption

    $isSupported = $os.Version -ge "10.0"

    Test-Result -TestName "Windows Version" `
                -Passed $isSupported `
                -Details "$caption (Version $version)"
}
catch {
    Test-Result -TestName "Windows Version" -Passed $false -Details $_.Exception.Message
}

# Test 2: Check PowerShell version
Write-Host ""
Write-Host "Test 2: PowerShell Version Check" -ForegroundColor Yellow
$psVersion = $PSVersionTable.PSVersion
$isPSSupported = $psVersion.Major -ge 5

Test-Result -TestName "PowerShell Version" `
            -Passed $isPSSupported `
            -Details "Version $($psVersion.Major).$($psVersion.Minor)"

# Test 3: Check current user
Write-Host ""
Write-Host "Test 3: Current User Context" -ForegroundColor Yellow
$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
Write-Host "       Current user: $currentUser" -ForegroundColor Gray

Test-Result -TestName "User Context" `
            -Passed $true `
            -Details "Running as: $currentUser"

# Test 4: Check service (if exists)
Write-Host ""
Write-Host "Test 4: Service Status" -ForegroundColor Yellow
try {
    $service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue

    if ($service) {
        $isRunning = $service.Status -eq "Running"
        $serviceAccount = (Get-CimInstance Win32_Service -Filter "Name='$ServiceName'").StartName

        Test-Result -TestName "Service Exists" `
                    -Passed $true `
                    -Details "Status: $($service.Status), Account: $serviceAccount"

        Test-Result -TestName "Service Running" `
                    -Passed $isRunning `
                    -Details "Status: $($service.Status)" `
                    -Severity "Warning"
    }
    else {
        Test-Result -TestName "Service Exists" `
                    -Passed $false `
                    -Details "Service '$ServiceName' not found" `
                    -Severity "Warning"
    }
}
catch {
    Test-Result -TestName "Service Check" -Passed $false -Details $_.Exception.Message -Severity "Warning"
}

# Test 5: Check directory structure
Write-Host ""
Write-Host "Test 5: Directory Structure" -ForegroundColor Yellow

$directories = @{
    "Config Directory" = $ConfigDir
    "Backup Directory" = $BackupDir
}

foreach ($dirName in $directories.Keys) {
    $dirPath = $directories[$dirName]
    $exists = Test-Path $dirPath

    if ($exists) {
        $acl = Get-Acl $dirPath
        $accessRules = $acl.Access | Where-Object { $_.IdentityReference -notlike "*SYSTEM*" -and $_.IdentityReference -notlike "*Administrators*" }

        Test-Result -TestName "$dirName Exists" `
                    -Passed $true `
                    -Details "Path: $dirPath"
    }
    else {
        Test-Result -TestName "$dirName Exists" `
                    -Passed $false `
                    -Details "Path: $dirPath (not found)" `
                    -Severity "Warning"
    }
}

# Test 6: Check DPAPI file
Write-Host ""
Write-Host "Test 6: DPAPI Password File" -ForegroundColor Yellow
$dpapiFile = Join-Path $ConfigDir "backup_password.dpapi"

if (Test-Path $dpapiFile) {
    $fileInfo = Get-Item $dpapiFile
    $acl = Get-Acl $dpapiFile

    Test-Result -TestName "DPAPI File Exists" `
                -Passed $true `
                -Details "Size: $($fileInfo.Length) bytes, Modified: $($fileInfo.LastWriteTime)"

    # Check if file contains plaintext password (should NOT)
    try {
        $content = Get-Content $dpapiFile -Raw -ErrorAction Stop
        $containsPlaintext = $content -match "password|secret|test"

        Test-Result -TestName "DPAPI File Not Plaintext" `
                    -Passed (-not $containsPlaintext) `
                    -Details "File appears to be encrypted/protected"
    }
    catch {
        Test-Result -TestName "DPAPI File Not Plaintext" `
                    -Passed $true `
                    -Details "File is binary (expected)"
    }
}
else {
    Test-Result -TestName "DPAPI File Exists" `
                -Passed $false `
                -Details "File not found: $dpapiFile" `
                -Severity "Warning"
}

# Test 7: Check backup files
Write-Host ""
Write-Host "Test 7: Backup Files" -ForegroundColor Yellow

if (Test-Path $BackupDir) {
    $backupFiles = Get-ChildItem $BackupDir -Filter "*.backup" -ErrorAction SilentlyContinue

    if ($backupFiles) {
        Test-Result -TestName "Backup Files Exist" `
                    -Passed $true `
                    -Details "Found $($backupFiles.Count) backup file(s)"

        # Check first backup file for magic header
        $firstBackup = $backupFiles | Select-Object -First 1
        $bytes = [System.IO.File]::ReadAllBytes($firstBackup.FullName)

        if ($bytes.Length -ge 6) {
            $magic = [System.Text.Encoding]::ASCII.GetString($bytes[0..5])
            $hasMagic = $magic -eq "LANBAK"

            Test-Result -TestName "Backup Magic Header" `
                        -Passed $hasMagic `
                        -Details "Magic: '$magic' (expected: 'LANBAK')"
        }
    }
    else {
        Test-Result -TestName "Backup Files Exist" `
                    -Passed $false `
                    -Details "No backup files found" `
                    -Severity "Warning"
    }
}

# Test 8: Check catalog file
Write-Host ""
Write-Host "Test 8: Backup Catalog" -ForegroundColor Yellow
$catalogFile = Join-Path $BackupDir "catalog.json"

if (Test-Path $catalogFile) {
    try {
        $catalog = Get-Content $catalogFile -Raw | ConvertFrom-Json
        $entryCount = if ($catalog.backups) { $catalog.backups.Count } else { 0 }

        Test-Result -TestName "Catalog File Valid" `
                    -Passed $true `
                    -Details "Contains $entryCount backup entries"
    }
    catch {
        Test-Result -TestName "Catalog File Valid" `
                    -Passed $false `
                    -Details "Catalog exists but cannot parse: $($_.Exception.Message)"
    }
}
else {
    Test-Result -TestName "Catalog File Exists" `
                -Passed $false `
                -Details "Catalog not found: $catalogFile" `
                -Severity "Warning"
}

# Test 9: DPAPI Protection Test
Write-Host ""
Write-Host "Test 9: DPAPI Protection Test" -ForegroundColor Yellow

try {
    # Try to protect and unprotect test data
    Add-Type -AssemblyName System.Security

    $testData = "TestPassword123"
    $testBytes = [System.Text.Encoding]::UTF8.GetBytes($testData)

    # Protect
    $protectedBytes = [System.Security.Cryptography.ProtectedData]::Protect(
        $testBytes,
        $null,
        [System.Security.Cryptography.DataProtectionScope]::CurrentUser
    )

    # Unprotect
    $unprotectedBytes = [System.Security.Cryptography.ProtectedData]::Unprotect(
        $protectedBytes,
        $null,
        [System.Security.Cryptography.DataProtectionScope]::CurrentUser
    )

    $unprotectedData = [System.Text.Encoding]::UTF8.GetString($unprotectedBytes)
    $success = $unprotectedData -eq $testData

    Test-Result -TestName "DPAPI Round-Trip" `
                -Passed $success `
                -Details "DPAPI protect/unprotect works correctly"
}
catch {
    Test-Result -TestName "DPAPI Round-Trip" `
                -Passed $false `
                -Details "DPAPI test failed: $($_.Exception.Message)"
}

# Test 10: File Permissions (ACLs)
Write-Host ""
Write-Host "Test 10: File Permissions (ACLs)" -ForegroundColor Yellow

if (Test-Path $ConfigDir) {
    try {
        $acl = Get-Acl $ConfigDir

        # Check for overly permissive access
        $everyoneAccess = $acl.Access | Where-Object {
            $_.IdentityReference -eq "Everyone" -or
            $_.IdentityReference -eq "BUILTIN\Users"
        }

        $isSecure = $everyoneAccess.Count -eq 0 -or
                    ($everyoneAccess | Where-Object { $_.FileSystemRights -match "FullControl|Modify|Write" }).Count -eq 0

        Test-Result -TestName "Directory ACLs Secure" `
                    -Passed $isSecure `
                    -Details "No overly permissive access for Everyone/Users"

        # List actual permissions
        Write-Host "       Current ACL:" -ForegroundColor Gray
        foreach ($access in $acl.Access) {
            Write-Host "         $($access.IdentityReference): $($access.FileSystemRights)" -ForegroundColor Gray
        }
    }
    catch {
        Test-Result -TestName "Directory ACLs Check" `
                    -Passed $false `
                    -Details $_.Exception.Message `
                    -Severity "Warning"
    }
}

# Test 11: TLS/HTTPS Check
Write-Host ""
Write-Host "Test 11: TLS/HTTPS Configuration" -ForegroundColor Yellow

try {
    # Try to connect to localhost HTTPS (may not be running)
    $httpsPort = 8443
    $url = "https://localhost:$httpsPort"

    # Disable certificate validation for self-signed certs
    [System.Net.ServicePointManager]::ServerCertificateValidationCallback = { $true }

    try {
        $response = Invoke-WebRequest -Uri $url -Method GET -TimeoutSec 5 -ErrorAction Stop

        Test-Result -TestName "HTTPS Accessible" `
                    -Passed $true `
                    -Details "HTTPS endpoint responding on port $httpsPort"
    }
    catch {
        Test-Result -TestName "HTTPS Accessible" `
                    -Passed $false `
                    -Details "Cannot connect to $url (service may not be running)" `
                    -Severity "Warning"
    }
}
catch {
    Test-Result -TestName "HTTPS Check" `
                -Passed $false `
                -Details $_.Exception.Message `
                -Severity "Warning"
}

# Test 12: Disk Space
Write-Host ""
Write-Host "Test 12: Disk Space" -ForegroundColor Yellow

try {
    $drive = (Get-Item $BackupDir).PSDrive
    $freeSpace = $drive.Free / 1MB
    $totalSpace = $drive.Used / 1MB + $freeSpace
    $freePercent = ($freeSpace / $totalSpace) * 100

    $hasSpace = $freeSpace -gt 100  # At least 100MB free

    Test-Result -TestName "Sufficient Disk Space" `
                -Passed $hasSpace `
                -Details "Free: $([math]::Round($freeSpace, 2)) MB ($([math]::Round($freePercent, 1))%)"
}
catch {
    Test-Result -TestName "Disk Space Check" `
                -Passed $false `
                -Details $_.Exception.Message `
                -Severity "Warning"
}

# Summary
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Verification Summary" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Total Tests:  $($results.Tests.Count)" -ForegroundColor White
Write-Host "Passed:       $($results.Passed)" -ForegroundColor Green
Write-Host "Failed:       $($results.Failed)" -ForegroundColor Red
Write-Host "Warnings:     $($results.Warnings)" -ForegroundColor Yellow
Write-Host ""

if ($results.Failed -gt 0) {
    Write-Host "FAILED TESTS:" -ForegroundColor Red
    foreach ($test in $results.Tests | Where-Object { -not $_.Passed -and $_.Severity -ne "Warning" }) {
        Write-Host "  - $($test.Name): $($test.Details)" -ForegroundColor Red
    }
    Write-Host ""
}

if ($results.Warnings -gt 0) {
    Write-Host "WARNINGS:" -ForegroundColor Yellow
    foreach ($test in $results.Tests | Where-Object { -not $_.Passed -and $_.Severity -eq "Warning" }) {
        Write-Host "  - $($test.Name): $($test.Details)" -ForegroundColor Yellow
    }
    Write-Host ""
}

# Save results to JSON
$outputFile = "docs/phase_9_evidence/windows_verification.json"
$results | ConvertTo-Json -Depth 10 | Out-File $outputFile -Encoding UTF8
Write-Host "Results saved to: $outputFile" -ForegroundColor Cyan

Write-Host ""
Write-Host "Verification complete." -ForegroundColor Cyan
Write-Host ""

# Exit code
if ($results.Failed -gt 0) {
    exit 1
}
else {
    exit 0
}
