# WP-04B UAT Instructions

**Revision:** 1.1 - corrected before execution
**Date:** 30 November 2026
**Work package:** WP-04B - Startup Loading and Responsiveness
**Status:** Ready for test preparation; no UAT result or acceptance recorded
**Technical tester:** Codex or the assigned developer
**Final user acceptance:** Project Owner

## 1. Scope and authority

Verify the approved WP-04B in docs/execution/PHASE_04.md: native automatic startup
loading, source discovery and access guards, source status/recovery, and login/API
responsiveness while actual loading is in progress. Full engines remain Phase 5;
manual pair/individual/upload operations remain WP-04C and cutoff/reset WP-04D.

This guide is a test specification, not permission to change implementation,
installed services, drivers, certificates, firewall rules or source databases.
Testing starts only after the owner authorizes execution. Automated technical
results do not replace the owner's personal UAT/acceptance.

## 2. Candidate and safe preparation

1. Record branch, exact HEAD, working changes and relevant file hashes at execution.
   The latest observed branch was phase-04/integration, HEAD 44fe954; do not assume
   that remains current. Include relevant uncommitted changes in candidate identity.
2. Use D:/LAN2 only for application work. D:/LAN remains a read-only reference;
   do not run its application or touch its stores.
3. The owner reports a development server at http://127.0.0.1:8000. Record its
   observed health/identity; do not stop or reconfigure that process for failure tests.
4. Prepare an isolated test instance on an available localhost port, with a unique
   ignored .private/wp04b-uat/<run-id> directory for configuration, accounts, audit,
   logs and source copies. Keep it out of Git. Use the actual create_app factory
   and startup lifecycle; do not substitute a fake loading service for native cases.
5. Use the existing protected Phase 1 copies in D:/LAN2/.private/inputs (MY6.accdb
   and LMY6.accdb) when available. Copy to the private test directory and verify
   hashes against docs/phase_1_evidence/ADO_CANDIDATE_RESULT.json. Mark test copies
   read-only. If hashes differ, identify them as different inputs and use separately
   established expectations; do not assert the Phase 1 counts universally.
6. Keep database passwords out of TOML, scripts, command arguments, reports and chat.
   Supply LAN_MIS_PASSWORD/LAN_LMIS_PASSWORD through the authorized protected source
   or process environment. Do not use an empty password for encrypted MIS by assumption.
7. Create fresh synthetic admin, officer and guest users only in the isolated test
   account store. Use random in-memory passwords and independent session clients.
   Do not reset existing accounts or ask the owner to post passwords.
8. Start and stop only the test-owned child process. Preserve configuration and
   input hashes before/after. Keep credentials/cookies private; release sessions
   and terminate that child cleanly after recording evidence.

The technical tester prepares a repeatable isolated launcher/harness as needed.
Do not assume `python -m backend.app.main_v2` starts a server: main_v2 exposes an
application factory. Review the existing launcher/factory configuration before use;
no startup command may silently fall back to the normal account/source stores.

## 3. Contract expectations

Expected contracts come from the approved Phase 4 plan and active reference.
Compare them with implementation; an implementation mismatch is a finding, not
permission to weaken expected behavior.

### Health

GET /api/health is public. The inspected implementation returns:

```json
{"ok": true, "scope": "phase-2-foundations", "reportingYear": 2026}
```

reportingYear follows the isolated configuration. The scope string alone is not a
package/phase acceptance marker. Health proves reachability, not completed loading.

### Discovery

GET /api/data-sources requires an authenticated admin or officer. Expected shape:

```json
{
  "folders": {"mis": "<configured MIS folder>", "lmis": "<configured LMIS folder>"},
  "exists": true,
  "misFolderExists": true,
  "lmisFolderExists": true,
  "mis": [{"fileName": "MY6.accdb", "kind": "mis", "size": 12345,
           "modifiedAt": "<valid ISO timestamp>"}],
  "lmis": [{"fileName": "LMY6.accdb", "kind": "lmis", "size": 12345,
            "modifiedAt": "<valid ISO timestamp>"}],
  "invalid": []
}
```

The sizes and timestamps above are illustrative; verify actual values. exists is
a boolean, and both folder flags are top-level. kind is mis/lmis, never file.
Timestamp checks must not invent a timezone offset absent from actual output.

No session: 401. Guest: 403. Admin/officer: 200. Inspect the structured auth error
code under detail without requiring that the error contain no other approved fields.
Maintain a cookie jar: login must save cookies before authenticated requests.
Do not put literal login passwords into copyable command examples or saved cookies.

## 4. Journey 1 - Automatic startup loading

1. Start the isolated instance with both valid protected source copies and the
   configured reporting year. Record process, candidate and source identities.
2. Observe actual background load start/completion/failure using logs and a narrow
   technical observer of the real loader/state, where needed. Do not log records,
   client identifiers or secrets. Record start/end times and resulting version.
3. Check health and authenticated login/status while the load interval is active.
4. After successful completion, verify both sources belong to one complete snapshot;
   source identity and state must agree. No half pair or stale snapshot is accepted.
5. Verify the retained source status/loading indicator through the available shell.
   If no status API/UI exists, record that acceptance gap. Logs/internal inspection
   may prove technical loading but cannot substitute for user-visible status.

PASS: native startup pair loading completes consistently, status is inspectable,
and app/login remain available. Log entry existence alone is insufficient.

## 5. Journey 2 - Discovery, classification and access

1. Log in separately as admin and officer; call discovery using each saved session.
2. Check exact envelope/field names, kinds, direct-file lists, configured folders,
   actual sizes/times and folder existence flags.
3. Repeat without a session and with guest; verify 401 and 403 respectively.
4. In private copies only, include an invalid nonempty .accdb, a valid database
   placed in the wrong MIS/LMIS folder, an empty file and an outside-root link where
   the OS permits. Check supported classification, invalid diagnostics and approved
   root containment. These are retained behavior checks, not new product features.
5. If discovery only checks extensions and assigns kind from folder location,
   report the classification gap; do not mark the file validated by its extension.
6. Remove only test-owned fixtures and verify original inputs remain unchanged.

## 6. Journey 3 - Responsiveness during real loading

1. Prepare clients before startup so requests overlap native reading/preparation.
2. Record idle baseline, cold/warm load duration, input size, hardware and memory.
3. During observed loading, sample health, valid login and available authenticated
   status/discovery requests. Record timestamps, status codes, durations and failures.
4. Report which requests actually overlap loading. Ten requests after completion
   cannot establish responsiveness during loading. If no overlap is captured,
   repeat only this affected measurement with clients ready beforehand.
5. Propose and record a responsiveness limit from measured baseline and expected
   hardware before accepting results. The former fixed 100 ms threshold was not
   established by the approved plan. Report observations until a criterion is set;
   do not choose a limit retroactively just to pass.
6. Simulation/controlled worker pauses may supplement diagnostics, but must remain
   separate from native measurements. Make no unsupported percentage comparison
   claiming Phase 1 was unresponsive.

PASS: required requests succeed during real loading and meet the recorded
criterion. Missing criterion/overlap evidence stays pending, not passed.

## 7. Journey 4 - Configuration failures and restart recovery

Run separate isolated starts; never edit the running port-8000 configuration.

| Case | Expected behavior |
| --- | --- |
| Neither source configured | Application/login available; loading skipped with useful status; discovery unconfigured/empty |
| Only one configured path | App/login available; no half automatic pair; clear diagnostic/manual-recovery state |
| Missing file in an existing folder | Startup load fails safely; folder may still exist and list other valid files |
| Missing folder | Startup fails safely; matching folder flag false |
| Incorrect MIS password or corrupt private copy | Pair not published; app/login available; sanitized error |
| Restore valid isolated configuration and restart | Native pair loading succeeds; source status recovers |

A missing selected filename does not mean its parent folder must list zero files.
First-start failure should leave a clean state. If verifying replacement failure
against an accepted snapshot, compare complete MIS/LMIS/cutoff/version state;
record separately and do not claim memory survives a process restart.

## 8. Journey 5 - Reference snapshot and calculation evidence

For the exact Phase 1 pair only:

| Source | Table | Rows |
| --- | --- | ---: |
| MIS | 01Client | 950 |
| LMIS | Essential | 12 |
| LMIS | 2Description | 353 |
| LMIS | 5Receive | 178 |
| LMIS | 6Issue | 230 |
| LMIS | 7Consumption | 405 |
| | Six-table baseline total | 2128 |

Sum only these six tables. The adapter supports 14 MIS and 7 LMIS canonical
entries, including separate Dimtowns/25towns entries; not all optional tables must
exist. Other loaded tables must not inflate the six-table baseline expectation.

Use a technical observer to inspect the actual published snapshot counts/identity
when no public snapshot metadata endpoint exists. Distinguish this evidence from
user-visible status. Verify both input hashes unchanged after the test run.

Reach expectations for that pair: annual 885, jan-jun 719, jul-dec 166. These are
Reach counts, not contracts/phone/tower categories. If a calculation consumer is
available, verify whether it uses the published snapshot or rereads the databases.
An independent reread/calculation pass does not prove consumption of the startup
snapshot. Record unavailable integration as pending for its owning work package;
do not invent future endpoints or label missing evidence as a pass.

## 9. Results and owner review

Write one consolidated docs/WP_04B_UAT_RESULTS.md with candidate/source identities,
actual commands/harness identity, each journey's PASS/FAIL/PENDING and reasons,
measured timings/overlap, exceptions, before/after hashes and shutdown outcome.
Never include credentials, cookies or client records.

Preserve failures and continue only independent safe checks that help the same
report; avoid repeated full suites. After fixes, rerun affected journeys. Do not
change application code silently during UAT or test a changed candidate under the
old identity. Owner review/acceptance remains separate from technical test results.

Update PROGRESS.md honestly after execution. Do not mark WP-04B UAT PASSED or start
WP-04C automatically based on this document revision. Any missing source status/UI,
classification, native overlap or other required acceptance evidence stays visible.

**Guide revision only:** no application changes, tests, restart, configuration edits,
account creation, service actions or owner acceptance performed by this revision.
