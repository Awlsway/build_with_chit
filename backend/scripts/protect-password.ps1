# protect-password.ps1
# Encrypts a password using Windows DPAPI (Data Protection API)
#
# Usage: echo "password" | powershell -File protect-password.ps1
# Output: Base64-encoded DPAPI-protected blob

$ErrorActionPreference = "Stop"

# Load System.Security assembly (required for ProtectedData)
Add-Type -AssemblyName System.Security

try {
    # Read password from stdin (more secure than command-line args)
    $password = [Console]::In.ReadLine()

    if ([string]::IsNullOrEmpty($password)) {
        Write-Error "No password provided on stdin"
        exit 1
    }

    # Convert password to bytes
    $passwordBytes = [System.Text.Encoding]::UTF8.GetBytes($password)

    # Protect with DPAPI (CurrentUser scope - machine and user bound)
    $protectedBytes = [System.Security.Cryptography.ProtectedData]::Protect(
        $passwordBytes,
        $null,  # No additional entropy
        [System.Security.Cryptography.DataProtectionScope]::CurrentUser
    )

    # Zero out password bytes in memory
    for ($i = 0; $i -lt $passwordBytes.Length; $i++) {
        $passwordBytes[$i] = 0
    }

    # Encode as base64 for safe transport
    $base64 = [Convert]::ToBase64String($protectedBytes)

    # Output only the base64 string (no extra text)
    Write-Output $base64

    exit 0
}
catch {
    Write-Error "DPAPI protect failed: $_"
    exit 1
}
