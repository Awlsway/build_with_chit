param([ValidateSet('Test','Remove')][string]$Mode='Test')
$ErrorActionPreference='Stop'
$install='D:\KscPhase1-ServiceProbe-R2'
$serviceName='KscPhase1Proof'
$ownershipPath=Join-Path $install 'OWNERSHIP.json'
$package=$PSScriptRoot
$report=[ordered]@{scope='Temporary WinSW dedicated-account encrypted-read probe';computer=$env:COMPUTERNAME;
 nativeServiceAccepted=$false;phase1Complete=$false;passed=$false;stage='Preflight'}
$owned=$null

function Save-Ownership {
 $temporary=$ownershipPath+'.tmp'
 $script:owned | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $temporary -Encoding UTF8
 Move-Item -LiteralPath $temporary -Destination $ownershipPath -Force
}
function Set-ProbeAcl([string]$Path,[string]$Sid,[string]$Rights) {
 $acl=New-Object Security.AccessControl.DirectorySecurity
 $acl.SetAccessRuleProtection($true,$false)
 $acl.SetOwner((New-Object Security.Principal.SecurityIdentifier('S-1-5-32-544')))
 $inheritance=[Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit'
 foreach($principal in @('S-1-5-18','S-1-5-32-544')) {
  $acl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule(
   (New-Object Security.Principal.SecurityIdentifier($principal)),'FullControl',$inheritance,'None','Allow')))
 }
 if($Sid){$acl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule(
  (New-Object Security.Principal.SecurityIdentifier($Sid)),$Rights,$inheritance,'None','Allow')))}
 Set-Acl -LiteralPath $Path -AclObject $acl
}
function Convert-PrivateText([Security.SecureString]$Value) {
 $pointer=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
 try {return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)}
 finally {[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)}
}
function Add-Element($Document,$Parent,[string]$Name,[string]$Value) {
 $element=$Document.CreateElement($Name);$element.InnerText=$Value
 [void]$Parent.AppendChild($element);return $element
}
function Write-ProbeXml([string]$Executable,[string]$Config,[string]$Profile) {
 $document=New-Object Xml.XmlDocument
 $service=$document.CreateElement('service');[void]$document.AppendChild($service)
 foreach($entry in @(@('id',$serviceName),@('name','LAN2 Phase1 temporary account probe'),
  @('description','One-shot feasibility test; no production acceptance'),@('executable',$Executable),
  @('arguments',('--service-probe-config "'+$Config+'"')),@('workingdirectory',(Split-Path -Parent $Executable)),
  @('startmode','Manual'),@('stoptimeout','30 sec'),@('stopparentprocessfirst','true'),
  @('logpath',(Join-Path $install 'private\state\logs')))) {
  [void](Add-Element $document $service $entry[0] $entry[1])
 }
 foreach($entry in @(@('USERPROFILE',$Profile),@('APPDATA',(Join-Path $Profile 'AppData\Roaming')),
  @('LOCALAPPDATA',(Join-Path $Profile 'AppData\Local')),
  @('TEMP',(Join-Path $install 'private\state\temp')),@('TMP',(Join-Path $install 'private\state\temp')))) {
  $element=$document.CreateElement('env');$element.SetAttribute('name',$entry[0]);$element.SetAttribute('value',$entry[1]);[void]$service.AppendChild($element)
 }
 $log=$document.CreateElement('log');$log.SetAttribute('mode','roll-by-size');[void]$service.AppendChild($log)
 [void](Add-Element $document $log 'sizeThreshold' '1024');[void](Add-Element $document $log 'keepFiles' '2')
 $document.Save((Join-Path $install 'KscPhase1Proof.xml'))
}
function Remove-OwnedResources {
 $result=[ordered]@{serviceRemoved=$false;accountRemoved=$false;profileRemoved=$false;passed=$false}
 try {
  if($script:owned.computer -ne $env:COMPUTERNAME -or $script:owned.install -ne $install -or
     $script:owned.serviceName -ne $serviceName -or $script:owned.username -notmatch '^KscP1P_[a-f0-9]{8}$') {throw 'Ownership mismatch'}
  $user=Get-LocalUser -Name $script:owned.username -ErrorAction SilentlyContinue
  if($user -and $user.SID.Value -ne $script:owned.sid){throw 'Account SID mismatch'}
  $service=Get-Service -Name $serviceName -ErrorAction SilentlyContinue
  if($service){
   $settings=Get-ItemProperty -LiteralPath ('HKLM:\SYSTEM\CurrentControlSet\Services\'+$serviceName)
   $expected='"'+(Join-Path $install 'KscPhase1Proof.exe')+'"'
   if($settings.ImagePath -ne $expected -or $settings.ObjectName -notin @(('.\'+$script:owned.username),($env:COMPUTERNAME+'\'+$script:owned.username))){throw 'Service binding mismatch'}
   if($service.Status -ne 'Stopped'){
    Stop-Service -Name $serviceName -ErrorAction Stop
    $service.WaitForStatus('Stopped',[TimeSpan]::FromSeconds(35))
   }
   & "$env:SystemRoot\System32\sc.exe" delete $serviceName | Out-Null
   if($LASTEXITCODE -ne 0){throw 'Service deletion failed'}
   $service.Dispose();$service=$null
   $deadline=(Get-Date).AddSeconds(15)
   while((Get-Service -Name $serviceName -ErrorAction SilentlyContinue) -and (Get-Date) -lt $deadline){Start-Sleep -Milliseconds 200}
   if(Get-Service -Name $serviceName -ErrorAction SilentlyContinue){throw 'Service deletion pending'}
  }
  $result.serviceRemoved=$true
  $profileKey='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\'+$script:owned.sid
  if(-not $script:owned.profile -and (Test-Path -LiteralPath $profileKey)){
   $script:owned.profile=[Environment]::ExpandEnvironmentVariables((Get-ItemProperty -LiteralPath $profileKey).ProfileImagePath)
  }
  if($script:owned.profile){
   $profile=[IO.Path]::GetFullPath($script:owned.profile).TrimEnd('\')
   $base=[IO.Path]::GetFullPath((Join-Path $env:SystemDrive 'Users')).TrimEnd('\')+'\'
   if(-not $profile.StartsWith($base,[StringComparison]::OrdinalIgnoreCase) -or
      (Split-Path -Leaf $profile) -ne $script:owned.username){throw 'Profile boundary mismatch'}
   if(Test-Path -LiteralPath $profileKey){
    $registered=[Environment]::ExpandEnvironmentVariables((Get-ItemProperty -LiteralPath $profileKey).ProfileImagePath)
    if([IO.Path]::GetFullPath($registered).TrimEnd('\') -ne $profile){throw 'Profile registry mismatch'}
    [PhaseOneAccount]::RemoveProfile($script:owned.sid,$profile)
   }
   if((Test-Path -LiteralPath $profileKey) -or (Test-Path -LiteralPath $profile)){throw 'Profile removal incomplete'}
  }
  $result.profileRemoved=$true
  if($user){
   [PhaseOneAccount]::ServiceRight($script:owned.sid,$false)
   Remove-LocalUser -Name $script:owned.username
  }
  $result.accountRemoved=$null -eq (Get-LocalUser -Name $script:owned.username -ErrorAction SilentlyContinue)
  $credentialFile=Join-Path $install 'private\credentials.dpapi'
  if(Test-Path -LiteralPath $credentialFile){Remove-Item -LiteralPath $credentialFile -Force}
  $result.passed=$result.serviceRemoved -and $result.accountRemoved -and $result.profileRemoved
 } catch {$result.failureType=$_.Exception.GetType().Name}
 return $result
}

if($env:COMPUTERNAME -ne 'DESKTOP-D0MOCER'){
 Write-Host 'This candidate targets only DESKTOP-D0MOCER. No system changes were made.'
 exit 1
}
$principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){
  Write-Host 'Opening an administrator test window on the spare PC. Accept Windows elevation.'
  $arguments=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"'),'-Mode',$Mode)
  $child=Start-Process -FilePath powershell.exe -Verb RunAs -ArgumentList $arguments -Wait -PassThru
  exit $child.ExitCode
}
try {
 $fileManifest=Get-Content -LiteralPath (Join-Path $package 'SERVICE_TEST_FILES.json') -Raw | ConvertFrom-Json
 $boundary=[IO.Path]::GetFullPath($package).TrimEnd('\')+'\'
 foreach($entry in $fileManifest.files){
  $candidate=[IO.Path]::GetFullPath((Join-Path $package $entry.path))
  if(-not $candidate.StartsWith($boundary,[StringComparison]::OrdinalIgnoreCase)){throw 'Manifest path outside package'}
  $item=Get-Item -LiteralPath $candidate
  if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked package file refused'}
  if((Get-FileHash -LiteralPath $candidate -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256){throw 'Native package file mismatch'}
 }
 Add-Type -Path (Join-Path $package 'native-account.cs')
 if($Mode -eq 'Remove'){
  $owned=Get-Content -LiteralPath $ownershipPath -Raw | ConvertFrom-Json
  $report.cleanup=Remove-OwnedResources
  $report.passed=$report.cleanup.passed
 } else {
  $cleanup=Get-Content -LiteralPath (Join-Path $package 'reports\CERTIFICATE_CLEANUP_RESULT.json') -Raw | ConvertFrom-Json
  if(-not $cleanup.passed -or $cleanup.computer -ne $env:COMPUTERNAME -or
     $cleanup.certificateThumbprint -ne '49C3141A963D63535548A4D98F7461D80D832C5A'){throw 'Complete exact certificate cleanup first'}
  if(Test-Path -LiteralPath $install){throw 'The dedicated install folder exists; review/remove prior proof resources first'}
  if(([IO.DriveInfo]::new('D:\')).DriveType -ne [IO.DriveType]::Fixed){throw 'The proof installation requires a fixed local D drive'}
  if(Get-Service -Name $serviceName -ErrorAction SilentlyContinue){throw 'Proof service name is already occupied'}
  & (Join-Path $package 'native-preflight.ps1')
  $preflight=Get-Content -LiteralPath (Join-Path $package 'reports\NATIVE_PREFLIGHT_RESULT.json') -Raw | ConvertFrom-Json
  if(-not $preflight.allListedChecksPassed){throw 'Package preflight failed'}
  $report.providerVersion=$preflight.providerVersion
  Add-Type -AssemblyName System.Windows.Forms
  $sources=@()
  foreach($kind in @('MIS','LMIS')){
   $dialog=New-Object System.Windows.Forms.OpenFileDialog
   $dialog.Filter='Access database (*.accdb)|*.accdb';$dialog.Title='Select '+$kind+' for the SERVICE account test'
   try {if($dialog.ShowDialog() -ne [Windows.Forms.DialogResult]::OK){throw 'Selection cancelled'};$sources += $dialog.FileName}
   finally {$dialog.Dispose()}
  }
  if($sources[0] -eq $sources[1]){throw 'Select two distinct inputs'}
  foreach($source in $sources){if((Get-Item -LiteralPath $source).Length -gt 67108864){throw 'Input exceeds proof limit'}}
  $hashes=@($sources | ForEach-Object {(Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash.ToLowerInvariant()})
  $misSecret=Read-Host 'MIS database password (hidden)' -AsSecureString
  $lmisSecret=Read-Host 'LMIS password (Enter if none; hidden)' -AsSecureString
  New-Item -ItemType Directory -Path $install | Out-Null
  Set-ProbeAcl $install '' ''
  $username='KscP1P_'+[Guid]::NewGuid().ToString('N').Substring(0,8)
  if(Get-LocalUser -Name $username -ErrorAction SilentlyContinue){throw 'Unexpected account collision'}
  $random=New-Object byte[] 32
  $rng=[Security.Cryptography.RandomNumberGenerator]::Create();try {$rng.GetBytes($random)}finally {$rng.Dispose()}
  $accountPassword=ConvertTo-SecureString ('aA9!'+[Convert]::ToBase64String($random)) -AsPlainText -Force
  $report.stage='CreateDedicatedAccount'
  $user=New-LocalUser -Name $username -Password $accountPassword -AccountNeverExpires -PasswordNeverExpires -UserMayNotChangePassword -Description 'LAN2 isolated one-shot feasibility probe'
  $owned=[ordered]@{computer=$env:COMPUTERNAME;install=$install;serviceName=$serviceName;username=$username;
   sid=$user.SID.Value;profile=$null;rightGranted=$false;serviceCreated=$false}
  Save-Ownership
  [PhaseOneAccount]::ServiceRight($owned.sid,$true);$owned.rightGranted=$true;Save-Ownership
  $report.stage='InitializeProfile'
  $owned.profile=[PhaseOneAccount]::Create($owned.sid,$username);Save-Ownership
  Set-ProbeAcl $install $owned.sid 'ReadAndExecute'
  Copy-Item -LiteralPath (Join-Path $package 'runtime') -Destination (Join-Path $install 'runtime') -Recurse
  Copy-Item -LiteralPath (Join-Path $package 'service-wrapper\WinSW.NET461.exe') -Destination (Join-Path $install 'KscPhase1Proof.exe')
  $private=Join-Path $install 'private';New-Item -ItemType Directory -Path $private | Out-Null
  Set-ProbeAcl $private $owned.sid 'ReadAndExecute'
  $inputs=Join-Path $private 'inputs';New-Item -ItemType Directory -Path $inputs | Out-Null
  $state=Join-Path $private 'state';New-Item -ItemType Directory -Path $state | Out-Null
  Set-ProbeAcl $state $owned.sid 'Modify'
  New-Item -ItemType Directory -Path (Join-Path $state 'logs'),(Join-Path $state 'temp') | Out-Null
  $copies=@((Join-Path $inputs 'MY6.accdb'),(Join-Path $inputs 'LMY6.accdb'))
  for($i=0;$i -lt 2;$i++){
   [IO.File]::Copy($sources[$i],$copies[$i],$false)
   (Get-Item -LiteralPath $copies[$i]).IsReadOnly=$true
   if((Get-FileHash -LiteralPath $copies[$i] -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hashes[$i]){throw 'Protected copy mismatch'}
  }
  $report.stage='ProtectCredentials'
  Add-Type -AssemblyName System.Security
  $config=@{expectedSid=$owned.sid;misPassword=(Convert-PrivateText $misSecret);lmisPassword=(Convert-PrivateText $lmisSecret);inputHashes=$hashes}
  $bytes=[Text.Encoding]::UTF8.GetBytes(($config | ConvertTo-Json -Compress))
  try {
   $cipher=[Security.Cryptography.ProtectedData]::Protect($bytes,$null,[Security.Cryptography.DataProtectionScope]::LocalMachine)
   [IO.File]::WriteAllBytes((Join-Path $private 'credentials.dpapi'),$cipher)
  } finally {[Array]::Clear($bytes,0,$bytes.Length);$config=$null;$misSecret=$null;$lmisSecret=$null}
  Write-ProbeXml (Join-Path $install 'runtime\KscPhase1Proof.exe') (Join-Path $private 'credentials.dpapi') $owned.profile
  $report.inputSha256=@{mis=$hashes[0];lmis=$hashes[1]};$report.accountSid=$owned.sid
  $report.configurationSha256=(Get-FileHash -LiteralPath (Join-Path $install 'KscPhase1Proof.xml') -Algorithm SHA256).Hash.ToLowerInvariant()
  $report.runtimeSha256=(Get-FileHash -LiteralPath (Join-Path $install 'runtime\KscPhase1Proof.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
  $report.stage='CreateService'
  $credential=New-Object Management.Automation.PSCredential(($env:COMPUTERNAME+'\'+$username),$accountPassword)
  New-Service -Name $serviceName -BinaryPathName ('"'+(Join-Path $install 'KscPhase1Proof.exe')+'"') -Credential $credential -StartupType Manual -DisplayName 'LAN2 Phase1 temporary account probe' | Out-Null
  $owned.serviceCreated=$true;Save-Ownership;$credential=$null;$accountPassword=$null
  $settings=Get-ItemProperty -LiteralPath ('HKLM:\SYSTEM\CurrentControlSet\Services\'+$serviceName)
  if($settings.ObjectName -notin @(('.\'+$username),($env:COMPUTERNAME+'\'+$username))){throw 'Service account binding mismatch'}
  $report.stage='RunServiceProbe'
  Write-Host 'Reading protected copies under the temporary Windows service account. Please wait...'
  $watch=[Diagnostics.Stopwatch]::StartNew();Start-Service -Name $serviceName
  $probePath=Join-Path $state 'probe-result.json'
  $deadline=(Get-Date).AddSeconds(100)
  while(-not (Test-Path -LiteralPath $probePath) -and (Get-Date) -lt $deadline){Start-Sleep -Milliseconds 300}
  if(-not (Test-Path -LiteralPath $probePath)){throw 'Service probe report timed out'}
  # The child writes once immediately before exiting. Allow its write/exit to settle.
  Start-Sleep -Milliseconds 500
  $report.probe=Get-Content -LiteralPath $probePath -Raw | ConvertFrom-Json
  $watch.Stop();$report.serviceProbeSeconds=[Math]::Round($watch.Elapsed.TotalSeconds,3)
  $report.serviceProbePassed=$report.probe.passed -and $report.probe.actualSid -eq $owned.sid -and $report.probe.nonAdministrator
  $report.stage='VerifySources'
  $report.originalInputsUnchanged=(@(0,1 | ForEach-Object {(Get-FileHash -LiteralPath $sources[$_] -Algorithm SHA256).Hash.ToLowerInvariant() -eq $hashes[$_]}) -notcontains $false)
  $report.privateCopiesUnchanged=(@(0,1 | ForEach-Object {(Get-FileHash -LiteralPath $copies[$_] -Algorithm SHA256).Hash.ToLowerInvariant() -eq $hashes[$_]}) -notcontains $false)
 }
} catch {
 $report.failureType=$_.Exception.GetType().Name
 $report.failureHResult=$_.Exception.HResult
 if($_.Exception.InnerException){$report.innerFailureType=$_.Exception.InnerException.GetType().Name;$report.innerHResult=$_.Exception.InnerException.HResult}
 Write-Host ('Test stopped at '+$report.stage+'. No passwords are included in the report.')
} finally {
 if($Mode -eq 'Test' -and $owned){$report.cleanup=Remove-OwnedResources}
 if($Mode -eq 'Test'){
  $report.passed=$report.Contains('serviceProbePassed') -and $report.serviceProbePassed -and $report.originalInputsUnchanged -and $report.privateCopiesUnchanged -and $report.cleanup.passed -and -not $report.Contains('failureType')
 }
 $report.remainingChecks=@('actual unintended-user ACL denial','trusted HTTPS under service identity','graceful shutdown/worker cleanup','startup/reboot/recovery','clean-target proof','ACE deployment support review')
 $reports=Join-Path $package 'reports';New-Item -ItemType Directory -Path $reports -Force | Out-Null
 $name=if($Mode -eq 'Remove'){'SERVICE_PROBE_CLEANUP_RESULT.json'}else{'SERVICE_ACCOUNT_RESULT.json'}
 $report | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $reports $name) -Encoding UTF8
 Write-Host ('Saved reports\'+$name+'. Share this report. No full service/Phase 1 acceptance is claimed.')
 if($owned){Write-Host 'Proof files are retained in D:\KscPhase1-ServiceProbe-R2; no original database was deleted.'}
}
if(-not $report.passed){exit 1}
