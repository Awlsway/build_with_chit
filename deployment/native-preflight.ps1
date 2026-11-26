# Read-only machine/package checks. Only the result file/directory is written.
$ErrorActionPreference='Stop'
$folder=$PSScriptRoot
$checks=@()
function Add-Check([string]$Name,[bool]$Passed,[string]$Detail){
 $script:checks += [pscustomobject]@{name=$Name;passed=$Passed;detail=$Detail}
}
Add-Check 'Windows x64' ([Environment]::Is64BitOperatingSystem) 'Candidate requires Windows x64.'
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
$administrator=$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$manifest=Get-Content -LiteralPath (Join-Path $folder 'PROOF_PACKAGE_MANIFEST.json') -Raw | ConvertFrom-Json
$runtime=Join-Path $folder 'runtime'
$mismatches=@()
foreach($entry in $manifest.files){
 $target=Join-Path $runtime $entry.path
 if(-not (Test-Path -LiteralPath $target)){$mismatches += $entry.path;continue}
 if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256){$mismatches += $entry.path}
}
Add-Check 'Exact runtime files' ($mismatches.Count -eq 0) ("Manifest mismatches: "+$mismatches.Count)
$metadata=$null
if($mismatches.Count -eq 0){
 try {
  $text=& (Join-Path $runtime 'KscPhase1Proof.exe') --check-runtime
  $runtimeExit=$LASTEXITCODE
  $metadata=$text | ConvertFrom-Json
  Add-Check 'Frozen runtime launch' ($runtimeExit -eq 0 -and $metadata.frozen) 'Metadata check only; no accounts or Access inputs opened.'
 } catch {Add-Check 'Frozen runtime launch' $false 'Runtime metadata check failed.'}
} else {Add-Check 'Frozen runtime launch' $false 'Refused because package hashes did not match.'}
$providerKey='Registry::HKEY_LOCAL_MACHINE\SOFTWARE\Classes\Microsoft.ACE.OLEDB.16.0\CLSID'
$providerPresent=Test-Path -LiteralPath $providerKey
$providerVersion=$null
if($providerPresent){
 try {
  $class=(Get-Item -LiteralPath $providerKey).GetValue('')
  $dll=(Get-Item -LiteralPath ('Registry::HKEY_LOCAL_MACHINE\SOFTWARE\Classes\CLSID\'+$class+'\InprocServer32')).GetValue('')
  $providerVersion=(Get-Item -LiteralPath $dll).VersionInfo.FileVersion
 } catch {$providerVersion='Registered; file version unavailable'}
}
Add-Check 'ACE OLE DB 16.0 x64 registered' $providerPresent 'Presence is not an encrypted-file or service-account read pass; no driver is installed by this script.'
$wrapper=Join-Path $folder 'service-wrapper\WinSW.NET461.exe'
$expected='b5066b7bbdfba1293e5d15cda3caaea88fbeab35bd5b38c41c913d492aadfc4f'
$wrapperOk=(Test-Path -LiteralPath $wrapper) -and ((Get-FileHash -LiteralPath $wrapper -Algorithm SHA256).Hash.ToLowerInvariant() -eq $expected)
Add-Check 'Pinned WinSW supply' $wrapperOk 'Hash check only; wrapper is not installed or started.'
$existing=Get-Service -Name 'KscPhase1Proof' -ErrorAction SilentlyContinue
Add-Check 'Proof service identity unused' ($null -eq $existing) 'No existing service is stopped, removed or changed.'
try {
 $ports=@([System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners() | ForEach-Object {$_.Port})
 Add-Check 'Browser proof port 8454 free' (-not ($ports -contains 8454)) 'No listener/firewall settings are changed.'
 $devicePortOccupied=$ports -contains 3443
} catch {$devicePortOccupied=$null;Add-Check 'Browser proof port 8454 free' $false 'Could not read active listeners.'}
$results=[ordered]@{scope='Native preflight only; no installation/TLS/service/driver changes';computer=$env:COMPUTERNAME;administrator=$administrator;
 checks=$checks;providerVersion=$providerVersion;runtime=$metadata;devicePort3443Occupied=$devicePortOccupied;
 packageMismatchPaths=$mismatches;allListedChecksPassed=(@($checks | Where-Object {-not $_.passed}).Count -eq 0);
 nativeServiceAccepted=$false;readyForServiceInstallation=$false;deploymentSupportReviewRequired=$true;
 next='Return this report for review. A clean profile, private input/credential setup, native service identity/ACLs and trusted HTTPS remain unverified.'}
$reports=Join-Path $folder 'reports'
New-Item -ItemType Directory -Path $reports -Force | Out-Null
$results | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $reports 'NATIVE_PREFLIGHT_RESULT.json') -Encoding UTF8
$checks | Format-Table -AutoSize
Write-Host 'Saved reports\NATIVE_PREFLIGHT_RESULT.json. Preflight does not mean Phase 1 is complete.'
