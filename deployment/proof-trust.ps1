# Trust/remove only this run's exact short-lived self-signed localhost certificate.
param([Parameter(Mandatory=$true)][ValidateSet('Add','Remove')][string]$Action,
      [Parameter(Mandatory=$true)][ValidatePattern('^[0-9A-Fa-f]{40}$')][string]$Thumbprint,
      [string]$CertificatePath)
$ErrorActionPreference='Stop'
try {
 $target='Cert:\CurrentUser\Root\'+$Thumbprint.ToUpperInvariant()
 if($Action -eq 'Add') {
  $cert=New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($CertificatePath)
  try {
   if($cert.Thumbprint -ne $Thumbprint){throw 'Identity mismatch'}
   if($cert.Subject -ne 'CN=LAN2 Phase1 localhost proof' -or $cert.Issuer -ne $cert.Subject -or $cert.HasPrivateKey){throw 'Unexpected certificate'}
   if($cert.NotAfter -gt (Get-Date).AddDays(8) -or $cert.NotAfter -lt (Get-Date)){throw 'Unexpected expiry'}
   if(Test-Path -LiteralPath $target){exit 2}
   Import-Certificate -FilePath $CertificatePath -CertStoreLocation Cert:\CurrentUser\Root | Out-Null
   if(-not (Test-Path -LiteralPath $target)){throw 'Trust was not imported'}
  } finally {$cert.Dispose()}
 } else {
  if(Test-Path -LiteralPath $target){Remove-Item -LiteralPath $target -Force}
  if(Test-Path -LiteralPath $target){throw 'Trust cleanup failed'}
 }
 Write-Host 'Exact proof certificate operation completed.'
} catch {
 Write-Host 'Proof certificate operation failed; no broad certificate removal was attempted.'
 exit 1
}
