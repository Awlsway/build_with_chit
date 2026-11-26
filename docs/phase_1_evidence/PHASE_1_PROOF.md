# Phase 1 proof definition (before implementation)

Final disposition, 26 November: Phase 1 closed with owner-approved exceptions;
see PHASE_1_CLOSURE.md. Clean-Windows testing is deferred, not passed, and the
owner accepts continuing development with the ADO/ACE service-support limitation.
Phase 2 may proceed under this exception decision. Original proof conditions and
results below remain historical evidence; no failed test is relabelled passed.

26 November scope reconciliation: use the current section of PHASE_1_PROGRESS.md
for completed evidence and the remaining sequence against 04. Native coexistence
service/HTTPS/ACL/lifecycle checks now have results; do not repeat completed stages
below. Clean-Windows/prerequisite evidence and final decision remain open. The
additional before-first-logon condition from the supporting service plan remains
unpassed and awaits explicit review; it is not silently removed or marked passed.
Selected device fixtures remain the phone-proof scope; no live-phone work is added.

## Current execution plan — owner approved 25 November 2026

Keep React -> FastAPI -> Python services -> repository adapters. The candidate
Access connection is Python ADO with Microsoft.ACE.OLEDB.16.0. The earlier Node
helper is inactive historical experiment, not an automatic fallback or chosen
runtime. Investigation steps 1–3 are complete; native ADO/DAO counts succeeded.

Execute in this order, recording results and stopping on failed critical gates:

1. Read the complete selected tables/rows through a bounded isolated Python ADO
   worker, Mode=adModeRead, with unchanged file hashes on success/failure. Retain
   dates, nulls, booleans, text and numeric precision explicitly. No Access UI,
   macros, conversion, source writes, credential arguments or secret logging.
2. Compare every selected table/field/value with read-only reference parsing,
   preserving duplicates; separately compare all three reach periods and their
   breakdowns with the old executable. Include wrong-password/missing-source
   failures, selected conversion edges and authenticated API access.
3. Connect the retained card using only the ADO candidate; visibly identify its
   proof status. Verify real pair -> Python service -> API -> UI and source-error
   recovery with fresh isolated accounts. Existing phone contract tests remain.
4. Prepare a reproducible pinned Python/frontend candidate and prerequisite
   manifest. Prove it runs independently of the development/reference folders;
   exclude datasets, secrets and test accounts from distributable artifacts.
5. First run the guided interactive coexistence test on DESKTOP-D0MOCER, keeping
   its existing dashboard installed and using protected copies/fresh test stores.
   All seven owner-shared preflight checks and 20 interactive checks passed,
   including encrypted reads on ACE 16.0.5320.1000. The owner confirmed 2026
   Reach 1,123 / 719 / 404 matches. This does not replace clean-target evidence.
   Follow deployment/SERVICE_HTTPS_TEST_PLAN.md for the remaining native work.
   Agree an isolated clean Windows target before native service/trust changes.
   Use a distinct proof identity/paths/certificates and the WinSW baseline. Test
   service-account source access, trusted HTTPS, startup/stop/restart/recovery
   and offline prerequisites. Do not touch the old dashboard or its listeners.
6. Record a phase completion/proceed/adjust decision only after critical proofs
   have evidence. ADO success on this PC is not native deployment acceptance.

Microsoft's ACE service-account/server-side usage caution remains a material
open deployment question. Technical service success alone cannot erase that
vendor support limitation. Resolve/document the supported operating profile
before final technology adoption or Phase 2; no blanket production suitability
or Phase 1 completion is implied by owner approval to continue the candidate.

The original slice contracts below remain in force. Historical Node-helper
experiment notes describe prior work only and are superseded by this plan.

Selected calculation: Prevention Reach, reach_pwid, including demographic
breakdowns. Retained surface: Prevention Reach card in ClinicalKPITab.tsx.
Extract only this card into a minimal shell; other modules are visibly unavailable.
No complete Performance Overview or full dashboard parity claim.

Inputs: protected MIS 01Client rows (CCode, RDate, Risk1, Genders, Age, SPoint),
reporting period and explicit 2026 baseline. Read the corresponding LMIS pair's
Essential, 2Description, 5Receive, 6Issue, 7Consumption table schemas/types.
Use isolated copies; hashes before/after must match. Do not publish raw rows.

Expected behavior: iterate registration rows in the selected date range; resolve
risk/demographics using the LAST client row indexed by a nonempty CCode, exactly
as the current executable does. Duplicate registration rows remain counted.
Unknown/missing-client demographics retain the old fallback. Do not substitute
COUNT DISTINCT. Test annual, first/second half, duplicate and missing-code cases.
Only the selected KPI is returned; unfinished outputs must not be fabricated.
Target display is unavailable until matching target data is implemented; no
invented target or achievement percentage is returned.

API: GET /api/data?period=annual|jan-jun|jul-dec returns {kpis:[selected KPI],
reportingYear,period,source}; KPI retains camelCase breakdown fields.
Missing pair: 503 with diagnostic code; malformed period: 422. Backend enforces
authenticated access (401) and proof view_clinical capability (403).
Fresh proof admin/officer may read; guest may not. This selected proof policy
does not settle all Phase 3 legacy/custom-role questions.

Security: bcrypt fresh account hashes, UTF-8 length <=72 bytes (reject overflow,
never silently truncate), Unicode verification, wrong password rejection;
HttpOnly same-origin cookies, 15-minute sessions bound to transport, logout and
restart invalidation. HTTPS cookies Secure; synthetic loopback HTTP only.
No browser cookie may authorize device routes. No JWT or demo account import.

Selected device scope: accepted v1 health and sync-status responses, with fixed
fixture clock/IDs only in tests, real isolated SQLite device status and SHA-256
Bearer credential verifiers. Invalid credential returns the old 401 envelope;
revoked/retired return 403. Full pairing/ingestion/renewal remain unavailable.
Do not start a device listener here; native QR compatibility requires isolated 3443.

Pass criteria: matching selected KPI and breakdown objects against the executable
TypeScript engine; protected pair reads with unchanged hashes; authenticated
real API result rendered by retained card; allowed/denied security cases; selected
device fixture compatibility; native packaged service/HTTPS lifecycle evidence.
Record developer/fixture/native scopes separately, pins and timing/memory.
Failed critical proof blocks Phase 1 completion and Phase 2 proceed decision.

## Explicit alternative-reader experiment

After the owner demonstrated the exact MY6 copy opens read-only in Access,
evaluate a narrow Node/mdb-reader subprocess adapter behind the Python repository
boundary. This is not a switch of API/service/UI languages and is not a final
adapter selection. It retains a Node runtime dependency and needs reviewed
packaging/licensing/native-service evidence before adoption.

Before implementing: the helper must read only protected private copies, accept
configuration/credentials over stdin (no passwords in arguments/logs), return
only the six MIS fields needed by reach plus LMIS schema/count/hash evidence,
and never write Access files. Guard allowed tables/paths and bound execution.
Python owns calculations; FastAPI still enforces browser access. Select the
experiment explicitly, never as an automatic fallback after a driver error.
Compare all three reporting periods against the old executable. Display the
experimental adapter identity honestly in the proof screen.
