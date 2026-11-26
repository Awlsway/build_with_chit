$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'The proof Python environment is missing.' }
& $pythonPath -m pip install -r (Join-Path $projectRoot 'backend\requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Do not claim the proof is ready.' }
& $pythonPath -c 'import bcrypt; print("bcrypt installed:", bcrypt.__version__)'
exit $LASTEXITCODE
