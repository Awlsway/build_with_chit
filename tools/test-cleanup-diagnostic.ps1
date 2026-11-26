$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
$source=Join-Path $project 'deployment\cleanup-diagnostic.ps1'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Diagnostic syntax error'}
foreach($definition in $ast.FindAll({param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 . ([ScriptBlock]::Create($definition.Extent.Text))
}
$danger=@('Remove-Item','Remove-LocalUser','Stop-Service','Remove-Service','Set-Acl','New-LocalUser','New-Service','Set-ItemProperty','Remove-ItemProperty','Import-Certificate','Invoke-CimMethod')
foreach($command in $ast.FindAll({param($node) $node -is [Management.Automation.Language.CommandAst]},$true)){
 if($command.GetCommandName() -in $danger){throw 'Mutating command in read-only tool'}
}
$owned=[pscustomobject]@{computer='SYNTHETIC';install='D:\KscPhase1-ServiceProbe-R2';sid='synthetic-sid';serviceName='KscPhase1Proof';username='KscP1P_1234abcd';profile=(Join-Path $env:SystemDrive 'Users\KscP1P_1234abcd')}
$path=Assert-DiagnosticOwnership $owned 'SYNTHETIC' $owned.install 'synthetic-sid'
if($path -ne $owned.profile){throw 'Valid profile boundary failed'}
foreach($change in @('sid','computer','profile')){
 $old=$owned.$change;$owned.$change=if($change -eq 'profile'){'C:\Windows'}else{'different'}
 $rejected=$false
 try {[void](Assert-DiagnosticOwnership $owned 'SYNTHETIC' 'D:\KscPhase1-ServiceProbe-R2' 'synthetic-sid')}
 catch {$rejected=$true}
 $owned.$change=$old
 if(-not $rejected){throw 'Changed identity/profile accepted'}
}
$testFile=Join-Path $env:TEMP ('lan2-readonly-check-'+[Guid]::NewGuid().ToString('N')+'.txt')
[IO.File]::WriteAllText($testFile,'synthetic')
$handle=[IO.File]::Open($testFile,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::None)
try {
 $state=Get-ProfileFileState $testFile
 if($state.exclusiveReadOpened -or -not $state.errors){throw 'Locked file was not diagnosed'}
} finally {$handle.Dispose()}
$state=Get-ProfileFileState $testFile
if(-not $state.exclusiveReadOpened -or [IO.File]::ReadAllText($testFile) -ne 'synthetic'){throw 'Read-only handle check changed file'}
$inner=[ComponentModel.Win32Exception]::new(32)
$outer=[Exception]::new('SENSITIVE-SENTINEL',$inner)
$safe=Get-SafeError $outer | ConvertTo-Json -Depth 6
if($safe.Contains('SENSITIVE-SENTINEL') -or -not $safe.Contains('nativeErrorCode')){throw 'Exception sanitization failed'}
Write-Host 'PASS: ownership guards, read-only command audit, locked/unlocked file diagnosis and sanitized native error chain. No target resources changed.'
