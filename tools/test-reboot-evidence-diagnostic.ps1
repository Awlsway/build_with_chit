$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
$source=Get-Content -LiteralPath (Join-Path $project 'deployment\reboot-evidence-diagnostic.ps1') -Raw
$tokens=$null;$errors=$null
$null=[Management.Automation.Language.Parser]::ParseInput($source,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'Diagnostic syntax invalid'}
$boot=[DateTime]::Parse('2026-11-26T04:25:13Z').ToUniversalTime();$end=$boot.AddMinutes(20)
$currentSid='S-1-5-21-1-2-3-1000';$proofSid='S-1-5-21-1-2-3-1004';$report=@{}
function New-Event([int]$Id,[int]$Type,[int]$Seconds,[string]$Sid){
 $event=[pscustomobject]@{Id=$Id;TimeCreated=$boot.AddSeconds($Seconds);Xml="<Event><EventData><Data Name='TargetUserSid'>$Sid</Data><Data Name='LogonType'>$Type</Data><Data Name='TargetLogonId'>0x123</Data><Data Name='TargetUserName'>PRIVATE_NAME</Data></EventData></Event>"}
 $event | Add-Member -MemberType ScriptMethod -Name ToXml -Value {return $this.Xml}
 return $event
}
function Get-WinEvent {
 param($FilterHashtable,$MaxEvents,$ErrorAction)
 if($MaxEvents -ne 2001 -or $FilterHashtable.Id.Count -ne 3){throw 'Unbounded or wrong event query'}
 New-Event 4624 2 7 $currentSid
 New-Event 4624 7 130 $currentSid
 New-Event 4801 0 130 $currentSid
 New-Event 4624 3 8 $currentSid
 New-Event 4624 2 6 'S-1-5-18'
}
$start=$source.IndexOf('$aliases=@{};');$stop=$source.IndexOf(' $report.policyValues=')
if($start -lt 0 -or $stop -lt $start){throw 'Fixture boundary missing'}
. ([ScriptBlock]::Create($source.Substring($start,$stop-$start)))
if($report.events.Count -ne 3 -or $report.securityLimitReached){throw 'Event filtering failed'}
$unlock=@($report.events | Where-Object {$_.eventId -eq 4624 -and $_.logonType -eq '7'})
if($unlock.Count -ne 1 -or $unlock[0].secondsAfterBoot -ne 130){throw 'Unlock evidence lost'}
if($report.events[0].accountAlias -ne $report.events[2].accountAlias -or $report.events[0].sessionAlias -ne $report.events[2].sessionAlias){throw 'Correlation failed'}
$json=$report | ConvertTo-Json -Depth 8
if($json.Contains($currentSid) -or $json.Contains('PRIVATE_NAME')){throw 'Identity leaked'}
Write-Host 'PASS: syntax, bounded event selection, logon/unlock distinction, anonymous correlation, no identity export. Fixture only; no native event access or system changes.'
