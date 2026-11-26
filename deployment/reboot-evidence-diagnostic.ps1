$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ne 'DESKTOP-D0MOCER'){Write-Host 'Use on DESKTOP-D0MOCER only.';exit 1}
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){
 $child=Start-Process powershell.exe -Verb RunAs -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$PSCommandPath+'"')) -Wait -PassThru
 exit $child.ExitCode
}
$report=[ordered]@{scope='Read-only analysis of existing reboot evidence; no acceptance retest';computer=$env:COMPUTERNAME;systemChangesMade=$false;diagnosticCompleted=$false;phase1Complete=$false}
try {
 Add-Type -AssemblyName System.Windows.Forms
 $dialog=New-Object System.Windows.Forms.OpenFileDialog
 $dialog.Title='Select SERVICE_REBOOT_RESULT.json from the previous test'
 $dialog.Filter='Reboot result (SERVICE_REBOOT_RESULT.json)|SERVICE_REBOOT_RESULT.json'
 if($dialog.ShowDialog() -ne [Windows.Forms.DialogResult]::OK){throw 'Selection cancelled'}
 $source=Get-Content -LiteralPath $dialog.FileName -Raw | ConvertFrom-Json
 if($source.computer -ne $env:COMPUTERNAME -or $source.mode -ne 'Check'){throw 'Wrong report selected'}
 $boot=[DateTimeOffset]::Parse($source.currentBootUtc).UtcDateTime
 $end=$boot.AddMinutes(20)
 $report.bootUtc=$boot.ToString('o');$report.windowEndUtc=$end.ToString('o')
 $report.serviceStartedUtc=$source.checks.serviceStart.startedAt
 $report.sourceReadCompletedUtc=$source.checks.serviceStart.startupSourceReadAt
 $report.originalFirstLogonUtc=$source.firstInteractiveLoginUtc
 $report.browserStageExplanation='Original launcher exits before browser checks when the native timing gate fails; generic RuntimeException does not prove a browser failure.'
 $currentSid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
 $proofSid=[string]$source.checks.serviceStart.sid
 $aliases=@{};$sessions=@{}
 function Get-AnonymousLabel([hashtable]$Map,[string]$Value,[string]$Prefix){
  if(-not $Value){return 'unavailable'}
  if(-not $Map.ContainsKey($Value)){$Map[$Value]=$Prefix+($Map.Count+1)}
  return $Map[$Value]
 }
 $events=@(Get-WinEvent -FilterHashtable @{LogName='Security';Id=@(4624,4800,4801);StartTime=$boot.ToLocalTime();EndTime=$end.ToLocalTime()} -MaxEvents 2001 -ErrorAction Stop)
 $report.securityLimitReached=$events.Count -ge 2001
 $report.events=@(foreach($event in ($events | Sort-Object TimeCreated)){
  [xml]$xml=$event.ToXml();$fields=@{}
  foreach($field in $xml.Event.EventData.Data){$fields[$field.Name]=[string]$field.'#text'}
  $sid=$fields['TargetUserSid'];$type=$fields['LogonType']
  if($sid -notlike 'S-1-5-21-*'){continue}
  if($event.Id -eq 4624 -and $type -notin @('2','7','10','11','13')){continue}
  [ordered]@{utc=$event.TimeCreated.ToUniversalTime().ToString('o');secondsAfterBoot=[math]::Round(($event.TimeCreated.ToUniversalTime()-$boot).TotalSeconds,3);
   eventId=$event.Id;logonType=$type;accountAlias=(Get-AnonymousLabel $aliases $sid 'account');
   isDiagnosticOperator=($sid -eq $currentSid);isProofServiceAccount=($sid -eq $proofSid);
   sessionAlias=(Get-AnonymousLabel $sessions $fields['TargetLogonId'] 'session')}
 })
 $report.policyValues=[ordered]@{}
 foreach($spec in @(
  @{path='HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System';name='DisableAutomaticRestartSignOn'},
  @{path='HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System';name='ConfigAutomaticRestartSignOn'},
  @{path='HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon';name='AutoAdminLogon'})){
  $item=Get-ItemProperty -LiteralPath $spec.path -Name $spec.name -ErrorAction SilentlyContinue
  $report.policyValues[$spec.name]=if($null -eq $item){'not configured'}else{[string]$item.($spec.name)}
 }
 $report.notes=@('Logon events and unlock events are distinct. Early logon alone cannot identify the moment the owner entered credentials.',
 'ARSO is a possible explanation, not established by policy values alone.',
 'Only the first 20 minutes of the already-recorded boot are inspected. Missing or truncated audit evidence remains inconclusive.',
 'No passwords, usernames, raw event messages, database records, registry secrets or raw user SIDs are exported.')
 $report.diagnosticCompleted=$true
} catch {$report.failureType=$_.Exception.GetType().Name;Write-Host 'Diagnostic incomplete; share its report.'}
finally {
 $folder=Join-Path $PSScriptRoot 'reports';New-Item -ItemType Directory -Path $folder -Force | Out-Null
 $report | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $folder 'REBOOT_EVIDENCE_DIAGNOSTIC_RESULT.json') -Encoding UTF8
 Write-Host 'Saved reports\REBOOT_EVIDENCE_DIAGNOSTIC_RESULT.json. No reboot or installation needed.'
}
if(-not $report.diagnosticCompleted){exit 1}
