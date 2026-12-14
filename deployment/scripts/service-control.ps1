#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Control and monitor the LAN Dashboard Windows service.

.DESCRIPTION
    This script provides management operations for the LAN Dashboard service:
    - Start, Stop, Restart the service
    - Check service status and health
    - View service logs
    - Test service endpoint

.PARAMETER Action
    The action to perform: Start, Stop, Restart, Status, Health, Logs, Test

.PARAMETER InstallPath
    The installation directory. Defaults to the repository root.

.PARAMETER LogLines
    Number of log lines to display (default: 50, used with -Action Logs)

.EXAMPLE
    .\service-control.ps1 -Action Status
    Check service status

.EXAMPLE
    .\service-control.ps1 -Action Restart
    Restart the service

.EXAMPLE
    .\service-control.ps1 -Action Logs -LogLines 100
    View last 100 log lines

.EXAMPLE
    .\service-control.ps1 -Action Health
    Perform health check (service status + endpoint test)

.NOTES
    Requires Administrator privileges for Start/Stop/Restart operations.
    Status and Logs can be run without admin privileges.
#>

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('Start', 'Stop', 'Restart', 'Status', 'Health', 'Logs', 'Test')]
    [string]$Action,

    [Parameter(Mandatory=$false)]
    [string]$InstallPath,

    [Parameter(Mandatory=$false)]
    [int]$LogLines = 50
)

# Error handling
$ErrorActionPreference = "Stop"

# Determine installation path
if (-not $InstallPath) {
    # Default to repository root (two levels up from scripts directory)
    $InstallPath = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
}

$InstallPath = $InstallPath.TrimEnd('\')

# Service directory
$serviceInstallDir = Join-Path $InstallPath "service"
$logsDir = Join-Path $serviceInstallDir "logs"

# =============================================================================
# Helper Functions
# =============================================================================

function Get-ServiceDetails {
    $service = Get-Service -Name "LANDashboard" -ErrorAction SilentlyContinue
    if (-not $service) {
        Write-Host "Service 'LANDashboard' is not installed" -ForegroundColor Red
        return $null
    }
    return $service
}

function Show-ServiceStatus {
    param($Service)

    Write-Host ""
    Write-Host "Service Status" -ForegroundColor Cyan
    Write-Host "==============" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "  Name:         $($Service.Name)" -ForegroundColor Gray
    Write-Host "  Display Name: $($Service.DisplayName)" -ForegroundColor Gray

    # Color code status
    $statusColor = switch ($Service.Status) {
        'Running' { 'Green' }
        'Stopped' { 'Yellow' }
        default { 'Red' }
    }
    Write-Host "  Status:       $($Service.Status)" -ForegroundColor $statusColor
    Write-Host "  Start Type:   $($Service.StartType)" -ForegroundColor Gray

    # Check if service can be managed
    if ($Service.CanStop) {
        Write-Host "  Can Stop:     Yes" -ForegroundColor Green
    } else {
        Write-Host "  Can Stop:     No" -ForegroundColor Yellow
    }

    Write-Host ""
}

function Show-ServiceLogs {
    param([int]$Lines)

    Write-Host ""
    Write-Host "Service Logs (last $Lines lines)" -ForegroundColor Cyan
    Write-Host "================================" -ForegroundColor Cyan
    Write-Host ""

    if (-not (Test-Path $logsDir)) {
        Write-Host "Log directory not found: $logsDir" -ForegroundColor Yellow
        return
    }

    # Find most recent log file
    $logFiles = Get-ChildItem -Path $logsDir -Filter "*.log" -File | Sort-Object LastWriteTime -Descending

    if ($logFiles.Count -eq 0) {
        Write-Host "No log files found in: $logsDir" -ForegroundColor Yellow
        return
    }

    $latestLog = $logFiles[0]
    Write-Host "Log file: $($latestLog.Name)" -ForegroundColor Gray
    Write-Host "Last modified: $($latestLog.LastWriteTime)" -ForegroundColor Gray
    Write-Host ""

    # Read and display log lines
    try {
        $allLines = Get-Content -Path $latestLog.FullName -Tail $Lines -ErrorAction Stop
        foreach ($line in $allLines) {
            # Color code log levels
            if ($line -match '\[ERROR\]|\bERROR\b|Exception|Failed') {
                Write-Host $line -ForegroundColor Red
            } elseif ($line -match '\[WARNING\]|\bWARN\b') {
                Write-Host $line -ForegroundColor Yellow
            } elseif ($line -match '\[INFO\]|\bINFO\b') {
                Write-Host $line -ForegroundColor Cyan
            } else {
                Write-Host $line -ForegroundColor Gray
            }
        }
    } catch {
        Write-Host "Failed to read log file: $($_.Exception.Message)" -ForegroundColor Red
    }

    Write-Host ""
    Write-Host "Log directory: $logsDir" -ForegroundColor Gray
    Write-Host ""
}

function Test-ServiceEndpoint {
    Write-Host ""
    Write-Host "Testing Service Endpoint" -ForegroundColor Cyan
    Write-Host "========================" -ForegroundColor Cyan
    Write-Host ""

    # Read configuration to get port
    $configPath = Join-Path $InstallPath "backend\config.toml"
    $port = 8000  # Default port

    if (Test-Path $configPath) {
        try {
            $configContent = Get-Content $configPath -Raw
            if ($configContent -match 'port\s*=\s*(\d+)') {
                $port = $matches[1]
            }
        } catch {
            Write-Host "Warning: Could not read config.toml, using default port $port" -ForegroundColor Yellow
        }
    }

    $baseUrl = "http://localhost:$port"
    $healthUrl = "$baseUrl/api/health"

    Write-Host "Testing URL: $healthUrl" -ForegroundColor Gray
    Write-Host ""

    try {
        $response = Invoke-WebRequest -Uri $healthUrl -TimeoutSec 5 -UseBasicParsing -ErrorAction Stop
        Write-Host "✓ Endpoint responding" -ForegroundColor Green
        Write-Host "  Status Code: $($response.StatusCode)" -ForegroundColor Gray
        Write-Host "  Response:" -ForegroundColor Gray
        Write-Host "  $($response.Content)" -ForegroundColor Cyan
        return $true
    } catch {
        Write-Host "✗ Endpoint not responding" -ForegroundColor Red
        Write-Host "  Error: $($_.Exception.Message)" -ForegroundColor Red
        return $false
    }
}

function Invoke-HealthCheck {
    param($Service)

    Write-Host ""
    Write-Host "Service Health Check" -ForegroundColor Cyan
    Write-Host "====================" -ForegroundColor Cyan
    Write-Host ""

    $healthy = $true

    # Check 1: Service exists
    if (-not $Service) {
        Write-Host "✗ Service not installed" -ForegroundColor Red
        return $false
    }
    Write-Host "✓ Service installed" -ForegroundColor Green

    # Check 2: Service running
    if ($Service.Status -eq 'Running') {
        Write-Host "✓ Service running" -ForegroundColor Green
    } else {
        Write-Host "✗ Service not running (Status: $($Service.Status))" -ForegroundColor Red
        $healthy = $false
    }

    # Check 3: Executable exists
    $backendExe = Join-Path $InstallPath "backend\lan-dashboard.exe"
    if (Test-Path $backendExe) {
        Write-Host "✓ Backend executable found" -ForegroundColor Green
    } else {
        Write-Host "✗ Backend executable missing: $backendExe" -ForegroundColor Red
        $healthy = $false
    }

    # Check 4: Configuration exists
    $configPath = Join-Path $InstallPath "backend\config.toml"
    if (Test-Path $configPath) {
        Write-Host "✓ Configuration file found" -ForegroundColor Green
    } else {
        Write-Host "⚠ Configuration file missing: $configPath" -ForegroundColor Yellow
    }

    # Check 5: Endpoint responding (only if service is running)
    if ($Service.Status -eq 'Running') {
        if (Test-ServiceEndpoint) {
            Write-Host "✓ Service endpoint responding" -ForegroundColor Green
        } else {
            Write-Host "✗ Service endpoint not responding" -ForegroundColor Red
            $healthy = $false
        }
    }

    # Check 6: Recent log activity
    if (Test-Path $logsDir) {
        $recentLogs = Get-ChildItem -Path $logsDir -Filter "*.log" -File |
            Where-Object { $_.LastWriteTime -gt (Get-Date).AddHours(-1) }
        if ($recentLogs.Count -gt 0) {
            Write-Host "✓ Recent log activity detected" -ForegroundColor Green
        } else {
            Write-Host "⚠ No recent log activity (last hour)" -ForegroundColor Yellow
        }
    }

    Write-Host ""
    if ($healthy) {
        Write-Host "Overall health: HEALTHY" -ForegroundColor Green
    } else {
        Write-Host "Overall health: UNHEALTHY" -ForegroundColor Red
    }

    return $healthy
}

# =============================================================================
# Main Actions
# =============================================================================

switch ($Action) {
    'Status' {
        $service = Get-ServiceDetails
        if ($service) {
            Show-ServiceStatus -Service $service
        }
    }

    'Start' {
        Write-Host ""
        Write-Host "Starting LAN Dashboard service..." -ForegroundColor Cyan
        Write-Host ""

        $service = Get-ServiceDetails
        if (-not $service) {
            exit 1
        }

        if ($service.Status -eq 'Running') {
            Write-Host "Service is already running" -ForegroundColor Yellow
            Show-ServiceStatus -Service $service
            exit 0
        }

        try {
            Start-Service -Name "LANDashboard"
            Write-Host "✓ Start command sent" -ForegroundColor Green
            Start-Sleep -Seconds 3

            $service = Get-ServiceDetails
            Show-ServiceStatus -Service $service

            if ($service.Status -eq 'Running') {
                Write-Host "Service started successfully!" -ForegroundColor Green
            } else {
                Write-Host "Warning: Service did not start properly" -ForegroundColor Yellow
                Write-Host "Check logs with: .\service-control.ps1 -Action Logs" -ForegroundColor Gray
            }
        } catch {
            Write-Host "Failed to start service: $($_.Exception.Message)" -ForegroundColor Red
            exit 1
        }
    }

    'Stop' {
        Write-Host ""
        Write-Host "Stopping LAN Dashboard service..." -ForegroundColor Cyan
        Write-Host ""

        $service = Get-ServiceDetails
        if (-not $service) {
            exit 1
        }

        if ($service.Status -eq 'Stopped') {
            Write-Host "Service is already stopped" -ForegroundColor Yellow
            Show-ServiceStatus -Service $service
            exit 0
        }

        try {
            Stop-Service -Name "LANDashboard" -Force
            Write-Host "✓ Stop command sent" -ForegroundColor Green
            Start-Sleep -Seconds 2

            $service = Get-ServiceDetails
            Show-ServiceStatus -Service $service

            if ($service.Status -eq 'Stopped') {
                Write-Host "Service stopped successfully!" -ForegroundColor Green
            } else {
                Write-Host "Warning: Service did not stop properly" -ForegroundColor Yellow
            }
        } catch {
            Write-Host "Failed to stop service: $($_.Exception.Message)" -ForegroundColor Red
            exit 1
        }
    }

    'Restart' {
        Write-Host ""
        Write-Host "Restarting LAN Dashboard service..." -ForegroundColor Cyan
        Write-Host ""

        $service = Get-ServiceDetails
        if (-not $service) {
            exit 1
        }

        try {
            if ($service.Status -eq 'Running') {
                Write-Host "Stopping service..." -ForegroundColor Gray
                Stop-Service -Name "LANDashboard" -Force
                Start-Sleep -Seconds 2
            }

            Write-Host "Starting service..." -ForegroundColor Gray
            Start-Service -Name "LANDashboard"
            Start-Sleep -Seconds 3

            $service = Get-ServiceDetails
            Show-ServiceStatus -Service $service

            if ($service.Status -eq 'Running') {
                Write-Host "Service restarted successfully!" -ForegroundColor Green
            } else {
                Write-Host "Warning: Service did not restart properly" -ForegroundColor Yellow
                Write-Host "Check logs with: .\service-control.ps1 -Action Logs" -ForegroundColor Gray
            }
        } catch {
            Write-Host "Failed to restart service: $($_.Exception.Message)" -ForegroundColor Red
            exit 1
        }
    }

    'Logs' {
        Show-ServiceLogs -Lines $LogLines
    }

    'Test' {
        Test-ServiceEndpoint | Out-Null
    }

    'Health' {
        $service = Get-ServiceDetails
        $healthy = Invoke-HealthCheck -Service $service
        if (-not $healthy) {
            exit 1
        }
    }
}

Write-Host ""
