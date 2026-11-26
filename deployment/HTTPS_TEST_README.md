# Next spare-PC test: trusted HTTPS

This is the HTTPS stage of SERVICE_HTTPS_TEST_PLAN.md. It does not install a
Windows service. The old dashboard stays installed. Use the SAME Windows user
for this launcher and its browser. Administrator elevation is not required.

1. Copy KscPhase1-HttpsTest.zip to the spare PC. Extract into a NEW local folder,
   for example D:\KscPhase1-HttpsTest. Do not run directly from the USB or ZIP.
2. Check the existing dashboard still opens, then double-click Run-HTTPS-Test.bat.
3. Select MIS, then LMIS; enter database passwords privately and create a fresh
   test login. Password typing is hidden. Press Enter for an unprotected LMIS.
4. Windows may request confirmation to trust a certificate named
   LAN2 Phase1 localhost proof. This newly generated certificate is for this test
   only, for your current user, and expires after seven days. No broad CA or
   organization certificate is installed. The exact thumbprint goes in the report.
5. The browser opens https://127.0.0.1:8454. Log in and check the Reach card.
   Do not bypass a certificate warning; answer 'no' if there is one.
6. Return to the console and answer its questions. Keep the console open until
   it says the report is saved. The test stops its server and removes the exact
   temporary trust entry. Browser certificate caches may require closing that tab.
7. Share reports\HTTPS_TEST_RESULT.json. If preflight fails instead, share
   reports\NATIVE_PREFLIGHT_RESULT.json.

Do not send passwords or the .private folder. Protected input copies, account
hashes and private test keys remain in .private within this extracted folder.
The ZIP contains no data, accounts or keys; they are generated on the target.
No service, Office driver, firewall, LAN listener or machine-wide trust is changed.

If the console is forcibly closed, Windows crashes, or trust removal fails,
the temporary trust entry may remain. Use Windows 'Manage user certificates',
Trusted Root Certification Authorities / Certificates, and remove ONLY the
certificate matching certificateThumbprint in reports\HTTPS_TEST_RESULT.json.
The certificate is also available at .private\<run id>\tls\cert.cer for comparing
its Details / Thumbprint. Do not remove by display name alone. Never share key.pem.

Passing this test establishes local browser HTTPS only. Service identity,
WinSW lifecycle/recovery, clean-target proof and ACE service-support review
remain pending. The previously confirmed figures apply only to the same sources.
