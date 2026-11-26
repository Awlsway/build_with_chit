# Ephemeral local test identity only. No certificate-store/trust/firewall changes.
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$folder=Join-Path $projectRoot '.private\local-proof-tls'
if(Test-Path -LiteralPath $folder){throw 'Local proof certificate folder already exists; refusing to replace keys.'}
New-Item -ItemType Directory -Path $folder | Out-Null
$rsa=[System.Security.Cryptography.RSACng]::new(2048)
try {
 $request=[System.Security.Cryptography.X509Certificates.CertificateRequest]::new('CN=localhost',$rsa,[System.Security.Cryptography.HashAlgorithmName]::SHA256,[System.Security.Cryptography.RSASignaturePadding]::Pkcs1)
 $san=[System.Security.Cryptography.X509Certificates.SubjectAlternativeNameBuilder]::new()
 $san.AddDnsName('localhost')
 $san.AddIpAddress([System.Net.IPAddress]::Parse('127.0.0.1'))
 $request.CertificateExtensions.Add($san.Build())
 $request.CertificateExtensions.Add([System.Security.Cryptography.X509Certificates.X509BasicConstraintsExtension]::new($false,$false,0,$true))
 $usage=[System.Security.Cryptography.OidCollection]::new()
 [void]$usage.Add([System.Security.Cryptography.Oid]::new('1.3.6.1.5.5.7.3.1'))
 $request.CertificateExtensions.Add([System.Security.Cryptography.X509Certificates.X509EnhancedKeyUsageExtension]::new($usage,$false))
 $certificate=$request.CreateSelfSigned([DateTimeOffset]::Now.AddMinutes(-5),[DateTimeOffset]::Now.AddDays(7))
 try {
  [System.IO.File]::WriteAllText((Join-Path $folder 'cert.pem'),$certificate.ExportCertificatePem())
  [System.IO.File]::WriteAllText((Join-Path $folder 'key.pem'),$rsa.ExportPkcs8PrivateKeyPem())
 } finally {$certificate.Dispose()}
} finally {$rsa.Dispose()}
Write-Host 'Created private local test certificate; no system trust was changed.'
