# Test the exact native-call buffer contract without invoking CreateProfile.
$ErrorActionPreference='Stop'
$project=Split-Path -Parent $PSScriptRoot
$source=Get-Content -LiteralPath (Join-Path $project 'deployment\native-account.cs') -Raw
$declaration='[DllImport("userenv.dll",CharSet=CharSet.Unicode)] static extern int CreateProfile(string sid,string username,[Out] StringBuilder path,uint length);'
if(-not $source.Contains($declaration)){throw 'Native profile boundary changed; update this contract fixture explicitly'}
$fake=@'
 static int CreateProfile(string sid,string username,StringBuilder path,uint length) {
  if(path.Capacity!=(int)length || length>260 || length==0)return unchecked((int)0x800706F7);
  if(sid!="synthetic-sid" || username!="synthetic-user")return unchecked((int)0x80070057);
  path.Append(@"C:\Users\synthetic-user");return 0;
 }
'@
$fixed=$source.Replace('public static class PhaseOneAccount','public static class ProfileBoundaryFixed').Replace($declaration,$fake)
Add-Type -TypeDefinition $fixed
$path=[ProfileBoundaryFixed]::Create('synthetic-sid','synthetic-user')
if($path -ne 'C:\Users\synthetic-user'){throw 'Native output buffer was not returned correctly'}
# Demonstrate the exact previous oversized call fails this boundary fixture.
$old=$fixed.Replace('public static class ProfileBoundaryFixed','public static class ProfileBoundaryOversized').Replace('const int ProfilePathCapacity=260;','const int ProfilePathCapacity=1024;')
Add-Type -TypeDefinition $old
$rejected=$false
try {[void][ProfileBoundaryOversized]::Create('synthetic-sid','synthetic-user')}
catch { $rejected=($_.Exception.InnerException.HResult -eq -2147023113) }
if(-not $rejected){throw 'Oversized-buffer regression control did not fail as expected'}
Write-Host 'PASS: 260-character native boundary and returned path; old 1024-character call reproduces 0x800706F7 in the fixture. No Windows profile/account changes.'
