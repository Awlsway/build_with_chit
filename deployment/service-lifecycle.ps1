param([ValidateSet('Install','Check','Restart','Remove')][string]$Mode='Install')
$ErrorActionPreference='Stop'
$install='D:\KscPhase1-ServiceHttps'
$serviceName='KscPhase1Proof'
$ownershipPath=Join-Path $install 'OWNERSHIP.json'
$package=$PSScriptRoot
$owned=$null
$report=[ordered]@{scope='Persistent WinSW/HTTPS native feasibility';computer=$env:COMPUTERNAME;mode=$Mode;
 nativeServiceAccepted=$false;phase1Complete=$false;passed=$false;stage='Preflight'}
if($env:COMPUTERNAME -ne 'DESKTOP-D0MOCER'){Write-Host 'This test targets only DESKTOP-D0MOCER.';exit 1}
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){
 $arguments=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"'),'-Mode',$Mode)
 $child=Start-Process powershell.exe -Verb RunAs -ArgumentList $arguments -Wait -PassThru
 exit $child.ExitCode
}
# Import only the five previously tested function definitions, never the probe
# script's main body. Their caller supplies this NEW root/ownership context.
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile((Join-Path $package 'service-account-test.ps1'),[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Helper syntax invalid'}
foreach($definition in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 if($definition.Name -in @('Save-Ownership','Set-ProbeAcl','Convert-PrivateText','Add-Element','Remove-OwnedResources')){
  . ([ScriptBlock]::Create($definition.Extent.Text))
 }
}
function Assert-Manifest {
 $manifest=Get-Content -LiteralPath (Join-Path $package 'LIFECYCLE_FILES.json') -Raw | ConvertFrom-Json
 $boundary=[IO.Path]::GetFullPath($package).TrimEnd('\')+'\'
 foreach($entry in $manifest.files){
  $path=[IO.Path]::GetFullPath((Join-Path $package $entry.path))
  if(-not $path.StartsWith($boundary,[StringComparison]::OrdinalIgnoreCase)){throw 'Unsafe manifest path'}
  if((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Linked payload refused'}
  if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256){throw 'Payload mismatch'}
 }
}
function Safe-Error($ErrorItem){
 $chain=@();$item=$ErrorItem.Exception
 for($i=0;$item -and $i -lt 5;$i++){
  $data=[ordered]@{type=$item.GetType().Name;hresult=$item.HResult}
  if($item -is [ComponentModel.Win32Exception]){$data.nativeErrorCode=$item.NativeErrorCode}
  $chain += [pscustomobject]$data;$item=$item.InnerException
 }
 return $chain
}
function Assert-Owned {
 if($owned.computer -ne $env:COMPUTERNAME -or $owned.install -ne $install -or $owned.serviceName -ne $serviceName -or $owned.username -notmatch '^KscP1P_[a-f0-9]{8}$'){throw 'Ownership mismatch'}
 $user=Get-LocalUser -Name $owned.username -ErrorAction SilentlyContinue
 if($user -and $user.SID.Value -ne $owned.sid){throw 'Account binding changed'}
 if((Get-FileHash -LiteralPath (Join-Path $install 'KscPhase1Proof.exe') -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'b5066b7bbdfba1293e5d15cda3caaea88fbeab35bd5b38c41c913d492aadfc4f'){throw 'Wrapper identity changed'}
 if(Get-Service -Name $serviceName -ErrorAction SilentlyContinue){
  $settings=Get-ItemProperty -LiteralPath ('HKLM:\SYSTEM\CurrentControlSet\Services\'+$serviceName)
  if($settings.ImagePath -ne ('"'+(Join-Path $install 'KscPhase1Proof.exe')+'"') -or
     $settings.ObjectName -notin @(('.\'+$owned.username),($env:COMPUTERNAME+'\'+$owned.username))){throw 'Service binding changed'}
 }
}
function Convert-AsciiJson($Object) {
 $json=$Object | ConvertTo-Json -Compress
 return [regex]::Replace($json,'[^\x00-\x7F]',{param($match) '\u'+([int][char]$match.Value).ToString('x4')})
}
function Run-Frozen([string[]]$Arguments,$InputObject) {
 $info=[Diagnostics.ProcessStartInfo]::new()
 $info.FileName=Join-Path $install 'runtime\KscPhase1Proof.exe'
 $info.Arguments=($Arguments | ForEach-Object {'"'+$_+'"'}) -join ' '
 $info.UseShellExecute=$false;$info.RedirectStandardInput=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true;$info.CreateNoWindow=$true
 $info.EnvironmentVariables['PROOF_STATE_ROOT']=Join-Path $install 'private\state'
 $process=[Diagnostics.Process]::new();$process.StartInfo=$info
 try {
  [void]$process.Start()
  $ascii=Convert-AsciiJson $InputObject
  $process.StandardInput.Write($ascii);$process.StandardInput.Close()
  $output=$process.StandardOutput.ReadToEnd();$unused=$process.StandardError.ReadToEnd();$process.WaitForExit()
  $result=$output | ConvertFrom-Json
  if($process.ExitCode -ne 0){$script:report.frozenFailure=$result;throw 'Frozen check failed'}
  return $result
 } finally {$process.Dispose()}
}
function Write-LifecycleXml {
 $document=[Xml.XmlDocument]::new();$service=$document.CreateElement('service');[void]$document.AppendChild($service)
 $exe=Join-Path $install 'runtime\KscPhase1Proof.exe';$config=Join-Path $install 'private\service.dpapi'
 foreach($entry in @(@('id',$serviceName),@('name','LAN2 Phase1 HTTPS service test'),
  @('description','Isolated feasibility only; not production adoption'),@('executable',$exe),
  @('startarguments',('--service-config "'+$config+'"')),@('stopexecutable',$exe),
  @('stoparguments',('--stop-service-config "'+$config+'"')),@('workingdirectory',(Join-Path $install 'runtime')),
  @('startmode','Automatic'),@('stoptimeout','90 sec'),@('stopparentprocessfirst','true'),
  @('logpath',(Join-Path $install 'private\state\logs')))){
  [void](Add-Element $document $service $entry[0] $entry[1])
 }
 foreach($entry in @(@('USERPROFILE',$owned.profile),@('APPDATA',(Join-Path $owned.profile 'AppData\Roaming')),
  @('LOCALAPPDATA',(Join-Path $owned.profile 'AppData\Local')),@('TEMP',(Join-Path $install 'private\state\temp')),
  @('TMP',(Join-Path $install 'private\state\temp')))){
  $element=$document.CreateElement('env');$element.SetAttribute('name',$entry[0]);$element.SetAttribute('value',$entry[1]);[void]$service.AppendChild($element)
 }
 $log=$document.CreateElement('log');$log.SetAttribute('mode','roll-by-size');[void]$service.AppendChild($log)
 [void](Add-Element $document $log 'sizeThreshold' '1024');[void](Add-Element $document $log 'keepFiles' '2')
 $document.Save((Join-Path $install 'KscPhase1Proof.xml'))
}
function Worker-Count {
 $exe=Join-Path $install 'runtime\KscPhase1Proof.exe'
 return @((Get-CimInstance Win32_Process -Filter "Name='KscPhase1Proof.exe'") | Where-Object {
  $_.ExecutablePath -eq $exe -and $_.CommandLine -match '(?i)(^|\s)--(ado-worker|service-config)(\s|$)'
 }).Count
}
function Stop-Owned {
 Assert-Owned
 $service=Get-Service -Name $serviceName -ErrorAction Stop
 try {
  if($service.Status -ne 'Stopped'){Stop-Service -Name $serviceName;$service.WaitForStatus('Stopped',[TimeSpan]::FromSeconds(105))}
 } finally {$service.Dispose()}
 if((Worker-Count) -ne 0){throw 'Owned server/ADO worker remained after stop'}
}
function Remove-DenyAccount {
 if(-not $owned.denyUsername){return}
 if($owned.denyUsername -notmatch '^KscP1D_[a-f0-9]{8}$'){throw 'Deny account ownership mismatch'}
 $user=Get-LocalUser -Name $owned.denyUsername -ErrorAction SilentlyContinue
 if($user -and $user.SID.Value -ne $owned.denySid){throw 'Deny account SID changed'}
 $key='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\'+$owned.denySid
 if(Test-Path -LiteralPath $key){throw 'Deny account acquired an unexpected profile; review before removal'}
 if($user){Remove-LocalUser -Name $owned.denyUsername}
}
function Remove-NativeTest {
 Assert-Owned
 $service=Get-Service -Name $serviceName -ErrorAction SilentlyContinue
 if($service){
  $service.Dispose();Set-Service -Name $serviceName -StartupType Disabled;Stop-Owned
  & "$env:SystemRoot\System32\sc.exe" delete $serviceName | Out-Null
  if($LASTEXITCODE -ne 0){throw 'Could not unregister proof service'}
 }
 Remove-DenyAccount
 $user=Get-LocalUser -Name $owned.username -ErrorAction SilentlyContinue
 if($user){Disable-LocalUser -Name $owned.username}
 $config=Join-Path $install 'private\service.dpapi'
 if(Test-Path -LiteralPath $config){Remove-Item -LiteralPath $config -Force}
 if((Test-Path -LiteralPath ('Registry::HKEY_USERS\'+$owned.sid)) -or (Test-Path -LiteralPath ('Registry::HKEY_USERS\'+$owned.sid+'_Classes'))){
  return [pscustomobject]@{passed=$false;serviceDisabledAndUnregistered=$true;accountDisabled=$true;restartNeededForProfile=$true}
 }
 return Remove-OwnedResources
}
try {
 Assert-Manifest
 Add-Type -Path (Join-Path $package 'native-account.cs')
 if($Mode -eq 'Install'){
  if(Test-Path -LiteralPath $install){throw 'Fresh dedicated installation directory required'}
  & (Join-Path $package 'native-preflight.ps1')
  $preflight=Get-Content -LiteralPath (Join-Path $package 'reports\NATIVE_PREFLIGHT_RESULT.json') -Raw | ConvertFrom-Json
  if(-not $preflight.allListedChecksPassed){throw 'Preflight failed'}
  $report.providerVersion=$preflight.providerVersion
  if(([IO.DriveInfo]::new('D:\')).DriveType -ne [IO.DriveType]::Fixed){throw 'Fixed local D drive required'}
  Add-Type -AssemblyName System.Windows.Forms
  $sources=@()
  foreach($kind in @('MIS','LMIS')){
   $dialog=[Windows.Forms.OpenFileDialog]::new();$dialog.Filter='Access database (*.accdb)|*.accdb';$dialog.Title='Select '+$kind
   try {if($dialog.ShowDialog() -ne [Windows.Forms.DialogResult]::OK){throw 'Cancelled'};$sources += $dialog.FileName}
   finally {$dialog.Dispose()}
  }
  if($sources[0] -eq $sources[1]){throw 'Distinct sources required'}
  foreach($path in $sources){if((Get-Item -LiteralPath $path).Length -gt 67108864){throw 'Input exceeds proof size limit'}}
  $hashes=@($sources | ForEach-Object {(Get-FileHash -LiteralPath $_ -Algorithm SHA256).Hash.ToLowerInvariant()})
  $mis=Read-Host 'MIS database password (hidden)' -AsSecureString
  $lmis=Read-Host 'LMIS password (Enter if none; hidden)' -AsSecureString
  $username=Read-Host 'NEW dashboard test username'
  $password=Read-Host 'NEW dashboard test password (hidden)' -AsSecureString
  $confirmation=Read-Host 'Confirm NEW dashboard test password' -AsSecureString
  if((Convert-PrivateText $password) -cne (Convert-PrivateText $confirmation)){throw 'Password mismatch'}
  New-Item -ItemType Directory -Path $install | Out-Null;Set-ProbeAcl $install '' ''
  $name='KscP1P_'+[Guid]::NewGuid().ToString('N').Substring(0,8)
  $random=[Guid]::NewGuid().ToString('N')+[Guid]::NewGuid().ToString('N')+'aA9!'
  $accountPassword=ConvertTo-SecureString $random -AsPlainText -Force;$random=$null
  $report.stage='AccountSetup'
  $account=New-LocalUser -Name $name -Password $accountPassword -PasswordNeverExpires -AccountNeverExpires -UserMayNotChangePassword -Description 'LAN2 isolated persistent HTTPS test'
  $owned=[ordered]@{computer=$env:COMPUTERNAME;install=$install;serviceName=$serviceName;username=$name;sid=$account.SID.Value;
   profile=$null;rightGranted=$false;serviceCreated=$false;denyUsername=$null;denySid=$null;certificateThumbprint=$null}
  Save-Ownership;[PhaseOneAccount]::ServiceRight($owned.sid,$true);$owned.rightGranted=$true;Save-Ownership
  $owned.profile=[PhaseOneAccount]::Create($owned.sid,$name);Save-Ownership
  Set-ProbeAcl $install $owned.sid 'ReadAndExecute'
  $manifest=Get-Content -LiteralPath (Join-Path $package 'LIFECYCLE_FILES.json') -Raw | ConvertFrom-Json
  foreach($entry in $manifest.files){
   $destination=Join-Path $install $entry.path;$parent=Split-Path -Parent $destination
   if(-not (Test-Path -LiteralPath $parent)){New-Item -ItemType Directory -Path $parent -Force | Out-Null}
   Copy-Item -LiteralPath (Join-Path $package $entry.path) -Destination $destination
  }
  Copy-Item -LiteralPath (Join-Path $package 'LIFECYCLE_FILES.json') -Destination $install
  Copy-Item -LiteralPath (Join-Path $package 'service-wrapper\WinSW.NET461.exe') -Destination (Join-Path $install 'KscPhase1Proof.exe')
  $private=Join-Path $install 'private';New-Item -ItemType Directory -Path $private | Out-Null;Set-ProbeAcl $private $owned.sid 'ReadAndExecute'
  New-Item -ItemType Directory -Path (Join-Path $private 'inputs'),(Join-Path $private 'tls'),(Join-Path $private 'state') | Out-Null
  Set-ProbeAcl (Join-Path $private 'state') $owned.sid 'Modify'
  New-Item -ItemType Directory -Path (Join-Path $private 'state\logs'),(Join-Path $private 'state\temp') | Out-Null
  $copies=@((Join-Path $private 'inputs\MY6.accdb'),(Join-Path $private 'inputs\LMY6.accdb'))
  for($i=0;$i -lt 2;$i++){[IO.File]::Copy($sources[$i],$copies[$i],$false);(Get-Item -LiteralPath $copies[$i]).IsReadOnly=$true}
  & (Join-Path $install 'proof-certificate.ps1') -OutputDirectory (Join-Path $private 'tls')
  if($LASTEXITCODE -ne 0){throw 'Certificate generation failed'}
  $cert=[Security.Cryptography.X509Certificates.X509Certificate2]::new((Join-Path $private 'tls\cert.cer'))
  $owned.certificateThumbprint=$cert.Thumbprint;$cert.Dispose();Save-Ownership
  $report.certificateThumbprint=$owned.certificateThumbprint
  $controlToken=[Convert]::ToBase64String([Guid]::NewGuid().ToByteArray()+[Guid]::NewGuid().ToByteArray()).TrimEnd('=').Replace('+','-').Replace('/','_')
  $config=@{expectedSid=$owned.sid;misPassword=(Convert-PrivateText $mis);lmisPassword=(Convert-PrivateText $lmis);inputHashes=$hashes;controlToken=$controlToken}
  Add-Type -AssemblyName System.Security
  $bytes=[Text.Encoding]::UTF8.GetBytes(($config | ConvertTo-Json -Compress))
  try {$cipher=[Security.Cryptography.ProtectedData]::Protect($bytes,$null,[Security.Cryptography.DataProtectionScope]::LocalMachine);[IO.File]::WriteAllBytes((Join-Path $private 'service.dpapi'),$cipher)}
  finally {[Array]::Clear($bytes,0,$bytes.Length);$config=$null;$mis=$null;$lmis=$null;$controlToken=$null}
  $guestPassword=[Guid]::NewGuid().ToString('N')+'aA9!'
  [void](Run-Frozen @('--initialize-service-state') @{username=$username;password=(Convert-PrivateText $password);guestPassword=$guestPassword})
  $report.stage='UnintendedUserAclTest'
  Add-Type -Path (Join-Path $package 'native-access.cs')
  $denyPassword=ConvertTo-SecureString ([Guid]::NewGuid().ToString('N')+'aA9!') -AsPlainText -Force
  $denyName='KscP1D_'+[Guid]::NewGuid().ToString('N').Substring(0,8)
  $deny=New-LocalUser -Name $denyName -Password $denyPassword -Description 'LAN2 temporary ACL denial check'
  $owned.denyUsername=$denyName;$owned.denySid=$deny.SID.Value;Save-Ownership
  Add-LocalGroupMember -SID 'S-1-5-32-545' -Member $deny
  $report.unintendedUserDenied=[PhaseOneAccess]::Denied($denyName,$env:COMPUTERNAME,(Convert-PrivateText $denyPassword),
   @((Join-Path $private 'service.dpapi'),$copies[0],$copies[1],(Join-Path $private 'tls\key.pem'),(Join-Path $private 'state\accounts.db')))
  if(-not $report.unintendedUserDenied){throw 'Unintended user could access a protected file'}
  Remove-DenyAccount;$denyPassword=$null
  Write-LifecycleXml
  $report.accountSid=$owned.sid
  $report.runtimeSha256=(Get-FileHash -LiteralPath (Join-Path $install 'runtime\KscPhase1Proof.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
  $report.wrapperSha256=(Get-FileHash -LiteralPath (Join-Path $install 'KscPhase1Proof.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
  $report.configurationSha256=(Get-FileHash -LiteralPath (Join-Path $install 'KscPhase1Proof.xml') -Algorithm SHA256).Hash.ToLowerInvariant()
  $credential=[Management.Automation.PSCredential]::new(($env:COMPUTERNAME+'\'+$name),$accountPassword)
  $report.stage='ServiceSetup'
  New-Service -Name $serviceName -BinaryPathName ('"'+(Join-Path $install 'KscPhase1Proof.exe')+'"') -Credential $credential -StartupType Automatic -DisplayName 'LAN2 Phase1 HTTPS service test' | Out-Null
  $owned.serviceCreated=$true;Save-Ownership;$credential=$null;$accountPassword=$null
  Assert-Owned
  & "$env:SystemRoot\System32\sc.exe" failure $serviceName reset= 86400 actions= restart/10000/restart/20000/restart/60000 | Out-Null
  if($LASTEXITCODE -ne 0){throw 'Recovery configuration failed'}
  & "$env:SystemRoot\System32\sc.exe" failureflag $serviceName 1 | Out-Null
  if($LASTEXITCODE -ne 0){throw 'Recovery error flag failed'}
  Start-Service -Name $serviceName
  $report.stage='HttpsAndLifecycleChecks'
  $report.checks=Run-Frozen @('--check-service-config',(Join-Path $private 'service.dpapi')) @{username=$username;password=(Convert-PrivateText $password);guestPassword=$guestPassword;exerciseLifecycle=$true}
  $password=$null;$guestPassword=$null
  $report.baselineBootUtc=(Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime().ToString('o')
  $report.inputHashes=$hashes
  $report.originalInputsUnchanged=(@(0,1 | ForEach-Object {(Get-FileHash -LiteralPath $sources[$_] -Algorithm SHA256).Hash.ToLowerInvariant() -eq $hashes[$_]}) -notcontains $false)
  $report.privateCopiesUnchanged=(@(0,1 | ForEach-Object {(Get-FileHash -LiteralPath $copies[$_] -Algorithm SHA256).Hash.ToLowerInvariant() -eq $hashes[$_]}) -notcontains $false)
  $report.passed=$report.checks.passed -and $report.originalInputsUnchanged -and $report.privateCopiesUnchanged -and $report.unintendedUserDenied
  if(-not $report.passed){throw 'Native installation checks incomplete'}
  $report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $install 'INSTALL_RESULT.json') -Encoding UTF8
  Copy-Item -LiteralPath (Join-Path $private 'tls\cert.cer') -Destination (Join-Path $package 'proof-public.cer')
  @{computer=$env:COMPUTERNAME;certificateThumbprint=$owned.certificateThumbprint;accountSid=$owned.sid} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $package 'PUBLIC_IDENTITY.json') -Encoding UTF8
 } else {
  $owned=Get-Content -LiteralPath $ownershipPath -Raw | ConvertFrom-Json;Assert-Owned
  if($Mode -eq 'Restart'){
   Stop-Owned;Start-Service -Name $serviceName;$report.passed=$true
  } elseif($Mode -eq 'Remove'){
   $report.cleanup=Remove-NativeTest;$report.passed=$report.cleanup.passed
  } else {
   # CHECK never starts the service: running state must be from Windows startup.
   if((Get-Service -Name $serviceName).Status -ne 'Running'){throw 'Service did not start automatically'}
   $baseline=Get-Content -LiteralPath (Join-Path $install 'INSTALL_RESULT.json') -Raw | ConvertFrom-Json
   $report.currentBootUtc=(Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime().ToString('o')
   $report.bootChanged=$report.currentBootUtc -ne $baseline.baselineBootUtc
   if(-not $report.bootChanged){throw 'Restart Windows before this check'}
   $username=Read-Host 'Dashboard test username you created during installation'
   $password=Read-Host 'Dashboard test password (hidden)' -AsSecureString
   $report.checks=Run-Frozen @('--check-service-config',(Join-Path $install 'private\service.dpapi')) @{username=$username;password=(Convert-PrivateText $password);exerciseLifecycle=$false}
   $report.newServiceInstance=$report.checks.serviceStart.instance -ne $baseline.checks.recoveredServiceStart.instance
   $previous=Get-Content -LiteralPath (Join-Path $install ('private\state\instances\'+$baseline.checks.recoveredServiceStart.instance+'.json')) -Raw | ConvertFrom-Json
   $report.previousWindowsShutdownWasGraceful=$previous.cleanShutdown
   try {
    $boot=[DateTime]::Parse($report.currentBootUtc).ToLocalTime()
    $events=Get-WinEvent -FilterHashtable @{LogName='Security';Id=4624;StartTime=$boot} -MaxEvents 1000 -ErrorAction Stop
    $interactive=@(foreach($event in $events){
     [xml]$xml=$event.ToXml();$fields=@{}
     foreach($field in $xml.Event.EventData.Data){$fields[$field.Name]=$field.'#text'}
     if($fields['LogonType'] -in @('2','10','11') -and $fields['TargetUserSid'] -like 'S-1-5-21-*'){$event.TimeCreated.ToUniversalTime()}
    }) | Sort-Object
    if(-not $interactive.Count){throw 'No interactive logon evidence available'}
    $report.firstInteractiveLoginUtc=$interactive[0].ToString('o')
    $report.serviceStartedBeforeInteractiveLogin=[DateTimeOffset]::Parse($report.checks.serviceStart.startedAt).UtcDateTime -lt $interactive[0]
    $report.encryptedSourcesReadBeforeInteractiveLogin=$report.checks.serviceStart.startupSourceReadPassed -and
     ([DateTimeOffset]::Parse($report.checks.serviceStart.startupSourceReadAt).UtcDateTime -lt $interactive[0])
   } catch {$report.loginEvidenceErrors=Safe-Error $_;$report.serviceStartedBeforeInteractiveLogin=$false}
   $report.passed=$report.checks.passed -and $report.bootChanged -and $report.newServiceInstance -and $report.previousWindowsShutdownWasGraceful -and $report.serviceStartedBeforeInteractiveLogin -and $report.encryptedSourcesReadBeforeInteractiveLogin
  }
 }
} catch {
 $report.passed=$false;$report.errors=Safe-Error $_
 if($Mode -eq 'Install' -and $owned){try {$report.failedInstallCleanup=Remove-NativeTest}catch {$report.cleanupErrors=Safe-Error $_}}
 Write-Host ('Test stopped at '+$report.stage+'. Share the generated report.')
} finally {
 $reports=Join-Path $package 'reports';New-Item -ItemType Directory -Path $reports -Force | Out-Null
 $filename=switch($Mode){'Install'{'SERVICE_HTTPS_RESULT.json'}'Check'{'SERVICE_REBOOT_RESULT.json'}'Restart'{'SERVICE_CONTROL_RESULT.json'}'Remove'{'SERVICE_REMOVAL_RESULT.json'}}
 $report | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath (Join-Path $reports $filename) -Encoding UTF8
 Write-Host ('Saved reports\'+$filename)
}
if(-not $report.passed){exit 1}
