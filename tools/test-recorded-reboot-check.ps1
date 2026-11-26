$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
$path=Join-Path $project 'deployment\record-reboot-check.ps1'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Reporting launcher syntax failure'}
foreach($definition in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 . ([ScriptBlock]::Create($definition.Extent.Text))
}
$folder=Join-Path ([IO.Path]::GetTempPath()) ('lan2-report-fixture-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $folder | Out-Null
$reportPath=Join-Path $folder 'native.json'
$started=[DateTime]::UtcNow
$missing=Read-FreshReport $reportPath $null $started
if($missing.fresh -or $null -ne $missing.report){throw 'Missing report was accepted'}
'{"passed":true}' | Set-Content -LiteralPath $reportPath -Encoding UTF8
(Get-Item -LiteralPath $reportPath).LastWriteTimeUtc=$started.AddMinutes(-5)
$before=Get-ReportSnapshot $reportPath
$old=Read-FreshReport $reportPath $before $started
if($old.fresh -or $null -ne $old.report){throw 'Old successful report was accepted as fresh'}
$fresh=Read-FreshReport $reportPath $null $started
if($fresh.fresh){throw 'Old timestamp accepted without previous snapshot'}
(Get-Item -LiteralPath $reportPath).LastWriteTimeUtc=$started.AddSeconds(1)
$fresh=Read-FreshReport $reportPath $before $started
if(-not $fresh.fresh -or -not $fresh.report.passed){throw 'Rewritten identical content not recognized by write time'}
$same=Read-FreshReport $reportPath (Get-ReportSnapshot $reportPath) $started
if($same.fresh){throw 'Unchanged recent report accepted as new'}
'invalid json' | Set-Content -LiteralPath $reportPath -Encoding UTF8
$bad=Read-FreshReport $reportPath $before $started
if($bad.fresh -or -not $bad.readErrorType){throw 'Malformed report accepted'}
$bundlePath=Join-Path $folder 'bundle.json'
$bundle=[ordered]@{runId='fixture';passed=$false;native=$bad}
Save-Bundle $bundle $bundlePath
$saved=Get-Content -LiteralPath $bundlePath -Raw | ConvertFrom-Json
if($saved.runId -ne 'fixture' -or -not $saved.updatedUtc -or $saved.passed){throw 'Bundle evidence save failed'}
if(Test-Path -LiteralPath ($bundlePath+'.tmp')){throw 'Atomic report temporary file remains'}
Write-Host 'PASS: PowerShell syntax; missing, old, unchanged and malformed reports rejected; fresh rewrite recognized; atomic bundle persisted. Fixture only; no service, registry, trust or reboot changes.'
