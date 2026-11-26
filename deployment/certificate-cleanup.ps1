# Run as the same Windows user as the previous HTTPS test, without elevation.
$ErrorActionPreference='Stop'
$thumbprint='49C3141A963D63535548A4D98F7461D80D832C5A'
$report=[ordered]@{scope='Exact leftover HTTPS proof trust cleanup';computer=$env:COMPUTERNAME;
 operatorSid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value;certificateThumbprint=$thumbprint;passed=$false}
try {
 $path='Cert:\CurrentUser\Root\'+$thumbprint
 $report.presentBefore=Test-Path -LiteralPath $path
 if($report.presentBefore){
  $certificate=Get-Item -LiteralPath $path
  if($certificate.Subject -ne 'CN=LAN2 Phase1 localhost proof' -or $certificate.Thumbprint -ne $thumbprint){throw 'Unexpected certificate'}
  Write-Host 'Windows may ask to DELETE the old LAN2 Phase1 localhost proof certificate.'
  Write-Host 'Choose YES for thumbprint 49C3141A963D63535548A4D98F7461D80D832C5A.'
  Remove-Item -LiteralPath $path -Force
 }
 $report.absentAfter=-not (Test-Path -LiteralPath $path)
 $report.passed=$report.absentAfter
} catch {$report.failureType=$_.Exception.GetType().Name}
$reports=Join-Path $PSScriptRoot 'reports'
New-Item -ItemType Directory -Path $reports -Force | Out-Null
$report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $reports 'CERTIFICATE_CLEANUP_RESULT.json') -Encoding UTF8
if(-not $report.passed){Write-Host 'Cleanup not confirmed. Share reports\CERTIFICATE_CLEANUP_RESULT.json.';exit 1}
Write-Host 'The exact old proof certificate is absent. Cleanup confirmed.'
