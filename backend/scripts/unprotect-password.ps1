# unprotect-password.ps1
# Decrypts a DPAPI-protected password blob
#
# Usage: echo "base64blob" | powershell -File unprotect-password.ps1
# Output: Original plaintext password

$ErrorActionPreference = "Stop"

# Load System.Security assembly (required for ProtectedData)
Add-Type -AssemblyName System.Security

try {
    # Read base64-encoded protected blob from stdin
    $base64 = [Console]::In.ReadLine()

    if ([string]::IsNullOrEmpty($base64)) {
        Write-Error "No protected blob provided on stdin"
        exit 1
    }

    # Decode from base64
    $protectedBytes = [Convert]::FromBase64String($base64)

    # Unprotect with DPAPI (CurrentUser scope)
    $passwordBytes = [System.Security.Cryptography.ProtectedData]::Unprotect(
        $protectedBytes,
        $null,  # No additional entropy
        [System.Security.Cryptography.DataProtectionScope]::CurrentUser
    )

    # Convert back to string
    $password = [System.Text.Encoding]::UTF8.GetString($passwordBytes)

    # Zero out password bytes in memory
    for ($i = 0; $i -lt $passwordBytes.Length; $i++) {
        $passwordBytes[$i] = 0
    }

    # Output only the password (no extra text)
    Write-Output $password

    exit 0
}
catch {
    Write-Error "DPAPI unprotect failed: $_"
    exit 1
}
