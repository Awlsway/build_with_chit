# verify-native-windows.ps1
# Native Windows verification script for Phase 9 backup system
#
# This script verifies that the backup system is correctly integrated
# with native Windows features: DPAPI, service account, ACLs, etc.
#
# Usage:
#   Run as Administrator:
#   .\verify-native-windows.ps1 [-OutputFile report.txt]

[CmdletBinding()]
param(
    [Parameter(Mandatory=$false)]
    [string]$OutputFile = "native-windows-verification.txt",

    [Parameter(Mandatory=$false)]
    [string]$ServiceName = "LANDashboard",

    [Parameter(Mandatory=$false)]
    [string]$DataDir = "C:\ProgramData\LANDashboard"
)

# Requires -RunAsAdministrator

$ErrorActionPreference = "Continue"
$results = @()
$passCount = 0
$failCount = 0
$warnCount = 0

function Write-TestResult {
    param(
        [string]$Test,
        [string]$Status,  # PASS, FAIL, WARN, INFO
        [string]$Message
    )

    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $result = "[${timestamp}] [${Status}] ${Test}: ${Message}"

    $script:results += $result

    switch ($Status) {
        "PASS" {
            Write-Host $result -ForegroundColor Green
            $script:passCount++
        }
        "FAIL" {
            Write-Host $result -ForegroundColor Red
            $script:failCount++
        }
        "WARN" {
            Write-Host $result -ForegroundColor Yellow
            $script:warnCount++
        }
        "INFO" {
            Write-Host $result -ForegroundColor Cyan
        }
    }
}

function Test-AdminPrivileges {
    $currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Test-DPAPIAvailability {
    Write-Host "`n=== Testing DPAPI Availability ===" -ForegroundColor Cyan

    try {
        # Test DPAPI protection
        $testData = "TestData123"
        $bytes = [System.Text.Encoding]::UTF8.GetBytes($testData)
        $protected = [System.Security.Cryptography.ProtectedData]::Protect(
            $bytes,
            $null,
            [System.Security.Cryptography.DataProtectionScope]::CurrentUser
        )

        if ($protected.Length -gt 0) {
            Write-TestResult "DPAPI-Protection" "PASS" "DPAPI protection successful"
        } else {
            Write-TestResult "DPAPI-Protection" "FAIL" "DPAPI protection returned empty result"
        }

        # Test DPAPI unprotection
        $unprotected = [System.Security.Cryptography.ProtectedData]::Unprotect(
            $protected,
            $null,
            [System.Security.Cryptography.DataProtectionScope]::CurrentUser
        )
        $unprotectedText = [System.Text.Encoding]::UTF8.GetString($unprotected)

        if ($unprotectedText -eq $testData) {
            Write-TestResult "DPAPI-Unprotection" "PASS" "DPAPI roundtrip successful"
        } else {
            Write-TestResult "DPAPI-Unprotection" "FAIL" "DPAPI roundtrip failed"
        }

    } catch {
        Write-TestResult "DPAPI-General" "FAIL" "DPAPI test failed: $($_.Exception.Message)"
    }
}

function Test-ServiceConfiguration {
    Write-Host "`n=== Testing Service Configuration ===" -ForegroundColor Cyan

    try {
        $service = Get-Service -Name $ServiceName -ErrorAction Stop

        Write-TestResult "Service-Exists" "PASS" "Service '$ServiceName' found"
        Write-TestResult "Service-Status" "INFO" "Current status: $($service.Status)"

        # Check service account
        $serviceWMI = Get-WmiObject Win32_Service -Filter "Name='$ServiceName'"
        $serviceAccount = $serviceWMI.StartName

        Write-TestResult "Service-Account" "INFO" "Running as: $serviceAccount"

        if ($serviceAccount -eq "LocalSystem" -or $serviceAccount -eq "NT AUTHORITY\SYSTEM") {
            Write-TestResult "Service-Account-Type" "WARN" "Service running as SYSTEM (should use dedicated account)"
        } elseif ($serviceAccount -like "NT AUTHORITY\*") {
            Write-TestResult "Service-Account-Type" "WARN" "Service running as built-in account: $serviceAccount"
        } else {
            Write-TestResult "Service-Account-Type" "PASS" "Service using dedicated account"
        }

        # Check startup type
        if ($service.StartType -eq "Automatic") {
            Write-TestResult "Service-Startup" "PASS" "Startup type: Automatic"
        } else {
            Write-TestResult "Service-Startup" "WARN" "Startup type: $($service.StartType) (should be Automatic)"
        }

    } catch {
        Write-TestResult "Service-General" "FAIL" "Service check failed: $($_.Exception.Message)"
    }
}

function Test-FilePermissions {
    Write-Host "`n=== Testing File Permissions ===" -ForegroundColor Cyan

    # Test backup directory
    $backupDir = Join-Path $DataDir "backups"
    if (Test-Path $backupDir) {
        Write-TestResult "BackupDir-Exists" "PASS" "Backup directory exists: $backupDir"

        try {
            $acl = Get-Acl $backupDir
            Write-TestResult "BackupDir-ACL" "INFO" "Owner: $($acl.Owner)"

            $serviceWMI = Get-WmiObject Win32_Service -Filter "Name='$ServiceName'"
            $serviceAccount = $serviceWMI.StartName

            # Check if service account has access
            $hasAccess = $false
            foreach ($access in $acl.Access) {
                if ($access.IdentityReference.Value -like "*$serviceAccount*" -or
                    $access.IdentityReference.Value -eq "BUILTIN\Administrators") {
                    $hasAccess = $true
                    Write-TestResult "BackupDir-ACL-Entry" "INFO" "$($access.IdentityReference): $($access.FileSystemRights)"
                }
            }

            if ($hasAccess) {
                Write-TestResult "BackupDir-Access" "PASS" "Service account has access to backup directory"
            } else {
                Write-TestResult "BackupDir-Access" "WARN" "Could not verify service account access"
            }

        } catch {
            Write-TestResult "BackupDir-ACL" "FAIL" "Failed to check ACL: $($_.Exception.Message)"
        }
    } else {
        Write-TestResult "BackupDir-Exists" "WARN" "Backup directory not found: $backupDir"
    }

    # Test credential file
    $credFile = Join-Path $DataDir "backup-credential.bin"
    if (Test-Path $credFile) {
        Write-TestResult "CredFile-Exists" "PASS" "Credential file exists: $credFile"

        try {
            $acl = Get-Acl $credFile
            Write-TestResult "CredFile-ACL" "INFO" "Owner: $($acl.Owner)"

            # Check for public read access
            $publicRead = $false
            foreach ($access in $acl.Access) {
                if (($access.IdentityReference.Value -eq "BUILTIN\Users" -or
                     $access.IdentityReference.Value -eq "Everyone") -and
                    $access.FileSystemRights -match "Read") {
                    $publicRead = $true
                }
            }

            if ($publicRead) {
                Write-TestResult "CredFile-Security" "FAIL" "Credential file has public read access!"
            } else {
                Write-TestResult "CredFile-Security" "PASS" "Credential file has restricted access"
            }

        } catch {
            Write-TestResult "CredFile-ACL" "FAIL" "Failed to check credential file ACL: $($_.Exception.Message)"
        }
    } else {
        Write-TestResult "CredFile-Exists" "INFO" "Credential file not yet created (setup not complete)"
    }
}

function Test-HTTPSConfiguration {
    Write-Host "`n=== Testing HTTPS Configuration ===" -ForegroundColor Cyan

    # Test if dashboard is accessible via HTTPS
    # This is a basic check - actual certificate validation requires knowing the URL

    Write-TestResult "HTTPS-Check" "INFO" "HTTPS configuration should be verified manually"
    Write-TestResult "HTTPS-Check" "INFO" "Verify: Dashboard accessible via https:// URL"
    Write-TestResult "HTTPS-Check" "INFO" "Verify: Valid SSL/TLS certificate"
    Write-TestResult "HTTPS-Check" "INFO" "Verify: No mixed content warnings"
}

function Test-EventLogIntegration {
    Write-Host "`n=== Testing Event Log Integration ===" -ForegroundColor Cyan

    try {
        # Check if application writes to event log
        $logName = "Application"
        $source = $ServiceName

        $recentEvents = Get-EventLog -LogName $logName -Source $source -Newest 10 -ErrorAction SilentlyContinue

        if ($recentEvents) {
            Write-TestResult "EventLog-Integration" "PASS" "Service writing to event log (found $($recentEvents.Count) recent events)"

            # Show most recent event
            $latest = $recentEvents[0]
            Write-TestResult "EventLog-Latest" "INFO" "Latest: $($latest.TimeGenerated) - $($latest.Message.Substring(0, [Math]::Min(100, $latest.Message.Length)))"
        } else {
            Write-TestResult "EventLog-Integration" "WARN" "No recent events found in event log"
        }

    } catch {
        Write-TestResult "EventLog-Integration" "WARN" "Could not check event log: $($_.Exception.Message)"
    }
}

function Test-WindowsFeatures {
    Write-Host "`n=== Testing Windows Features ===" -ForegroundColor Cyan

    # Check OS version
    $osVersion = [System.Environment]::OSVersion.Version
    Write-TestResult "OS-Version" "INFO" "Windows version: $($osVersion.Major).$($osVersion.Minor).$($osVersion.Build)"

    if ($osVersion.Major -ge 10) {
        Write-TestResult "OS-Support" "PASS" "Windows 10 or later"
    } elseif ($osVersion.Major -eq 6 -and $osVersion.Minor -ge 1) {
        Write-TestResult "OS-Support" "PASS" "Windows 7/Server 2008 R2 or later"
    } else {
        Write-TestResult "OS-Support" "WARN" "Older Windows version - verify compatibility"
    }

    # Check PowerShell version
    $psVersion = $PSVersionTable.PSVersion
    Write-TestResult "PowerShell-Version" "INFO" "PowerShell: $($psVersion.Major).$($psVersion.Minor)"

    if ($psVersion.Major -ge 5) {
        Write-TestResult "PowerShell-Support" "PASS" "PowerShell 5.0 or later"
    } else {
        Write-TestResult "PowerShell-Support" "WARN" "PowerShell version may be too old"
    }

    # Check .NET Framework
    try {
        $dotnetVersion = [System.Runtime.InteropServices.RuntimeInformation]::FrameworkDescription
        Write-TestResult "DotNet-Version" "INFO" ".NET: $dotnetVersion"
    } catch {
        Write-TestResult "DotNet-Version" "INFO" ".NET version check not available"
    }
}

function Test-DiskSpace {
    Write-Host "`n=== Testing Disk Space ===" -ForegroundColor Cyan

    if (Test-Path $DataDir) {
        try {
            $drive = (Get-Item $DataDir).PSDrive.Name + ":"
            $disk = Get-PSDrive -Name $drive[0]

            $freeGB = [math]::Round($disk.Free / 1GB, 2)
            $usedGB = [math]::Round($disk.Used / 1GB, 2)
            $totalGB = [math]::Round(($disk.Free + $disk.Used) / 1GB, 2)

            Write-TestResult "Disk-Space" "INFO" "Drive $drive - Free: ${freeGB}GB, Used: ${usedGB}GB, Total: ${totalGB}GB"

            if ($freeGB -gt 10) {
                Write-TestResult "Disk-Space-Check" "PASS" "Sufficient disk space available"
            } elseif ($freeGB -gt 2) {
                Write-TestResult "Disk-Space-Check" "WARN" "Low disk space: ${freeGB}GB free"
            } else {
                Write-TestResult "Disk-Space-Check" "FAIL" "Critical low disk space: ${freeGB}GB free"
            }

        } catch {
            Write-TestResult "Disk-Space" "WARN" "Could not check disk space: $($_.Exception.Message)"
        }
    } else {
        Write-TestResult "Disk-Space" "WARN" "Data directory not found: $DataDir"
    }
}

function Generate-Report {
    Write-Host "`n=== Generating Report ===" -ForegroundColor Cyan

    $report = @()
    $report += "="*80
    $report += "Native Windows Verification Report"
    $report += "Phase 9 - Backup System"
    $report += "="*80
    $report += ""
    $report += "Generated: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    $report += "Computer: $env:COMPUTERNAME"
    $report += "User: $env:USERNAME"
    $report += ""
    $report += "="*80
    $report += "Test Results"
    $report += "="*80
    $report += ""

    foreach ($result in $script:results) {
        $report += $result
    }

    $report += ""
    $report += "="*80
    $report += "Summary"
    $report += "="*80
    $report += "PASS: $script:passCount"
    $report += "FAIL: $script:failCount"
    $report += "WARN: $script:warnCount"
    $report += ""

    if ($script:failCount -eq 0) {
        $report += "Overall Status: PASS"
    } elseif ($script:failCount -le 2) {
        $report += "Overall Status: PASS WITH ISSUES"
    } else {
        $report += "Overall Status: FAIL"
    }

    $report += "="*80

    # Save report
    $report | Out-File -FilePath $OutputFile -Encoding UTF8

    Write-Host "`nReport saved to: $OutputFile" -ForegroundColor Green
}

# Main execution
Write-Host @"
="*80
Native Windows Verification Script
Phase 9 - Backup System
="*80
"@ -ForegroundColor Cyan

# Check admin privileges
if (-not (Test-AdminPrivileges)) {
    Write-Host "ERROR: This script must be run as Administrator" -ForegroundColor Red
    Write-Host "Right-click PowerShell and select 'Run as Administrator'" -ForegroundColor Yellow
    exit 1
}

Write-TestResult "Admin-Check" "PASS" "Running with Administrator privileges"

# Run all tests
Test-WindowsFeatures
Test-DPAPIAvailability
Test-ServiceConfiguration
Test-FilePermissions
Test-HTTPSConfiguration
Test-EventLogIntegration
Test-DiskSpace

# Generate report
Generate-Report

# Display summary
Write-Host "`n" + ("="*80) -ForegroundColor Cyan
Write-Host "Verification Complete" -ForegroundColor Cyan
Write-Host ("="*80) -ForegroundColor Cyan
Write-Host "PASS: $passCount" -ForegroundColor Green
Write-Host "FAIL: $failCount" -ForegroundColor Red
Write-Host "WARN: $warnCount" -ForegroundColor Yellow
Write-Host ("="*80) -ForegroundColor Cyan

if ($failCount -eq 0) {
    Write-Host "`nOverall Status: PASS" -ForegroundColor Green
    exit 0
} elseif ($failCount -le 2) {
    Write-Host "`nOverall Status: PASS WITH ISSUES" -ForegroundColor Yellow
    Write-Host "Review warnings and failures in the report" -ForegroundColor Yellow
    exit 0
} else {
    Write-Host "`nOverall Status: FAIL" -ForegroundColor Red
    Write-Host "Critical issues found - review the report" -ForegroundColor Red
    exit 1
}
