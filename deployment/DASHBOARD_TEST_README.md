# Spare-PC dashboard test

Keep the existing dashboard installed. Extract this ZIP into a NEW folder,
for example D:\KscPhase1-DashboardTest. Do not extract over the preflight package.
Before starting, check that your existing dashboard opens normally.

1. Double-click Run-Dashboard-Test.bat. Administrator privileges are not needed.
2. Select MY6 (MIS), then LMY6 (LMIS) in the two file windows.
3. Enter database passwords in the console. Typing is hidden. Press Enter for
   an unprotected LMIS file. Create a NEW test username and password when asked.
4. Wait for the automatic checks. The browser opens at http://127.0.0.1:8454.
   Log in with your NEW test account. Check the Reach card and period selector.
5. Return to the console and answer the two questions. This stops the test server.
6. Share reports\INTERACTIVE_TEST_RESULT.json. If preflight fails instead, share
   reports\NATIVE_PREFLIGHT_RESULT.json.

Only the selected 2026 Reach card is implemented. This is not the full dashboard.
The known MY6/LMY6 reference pair is compared with 885 / 719 / 166. Different
files are read, but their calculation parity requires a separate comparison.

The launcher creates protected, read-only input copies and fresh accounts under
.private in THIS extracted folder. Do not share that folder or zip it afterward.
Passwords are used in memory, never saved in reports or command arguments.
No services, Office drivers, firewall rules or certificate trust are installed.
This is an interactive coexistence test, not clean-install/service/HTTPS acceptance.
The old dashboard is checked manually before/after; the script does not control it.
