# Existing heart: current dashboard baseline

Version: 1.6  
Reconciled: 23 November 2026; documentation finalized 24 November 2026  
Source checkpoint inspected: 945ed94d1ca618d844cd3e70e9569a00d2e18f1a  
Status: Source-backed inventory with explicit evidence limits.

Stage 1 source/structure inventory completed on 23 November 2026. See the
[detailed inventory](07_Existing_Inventory.md) and
[source fingerprints and registrations](07_Existing_Inventory.json): six App
system states, 72 browser API routes, seven device API routes, seven account
table declarations and 17 Outreach table declarations. These counts establish
source existence, not tested behavior or the schema of a live office database.

Owner decision on 23 November: current executable KPI behavior is the rebuild
baseline; revise KPI rules only after completing the new architecture. Keep the
known catalog differences visible. The existing role-change session-refresh
limitation is accepted for preservation; unrelated access defects are not
implicitly accepted.

Owner scope clarification, 24 November: the existing installation contains
synthetic demo data. The new project uses a clean build and fresh installation;
uninstalling the demo is allowed, and importing its accounts, IDs, password
hashes, records, backup archives or device enrollments is not required.
Preservation language in this baseline identifies existing capabilities and
data responsibilities, not a mandate to migrate demo records. Keep the existing
system description intact; the new-system decisions are recorded in
[03 - Target architecture](03_Target_Architecture.md).

Step 2 is finalized in the [existing behavior record](08_Existing_Behavior_Checks.md).
It describes inputs, actions/rules, outputs, storage and limitations for the
existing workflows, distinguishing source-described, observed and unconfirmed
behavior. Both Step 1 inventory and Step 2 documentation are complete; this does
not mean all existing features have passed verification. Known failures and
unknowns remain visible. No feature fix, telemetry change or further test is
required to close the documentation step.

## 1. What this document establishes

The existing dashboard is a React/TypeScript application with an Express/Node.js
backend. It reads MIS/LMIS Access files, calculates reports, and operates separate
account, document, review, backup and Outreach stores.

This is a preservation inventory, not certification that every feature passes.
The earlier document's agent identities, confidence percentages and "100%
verified" labels are not independent evidence. Source inspection and static
counts do not prove calculation correctness, data integrity or production readiness.

The checkout also contains uncommitted updater scripts and documentation.
Checkpoint identity alone does not identify those delivered script bytes.

Authority:
[project reading order](../PROJECT_SOURCE_OF_TRUTH.md),
[business rules](../LAN_BUSINESS_RULES.md),
[release status](../LAN_VERIFICATION_AND_RELEASE_STATUS.md).

## 2. Corrections to the imported analysis

| Earlier statement | Reconciled finding |
| --- | --- |
| Accounts exist only in users.json | Current login prefers SQLite auth.db; legacy JSON fallback code remains |
| Dynamic roles are deferred | Role/permission management exists; domain routes still use legacy role guards in many places |
| A restart always requires manual loading | Issue 16 attempts automatic loading when both configured paths are valid |
| LMIS uses 1Essential / 3Receive / 5Issue | Current metrics engine reads Essential / 2Description / 5Receive / 6Issue / 7Consumption |
| HIV testing R.No 6–9 represents four different diseases | It is HTS by risk group; use the catalog for actual R.No mappings |
| LMIS expiry uses 90/30-day thresholds | Current engine uses a six-month warning window; see section 5 |
| All formulas and cross-checks fully validated | Static inventory is available; full equivalence still needs reference tests |
| Outreach synchronizes into MIS | Prohibited: Outreach is separately stored/reported and never joins MIS |
| Current service is Python | Current executed application is Node.js; Python is a rebuild target |

These corrections take precedence over conflicting older summaries in this folder.
They do not silently change executable behavior.

## 3. Technology and execution

Declared ranges come from [package.json](../../package.json); exact dependency
versions must come from the release lockfile, not from a claim that a caret range
is a fixed installed version.

| Area | Current implementation |
| --- | --- |
| Frontend | React 19, TypeScript, Vite 6, Tailwind 4, Lucide, Recharts, Motion |
| Backend | Node 22 deployment baseline, Express 4, TypeScript |
| Data | mdb-reader for Access; better-sqlite3 for account and Outreach SQLite |
| Other runtime services | bcryptjs, multer, papaparse, cookie-parser, dotenv, QR generation |
| Build | Vite SPA; esbuild server to dist/server.cjs and restore CLI to dist/lan-restore.cjs; external runtime packages |
| Verification commands | npm run lint (TypeScript), npm run build, npm test (serial Vitest run) |
| Windows service | WinSW wrapper, KscDashboard, LocalService and dedicated service SID |
| Listeners | Browser HTTPS 3444 and separately authenticated phone HTTPS 3443, subject to actual configuration |

The inspection counted 23 non-test TSX files under src/components plus App.tsx.
This is not a count of screens, capabilities or test coverage.

## 4. Feature inventory to preserve

| Domain | Existing features and boundaries | Main source |
| --- | --- | --- |
| Clinical | KPI values, demographic breakdowns, charts, reporting periods and cutoff behavior | src/components/ClinicalKPITab.tsx; server/metrics-clinical.ts |
| Data quality | Failed cross-checks, descriptions, counts, preview clues and full audit print | CrossChecksTab.tsx; metrics-clinical.ts; routes.ts |
| Targets | Township/alias aggregation; semester/annual comparison; Mx-ID monthly print and remaining targets | TargetsTab.tsx; server/targets.ts; routes.ts |
| EDB | Jan–Jun/Jul–Dec comparison, accepted CSV inputs, discrepancies and export | EdbVerifyTab.tsx; server/edb-verifier.ts |
| Logistics | Receipt/issue/consumption, item/essential summaries, main/sub stores, lots, expiry, MOS, trends and SOH print | LogisticsDashboard.tsx; SohPrintReport.tsx; metrics-lmis.ts; soh-print.ts |
| Client services | Search/details, untested clients, inactive registry CSV, NS summary/distribution | ClientSearchTab.tsx; UntestedClientsView.tsx; InactiveClientsView.tsx; NsStatusView.tsx; routes.ts |
| Supervision | Findings from validation/targets/SOH, management comments, draft/issued states, conflict protection, Excel and print | SupervisionReviewModal.tsx; server/supervision-*.ts |
| Repository | SOP/Guideline/Format, search, authorized upload/download/delete and metadata | CentralRepository.tsx; routes.ts |
| Identity | Login/logout, account activation, users, multiple assigned roles, permissions and management audit viewer | LoginScreen.tsx; UserManagementModal.tsx; RoleManagementModal.tsx; AuditLogModal.tsx |
| Outreach reports | Visit-month/worker/hotspot filters, Summary, Records, hotspot drill-down and pagination | OutreachSummary.tsx; OutreachRecords.tsx; OutreachNavigation.tsx; reporting-service.ts |
| Phone management | QR enrollment, cancellation/regeneration/status, retirement/revocation and signed certificate renewal | PhoneManagement.tsx; CertificateRenewalManagement.tsx; server/outreach/ |
| Backup UI and recovery tools | UI status/manual creation; backend encrypted archive, protected password setup, write quiescence, schedule/catch-up and retention; separate restore staging/recovery and phone retirement tools | CompleteBackupModal.tsx; server/lan-backup/; scripts/restore-lan-backup.ps1 |
| Application shell | Navigation, responsive views, auth context, error boundary and authenticated API utility | App.tsx; AppErrorBoundary.tsx; contexts/AuthContext.tsx; utils/apiFetch.ts |
| Installation/updates | Guided fresh install, protected TLS/network setup, first administrator/backup verification; separate in-place code updater | install.bat; scripts/; deployment guides |

The real Mapping button/integration is not a connected map feature; do not invent
map behavior as parity.

Mobile behavior is part of the baseline: compact navigation/status and targets,
and the currently hidden full Performance Overview/EDB views must be captured.
Preserve Tailwind styling, Indigo/Emerald/Amber/Rose/Slate visual roles, icons,
chart types, responsive layout, print pagination and export contents.

Supervision consists of saved review snapshots, not client record editing.
Issued reviews are read-only. Main review export and supervision export are
different outputs. The fourth supervision workbook sheet contains error-code
details; aggregate failures must not acquire invented client codes.

## 5. Calculation and data rules

### Clinical and target rules

The catalog has 98 rows. Runtime KPIs include helper/legacy identifiers as well,
so 98 catalog rows is not a count of every internal metric object.

Use [98-format catalog](../../resources/98formatKPI.csv),
[target data](../../resources/target.csv), the clinical engine and accepted
reference cases together. Catalog prose and runtime behavior can differ; record
a discrepancy rather than silently choosing a different formula.

Source inspection establishes these examples:

- Reach iterates client registrations with RDate in period. New PWID reach also
  checks Risk1 = 1 and CCode beginning with 2026. Do not replace iteration with
  distinct counting without examining duplicates and accepted results.
- HTS filters service rows for Testing = 1, Retesting NAP not equal to 1 and
  service date in period, then chooses the earliest eligible row per CCode.
  New HTS additionally excludes GF retests after choosing that row.
- HIV-positive calculations recognize Testing_for 1, 3, 5, 7, 12, 15, 16, 18,
  Results = 1 and the testing date. Current code counts eligible rows rather than
  universally deduplicating positive clients. Validate expected behavior explicitly.
- Risk-group-specific output and OVP aggregation must follow the engine, including
  missing-client and unknown-value handling.
- Dashboard cutoff is cumulative through month end; MIS-LMIS reconciliation
  CCID 51–63 compares the selected month. Targets/EDB have separate semester rules.
- Target loader maps the CSV column named 2026 to the internal total2026 field.
  Changing an environment year alone cannot supply next year's targets.
- Achievement = actual / target × 100 where applicable; values may exceed 100%.
  Remaining clamps to zero; monthly target = semester target / 6.
- Preserve source-site warnings, common-cutoff calculation, undated-row handling,
  field aliases, date interpretation, rounding and missing-value behavior.
- Site inconsistency is not a universal backend hard-stop; do not claim that
  atomic pair loading proves the databases belong to the same site.

### Cross-check rules

Static AST inspection found 60 distinct numeric rule registrations, including
LMIS helpers, with CCIDs 1–71 excluding 15, 21, 22, 34, 35, 36, 43, 44, 45, 46, 47.
This verifies source identity/count, not full Excel equivalence or rule correctness.

CCID is the identity; S.No is output sequence. Category assignments must come
from the actual rule, not invented continuous CCID ranges. See the generated
source inventory below and [business-rule hotspots](../LAN_BUSINESS_RULES.md).

Preserve EID/quantity matching: syphilis EID 8; HBV 6; HCV 7; syringe variants EID 1
with their include/exclude qualifiers; Otype where required; DWater and AlcoSwab.
CC71 checks second/later HIV-testing service rows for NAP retesting after sorting.

### Logistics

The engine reads Essential, 2Description, 5Receive, 6Issue and 7Consumption.
Its ItemID/DesID/lot resolution and main/sub-store replay are the authority; a
single "opening + received − issued − consumed" summary is not an implementation.

Current item average consumption uses totalConsumed / 6, rounded to one decimal.
MOS uses combined stock divided by that average, also rounded; zero average
returns zero. Critical stock risk uses MOS < 1, reorder warning MOS < 2.
The expiry window extends to the end of the sixth future month; expired lots
are critical, approximately three months or less high, otherwise medium within
the warning window. Preserve actual filtering and negative-lot options.

SOH print differs from store totals in the UI: combined main/sub, nonzero lots,
essential grouping, expiry ordering and zero placeholders. Record the reference
date so expiry tests remain reproducible.

## 6. Persistent stores and loading

This table describes current stores and the capabilities they support. For the
owner-approved clean installation, initialize fresh application stores; old
demo records/identities and backup-format conversion are not import requirements.
Access remains read-only, and the new system still needs the corresponding
storage, security, backup and normal-operation continuity capabilities.

| Store | Current source evidence | Capability/data responsibility for the new design |
| --- | --- | --- |
| MIS/LMIS | Selected Access files, mdb-reader, raw tables/indexes in RAM | Read-only source files, exact schema/types and source-pair behavior |
| Accounts | server/auth-db.ts; LAN_AUTH_DB_PATH; migration 001 | User, password-hash, ID, active-state, role, permission and audit capabilities; importing existing demo accounts/IDs/history is not required |
| Legacy identity | LAN_USERS_PATH and JSON fallback/migration code remain | Inventory separately; never assume a file copy migrates accounts |
| Outreach | server/outreach/storage/, WAL and migration history | Durable operation/projection, identity and integrity capabilities; fresh demo-replacement stores/enrollment are allowed |
| Documents/reviews/inactive registry | Configured filesystem stores | Content, metadata and review concurrency capabilities; old demo contents need not be imported |
| Secrets/certificates | Protected service storage | Protected identity/key storage and ACLs; exclude private material from packages; old demo identities need not be reused |
| Complete backups | Configured encrypted archive storage | New-system archive, recovery-material and restore capabilities; old demo archive conversion is not required for initial clean installation |

Account migration 001 creates schema_version, users, roles, permissions,
user_roles, role_permissions and audit_log. The auth module requires schema
version at least 1. It does not establish that arbitrary future schema versions
are compatible. Inspect the actual schema and foreign keys on protected copies.

Outreach storage and wire versions are independent: storage migration 8, sync
payload schema 6, API/protocol v1 as specified by the accepted contracts.
Exact tables/constraints come from storage migrations, not the earlier inferred
"certificates/operations" table list.

Issue 16 reads MIS_DB_PATH and LMIS_DB_PATH, checks their configured source folders,
and attempts pair loading once during initialization. Windows comparison accepts
path-case differences. Missing/partial/invalid configuration or loading errors
leave the service available for manual loading with diagnostic output.

Manual loading remains supported. Pair publication must preserve the previous
accepted data on failure where the route currently guarantees it. Capture automatic
and manual paths separately; do not assume they have identical internals.

## 7. Identity and authorization

Current sources are [auth-db.ts](../../server/auth-db.ts),
[auth middleware](../../server/middleware/auth.ts),
[role/permission routes](../../server/routes/role-permission.ts),
[routes.ts](../../server/routes.ts) and
[frontend auth context](../../src/contexts/AuthContext.tsx).

SQLite role/permission management exists. Many domain endpoints still call
requireRole against a mapped legacy role. Login maps the first assigned role
name to admin/officer/assistant/guest for compatibility. Permission-based guards
and frontend permission checks also exist. Therefore neither "four fixed roles
only" nor "all access fully permission-based" correctly describes this checkpoint.

Preserve role/permission management capabilities; the clean installation may
start with fresh accounts and assignments. Inventory effective access per
endpoint and user journey, including multi-role ordering, custom roles, denied
actions, disabled accounts, cache invalidation and legacy fallback.
Unresolved behavior must be reviewed explicitly rather than copied as a new policy.

Browser sessions use random tokens and HttpOnly cookies, a 15-minute in-memory
server TTL and protocol binding; restart clears sessions. The frontend also
implements a five-minute inactivity auto-lock. No JWT replacement is implied.

Existing role-based boundaries include restricted full MIS/LMIS access,
assistant client/report access and assistant-only phone enrollment, with separate
renewal privileges. Verify the current effective matrix from routes; older
tables describe legacy rules and do not prove every new role combination.

Audit functionality exists for role/user/permission management. Full event
coverage was not measured in this reconciliation. Remove unsupported 5–10%,
95% and legal-compliance assertions; expansion requires a separate event inventory.

## 8. Outreach preservation contract

Read [base contract](../Outreach_LAN_API_Technical_Contract_v1.md),
[QR v1](../36_qr_pairing_v1.md),
[renewal v1](../37_certificate_renewal_contract_v1.md) and
[report mapping](../Outreach_Minimal_Reporting_Data_Mapping.md).

- Separate device HTTPS/authentication; browser cookies cannot authorize sync.
- QR-only, five-minute, one-use enrollment with full certificate pin.
- Preserve identity-management, signed renewal and recovery capabilities;
  clean replacement of the synthetic demo may use fresh identities/enrollment.
- Never join APK client_code to MIS CCode or write Outreach records to Access.
- Report by encounter visit_date, not upload date; count active current encounters,
  not retries/operations/unique people. Preserve soft deletion and label handling.
- Routine reports omit client codes, remarks, coordinates, raw operations and secrets.
- Preserve durable pending operations and retry acknowledgements during normal
  new-system operation. The owner does not require importing the old synthetic
  demo's pending records/enrollments into the clean installation.

The Android project is separate. Reusing port numbers does not prove APK
compatibility, certificate acceptance or safe concurrent operation.

## 9. Operations and observed acceptance

The 22 November spare-PC trial used C:\KSC_Dashboard, data under
C:\ProgramData\KSC_Dashboard, and source databases C:\Databases\MIS\MY6.accdb
and C:\Databases\LMIS\LMY6.accdb. Logs reported https://192.168.1.50:3444.
These are observed trial values, not universal office defaults.

The current service executes dist/server.cjs through WinSW. Fresh installation
and in-place updating are different procedures. Protected writable stores live
outside application code according to actual installed settings.

The code-only Issue 16 update, general manual rollback/re-deployment and automatic
recovery from failed service startup passed the recorded spare-PC checks.
Login, automatic pair loading and expected figures passed owner observation.
Permission enforcement, full store comparison, reboot and complete backup/restore
were not independently covered by that trial.

The earlier full source run recorded 708 tests passed, 149 failed, 37 skipped;
TypeScript checking failed; build passed with warnings. See
[Phase 5 results](../implementation/ISSUE_13_PHASE_5_TEST_RESULTS.md).
Those failures are not resolved by this documentation work.

## 10. Baseline still to capture

Stage 1 inventory is now recorded in 07. The items below remain behavior/data
verification or reference-capture work, rather than proof already supplied by
the source inventory. No browser restore action was found in the backup dialog;
restoration must be inventoried as separate backend/CLI tooling.

- Endpoint and effective role/permission matrix, including legacy fallback.
- Reuse 08 section 9's schema metadata inspections for the three workspace pairs
  (MY6/LMY6, PB6/LPB6 and TM6/LTM6), with detailed columns/types/nullability in its
  structured companion. Full office/schema compatibility, remaining constraints
  and runtime null/date handling are not established by those inspections.
- Reference inputs with hashes, versioned outputs and owner-reviewed edge cases.
- Screenshots, print/export references and mobile workflows.
- Backup restore compatibility, protected keys/ACLs, phone pending-operation tests.
- Stable performance measurements with fixed inputs/reference date.
- Exact delivered updater/runtime identities and actual office installation settings.

The account module selects LAN_AUTH_DB_PATH, while the installed complete-backup
provider derives auth.db relative to LAN_USERS_PATH. Standard service paths align,
but coverage under custom paths requires explicit verification. Preserve that
question in the next stage; this inventory does not establish an installed defect.

The inventories below identify source rows/rules for traceability. They are not
new formulas and must not be used as a replacement implementation.

## 11. Exact catalog identity inventory

Extracted from resources/98formatKPI.csv during reconciliation. These 98 rows
identify the catalog; calculation prose and executable behavior still require
comparison. Empty Mx ID is retained as empty, not invented.

| R.No | Risk | Category | Indicator | Mx ID |
| --- | --- | --- | --- | --- |
| 1 | PWID | Reach | Number of people who inject drugs (PWID) reached with HIV prevention programmes | 1 |
| 2 | PWID | New Reach | Percentage of New KP (new PWID) reached with HIV prevention programs - defined package of services | 2 |
| 3 | PWUD | Reach | Number of people who use drug (PWUD) reached with HIV prevention programmes |  |
| 4 | SP/PT/FM/other | Reach | Number of Sexual partners, Spouses, family memebers and others of people who inject drugs (PWID) reached with HIV prevention programmes  |  |
| 5 | OVP | Reach | Number of OVPs (PWUDs, Sexual partners, Spouses, family memebers and others) reached with HIV prevention programmes |  |
| 6 | PWID | HTS | Number of people who inject drugs (PWID) who received an HIV test and known the result | 3 |
| 7 | PWUD | HTS | Number of people who use drug (PWUD) who received an HIV test and known the result |  |
| 8 | SP/PT/FM/other | HTS | Number of Sexual partners, Spouses, family memebers and others  who received an HIV test and known the result |  |
| 9 | OVP | HTS | Number of other vulnerable populations (OVPs) who received an HIV test know their results |  |
| 10 | PWID | HIV(+) | Number of people who inject drugs (PWID) who received an HIV test reactive result | 4 |
| 11 | PWUD | HIV(+) | Number of people who use drug (PWUD) who received an HIV test reactive result |  |
| 12 | SP/PT/FM/other | HIV(+) | Number of Sexual partners, Spouses, family memebers and others  who received an HIV test reactive result |  |
| 13 | OVP | HIV(+) | Number of other vulnerable populations (OVPs) who received an HIV test reactive result |  |
| 14 | PWID | new HTS | Number of people who inject drugs (PWID) who received Newly HIV test and known the result | 5 |
| 15 | PWUD | new HTS | Number of people who use drug (PWUD) who received Newly HIV test and known the result |  |
| 16 | SP/PT/FM/other | new HTS | Number of Sexual partners, Spouses, family memebers and others  who received  Newly HIV test and known the result |  |
| 17 | OVP | new HTS | Number of other vulnerable populations (OVPs) who received Newly HIV test and known the result |  |
| 18 | PWID | new (+) | Number of people who inject drugs (PWID) who received Newly HIV test reactive result | 6 |
| 19 | PWUD | new (+) | Number of people who use drug (PWUD) who received Newly HIV test reactive result |  |
| 20 | SP/PT/FM/other | new (+) | Number of Sexual partners, Spouses, family memebers and others  who received Newly HIV test reactive result |  |
| 21 | OVP | new (+) | Number of other vulnerable populations (OVPs) who received Newly HIV test reactive result |  |
| 22 | PWID | ART refer | Number of people who inject drugs (PWID) who referred for ART service | 7 |
| 23 | PWUD | ART refer | Number of people who use drug (PWUD) who referred for ART service |  |
| 24 | SP/PT/FM/other | ART refer | Number of Sexual partners, Spouses, family memebers and others  who referred for ART service |  |
| 25 | OVP | ART refer | Number of other vulnerable populations (OVPs) who referred for ART service |  |
| 26 | PWID | ART received | Number of people who inject drugs (PWID) newly diagnosed with HIV initiated on ART | 8 |
| 27 | PWUD | ART received | Number of people who use drug (PWUD) newly diagnosed with HIV initiated on ART |  |
| 28 | SP/PT/FM/other | ART received | Number of Sexual partners, Spouses, family memebers and others  newly diagnosed with HIV initiated on ART |  |
| 29 | OVP | ART received | Number of other vulnerable populations (OVPs) newly diagnosed with HIV initiated on ART |  |
| 30 | PWID | RDT | Number of people who inject drugs (PWID) who received testing for STI/RDT for Syphillis   | 9 |
| 31 | PWUD | RDT | Number of people who use drug (PWUD) who received testing for STI/RDT for Syphillis   |  |
| 32 | SP/PT/FM/other | RDT | Number of Sexual partners, Spouses, family memebers and others who received testing for STI/RDT for Syphillis   |  |
| 33 | OVP | RDT | Number of other vulnerable populations (OVPs) who received testing for STI/RDT for Syphillis   |  |
| 34 | PWID | RDT (+) | Number of people who inject drugs (PWID) who received STI/RDT reactive result  for Syphillis   | 10 |
| 35 | PWUD | RDT (+) | Number of people who use drug (PWUD) who received STI/RDT reactive result  for Syphillis |  |
| 36 | SP/PT/FM/other | RDT (+) | Number of Sexual partners, Spouses, family memebers and others who received STI/RDT reactive result  for Syphillis   |  |
| 37 | OVP | RDT (+) | Number of other vulnerable populations (OVPs) who received STI/RDT reactive result  for Syphillis   |  |
| 38 | PWID | STI | Number of people who inject drugs (PWID) who received STI treatment  | 11 |
| 39 | PWUD | STI | Number of people who use drug (PWUD) who received STI treatment |  |
| 40 | SP/PT/FM/other | STI | Number of Sexual partners, Spouses, family memebers and others who received STI treatment |  |
| 41 | OVP | STI | Number of other vulnerable populations (OVPs) who received STI treatment |  |
| 42 | PWID | HBV test | Number of people who inject drugs (PWID) who received hepatitis B virus (HBV) test | 12 |
| 43 | PWUD | HBV test | Number of people who use drug (PWUD) who received hepatitis B virus (HBV) test |  |
| 44 | SP/PT/FM/other | HBV test | Number of Sexual partners, Spouses, family memebers and others who received hepatitis B virus (HBV) test |  |
| 45 | OVP | HBV test | Number of other vulnerable populations (OVPs) who received hepatitis B virus (HBV) test |  |
| 46 | PWID | HBV (+) | Number of people who inject drugs (PWID) who received hepatitis B virus (HBV) test reactive result | 13 |
| 47 | PWUD | HBV (+) | Number of people who use drug (PWUD) who received hepatitis B virus (HBV) test reactive result |  |
| 48 | SP/PT/FM/other | HBV (+) | Number of Sexual partners, Spouses, family memebers and others who received hepatitis B virus (HBV) test reactive result |  |
| 49 | OVP | HBV (+) | Number of other vulnerable populations (OVPs) who received hepatitis B virus (HBV) test reactive result |  |
| 50 | PWID | HBV vaccinated | Number of people who inject drugs (PWID) who were vaccinated with rapid schedule for Hepatitis B infection |  |
| 51 | PWUD | HBV vaccinated | Number of people who use drug (PWUD) who were vaccinated with rapid schedule for Hepatitis B infection |  |
| 52 | SP/PT/FM/other | HBV vaccinated | Number of Sexual partners, Spouses, family memebers and others who were vaccinated with rapid schedule for Hepatitis B infection |  |
| 53 | OVP | HBV vaccinated | Number of other vulnerable populations (OVPs) who were vaccinated with rapid schedule for Hepatitis B infection |  |
| 54 | PWID | HCV test | Number of people who inject drugs (PWID) who received hepatitis C virus (HCV) test | 14 |
| 55 | PWUD | HCV test | Number of people who use drug (PWUD) who received hepatitis C virus (HCV) test |  |
| 56 | SP/PT/FM/other | HCV test | Number of Sexual partners, Spouses, family memebers and others who received hepatitis C virus (HCV) test |  |
| 57 | OVP | HCV test | Number of other vulnerable populations (OVPs) who received hepatitis C virus (HCV) test |  |
| 58 | PWID | HCV(+) | Number of people who inject drugs (PWID) who received hepatitis C virus (HCV) test reactive result | 15 |
| 59 | PWUD | HCV(+) | Number of people who use drug (PWUD) who received hepatitis C virus (HCV) test reactive result |  |
| 60 | SP/PT/FM/other | HCV(+) | Number of Sexual partners, Spouses, family memebers and others who received hepatitis C virus (HCV) test reactive result |  |
| 61 | OVP | HCV(+) | Number of other vulnerable populations (OVPs) who received hepatitis C virus (HCV) test reactive result |  |
| 62 | PWID | HCV refer | Number of people who inject drugs (PWID) who referred for Hep C  treatment |  |
| 63 | PWID | HCV treat | Number of people who inject drugs (PWID) who received/initiated for Hep C  treatment |  |
| 64 | PWID | TB refer | Number of people who inject drugs (PWID) who refered for TB | 16 |
| 65 | PWUD | TB refer | Number of people who use drug (PWUD) who refered for TB |  |
| 66 | SP/PT/FM/other | TB refer | Number of Sexual partners, Spouses, family memebers and others who refered for TB |  |
| 67 | OVP | TB refer | Number of other vulnerable populations (OVPs) who refered for TB |  |
| 68 | PWID | TB treat | Number of people who inject drugs (PWID) who received for TB treatment |  |
| 69 | PWUD | TB treat | Number of people who use drug (PWUD) who received for TB treatment |  |
| 70 | SP/PT/FM/other | TB treat | Number of Sexual partners, Spouses, family memebers and others who received for TB treatment |  |
| 71 | OVP | TB treat | Number of other vulnerable populations (OVPs) who received for TB treatment |  |
| 72 | PWID | HIV-TB refer | Number of people who inject drugs (PWID) who refered for HIV-TB | 17 |
| 73 | PWUD | HIV-TB refer | Number of people who use drug (PWUD) who refered for HIV-TB |  |
| 74 | SP/PT/FM/other | HIV-TB refer | Number of Sexual partners, Spouses, family memebers and others who refered for HIV-TB |  |
| 75 | OVP | HIV-TB refer | Number of other vulnerable populations (OVPs) who refered for HIV-TB |  |
| 76 | PWID | HIV-TB treat | Number of people who inject drugs (PWID) who received for HIV-TB treatment |  |
| 77 | PWUD | HIV-TB treat | Number of people who use drug (PWUD) who received for HIV-TB treatment |  |
| 78 | SP/PT/FM/other | HIV-TB treat | Number of Sexual partners, Spouses, family memebers and others who received for HIV-TB treatment |  |
| 79 | OVP | HIV-TB treat | Number of other vulnerable populations (OVPs) who received for HIV-TB treatment |  |
| 80 | NS | NS distribute | Number of sterile injecting equipment distributed to people who inject drugs (3cc/1cc + LDS) | 18 |
| 81 | NS | NS return | Number of used injecting equipment recollected (needle and syringe) | 19 |
| 82 | Condom | Condom | Number of condoms distributed for free to all target end beneficiaries (KAPs) | 20 |
| 83 | OST | MMT | Number of people who injected drugs who are referred for MMT through DIC and outreach (Non-Cummulative) | 21 |
| 84 | OST | BPN | Number of people who injected drugs who are referred for OST/BPN through DIC and outreach (Non-Cummulative) |  |
| 85 | Overdose | Overdose | Number of overdose case management |  |
| 86 | PSEA | Training | Number of staff and some peer/volunteers in the organization who have attended PSEA training during the reporting period |  |
| 87 | PSEA | Session | Number of PSEA awareness session conducted during the reporting period | 22 |
| 88 | YPO | Supervision | Number of supportive supervision conducted by YPO team during this reporting period |  |
| 89 | HE | Session | Number of HE/IEC/BCC session conducted | 23 |
| 90 | PE | Training | Number of PE training conducted  | 24 |
| 91 | PE | Active PE | Number of PE trained and supported recruited in the respective project sites | 25 |
| 92 | ICG | Session | Number ICG group meeting/session conducted |  |
| 93 | ICG | Member | Number of ICG group members | 26 |
| 94 | ART+MMT | ART+MMT | Number of clients currently taking both ART and MMT |  |
| 95 | Co-infection | HIV-TB | Number of Co-infection clients with HIV & TB  |  |
| 96 | Co-infection | HIV-HBV | Number of Co-infection clients with HIV & HBV  |  |
| 97 | Co-infection | HIV-HCV | Number of Co-infection clients with HIV & HCV |  |
| 98 | Co-infection | HIV-HBV-HCV | Number of Co-infection clients with HIV, HBV & HCV |  |

## 12. Exact runtime cross-check identity inventory

Extracted statically from numeric addCrossCheck/addLmisCheck/addLmisEssentialCheck
calls in server/metrics-clinical.ts at the inspected checkpoint. Source lines
identify the registrations, not proof of test execution or Excel equivalence.
The source helpers and surrounding code define filters and failure details.

| CCID | Runtime description | Source line |
| --- | --- | --- |
| 1 | Not get Service at Registered Date | 659 |
| 2 | No Condom Distributed | 674 |
| 3 | No NS(3cc,1cc,LDS) Distributed | 691 |
| 4 | B testing to previously B Positive or Vaccinated | 703 |
| 5 | C testing to previously C Positive | 715 |
| 6 | HIV testing to previously HIV Positive | 735 |
| 7 | ART still taking but no ART Code | 744 |
| 8 | MMT Still taking but no MMT Code | 753 |
| 9 | Risk, Age, Gender and Township difference among tables | 765 |
| 10 | PLHA who need HIV/TB Screening | 790 |
| 11 | Registered but no TB screening | 801 |
| 12 | Count of B testing in Service different with count of B testing in Testing & Results | 820 |
| 13 | Count of C testing in Service different with count of C testing inTesting & Results | 839 |
| 14 | Count of HIV testing in Service different with count of HIV testing in Testing & Results | 858 |
| 16 | NAP Repeater clients | 877 |
| 17 | Count of NAP Repeater in Service different with count of NAP Repeater in Testing & Results | 892 |
| 18 | Count of GF Repeater in Service different with Count of GF Repeater in Testing & Results | 907 |
| 19 | HIV retested within 3 months | 935 |
| 20 | B is not tested but First time vaccination is done | 948 |
| 23 | Vaccination service to B Positive client | 961 |
| 24 | Previously HIV status is known and HIV testing done but 0 in GF Retesting | 974 |
| 25 | ART refer date in Service different ART refer date in Referral Service | 986 |
| 26 | MMT refer date in Service different MMT refer date in Referral Service (Only new refer in this year) | 998 |
| 27 | TB refer date in Service is different TB refer date in Referral Service | 1010 |
| 28 | HIV/TB refer date in Service different HIV/TB refer date in Referral Service | 1022 |
| 29 | Count of Syphilis testing in service different with count of Syphilis testing in Testing & Results | 1041 |
| 30 | HE Session Participants different between Service and Meeting & Session | 1050 |
| 31 | Registered without full information of previous status(HIV,B,C,ART,MMT) | 1064 |
| 32 | PE training Participants different between Service and Meeting & Session | 1073 |
| 33 | Drop Out information Incomplete in Referral Service | 1095 |
| 37 | DateTo is not within 2026 | 1107 |
| 38 | Not Registered but in Service table | 1116 |
| 39 | Not Registered but in Testing & Result table | 1125 |
| 40 | Not Registered but in PE table | 1134 |
| 41 | Not Registered but in ICG table | 1143 |
| 42 | Recollected is higher than Distributed | 1163 |
| 48 | Different between CBS tested count in Testing and CBS testing by date | 1175 |
| 49 | No Data Entry in PE table | 1182 |
| 50 | No Data Entry in ICG table | 1189 |
| 51 | different between MIS and LMIS (Determine) | 1520 |
| 52 | different between MIS and LMIS (Combo/Dual) | 1525 |
| 53 | different between MIS and LMIS (Uni-gold) | 1530 |
| 54 | different between MIS and LMIS (Stat pak) | 1535 |
| 55 | different between MIS and LMIS (Syphillis) | 1540 |
| 56 | different between MIS and LMIS (B test kit) | 1545 |
| 57 | different between MIS and LMIS (C test kit) | 1550 |
| 58 | different between MIS and LMIS (Condom) | 1555 |
| 59 | different between MIS and LMIS (3 cc) | 1560 |
| 60 | different between MIS and LMIS (1 cc) | 1565 |
| 61 | different between MIS and LMIS (low deadspace) | 1570 |
| 62 | different between MIS and LMIS (Water) | 1575 |
| 63 | different between MIS and LMIS (Alcohol Swab) | 1580 |
| 64 | Refer for HIV-TB or TB but no CXR/Sputum | 1321 |
| 65 | CBS test recorded but 05HIV.cbs not flagged | 1341 |
| 66 | Duplicate CBS testing records | 1361 |
| 67 | Date mismatch between CBS testing and 05HIV | 1382 |
| 68 | Demographic mismatch between CBS testing and client registry | 1405 |
| 69 | CBS tester code validation | 1429 |
| 70 | HIV positive result for client already known HIV-positive | 1474 |
| 71 | Repeated HIV testing not marked as NAP retesting | 1506 |

