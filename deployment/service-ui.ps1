param([ValidateSet('Install','Check','Remove')][string]$Mode='Install')
$ErrorActionPreference='Stop'
$package=$PSScriptRoot
$report=[ordered]@{scope='Owner browser/trust observation for persistent proof';computer=$env:COMPUTERNAME;mode=$Mode;
 phase1Complete=$false;passed=$false}
if($env:COMPUTERNAME -ne 'DESKTOP-D0MOCER'){Write-Host 'Use this package on DESKTOP-D0MOCER only.';exit 1}
try {
 $public=Join-Path $package 'PUBLIC_IDENTITY.json'
 if($Mode -eq 'Remove'){
  if(Test-Path -LiteralPath $public){
   $identity=Get-Content -LiteralPath $public -Raw | ConvertFrom-Json
   if($identity.computer -ne $env:COMPUTERNAME){throw 'Different target'}
   Write-Host 'Choose YES if Windows asks to DELETE this proof certificate. Its exact thumbprint is:'
   Write-Host $identity.certificateThumbprint
   & (Join-Path $package 'proof-trust.ps1') -Action Remove -Thumbprint $identity.certificateThumbprint
   if($LASTEXITCODE -ne 0){throw 'Certificate cleanup declined or failed'}
   $report.trustRemoved=$true
  }
 }
 & (Join-Path $package 'service-lifecycle.ps1') -Mode $Mode
 if($LASTEXITCODE -ne 0){throw 'Native stage failed; share its report'}
 if($Mode -ne 'Remove'){
  $identity=Get-Content -LiteralPath $public -Raw | ConvertFrom-Json
  if($identity.computer -ne $env:COMPUTERNAME){throw 'Different target'}
  $path='Cert:\CurrentUser\Root\'+$identity.certificateThumbprint
  if(-not (Test-Path -LiteralPath $path)){
   Write-Host 'Choose YES to temporarily trust this test localhost certificate for YOUR Windows user.'
   & (Join-Path $package 'proof-trust.ps1') -Action Add -Thumbprint $identity.certificateThumbprint -CertificatePath (Join-Path $package 'proof-public.cer')
   if($LASTEXITCODE -ne 0){throw 'Certificate trust declined or failed'}
  }
  $report.trustPresent=Test-Path -LiteralPath $path
  Write-Host 'Opening the proof dashboard. Log in with the NEW test username/password created during installation.'
  Start-Process 'https://127.0.0.1:8454'
  $report.browserLoginAndCardWorked=(Read-Host 'Did login, the Reach card and period selection work? (yes/no)') -eq 'yes'
  $report.noCertificateWarning=(Read-Host 'Did HTTPS open WITHOUT a certificate warning or bypass? (yes/no)') -eq 'yes'
  $report.existingDashboardWorks=(Read-Host 'Does your existing dashboard still work? (yes/no)') -eq 'yes'
  $report.passed=$report.trustPresent -and $report.browserLoginAndCardWorked -and $report.noCertificateWarning -and $report.existingDashboardWorks
  Write-Host 'The test service and its certificate trust stay installed for the reboot test.'
  Write-Host 'When removal is requested, use Remove-Service-Https-Test.bat. Do not uninstall the old dashboard.'
 } else {$report.passed=$true}
} catch {$report.failureType=$_.Exception.GetType().Name;Write-Host 'Stage incomplete. Share the generated reports; do not repeat installation.'}
finally {
 $reports=Join-Path $package 'reports';New-Item -ItemType Directory -Path $reports -Force | Out-Null
 $name=switch($Mode){'Install'{'SERVICE_BROWSER_RESULT.json'}'Check'{'SERVICE_BROWSER_REBOOT_RESULT.json'}'Remove'{'SERVICE_TRUST_CLEANUP_RESULT.json'}}
 $report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $reports $name) -Encoding UTF8
 Write-Host ('Saved reports\'+$name)
}
if(-not $report.passed){exit 1}
