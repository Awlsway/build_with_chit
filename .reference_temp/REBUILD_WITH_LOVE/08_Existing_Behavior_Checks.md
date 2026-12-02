# Step 2 - Existing behavior record

Version: 1.4  
Finalized: 24 November 2026  
Status: COMPLETE for existing-behavior documentation. Runtime verification remains limited as labelled.

## 1. Purpose, completion and reading guide

The owner clarified that this work collects what exists and how it currently
works for a new project. It is not a feature-testing campaign or a requirement
to fix the current dashboard. This revision supersedes earlier statements that
Step 2 must remain open until every feature, browser flow or native operation
passes verification.

**Step 1 lists what exists. Step 2 documents how it behaves. Both documentation
steps are now finalized at the inspected source checkpoint.** A source-described
workflow is not presented as a demonstrated runtime result. Unknowns and failures
are retained as baseline facts with clear limits, rather than completion gates.

- **Source-described:** traced to executable source or runtime resources, not
  independently demonstrated end to end.
- **Observed:** demonstrated within a stated isolated/function boundary; this
  does not establish every input, installation or intended business rule.
- **Known limitation/failure:** a source or runtime finding to carry into later
  decisions; recording it does not approve preserving a defect.
- **Unconfirmed:** evidence is absent or execution was blocked. No behavior is
  invented to fill the gap.

Use the workflow table below for inputs, actions, outputs and storage. Section 3
records limitations/decisions; sections 2 and 4-9 retain the supporting evidence,
including route/system dispositions and schema metadata. The companion
[structured record](08_Existing_Behavior_Checks.json) holds detailed source
fingerprints, observations and evidence limits. [02 - Existing heart](02_Existing_Heart.md)
provides the wider baseline; [07 - Inventory](07_Existing_Inventory.md) lists the
existing items.

The owner-approved preservation decisions remain: keep current executable KPI
calculations through the architecture work and revise them afterwards; retain
the accepted mapped-role refresh limitation. Other access/storage defects are
recorded separately, without inferred approval to reproduce them.

Existing evidence comprises 86 bounded behavior cases, two failed backup-creation
scenarios and six Access-file schema inspections. These counts describe evidence
already collected; they are not a score or gate for this documentation step.
No office/spare-PC installation was accessed during this baseline work.
No application fix, new architecture implementation or original-data change was
made. No telemetry setting change, restart or additional testing is required to
finalize this documentation; the earlier telemetry-change request is withdrawn.

Source checkpoint: 945ed94d1ca618d844cd3e70e9569a00d2e18f1a. Uncommitted delivered
updater artifacts remain separately identified by the release records.

### Existing workflows: inputs, actions, outputs and storage

| Area | Inputs / trigger | Existing actions and rules | Outputs / storage | Evidence level |
| --- | --- | --- | --- | --- |
| Startup and data loading | Configured MIS/LMIS folders and database paths; or a manually selected pair | Read the selected Access files, prepare both datasets and calculate dashboard outputs. Valid configured paths attempt loading at startup; a failed manual pair retains the previous datasets. | In-memory dashboard datasets and source/cutoff metadata; MIS/LMIS files remain read-only. | Observed for representative pairs and failure cases; other paths are source-described. |
| Clinical KPIs | MIS client/service tables, reporting period and cutoff | Apply the existing registration, earliest eligible testing, risk-group and positive-result logic. The executable calculation is the owner-approved preservation baseline even where catalog prose differs. | KPI totals, breakdowns and charts; runtime results in memory, source records unchanged. | Source-described and selected synthetic calculations observed; no full KPI correctness certification. |
| Data-quality checks | Loaded MIS/LMIS data, selected period and rule definitions | Calculate existing cross-check findings and counts; show descriptions/client-code clues and prepare audit output. | Findings, audit print data and review candidates; no edits back to Access. | Rule inventory/source traces and selected calculations/endpoints observed. |
| Targets and EDB | Existing target CSV/township mapping, achievements, semester selection and EDB CSV | Compare actuals to existing targets and EDB values using current year/semester mappings; calculate discrepancies and remaining achievement. | Comparison views, print/export data and candidate supervision findings. | Source-described; full EDB upload/rendered-output behavior not independently observed. |
| Logistics | LMIS item, receipt, issue, consumption, lot/store and reference tables | Calculate stock movements, main/sub balances, consumption average, MOS and expiry warnings; prepare SOH reports. | Logistics summaries, alerts, trends and SOH output; source Access files unchanged. | Selected engine cases, loading and print-data responses observed; rendered layout unconfirmed. |
| Client lookup and follow-up | Search/filter inputs and loaded client/service records | Look up clients/details, derive untested-client lists and NS summaries; access is subject to mapped legacy roles. | Search/status/list responses and browser views; no clinical record editing. | Selected endpoints and source-described filters; client-details matrix reached input validation only. |
| Archived registry | CSV with existing positional fields and required CCode/CName header indicators | Validate upload format, replace the separate registry CSV, map risk/result values and exclude matching active client codes when listing. | Configured inactive registry CSV and follow-up list; restart preserves uploaded synthetic registry. | Synthetic round trip, validation refusal, write failure and restart observed. |
| Supervision reviews | Current findings/target/SOH snapshots, office/month/source identity and management comments | Create/update a draft, reject stale versions, issue the review and reject later edits. Save review snapshots separately from clinical records. | Configured review JSON files/backups; four-sheet workbook and print HTML. | Draft/issue/persistence/conflict and selected export metadata observed; full visual layout unconfirmed. |
| Document repository | SOP, Guideline or Format file, title/category/description and search/page inputs | List/search documents; authorized users upload/download; admin can delete. Maintain file and metadata storage separately. | Configured document directory plus metadata.json; failed metadata write can leave an unlisted file. | Synthetic file round trip and selected failure cases observed; browser file-picker/layout not observed. |
| Accounts, sessions and roles | Login credentials, account activation, assigned roles and permission sets | Authenticate using current auth.db logic, create an in-memory session and apply permission-based or legacy mapped-role guards. Role changes refresh permissions but can leave the session legacy role stale. | SQLite users/roles/permissions/audit data; sessions expire or disappear on restart. Existing disabled-user sessions can still read data in the observed case. | Selected HTTP and function behavior observed; entire mutation/access matrix not claimed. |
| Outreach and phone management | Phone enrollment, trust/renewal/sync requests and separate Outreach records | Use separate authenticated phone contracts/storage; manage phone identity and report Outreach data by existing filters. Do not write or merge Outreach into MIS/LMIS. | Separate Outreach SQLite data, device/renewal state and reporting responses. | Source-described contracts and disabled-reporting response; live enabled phone workflows not repeated. |
| Complete backup and restore | Configured data stores, protected backup credentials and restore selection | Existing code intends encrypted grouped snapshots, verification, scheduling/retention and separate staged restore/recovery. Current inspected creation paths fail at the recorded account-hash and async-inventory defects. | Intended encrypted archive/recovery data; neither observed failure published a successful archive. Security material is excluded by source rules. | Source-described lifecycle plus two observed creation failures; successful current-code full restore unconfirmed. |
| Application shell and operations | User navigation, viewport, service/TLS configuration and update package | Switch among six browser systems and existing subviews; run via the Node/WinSW setup with separate browser/phone listeners. The updater replaces supported files in place. | Browser state, installed runtime/configuration, logs and recovery copies. | Source-described shell/lifecycle; earlier installed Issue 13/16 outcomes remain separate historical evidence. |

## 2. Evidence boundary

The first eight rows describe the 53 function/schema checks. The final row adds
the separate 20 actual-backend scenarios; it supersedes the HTTP/Access gaps only
for the explicitly exercised cases.

| Area | What executed | What this does not prove |
| --- | --- | --- |
| Clinical/LMIS | Actual TypeScript engine functions transpiled without source edits; synthetic rows; real read-only target/catalog CSVs | Full 98-indicator/60-rule independent correctness or actual Access parsing |
| Configuration | Actual configured source-directory validator with explicit synthetic settings | Actual office paths, ACLs or symlink behavior |
| Browser sessions/guards | Actual cookie, protocol, expiry, role and permission functions | Real HTTP login, SQL-backed session revocation or every endpoint's effective access |
| Permission lookup | In-memory permission map substituted at the database boundary | Existing accounts, DB activation checks or live cache invalidation |
| Supervision | Actual comment/conflict/issue transition functions with synthetic snapshots | HTTP endpoint, disk-store concurrency, print/export or visual acceptance |
| Startup auto-load | Actual extracted helper, transpiled; adapted file-existence and pair-loader calls | Successful reading/publication of real Access files or native service startup |
| Manual pair loading | Actual extracted route handler; adapted load/response/publication boundaries | Real HTTP middleware sequence, table parsing, output correctness or concurrent requests |
| SQLite | Fresh migration executed on an empty disposable account DB; read-only schema/integrity inspection | Existing office DB migration or production account preservation |
| Actual backend HTTP | Bundled source on loopback, synthetic accounts/stores, protected MIS/LMIS copies; loading, restart and selected workflows | Full API access matrix, browser rendering, Windows service/TLS, real account migration, full backup/restore |

The inspected disposable account database has 7 declared application
tables, integrity result ok, and 0 foreign-key-check errors.
No existing account records were copied. 442 tracked non-Markdown files,
including the existing tracked databases, remain byte-identical.

## 3. Known limitations and recorded decisions

| ID | Observation and evidence | Status for rebuild |
| --- | --- | --- |
| BEH-01 | Two identical registration rows for one client produce reach_pwid = 2. Catalog R.No 1 describes COUNT DISTINCT. CALC-03; metrics-clinical.ts registration loop | Owner accepted preservation of this current KPI behavior; revise after architecture |
| BEH-02 | Two eligible positive test records for one client produce pos_hiv_pwid = 2. CALC-08 | Owner accepted preservation of current calculation; revise KPI logic after architecture |
| BEH-03 | requireAuth accepts an unexpired mapped-role session when adapted DB permissions are empty; requireRole can still authorize it. AUTH-09 | Confirmed HTTP-16: disabled fresh login 401; existing session still reads clinical data (200). Separate access issue, not covered by owner role-refresh acceptance |
| BEH-04 | clearPermissionCache clears permissions but leaves the mapped legacy role unchanged. AUTH-08; auth-db.ts getUserRoles sorts role names, while login maps the first name | HTTP-15 confirmed old-session 200 and fresh-login 403 after reassignment. Owner accepts role-refresh limitation; MORE-02 also observed alphabetical mapping with multiple roles |
| BEH-05 | A custom session with view_clinical permission and mapped guest role is denied by legacy clinical role guard. AUTH-07 | Confirmed guard mismatch; define intended permission/role compatibility |
| BEH-06 | Zero consumption produces MOS 0 despite positive combined stock. LMIS-04; low-stock logic tests MOS | Preserve current calculation per owner KPI decision; review alert semantics during later KPI revision |
| BEH-07 | Complete-backup provider derives auth.db from LAN_USERS_PATH; authentication selects LAN_AUTH_DB_PATH | Custom auth path explicitly supplied to engine in BACKUP-01, but backup fails at BEH-09; provider custom-path selection remains unverified |
| BEH-08 | Shared Vitest setup changes LAN_AUTH_DB_PATH after auth-db import; several suites explicitly mutate a cwd-relative auth.db | Test-isolation/ordering concern found in source; suite was prepared only in a disposable copy |
| BEH-09 | BACKUP-01 with synthetic auth.db fails as auth_db_backup_failed. Diagnostic catch reveals ReferenceError: fileHash is not defined at engine.ts:213; no declaration/import exists | Confirmed current-source defect; no successful backup published; six dependent checks not executed. Not evidence that the earlier installed/native backup artifact failed |
| BEH-10 | MORE-11 blocks metadata.json.tmp creation: upload returns 500, one PDF remains on disk, repository lists zero documents | Confirmed non-atomic document/metadata failure behavior; no application fix made |
| BEH-11 | MORE-13 blocks the existing review .bak path: write error returns 400 and prior draft stays readable | Confirmed current error mapping and retained draft; recovery of subsequent queued writes not tested |
| BEH-12 | Legacy users.json fixture also fails backup creation: the final async inventory call lacks await/workspace, then after.files.map raises a TypeError (engine.ts:538-540) | Observed current-source creation failure; successful archive/restore behavior remains unconfirmed |

No finding was fixed in application code. KPI behavior and mapped-role refresh are explicitly accepted for preservation.
Other findings remain open and are not automatically accepted for translation. A passing characterization
of a defect must remain visibly different from an approved business expectation.

## 4. Behaviors demonstrated within the stated boundaries

- Registration-year filter, 2026 new-PWID prefix/risk rule, and selected reach duplication behavior.
- Earliest eligible HTS selection, NAP exclusion order and GF exclusion after selection.
- Eight HIV-containing Testing_for codes with a reactive result.
- CC71 failure for later HIV-testing service rows not marked as NAP retests.
- Main/sub stock transfer and consumption, average/MOS rounding, zero consumption,
  expired-lot severity and explicit negative-lot handling with fixed test date.
- Missing/relative/same-directory source configuration rejection.
- Missing/unknown/expired session denial, HTTP/TLS binding, permission OR behavior,
  legacy role denial and HTTPS cookie normalization.
- Supervision stale-version rejection, issued read-only behavior, comment snapshot
  preservation, empty-issue refusal and idempotent issue transition.
- Startup missing/partial/invalid paths, Windows case comparison, pair invocation
  and fallback after an adapted loading failure.
- Manual-pair handler keeps previous state when LMIS or serialization fails;
  successful preparation publishes both datasets and cutoff.

### Counts by check group

| Group | Passed | Failed |
| --- | --- | --- |
| clinical | 17 | 0 |
| logistics | 6 | 0 |
| loading | 6 | 0 |
| permission | 9 | 0 |
| session | 3 | 0 |
| supervision | 5 | 0 |
| startup | 7 | 0 |

## 5. Individual checks

| ID | Group | Characterized behavior | Final result |
| --- | --- | --- | --- |
| CALC-01 | clinical | Empty inputs produce zero reach and 60 rule outputs | passed |
| CALC-02 | clinical | Reach excludes a registration outside 2026 | passed |
| CALC-03 | clinical | Current reach implementation counts duplicate registration rows | passed |
| CALC-04 | clinical | New PWID reach uses 2026 prefix and PWID risk | passed |
| CALC-05 | clinical | HTS chooses earliest eligible service per client | passed |
| CALC-06 | clinical | NAP retest excluded before earliest eligible HTS selection | passed |
| CALC-07 | clinical | GF retest exclusion is applied after selecting earliest HTS | passed |
| CALC-HIV-1 | clinical | HIV-containing test code 1 counts reactive result | passed |
| CALC-HIV-3 | clinical | HIV-containing test code 3 counts reactive result | passed |
| CALC-HIV-5 | clinical | HIV-containing test code 5 counts reactive result | passed |
| CALC-HIV-7 | clinical | HIV-containing test code 7 counts reactive result | passed |
| CALC-HIV-12 | clinical | HIV-containing test code 12 counts reactive result | passed |
| CALC-HIV-15 | clinical | HIV-containing test code 15 counts reactive result | passed |
| CALC-HIV-16 | clinical | HIV-containing test code 16 counts reactive result | passed |
| CALC-HIV-18 | clinical | HIV-containing test code 18 counts reactive result | passed |
| CALC-08 | clinical | Current positive KPI counts repeated eligible test rows | passed |
| CALC-09 | clinical | CC71 flags later HIV service not marked as NAP retest | passed |
| LMIS-01 | logistics | Empty source has no stock items | passed |
| CONF-01 | loading | Missing source folder settings rejected | passed |
| CONF-02 | loading | Same MIS/LMIS folder rejected | passed |
| CONF-03 | loading | Relative source folder rejected | passed |
| AUTH-01 | permission | Missing cookie rejected with 401 | passed |
| AUTH-02 | permission | Unknown session rejected with 401 | passed |
| AUTH-03 | permission | Expired session rejected and deleted | passed |
| AUTH-04 | permission | HTTP session rejected on TLS socket | passed |
| AUTH-05 | permission | Role guard rejects assistant from admin/officer route | passed |
| AUTH-06 | permission | Permission guard accepts ANY listed permission | passed |
| AUTH-07 | permission | Permission grant does not override separate legacy role guard | passed |
| AUTH-08 | permission | Clearing permission cache does not update mapped session role | passed |
| AUTH-09 | permission | Empty permission lookup does not itself invalidate a legacy session | passed |
| COOKIE-01 | session | Proxy header does not turn plain socket into HTTPS | passed |
| COOKIE-02 | session | HTTPS cookie uses __Host name and secure/httpOnly flags | passed |
| COOKIE-03 | session | HTTPS normalization uses host-prefixed cookie, not legacy HTTP token | passed |
| LMIS-02 | logistics | Sub-store transfer retains combined stock except consumption | passed |
| LMIS-03 | logistics | Consumption average and MOS use six months and decimal rounding | passed |
| LMIS-04 | logistics | Zero consumption yields MOS zero | passed |
| LMIS-05 | logistics | Expired lot produces critical expiry warning at fixed reference date | passed |
| LMIS-06 | logistics | Negative lot included only with includeNegativeLots option | passed |
| FLOW-01 | supervision | Stale draft version rejected | passed |
| FLOW-02 | supervision | Issued review cannot be edited | passed |
| FLOW-03 | supervision | Comment update preserves item snapshot | passed |
| FLOW-04 | supervision | Issuing an empty review rejected | passed |
| FLOW-05 | supervision | Issue records actor and is idempotent once issued | passed |
| AUTO-01 | startup | No paths leaves automatic loading disabled | passed |
| AUTO-02 | startup | Partial settings do not load half a pair | passed |
| AUTO-03 | startup | Valid configured pair invokes shared pair loader | passed |
| AUTO-04 | startup | Windows case differences accepted | passed |
| AUTO-05 | startup | Wrong source folder rejected before pair loading | passed |
| AUTO-06 | startup | Missing file prevents pair loading | passed |
| AUTO-07 | startup | Load exception caught with fallback diagnostic | passed |
| PAIR-01 | loading | LMIS failure preserves previous MIS/LMIS and cutoff | passed |
| PAIR-02 | loading | Serialization failure preserves previous pair | passed |
| PAIR-03 | loading | Prepared pair published together on successful handler | passed |

## 6. Supporting observations and unconfirmed behavior

| Scenario group | Confirmed behavior |
| --- | --- |
| HTTP-01 to 04 | First-admin setup, repeated-setup refusal, anonymous denial and wrong-password refusal |
| HTTP-05 to 10 | Both Access copies auto-load; preset roles/permissions; supervisor/guest access; incomplete/failed pair preserves prior data; valid manual reload |
| HTTP-11 to 14 | Audit/SOH print-data responses; synthetic document upload/download/delete; review stale-write refusal, issue/read-only transition, XLSX ZIP and print HTML generation |
| HTTP-15 to 17 | Role reassignment and disabled-session observations; backup unconfigured status and disabled Outreach response |
| HTTP-18 to 20 | Restart invalidates old sessions, reloads sources and preserves synthetic accounts/issued review/deletion metadata; invalid startup pair allows login and manual recovery |

HTTP-16 is a characterization pass: it records existing-session access after
disablement. It must not be described as successful revocation. HTTP-14 checks
the export container and response type, not workbook contents or rendered layout.
HTTP-17 does not exercise backup creation or restore.

The following remain **unconfirmed runtime behavior**, not unfinished Step 2
documentation tasks:

- Full regression results, all API mutations/access combinations and visual
  browser behavior; the attempted runner/browser path was blocked.
- Successful backup/restore with the inspected current source and complete
  custom account-path handling; observed creation failures are recorded above.
- Enabled phone/device interactions, Windows service/TLS behavior and every
  print/export layout on a deployed installation; earlier native outcomes have
  their own artifact-specific scope.
- Independent correctness of every KPI/target/EDB/stock rule. KPI revision is
  explicitly deferred by the owner until after the new architecture.

The evidence is sufficient to describe the baseline and its known limits. These
unknowns must remain labelled in the new project's requirements/reference work;
they must not be silently upgraded to verified behavior. Any future fix or
expanded testing is separate work, not a prerequisite for this record's closure.

## 7. Execution records and harness corrections

The disposable workspace and logs are under the current scratch behavior-check
directory, recorded by scratch/behavior-current.json. It contains the copied
source, fresh synthetic DB, context, blocked empty runner log and pure results.
No root environment file or existing accounts were copied.

An intermediate expanded run reported seven helper-extraction syntax errors and
one incorrectly constructed negative-lot expectation. The helper was transpiled
and the fixture corrected: transfer alone does not reduce combined stock;
consumption above receipts creates a negative lot. The intermediate output is
retained as pure-attempt-2.json. Final 53/0 results follow those harness fixes;
no production-code change was made and those eight were not application defects.

### Direct HTTP run and preservation check, 23 November

The current result location is recorded by scratch/integration-current.json.
The final run is 20 passed / 0 failed. An earlier HTTP-19 harness error used the
wrong users-response shape; it was corrected to data.users, then all scenarios
were rerun with fresh stores. The earlier copy filter also omitted two source
files whose names start with data; the disposable copy was repaired and all 93
application hashes verified before execution. Neither was an application defect.

All 442 original tracked non-Markdown files match their pre-check hashes.
No original accounts, documents, reviews, phone state, services or keys were
changed. Access files were copied locally for parsing; clinical rows, account
passwords and full HTTP payloads are excluded from this report. Synthetic runtime
processes were stopped at the end.

## 8. Continuation on 24 November

| Cases | Evidence | Boundary |
| --- | --- | --- |
| MORE-01 | 102 HTTP GET observations: anonymous plus five presets across 17 paths | One scenario, not 102 separate test passes; client-details input was incomplete (400 after role guard); no full mutation matrix |
| MORE-02 to 05 | Multiple-role alphabetical legacy mapping; custom permission vs legacy guard; permission removal clears cache; malformed/system-role changes refused | Selected scenarios, not intended-role design approval |
| MORE-06 to 09 | Synthetic archived CSV mappings, invalid upload refusal, obstructed write failure, restart persistence | Original registry untouched; no real client identities in report |
| MORE-10 to 11 | Empty-title refusal; metadata-write failure leaves an orphan PDF | Characterization includes a confirmed limitation |
| MORE-12 | Four workbook sheet names, XML/HTML escaping and synthetic office/comment metadata | No rendered layout or full clinical values comparison |
| MORE-13 | Obstructed review backup write returns 400; previous draft retained | Corrected single-case rerun; later queued-write recovery not exercised |
| BACKUP-01 | Backup including synthetic auth.db fails before successful archive publication | Actual archive/account code; ACL/admin/service boundaries adapted; six dependent checks not run |

The final additional HTTP cases are 13 passed / 0 failed after a harness correction.
An earlier write-failure fixture removed the review directory, which prevented
reading the draft (404) rather than reaching the write. The corrected fixture
blocks only the .bak path. The route intentionally maps its caught I/O errors to
400, so the initial expected 500 was a harness mismatch, not a hidden success.

The backup failure was reproduced with the current unmodified engine, empty
synthetic Outreach storage and an isolated synthetic account database. A separate
diagnostic run only exposed the caught exception in the generated test bundle:
fileHash is not defined. No replacement implementation was inserted. No installed
service, actual office backup or original account database was accessed.

All 442 original tracked non-Markdown files still match their pre-check hashes.
All temporary backend processes were stopped. Per-case results, read-response
matrix, raw/corrected evidence paths and the failed backup diagnostic are in the
structured companion report. Existing KPI-preservation decisions remain in force.

## 9. Remaining coverage assessment, 24 November

### Access schema evidence

All six workspace Access files were copied locally and opened using existing runtime
settings. Only table/column metadata was inspected; no row-value read was requested
and no password was recorded. Declared row counts are metadata, not validation
that every record is sound. Original hashes remain unchanged.

| Pair | MIS tables / columns | LMIS tables / columns | Scope |
| --- | --- | --- | --- |
| MY6 / LMY6 | 66 / 483 | 15 / 92 | Workspace copies |
| PB6 / LPB6 | 66 / 483 | 15 / 92 | Workspace copies |
| TM6 / LTM6 | 66 / 483 | 15 / 92 | Workspace copies |

Detailed columns/types/nullability are in the structured companion report. Matching
counts alone do not establish identical schemas or office deployment equivalence.

### Second backup failure

A separate synthetic legacy users.json fixture, with no auth.db, reaches another
existing creation failure. The final inventory call at engine.ts:538 omits both
await and the workspace argument after inventory became asynchronous. The code
then reads after.files.map, producing a TypeError and creation_failed. This is
separate from the undefined fileHash failure in the current-account case. No
successful archive is published; downstream restore checks remain unexecuted.
The diagnostic run exposed the caught exception in a generated bundle; it did
not replace functions or fix source.

### Browser block and environment investigation

An isolated production frontend/backend startup was attempted, but automatic
approval review rejected an unapproved HTTPS telemetry connection to
dc.services.visualstudio.com. No browser workflow is counted as passed. The
temporary loopback listener was absent at the subsequent cleanup probe.

The execution host runs PowerShell 7.6.9 without its startup telemetry opt-out.
Its Application Insights assembly contains the blocked hostname; its automation
assembly contains the opt-out setting. Microsoft documents PowerShell startup
telemetry and requires POWERSHELL_TELEMETRY_OPTOUT to be set before process startup:
[official telemetry documentation](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_telemetry).
This supports PowerShell as a likely source, not proof of the rejected packet's
origin or payload. A process-only preflight could not use an alternative shell
because this environment supports only PowerShell. No blocked command was
retried after that limitation. The earlier user-level opt-out/restart request
is withdrawn following the owner's scope clarification. No persistent Windows
setting was changed or is required for this documentation.

### Coverage by browser system

| Existing system | Evidence collected | Still unverified |
| --- | --- | --- |
| clinical | Function calculations and /data + print-data endpoints executed; KPI/cross-check/target/EDB screens inspected in source. | Rendered charts/filters, EDB upload success and visual exports |
| logistics | LMIS calculations, automatic/manual load and SOH print-data executed. | Rendered stock/expiry/mobile tabs and visual print layout |
| client-search | Selected search/status endpoints; synthetic archived registry upload/read/restart/failed write executed. | Rendered lookup/detail and all filter/sort combinations |
| repository | Synthetic upload/list/download/delete and failure paths executed. | Rendered search/pagination/file-picker and downloads through browser |
| phones | Source contracts/routes inventoried; earlier installed-PC passes remain separate. | Live pairing/trust/renewal/sync and Android behavior not repeated |
| outreach | Disabled configuration response executed; persistence/route contracts inventoried. | Enabled phone reporting/sync UI and full operational API behavior |

### Route-by-route coverage

Every Step 1 registration has a disposition below. Source-only entries are
explicit gaps, not passes. Case links identify selected observations only.
The 102-response GET matrix is one scenario, not 102 independent functional
approvals. Global authentication, setup exemptions, backup gates and mounted
router guards apply in addition to each route's local middleware.

| Surface | Method / path | Source | Runtime evidence |
| --- | --- | --- | --- |
| browser | GET /favicon.ico | server.ts:27 | Source only; not executed |
| browser | GET * | server.ts:80 | Source only; not executed |
| browser | GET /api/lan-backups/status | server/lan-backup/router.ts:9 | HTTP-17, MORE-01 |
| browser | POST /api/lan-backups | server/lan-backup/router.ts:10 | Source only; not executed |
| browser | GET /api/outreach/report/months | server/outreach/browser-router.ts:52 | HTTP-17, MORE-01: disabled configuration only |
| browser | GET /api/outreach/report/options | server/outreach/browser-router.ts:62 | Source only; not executed |
| browser | GET /api/outreach/report/summary | server/outreach/browser-router.ts:76 | Source only; not executed |
| browser | GET /api/outreach/report/records | server/outreach/browser-router.ts:89 | Source only; not executed |
| browser | GET /api/outreach/certificate-renewals/readiness | server/outreach/browser-router.ts:117 | Source only; not executed |
| browser | POST /api/outreach/certificate-renewals/devices/:deviceId/grants | server/outreach/browser-router.ts:129 | Source only; not executed |
| browser | GET /api/outreach/certificate-renewals/grants/:grantId | server/outreach/browser-router.ts:148 | Source only; not executed |
| browser | POST /api/outreach/certificate-renewals/grants/:grantId/cancel | server/outreach/browser-router.ts:157 | Source only; not executed |
| browser | POST /api/outreach/pairing-codes | server/outreach/browser-router.ts:176 | Source only; not executed |
| browser | GET /api/outreach/devices | server/outreach/browser-router.ts:187 | Source only; not executed |
| browser | POST /api/outreach/pairing-codes/:id/cancel | server/outreach/browser-router.ts:193 | Source only; not executed |
| browser | GET /api/outreach/pairing-codes/:id | server/outreach/browser-router.ts:207 | Source only; not executed |
| browser | POST /api/outreach/pairing-codes/:id/regenerate | server/outreach/browser-router.ts:215 | Source only; not executed |
| browser | POST /api/outreach/devices/:id/revoke | server/outreach/browser-router.ts:231 | Source only; not executed |
| browser | POST /api/outreach/devices/:id/retire | server/outreach/browser-router.ts:231 | Source only; not executed |
| browser | GET /api/outreach/audit | server/outreach/browser-router.ts:258 | Source only; not executed |
| browser | GET /api/outreach/status | server/outreach/browser-router.ts:268 | Source only; not executed |
| browser | GET /api/outreach/backups/status | server/outreach/browser-router.ts:278 | Source only; not executed |
| browser | POST /api/outreach/backups | server/outreach/browser-router.ts:288 | Source only; not executed |
| device | POST /api/v1/certificate-trust | server/outreach/device-app.ts:60 | Source only; not executed |
| device | POST /api/v1/certificate-renewals/claim | server/outreach/device-app.ts:83 | Source only; not executed |
| device | POST /api/v1/certificate-renewals/confirm | server/outreach/device-app.ts:99 | Source only; not executed |
| device | GET /api/v1/health | server/outreach/device-app.ts:120 | Source only; not executed |
| device | POST /api/v1/pairing/requests | server/outreach/device-app.ts:138 | Source only; not executed |
| device | POST /api/v1/sync/batches | server/outreach/device-app.ts:172 | Source only; not executed |
| device | GET /api/v1/sync/status | server/outreach/device-app.ts:204 | Source only; not executed |
| browser | GET /api/data | server/routes.ts:1001 | HTTP-02, HTTP-05, HTTP-18, MORE-01 |
| browser | GET /api/audit-print-data | server/routes.ts:1012 | HTTP-11 |
| browser | GET /api/soh-print-data | server/routes.ts:1030 | HTTP-11 |
| browser | GET /api/client-search | server/routes.ts:1047 | MORE-01, MORE-02 |
| browser | GET /api/client-details | server/routes.ts:1068 | MORE-01: input validation response only |
| browser | GET /api/ns-status | server/routes.ts:1092 | MORE-01 |
| browser | GET /api/untested-clients | server/routes.ts:1145 | MORE-01 |
| browser | GET /api/inactive-clients | server/routes.ts:1194 | MORE-06, MORE-09 |
| browser | POST /api/upload-inactive-clients | server/routes.ts:1261 | MORE-06, MORE-07, MORE-08 |
| browser | POST /api/reload | server/routes.ts:1297 | Source only; not executed |
| browser | POST /api/reset | server/routes.ts:1302 | Source only; not executed |
| browser | POST /api/upload | server/routes.ts:1312 | Source only; not executed |
| browser | GET /api/lmis-data | server/routes.ts:1377 | HTTP-05, HTTP-18, MORE-01 |
| browser | GET /api/data-sources | server/routes.ts:1388 | MORE-01 |
| browser | GET /api/coverage-cutoff | server/routes.ts:1396 | MORE-01 |
| browser | POST /api/coverage-cutoff | server/routes.ts:1410 | Source only; not executed |
| browser | POST /api/data-sources/load-pair | server/routes.ts:1434 | HTTP-08, HTTP-09, HTTP-10, HTTP-20 |
| browser | POST /api/data-sources/load | server/routes.ts:1470 | Source only; not executed |
| browser | GET /api/supervision-reviews | server/routes.ts:1544 | MORE-01 |
| browser | GET /api/supervision-reviews/:id | server/routes.ts:1555 | HTTP-19, MORE-13 |
| browser | POST /api/supervision-reviews | server/routes.ts:1567 | HTTP-13, MORE-12 |
| browser | PUT /api/supervision-reviews/:id | server/routes.ts:1598 | HTTP-13, HTTP-14, MORE-12, MORE-13 |
| browser | POST /api/supervision-reviews/:id/issue | server/routes.ts:1611 | HTTP-14 |
| browser | GET /api/supervision-reviews/:id/export.xlsx | server/routes.ts:1623 | HTTP-14, MORE-12 |
| browser | GET /api/supervision-reviews/:id/print | server/routes.ts:1639 | HTTP-14, MORE-12 |
| browser | GET /api/export/pilot-review.xlsx | server/routes.ts:1653 | Source only; not executed |
| browser | POST /api/upload-lmis | server/routes.ts:1682 | Source only; not executed |
| browser | POST /api/edb-verify | server/routes.ts:1764 | Source only; not executed |
| browser | GET /api/repository | server/routes.ts:1831 | HTTP-12, HTTP-19, MORE-11 |
| browser | POST /api/repository/upload | server/routes.ts:1868 | HTTP-12, MORE-10, MORE-11 |
| browser | GET /api/repository/download/:id | server/routes.ts:1931 | HTTP-12 |
| browser | DELETE /api/repository/docs/:id | server/routes.ts:1960 | HTTP-12 |
| browser | GET /api/setup-status | server/routes.ts:2016 | HTTP-01 |
| browser | GET /api/me | server/routes.ts:2022 | Source only; not executed |
| browser | POST /api/setup-first-admin | server/routes.ts:2031 | HTTP-03 |
| browser | POST /api/login | server/routes.ts:2096 | HTTP-04, HTTP-07, HTTP-18 |
| browser | POST /api/logout | server/routes.ts:2200 | Source only; not executed |
| browser | GET /api/users | server/routes.ts:2210 | HTTP-19, MORE-01 |
| browser | POST /api/users | server/routes.ts:2227 | HTTP-07, MORE-02, MORE-03 |
| browser | PUT /api/users/:username | server/routes.ts:2277 | HTTP-16 |
| browser | DELETE /api/users/:username | server/routes.ts:2332 | Source only; not executed |
| browser | GET /api/roles | server/routes/role-permission.ts:44 | HTTP-06, MORE-03, MORE-04 |
| browser | GET /api/roles/:id | server/routes/role-permission.ts:82 | Source only; not executed |
| browser | POST /api/roles | server/routes/role-permission.ts:148 | MORE-03, MORE-05 |
| browser | PUT /api/roles/:id | server/routes/role-permission.ts:214 | Source only; not executed |
| browser | DELETE /api/roles/:id | server/routes/role-permission.ts:282 | Source only; not executed |
| browser | GET /api/permissions | server/routes/role-permission.ts:324 | HTTP-06, MORE-01 |
| browser | PUT /api/roles/:id/permissions | server/routes/role-permission.ts:348 | MORE-04, MORE-05 |
| browser | GET /api/users/:id | server/routes/role-permission.ts:409 | Source only; not executed |
| browser | PUT /api/users/:id/roles | server/routes/role-permission.ts:468 | HTTP-15 |
| browser | GET /api/audit-log | server/routes/role-permission.ts:558 | MORE-01 |

### Meaning of completion

Step 2 is **complete as a documentation deliverable**: current workflows,
calculations, permissions, inputs/outputs, stores, limitations and evidence gaps
are recorded. This is distinct from full runtime verification, release/native
acceptance or approval of every current behavior.

Next in the agreed sequence is Step 3: capture representative reference outputs,
screenshots/exports and formats for the new project. Use current executable KPI
behavior, keep the evidence labels and known deviations visible, and identify
unavailable references without inventing them. Recording references does not
authorize an application fix or architecture implementation.

Reference work must identify its source and preserve the owner's decision to defer KPI revisions.
