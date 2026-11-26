# R2 cleanup diagnostic - read only

For the existing leftover probe on DESKTOP-D0MOCER only. This does NOT repeat the
database test, remove a profile/account, stop a service, unload a registry hive,
read database contents/passwords, or change permissions.

1. Copy KscPhase1-CleanupDiagnostic.zip to the spare PC and extract into a NEW folder.
2. Run Run-Cleanup-Diagnostic.bat and accept administrator elevation.
3. Wait for it to finish, then share reports\CLEANUP_DIAGNOSTIC_RESULT.json.

The tool verifies the protected R2 ownership record and exact SID ending 1003.
It checks profile/hive loaded state, a read-only NTUSER.DAT handle, temporary
account/service metadata and any remaining probe processes. It writes only its
own report. It never reads private input files or the encrypted credential file.

The report contains the temporary Windows account name, SID and profile path,
not client records, passwords or file contents. Diagnostic completion does not
mean cleanup passed. We will choose the cleanup correction from these findings.
