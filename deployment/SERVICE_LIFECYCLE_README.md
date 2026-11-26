# Persistent service + HTTPS proof

For DESKTOP-D0MOCER only. Keep the existing dashboard installed. The R2 encrypted
read and post-restart cleanup have passed; this is the next planned native test.

## First run: install and check

1. Copy KscPhase1-ServiceHttpsTest.zip to the spare PC and extract into a NEW
   LOCAL folder, for example D:\KscPhase1-ServiceHttpsPackage. Keep this folder.
2. Use the Windows user that will open the browser. Run Install-Service-Https-Test.bat.
   Accept the administrator elevation prompt for its separate setup window.
3. Select MIS, then LMIS. Enter database passwords privately (Enter for unprotected
   LMIS). Create a NEW dashboard test username/password and remember that login.
4. Wait for automatic checks. The script creates a dedicated standard local service
   account, protected copies, fresh bcrypt accounts and a seven-day localhost
   identity. A separate temporary standard account tests real file-access denial
   by impersonation, then is removed. Credentials/control token use machine DPAPI
   ciphertext plus ACLs, not plaintext XML or command arguments.
5. The setup automatically tests HTTPS authentication and data, graceful SCM
   stop/start, session invalidation, no remaining owned server/ADO workers, and
   a deliberate failure of ONLY the proof server to verify Windows recovery.
   This can take several minutes. The original dashboard/service is not controlled.
6. Back in the original window, choose YES if Windows asks to trust the new
   LAN2 Phase1 localhost proof certificate. The browser opens HTTPS port 8454.
   Use your NEW test login; check the Reach card/periods and answer the questions.
   Do not bypass a certificate warning.
7. Share reports\SERVICE_HTTPS_RESULT.json and reports\SERVICE_BROWSER_RESULT.json.

The new service and its current-user certificate trust intentionally STAY installed
for the reboot test. Do not delete that certificate yet. No firewall, LAN/device
listener, Office installation or original source file is changed. The service is
KscPhase1Proof; its separate root is D:\KscPhase1-ServiceHttps. The old KscDashboard
is untouched. Never run from USB or extract directly into the service installation root.

## After review: Windows restart check

1. Save work and restart the SPARE PC when convenient. At the Windows sign-in
   screen, WAIT at least 60 seconds before signing in. This lets the service start
   before an interactive user. No script forces a reboot.
2. Run Check-After-Reboot.bat from the SAME extracted package. Accept elevation.
   Enter the test dashboard login; no database password is requested. This launcher
   never starts the service: it must already be running automatically.
3. Check the browser and answer the questions. Share SERVICE_REBOOT_RESULT.json
   and SERVICE_BROWSER_REBOOT_RESULT.json from reports.

The native check compares Windows boot identities and instance IDs. It reads a
bounded set of Security 4624 events to verify service start preceded the first
real-user interactive logon AND its initial encrypted-source read completed before
that logon, storing timestamps only, not event messages/usernames. A failed source
probe leaves login available, but cannot pass this native startup test.
If audit evidence is unavailable or the user logged in too soon, that condition
is reported; it is not silently accepted. Full phase acceptance remains a review.

## Removal, when requested

Run Remove-Service-Https-Test.bat as the same browser user. Choose YES to remove
the exact proof certificate. Accept elevation to disable/stop/unregister ONLY
the owned service and remove the proof account/profile using the protected record.

Windows may keep this account's hive loaded after service stop, as observed in R2.
If removal reports restartNeededForProfile=true, the service is already disabled
and unregistered and the account disabled. Restart Windows, then run the SAME
removal launcher again. Never manually delete registry hives or profile folders.
Share SERVICE_REMOVAL_RESULT.json and SERVICE_TRUST_CLEANUP_RESULT.json.
Protected runtime/input copies/key files are retained in the dedicated service
folder for investigation; do not share or zip that folder. The removal procedure
does not delete source originals. Use only generated reports for handoff.

## Evidence boundaries

This is one retained 2026 Reach card, not full dashboard/phone parity. Device port
3443 is untouched. The temporary control API exists only in service-config mode,
requires a separate random header credential, and rejects browser-session auth.
Its deliberate-failure action cannot select another process and refuses to run
while an Access read is active. Other local standard users must fail to read the
protected input/config/key/account files in the native ACL check.

DESKTOP-D0MOCER remains a coexistence target. Clean-Windows repetition and the ACE
vendor-support operating-profile review are still required. A running experiment
does not establish vendor-supported production use. No launcher sets Phase 1
complete or nativeServiceAccepted=true. Stop and share reports on any failure;
do not rerun installation into an existing service root.
