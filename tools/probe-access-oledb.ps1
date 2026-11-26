# Diagnostic only: compare the installed ACE OLE DB provider with ODBC.
# Reads the protected private copy. Does not decrypt, compact or change it.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$inputPath = Join-Path $projectRoot '.private\inputs\MY6.accdb'
$before = (Get-FileHash -LiteralPath $inputPath -Algorithm SHA256).Hash
$loader = Get-Content -LiteralPath 'D:\LAN\server\data-source-service.ts' -Raw
$password = [regex]::Match($loader, 'password: "([^"]+)"').Groups[1].Value
$results = @()
foreach ($provider in @('Microsoft.ACE.OLEDB.16.0','Microsoft.ACE.OLEDB.12.0')) {
    $connection = New-Object System.Data.OleDb.OleDbConnection
    try {
        $builder = New-Object System.Data.OleDb.OleDbConnectionStringBuilder
        $builder['Provider'] = $provider
        $builder['Data Source'] = $inputPath
        $builder['Mode'] = 'Read'
        $builder['Jet OLEDB:Database Password'] = $password
        $connection.ConnectionString = $builder.ConnectionString
        $connection.Open()
        $command = $connection.CreateCommand()
        $command.CommandText = 'SELECT COUNT(*) FROM [01Client]'
        $count = $command.ExecuteScalar()
        $results += [pscustomobject]@{provider=$provider;success=$true;rowCount=$count}
    } catch {
        $message = $_.Exception.ToString()
        $results += [pscustomobject]@{provider=$provider;success=$false;passwordRejected=($message -match 'valid password');providerUnavailable=($message -match 'not registered');exceptionType=$_.Exception.GetType().FullName}
    } finally {
        $connection.Dispose()
    }
}
$after = (Get-FileHash -LiteralPath $inputPath -Algorithm SHA256).Hash
if ($before -ne $after) { throw 'Protected copy hash changed' }
@{scope='OLE DB diagnostic only, not selected Python adapter';unchanged=$true;sha256=$after;results=$results} | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $projectRoot 'docs\OLEDB_DIAGNOSTIC.json') -Encoding UTF8
Write-Host 'Read-only OLE DB diagnostic completed; sanitized evidence saved.'
