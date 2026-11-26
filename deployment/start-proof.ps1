param([int]$Port = 8454, [string]$Certificate = '', [string]$PrivateKey = '')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Create the proof Python environment first.' }
if (-not (Test-Path -LiteralPath (Join-Path $projectRoot 'frontend\dist\index.html'))) { throw 'Build the proof frontend first.' }
if ([bool]$Certificate -ne [bool]$PrivateKey) { throw 'Supply both TLS files or neither.' }
$arguments = @('-m','uvicorn','app.main:create_app','--factory','--app-dir',(Join-Path $projectRoot 'backend'),'--host','127.0.0.1','--port',"$Port",'--no-proxy-headers')
if ($Certificate) {
    $arguments += @('--ssl-certfile',(Resolve-Path -LiteralPath $Certificate).Path,'--ssl-keyfile',(Resolve-Path -LiteralPath $PrivateKey).Path)
} else {
    Write-Host 'Synthetic loopback HTTP proof only. Native trusted HTTPS is not established.'
}
& $pythonPath @arguments
exit $LASTEXITCODE
