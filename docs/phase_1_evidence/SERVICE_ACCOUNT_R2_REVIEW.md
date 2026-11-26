# Native service-account attempt R2

25 November 2026. Owner-provided Desktop files were read in full:
SERVICE_ACCOUNT_RESULT (1).json and SERVICE_PROBE_CLEANUP_RESULT.json.

DESKTOP-D0MOCER; ACE 16.0.5320.1000. Frozen runtime SHA256:
91719c935c5e6eb0adb93d3ec3a286edc0689df6bcfe5519e7056ba6b9d42639.
The R1 CreateProfile correction passed the target initialization stage.

## Passed technical gate

The one-shot WinSW probe actually ran as the dedicated non-administrator SID
S-1-5-21-307693098-3671950237-2780939571-1003. Actual/expected identity matched;
both encrypted inputs were read, full selected table counts returned, input
hashes matched, and source originals/protected copies remained unchanged.
Reach 2026 returned 1,123 / 719 / 404. The profile directory existed.
Probe elapsed 0.812 seconds; launcher service-probe observation 2.375 seconds.
These timings do not constitute full-dashboard throughput/memory acceptance.

## Failed cleanup gate

The service was removed. Profile removal failed with a MethodInvocationException,
so account removal was not attempted/completed. The report does not contain the
inner exception/native Windows error for that cleanup call. Do not infer a lock,
permissions problem or interoperability error as a confirmed cause.

The separate Remove-Service-Probe attempt also reports serviceRemoved=true,
profileRemoved=false, accountRemoved=false and MethodInvocationException.
No source-read repeat is necessary. Overall passed=false and nativeServiceAccepted
false remain appropriate. Full service lifecycle/reboot acceptance is still pending.

## Next diagnostic

KscPhase1-CleanupDiagnostic.zip performs READ-ONLY inspection of only this R2
record/account/profile. It checks matching ownership, service state, loaded user
hives, profile registry state, an exclusive read handle to NTUSER.DAT without
reading contents, CIM profile metadata and any remaining owned probe processes.
It includes sanitized HRESULT/native error details for failed reads and writes
only reports\CLEANUP_DIAGNOSTIC_RESULT.json in its extracted folder.

It creates/removes no accounts or services, does not unload hives, does not delete
profiles, changes no ACLs and never reads source databases or stored credentials.
A read-only diagnostic cannot reproduce the exact DeleteProfile API error without
calling that mutating API; it gathers the missing state to choose a controlled
cleanup correction. No further database test or manual deletion is requested.

## Subsequent successful cleanup

The owner returned the diagnostic: service absent, temporary user/class hives
loaded, CIM profile Loaded=true, and NTUSER.DAT locked (Win32 sharing violation 32),
with no owned probe processes. After a manual Windows restart and exact removal
retry, a fresh SERVICE_PROBE_CLEANUP_RESULT.json reports passed=true and all three
serviceRemoved/accountRemoved/profileRemoved flags true. Cleanup is confirmed.
Earlier failed reports remain unchanged. See PERSISTENT_SERVICE_PACKAGE_CHECKS.md
for the next persistent candidate; no repeat of the one-shot read is required.
