# UAT Server Startup Script
# Prompts for database passwords and starts the server

param([int]$Port = 8000)

$ErrorActionPreference = 'Stop'

Write-Host "LAN Dashboard - UAT Startup" -ForegroundColor Cyan
Write-Host "=" * 60

# Prompt for database passwords
$misPassword = Read-Host 'MIS database password (hidden)' -AsSecureString
$lmisPassword = Read-Host 'LMIS password (Enter if none; hidden)' -AsSecureString

# Convert SecureString to plain text for environment variables
$misPlain = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($misPassword)
)
$lmisPlain = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($lmisPassword)
)

# Set environment variables
$env:LAN_MIS_PASSWORD = $misPlain
$env:LAN_LMIS_PASSWORD = $lmisPlain

# Clear plain text variables
$misPlain = $null
$lmisPlain = $null

Write-Host ""
Write-Host "Starting server on port $Port..." -ForegroundColor Green
Write-Host ""

# Start the server
$pythonPath = "C:\Users\Lenovo\AppData\Local\Programs\Python\Python311\python.exe"
& $pythonPath -m backend.start --port $Port

exit $LASTEXITCODE
