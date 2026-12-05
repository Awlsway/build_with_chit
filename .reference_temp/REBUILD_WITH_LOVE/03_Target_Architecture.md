# Target architecture

Version: 1.8  
Updated: 24 November 2026  
Status: Agreed architecture direction; comparisons with 02, 07 and 08 complete. Technical feasibility and the decisions in section 10 remain open.

Read the [charter](01_PROJECT_CHARTER_Dashboard_Rebuild.md),
[existing baseline](02_Existing_Heart.md), [inventory](07_Existing_Inventory.md)
and [behavior record](08_Existing_Behavior_Checks.md). Those documents describe
the existing system and evidence; this document defines the destination.
Document agreement does not establish implementation or full feature correctness.
This revision merges repetition without changing approved decisions.

## 1. Direction and approved decisions

Retain the React/TypeScript/Tailwind interface and rebuild the backend as modular
Python/FastAPI services if feasibility succeeds. A language change alone does
not promise easier updates, higher reliability or better performance.

- **Clean installation:** build separately in a new repository with fresh
  application stores, accounts and configuration. The existing system contains
  synthetic demo data and may be uninstalled for replacement. Importing its
  account IDs, hashes, history, documents, reviews, registry, Outreach records,
  pending operations or device enrollments is not required. Old-demo backup
  conversion and an in-place demo upgrade are not requirements.
- **Calculations:** preserve current executable clinical/KPI and LMIS calculation
  meaning, including catalog differences, duplicate registration/test-row counts
  and zero MOS when consumption is zero. Revise calculation logic only after the
  new architecture is finished. Preservation does not certify every formula.
- **Reporting year:** select through configuration/setup without editing code.
  Year parameterization is approved; formula/eligibility changes are not part
  of it (section 7).
- **Interface:** retain navigation, styling, mobile behavior, filters, charts and
  distinct reports/exports (section 4).
- **Client Services:** one module owns lookup/details, untested-client lists,
  NS views and archived/inactive registry workflows. Reuse shared clinical rules;
  this grouping does not move data or add features.
- **Data boundaries:** MIS/LMIS stay read-only. Outreach stays in separate SQLite.
  Its linkage proposal is withdrawn: no MIS/Outreach client matching,
  cross-database client joins or Outreach-to-Access writes.
- **Faults and unknowns:** retain explicitly accepted behavior; decide other
  access/storage/error policies separately (section 6). Do not automatically
  reproduce existing failures.

Clean installation supersedes older demo-transition assumptions in the charter,
roadmap and checklist. It retains new-system backup/recovery, protected storage
and phone security. This document does not uninstall software or delete data.

## 2. Layer boundaries and technology choices

| Layer | Responsibility | Boundary |
| --- | --- | --- |
| React UI | Screens, navigation, input and rendering | No direct database access or authoritative calculations |
| API adapters | Browser/device HTTP contracts, authorization and validation | No embedded calculation engines or ad hoc storage access |
| Application/domain services | Rules, workflows and orchestration | No HTTP response objects or hard-coded installation paths |
| Repositories/adapters | Access reads, SQLite transactions, files and protected configuration | No UI decisions or independent domain-rule rewrites |
| Infrastructure | TLS/listeners, service lifecycle, backup coordination, packaging and updates | No new clinical rules or weakened access boundaries |

Split by responsibility, not arbitrary file counts or 50–200-line limits.
Measure worker/thread needs so blocking Access/database/analytics work does not
stall requests; an async label alone does not provide concurrency.

| Component | Direction | Proof before final selection |
| --- | --- | --- |
| API | FastAPI with validated models | Endpoints/envelopes, cookies, errors and streaming compatibility |
| Analytics | Python; pandas where useful | Nulls, booleans, dates, joins, duplicates, rounding and reference parity |
| Access reader | Evaluate pyodbc and a compatible Windows Access driver | Protected files/passwords, read-only access, bitness, service account and driver distribution/license requirements |
| SQLite | Python SQLite; SQLAlchemy only if useful | Models, foreign keys, WAL, transactions/types; old schemas are references, not mandatory demo-import formats |
| Password hashing | Bcrypt baseline | Fresh accounts, secure hashing and encoding/length edge cases |
| HTTP process | ASGI server such as Uvicorn | Production lifecycle, TLS, shutdown and separate phone listener |
| Packaging | Frozen executable and/or bundled runtime | Clean Windows/offline dependencies, startup, antivirus, service and recovery behavior |
| Service wrapper | WinSW baseline | Identity, ACLs, recovery and certificates; change wrapper only if necessary |

Select supported compatible versions during feasibility and pin the tested
release. Imported fixed versions are not an approved lockfile. This document
installs no runtime or package.

## 3. Modules, capabilities and resources

Use 07's register of 93 source files, 72 browser APIs, seven device APIs and six
SPA system states. These are not six URL routes; counts do not prove runtime
availability or permissions.

| Target location | Responsibility and existing capabilities |
| --- | --- |
| frontend/ | Existing views, auth context, API utility, types/assets; navigation, responsive shell, error boundary, dialogs and print portals |
| backend/app/api/ | Separate browser/device auth and HTTP adapters; downloads/exports and command adapters |
| backend/app/services/clinical/ | Performance Overview/KPIs, cross-checks, targets/Mx-ID, EDB and clinical reporting |
| backend/app/services/logistics/ | Receipt/issue/consumption replay, stores, lots, expiry, summaries and SOH |
| backend/app/services/data_sources/ | Discovery, selection, loading/reset, consistent dataset publication, cutoff and cache lifecycle |
| backend/app/services/clients/ | Search/details, untested clients, NS views and archived/inactive registry |
| backend/app/services/identity/ | First-admin setup, login/logout/me, activation/account/role/permission management, sessions and audit viewer support |
| backend/app/services/outreach/ | Separate SQLite operations/projections; Summary/Records, options/filters, status/audit; phone enrollment/revoke/retire, trust, renewal, sync and Outreach-only backup |
| backend/app/services/supervision/ | Finding snapshots, comments, draft/issued state, conflicts, workbook and print |
| backend/app/services/documents/ | List/search/upload/download/delete and file/metadata lifecycle |
| backend/app/services/backup/ | Complete backup, protected setup, catalog/scheduling, verification, restore and recovery |
| backend/app/repositories/ | Access/SQLite/filesystem adapters, including registry CSV, reviews and document metadata |
| backend/app/core/ | Validated configuration, shared errors and security utilities |
| backend/tests/ | Isolated/sanitized fixtures, parity, contracts and native evidence |
| resources/ | Versioned runtime catalogs, targets and EDB files, owned as below |
| deployment/ | Frontend/runtime packaging, SPA/static assets/favicon, TLS/service, clean installation, setup and recovery |
| docs/ | Decisions, contracts, evidence and operator guides |

Account for every registration in 07: retain its required capability/contract or
record an agreed replacement/removal. Parameters, envelopes and access rules
still need detailed specifications. Trace active calls rather than copying old
files: 07 identifies unused-looking loadMISTables/loadLMISTables definitions;
current loading uses data-source-service. Definition presence or a development
preview hook does not establish a production feature.

| Existing resource | Target owner/use |
| --- | --- |
| resources/98formatKPI.csv | Clinical identities/metadata, not executable calculation authority |
| resources/target.csv | Clinical targets with explicit year-resource selection |
| src/edb_column.csv, src/edb_logic.csv, src/edb_output_format.csv | Clinical/EDB service and formatter; package as runtime resources |
| Cross-check specification workbook | Reference; runtime checks remain implemented code, not dynamically executed Excel |
| resources/office-deployment.json | Validated deployment/infrastructure policy |
| src/index.css and fonts | Frontend styling/build |

07 records Google-hosted Inter, Space Grotesk and JetBrains Mono with fallbacks.
Choose local/bundled or remote fonts and define offline appearance; this remains
open. Build an asset manifest: no public/ folder exists in the inventory.
Generated Node server.cjs/lan-restore.cjs are not reusable Python builds.
Keep runtime data/keys external to code and sensitive fixtures out of releases.

## 4. Contract and interface preservation

Extend 07 into contracts covering method/URL/parameters, multipart names, JSON
names/types, accepted status/error behavior, cookies/protocol/expiry/inactivity,
permissions, loading/cutoff, concurrency, downloads and print/export layout.
Preserve consumed camelCase, rounding, quantities and missing values; do not cap
achievementRate at 100 or force all metrics to integers. Known problematic
responses follow section 6: explicitly select changes and their frontend handling.

### Browser and device connections

- Browser: same-origin /api, including /api/outreach and /api/lan-backups. Retain
  applicable global authentication, setup/login exemptions, backup gates and
  route/handler checks. Local guard listings alone are not the access policy.
- Phone: separate HTTPS /api/v1 listener/application and device credentials;
  browser cookies cannot authorize sync/trust. Share services behind adapters,
  not authentication policies.
- QR v1 requires phone HTTPS 3443; browser HTTPS is configurable with current
  enabled default 3444. Do not promise unchanged phone compatibility while
  freely changing its port.
- Keep explicit enablement: the inventoried device listener defaults disabled;
  routes depend on runtime services. Infrastructure owns listeners/TLS/lifecycle,
  Outreach owns device workflows, identity owns browser sessions.

### Screens and outputs

- Preserve screens, navigation, filters, charts, icons, styling and mobile/
  compact behavior from 02, including current mobile hiding of full Performance
  Overview and EDB.
- Keep clinical audit, target/Mx-ID, EDB, LMIS SOH, main-review and supervision
  outputs distinct, preserving layout, pagination, filenames and contents.
- Supervision has four workbook sheets: Data Validation, Target Achievement,
  LMIS SOH and Error Code Details. Keep print layout and aggregate-only findings
  distinct from actual client-code details. Reviews are snapshots/comments with
  stale-version protection and read-only issued state, not clinical-record editing.
- Keep backup-dialog status/manual creation separate from backend/CLI restore
  and recovery; no new browser restore button is selected.
- The unconnected Mapping button is not an implemented map feature to reproduce.

Reference screenshots/files/layouts are later capture work, not a reason to
reopen completed existing-system documentation.

## 5. Data, lifecycle and backup

MIS/LMIS are read-only: no source writes, schema changes or CREATE INDEX.
Define private derived data/in-memory index lifecycle and parity. Fresh stores
follow section 1; an ORM or clean build does not require arbitrary schema changes.
Use isolated mutable stores: different ports do not make concurrent writes to
production accounts, Outreach, reviews, documents or backup catalogs safe.

### Loading and restart

- Retain Issue 16 startup and supported manual loading. Attempt the configured
  pair; missing/partial/invalid paths or load failure leave application/login
  available for manual recovery with a diagnostic.
- Never publish half a startup pair. On failed manual loading or preparation/
  serialization, retain previous MIS, LMIS and cutoff together. Publish a
  successful prepared pair and its cutoff consistently.
- Restart clears sessions and allows configured sources to load again.
  Concurrent-request and manual-cutoff persistence details remain design work;
  08 does not establish all such cases.

| State/store | Owner and lifecycle |
| --- | --- |
| Parsed datasets/indexes/caches in RAM | data_sources/ with clinical/logistics; rebuild from configured sources and coordinate invalidation/publication |
| Cutoff in RAM | data_sources/; rebuild with datasets; manual-override persistence unconfirmed |
| Sessions/permission cache in RAM | identity/; login after restart; invalidation differs from accepted mapped-role refresh |
| dashboard.selectedLocalMis / dashboard.selectedLocalLmis localStorage | Frontend selection preferences surviving reload; validate against server-approved sources, not an authoritative dataset store |
| Auth cookie | Auth context plus identity/API security policy; no full clinical data in localStorage |
| Accounts/audit and separate Outreach SQLite | Respective repositories; fresh initially, persistent during normal operation |
| Documents/metadata, reviews and registry CSV | Domain/filesystem adapters; persistence, file/metadata consistency and review concurrency |
| Catalog/scheduling state and encrypted archives | Backup/Outreach plus protected storage; persistent, scope-specific artifacts |

Use one validated account path for login and complete-backup capture. This
resolves 07's LAN_AUTH_DB_PATH versus LAN_USERS_PATH-derived ambiguity in the
new design, without claiming an installed backup failed.

### Backup scopes

| Artifact | Scope/responsibility |
| --- | --- |
| Complete-dashboard archive | Selected MIS/LMIS and applicable accounts, reviews, documents, registry and Outreach data; backup/ owns protected setup, verification, writer coordination, schedule/catch-up, retention, catalog, restore/recovery |
| Outreach-only backup | Outreach database and associated metadata; Outreach owns the capability, sharing low-level utilities where appropriate; cannot restore unrelated dashboard stores |
| Old update recovery copies | Historical selective file recovery, not complete backups or required demo-import inputs |

Catalog/scheduling/coordination are service duties, not extra archive data groups.
Capture the catalog only if an explicit format requirement selects it. Distinguish
status, scope, catalogs and restore entry points even with shared utilities or
directories. Retain protected recovery material; exclude private security
material from ordinary packages. Shared locations do not establish archive contents.

### Outreach reporting and privacy

Keep separate SQLite with no MIS linkage. Use encounter visit_date rather than
upload time; count active current encounters, not retries, operations or unique
people. Retain soft deletion, labels, month/worker/hotspot filters, Summary/Records,
drill-down, search and pagination. Routine reports omit client codes, remarks,
coordinates, raw operations and secrets; sharing the operational database does
not grant reporting access to sensitive fields. Keep pending operations/retry
acknowledgements durable during normal operation; old demo operations need not
be imported.

## 6. Authentication and existing findings

Retain cookie-based browser sessions and separate device credentials; JWT is not
selected. Preserve accepted access boundaries and explicitly decide mixed
legacy-role/permission issues below. Retain protected TLS/keys, service ACLs,
certificate validation/pinning, signed renewal/recovery boundaries, rate/payload
limits and accepted wire fixtures. Enrollment stays QR-only, five-minute,
one-use with full certificate pinning; clean setup may create fresh identities.

Use 08's labels and finding IDs. Characterizing existing behavior does not approve
a fault as new policy.

| Disposition / finding | Target treatment |
| --- | --- |
| Keep: BEH-01/02/06 calculations | Section 1 preserves current counts and LMIS results; revise rules after architecture completion |
| Keep: mapped-role refresh portion of BEH-04 | Existing-session role access may require sign-out/sign-in; permission-cache invalidation is distinct |
| Keep: loading/restart | Section 5 retains previous datasets/cutoff and accepted state on failure |
| Decide: BEH-03/04/05 access | Separately decide disabled-session access, alphabetical multi-role mapping and custom view_clinical versus legacy-role denial; role-refresh acceptance does not approve these |
| Decide: BEH-09/12 backups | Preserve working backup/restore, not undefined-helper/async-inventory failures; specify new failure handling |
| Decide: BEH-10 file/metadata | Select consistent failed-upload outcomes: rollback, cleanup or recoverable state; orphan files are not silently adopted |
| Decide: BEH-11 review errors | Keep the prior draft; distinguish validation/storage errors and select response/frontend handling instead of automatically copying HTTP 400 |
| Selected correction: BEH-07 path | Shared validated login/backup configuration in section 5; old custom-path coverage remains unconfirmed |
| Engineering practice: BEH-08 | Isolate fixtures from real stores; test-ordering faults are not product features |
| Unconfirmed runtime behavior | Full access combinations, current successful full restore, rendered UI/exports and live enabled phone/native behavior retain their evidence limits |

Expanded password rules, audit events/retention/tamper evidence and security-policy
changes remain separate scope decisions. Hashing audit fields is not a
cryptographic signature or immutable storage; no legal compliance certification
is claimed. This record does not fix/test the old application or reopen baseline
documentation.

## 7. Reporting-year configuration

Provide configuration/setup year selection; controls, permissions and persistence
remain to be designed. Centralize year bounds, source matching and target/resource
selection. Preserve equivalent 2026 results first, then establish another year
using its own resources and date/timezone, January/December and client-prefix cases.

The existing target CSV's 2026/internal total2026 mapping cannot supply 2027
targets through CURRENT_YEAR alone. Select real year-specific resources and
handle unavailable ones explicitly, without silently reusing 2026 targets.
Parameterization does not authorize early changes to counting, eligibility or
formulas; those revisions wait until the architecture is finished.

## 8. Parity and performance proof

References record input hashes, source checkpoint, runtime version, secret-free
configuration, fixed date/timezone, filters, outputs and known defects. Review
matching old behavior separately from business correctness. Compare catalog
indicators, required UI helper metrics, demographics, cross-check details,
targets, LMIS lots/alerts, prints/exports and workflows; explain differences.

Measure cold/warm timings and memory on the same hardware/data/state. No imported
percentage speed gain, one-minute year change or uptime guarantee is established.
Keep evidence gaps labelled; reference capture does not require all old features
to pass before documentation can be considered complete.

## 9. Feasibility gate before full rebuild

- Read protected Access copies safely: passwords, read-only access, driver
  distribution and service-account behavior.
- Reproduce one loading/calculation/API/unchanged-UI slice.
- Demonstrate fresh accounts/stores, bcrypt and allowed/denied access.
- Pass selected phone-contract fixtures without changing Android protocol.
- Package/run under the target Windows service account; demonstrate trusted
  HTTPS, clean shutdown/startup, paths and recovery.
- Measure the operating envelope, review risks and re-estimate the roadmap.

Resolve failed proofs or revisit technology. Architecture agreement is not an
irrevocable implementation choice or native acceptance.

## 10. Decisions still open

| Decision | Remaining work |
| --- | --- |
| Python/runtime dependencies | Compatibility/support review and tested pins |
| Access adapter | Driver, license, installation, bitness and protected-file proof |
| Frozen executable vs bundled runtime | Native packaging/update/recovery rehearsal |
| WinSW alternatives | Only if retaining it cannot meet requirements |
| Authorization policy | Resolve distinct BEH-03/04/05 questions in section 6 |
| File/metadata failures | Select BEH-10 consistency/recovery semantics |
| Storage errors | Select BEH-11 responses and frontend handling |
| Year setup | Controls, permissions, persistence and year resources |
| Clean installation | Packaging, accounts/configuration, fresh phone enrollment and new-system backup/recovery; no demo migration |
| Fonts | Bundled/local vs remote and offline appearance |
| Expanded security/audit | Explicit scope and compatibility decisions |
| Schedule/resources/pilot | Re-estimate after feasibility; agree before production work |

Direction and comparisons with 02/07/08 are finalized. Detailed decisions and
future technical proofs remain open without reopening that documentation.

## 11. Revision record

| Version | Date | Change |
| --- | --- | --- |
| 1.1 | 2026-11-23 | Reconciled proposed architecture and feasibility boundaries |
| 1.2 | 2026-11-24 | Recorded owner KPI, interface/export, in-place transition and year-configuration decisions; identified Outreach linkage clarification and other undecided details |
| 1.3 | 2026-11-24 | Superseded the demo in-place transition with clean installation; demo data/account migration not required; withdrew MIS-Outreach linkage and retained separate Outreach SQLite |
| 1.4 | 2026-11-24 | Confirmed Client Services module ownership; finalized decisions from the 02 comparison while retaining explicit 07/08 review and implementation boundaries |
| 1.5 | 2026-11-24 | Incorporated approved 07 comparison findings: connection boundaries, state/restart ownership, runtime resources/fonts, shared account path, distinct backup scopes and inventory-to-module mapping; 08 comparison remains pending |
| 1.6 | 2026-11-24 | Applied approved consistency corrections: new-system terminology, archive contents versus backup-service duties, explicit Outreach reporting/privacy rules; aligned 02 clean-install scope and 07 inventory status |
| 1.7 | 2026-11-24 | Incorporated approved 08 comparison: keep/design-decision/unconfirmed dispositions, calculation examples, permission distinctions, backup/document/error handling boundaries and explicit loading recovery; completed 02/07/08 document comparisons |
| 1.8 | 2026-11-24 | Compacted repeated decisions and module maps; retained requirements, finding dispositions, evidence limits, open decisions and revision history; rechecked against 02 |
