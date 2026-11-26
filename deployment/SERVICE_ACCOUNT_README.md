# Next spare-PC test: Windows service account

Revision R2: corrected the profile-creation buffer after the first native test
stopped at InitializeProfile (0x800706F7). That run's cleanup passed; no service
or database-read result was produced. Certificate cleanup also passed.
This revision uses a NEW dedicated install directory and leaves the earlier
failed run's folder intact for review. No architecture change or driver change.

For DESKTOP-D0MOCER only. Keep the existing dashboard installed. This is a
temporary service-account feasibility test, not the full service/reboot test.

1. Copy KscPhase1-ServiceAccountTest-R2.zip to the spare PC. Extract into a NEW
   local folder, for example D:\KscPhase1-ServiceAccountPackage-R2.
2. Check the existing dashboard still opens. Use the SAME Windows user that
   ran the HTTPS test. Double-click Run-Service-Account-Test.bat.
3. If Windows asks to DELETE 'LAN2 Phase1 localhost proof', choose YES for the
   old thumbprint 49C3141A963D63535548A4D98F7461D80D832C5A. If it is already absent,
   cleanup passes without a prompt. No other certificate is removed.
4. Accept the administrator elevation prompt. Select MIS, then LMIS. Enter the
   database passwords privately; typing is hidden. Press Enter for unprotected LMIS.
5. Wait while the temporary Windows service runs and cleanup finishes. Keep BOTH
   windows open until the launcher finishes. No browser/login prompt is expected.
6. Share reports\SERVICE_ACCOUNT_RESULT.json and
   reports\CERTIFICATE_CLEANUP_RESULT.json from the extracted package folder.

The script installs its own runtime into D:\KscPhase1-ServiceProbe-R2, creates one
random dedicated standard local account KscP1P_<8 characters>, initializes that
account's profile and grants only its service-logon right. It registers the uniquely
named KscPhase1Proof service directly under that account, never LocalSystem.
WinSW 2.12.0 starts the Python probe to read protected copies, verify identity,
count tables and calculate the three 2026 Reach values. No existing dashboard
service, Office driver, firewall rule, system-wide certificate or listener changes.

Database passwords are machine-DPAPI ciphertext with restrictive file ACLs, not
plaintext XML/scripts/arguments/logs. DPAPI machine scope does not itself limit
decryption to one account; the directory ACL limits access. The random service
account password is passed in memory to Windows' service-control API and stored
by Windows, not written by this package. No private data or credentials ship in ZIP.

After the one-shot test, the script stops/removes ONLY its exact service, profile,
logon right and account, and deletes its encrypted credential file. Original source
databases stay unchanged. Runtime and protected source copies remain under
D:\KscPhase1-ServiceProbe-R2 for investigation; do not share that folder.

If cleanup is incomplete or the window was forcibly closed, run
Remove-Service-Probe.bat from THIS package and return its
reports\SERVICE_PROBE_CLEANUP_RESULT.json. It uses the protected OWNERSHIP.json
record and verifies machine, service executable/account binding and account SID
before changes. It refuses unrelated resources. If the dedicated installation
folder already exists, the test refuses to overwrite it: share the report first.

Successful serviceProbePassed means only that this account ran the probe and
read the encrypted pair. Full dashboard HTTPS under the service account, actual
unintended-user ACL denial, graceful stop/worker cleanup, automatic startup,
reboot/recovery, clean-Windows evidence and the ACE support review remain pending.
Do not infer vendor-supported production deployment from a successful experiment.

Run-Certificate-Cleanup.bat can independently finish the earlier exact certificate
cleanup, without installing anything. It must run under the original HTTPS user.
If that certificate was trusted in another user's store, 'absent here' does not
prove it was removed there.
