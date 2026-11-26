# Native service-account attempt R1 - review and correction

25 November 2026. Source: owner-uploaded SERVICE_ACCOUNT_RESULT.json and
CERTIFICATE_CLEANUP_RESULT.json, read in full. These reports were not generated
by the developer test fixtures.

## Observed target results

- DESKTOP-D0MOCER; provider 16.0.5320.1000.
- Certificate cleanup passed: presentBefore=true, absentAfter=true for
  49C3141A963D63535548A4D98F7461D80D832C5A. The earlier standalone HTTPS functional
  pass now has separate successful cleanup evidence. Do not rewrite the original
  HTTPS_TEST_RESULT.json, whose declined-removal flags remain historical facts.
- Service-account attempt failed at InitializeProfile. Inner exception was
  COMException with HRESULT -2147023113 = 0x800706F7 (Win32 1783).
- The native service was not created and its database-read probe was not run:
  InitializeProfile precedes runtime copy, source-copy preparation and New-Service.
- Cleanup report passes: serviceRemoved=true, accountRemoved=true,
  profileRemoved=true. ServiceRemoved confirms absence, not that a service ran.
- nativeServiceAccepted=false; phase1Complete=false. Do not advance to reboot
  testing from this report.

Input file identities:
SERVICE_ACCOUNT_RESULT.json: libfile_08a27a60be7c81918bee4ded0e739bf2
CERTIFICATE_CLEANUP_RESULT.json: libfile_68e0e7798d988191a83952b34910669b

## Correction and evidence limits

The C# helper supplied a StringBuilder capacity/cchProfilePath of 1,024 to
CreateProfile. Corrected to MAX_PATH (260), passing the actual capacity and
explicitly declaring the output buffer. The oversized buffer is a likely cause
consistent with the observed RPC bad-stub-data HRESULT; native confirmation is
still required. No driver, architecture, source database or account policy was
changed to force a pass.

The API signature, Unicode output and character-count meaning are documented by
Microsoft. Win32 error 1783 maps to RPC_X_BAD_STUB_DATA. The PowerShell project's
original profile-creation example uses a 260-character buffer and its capacity.
That example is primary-source implementation evidence, not an API specification
or proof of success on this target. References reviewed 25 November 2026:

- https://learn.microsoft.com/en-us/windows/win32/api/userenv/nf-userenv-createprofile
- https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--1700-3999-
- https://github.com/PowerShell/Win32-OpenSSH/issues/1305

Developer validation: tools/test-profile-boundary.ps1 substitutes ONLY the native
profile call with a bounded fixture, verifies the corrected path return, and
demonstrates the previous 1,024-character call produces 0x800706F7 in that fixture.
This does NOT call Windows CreateProfile. Windows PowerShell 5.1 helper/cleanup
guard tests also pass, C# compiles and all deployment scripts parse. Existing
Python/frozen runtime remain unchanged from the prior tested candidate.

## Retry R2

KscPhase1-ServiceAccountTest-R2.zip retries the SAME service-account read test.
It uses D:\KscPhase1-ServiceProbe-R2, leaving the R1 folder intact. The original
ZIP is retained separately. No repeat HTTPS functional test is requested.
The exact certificate cleanup step is idempotent and should find the old entry
already absent for the same operator. Return the new SERVICE_ACCOUNT_RESULT.json
from the newly extracted R2 package, not the earlier R1 report.

Full service lifecycle, service HTTPS, reboot/recovery, unintended-user denial,
clean-target evidence and the ACE support review remain pending.
