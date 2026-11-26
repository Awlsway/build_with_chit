$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
foreach($file in @('service-account-test.ps1','service-lifecycle.ps1')){
 $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile((Join-Path $project ('deployment\'+$file)),[ref]$tokens,[ref]$errors)
 if($errors.Count){throw 'PowerShell syntax failure'}
 foreach($definition in $ast.FindAll({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst]},$false)){
  . ([ScriptBlock]::Create($definition.Extent.Text))
 }
}
$install=Join-Path $project ('.private\lifecycle-xml-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $install | Out-Null
$serviceName='KscPhase1Proof';$owned=@{profile='C:\Users\KscP1P_1234abcd'}
Write-LifecycleXml
[xml]$xml=Get-Content -LiteralPath (Join-Path $install 'KscPhase1Proof.xml') -Raw
if($xml.service.startmode -ne 'Automatic' -or $xml.service.stoptimeout -ne '90 sec' -or
 $xml.service.startarguments -notlike '--service-config *' -or $xml.service.stoparguments -notlike '--stop-service-config *' -or
 $xml.service.serviceaccount -or $xml.service.password -or $xml.service.arguments){throw 'Unsafe/incomplete lifecycle XML'}
$unicode=[char]0x1000+[string][char]0x2603+[char]0xD83D+[char]0xDE80
$encoded=Convert-AsciiJson @{password=$unicode}
if($encoded -match '[^\x00-\x7F]' -or ($encoded | ConvertFrom-Json).password -cne $unicode){throw 'Unicode credential transport failed'}
function Get-CimInstance {return $script:processes}
$exe=Join-Path $install 'runtime\KscPhase1Proof.exe'
$script:processes=@([pscustomobject]@{ExecutablePath=$exe;CommandLine='exe --check-service-config test'})
if((Worker-Count) -ne 0){throw 'Checker counted as worker'}
$script:processes += [pscustomobject]@{ExecutablePath=$exe;CommandLine='exe --ado-worker'}
$script:processes += [pscustomobject]@{ExecutablePath=$exe;CommandLine='exe --service-config test'}
if((Worker-Count) -ne 2){throw 'Owned server/worker tracking failed'}
Add-Type -Path (Join-Path $project 'deployment\native-access.cs')
Write-Host 'PASS: lifecycle XML, Unicode stdin, checker exclusion/worker tracking, native ACL helper compilation. No native service/account/profile/trust changes.'
