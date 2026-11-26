param([switch]$TrustedHttps)
$ErrorActionPreference='Stop'
try {
 if(-not [Environment]::Is64BitProcess){throw 'Run this launcher using Windows x64 PowerShell.'}
 Write-Host 'Phase 1 dashboard test. Your existing dashboard stays installed.'
 & (Join-Path $PSScriptRoot 'native-preflight.ps1')
 $result=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'reports\NATIVE_PREFLIGHT_RESULT.json') -Raw | ConvertFrom-Json
 if(-not $result.allListedChecksPassed){throw 'Preflight failed. Share reports\NATIVE_PREFLIGHT_RESULT.json.'}
 Add-Type -AssemblyName System.Windows.Forms
 foreach($kind in @('MIS','LMIS')) {
  $dialog=New-Object System.Windows.Forms.OpenFileDialog
  $dialog.Title="Select $kind database (a protected test copy will be made)"
  $dialog.Filter='Access database (*.accdb)|*.accdb'
  try {
   if($dialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK){throw 'File selection cancelled.'}
   [Environment]::SetEnvironmentVariable(('GUIDED_'+$kind+'_PATH'),$dialog.FileName,'Process')
  } finally {$dialog.Dispose()}
 }
 $arguments=@('--guided-test','--test-root',$PSScriptRoot)
 if($TrustedHttps){$arguments += '--trusted-https-test'}
 & (Join-Path $PSScriptRoot 'runtime\KscPhase1Proof.exe') @arguments
 if($LASTEXITCODE -ne 0){Write-Host 'Test incomplete or failed. Share the generated test report in reports.'}
} catch {Write-Host 'Launcher stopped. Check the preflight report; no service or driver was installed.'}
finally {
 Remove-Item Env:\GUIDED_MIS_PATH -ErrorAction SilentlyContinue
 Remove-Item Env:\GUIDED_LMIS_PATH -ErrorAction SilentlyContinue
}
