# Phase 3 targeted retest

## Final guide check - all three previously reported findings resolved

At commit `93455c5cd4a6b1df0596118160af997f030c8f98`, the revised guide uses
script invocations for setup/cleanup. From repository root, the documented setup
command reached the username prompt without import errors; empty stdin deliberately
stopped it before account creation. The cleanup command returned 0 against an empty
isolated temporary store. Existing stores were untouched. Only documentation changed
since the 89-test passing candidate; the full suite was not repeated.

The earlier failed command result below is retained as historical evidence and is
closed by `finalGuideCommandCheck.passed=true` in the JSON. The two application
findings had already passed retesting. Owner UAT/phase acceptance remain separate;
no such approval is recorded by this command check.

## Earlier retest evidence (before final guide correction)

Review date: 28 November 2026 (Asia/Rangoon). Candidate:
`713e3119c5831eff29c25510a61c9f9b8e1b4d5f` on `phase-03/claude/wp-03d`.
Run ID: `907dcd74448b4fc7a8fb95aa557a7155`.

**Outcome: both application findings are fixed in the tested journeys; one guide
command correction remains.** No owner acceptance or Phase 3 completion is claimed.

| Previous finding | Retest result |
| --- | --- |
| Second login leaves old session valid | Fixed: actual localhost HTTP requests from distinct clients confirm the old cookie is denied with 401 after the second login |
| Missing session-expiration audit event | Fixed: controlled-clock expiry returns 401 and the isolated audit store records `session_expired` |
| Guide working-directory/module resolution | Still fails: from repository root, `.venv\Scripts\python -m backend.setup` returns `No module named 'app'`; moving the working directory alone did not fix the setup module's import context |

Guide and supplemental policy checks: **47 passed, one failed**. First-admin
behavior, login, user creation, permissions, deactivation/reactivation, password
changes/reset and audit queries/CSV export passed. First-admin behavior was tested
through the real setup function in separate processes with automated prompts and
isolated configuration; it does not turn the broken guide command into a pass.
Timeout uses a controlled clock; no literal 16-minute idle/browser observation.

## Concrete guide correction

From repository root, use the script invocation for setup:

```powershell
.\.venv\Scripts\python.exe backend\setup.py
```

Verified up to the username prompt with empty stdin and a unique temporary storage
root; no import error. Full setup behavior was separately tested above. Provision
a unique test storage root before execution, and use the same root for server/setup.
Do not delete an existing application storage folder to obtain a fresh test.

The analogous optional cleanup invocation is:

```powershell
.\.venv\Scripts\python.exe backend\audit_cleanup.py
```

Verified exit 0 against an empty temporary store only; no existing audit records
were removed. These are documentation recommendations, not edits to the guide or
permission to erase an operational installation.

## Regression evidence

The existing six-module Phase 3 suite plus `test_one_session_per_user.py` was run:
**89 passed, two existing cookie deprecation warnings, 68.53 seconds; exit code 0.**
The full command is recorded in the JSON. Native Access tests were excluded.

Per-check expected/actual results, guide hash, exact commit and limits:
[PHASE_3_UAT_RETEST_RESULT.json](PHASE_3_UAT_RETEST_RESULT.json).
Original first-run reports are preserved separately.

No application code, guide, accounts belonging to an existing installation,
Windows services, trust entries, drivers or Access inputs were changed. The
retest updated only its developer harness and new evidence. Its private stores
are isolated/ignored and its owned HTTP process was stopped. Owner UAT/phase
acceptance remain separate. Once the guide is corrected, verify that command;
do not repeat all passing authentication tests for a documentation-only change.
