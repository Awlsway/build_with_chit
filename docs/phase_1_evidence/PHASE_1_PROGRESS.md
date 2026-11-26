# Phase 1 progress

## Current status - owner closure on 26 November 2026

**PHASE 1 CLOSED WITH OWNER-APPROVED EXCEPTIONS. Phase 2 may proceed.**

Decision: [PHASE_1_CLOSURE.md](PHASE_1_CLOSURE.md). This current status supersedes
the earlier IN PROGRESS/HOLD/pending-decision descriptions below.

- Owner deferred the clean-installation test; it is not passed and remains required
  before deployment approval.
- Owner accepts continuing development with the tested ADO/ACE reader despite
  the recorded Microsoft service-support limitation. Four layers and implemented
  reader are retained; no desktop-reader/DAO/Node replacement is selected.
- Native technical successes remain valid in their tested coexistence scope.
  Before-first-logon timing remains unproved; original failed reports are unchanged.
- Driver supply, exact license/Office compatibility and offline clean installation
  remain deployment obligations, not facts manufactured by closing this phase.
- No production approval, new test, system change or Phase 2 implementation occurred
  in this closure update. No test or manifest JSON was rewritten as a pass.

The owner acceptance closes the development gate by explicit exception to 04,
not by claiming all original acceptance conditions passed. Refer to the closure
record for carried obligations and the bounded handoff to Phase 2.

## Evidence review before closure (historical status and recommendations)

## Current Phase 1 status - reconciled with 04 on 26 November 2026

**IN PROGRESS. Working example demonstrated; Windows/prerequisite acceptance and
final feasibility decision are open. No Phase 2 authorization or architecture change.**

This section supersedes the dated progress entries below. Authority: Phase 1 of
D:\LAN\docs\REBUILD_WITH_LOVE\04_Migration_Roadmap.md and section 9 of 03.
Neither reference file was modified. Follow the roadmap, not an accumulating list
of supporting experiments. Owner has requested no further reboot-test loop.

| Requirement in 04 | Evidence and result | Remaining Phase 1 work |
| --- | --- | --- |
| Preparation and isolated example | Separate D:\LAN2 layers; protected copies/fresh stores; selected Prevention Reach card/API and cases defined in PHASE_1_PROOF.md | No additional product scope |
| Data access | ADO candidate reads six selected tables/types; 2,128 rows match reference multisets; hashes unchanged; spare-PC encrypted reads passed under dedicated standard service SID | Driver/prerequisite installation, licensing/distribution and operating-profile review remain open |
| Service logic | All selected periods/breakdowns match old executable for reference pair (885 / 719 / 166); owner confirms spare-PC headline figures (1,123 / 719 / 404) | No full-KPI rewrite or new calculation tests requested |
| API | Selected real ADO/service/API responses, source errors and authorization verified | No full API/module implementation in this phase |
| Screen | Retained React Reach card connected to real API; owner browser/card/period checks passed | No full dashboard or responsive-UI acceptance claim |
| Basic security | Fresh bcrypt accounts; Unicode/72-byte boundaries and session/401/403 cases checked; native HTTPS cookies and unintended-user ACL denial passed | Full identity administration belongs to Phase 3 |
| Windows operation | Packaged WinSW 2.12.0 candidate runs under standard account; trusted browser HTTPS, protected paths, clean SCM shutdown/restart and own-process recovery passed on coexistence PC; reported post-boot instance reads sources and serves API correctly | Isolated clean-Windows/offline prerequisite proof and candidate review still required; exact logon ordering remains unproved |
| Phone contracts | Selected v1 health/status and separate device authentication fixtures passed | No live-phone claim. 04 explicitly distinguishes fixture proof from live compatibility; no new phone listener, pairing/sync module or live-phone test is added here |
| Deliverables and decision | Runnable slice, version pins/manifests, source/build identities and expected/actual records exist | Consolidate prerequisite/support constraints and measurements; then reviewed proceed/adjust decision after required gaps close |

### Reboot timing: requirement versus supporting test

04 requires native startup/shutdown/restart/recovery. It does not prescribe
Security event 4624, a sign-in-screen waiting period, or starting before the first
interactive logon event. 03 section 9 likewise does not prescribe that ordering.
The stricter before-login requirement was added in deployment/SERVICE_HTTPS_TEST_PLAN.md
stage 6, then implemented by the reboot harness. Its failed result remains failed;
this reconciliation does not rewrite reports or mark the recorded test passed.

Latest REBOOT_CHECK_BUNDLE.json (run a1a56105d778439cac790809dfc4b1e4) establishes
fresh native/browser exports and matching live/recorded boot time. It rules out
stale JSON as the explanation of THAT attempt. Early-failure stale-file behavior
remains a real general reporting defect, not the observed cause. Owner confirms
the requested restart procedure; the persistent timestamp mismatch is unresolved.
No further owner restart, installation, report deletion or diagnostic run is
requested while completing this roadmap review. Preserve the existing service,
certificate, reports and successful evidence. Cleanup is a separate owned action.

Reviewed owner bundle SHA256:
0ef0816d68a3d56eeba8806fbe3fc65c20f43ad546db507d3023e8c86d0ec7b4.
Persistent runtime SHA256:
3d06776604aa646e61cf1c04878a45a0eaef66244d3eacb9568165bf59ed7509.

Proposed disposition for the final review: evaluate startup independence and native
lifecycle under 04; do not turn one particular logon timestamp heuristic into an
indefinite new workstream. Since the stricter condition was recorded in our test
plan, any acceptance/disposition change must be explicit in the reviewed decision.
It is not silently waived by this document or by a launcher.

### Basic timing and memory already observed

The reviewed native install report records startup encrypted reads of 0.734 seconds
and 0.469 seconds after recovery, with service process working set about 54 MiB
and peak about 56 MiB. Request timings were mostly 0.468-0.500 seconds, with one
14.875-second outlier. The fresh recorded reboot check reports 0.953-second startup
read and 0.672 / 0.484 / 0.469-second requests. These are small-slice observations;
the outlier remains visible, worker/whole-machine capacity and throughput are not
established. No load test or performance guarantee is added to Phase 1.

### Bounded completion sequence

26 November prerequisite/support research is completed in
ACCESS_PREREQUISITE_SUPPORT_REVIEW.md. Result: reading works; direct ACE service
operation cannot be endorsed as Microsoft-supported from reviewed documentation.
The 2016 redistributable is out of support; official Microsoft 365 Access Runtime
x64 is a prerequisite candidate subject to Office compatibility, exact package
terms, provider verification and offline installation proof. No installer payload
was supplied and no deployment profile was approved. Next is an explicit reader
operating-profile decision, not another reboot loop or a silent architecture change.

1. Developer work: reconcile native prerequisites, version/installer/license and
   ACE operating-profile constraints into the Phase 1 technology decision. Keep
   React -> FastAPI -> Python services -> repositories; no replacement selected.
2. Agree an actually isolated clean Windows target and the exact existing proof
   to run once there. DESKTOP-D0MOCER has the old dashboard and is coexistence
   evidence. Do not uninstall it or create a VM/change Windows without an agreed
   target. Prepare the required prerequisite assets before asking for this run.
3. Perform the remaining required native proof on that target, reusing valid
   earlier evidence. Repeat only affected failures, not all successful tests.
4. Review explicit failures/limits (including the added timing condition), driver
   operating constraints and clean-target results; record proceed/adjust decision.

No percentage or completion date is inferred. Full roles, KPI coverage, feature
modules, live phones, operational backup and full installer/rollout belong to the
later phases in 04. This review changed documentation only; no tests, runtime build,
service changes or new owner test package were performed.

## Dated evidence history (superseded status summaries)

## 26 November native results and focused investigation

Reporting investigation: native early-elevation/helper failures can leave an older
named JSON; current reports lack run ID/time/path, while the boot query itself is
live. This does not establish the cause of the owner's repeat timestamp. Added
reporting-only wrapper with preserved previous reports, live boot comparison,
freshness checks and one uniquely identified combined bundle. Focused PowerShell
fixtures passed; owner execution pending. No installed executable/acceptance-gate
changes, reinstall or further reboot requested. See REBOOT_REPORTING_REVIEW.md.

Owner Desktop SERVICE_HTTPS_RESULT.json and SERVICE_BROWSER_RESULT.json both
passed on DESKTOP-D0MOCER with runtime SHA256
3d06776604aa646e61cf1c04878a45a0eaef66244d3eacb9568165bf59ed7509.
Persistent standard-account encrypted reading, real unintended-user file denial,
HTTPS/authentication, graceful SCM stop/start and controlled own-process failure
recovery passed. Browser trust/card and existing dashboard operation passed;
source originals and protected copies were unchanged.

Reboot report confirms a new instance, graceful prior shutdown and successful
encrypted startup read plus API checks. Overall pass is false: Security 4624
recorded a matching interactive logon at 04:25:20.5543019Z, before service start
04:25:22.176621Z and source-read completion 04:25:23.193276Z. Owner reports waiting
over two minutes before signing in and no visible automatic sign-in. Cause is
unresolved; do not attribute failure to owner or treat before-login proof as passed.
The browser launcher deliberately aborts after native failure, explaining its
generic RuntimeException: browser checks did not run in this attempt.

Prepared separate Read-Reboot-Evidence diagnostic: reads the existing report and
first 20 minutes of Security logon/lock/unlock events; exports anonymous account
and session correlations, timestamps and selected non-secret sign-in policy flags.
No service, registry, trust, account or audit-policy changes; no reboot or Access
read. Syntax/filtering/correlation/privacy fixture passed, not native acceptance.
ARSO can create a signed-in but locked session (Microsoft documentation); this is
a hypothesis only. Original acceptance gate and installed candidate remain unchanged.
No installation/full-suite rerun requested. Clean-target and vendor support review
remain pending; Phase 1 remains incomplete. Earlier tables below are historical.

Updated: 25 November 2026. **IN PROGRESS — not complete; no Phase 2 proceed decision.**

The four-layer architecture is retained: React, FastAPI, Python services and
repository adapters. Current Access candidate: Python ADO / ACE OLE DB 16.0.
The Node reader was an experiment and is not selectable in the application or
included in the current frozen package. Node remains a frontend/reference-test
development tool, not an Access-reader runtime dependency.

Implementation: D:\LAN2. D:\LAN remains a read-only reference. Owner-approved
ordered work plan: PHASE_1_PROOF.md. Owner's spare PC DESKTOP-D0MOCER already
has the existing dashboard: this is a coexistence target, not a clean-install
target. Its owner-shared preflight passed all seven checks. ACE version is
16.0.5320.1000; actual encrypted reading now passes on that version. The owner
also confirmed that all three Reach headline figures match the old dashboard.

| Phase 1 proof | Current result | Evidence |
| --- | --- | --- |
| Protected MIS/LMIS reading | ADO reads all six selected tables; 2,128 total rows; file hashes unchanged | ADO_CANDIDATE_RESULT.json |
| Complete selected-table/field parity | All six full-table multisets match, preserving duplicate rows; no mismatched fields | ADO_PARITY_RESULT.json |
| Calculation | Annual 885; Jan–Jun 719; Jul–Dec 166; all breakdowns match old executable | ADO_PARITY_RESULT.json |
| Types and source errors | Dates, Unicode, nulls, bools and decimal/binary wire conversions tested; wrong passwords/source failures rejected | backend/tests/test_access_ado.py |
| API and retained screen | Real ADO pair -> Python -> authenticated FastAPI -> card; 885 observed in browser with ADO candidate label | UI_SMOKE_RESULT.md |
| Basic login/security and selected phone contracts | Passing within documented proof scope | VERIFICATION_RESULT.json |
| Current source suite/build | 64 Python tests pass; earlier frontend build remains valid (frontend unchanged) | PERSISTENT_SERVICE_PACKAGE_CHECKS.md; VERIFICATION_RESULT.json |
| Frozen standalone developer package | Built with PyInstaller 6.17.0; 734 payload files; no databases, accounts, private keys or Node runtime | PROOF_PACKAGE_MANIFEST.json |
| Copied-package local execution | Independent working directory; Python/Node removed from PATH; login/API/frontend work; restart clears sessions | FROZEN_PROOF_SMOKE_RESULT.json |
| Local TLS package check | Certificate SAN/trust validated using dedicated client trust; no Windows store changes | FROZEN_PROOF_TLS_SMOKE_RESULT.json |
| Spare-PC preflight | Owner-shared DESKTOP-D0MOCER report: all seven checks passed; existing dashboard remains installed | SPARE_PC_PREFLIGHT_REVIEW.md |
| Guided interactive coexistence test | **Passed on DESKTOP-D0MOCER**: 20 checks, visual check, unchanged originals/copies, existing dashboard still works; owner confirms 1,123 / 719 / 404 match | SPARE_PC_INTERACTIVE_REVIEW.md |
| Spare-PC HTTPS test | Functional/browser checks passed; separate owner-uploaded report now confirms exact certificate cleanup passed | SPARE_PC_HTTPS_REVIEW.md; SERVICE_ACCOUNT_R1_REVIEW.md |
| Native service-account attempt R1 | **Failed at InitializeProfile** (0x800706F7), before service creation/read probe; temporary-resource cleanup passed | SERVICE_ACCOUNT_R1_REVIEW.md |
| Service-account retry R2 | **Encrypted-read gate passed under actual non-admin service SID**; 1,123 / 719 / 404; unchanged originals/copies. Post-restart exact service/account/profile cleanup subsequently passed | SERVICE_ACCOUNT_R2_REVIEW.md |
| Persistent service/HTTPS candidate | Built; copied frozen startup/TLS/authorization/graceful-stop/own-failure checks pass locally. Native installation and reboot await owner | PERSISTENT_SERVICE_PACKAGE_CHECKS.md; PERSISTENT_SERVICE_DEVELOPER_SMOKE.json |
| Native WinSW/service-account/ACL/reboot/recovery | One-shot read and cleanup passed; persistent HTTPS/lifecycle, real unintended-user ACL denial and reboot proof remain pending | deployment/SERVICE_LIFECYCLE_README.md |
| Trusted browser HTTPS on clean target | **Pending**; local client-trusted TLS is not this acceptance | deployment/NATIVE_PROOF.md |
| Final technology/proceed decision | **Pending**; ACE service/server-side support limitation remains material | PHASE_1_DECISIONS.md |

## Current evidence limits

This is one retained card, not full dashboard/UI/mobile parity. Phone tests cover
selected device contracts, not full live-phone enrollment/renewal/sync. The clean
Windows target must supply a compatible ACE provider; no Office installer is
bundled or installed automatically. WinSW is supplied/hashed but has not been
installed or started. Developer process termination/restart is not a graceful
Windows-service recovery proof. No old dashboard service/trust/firewall was changed.

Historical Node-helper regression files are retained but excluded from the current
verification command; they are not counted as current ADO acceptance. The 25-case
Access investigation remains separate evidence, not 25 extra application tests.

The preflight ZIP contains no MIS/LMIS data, passwords, accounts or certificates.
Local test credentials/stores/keys remain in ignored private folders. Git init
was denied by the session; no commit/push or repository-history claim is made.

The new guided-harness developer smoke uses a clearly marked preflight stub;
it is not another native preflight pass. The first browser-opening smoke was
blocked by automatic approval review because of an external telemetry connection.
The completed smoke runs automated checks only, without opening a browser or
claiming visual/coexistence acceptance. The owner performs those checks on the
spare PC. Package identity is recorded in DASHBOARD_TEST_PACKAGE.json; the earlier
preflight ZIP is retained separately and has not been replaced.

## Next required action

Copy dist\KscPhase1-ServiceHttpsTest.zip to DESKTOP-D0MOCER and extract into a NEW
local folder. Run Install-Service-Https-Test.bat. Return reports\SERVICE_HTTPS_RESULT.json
and reports\SERVICE_BROWSER_RESULT.json first. The separate proof service and
its current-user certificate trust stay installed for the later reboot check.
Do not remove that certificate yet. No forced reboot or laptop service installation.
See deployment\SERVICE_LIFECYCLE_README.md for check/removal launchers, including
deferred profile cleanup if Windows holds the hive. Clean-target and ACE support
review remain pending. Do not uninstall the old dashboard or start Phase 2.
Last USB access was denied; no USB-copy claim is made.

Local HTTPS developer evidence uses dedicated client trust, no browser opening
and no Windows certificate-store writes. Actual CurrentUser trust import/removal
is intentionally left to the owner-operated target test. Windows PowerShell 5.1
certificate generation was exercised successfully in a protected local folder.
The 46 existing tests pass; deployment PowerShell scripts parse. Automatic review
blocked build monitoring after an unexpected external telemetry request. The
resulting frozen executable was independently inspected, manifested and passed
the offline HTTPS harness; no external telemetry permission was requested.
