# Phase 3 guide execution - developer verification

Candidate: `201bd6c36b0ce0154c0e269adc73c851ab1fcf64`, branch
`phase-03/claude/wp-03d`. Run ID: `e01851438bb541f4bafe8233df09119c`.
User-facing review date: 28 November 2026 (Asia/Rangoon).

**Result: corrections required before Phase 3 acceptance.** This is automated
developer execution of the owner's requested guide, not owner UAT approval or
an assertion that every Phase 3 requirement passed.

## Scope and isolation

- Actual HTTP requests to a newly started Python/FastAPI process on a free
  `127.0.0.1` port; cookie jars separated for admin/officer/guest sessions.
- Fresh synthetic accounts, account/audit databases and initialization marker in
  a unique ignored `.private/phase3-uat-*` directory. No preexisting store deleted.
- No Access files or source credentials opened; configured source absence must
  return 503 after authorization, never an accepted 500 or a misleading 403.
- First-admin setup invokes actual setup code in separate processes with automated
  input/getpass and isolated configuration. This is not manual hidden-input UI proof.
- Timeout checks use a separate synthetic ASGI application and controlled monotonic
  time. They demonstrate expiry handling; the guide's literal 16-minute wait was
  not performed and is not recorded as an observed pass.
- Only the launcher-owned test server was terminated. No Windows service, driver,
  certificate trust, firewall or existing dashboard process was changed.
- Optional audit cleanup was not run; no preexisting audit history was removed.

## Guide journey results

| Journey | Result | Evidence boundary |
| --- | --- | --- |
| 1 First-admin setup | Behavior passed: initial account/marker created; second setup refused | Actual setup code with automated prompts; documented working-directory command fails separately |
| 2 Admin login | Passed | Actual localhost login/cookie and protected user listing |
| 3 Create officer/guest | Passed | Actual creation/list; three users active by default |
| 4 Role access | Passed | Non-admin user listing denied; own profile allowed; guest data denied; admin/officer missing sources give 503 |
| 5 Deactivate/reactivate | Passed | Existing officer cookie denied immediately; login blocked while inactive; reactivation permits fresh login |
| 6 Password change/reset | Passed | Self-change/current-password flow; old password rejected/new accepted; admin reset verified for guest |
| 7 Audit query/export | Passed for listed operations | Setup/login success+failure/create/deactivate/activate/password/logout; required fields, filters and CSV data checked |
| 8 Timeout | Controlled-clock check passed | Immediate access 200; advanced clock past expiry returns 401; new login succeeds. No real-time 16-minute or browser-cookie renewal observation |

Full per-check expected/actual results and source-guide hash:
[PHASE_3_UAT_RESULT.json](PHASE_3_UAT_RESULT.json).
There are **45 passing checks and three failing checks** including documentation
and supplemental approved-policy checks; this is not a blanket UAT pass.

## Consolidated corrections

1. **High: approved one-session-per-user policy is not enforced.** A second login
   in a separate client returns 200, but the first client's existing cookie still
   accesses `/api/me` with 200 rather than 401. `main_v2.py` only removes the cookie
   supplied with the new login, not other sessions for that username. Required by
   PHASE_03_DECISIONS.md decision 5. Add a distinct-client regression; fix without
   changing the approved policy.
2. **Medium: session expiration has no audit event.** After verified expiry denial,
   the isolated audit store has no `session_expired` action. The guard removes the
   expired session and raises 401 without logging. Session lifecycle audit is in
   the Phase 3 plan; defining the enum alone does not implement it.
3. **Guide correction: setup commands do not resolve from the documented folder.**
   From `backend`, `python -m backend.setup` fails with module-not-found. The guide
   also points the server command at `backend/.venv`, whereas this checkout's venv
   is at the repository root. Provide a single verified repository-root setup/start
   sequence with explicitly isolated storage. Do not advise deleting the current
   accounts database/initialization marker to troubleshoot a reused installation.

The automated setup test used the correct import context to exercise the behavior;
that does not mark the faulty written command successful.

## Regression command and current status

The focused existing Phase 3 suite was invoked with the root virtual environment:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend\pytest.ini backend\tests\test_first_admin_setup.py backend\tests\test_session_extensions.py backend\tests\test_user_administration.py backend\tests\test_permissions.py backend\tests\test_audit.py backend\tests\test_integration.py -q -p no:cacheprovider --tb=short
```

Result: **85 passed, two existing per-request-cookie deprecation warnings, in
67.47 seconds; exit code 0.** This command excludes native Access and historical
helper tests. Those passing tests do not invalidate the reproduced failures above.

## Next step

Send these consolidated findings to the implementing developer. Fix the affected
session/audit behavior and guide instructions, then repeat affected checks; no new
spare-PC package or Phase 1 retest is needed. Owner UAT/phase acceptance remain
unrecorded. No application code fixes, protected merges or deployment actions
were performed by this testing assignment.

Harness: `tools/run-phase3-uat.py`. Private test stores/server log are intentionally
excluded from ordinary evidence/commits. Reports export no passwords or raw session
tokens. The report does not update PROGRESS's acceptance assertions.
