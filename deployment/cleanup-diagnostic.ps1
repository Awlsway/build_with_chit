# Read-only target diagnosis. Writes only reports in this extracted tool folder.
$ErrorActionPreference='Stop'
$install='D:\KscPhase1-ServiceProbe-R2'
$expectedSid='S-1-5-21-307693098-3671950237-2780939571-1003'
$report=[ordered]@{scope='Read-only R2 profile/account cleanup diagnosis';computer=$env:COMPUTERNAME;
 systemChangesMade=$false;cleanupAttempted=$false;diagnosticCompleted=$false;stage='TargetCheck'}

function Get-SafeError($Exception) {
 $chain=@();$errorItem=$Exception
 for($depth=0;$errorItem -and $depth -lt 5;$depth++){
  $item=[ordered]@{type=$errorItem.GetType().Name;hresult=$errorItem.HResult}
  $raw=[uint32]([long]$errorItem.HResult -band 0xffffffffL)
  if(($raw -band 0xffff0000L) -eq 0x80070000L){$item.win32Code=$raw -band 65535}
  if($errorItem -is [ComponentModel.Win32Exception]){$item.nativeErrorCode=$errorItem.NativeErrorCode}
  $chain += [pscustomobject]$item;$errorItem=$errorItem.InnerException
 }
 return $chain
}
function Assert-DiagnosticOwnership($Owned,[string]$Computer,[string]$Root,[string]$Sid) {
 if($Owned.computer -ne $Computer -or $Owned.install -ne $Root -or $Owned.sid -ne $Sid -or
    $Owned.serviceName -ne 'KscPhase1Proof' -or $Owned.username -notmatch '^KscP1P_[a-f0-9]{8}$'){
  throw 'Unexpected proof ownership'
 }
 if(-not $Owned.profile){throw 'No recorded profile path'}
 $profile=[IO.Path]::GetFullPath($Owned.profile).TrimEnd('\')
 $users=[IO.Path]::GetFullPath((Join-Path $env:SystemDrive 'Users')).TrimEnd('\')+'\'
 if(-not $profile.StartsWith($users,[StringComparison]::OrdinalIgnoreCase) -or
    (Split-Path -Leaf $profile) -ne $Owned.username){throw 'Profile boundary mismatch'}
 return $profile
}
function Get-ProfileFileState([string]$Path) {
 $result=[ordered]@{exists=[IO.File]::Exists($Path);exclusiveReadOpened=$false}
 if($result.exists){
  $stream=$null
  try {$stream=[IO.File]::Open($Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::None);$result.exclusiveReadOpened=$true}
  catch {$result.errors=Get-SafeError $_.Exception}
  finally {if($stream){$stream.Dispose()}}
 }
 return $result
}

if($env:COMPUTERNAME -ne 'DESKTOP-D0MOCER'){
 Write-Host 'This read-only tool targets only DESKTOP-D0MOCER. Nothing was changed.';exit 1
}
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){
 Write-Host 'Accept administrator elevation to READ the temporary profile metadata.'
 $arguments=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"'))
 $child=Start-Process -FilePath powershell.exe -Verb RunAs -ArgumentList $arguments -Wait -PassThru
 exit $child.ExitCode
}
try {
 $report.stage='OwnershipCheck'
 $owned=Get-Content -LiteralPath (Join-Path $install 'OWNERSHIP.json') -Raw | ConvertFrom-Json
 $profile=Assert-DiagnosticOwnership $owned $env:COMPUTERNAME $install $expectedSid
 $report.accountSid=$owned.sid;$report.temporaryAccount=$owned.username
 $report.profilePath=$profile
 $user=Get-LocalUser -Name $owned.username -ErrorAction SilentlyContinue
 if($user -and $user.SID.Value -ne $expectedSid){throw 'Account identity changed'}
 $report.accountExists=$null -ne $user
 $report.stage='ServiceMetadata'
 $service=Get-Service -Name 'KscPhase1Proof' -ErrorAction SilentlyContinue
 $report.serviceExists=$null -ne $service
 if($service){
  $report.serviceStatus=$service.Status.ToString();$service.Dispose()
  $registered=Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Services\KscPhase1Proof'
  $report.serviceBindingMatches=($registered.ImagePath -eq ('"'+(Join-Path $install 'KscPhase1Proof.exe')+'"')) -and
   ($registered.ObjectName -in @(('.\'+$owned.username),($env:COMPUTERNAME+'\'+$owned.username)))
 }
 $report.stage='ProfileMetadata'
 $key='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\'+$expectedSid
 $report.profileRegistryExists=Test-Path -LiteralPath $key
 if($report.profileRegistryExists){
  $registered=Get-ItemProperty -LiteralPath $key
  $registeredPath=[Environment]::ExpandEnvironmentVariables($registered.ProfileImagePath)
  $report.profileRegistryMatches=[IO.Path]::GetFullPath($registeredPath).TrimEnd('\') -eq $profile
  if(-not $report.profileRegistryMatches){throw 'Registered profile identity changed'}
  foreach($name in @('State','RefCount')){
   if($registered.PSObject.Properties.Name -contains $name){$report['registry'+$name]=[long]$registered.$name}
  }
 }
 $report.profileDirectoryExists=Test-Path -LiteralPath $profile -PathType Container
 $report.userHiveLoaded=Test-Path -LiteralPath ('Registry::HKEY_USERS\'+$expectedSid)
 $report.classesHiveLoaded=Test-Path -LiteralPath ('Registry::HKEY_USERS\'+$expectedSid+'_Classes')
 # No data is read from the hive file. This tests whether Windows allows a read handle.
 $report.profileFile=Get-ProfileFileState (Join-Path $profile 'NTUSER.DAT')
 try {
  $cim=Get-CimInstance -ClassName Win32_UserProfile -Filter ("SID='"+$expectedSid+"'") -ErrorAction Stop
  $report.cimProfilePresent=$null -ne $cim
  if($cim){$report.cimLoaded=[bool]$cim.Loaded;$report.cimSpecial=[bool]$cim.Special;$report.cimStatus=[long]$cim.Status}
 } catch {$report.cimErrors=Get-SafeError $_.Exception}
 $report.stage='ProcessMetadata'
 $processes=@()
 foreach($process in @(Get-Process -Name 'KscPhase1Proof' -ErrorAction SilentlyContinue)){
  try {
   if($process.Path -in @((Join-Path $install 'KscPhase1Proof.exe'),(Join-Path $install 'runtime\KscPhase1Proof.exe'))){
    $processes += [pscustomobject]@{pid=$process.Id;path=$process.Path}
   }
  } catch {$report.processMetadataErrors=Get-SafeError $_.Exception}
  finally {$process.Dispose()}
 }
 $report.ownedProcesses=$processes
 $report.diagnosticCompleted=$true;$report.stage='Complete'
} catch {$report.errors=Get-SafeError $_.Exception}
finally {
 $reports=Join-Path $PSScriptRoot 'reports';New-Item -ItemType Directory -Path $reports -Force | Out-Null
 $report | ConvertTo-Json -Depth 9 | Set-Content -LiteralPath (Join-Path $reports 'CLEANUP_DIAGNOSTIC_RESULT.json') -Encoding UTF8
 Write-Host 'Saved reports\CLEANUP_DIAGNOSTIC_RESULT.json. No account/profile/service/registry changes were attempted.'
}
if(-not $report.diagnosticCompleted){exit 1}
