$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$pythonPath=Join-Path $projectRoot '.venv\Scripts\python.exe'
if(-not (Test-Path -LiteralPath (Join-Path $projectRoot 'frontend\dist\index.html'))){throw 'Build frontend first.'}
$buildArgs=@('-m','PyInstaller','--clean','--noconfirm','--onedir','--console','--contents-directory','.',
 '--name','KscPhase1Proof','--distpath',(Join-Path $projectRoot 'dist'),
 '--workpath',(Join-Path $projectRoot '.private\freeze-work'),
 '--specpath',(Join-Path $projectRoot '.private\freeze-spec'),
 '--paths',(Join-Path $projectRoot 'backend'),
 '--add-data',((Join-Path $projectRoot 'frontend\dist')+';frontend/dist'),
 '--collect-submodules','uvicorn','--copy-metadata','fastapi','--copy-metadata','pydantic',
 '--copy-metadata','starlette','--copy-metadata','uvicorn','--copy-metadata','bcrypt',
 '--exclude-module','pytest','--exclude-module','pyodbc','--exclude-module','tkinter',
 '--exclude-module','IPython','--exclude-module','matplotlib','--exclude-module','numpy',
 '--exclude-module','scipy','--exclude-module','pandas','--exclude-module','PIL',
 '--exclude-module','jedi','--exclude-module','notebook',
 (Join-Path $projectRoot 'backend\app\entry.py'))
& $pythonPath @buildArgs
if($LASTEXITCODE -ne 0){throw 'Candidate freeze failed.'}
& $pythonPath (Join-Path $projectRoot 'tools\manifest-proof.py')
if($LASTEXITCODE -ne 0){throw 'Candidate manifest validation failed.'}
