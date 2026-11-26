$ErrorActionPreference='Stop'

function Get-ReportSnapshot([string]$Path){
 if(-not (Test-Path -LiteralPath $Path -PathType Leaf)){return $null}
 $item=Get-Item -LiteralPath $Path
 if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked report refused'}
 return [pscustomobject]@{lastWriteUtc=$item.LastWriteTimeUtc.ToString('o');sha256=(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()}
}
function Read-FreshReport([string]$Path,$Before,[DateTime]$StartedUtc){
 $after=Get-ReportSnapshot $Path
 $fresh=$null -ne $after -and [DateTime]::Parse($after.lastWriteUtc).ToUniversalTime() -ge $StartedUtc.AddSeconds(-2) -and
  ($null -eq $Before -or $after.lastWriteUtc -ne $Before.lastWriteUtc -or $after.sha256 -ne $Before.sha256)
 $result=[ordered]@{fresh=$fresh;before=$Before;after=$after;report=$null}
 if($fresh){
  try {$result.report=Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json}
  catch {$result.fresh=$false;$result.readErrorType=$_.Exception.GetType().Name}
 }
 return $result
}
function Assert-OriginalPackage([string]$Root){
 $manifestPath=Join-Path $Root 'LIFECYCLE_FILES.json'
 $expected='9b7f50ca44a9a2098e0370a3bc79d2edc07ae169a76a5fd15ef7a173e6ac0b57'
 if((Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected){throw 'Different package manifest; no check launched'}
 $manifest=Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
 $boundary=[IO.Path]::GetFullPath($Root).TrimEnd('\')+'\'
 foreach($entry in $manifest.files){
  $path=[IO.Path]::GetFullPath((Join-Path $Root $entry.path))
  if(-not $path.StartsWith($boundary,[StringComparison]::OrdinalIgnoreCase)){throw 'Unsafe package path'}
  if((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked package file refused'}
  if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256){throw 'Package file mismatch; no check launched'}
 }
}
function Save-Bundle($Bundle,[string]$Path){
 $Bundle.updatedUtc=[DateTime]::UtcNow.ToString('o')
 $temporary=$Path+'.tmp'
 $Bundle | ConvertTo-Json -Depth 24 | Set-Content -LiteralPath $temporary -Encoding UTF8
 Move-Item -LiteralPath $temporary -Destination $Path -Force
}

$runId=[Guid]::NewGuid().ToString('N')
$runFolder=Join-Path $PSScriptRoot ('reports\'+$runId)
New-Item -ItemType Directory -Path $runFolder -Force | Out-Null
$bundlePath=Join-Path $runFolder 'REBOOT_CHECK_BUNDLE.json'
$bundle=[ordered]@{scope='Recorded invocation of existing reboot checker; no installation';reportingRevision=1;runId=$runId;
 computer=$env:COMPUTERNAME;startedUtc=[DateTime]::UtcNow.ToString('o');stage='TargetCheck';passed=$false;phase1Complete=$false;checkerLaunched=$false}
try {
 Save-Bundle $bundle $bundlePath
 if($env:COMPUTERNAME -ne 'DESKTOP-D0MOCER'){throw 'Use on DESKTOP-D0MOCER only'}
 $bundle.liveBootBeforeUtc=(Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime().ToString('o')
 $bundle.stage='SelectExistingPackage';Save-Bundle $bundle $bundlePath
 Add-Type -AssemblyName System.Windows.Forms
 $dialog=New-Object System.Windows.Forms.OpenFileDialog
 $dialog.Title='Select Check-After-Reboot.bat in the EXISTING test package'
 $dialog.Filter='Existing reboot launcher (Check-After-Reboot.bat)|Check-After-Reboot.bat'
 if($dialog.ShowDialog() -ne [Windows.Forms.DialogResult]::OK){throw 'Selection cancelled'}
 $package=Split-Path -Parent $dialog.FileName
 $bundle.existingPackagePath=$package
 $bundle.stage='VerifyExistingPackage';Save-Bundle $bundle $bundlePath
 Assert-OriginalPackage $package
 $bundle.packageVerified=$true
 $names=@('SERVICE_REBOOT_RESULT.json','SERVICE_BROWSER_REBOOT_RESULT.json')
 $before=@{}
 foreach($name in $names){
  $path=Join-Path $package ('reports\'+$name)
  $before[$name]=Get-ReportSnapshot $path
  if($null -ne $before[$name]){Copy-Item -LiteralPath $path -Destination (Join-Path $runFolder ('PREVIOUS_'+$name))}
 }
 $bundle.stage='ExistingChecker';$bundle.checkerLaunched=$true
 $invokedUtc=[DateTime]::UtcNow
 $bundle.checkerInvokedUtc=$invokedUtc.ToString('o');Save-Bundle $bundle $bundlePath
 Write-Host ('Run ID: '+$runId)
 Write-Host ('Live Windows boot (UTC): '+$bundle.liveBootBeforeUtc)
 Write-Host 'Running the existing check. Accept its elevation prompt and use your existing test login.'
 # Separate process contains any exit/initialization failure in the old scripts.
 & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $package 'service-ui.ps1') -Mode Check
 $bundle.checkerExitCode=$LASTEXITCODE
 $bundle.native=Read-FreshReport (Join-Path $package ('reports\'+$names[0])) $before[$names[0]] $invokedUtc
 $bundle.browser=Read-FreshReport (Join-Path $package ('reports\'+$names[1])) $before[$names[1]] $invokedUtc
 $bundle.liveBootAfterUtc=(Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime().ToString('o')
 $bundle.bootStableDuringCheck=([DateTimeOffset]::Parse($bundle.liveBootBeforeUtc) -eq [DateTimeOffset]::Parse($bundle.liveBootAfterUtc))
 $bundle.nativeBootMatchesLive=$false
 if($bundle.native.fresh -and $bundle.native.report.currentBootUtc){
  $bundle.nativeBootMatchesLive=([DateTimeOffset]::Parse($bundle.native.report.currentBootUtc) -eq [DateTimeOffset]::Parse($bundle.liveBootBeforeUtc))
 }
 $bundle.passed=$bundle.checkerExitCode -eq 0 -and $bundle.native.fresh -and $bundle.browser.fresh -and
  $bundle.nativeBootMatchesLive -and $bundle.bootStableDuringCheck -and $bundle.native.report.passed -and $bundle.browser.report.passed
 $bundle.stage='Complete'
} catch {$bundle.failureType=$_.Exception.GetType().Name;Write-Host 'Recorded check incomplete. Share the bundle; do not reinstall or repeat.'}
finally {
 $bundle.completedUtc=[DateTime]::UtcNow.ToString('o')
 Save-Bundle $bundle $bundlePath
 Write-Host ('Saved: '+$bundlePath)
 Write-Host 'Earlier reports were preserved. Share REBOOT_CHECK_BUNDLE.json from this run folder.'
 Start-Process explorer.exe -ArgumentList ('"'+$runFolder+'"')
}
if(-not $bundle.passed){exit 1}
