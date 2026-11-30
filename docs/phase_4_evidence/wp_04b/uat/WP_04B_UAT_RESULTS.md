# WP-04B UAT Results

## Latest targeted retest - candidate b7f0334 (30 November 2026)

**Affected checks: PASS - 33 passed, 0 failed.** Whole-package owner acceptance
remains pending; this is not a new full UAT or visual acceptance claim.

Evidence: WP_04B_UAT_RETEST_05.json, exact candidate and working-file hashes recorded.

- Shared MIS/LMIS signature constants and normalization are used correctly.
- Controlled cases reject every missing signature table, the old incorrect MIS
  signature, ambiguous signatures and unrecognized databases. Full canonical and
  spaced/case-variant signatures pass.
- Controlled open failure is rejected; a controlled Close failure still releases
  the connection. These are controlled tests, distinct from the native cases below.
- Real HTTP/native startup loads the exact encrypted MIS and LMIS pair. Both valid
  files are discoverable; wrong-folder LMIS and forged-header fixtures are rejected.
- Status returns the correct accepted filenames; admin/officer and guest/anonymous
  access checks pass. Six-table source identities and Reach 885/719/166 pass.
- Actual native load-overlap health/login/discovery/status requests pass. Updated
  status frontend asset is still served. Rendered browser UI was not retested.
- Source hashes and candidate code/config hashes are unchanged. Only owned test
  servers were stopped; the port-8000 server was preserved. No application changes
  were made during this retest.

Pending: permitted browser or owner visual verification (the previous automatic
review blocked browser telemetry), owner/product disposition of the proposed
responsiveness criterion, and the separately owned WP-04E snapshot-consumer handoff.
No owner approval, phase closure or authorization to advance is inferred here.

---

## Historical evidence

## Earlier retest - candidate 1a634d1 (30 November 2026)

**Result: FAIL / owner acceptance pending. 32 PASS,
2 FAIL, 3 PENDING.**

The two failed checks represent one remaining classification defect, separately
exercised for MIS and LMIS. Native HTTP and controlled-schema evidence are
explicitly separated below. Full results are in WP_04B_UAT_RETEST_03.json.

### Previously reported fixes confirmed

- Real native discovery rejects the plain invalid file, forged Access-header file,
  wrong-folder LMIS copy, empty file and outside-folder link. Valid encrypted MIS
  and unencrypted LMIS remain usable. The exception-to-success fallback is removed.
- Native successful status now returns the accepted MY6.accdb/LMY6.accdb filenames.
  Admin/officer status access passes; guest and anonymous denial pass.
- Updated frontend build contains /api/data-sources/status. A fresh local HTTP
  fetch confirms the served JavaScript asset contains that integration.
- Native startup publication, reference six-table counts (2,128), Reach
  885/719/166, actual load-overlap health/login/discovery/status checks and
  failure/recovery scenarios pass. Last-failure status is sanitized.

### Remaining classification defect

The classifier still tests only 01Client for MIS or Essential for LMIS. Controlled
schema-enumeration tests against the actual classification function confirmed:

| Tables supplied by controlled enumeration | Actual result | Required result |
| --- | --- | --- |
| 01Client only | Accepted as MIS | Reject incomplete MIS signature |
| Essential only | Accepted as LMIS | Reject incomplete LMIS signature |

Full-signature positive controls passed. The retained MIS signature requires
01Client + 02IService + 05HIV; LMIS requires Essential + 2Description + 5Receive +
6Issue + 7Consumption. Normalize the established aliases and reject incomplete
or ambiguous shapes. This is the previously specified complete-shape requirement,
not a change to clinical calculations or a new feature. These partial-shape
observations are controlled tests, not claims that new native Access files were
created or source databases modified.

### Browser and pending evidence

Automatic approval review blocked the headless browser execution because it
attempted external telemetry to an unapproved destination with an unverified
payload. The browser action was not retried or bypassed. Unaffected checks were
completed with a separate API-only harness using local HTTP, without browser
execution. The built/served asset is verified; rendered loading/success/failure
behavior still requires a permitted browser run or owner visual check.

The other pending items are owner disposition of the proposed latency criterion
and the WP-04E snapshot-consumer integration handoff. Neither is reported as passed.

The API-only run stopped all ten owned servers gracefully; a final process check
found no owned child remaining. Candidate file hashes match the start of the run;
original/private input hashes remain unchanged. Port 8000 remains healthy and was
not restarted or reconfigured. No implementation changes were made during testing.

Next: fix the two partial-signature cases, rerun the affected classification checks,
then obtain the remaining browser/owner evidence. Do not repeat unrelated native
checks unless the next change affects them.

---

## Earlier evidence (superseded by the latest retest above)

## Earlier completed retest - candidate 19f7479 (30 November 2026)

**Result: FAIL. 26 PASS, 4 FAIL, 2 PENDING.** No owner acceptance is claimed.

The environment disconnected while the test was running, but the test completed
and wrote WP_04B_UAT_RETEST_02.json. After reconnecting, candidate file hashes were
verified unchanged, process cleanup was checked, and targeted discovery/served
frontend checks were repeated. Reused completed evidence instead of another full run.

### Confirmed working

- Import/startup blocker resolved. Native automatic pair loading, valid discovery
  envelope, source identity and reference six-table counts pass.
- Discovery and status allow admin/officer, deny guests with 403 and anonymous
  requests with 401.
- Status endpoint reports loading/success and actual snapshot loaded flags; failure
  state is available for a failed native load without publishing half a pair.
- Plain invalid files, empty files and outside-folder links are rejected. The
  previous outside-root containment finding is closed for the tested cases.
- Native cold/warm load-overlap checks, login/API availability, configuration
  failures and recovery, and Reach 885/719/166 pass.

### Four remaining failed checks

| Finding | Observed result | Developer action |
| --- | --- | --- |
| Wrong-source classification | A valid LMIS copy in the MIS folder is still listed as MIS; reconfirmed after reconnect | Fix actual AccessConnection usage, COM initialization and full shape checks. Do not accept folder-derived kind when classification throws an exception. |
| Forged database signature | A non-database file with the four Access header bytes is accepted; reconfirmed after reconnect | A header prefix is not successful database validation. Reject unavailable/invalid classification with a diagnostic rather than falling back to success. |
| Accepted source filenames | Successful native status returns fileName null for both sources | Read the existing evidence sourceIdentity.path (or an explicitly retained filename), not a nonexistent top-level path. Verify exact accepted filenames. |
| Served frontend is stale | Live port-8000 HTML serves /assets/index-1EsDKplX.js; that bundle has no /api/data-sources/status integration | Build and serve the updated frontend candidate, then verify loading, accepted filenames and failed-load display in the browser. Source edits alone are not delivered UI behavior. |

The classifier still uses `with AccessConnection(...)` and calls get_table_names
without its required connection argument; that class has no context-manager
protocol. Its broad exception handler returns expected_kind with no error, hiding
these failures. Use the actual proved adapter API and reject failed classification.

### Pending scope and evidence

- The proposed responsiveness criterion needs owner/product disposition; actual
  native overlap measurements are recorded, with successful requests.
- Snapshot-backed calculation consumption is the WP-04E integration handoff;
  legacy /api/data still rereads the sources. It is not a new WP-04B engine task.
- The frontend browser journey is not passed on the stale deployed bundle. No
  visual/owner UAT acceptance is inferred from backend success.

All ten test-owned servers recorded graceful shutdown. No owned child was left
running when checked after reconnection. The original input hashes and candidate
code/configuration hashes remain unchanged. The existing port-8000 server remains
healthy (200) and was not restarted or reconfigured. No implementation fixes were
made during this retest. See the companion JSON for full evidence and timings.

---

## Earlier test records (superseded by the completed retest above)

## Retest - candidate 07ae5fb (30 November 2026)

**Earlier retest result: BLOCKED / FAILED.** Developer fixes cannot yet be accepted.
The application module cannot import, so a fresh instance cannot start.
The existing port-8000 process still returns health 200; an already-running
process does not establish that the changed source can start.

- Focused discovery tests: **11 failed, 0 passed**. Every failure is caused by
  IndentationError in backend/app/api/data_sources.py at lines 134-135: two
  consecutive discover_database_files declarations without a body between them.
- Independent controlled connection check: AccessConnection has no __enter__ or
  __exit__. The new `with AccessConnection(...)` usage raises TypeError. The
  classifier also calls get_table_names with the wrong API (an open connection
  argument is required). These must be corrected, not swallowed as unknown files.
- Further source inspection: classification passes an empty password for encrypted
  MIS, lacks COM initialization on the discovery request thread, and uses single
  marker tables rather than the retained complete shape. Recheck valid encrypted
  MIS and valid LMIS as positive controls as well as invalid/wrong-folder files.
- The new UI card exists, but its loading state measures the discovery HTTP call,
  and readiness is inferred from files in folders. It does not expose native
  worker progress, successfully published sources, or startup-load failure.
  User-visible loaded-source status remains unresolved; browser journeys were
  not executed against this unstartable candidate.

No application code, active config, accounts, services or source databases were
changed by the retest. Only the report/progress records are updated. No full UAT
pass or owner acceptance is claimed. Fix imports and connection/classification
usage first, then rerun affected native discovery/status/responsiveness journeys.
See latestRetest in the companion JSON for candidate and file hashes.

---

## Initial UAT record (candidate 44fe954)
**Date:** 30 November 2026
**Result:** FAIL - technical UAT completed; WP-04B acceptance not established
**Checks:** 23 PASS, 4 FAIL, 2 PENDING
**Owner acceptance:** Not performed or granted by these automated checks

## Candidate and isolation

- Branch: phase-04/integration; HEAD 44fe95468844fcdbf3c61d1a7fe8cedd7885870f.
- Candidate includes pre-existing working edits to windows_automation.py and
  config.toml. Their hashes and the guide hash are recorded in WP_04B_UAT_RESULTS.json.
- Actual FastAPI factory/startup/native ADO readers ran in test-owned subprocesses
  on free loopback ports, with unique private configuration, users, audit stores
  and protected input copies. The port-8000 server was not stopped or reconfigured.
- Test-only observer measured the real worker and inspected published snapshot
  metadata. No fake loading or artificial pause supplied the native results.
  Observer endpoints are not product endpoints and cannot satisfy status/UI acceptance.
- Hardware: Windows, Intel64 Family 6 Model 186, 12 logical CPUs. Observed process
  RSS was about 55.3 MiB idle and 133.8 MiB after loading (point samples, not peak RAM).
- Full individual checks, timings, source/candidate hashes, child shutdown outcomes
  and private harness identities are in WP_04B_UAT_RESULTS.json. No credentials,
  cookies or client records are included in either public report.

## Journeys

| Journey | Result | Evidence |
| --- | --- | --- |
| 1. Startup | PARTIAL / acceptance gap | Actual native pair published together with matching source hashes; no half pair observed. User-visible status/loading indicators are absent. |
| 2. Discovery and access | FAIL | Response envelope and admin/officer/guest/anonymous access passed. Classification and outside-root containment failed. |
| 3. Responsiveness | OBSERVED PASS / criterion pending | Health, login and authenticated discovery succeeded during actual cold and warm native loading. Product acceptance of the proposed criterion remains pending. |
| 4. Configuration failures/recovery | PASS | No configuration, partial configuration, missing file/folder, wrong password and corrupt private copy left app/login available and automatic state empty; restored valid configuration loaded a pair. |
| 5. Reference data | PASS for counts/Reach; integration pending | Published six-table counts total 2,128. Reach retest returned 885/719/166. Legacy calculation route rereads sources rather than consuming the startup snapshot. |

## Four failed checks requiring developer fixes

1. **Invalid nonempty Access file is listed as valid.** A private file containing
   plain non-database bytes with an .accdb extension appeared in the MIS list.
   Discovery checks extension/readability/size but not actual database shape.
2. **Wrong source folder is accepted.** A valid LMIS database copied into the MIS
   folder appeared with kind mis. Assigning kind from the folder does not establish
   MIS/LMIS classification. Preserve the retained classification rules.
3. **Outside-folder link is accepted.** A link inside the MIS folder targeting a
   file outside that configured folder appeared as valid. Verify resolved target
   containment before listing/using the file. Test target was private, never a
   production file; the test link was removed after execution.
4. **Source status/loading UI is missing.** The current frontend still exposes the
   Phase 1 login/Reach flow, without the WP-04B source status/loading indicator.
   Internal observer/log results cannot substitute for the required user controls.

Relevant implementation: backend/app/api/data_sources.py and frontend/src/main.tsx.
No application fixes were applied during UAT.

## Responsiveness observations

| Run | Native load duration | Health samples / max ms | Login samples / max ms | Discovery samples / max ms |
| --- | ---: | ---: | ---: | ---: |
| Idle baseline | n/a | 1 / 2.052 | 1 / 289.534 | 1 / 10.603 |
| First observed load | 1314.715 ms | 20 / 26.478 | 1 / 345.457 | 20 / 14.921 |
| Warm repeat | 1272.361 ms | 16 / 2.573 | 1 / 321.105 | 16 / 42.995 |

All native-run samples above overlap the observed worker load interval. The first
run is the first observed application load, not a claim of an OS cache flush.
Sample counts are small and do not establish long-duration or multi-office capacity.
The technical criterion was defined from the idle baseline before native runs;
its owner/product acceptance is pending. No universal 100 ms claim is made.

## Snapshot and reference integrity

The published snapshot had 01Client 950, Essential 12, 2Description 353,
5Receive 178, 6Issue 230 and 7Consumption 405. These six entries alone total 2,128;
additional service/metadata tables are excluded from that baseline sum.

Original and private-copy hashes remained unchanged. Both match the recorded
Phase 1 input identities. The port-8000 health result remained 200 and unchanged.
Application code, active configuration and guide hashes remained unchanged.
All owned test subprocesses stopped; no installed service was modified.

The legacy /api/data reader required PROOF_INPUT_ROOT for the isolated copies.
The initial harness omitted that setting and received source-unavailable results.
A targeted retest corrected only the test environment, then all three Reach
requests returned 200 and the expected figures. Both initial and corrected results
are retained in JSON. A successful independent reread does not prove snapshot
consumption; that remains a WP-04E integration handoff.

Initial harness proxy/observer-route setup issues were corrected before the main
run. Test observers did not change candidate application files or implementation.

## Next action

Fix the four WP-04B findings, then rerun affected discovery/status checks and
relevant startup/responsiveness regression. Record criterion disposition and obtain
independent review and owner UAT acceptance. Do not advance progress to UAT PASSED
or imply authorization to start the next work package from this report.
