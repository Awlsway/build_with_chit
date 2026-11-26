# Pure helper tests. No service, account, profile, trust or logon-right mutations.
$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
$source=Join-Path $project 'deployment\service-account-test.ps1'
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'PowerShell parse failure'}
foreach($definition in $ast.FindAll({param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
 . ([ScriptBlock]::Create($definition.Extent.Text))
}
$install=Join-Path $project ('.private\xml-test-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $install | Out-Null
$serviceName='KscPhase1Proof'
Write-ProbeXml 'D:\owned & isolated\runtime\KscPhase1Proof.exe' 'D:\owned & isolated\private\credentials.dpapi' 'C:\Users\KscP1P_1234abcd'
[xml]$xml=Get-Content -LiteralPath (Join-Path $install 'KscPhase1Proof.xml') -Raw
if($xml.service.id -ne $serviceName -or $xml.service.startmode -ne 'Manual' -or
 $xml.service.executable -ne 'D:\owned & isolated\runtime\KscPhase1Proof.exe' -or
 $xml.service.arguments -ne '--service-probe-config "D:\owned & isolated\private\credentials.dpapi"' -or
 $xml.service.serviceaccount -or $xml.service.password -or $xml.service.onfailure){throw 'Unexpected probe XML'}
$script:stops=0
function Stop-Service {$script:stops++;throw 'A helper test must never stop a service'}
function Get-LocalUser {return [pscustomobject]@{SID=[pscustomobject]@{Value='S-1-5-21-1'}}}
function Get-Service {return [pscustomobject]@{Status='Running'}}
function Get-ItemProperty {return [pscustomobject]@{ImagePath='"D:\some-other-service.exe"';ObjectName='LocalSystem'}}
$owned=[ordered]@{computer=$env:COMPUTERNAME;install=$install;serviceName=$serviceName;username='KscP1P_1234abcd';sid='S-1-5-21-2';profile=$null}
$result=Remove-OwnedResources
if($result.passed -or $script:stops){throw 'SID mismatch did not stop cleanup'}
$owned.sid='S-1-5-21-1'
$result=Remove-OwnedResources
if($result.passed -or $script:stops){throw 'Other service binding did not stop cleanup'}
$owned.computer='OTHER-COMPUTER'
$result=Remove-OwnedResources
if($result.passed -or $script:stops){throw 'Other computer did not stop cleanup'}
Add-Type -Path (Join-Path $project 'deployment\native-account.cs')
Write-Host 'PASS: XML escaping/manual mode/no password; SID, binding and computer cleanup guards; native helper compilation only.'
