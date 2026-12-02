# Rebuild roadmap and validation gates

Version: 2.0
Updated: 25 November 2026  
Status: Roadmap definition complete. Phases 1-12 and their completion conditions are defined, not implemented. Detailed design decisions, feasibility, execution and release acceptance remain pending.

Read [01 — Charter](01_PROJECT_CHARTER_Dashboard_Rebuild.md),
[02 — Baseline](02_Existing_Heart.md) and
[03 — Architecture](03_Target_Architecture.md).

## Purpose and roadmap revision

This roadmap explains how to develop the new system defined in 03, starting with
the architectural foundations and expanding module by module. Replacing the old
demo is a final deployment activity, not the organizing principle of development.

Phases 1-12 below are the single active development-to-release sequence. They
supersede the old week-based draft, reconciled in the closing reference note.
All build, verification, installation and rollout activities describe future work;
this document update performs none of them. Roadmap completion does not close
technical decisions, certify the old application or authorize production actions.

| Phase | Purpose | Main result |
| --- | --- | --- |
| 1 | Prove the technical approach | Small working slice and native feasibility decision |
| 2 | Establish shared foundations | Configuration, layers, storage, errors and build conventions |
| 3 | Identity and access | Fresh accounts, sessions, role/permission policy and guards |
| 4 | Data access and loading | Read-only sources and consistent automatic/manual loading |
| 5 | Calculation services | Preserved clinical, logistics, checks, and targets results (EDB dropped) |
| 6 | Core interface and reports | Connected retained views and distinct outputs |
| 7 | Supporting modules | Client Services, Documents and Supervision |
| 8 | Outreach and phones | Separate storage, security, sync, reports and scoped backup |
| 9 | Complete backup and recovery | Verified encrypted multi-store archives and controlled restore |
| 10 | Packaging, installation and updates | Offline candidate, guided setup and data-preserving maintenance |
| 11 | Integrated acceptance and recovery rehearsal | Evidence for the exact installed candidate as a whole |
| 12 | Operator readiness, pilot and rollout | Reviewed release decision, controlled use and handover |

Dependencies describe what a feature needs, not a requirement to postpone all
integration until a phase ends. Build and verify small complete slices when their
inputs are ready. Define a later consumer's interface early without claiming its
implementation is complete. Reuse valid earlier evidence; repeat affected checks
when code, configuration, dependencies or supported operating conditions change.

## Phase 1 - Prove the technical approach

**Goal:** demonstrate that the proposed architecture in 03 can work on the target
Windows setup before committing to the full rebuild. Build a small working
example with representative features, then expand useful parts in later phases.
Experimental code may need revision before it becomes the shared foundation.

### Preparation

- Select a representative existing calculation and retained React view. Record
  the required inputs, expected output, permissions and pass conditions before
  implementation; their exact selection remains open.
- Use 02, 07 and 08 as the completed existing-system documentation. Capture only
  the additional references needed for these proofs, with source/runtime identity,
  input hashes, configuration and a fixed date/timezone where relevant.
- Create the separate proof project/repository following 03's layer boundaries.
  Use protected input copies and isolated fresh writable stores, certificates
  and service settings; do not alter the installed demo or its data.
- Identify the minimum application shell and real API responses needed by the
  selected view. Unbuilt modules must not prevent this proof from running; mark
  their controls unavailable rather than fabricate successful data responses.

### Build and verify the example

| Part | Small proof | Required result |
| --- | --- | --- |
| Data access | Read a representative protected MIS/LMIS pair through the proposed Python Access adapter | Required tables/types are readable without changing the source files; driver, password, bitness and driver licensing/distribution requirements are recorded |
| Service logic | Reproduce one representative existing calculation | Output matches the recorded current executable behavior for the selected cases; no KPI-rule revision is introduced |
| API | Return the result through FastAPI | Selected request/response fields, types, missing values and errors work with the retained frontend |
| Screen | Connect one retained React view to the new API | The result travels through data access, service and API layers and displays correctly |
| Basic security | Create a fresh account with bcrypt password hashing and demonstrate login/session and allowed/denied access | Passwords are stored as hashes and verified correctly, with selected encoding/length edge cases; protected calls are enforced by the backend; this is a proof, not complete account/role administration |
| Windows operation | Package and run using the WinSW baseline under the intended Windows service account with trusted HTTPS; evaluate another wrapper only if WinSW cannot meet requirements | The selected package runs on an isolated clean Windows setup with documented offline prerequisites; protected-file access, configuration paths, startup, shutdown, restart and recovery work in the native environment |
| Phone contracts | Exercise selected accepted device-contract examples against the proposed backend | Separate device authentication and selected response contracts work without changing the Android protocol; fixture results do not establish full live-phone acceptance |

Plan phone-proof isolation explicitly: QR v1 requires device HTTPS port 3443.
Use an isolated host/environment for any listener proof that would conflict with
an existing phone service; do not stop or replace the demo listener as part of
this proof. A different test port or fixture-only result cannot establish live
QR/Android compatibility. Record which contract checks use fixtures and which
use native listeners.

For each feature, define behavior first, then implement its necessary data access,
service logic, API and screen. Verify each part while building and then the complete
flow. Not every proof needs a new database, API or screen. Packaging and contract
proofs are supporting checks, not full operational modules.

### Deliverables and completion decision

- A runnable example with clear layer boundaries and reproducible build/run steps.
- Recorded expected/actual results, including native versus fixture evidence,
  failures, limitations and basic timing/memory observations.
- Tested technology choices and pinned dependency versions, including the Access
  adapter/driver and packaging approach; record remaining installation constraints.
- A reviewed decision to proceed, adjust the approach or resolve failed proofs.

**Phase 1 is complete when the critical proofs meet their recorded pass conditions
and remaining risks are understood and documented.** Resolve a failed critical
proof or revisit the relevant technology before full development. This does not
establish complete feature parity or production readiness. Full identity, data
loading, clinical/LMIS, Outreach and operational modules belong to later phases.
No phase is marked implemented by this document update.

## Phase 2 - Establish shared foundations

**Goal:** turn the successful Phase 1 approach into an organized, reusable base
for the modules in 03. In simple terms, prepare the common settings, storage rules
and connections before building the individual features.

**Dependency:** Phase 1's critical proofs and proceed decision. Review useful
proof code before incorporating it; do not assume all experimental code is ready
to become a permanent foundation.

### Planned scope

| Common part | Work to plan and implement in this phase | Result used by later modules |
| --- | --- | --- |
| Project structure | Establish 03's frontend, API, service, repository, resource, test and deployment boundaries | Clear ownership and a repeatable pattern for adding features |
| Configuration | Establish one validated settings approach for reporting year, source paths, application storage and operating settings | Modules read shared configuration rather than hard-coded years or installation paths |
| Storage conventions | Separate read-only MIS/LMIS adapters from fresh writable application stores; define initialization, schema-version and path conventions | Consistent data access and protected storage, including one validated account path shared with backup |
| API and errors | Define request validation, response/error conventions and frontend handling while preserving the consumed contracts in 03 | Features communicate consistently without silently changing required field names or response behavior |
| Logs and shared utilities | Establish diagnostic logging, shared errors and common security/configuration utilities | Useful troubleshooting without exposing passwords, keys or sensitive records |
| Build and development checks | Establish pinned dependencies, repeatable build/start instructions and isolated test setup | Later modules can be developed and checked without touching the installed demo or real writable stores |

Keep same-origin browser /api connections and cookie-based browser sessions
distinct from the separate HTTPS /api/v1 device interface and its credentials.
Shared utilities must not merge those authentication policies. Plan the setup/
login exemptions and applicable global, backup and route guards consistently
with 03; complete identity workflows remain in Phase 3.

Define the shared interface through which later backup coordination will guard
affected requests and writers. Actual backup state, write barriers and their
integration are implemented and verified with the owning backup capability:
Phase 8 Part 5 for Outreach-only snapshots, and the later complete-dashboard
backup phase for coordination across all included stores. Earlier phases
use isolated development stores and must not claim full backup protection or
substitute an always-allow placeholder for the final operational control.

Distinguish configuration errors that prevent safe startup from recoverable
MIS/LMIS source configuration/loading errors. Missing, partial or invalid source
paths and failed loads must leave the application/login available with a
diagnostic. Full manual source recovery is completed in Phase 4; Phase 2 defines
this boundary without treating every invalid setting as a fatal startup error.

Map common error conventions to 03 section 6 and 08's finding IDs. Retain accepted
behavior and record decisions for unresolved access/storage errors before the
affected feature is implemented. In particular, BEH-03/04/05 access issues,
BEH-09/12 backup failures, BEH-10 file/metadata consistency and BEH-11 review
errors are not automatically copied as new policy. Common response conventions
must not silently override required contracts; selected changes include their
frontend handling. This work does not fix or retest the existing dashboard.

Define shared state ownership conventions: datasets/indexes/caches, cutoff and
sessions in memory versus persistent application stores and frontend selection
preferences. Follow 03's lifecycle map; do not treat browser preferences as the
authoritative dataset or resolve unconfirmed persistence behavior by assumption.
Detailed publication, invalidation, restart and concurrency behavior is completed
with the owning modules.

Establish a runtime-resource and asset manifest covering the KPI catalog,
year-specific targets, ~~EDB CSVs~~ (EDB dropped), deployment policy and frontend styling/assets.
Preserve the distinction between catalog metadata and executable calculations.
Decide and record the font/offline-appearance approach left open in 03, including
local/bundled versus remote fonts and expected offline rendering. Do not assume a public/
folder exists or reuse generated Node bundles as Python builds. Keep runtime
stores and private keys outside application code and ordinary release packages.

Reporting-year configuration here establishes the shared mechanism. Detailed
source/year matching is completed in Phase 4, calculation/resource use in Phase 5,
and setup controls, permissions and setting persistence in Phase 6. No silent
reuse of another year's targets or change to KPI formulas is authorized.

Define the behavior and boundaries of each common part first, implement only its
necessary layers, and verify it as it is built. Exercise the integrated foundation
with a small example using configuration, data access, service logic, API and the
retained interface where applicable. No new screen is required solely to prove
logging, storage conventions or packaging.

Establish the minimum reusable frontend shell needed by the current phase, with
explicit unavailable-feature states. Later modules are connected as they are
built; the retained App must not require all old endpoints to exist before an
early workflow can run. Keep fixtures clearly labelled in isolated tests; they
are not successful product responses for unfinished features.

### Deliverables and completion conditions

- A reusable project structure with documented module, state and resource ownership
  and separate browser/device authentication boundaries.
- Working shared configuration, storage/path conventions, API/error handling,
  diagnostics and repeatable build/run instructions.
- An isolated verification setup and a small working example showing that these
  common parts work together, including invalid-configuration and error cases.
- A runtime-resource/asset manifest and recorded results, finding dispositions
  and remaining decisions, with clear guidance for adding the next module.

**Phase 2 is complete when the example uses the shared foundations successfully
and later modules can follow the same documented pattern.** This establishes the
base, not a finished dashboard. Full login/session/permission management belongs
to Phase 3; complete automatic/manual MIS/LMIS loading belongs to Phase 4. Detailed
schemas and workflows are developed with their owning modules rather than all
being implemented here. No implementation is performed by this roadmap update.

## Phase 3 - Build identity and access

**Goal:** provide the account, session and authorization module that later
features use to identify people and control their actions. Build on Phase 2's
shared configuration, storage, API/error conventions and security boundaries.
Use fresh application accounts; importing demo identities is not required.

### Decisions before implementation

Record an intended access matrix for the relevant journeys and endpoints, using
02 and 07's inventory and 03 section 6/08's findings. Route-local guard names or
visible frontend controls alone do not establish effective access. Resolve:

- **BEH-03:** what happens to an existing session when its account is disabled.
- **BEH-04:** how multiple assigned roles combine and how any required legacy
  mapping is selected; alphabetical role selection is not automatically approved.
- **BEH-05:** which policy applies when a granted permission conflicts with a
  legacy role guard.

The accepted mapped-role refresh limitation remains: some role changes may
require sign-out/sign-in. This does not approve disabled-session access or
decide multi-role behavior. Permission-cache invalidation is distinct and must
follow the selected policy. These questions remain open until explicitly decided;
adding this phase does not select their answers.

### Planned build order

| Order | Part | Planned scope |
| --- | --- | --- |
| 1 | Behavior and access rules | Define allowed/denied actions, setup exemptions, account/session lifecycle and the unresolved decisions above |
| 2 | Storage/data access | Define fresh SQLite accounts, bcrypt hashes, active state, roles, permissions, assignments and management audit records, using Phase 2's shared account path and schema-version conventions |
| 3 | Service logic | First-admin setup, login/logout/me, cookie sessions, account creation/update/activation/disable/delete, role management/assignment, permission management and management audit retrieval |
| 4 | APIs and guards | Specify and implement only the identity contracts from 07: setup-status/setup-first-admin, login/logout/me, users, roles, permissions, assignments and management audit; include shared authentication and applicable endpoint checks; other modules implement their own endpoints later |
| 5 | Screens | Connect retained login/first-admin, user management, role management and audit interfaces through the minimum shell from Phase 2; keep visibility consistent with backend policy and unbuilt modules explicitly unavailable |
| 6 | Integrated verification | Check the complete account/session/access journeys, their failure cases and persistent versus restart-cleared state |

Develop small working features through their necessary layers and verify each
part while building, followed by the complete flow. Preserve cookie sessions,
protocol binding, secure/HttpOnly HTTPS cookie behavior, the existing 15-minute
server session TTL and five-minute frontend inactivity lock. Restart clears
sessions while fresh-system accounts and assignments persist. JWT is not selected.
First-admin setup must not remain available after successful initialization.

Retain account/role/permission management and audit-viewer capabilities without
inventing an Admin/Manager/User replacement model. Expanded password policy,
audit events/retention and other security-policy changes require separate scope
decisions. Authorized dashboard users create/manage enrollment QR codes and phone
management actions through authenticated browser APIs when Outreach is built.
Phones pair through the separate device pairing contract; browser cookies do not
authorize phone pairing, sync or trust requests. Pairing and subsequent device
authentication remain separate Outreach responsibilities.
Later modules apply the shared browser authorization to their own endpoints;
their full access verification is not claimed by this phase alone.

### Deliverables and completion conditions

- A documented access matrix and explicit dispositions for BEH-03/04/05,
  distinguishing the accepted refresh limitation from other decisions.
- A working fresh account/role/permission store, identity services, browser APIs
  and connected account-management interfaces.
- Reusable authentication and authorization checks for later modules, with
  management audit records and viewer support.
- Recorded checks covering first-admin setup/repeated-setup refusal, valid and
  invalid login, anonymous/denied calls, logout, expiry/inactivity, restart,
  persistence, account disablement, multiple roles and role/permission changes
  according to the selected policies. Verify backend denial independently of UI
  hiding and do not label a characterization of an old defect as acceptance.

**Phase 3 is complete when the identity workflows and selected access rules work
together through storage, services, APIs and screens, and later modules can use
the shared guards.** This does not certify permissions for features not yet built
or complete phone authentication. This roadmap update performs no implementation.

## Phase 4 - Build data access and loading

**Goal:** provide reliable, read-only MIS/LMIS datasets for the dashboard modules.
Build on Phase 1's Access proof, Phase 2's configuration/state conventions and
Phase 3's authentication/authorization. Full clinical and logistics calculations
are developed in Phase 5; use the small Phase 1 calculation to demonstrate the
loading connection without making Phase 4 depend on unfinished engines.

### Decisions before implementation

Define source discovery/selection, configured paths, reporting-year/source
matching, table/type expectations, cutoff rules, warnings and reset behavior
from 02, 03 and the active paths identified in 07/08. Reuse 08's representative
schema metadata, keeping wider office compatibility unconfirmed. Define request,
response and permission contracts for each supported loading operation rather
than assuming automatic, pair and individual/manual routes have identical internals.

Explicitly decide manual-cutoff persistence across restart and concurrent
load/cutoff request behavior. Specify how a prepared dataset snapshot is selected
by requests and how stale results/caches are avoided. These details remain open
in 03; this phase description does not select answers by assumption.

Measure whether Access reading, preparation and the representative calculation
block login or other available API requests during loading. Select and verify
worker/thread execution as needed using the approach investigated in Phase 1;
an async function declaration alone does not establish responsiveness. Record
the input size, hardware and observed request timings. Full-engine responsiveness
is verified again when the Phase 5 calculations are integrated.

### Planned build order

| Order | Part | Planned scope |
| --- | --- | --- |
| 1 | Behavior and contracts | Define source selection, year checks, cutoff/status/warning responses, allowed actions and loading/reset failure outcomes |
| 2 | Data access | Build read-only Access adapters using the proved technology; preserve required tables/aliases, types, dates and missing values; never write to or create indexes in the source databases |
| 3 | Loading service | Discover approved sources, prepare datasets, coordinate pair/cutoff publication and cache/index lifecycle, and support configured startup and existing manual-loading capabilities |
| 4 | APIs and guards | Provide source discovery, loading/reload, status, cutoff and reset contracts from 07, applying Phase 3's selected access policy and Phase 2's errors/configuration conventions |
| 5 | Screens | Connect retained source-selection/setup controls, source status/warnings and cutoff controls through the available application shell; later dashboards remain explicitly unavailable until built |
| 6 | Integrated verification | Exercise valid startup/manual loads, restart, warnings, failed replacements and the selected concurrency/cutoff-persistence rules on isolated inputs and stores |

Implement small working features through their necessary layers and verify each
part while building, then verify the complete source-loading flow.

### Loading and failure rules

- Keep MIS/LMIS source files read-only. Derived datasets, indexes and caches are
  separate application state with explicit ownership and invalidation.
- Attempt automatic loading at startup when the configured source pair is valid.
  Missing, partial or invalid source settings and load failures leave application/
  login available with a diagnostic and supported manual recovery.
- Preserve all existing loading options: automatic configured MIS/LMIS loading
  at startup, manual selection/loading of both files together through Database
  Setup, and the UI actions for loading MIS or LMIS individually. Manual loading
  is not synonymous with MIS-only operation.
- Never publish half a startup pair or half of a manual pair-loading operation.
  Prepare and publish a successful pair and its cutoff consistently. An explicit
  individual manual load is a separate supported operation: publish its prepared
  source together with the retained other source, if present, and the resulting
  cutoff/status consistently. On failed replacement or preparation/serialization,
  retain the entire previous accepted MIS, LMIS and cutoff state.
- If only one source is loaded, clearly identify the missing source and the
  affected unavailable outputs/checks; do not present MIS-LMIS reconciliation as
  complete. Loading the second source restores the applicable combined workflows
  after preparation/publication and existing consistency checks.
- Preserve Windows path-case behavior,
  source-folder validation, site warnings, date interpretation and cutoff meaning.
  Pair consistency does not prove the two files belong to the same site; do not
  turn a current warning into a universal hard-stop without an explicit decision.
- Distinguish the dashboard's cumulative cutoff through the selected month end
  from the selected-month MIS-LMIS reconciliation used by CCID 51-63. Preserve
  access to the data needed by both; do not apply cumulative filtering as a
  universal calculation period. Targets retain their separate semester rules (EDB dropped).
  Define this distinction in Phase 4's data/cutoff contract and carry it into
  Phase 5's calculation implementation and verification.
- Use Phase 2's configured reporting year for the selected source/year policy.
  Year matching does not authorize changing clinical eligibility or formulas,
  or silently supplying targets from another year.
- Treat browser filename selections as preferences validated against approved
  server sources, not the authoritative loaded dataset. Restart permits configured
  loading again; manual-cutoff persistence follows the decision recorded above.

### Deliverables and completion conditions

- A shared read-only source adapter and loading service with documented dataset,
  cutoff, index/cache and restart lifecycles.
- Source/loading/cutoff APIs and connected controls with backend access enforcement,
  diagnostics and manual recovery.
- Recorded results for valid startup/manual loading, missing/partial/invalid paths,
  case handling, read/parse/preparation failure, previous-state retention, restart,
  site warnings, allowed/denied actions, the selected concurrent-request rules
  and login/available-API responsiveness during loading.
- A demonstrated flow from loaded data through the representative Phase 1
  calculation/API/view, without claiming complete dashboard calculation parity.

**Phase 4 is complete when the selected sources can be loaded and consumed
consistently, failures preserve the required accepted state, and users can inspect
status and recover through the supported controls.** Later clinical/logistics
services consume this module; their full calculations, outputs and performance
are verified in their own phases. This update records roadmap work only and
performs no implementation or application testing.

## Phase 5 - Build calculation services

**Goal:** turn Phase 4's reliable datasets into the clinical, logistics,
cross-check, and target results required by 03. Build on the shared
configuration/resources from Phase 2 and authorization from Phase 3. Preserve
current executable clinical/KPI and LMIS calculation meaning; revise KPI rules
only after the new architecture is finished. Matching the existing implementation
is separate from certifying every business formula as correct.

**Note:** EDB (Electronic Data Book) verification feature has been dropped from project scope by owner decision. See docs/decisions/DECISION_DROP_EDB_FEATURE.md

### Scope and dependency order

| Order | Service group | Scope and dependencies |
| --- | --- | --- |
| 1 | Clinical and logistics | Develop these groups separately against Phase 4's dataset contract. Clinical includes the 98 catalog identities, required helper/legacy metrics, demographics and period outputs; logistics includes transaction replay, main/sub stores, lots, expiry, consumption, MOS and SOH result preparation |
| 2 | Cross-checks | Implement the 60 actual rule identities and details; MIS-LMIS rules use both sources and the required logistics quantities/mappings. Preserve CCID identity separately from display order |
| 3 | Targets | Combine clinical achievements with township/alias mappings, Mx-ID relationships and the correct reporting-year targets; preserve semester/annual/monthly comparison and remaining-target calculations |
| ~~4~~ | ~~EDB~~ | ~~Compare required clinical outputs against accepted EDB inputs using packaged column/logic/output resources and the selected semester~~ **DROPPED** |

The order describes prerequisites, not a requirement to finish every clinical
and logistics calculation before starting a dependent slice. Begin each dependent
feature when its required inputs/services are available. Do not invent continuous
R.No or CCID categories; use 02's identities and the actual executable definitions.

### Planned build order within each feature

| Order | Part | Planned scope |
| --- | --- | --- |
| 1 | Behavior and calculation contracts | Record exact inputs, filters/periods, outputs, permissions and representative expected results from the executable baseline; keep catalog/specification discrepancies visible |
| 2 | Data access | Consume consistent dataset snapshots from Phase 4 and versioned catalog/target resources; no new source writes or source-schema changes (EDB resources dropped) |
| 3 | Service logic | Implement calculations in their owning domain services, preserving types, dates, missing values, duplicates, aliases and rounding |
| 4 | APIs | Expose the required results through authorized contracts with the field names, shapes, quantities and errors needed by the retained interface |
| 5 | Representative views | Connect each available result group through its retained view as a working slice, using explicit unavailable states for unfinished features |
| 6 | Integrated verification | Compare selected outputs and edge cases against recorded references, then check integration with loading, cutoff changes, authorization and resource selection |

Verify each part while building and then the complete slice. API adapters return
results from services; they do not become a second calculation engine. Reuse
domain services for screens and report-data preparation rather than duplicating
formulas in frontend or export code. ~~EDB upload/validation and comparison contracts
belong here~~ (EDB dropped); complete report/export presentation and interface acceptance belong
to Phase 6. Representative screen connections are not a second UI redesign.

Map the calculation/result contracts explicitly to 07's existing endpoints:

| Existing endpoint | Phase 5 responsibility |
| --- | --- |
| GET /api/data | Clinical/dashboard result delivery with the required helper metrics and response structure |
| GET /api/lmis-data | Logistics result delivery, including required stock, lot, consumption and alert outputs |
| GET /api/audit-print-data | Cross-check/audit report-data preparation and delivery |
| GET /api/soh-print-data | Distinct SOH report-data preparation and delivery |
| ~~POST /api/edb-verify~~ | ~~Accepted EDB upload/validation and comparison-result contract~~ **DROPPED** |

Specify each consumed request/response and effective access policy before
implementation. Phase 5 verifies the result data; Phase 6 completes rendered
reports, print layout, export presentation and interface acceptance. Other
endpoint ownership remains with its feature phase; this map does not move
loading, Client Services or supervision workflows into Phase 5.

### Preservation and verification rules

- Preserve current row-count behavior where it differs from catalog prose,
  earliest-eligible HTS selection and exclusion order, positive-result code
  mapping, unknown/missing-client handling and required helper metrics.
- Preserve actual logistics replay, item/lot aliases, combined versus individual
  store balances, six-month consumption average, rounding, zero-consumption MOS,
  expiry windows and negative-lot options. SOH result preparation follows its
  distinct grouping/filtering rules rather than copying general UI totals.
- Preserve cross-check descriptions, counts, clues, detailed findings and
  selected-month MIS-LMIS comparisons. The workbook is a reference, not a
  replacement rule engine or authority to silently change executable behavior.
- Follow Phase 4's distinction between cumulative month-end dashboard cutoff,
  selected-month reconciliation and semester-based targets. ~~Preserve~~ (EDB dropped). Preserve
  undated-row behavior and record the reference date/timezone for date-sensitive
  results, especially expiry.
- Preserve achievement values above 100 where applicable, zero-clamped remaining
  targets, decimal quantities and missing values; do not force all results to
  integers or apply universal deduplication.
- Establish equivalent 2026 reference results first. Apply configured-year
  parameterization with matching source/resource selection and appropriate
  boundary/client-prefix cases; handle missing year-specific targets explicitly
  rather than silently reusing 2026. Parameterization does not authorize changes
  to eligibility, counting or formulas.
- Reuse recorded behavior cases where applicable and capture additional references
  as needed with input hashes, executable identity, secret-free configuration,
  selected period and known deviations. Label unavailable references and unresolved
  expectations; old test failures are not automatically new acceptance criteria.
- Keep 08's source-described, observed, known limitation/failure and unconfirmed
  labels when reusing its evidence. Record each case's execution boundary and
  identify new-system verification separately. An observed example does not prove
  every calculation or input, and a characterization pass for an accepted
  limitation is not independent business-rule correctness certification.
- Integrate real calculation preparation/cache invalidation with Phase 4 so a
  failed preparation retains the required accepted data/cutoff state. Verify
  consistency during load/cutoff changes and responsiveness with full engines.
  Measure cold/warm timing and memory on fixed inputs/hardware without promising
  an unmeasured performance gain.

### Deliverables and completion conditions

- Separate clinical, logistics, cross-check, and target services (EDB dropped) with documented
  input/output/resource contracts and consistent dataset consumption.
- Authorized result APIs and representative connected views for each service group.
- A coverage record accounting for all 98 catalog identities, required helpers,
  60 actual cross-checks and the agreed logistics/target output families (EDB dropped), with
  reference comparisons, edge cases and explained differences. Preserve reused
  evidence labels/boundaries and distinguish them from new implementation results.
- Recorded integration checks for loading/cutoff/resource changes, failed
  preparation, allowed/denied access, responsiveness and timing/memory.

**Phase 5 is complete when the agreed calculation outputs match the accepted
executable references, differences have explicit dispositions, and the services
work with the shared loading/access foundations.** Unavailable evidence must not
be labelled a pass; resolve it or obtain an explicit acceptance disposition for
the affected output. Full interface, print and export presentation are completed
in Phase 6. This is a roadmap definition only; no implementation or application
testing is performed by this document update.

## Phase 6 - Complete the core dashboard interface and reports

**Goal:** make Phase 5's calculation results fully usable through the retained
core dashboard screens, reports and exports. Build on Phase 2's frontend shell,
assets and API/error conventions, Phase 3's access controls and Phase 4's source/
cutoff controls. Extend the representative views already connected in Phase 5;
do not rebuild a second interface or introduce separate calculation formulas.

### Scope and dependencies

Complete Clinical Performance Overview, Logistics, data-quality cross-checks,
and Targets/Mx-ID views (EDB dropped) and their corresponding core print/download outputs.
Complete reporting-year setup controls and their permission/persistence behavior,
using Phase 2's configuration mechanism, Phase 3's access controls, Phase 4's
source/year policy and Phase 5's resource/calculation rules.
Each workflow depends on its calculation/result contracts from Phase 5; it can
be developed once those inputs are available. The phase completion gate requires
the agreed core services and their integrated presentation to be ready together.

Client Services, documents and supervision remain for Phase 7. Their screens,
workflows and reports, including the four-sheet supervision workbook, are
completed with those modules. Outreach/phone management and backup/recovery
interfaces remain with their owning later phases. Unbuilt controls stay
explicitly unavailable; completing the core UI does not certify the full system.

### Planned build order

| Order | Part | Planned scope |
| --- | --- | --- |
| 1 | Behavior and presentation references | Capture required screens, navigation, filters, responsive behavior, report layouts, filenames and export contents using 02/03/07/08 and additional source-identified references; retain evidence limits where rendering was not observed |
| 2 | Data/service/API contracts | Confirm Phase 5 supplies every field needed by core screens/reports. Complete missing report-data adapters through their owning services and preserve consumed names/types, request parameters, errors and authorization |
| 3 | Core screens | Complete the retained clinical/logistics/cross-check/target views (EDB dropped), charts/tables, filters, navigation and source/cutoff integration, including loading, empty, unavailable and error states |
| 3a | Reporting-year setup | Decide the setup control, authorized users and persistence policy before implementing the year-setting API/service connection and interface; integrate the selected year with source matching, resources and calculated results |
| 4 | Reports and exports | Complete the corresponding core print layouts and downloadable outputs, preserving distinct report types, contents, ordering, pagination, filenames and formatting |
| 5 | Integrated verification | Exercise complete user journeys from authenticated actions and source/period selection through displayed results, rendered print output and downloaded file contents on desktop/mobile layouts |

Use the common feature approach: define behavior first, then implement only the
necessary data access, services, API and screen layers. This phase normally
consumes existing datasets/results; it does not require a new database merely
to render a screen. Verify each part while building and then the full workflow.
Any API/service adjustment remains subject to Phase 5's calculation references.

### Interface and output rules

- Reporting-year setup must work without editing code. Record the selected
  control, permissions, persistence and activation behavior before implementation.
  Use the shared configuration/storage conventions; do not keep a second
  authoritative year in the frontend. Phase 4 defines source/loading transitions
  and Phase 5 defines calculation/resource behavior; connect and verify those
  contracts here rather than adding new formulas or silently changing the year
  of an already published dataset. If a setup decision requires a different
  contract, update the affected specification and reverify its integration.
  Clearly report unavailable year-specific sources/targets/resources without
  silently reusing another year's values. Retain the setting as designed across
  reload/restart and keep screen, source, period and result labels consistent.
- Retain React/TypeScript/Tailwind navigation, styling, icons, chart types, filters
  and responsive/compact behavior. Preserve the current mobile hiding of full
  Performance Overview (EDB dropped) rather than silently adding new mobile features.
- Use the selected Phase 2 font/asset approach and check the agreed offline
  appearance; do not assume external fonts are always available.
- Render results from shared domain services. Keep filters, period labels,
  source/cutoff status and displayed figures consistent across screen, print and
  export, respecting cumulative, selected-month and semester distinctions.
- Keep clinical audit, target/Mx-ID, and LMIS SOH reports distinct (EDB dropped). Match each
  output's required fields, quantities, rounding, missing values, grouping/sorting,
  page breaks, filenames and downloadable contents to its references.
- Complete the main-review export (`GET /api/export/pilot-review.xlsx`) in Phase 6
  as a distinct output built from dashboard data, with its own input/access and
  presentation contract. It does not depend on Phase 7's saved Supervision
  reviews and must not be replaced by the supervision workbook.
- Keep UI visibility aligned with the selected access policy and enforce access
  at backend endpoints, including report/export requests. Handle expired sessions
  and API failures through the shared conventions without displaying stale data
  as the newly selected source/period's successful result.
- Preserve evidence labels from 08. Existing response/container checks are not
  proof of rendered layout or full workbook contents; inspect these separately
  in the new implementation. Record unavailable references and resolve or obtain
  an explicit disposition for differences before accepting an affected output.

### Deliverables and completion conditions

- Fully connected core dashboard views, navigation, filters and source/cutoff
  controls with desktop/mobile, loading/empty/error and access behavior.
- Reporting-year setup with documented control, permission, persistence and
  activation decisions, connected to the shared configuration and backend policy.
- Core print/download outputs with documented contracts and verified rendered
  layouts and file contents, plus explicit ownership/dependencies for outputs
  completed with later modules.
- Recorded end-to-end journeys covering representative periods/sources, filters,
  cutoff changes, allowed/denied access, session expiry, failure states and
  consistency between calculated results, displayed figures and report contents.
- Recorded year-setup checks for authorized/denied changes, configured-year
  activation, reload/restart persistence, source/resource matching, missing
  year-specific resources and consistent screen/report results and labels.
- A reference/acceptance record separating inherited evidence, new visual/file
  checks, intentional differences and unresolved limitations.

**Phase 6 is complete when the agreed core dashboard workflows are usable and
their desktop/mobile behavior, rendered reports and downloaded outputs meet the
recorded references or explicit dispositions.** Later-module outputs are tracked
with their owners, not labelled complete here. This is core-dashboard acceptance,
not a release decision for the whole system. This document update defines roadmap
work only and performs no implementation or application testing.

## Phase 7 - Build supporting modules

Plan one module at a time: Client Services first, then Documents, then Supervision.
Within Client Services, the planned order is search/details, untested-client
lists, NS summary/details, then archived/inactive registry. These four parts
and their module-wide completion conditions are defined below, followed by Documents
Parts 1-3 and their combined completion conditions, then Supervision Parts 1-3
and their combined completion conditions. The overall Phase 7 gate follows the
module plans; subsequent phases are defined below. Completing a single module
does not complete the whole phase.

### Client Services Part 1 - Client search and details

**Goal:** let an authorized user find a client and view the existing information
from the loaded MIS dataset, retaining the interface and capabilities identified
in 02/03/07/08. Client Services owns this feature under services/clients/ in 03;
it reuses shared clinical rules rather than creating another calculation engine.

**Dependencies:** Phase 2's storage/API/error conventions and frontend shell,
Phase 3's selected authorization policy, Phase 4's consistent dataset access and
source lifecycle, and any required shared clinical services from Phase 5. Use
Phase 6's established interface conventions. Develop the feature once its actual
prerequisites are available; do not make search depend on unfinished registry,
document or supervision workflows.

#### Planned build order

| Order | Part | Planned scope |
| --- | --- | --- |
| 1 | Behavior and contracts | Record existing search inputs, matching/filter rules, displayed fields, result selection, detail information and effective permissions. Specify no matches, invalid input, missing client and unavailable-data behavior without inventing new search features |
| 2 | Data access | Read a consistent dataset from Phase 4 and reuse required clinical rules. No new client database, MIS/LMIS source writes or Outreach joins are introduced |
| 3 | Service logic | Separate client search from retrieving one client's details, preserving existing filters and returned information |
| 4 | APIs and guards | Specify and implement GET /api/client-search and GET /api/client-details from 07, preserving consumed parameters/response fields and enforcing Phase 3's selected policy on the backend |
| 5 | Screen | Connect the retained search/results/details interface with loading, empty, unavailable, error and mobile behavior, keeping UI visibility consistent with backend access |
| 6 | Integrated verification | Exercise search-to-details journeys, allowed/denied calls, input/no-match/missing-client cases and source changes; verify the selected result and displayed details correspond to the same accepted dataset |

Define behavior first, build only the necessary layers, verify each part while
building and then the full journey. Searching and viewing details are read-only;
this feature does not add client registration or clinical-record editing. Use
the existing loaded data and shared adapters rather than copying client records
to a new authoritative store. Old demo accounts/records need not be imported.

When sources change, coordinate results and detail selection with Phase 4's
dataset lifecycle. Do not present old search results/details as successful output
from the newly loaded source. Handle session expiry and API errors through the
shared conventions rather than bypassing access checks in the interface.

08 records selected search/access observations, but its client-details matrix
reached input validation only. It does not establish a successful full details
workflow or every filter/sort combination. Preserve those evidence limits,
capture required references without inventing missing behavior, and record
new-system verification separately. No testing/fix of the old application is
required to reopen or close its completed baseline documentation.

#### Deliverables and completion conditions

- Documented search/detail behavior, API contracts, permissions and reference
  fields, including explicit handling of unavailable evidence.
- Client search/detail data access and services, authorized APIs and connected
  retained interface with desktop/mobile and loading/empty/error behavior.
- Recorded end-to-end checks showing correct result-to-detail selection,
  backend allowed/denied access, input/failure handling, dataset-change consistency
  and read-only source preservation.

**Client Services Part 1 is complete when authorized users can find clients and
open the correct details, access and unavailable-data cases follow the selected
policy, and original source files remain unchanged.** Record and resolve or
explicitly disposition reference differences without claiming unobserved behavior
was already verified. Untested lists and NS views are defined in Parts 2-3 below;
archived/inactive registry is defined in Part 4. This roadmap addition performs no
implementation or application testing.

### Client Services Part 2 - Untested-client lists

**Goal:** reproduce the existing untested-client directory within Client Services,
using Phase 4's loaded MIS tables, Phase 3's selected access policy and the shared
configuration/interface conventions. Reuse suitable Part 1 utilities without
making this list depend on a completed archived registry or Outreach module.
No new client database, source writes or clinical-record editing is introduced.

#### Existing behavior to carry into the feature contract

Source review of server/routes.ts and src/components/UntestedClientsView.tsx
on 24 November establishes the following code paths, not runtime acceptance:

- Start with 01Client registration rows with a client code. Sum the Testing field
  from 02IService rows per trimmed, case-insensitive client code; include a
  registration when the total is strictly zero. No service rows also gives zero.
  Do not silently substitute a different test-history table, distinct-client
  counting, or a new eligibility formula. Specify missing/type handling from code
  when translating the JavaScript sum/comparison semantics.
- The route consumes loaded tables directly, without applying the dashboard's
  selected-month cutoff or a separate date filter. Phase 4 must expose the required
  unfiltered snapshot; do not automatically reuse cumulative KPI-filtered tables.
- Return code, name, age, risk, lastVisitedDate and lastVisitedRaw in the existing
  clients response. Last visit uses the latest valid service ISDate; the source
  uses exact code equality for this lookup, unlike normalized testing aggregation.
  Record this distinction before selecting any matching correction.
- Retain code/name search, risk filtering and desktop sorting by code, age or
  last visit. Desktop displays code, name, age, risk, last visit and a status flag;
  mobile uses the existing reduced layout. Summary cards use the full returned
  list, while table/list matches and CSV use the selected search/risk filters.
- The existing mapped-admin desktop interface generates CSV with Client Code,
  Client Name, Age, Risk Group and Last Visited Date. This is client-side generation,
  not an existing protected export endpoint or proof of backend export control.

#### Decisions before affected implementation

- The screen's "never received an HIV test" wording exceeds what the database
  establishes. Select wording that accurately describes recorded data coverage;
  do not claim lifetime history or change eligibility silently.
- The UI offers SPOUS, but the endpoint maps Risk1 to PWID, PWUD or Other only.
  Decide the intended label/filter behavior explicitly; do not invent a SPOUS
  mapping or silently treat this discrepancy as approved parity.
- Specify view versus export authorization using Phase 3's policy. Preserve the
  required export capability, but distinguish the current UI restriction from
  enforceable server access. Any server export contract or changed export policy
  requires an explicit design decision, not an assumed existing endpoint.
- Specify empty/unavailable-data presentation: the current route returns an empty
  clients list when no clinical tables are loaded. Distinguish that source fact
  from the new system's chosen diagnostic behavior through shared error conventions.

#### Planned build order

| Order | Part | Planned scope |
| --- | --- | --- |
| 1 | Behavior and contracts | Record the source-backed selection, dates, fields, counts, filters, sorting, CSV and access behavior; resolve the affected discrepancies above before implementing them |
| 2 | Data access | Read a consistent unfiltered MIS snapshot through Phase 4's read-only adapter; reuse existing client/service access without another authoritative store |
| 3 | Service logic | Implement untested selection and last-visit preparation in Client Services, preserving accepted calculation and matching semantics |
| 4 | API and guards | Implement GET /api/untested-clients with required fields/envelope and backend view authorization; implement any separately selected export contract only after its design decision |
| 5 | Screen and CSV | Connect the retained list, summary cards, search/risk filters, desktop sorting, mobile layout and filtered CSV capability, with selected access and empty/error behavior |
| 6 | Integrated verification | Check zero/nonzero testing totals, no-service clients, duplicate/missing/type/code-matching cases, last dates, filter/sort/count/CSV results, allowed/denied access and dataset changes |

Verify each necessary layer while building and then the complete list workflow.
Coordinate reloads with Phase 4 so old results are not shown as belonging to a new
source. No new date filter or correction of the old application is implied.

#### Deliverables and completion conditions

- A source-identified feature contract with explicit dispositions for wording,
  risk-filter discrepancies, matching differences and view/export access.
- A read-only untested-list service, authorized API and retained desktop/mobile
  interface with the selected filtered CSV behavior.
- Recorded new-system results for selection, dates, filters/sorting, full-list
  versus filtered counts, CSV contents, unavailable/error states, access and
  source-change consistency. Keep source-described behavior separate from
  demonstrated results; do not expand 08's limited endpoint evidence into a full pass.

**Client Services Part 2 is complete when the list and outputs follow the recorded
selection rules and explicit decisions, access is enforced as designed, and source
data remains unchanged.** Parts 3-4 and the combined module completion conditions are defined below.
This update defines roadmap work only; no implementation or application testing
is performed.

### Client Services Part 3 - NS summary and details

**Goal:** provide the existing PWID needle-syringe distribution/recollection
summary and detail views within Client Services. Use Phase 4's consistent loaded
MIS snapshot, Phase 3's selected access policy and the shared interface/API
conventions. Reuse suitable domain helpers without introducing new formulas,
source writes, a new client database or Outreach linkage.

#### Existing behavior and rules

Source review of server/routes.ts and src/components/NsStatusView.tsx on
24 November describes the following behavior, not a full runtime acceptance:

- Select 01Client rows with Risk1 strictly equal to 1 (PWID). The current map is
  keyed by the exact CCode value: duplicate keys replace the earlier entry and
  service matching does not normalize case or surrounding spaces. Preserve the
  source-backed identity/type semantics unless an explicit change is selected.
- Aggregate 02IService quantities per matched client. Distribution combines
  NSDist_3cc, NSDist_lds and "NSD 1cc"; recollection combines NSReturn_3cc,
  NSReturn_lds and "NR 1cc". Missing quantities follow existing fallback/type
  handling. PWID clients with no matched service retain zero totals.
- Use all service rows in the loaded tables; the endpoint applies no separate
  date or dashboard-cutoff filter. Consume the required unfiltered snapshot
  rather than silently borrowing cumulative KPI-filtered data.
- GET /api/ns-status returns clients with ccode, cname, totalDistributed and
  totalRecollected. Preserve consumed fields even though the current detail
  table displays client code rather than client name.
- The optional range parameter filters totalDistributed: <100, 100-200,
  200-300, 300-400, 400-500 and >500; no selection means all ranges. Existing
  middle ranges include both endpoints, so 200, 300 and 400 each qualify for two
  adjacent choices. Record this overlap explicitly; do not silently change it
  to exclusive boundaries. Unknown-range handling must be specified from source.
- Sort returned clients by distributed quantity descending. Summary shows the
  returned client count, distribution total and recollection total. It uses the
  same range-filtered response as the detail view, not a separate all-client total.
- Detail shows row number, client code, distribution, recollection and return
  percentage. Existing presentation calculates recollected/distributed x 100
  to one decimal when distribution is positive, otherwise 0.0. Do not introduce
  a cap at 100 or a second conflicting formula; assign reusable calculation/
  formatting responsibilities consistently with 03's layer boundaries.
- Retain the Summary/Distribution Detail tabs and responsive layout. No separate
  NS export capability or interactive sort action is selected merely because a
  sorting icon exists in the table header.

#### Planned build order

| Order | Part | Planned scope |
| --- | --- | --- |
| 1 | Behavior and contracts | Record PWID eligibility, exact-code matching, duplicate/type handling, quantity fields, range boundaries, summary scope, return-rate meaning and effective access; explicitly disposition any proposed correction before changing behavior |
| 2 | Data access | Read a consistent unfiltered client/service snapshot through Phase 4's read-only adapters |
| 3 | Service logic | Prepare per-client distribution/recollection results and range filtering/sorting in Client Services; reuse shared clinical helpers where appropriate |
| 4 | API and guards | Implement GET /api/ns-status and its optional range contract with required response fields and Phase 3's backend access enforcement |
| 5 | Screen | Connect Summary and Distribution Detail views, range selection, totals, return-rate display and responsive loading/empty/error behavior |
| 6 | Integrated verification | Check PWID-only selection, zero-service cases, quantity aggregation, exact-code/duplicate/missing/type cases, range boundary values, response order, filtered summary consistency, return rates, allowed/denied access and source changes |

Define behavior first, verify each necessary layer while building, and then the
complete workflow. A range change and a source reload must not display stale
results as the new selection's successful output. Session/error handling follows
the shared conventions. Distinguish the existing empty-list response when no
clinical tables are loaded from the selected new unavailable-data presentation.

08 records selected NS endpoint/access observations; it does not establish every
aggregation/range case or rendered UI behavior. Retain its evidence boundaries
and record new verification separately. Any boundary/matching correction needs
explicit disposition; this addition does not approve a change to existing rules
or require fixing the old application.

#### Deliverables and completion conditions

- A source-identified NS contract covering selection, quantities, range semantics,
  summary/detail consistency, return-rate presentation and permissions.
- A read-only Client Services NS service, authorized API and connected retained
  summary/detail interface.
- Recorded end-to-end results for aggregation, range boundaries, filtered totals,
  return percentages, responsive/failure states, backend access and source-change
  consistency, with unavailable references and intentional differences labelled.

**Client Services Part 3 is complete when summary and detail follow the same
accepted dataset/range and recorded rules, access and failure behavior work as
designed, and source data remains unchanged.** Archived/inactive registry is
defined in Part 4; combined module completion conditions follow it. This update defines roadmap
work only and performs no implementation or application testing.

### Client Services Part 4 - Archived/inactive registry

**Goal:** retain the separate CSV registry, its authorized replacement workflow
and its client list/filter/download interface. Client Services owns the feature;
Phase 2 supplies protected paths/filesystem conventions, Phase 3 supplies access
enforcement and Phase 4 supplies the active MIS snapshot used for exclusion.
Reuse suitable list/interface utilities from the earlier parts without coupling
this feature to unfinished Documents or Supervision services.

The registry is application-managed writable storage separate from MIS/LMIS.
Replacing it must never write to Access or introduce Outreach joins. Initial
demo registry import is not required; the new system must still support normal
authorized uploads, persistence and later backup/restore of its own registry.

#### Existing behavior to specify

Source review of server/routes.ts and src/components/InactiveClientsView.tsx
on 24 November establishes these code paths, not complete runtime acceptance:

- GET /api/inactive-clients reads the configured CSV and excludes codes found in
  the loaded 01Client table using trimmed, case-insensitive matching. This means
  absent from that loaded table, not independently confirmed service inactivity.
  If MIS data is unavailable, the current implementation excludes no CSV clients.
  Missing/header-only registry files produce an empty list.
- The first row is skipped as a header; remaining rows are interpreted by fixed
  position: CCode, CName, Age, Risk1, Address, HIV_Last_Date, HIV_Status,
  HBV_Last_Date, HBV_Status, HCV_Last_Date, HCV_Status, ART_Code and MMT_Code.
  Rows shorter than five fields are skipped; optional fields use existing
  fallbacks. Preserve code/name/age/address defaults and actual risk/result
  mappings in the feature contract rather than assuming a common mapping with
  untested-client or NS views.
- POST /api/upload-inactive-clients accepts multipart field file. Current checks
  require a lowercase .csv filename, a nonempty parsed file and header text
  containing CCode and CName (case-insensitive). They do not validate the full
  positional schema. Accepted upload writes replace the configured file, not
  append or merge records. The response's record count counts nonblank data rows,
  not necessarily valid/displayed rows after parsing and MIS exclusions.
- Retain the template download, upload/browse/drag-and-drop feedback and list
  reload after a successful upload. The template has 13 columns and a sample
  row; that sample is not a real client or a mandatory production record.
- Retain code/name/address/treatment-code search, risk/address/treatment filters,
  code/age sorting, display fields and responsive behavior. Existing address
  filters use the portion before the first comma. Initial display is limited
  to 100 matching clients, with further batches of 100; this is frontend display
  limiting, not evidence of a paginated backend API.
- Existing local role guards allow admin/officer/assistant to view and
  admin/officer to upload, subject to inherited checks and the upload backup gate.
  Mapped-admin CSV report generation is client-side and uses the full filtered
  list, not only the currently displayed batch. Preserve required fields,
  CSV quoting/encoding and filename behavior; frontend export restriction is
  not proof of server-enforced export authorization.

#### Decisions before affected implementation

- Define how the screen labels registry coverage, especially when MIS is not
  loaded. Do not silently present absence from an unavailable table as verified
  inactivity; choose explicit unavailable-data/diagnostic behavior without
  inventing a clinical inactivity rule.
- Specify the accepted CSV schema, fixed-order/header requirements, malformed-row
  handling and record-count meaning. Record any stricter validation or changed
  response as a deliberate contract decision with matching frontend handling.
- Specify safe replacement and failure outcomes: validate before publication,
  coordinate readers/writers and preserve the previous accepted registry on a
  failed replacement. Select the file-write/recovery mechanism explicitly; do
  not assume the existing direct write is atomic or proves crash-safe recovery.
- Record view/upload/export permissions under Phase 3's selected policy. Any
  server export contract or changed policy is an explicit design choice. Provide
  the coordination connection for the later backup module; full backup/write-gate
  integration is verified when that module exists, not claimed in this part.

#### Planned build order

| Order | Part | Planned scope |
| --- | --- | --- |
| 1 | Behavior and contracts | Specify CSV structure/mappings, MIS exclusion, missing-source semantics, upload replacement/counts, filters, template/export and effective permissions; disposition the decisions above |
| 2 | Storage/data access | Use a protected configurable registry CSV outside application code and Phase 4's read-only MIS snapshot; establish the selected safe file replacement and persistence mechanism |
| 3 | Service logic | Parse/map registry rows, exclude active-table matches, prepare list results and coordinate validated replacement without changing Access files |
| 4 | APIs and guards | Implement GET /api/inactive-clients and POST /api/upload-inactive-clients with selected contracts, backend access checks and the shared backup-coordination interface |
| 5 | Screen and downloads | Connect retained registry fields, search/filters/sorting, incremental display, upload feedback, template download and filtered CSV report with selected access/error behavior |
| 6 | Integrated verification | Exercise valid/invalid CSVs, positional/mapping cases, matched/unmatched codes, absent MIS/registry, replacement failures, persistence/restart, filters/display/export, access and source changes |

Define behavior first and verify each necessary layer while building, followed
by the complete upload-to-list/download workflow. Distinguish the registry
snapshot from active MIS state and avoid displaying stale results as belonging
to a newly selected source or replacement file. Treat clinical identifiers and
test/treatment data as protected content in fixtures, logs and exports.

08 records synthetic upload/read, mapping, rejection, write-failure and restart
observations. Reuse those bounded cases without claiming full visual acceptance
or crash-safe replacement. Existing-system documentation remains complete;
new-system checks do not require repairing the old application.

#### Deliverables and completion conditions

- A source-identified CSV/list/upload/download contract, selected validation and
  safe-replacement policy, and explicit access/unavailable-data decisions.
- Protected separate registry storage and services, authorized APIs and connected
  retained interface/template/report capabilities.
- Recorded results for parsing/mappings, active-code exclusion, invalid and
  unavailable inputs, failed replacement preserving accepted data, restart
  persistence, filtered export contents, permissions and source-change consistency.
- Documented integration duties for later complete backup/restore and write
  coordination; do not label those unbuilt operational capabilities verified.

**Client Services Part 4 is complete when authorized registry upload/replacement,
listing/filtering and downloads follow the selected contracts, accepted registry
data survives the specified failures/restart, and MIS/LMIS remain unchanged.**
Combined Client Services completion conditions, the Documents and Supervision
plans and the overall Phase 7 gate follow. This update performs no implementation or
application testing.

### Client Services - Combined completion conditions

**Purpose:** define how the four Client Services parts will be accepted as one
integrated module. These are future implementation conditions; recording them
completes this module's roadmap definition, not its development or verification.

The module is functionally complete when:

- **All four parts meet their own conditions:** search/details, untested-client
  lists, NS summary/details and archived/inactive registry, with their specified
  services, APIs, screens and outputs accounted for.
- **Navigation and access work together:** users can move among the four retained
  views using the established shell and responsive conventions. View/upload/export
  permissions follow the recorded policy; backend checks, session expiry and
  denied-action behavior are verified independently of hidden UI controls.
- **Source changes remain consistent:** successful and failed loading, reset and
  configured-year/source transitions follow Phase 4's lifecycle. No list, selected
  client detail, NS total or registry exclusion is falsely presented as belonging
  to a different dataset. Preserve each feature's own date/cutoff scope rather
  than forcing cumulative KPI filtering onto all Client Services views.
- **Shared helpers preserve selected meanings:** client-code matching, duplicate
  handling, risk labels, defaults and counts follow the contracts for each part.
  Reuse must not silently normalize away recorded differences.
- **Decisions are recorded before acceptance:** disposition the untested wording/
  SPOUS-filter and export-access questions, NS boundary/matching changes if any,
  and registry validation, unavailable-MIS and safe-replacement policies. Keep
  accepted behavior separate from findings merely documented in the baseline.
- **Storage and outputs meet their contracts:** MIS/LMIS remain read-only, the
  separate registry persists and survives its specified replacement failures,
  and filtered downloads include the required records/fields rather than only
  the visible display batch. No Outreach joins or clinical editing are added.
- **Evidence is reviewable:** record the integrated journeys and each part's
  results, input/source identities, evidence boundaries, remaining limitations
  and explicit acceptance dispositions. Source-described or unavailable behavior
  must not be labelled a demonstrated pass.

Track the registry path, archive inclusion, restore destination and writer/gate
coordination as explicit handoffs to the later complete-backup module. That
phase must verify registry capture/restore and interaction with uploads before
full-system operational acceptance. This outstanding integration does not require
building the entire backup system within Client Services, and functional module
acceptance must not be reported as complete backup protection or release readiness.

**Roadmap status:** the four feature plans and combined completion conditions are
defined. Implementation acceptance is not claimed. Documents Parts 1-3 follow;
their combined completion conditions and Supervision Parts 1-3 with combined
completion conditions and the overall Phase 7 gate are also defined below.
Subsequent phases are defined below.

### Documents Part 1 - Browse, search and download

**Purpose:** let authorized users find and retrieve SOP, Guideline and Format
files through the familiar repository screen. This part plans the read journey;
uploading and deletion are defined separately in Parts 2-3 below.

**Dependencies and boundaries:** reuse Phase 2 configuration, storage adapters
and shell, Phase 3 browser identity/access, and Phase 6 interface conventions.
Documents do not depend on MIS/LMIS loading, reporting year, dashboard cutoff,
Client Services or unfinished Supervision. A fresh repository may start empty;
old demo documents need not be imported. Isolated sample files can establish this
read journey before the upload feature exists.

Plan implementation in this order:

1. **Storage:** configure a protected document directory outside application code,
   with file contents and their metadata maintained through filesystem adapters.
   Account for the existing metadata contract: id, title, originalName, storedName,
   category, description, uploadDate, uploadedBy, fileSize and mimeType. Preserve
   consumed fields without exposing a new file-path access interface; resolve
   downloads by document ID within the configured store. Do not introduce a new
   authoritative document database merely to implement listing.
2. **Service logic:** place list/search/retrieve behavior in
   `backend/app/services/documents/`. Preserve case-insensitive substring search
   across title, original filename and description, combined with category
   filtering; sort newest upload first and paginate the filtered result. Keep
   SOP, Guideline and Format categories and distinguish unknown document IDs,
   metadata entries whose files are missing, empty results and storage failures.
   Before implementation, record treatment of absent, unreadable or malformed
   metadata, invalid query values and out-of-range pages; known faults must not
   silently become accepted behavior. Unlisted files are not automatically adopted
   into the catalog, consistent with 03's BEH-10 decision boundary.
3. **API:** retain `GET /api/repository` with search, category, page and limit
   inputs and the consumed `{ docs, total, page, limit, totalPages }` envelope.
   Record current defaults/bounds (page 1, limit 50, limit bounded to 1-100),
   optional/All category behavior and empty-page semantics in the detailed contract.
   Retain `GET /api/repository/download/:id`, original filename, file bytes and
   content type, accounting for the existing inline disposition and frontend
   download attribute. Apply Phase 3's selected browser access policy to both
   endpoints, including inherited gates; UI visibility alone grants no access.
   Preserve appropriate missing-document/file responses and define safe streaming
   failure handling without leaking internal filesystem paths.
4. **Screen:** retain repository navigation, SOP/Format/Guidelines tabs, the
   initial SOP selection, debounced search with page reset, document information,
   download action, result counts and pagination. Preserve the existing desktop
   and compact/mobile layout conventions. Show loading, empty/no-match, denied,
   session-expired and retrieval-error states without presenting stale results
   as a successful new search. Upload/delete controls belong to later parts;
   do not expose unfinished actions as working features.
5. **Verification:** plan isolated metadata/file fixtures for search across all
   three fields, category combinations, newest-first ordering, page/count
   consistency, empty and missing-file cases, exact downloaded bytes/name/type,
   unauthorized requests and expired sessions. Include restart persistence,
   safe document-ID resolution, unreadable/corrupt storage and interrupted
   retrieval. Later browser evidence must cover navigation, search/page changes,
   responsive presentation and the actual browser download/open behavior.

**Evidence and later handoffs:** 02 and 07 establish the feature and route
inventory; 08 records a synthetic file round trip and selected failures, not a
complete browser or file-lifecycle acceptance. Keep that boundary in the new
evidence. Upload/deletion parts must select consistent file/metadata mutation
and recovery semantics for BEH-10 before their acceptance. Track document and
metadata capture, restore destination and writer coordination for the later
complete-backup module; this read-only part does not establish backup protection.

**Deliverable and completion condition:** a defined storage/service/API/screen
contract and reviewable evidence that authorized users can find and retrieve the
correct stored files, with selected access/error behavior and no dependency on
loaded clinical data. This is a future implementation gate, not a test result.
Documents Parts 2-3 and combined module completion conditions follow.

### Documents Part 2 - Upload documents

**Purpose:** let authorized users add a document with its title, category and
description, then find and download it through Part 1. This is a roadmap for
the new system, not an upload operation or implementation acceptance.

**Dependencies and boundaries:** extend Part 1's configured file/metadata store,
document service, listing and download contracts, using Phase 3 access and Phase 2
writer coordination. No MIS/LMIS, reporting-year or Supervision dependency is
introduced. File deletion and combined module acceptance remain separate work.

Plan implementation in this order:

1. **Storage:** use the same protected document store and metadata fields as
   Part 1. Allocate a unique document ID and internal stored filename while
   retaining the original filename for display/download. Stage and validate
   incoming content before publishing it. Define coordination of file and
   metadata changes, concurrent writers, quota checks and restart recovery;
   replacing metadata alone does not make a two-file operation atomic.
2. **Service logic:** validate a supplied file, nonblank trimmed title, one of
   SOP/Guideline/Format and an optional trimmed description. Record upload time,
   authenticated uploader, byte size and MIME type. Preserve the existing
   supported file families (PDF, Word, Excel, PowerPoint, text and ZIP), including
   legacy Office formats; the present MIME allowlist and picker extensions are
   inputs to the detailed contract, not proof of file-content validation.
   Carry forward the 20 MiB per-file limit and configured repository quota
   (`REPOSITORY_QUOTA_MB`, current default 500 MiB), with explicit validated units
   and boundary handling. Decide filename/content validation, duplicate uploads,
   quota accounting for staged/recovery files and retry outcomes before coding;
   do not silently introduce overwrite or merge behavior.
3. **API and access:** retain `POST /api/repository/upload`, multipart `file`,
   `title`, `category` and `description`, and the consumed success envelope
   `{ success: true, doc }`. Existing upload access is admin/officer with inherited
   browser checks and a backup gate; apply Phase 3's selected effective policy
   on the server. Check authorization before accepting/persisting document
   content and coordinate mutations with the shared writer gate. Specify
   validation, unsupported-type, size/quota, storage, expired-session and busy
   responses, including frontend handling; current middleware errors are not
   automatically the new contract. Return success only after the file and its
   metadata are consistently published and retrievable.
4. **Screen:** retain the upload dialog, file picker, title/category/description
   fields, permitted-type/size guidance, uploading state, success/error feedback
   and responsive behavior. Keep submission disabled while pending; reset the
   form only on confirmed success, then refresh the current listing. Respect
   active search/category/page filters: a successful upload need not appear in
   the current filtered page. Distinguish a failed upload from a successful upload
   followed by a failed list refresh, so users are not invited to retry blindly.
5. **Verification:** plan isolated upload-to-list-to-download checks for supported
   types, exact bytes and metadata, trimming/defaults, missing fields, invalid
   categories, type/size/quota boundaries, unsafe filenames, denied requests and
   expired sessions. Include concurrent uploads, metadata read/write failures,
   file-write failure, interruption/restart, retry uncertainty and writer-gate
   refusal. Verify existing documents remain readable and failed operations do
   not lose prior metadata or publish a false success. Later browser evidence
   covers picker/dialog behavior, feedback and responsive upload journeys.

**BEH-10 consistency decision:** 08 observed a failed metadata write leaving an
unlisted PDF. Preserve the upload capability, not that failure as accepted
behavior. Before implementation, record a chosen rollback, cleanup or explicit
recoverable-state design, including interruptions between file and metadata
publication. An unreadable/corrupt catalog must not be treated as an empty catalog
and overwritten during upload. Any residual staged/unlisted content must be
identified for controlled recovery/cleanup rather than silently adopted by
Part 1. Do not claim that the existing temporary metadata-copy helper proves
atomic publication or crash safety.

**Later backup handoff:** define how uploads participate in the shared writer/
backup coordination contract now; the complete-backup phase later verifies
consistent capture/restore of files and metadata while uploads are active or
refused. Building the whole backup system is not a prerequisite for this feature,
and upload acceptance alone does not establish complete backup protection.

Within Documents, implement and verify local document-writer coordination and
the shared coordination interface using isolated stores. Contract checks may
exercise an injected busy/refusal condition, explicitly labelled as such. Actual
backup-driven barriers, busy responses and concurrent snapshot behavior are
implemented and verified with the later backup module. An always-allow stand-in
does not satisfy that later operational acceptance gate.

**Deliverable and completion condition:** a defined upload contract, selected
failure/recovery policy and reviewable evidence that authorized users can upload
and retrieve the correct document, while rejected/failed uploads preserve prior
accepted content and metadata under that policy. This is a future implementation
gate. Documents Part 3 and combined module completion conditions follow.
This update performs no implementation or application testing.

### Documents Part 3 - Delete documents safely

**Purpose:** let an authorized administrator confirm removal of a document while
keeping file contents and catalog information consistent. This defines future
behavior; it does not authorize deleting any existing document now.

**Dependencies and boundaries:** extend Parts 1-2's document service, configured
store, metadata contracts and chosen consistency/recovery policy. Reuse Phase 3
access and Phase 2 writer coordination. Deletion has no MIS/LMIS, reporting-year
or Supervision dependency. Do not add document editing, version history, a recycle
bin or a browser restore feature implicitly.

Plan implementation in this order:

1. **Storage:** resolve the selected document ID through metadata inside the
   configured store. Define a recoverable file/metadata removal sequence before
   coding, including interruption and restart handling. Preserve original bytes
   until the selected commit/recovery policy permits removal; an empty placeholder
   is not restoration. Use the same coordination boundary as uploads so concurrent
   metadata changes cannot overwrite each other. Do not automatically adopt or
   delete unrelated/unlisted files as part of removing one catalog entry.
2. **Service logic:** validate the ID and requested operation, then remove only
   the selected document under the chosen policy. Specify outcomes for an unknown
   ID, already missing file, unreadable/corrupt metadata, locked file, failed
   metadata publication, repeated request and interrupted operation. A successful
   deletion must leave the document unavailable through listing and download and
   account for any residual content explicitly. A failed or uncertain operation
   must report its state and preserve or recover the original content according
   to the selected policy, without claiming success or restoring zero bytes.
3. **API and access:** retain `DELETE /api/repository/docs/:id` and the consumed
   `{ success: true }` success envelope. Preserve the administrator-only boundary
   through Phase 3's selected server-side policy and inherited browser checks;
   deny users without administrator authorization even if a request bypasses the
   screen. Multiple-role users follow Phase 3's explicitly selected role policy;
   holding an additional officer/assistant role does not itself decide access.
   Coordinate this mutation with the shared writer/backup gate in the new system;
   do not infer that the old delete route already has upload's local backup gate.
   Record missing-ID, failure, busy and expired-session responses and retry
   semantics before implementation. Never expose internal filesystem paths.
4. **Screen:** retain the administrator's delete action, confirmation identifying
   the selected document, cancel option, pending state and success/error feedback.
   Cancellation sends no delete request. Prevent duplicate pending submissions,
   refresh the filtered listing/counts on confirmed success and define page
   fallback if the last item on a page disappears. Distinguish deletion failure
   from a successful deletion followed by a refresh failure; uncertain outcomes
   require reconciliation rather than blind repeat requests. Preserve compact/
   mobile behavior and keep controls consistent with backend access.
5. **Verification:** plan isolated confirmation/cancel and delete-to-list/download
   checks, direct requests from unauthorized roles, expired sessions, unknown IDs,
   missing/locked files, corrupt metadata and publication failures. Compare original
   file bytes during recovery, not only filenames or existence. Include concurrent
   upload/delete, duplicate deletion, active download interaction, writer-gate
   refusal and interruption/restart at file/metadata transition boundaries. Verify
   other documents and their metadata remain intact. Later browser evidence covers
   confirmation, feedback, pagination and responsive behavior.

**Existing-code boundary:** the inspected delete handler can remove metadata even
when file removal fails; after a metadata-write failure it attempts to create a
zero-byte placeholder. These are source-described failure paths, not a new runtime
test result or accepted recovery behavior. Extend the file/metadata policy selected
for Part 2 to deletion explicitly; do not describe current source comments as proof
of rollback, atomicity or crash safety.

**Later backup handoff:** document how committed deletions and any staged recovery
content interact with archive capture and restore. The complete-backup phase must
verify a consistent catalog/file snapshot alongside uploads and deletions; this
part does not promise permanent erasure from retained backups or provide restore.

**Deliverable and completion condition:** a defined deletion contract, selected
failure/recovery policy and reviewable evidence that authorized administrators
can remove the intended document while other accepted files/catalog entries stay
intact and failures are handled honestly. This is a future implementation gate.
Combined Documents completion conditions and Supervision Parts 1-3 follow.
Local writer and backup-interface checks follow Part 2's evidence boundary;
this update performs no implementation, deletion or application testing.

### Documents - Combined completion conditions

**Purpose:** accept browsing/downloading, uploading and deletion as one coherent
module after implementation. Defining this gate completes the module's roadmap,
not its development, verification or release acceptance.

The module is functionally complete when:

- **All three parts meet their conditions:** their storage, service, API and
  retained screen contracts cover the required categories, metadata, filters,
  pagination, file formats, upload limits, downloads and confirmed deletion.
- **The full journey works:** an authorized upload can be found and retrieved
  with matching bytes/metadata; a confirmed deletion is reflected in listing,
  counts and subsequent retrieval under the selected policy. Active filters and
  page changes do not create misleading success or stale results.
- **Access is consistent:** backend and screen follow Phase 3's selected effective
  policy for viewing/downloading, uploading and administrator-only deletion.
  Direct requests, multiple roles, expired sessions and denied actions are
  checked independently of hidden controls.
- **Failure policies are explicit and verified:** resolve the metadata, validation,
  quota, retry and deletion decisions in Parts 1-3 before affected implementation.
  Demonstrate the chosen consistency/recovery outcomes for concurrent mutations,
  storage failures and interruption/restart. Preserve prior accepted content as
  specified; no zero-byte restoration, silent catalog replacement or automatic
  adoption of orphan files qualifies as successful recovery.
- **Shared operation is sound:** all three parts use the same configured protected
  store and metadata contracts outside application code. Local writer coordination
  prevents lost updates; read/download interactions during mutation follow the
  recorded policy. Browsing and uploads remain usable without loaded MIS/LMIS.
- **Evidence is reviewable:** record integrated browser journeys, desktop/mobile
  behavior, file contents, failure/recovery results and limitations. Distinguish
  source descriptions and 08's bounded observations from new-system results;
  unavailable evidence must have an explicit disposition rather than a claimed pass.

Track files, metadata, recovery/staging content, restore destinations and writer
coordination as explicit handoffs to the complete-backup module. That later phase
must verify consistent capture/restore and real backup-driven request barriers
with uploads/deletions. Documents functional acceptance does not establish full
backup protection, permanent erasure from retained archives or release readiness.

**Roadmap status:** Documents Parts 1-3 and combined completion conditions are
defined. Implementation acceptance is not claimed. Supervision Parts 1-3 and their
combined completion conditions and the overall Phase 7 gate follow;
subsequent phases are defined below.

### Supervision Part 1 - Create and reopen a draft

**Purpose:** create a saved management-review snapshot from existing dashboard
findings and reopen the correct review. Generated findings are read-only; this
does not edit clinical records or introduce revised KPI rules. Comments, saving
edits and issuing are planned in Part 2; workbook and print outputs in Part 3.

**Dependencies:** reuse Phase 2 configuration/filesystem conventions and writer
interface, Phase 3 authorization, Phase 4 consistent source/cutoff snapshots and
Phase 5 clinical, cross-check, target and SOH services. Reuse Phase 6 interface
conventions and record any distinct main-review export handoff there. Supervision
does not require the Documents service, Client Services registry or Outreach.

**Source availability:** existing creation requires loaded MIS and a reporting
month but accepts absent LMIS, recording an empty LMIS filename and producing
no LMIS SOH items. Preserve this supported case with clear coverage/availability
labels; it is not proof of a complete MIS-LMIS reconciliation. Any decision to
require both databases must be recorded as a deliberate contract change. Reading
an already saved review remains independent of currently loaded sources.

Plan implementation in this order:

1. **Storage:** configure protected review storage outside application code using
   filesystem adapters, following the existing per-review JSON/schema-version
   contract. Account for identity, status, source/period context, generated items,
   comments and actor/version metadata. Preserve the identity contract based on
   office, reporting month, MIS filename and LMIS filename, including its existing
   normalization. Reusing filenames after source replacement can retain that
   identity; record this explicitly rather than claiming filenames prove identical
   content. Old demo reviews need not be imported.
2. **Service logic:** use `backend/app/services/supervision/` to prepare Data
   Validation, Target Achievement and LMIS SOH snapshots from owning services.
   Capture a consistent source/period context, not a mixture from concurrent loads.
   Include the complete required failure details rather than the dashboard's
   ten-detail preview; distinguish aggregate discrepancies from actual client-code
   findings. Preserve target/Mx-ID and valid Essential-ID SOH selection and the
   reporting-period/expiry meanings. Reuse existing calculations rather than
   recalculating different figures in review code.
3. **API and access:** specify `GET /api/supervision-reviews`,
   `GET /api/supervision-reviews/:id` and `POST /api/supervision-reviews`, retaining
   consumed inputs and `{ reviews }`, `{ review }` and `{ review, created }`
   envelopes, including new-versus-existing response behavior. Creation/opening
   through POST is an admin/officer action under Phase 3's selected policy;
   assistants may list/read issued reviews only, including direct-ID requests.
   Issuing itself remains unavailable until Part 2. Define missing source,
   invalid identity, unavailable calculations, storage and session-error handling.
4. **Screen:** connect the retained Supervision Review entry/modal, office/month/
   source identity, three generated sections and saved-review reopening behavior.
   Record the actual entry behavior: admin/officer uses POST for the current
   dashboard context; assistant lists issued reviews and opens the latest returned
   entry. This does not establish an existing arbitrary-review selection screen.
   Preserve the latest ordering contract and handle no issued review explicitly;
   any new history picker requires a separate scope decision.
   Show status and appropriate loading, empty, denied and error states using the
   established responsive conventions. Clearly mark unbuilt comment/save/issue
   and export actions unavailable; do not fabricate issued reviews for normal use.
5. **Verification:** plan isolated create-to-read and reopen journeys, identity
   normalization, different office/month/source identities, same-name changed
   sources, complete detail capture and consistent calculation snapshots. Check
   persistence/restart, source reload during creation, concurrent same-identity
   creation, corrupted storage, write failure and subsequent writer recovery.
   Verify backend access independently of screen controls; isolated issued-review
   fixtures may check read restrictions without claiming issue-workflow acceptance.

**Draft refresh decision before implementation:** the existing POST handler
refreshes an existing draft's items from current calculations while retaining
section comments; it returns an issued review unchanged. Direct GET reads the
saved review without that refresh. Preserve this distinction in the contract and
explicitly select refresh triggers, user feedback and stale-version/concurrent
edit protection with Part 2's policy before implementing the affected write.
Do not silently make drafts immutable or refresh saved/issued snapshots whenever
datasets change. A draft refresh must not lose accepted comments or overwrite
another user's intervening edit.

**Persistence and evidence boundaries:** select safe create/refresh publication
and failure handling before implementation, preserving any prior accepted draft
on failed replacement. Follow 03's BEH-11 distinction between validation and
storage errors rather than automatically copying HTTP 400. Local writer/interface
checks use isolated stores; real backup barriers and review capture/restore are
verified with the later complete-backup module. Review `.bak` files alone do not
establish complete backup protection. Reuse 08's bounded evidence without claiming
full concurrency, rendered layout or queued-write recovery was already proved.

**Deliverable and completion condition:** a defined identity/create/read/refresh
contract and reviewable evidence that authorized users create or reopen the right
persisted review, generated findings match their recorded source/period, and
failure/access behavior follows explicit decisions. Any overlapping refresh/
version policy is specified with Part 2 before implementation; this creates no
requirement to build comments or issuing first. This is a future implementation
gate, not a demonstrated pass. Parts 2-3 and combined Supervision completion
conditions follow. No implementation or application testing occurs
in this roadmap update.

### Supervision Part 2 - Comments, saving and issuing

**Purpose:** let authorized reviewers add management comments, save a draft and
issue the saved review as read-only. This builds on Part 1's persisted snapshots;
it does not change generated findings, clinical records or calculation rules.
Workbook and print outputs remain in Part 3.

**Dependencies and decisions:** use Part 1's review identity/store and resolve
its draft-refresh policy together with the version policy here before affected
implementation. Reuse Phase 3's selected access matrix and Phase 2's persistence,
errors and coordination conventions. No Documents or Outreach dependency is added.

Plan implementation in this order:

1. **Storage:** retain sectionComments for dataValidation, targetAchievement and
   lmisSoh, update actor/time metadata and issued actor/time/status. Account for
   the existing summaryComment API field without inventing a new screen field.
   Specify an effective version check and atomic check/update boundary for save,
   refresh and issue across concurrent requests. Record timestamp/token behavior
   explicitly; file-write serialization alone does not prevent stale reads from
   overwriting a newer review.
2. **Service logic:** allow management comments on drafts while preserving
   generated items and identity. Record existing trim/4,000-character handling,
   omitted-field behavior and types before selecting any validation change.
   Issue only a persisted review with section data; the source rejects an empty
   items list, not every empty individual section or blank comment. Do not add
   mandatory comments or all-section population requirements implicitly. Issued
   reviews are read-only for all roles, including administrators; preserve the
   existing idempotent repeated-issue outcome without changing the issued actor/
   time or regenerating findings.
3. **API and access:** retain `PUT /api/supervision-reviews/:id` with the consumed
   expectedUpdatedAt/sectionComments fields and `{ review }` envelope, and
   `POST /api/supervision-reviews/:id/issue` with `{ review }`. Apply Phase 3's
   selected admin/officer write boundary; assistants remain issued-review readers
   only. Specify stale-write conflict, missing review, issued-edit refusal,
   validation, storage, session and busy responses with frontend handling.
   The existing save version field is optional and the issue request sends no
   version; select how the new system prevents stale saves, draft refresh races
   and issuing a different version from the one the user reviewed. Any stricter
   precondition includes an explicit API/frontend contract decision.
4. **Screen:** retain one management-comment field per section, dirty/pending
   states, Save and Issue actions and issued/read-only presentation. Preserve
   the save-before-issue sequence when comments are dirty; stop if saving fails.
   Issue failure after a successful save must not be described as failed saving.
   Keep entered comments available on a recoverable error, prevent duplicate
   pending submissions and offer clear conflict/reload handling without silently
   discarding edits or automatically overwriting another reviewer. After issue,
   show the returned authoritative status and lock editing. Export controls remain
   unavailable until Part 3; preserve desktop/compact conventions.
5. **Verification:** plan comment-save-read/restart journeys, trimming/length and
   omitted fields, generated-item preservation, denied direct writes, expiry,
   stale saves, simultaneous save/refresh/issue and repeat issue. Verify empty
   review refusal, legitimate partial/zero-finding sections under the recorded
   policy, unchanged issued actor/time on retries and issued-edit refusal for
   every role. Exercise persistence failures before publication, prior-draft
   retention, subsequent successful queued writes and uncertain responses/retries.
   Later browser evidence covers dirty state, failures/conflicts, save-before-issue,
   successful locking and responsive behavior.

**Failure and coordination boundaries:** follow BEH-11 by retaining the prior
accepted draft on failed saving and distinguishing validation/conflict errors
from storage faults. 08's obstructed-backup example does not prove subsequent
queued-write recovery; verify that separately in the new implementation. Use
the shared writer interface and isolated local refusal checks; actual backup
barriers and review capture/restore are verified in the later backup module.
Do not claim `.bak` files or fixtures establish complete recovery protection.

**Deliverable and completion condition:** a documented comment/save/issue and
concurrency contract with explicit refresh/version decisions, plus reviewable
evidence that permitted users save the intended comments and issue the intended
saved snapshot without lost updates. Issued reviews stay read-only and failures
preserve the required accepted state. This is a future implementation gate;
08's bounded observations are reference evidence, not acceptance of the new
system. Part 3 and combined Supervision completion conditions follow.
This update performs no implementation or application testing.

### Supervision Part 3 - Excel export and printing

**Purpose:** retrieve a saved review as the existing four-sheet Excel workbook
or its separate print/PDF presentation. Outputs use persisted findings, context,
status and comments, not a fresh calculation against whichever databases happen
to be loaded now. This adds no new report type or clinical calculation rule.

**Dependencies and boundaries:** use Parts 1-2's persisted review/access contracts
and Phase 6's presentation conventions. Export preparation belongs to the
Supervision service with output adapters; review retrieval must not require
reloading its original Access files. Existing main-review export
(`GET /api/export/pilot-review.xlsx`) builds from dashboard data, not a saved
Supervision review. Retain that distinct Phase 6 output and its own inputs/access;
do not replace it with the workbook defined here.

Plan implementation in this order:

1. **Stored data and service:** read one consistent saved review version for each
   output. Preserve generated items and section comments without mutating or
   refreshing the review. Specify export-versus-save/issue concurrency so metadata,
   comments and findings cannot come from different versions. Keep numeric values
   distinct from output formatting; record current workbook values and rounded
   print presentation separately rather than changing underlying calculations.
2. **Excel:** retain exactly four sheets in order: Data Validation, Target
   Achievement, LMIS SOH and Error Code Details. Preserve each sheet's columns,
   row ordering, labels, widths/styles, context and management comments. The fourth
   sheet groups validation findings by rule and includes unique actual client
   codes in the existing numeric-aware ascending order. Keep the aggregate-only
   fallback text when no client code is available; never invent codes. Do not
   apply the dashboard's ten-detail preview limit or silently remove required
   details. Record empty-section behavior and text/XML escaping in the contract.
3. **Print/PDF:** retain the separate three-section HTML presentation: Data
   Validation, Target vs Achievement and LMIS SOH, with review context, status,
   issued information and section comments. Preserve A4 landscape, margins,
   section page breaks, table layout, empty-state text and print-control behavior.
   The workbook's fourth sheet is not an existing fourth print section. PDF uses
   the browser's Print/Save as PDF workflow; do not imply a new server PDF endpoint.
4. **API and access:** retain
   `GET /api/supervision-reviews/:id/export.xlsx` and
   `GET /api/supervision-reviews/:id/print`. Preserve workbook MIME/disposition and
   the sanitized-office/reporting-month `_supervision_review.xlsx` filename;
   preserve UTF-8 HTML and print's no-store response behavior. Apply Phase 3's
   selected policy: admin/officer may retrieve permitted drafts and issued
   reviews; assistants retrieve issued reviews only, including direct URLs.
   Define missing/corrupt review, expired-session and output-generation failures
   without returning a success-labelled partial file or leaking internal paths.
5. **Screen:** connect the retained Excel and Print/PDF actions. Keep them disabled
   while comments are unsaved, consistent with Part 2's dirty state; do not export
   edits that exist only in the browser. Preserve the download/new-window print
   journey and provide clear failure/session feedback. Retrieval does not issue
   a draft or unlock an issued review. Check responsive controls and blocked/
   failed print-window handling under the recorded browser contract.
6. **Verification:** plan workbook parsing and rendered print checks against
   identified references, not only file existence or ZIP validity. Verify all
   four sheet names/order, full rows/values, comments/context, unique-code sorting,
   aggregate fallbacks, filenames, types, escaping and empty cases. Compare
   desktop/browser print and saved PDF pagination, wrapping and rounding. Include
   draft/issued access, direct assistant draft refusal, session expiry, concurrent
   save/issue, storage/output failures and export after dashboard source changes
   or restart. Verify outputs use the saved snapshot and do not alter it.

**Evidence boundary:** 08 records workbook container/sheet and selected metadata/
escaping observations, not full clinical contents or rendered layout acceptance.
Capture those references and verify the new outputs separately, recording any
unavailable evidence or intentional difference with an explicit disposition.
Protect actual client-code details in fixtures and exports; an older blanket
claim that supervision exports contain no client codes must not override the
fourth-sheet contract in 02/03 and executable source.

**Deliverable and completion condition:** documented workbook and print contracts
with reviewable evidence that permitted users retrieve the correct saved review
with required contents, layout and access behavior. Distinct main-review and
Supervision outputs remain accounted for. This is a future implementation gate,
not a demonstrated pass. Combined Supervision completion conditions follow;
the overall Phase 7 completion gate follows them. This update performs no
implementation or application testing.

### Supervision - Combined completion conditions

**Purpose:** accept creation/reopening, comment/save/issue and Excel/print as one
integrated module after implementation. These conditions finish the module's
roadmap definition, not its development or verification.

The module is functionally complete when:

- **All three parts meet their conditions:** identity, persisted snapshots,
  generated findings, comments, status transitions and distinct outputs follow
  their recorded storage/service/API/screen contracts.
- **The complete journey is consistent:** an authorized reviewer opens or creates
  the intended context, saves comments, issues the intended saved version and
  retrieves matching outputs. Assistant entry opens the latest permitted issued
  review, with no-issued-review handling and no implied history-picker feature.
- **Source coverage is honest:** MIS-only creation and absent LMIS follow the
  recorded contract with explicit labels; unavailable reconciliation/SOH is not
  presented as completed verification. Creation captures consistent source/period
  data. Subsequent source changes do not mutate saved reviews automatically, and
  retrieval/export uses persisted snapshots without requiring source reload.
- **Refresh and concurrency decisions are resolved:** specify triggers, feedback
  and version/precondition behavior before affected implementation. Verify
  concurrent create, refresh, save, issue and export without lost comments,
  overwritten intervening edits or mixed-version output. Issued reviews stay
  read-only for every role; repeated issue preserves the original issuance data.
- **Access is enforced throughout:** Phase 3's selected policy governs direct
  create/read/save/issue/export/print requests as well as screen controls.
  Assistants cannot read drafts or mutate reviews. Multiple roles, denied calls
  and expired sessions are checked under the selected policy.
- **Outputs retain their contracts:** verify the four-sheet workbook, three-section
  print/browser-PDF presentation, saved comments/context, required full details,
  actual client-code handling and aggregate fallbacks. Keep main-review export
  separately accounted for under Phase 6; it is not replaced by Supervision.
- **Persistence and evidence are reviewable:** demonstrate restart persistence,
  prior-draft retention on failed writes, subsequent writer recovery, selected
  validation/conflict/storage responses and responsive browser journeys. Record
  input/source identities, versions, new results and explicit dispositions for
  limitations; source descriptions and 08's bounded observations are not a full
  new-system acceptance pass.

Track review JSON, applicable recovery files, restore destinations and writer
coordination as handoffs to the later complete-backup module. That phase verifies
consistent capture/restore and actual backup-driven barriers alongside creation,
refresh, saving and issuing. Local coordination checks and `.bak` files do not
establish full backup protection or release readiness.

**Roadmap status:** all three Supervision parts and combined completion conditions
are defined. No implementation acceptance is claimed. The overall Phase 7
completion gate follows; subsequent phases are defined below.

### Phase 7 - Integrated completion gate

**Purpose:** accept Client Services, Documents and Supervision together with the
existing foundations and core dashboard after implementation. This gate joins
their module conditions; it does not add a new feature set or require artificial
connections between their data stores.

Phase 7 is functionally complete when:

- **Each module meets its own combined conditions:** all four Client Services
  parts, all three Documents parts and all three Supervision parts are accounted
  for through their necessary storage, services, APIs, retained screens and outputs.
- **Shared navigation and access work together:** users reach the permitted
  modules through the established shell on the required desktop/compact layouts.
  Backend authorization, session expiry and selected multiple-role behavior agree
  across direct requests and screen controls. Unbuilt later-module actions remain
  explicitly unavailable rather than returning fabricated success.
- **Dependencies and state boundaries hold:** Client Services follows Phase 4's
  source lifecycle and each view's own filter/cutoff semantics; Documents operates
  independently of loaded clinical sources; Supervision creation uses consistent
  calculation context while reading/exporting saved reviews does not require
  those sources to remain loaded. Source changes and restarts preserve or clear
  each state according to its recorded owner and lifecycle.
- **Decisions are resolved before affected implementation:** retain explicit
  dispositions for Client Services wording/matching/access/registry issues,
  document consistency/recovery and validation policies, and Supervision source,
  refresh/version/concurrency/error behavior. Carry changes into the relevant
  service/API/frontend contracts; a documented old failure is not approval to
  reproduce it, and this phase gate does not postpone those decisions until testing.
- **Persistence and concurrency are verified:** registry replacement, document
  upload/delete and review create/refresh/save/issue meet their selected local
  coordination and failure/restart policies without losing prior accepted data.
  Writable stores stay separate from application code and read-only MIS/LMIS;
  no Outreach joins, clinical editing or demo-data import requirement is introduced.
- **Outputs and earlier work remain consistent:** verify filtered Client Services
  downloads, document bytes/metadata and saved-review Excel/print contracts.
  Keep the distinct main-review export accounted for under Phase 6. Run affected
  regression checks on identity, loading, calculation references and core reports
  where integration changed them; record dispositions rather than silently
  revising KPI meaning or claiming unobserved parity.
- **Evidence and handoffs are reviewable:** record integrated user journeys,
  source/build identities, inputs, expected/actual results, native versus fixture
  boundaries and remaining limitations. Each module has an explicit acceptance
  disposition; unavailable evidence is not marked passed. Document protected paths,
  schemas/metadata, recovery content and coordination interfaces for later
  complete-backup capture/restore and operational integration.

**Phase 7 completion decision:** accept this phase only after the three module
gates and the integrated conditions above are met or have explicit approved
dispositions. Merely defining this roadmap or having corresponding features in
the old dashboard does not satisfy the gate.

This is supporting-module functional acceptance. Outreach/phone workflows,
actual complete-backup barriers/capture/restore, full operational verification,
release rehearsal and replacement acceptance belong to later phases. Their
outstanding handoffs do not require building them within Phase 7, and passing
Phase 7 must not be reported as full-system protection or release readiness.

**Roadmap status:** Phase 7's three module plans, combined module conditions and
integrated phase gate are defined. No implementation or verification pass is
claimed. Phase 8 Parts 1-5 and their integrated gate follow; subsequent phases
are also defined below. This update performs no application
testing or deployment.

## Phase 8 - Build Outreach and phone integration

**Goal:** retain the existing phone-to-dashboard Outreach capability within 03's
separate storage, authentication and privacy boundaries. Plan small parts in this
order, refining their contracts before implementation:

| Part | Planned scope | Current roadmap status |
| --- | --- | --- |
| 1 | Separate SQLite storage, immutable operation history and current-state projections | Defined below |
| 2 | Phone enrollment, credentials, trust, revocation/retirement and certificate renewal | Defined below |
| 3 | One-way operation synchronization, validation, retries and acknowledgements | Defined below |
| 4 | Summary/Records, reporting filters, hotspot details and authorized operational status/audit | Defined below |
| 5 | Outreach-only backup/recovery, distinct from complete-dashboard backup | Defined below |

Storage planning includes the needs of later phone/sync contracts; it does not
require their complete workflows to exist first. All five part plans and the
integrated Phase 8 gate are defined below as future implementation requirements. This
outline neither changes the APK nor starts implementation or live phone testing.

### Outreach Part 1 - Storage and record handling

**Purpose:** provide durable, separate Outreach storage for accepted phone
operations and their derived current records, ready for later synchronization and
reporting. It is not a new clinical-entry module or an MIS/LMIS integration.

**Dependencies and boundaries:** build on Phase 1's technology/device-contract
proofs, Phase 2 configuration/storage/security and coordination conventions and
Phase 3 browser access policy. Reuse the established shell when status is later
connected. There is no dependency on loading MIS/LMIS, clinical calculations,
Client Services, Documents or Supervision. Use protected isolated fresh stores;
old demo records, pending operations and enrollments need not be imported.

Plan implementation in this order:

1. **Storage contract:** use a protected configurable SQLite database outside
   application code, owned through Outreach repositories. Account for existing
   workers, devices/pairing, sync batches, immutable operations, hotspots/peers,
   encounters and associated status/audit/renewal/backup metadata as required by
   their owning later parts. Keep credentials and key material under their
   existing protected-storage rules; ordinary reporting data does not authorize
   access to secrets. Define initialization, schema identity/version, integrity,
   foreign keys, uniqueness, transactions and failure/restart handling. Reject
   incompatible or damaged stores without silently replacing or emptying them.
   Explicitly plan SQLite WAL mode, checkpoint behavior and associated `-wal`/
   `-shm` file handling during normal operation, interruption and restart. Later
   backup/recovery parts must capture a consistent SQLite snapshot using a
   supported mechanism; copying only the main database file while writes are
   active does not establish capture of committed WAL data.
2. **Record handling:** distinguish append-only accepted operation history from
   derived current-state tables. Preserve operation IDs, ownership, entity/revision
   identity and the contract's canonical-content comparison. An identical retry
   reuses its accepted result; a conflicting reused ID must not overwrite history.
   Corrections arrive through permitted phone operations, not office edits of
   accepted history. Preserve supported create/update/delete revision semantics;
   deleted encounters stay in history and are excluded from active current views.
   "Immutable" here means accepted operation contents are not edited by normal
   application workflows. Canonical-content hashes support duplicate/conflict
   detection; they do not alone prove cryptographic tamper protection, signed
   audit history or resistance to privileged filesystem/database modification.
3. **Repository/service boundary:** assign domain behavior to
   `backend/app/services/outreach/` and SQL/storage work to repository adapters.
   Define the local transaction that records one accepted operation, updates its
   derived state and related device/batch status together; acknowledgement may
   follow only a successful commit. Preserve per-operation commit semantics rather
   than treating a whole partially valid batch as one all-or-nothing transaction.
   Full request validation, device authorization and wire responses belong to
   Parts 2-3; establish their storage interfaces here without duplicating policy.
4. **Reporting boundary:** provide a defined read contract for active current
   encounters, workers and hotspots. Part 4 will apply visit_date-based periods
   and count encounters, not operation rows, retries or unique people. Routine
   reporting must omit client codes, remarks, coordinates, raw operations and
   secrets. Keep operational storage and reporting projections distinct without
   inventing a second authoritative data store or joining Outreach to MIS.
5. **Verification:** plan isolated storage/service checks for initialization,
   unsupported/corrupt stores, identity/uniqueness, identical versus conflicting
   retries, revision/prerequisite cases, soft deletion, transaction rollback and
   restart durability. Verify no acceptance is recorded after failed commit and
   retries do not double-count current encounters. Exercise concurrent writers
   and local coordination failures, including WAL-backed commit/restart cases.
   Detailed worker-provisioning, device and
   acknowledgement cases are completed with Parts 2-3, not certified here.

**Contracts and versioning:** use the accepted operation/pairing contract and
fixtures as references. The existing baseline in 02 records server storage
migration 8, synchronized payload schema 6 and API/protocol v1. These identify
the reference system, not a requirement that the new internal SQLite schema
must use version 8. Synchronized payload schema version is independent of
phone-local and server-local SQLite schema versions; a new backend or local
migration does not automatically change the wire schema. Record field/type and
constraint mappings before implementation and retain schema-migration planning
for future new-system updates. Fresh setup does not require demo-store conversion.

**Later handoffs and evidence:** no new API or screen is required solely to prove
storage. Wire/device APIs and browser reporting/status screens are connected in
their owning parts, with explicit unavailable states meanwhile. Define the shared
writer/backup interface now; Outreach-only recovery and complete-dashboard
capture/restore remain separate later acceptance duties. Preserve pending/retry
durability during normal new-system operation. 08's bounded/source-described
Outreach evidence is not live enabled phone or complete recovery acceptance.

**Deliverable and completion condition:** a documented separate storage schema,
operation/current-state contract and repository/service interfaces, with
reviewable isolated evidence for integrity, transaction/failure behavior,
duplicate handling, privacy boundaries and restart durability. This is a future
implementation gate, not a demonstrated pass or full synchronization acceptance.
Parts 2-5 and the overall Phase 8 gate follow.

### Outreach Part 2 - Phone enrollment and security

**Purpose:** connect an authorized phone to the correct office, maintain its
trusted identity/certificate and support controlled retirement or revocation.
Preserve the accepted APK contracts; a backend rebuild is not authorization to
change the phone app or introduce new enrollment methods.

**Dependencies and order:** use Part 1's device/pairing/trust/renewal persistence,
Phase 1's native/device proofs, Phase 2's protected settings and Phase 3 browser
authorization. Plan small journeys in order: enrollment/lifecycle, initial trust,
then signed renewal/recovery. Define the sync-admission interface now; full
operation upload and acknowledgements are completed in Part 3. Device/security
checks need not wait for reporting screens or complete-dashboard backup.

Plan implementation in this order:

1. **Storage and configuration:** define durable pairing, device/worker bindings,
   credential verifiers, lifecycle state, rate-limit state, trust generations,
   renewal grants/receipts and activation history through Part 1's repositories.
   Keep device credentials, pairing secrets, renewal-authority private keys and
   TLS material protected under their separate existing rules. Do not store or
   log raw credentials/QR payloads as routine audit/report data. Distinguish the
   renewal authority from browser TLS, phone TLS and CA keys.
2. **Enrollment and lifecycle service:** retain server-built, locally rendered
   QR-only pairing v1: five-minute, one-use codes, exact envelope/size/time rules,
   full certificate pin and atomic consumption. Preserve hashed-code storage,
   failure limits/throttles, cancellation, regeneration, status and device/worker
   conflict handling. No manual-entry fallback, third-party QR service or
   worker-triggered clearing/re-enrollment is introduced. Distinguish planned
   retirement/replacement from revocation of a lost/compromised device; preserve
   pending-data warnings and authorized re-enrollment rules. Re-enrollment does
   not recover inaccessible unsynced data from an old phone.
3. **Initial trust and renewal service:** preserve authenticated bootstrap and
   confirmation before ordinary sync admission; pairing credentials/configuration
   survive pending bootstrap without requiring a second pairing. Retain the
   accepted signed renewal v1 grant/claim/receipt/confirmation states, exact
   bindings, expiry and replay rules. Grant issuance alone is not phone confirmation.
   Preserve device/worker/dashboard identity, permanent credentials, local records
   and receipts through renewal. Missing/expired trust keys or unreachable approved
   successors pause sync without discarding pending records; retain the contract's
   controlled recovery limits instead of inventing address migration or automatic
   trust replacement. Certificate publication/activation belongs to infrastructure
   with the service-account/key checks and coordination required by the contract;
   an approval user does not directly activate certificates or download private keys.
4. **API and transport:** retain separate browser `/api/outreach` management and
   device HTTPS `/api/v1` authentication. Browser cookies never authorize device
   pairing/trust/sync. Preserve phone port 3443, endpoint/IP/SAN/date/full-pin
   validation, explicit enablement and disabled-state behavior; infrastructure
   owns listeners/TLS/lifecycle. Account for 07's pairing-code create/status/cancel/
   regenerate, device list/revoke/retire and renewal readiness/grant/status/cancel
   browser routes, plus device pairing requests, certificate-trust, renewal claim/
   confirm and health routes. Specify exact fields/types, headers, response/error
   envelopes and limits from the accepted fixtures, not generic replacement JSON.
   Preserve assistant-only enrollment/device lifecycle and admin/assistant renewal
   privileges under Phase 3's selected effective multiple-role policy; officer
   reporting access does not itself authorize phone administration.
5. **Screens:** retain PhoneManagement and CertificateRenewalManagement workflows,
   their existing navigation/access boundaries, locally generated QR display,
   expiry, cancel/regenerate, device status and renewal readiness/confirmation
   feedback. Keep setup/disabled/error/session states explicit. A paired phone
   awaiting initial trust and a renewal awaiting confirmation must not be labelled
   fully ready. Reuse the retained responsive interface; no new map or enrollment
   method is selected. Sync/report controls remain unavailable until their parts.
6. **Verification:** plan strict fixture checks, identity/role denial, expired/
   cancelled/replayed codes, concurrent consumption, throttling, wrong pins/SAN/
   dates/endpoints, device conflicts and revoked/retired admission refusal. Verify
   bootstrap retry/confirmation, grant expiry/cancel/claim races, exact receipt
   recovery, repeat confirmation, invalid signatures and interrupted/restarted
   transitions without lost bindings or pending state. Use isolated stores and
   certificates; live port-3443 checks must not replace the installed demo's
   listener. Record fixtures separately from native listener and real-phone
   evidence. Ordinary post-pairing/post-renewal sync verification is completed
   with Part 3 before integrated Phase 8 acceptance.

**Contract references and handoffs:** use [QR v1](../36_qr_pairing_v1.md),
[renewal v1](../37_certificate_renewal_contract_v1.md), the
[base API contract](../Outreach_LAN_API_Technical_Contract_v1.md) and accepted
fixtures as the detailed wire authority, with 02/03/07/08's capability/evidence
boundaries. QR pairing v1 has no separate embedded signature; renewal uses its
separate provisioned signing/trust mechanism. Do not conflate them. Coordinate
security-state writes with the shared backup interface; Part 5 implements and
verifies coordination required for Outreach-only snapshots. Cross-store barriers,
identity retirement on restore and protected-key recovery are verified with their
owning backup/deployment parts, not certified by enrollment alone.

**Deliverable and completion condition:** documented enrollment/lifecycle/trust/
renewal contracts, protected service/repository and browser/device API boundaries,
connected management screens and reviewable results for the selected journeys
and failures. Explicitly account for deferred post-enrollment/renewal sync and
exceptional recovery evidence. 08's source descriptions and earlier installed-PC
results are not a new-backend full pass. This is a future implementation gate;
Parts 3-5 and the overall Phase 8 gate follow. This update performs
no implementation, phone operation, certificate activation or application testing.

### Outreach Part 3 - Synchronization, retries and acknowledgements

**Purpose:** accept the existing phone's one-way operation uploads durably and
tell it exactly which operations were accepted. Preserve the accepted wire
contract and pending-data safety without adding MIS writes, office record editing,
background synchronization or a new Android feature.

**Dependencies:** use Part 1's operation/projection transactions and Part 2's
active device identity, confirmed trust and admission checks. Reuse Phase 2's
errors, diagnostics, runtime configuration and writer-coordination interface.
Reporting screens and complete-dashboard backup are not prerequisites for an
isolated working upload/status journey.

Plan implementation in this order:

1. **Storage and commit boundary:** connect the sync service to Part 1's batch,
   operation, revision, projection and device-status repositories. Keep each
   accepted operation and its derived state durable before acknowledging it.
   One rejected operation does not undo separately committed valid operations.
   Define interrupted-batch recovery, response loss after commit and status-update
   failure so an uncertain request can be retried without duplicate records or
   premature phone cleanup. Preserve batch/operation identity and conflict checks.
2. **Validation and service logic:** validate the existing envelope and worker,
   hotspot and encounter payload contracts, ownership, parent dependencies and
   revisions. Preserve provisional paired-worker confirmation and child-operation
   admission rules. Process in ascending sequence order, handling identical
   operations as duplicate acknowledgements and conflicting content/revisions
   under the existing permanent/retryable error rules. Preserve UTC event/receipt
   timestamps separately from local `visit_date`; clock drift and future service
   dates follow the contract's warning rules, not silent date rewriting.
3. **Device API:** retain `POST /api/v1/sync/batches` and
   `GET /api/v1/sync/status` under the separate authenticated phone listener.
   Require matching active device/worker bindings and confirmed certificate trust;
   browser sessions cannot authorize either route. Preserve protocol v1, payload
   schema 6 and the exact fields/types/envelopes/fixtures, with the 1 MiB JSON
   body and 100-operation batch limits, empty-batch refusal and one active upload
   per device. Account for concurrent different-device requests and actual SQLite
   writer behavior without promising unmeasured throughput. Retain existing
   enablement/admission restrictions; do not bypass a restricted upload response
   to make a demonstration appear successful.
4. **Acknowledgements and retry contract:** HTTP 200/`ok: true` for a processed
   batch can include accepted and rejected operations; it is not blanket success.
   Only exact accepted operation/revision entries authorize acknowledgement on the
   phone. Retry the same batch ID only for the same body; after partial results,
   remaining operations use a new batch ID. Preserve per-operation retryable flags,
   request IDs, safe messages, warnings and retry-delay fields. Sync-status last
   accepted sequence/ID values are support indicators, not authority to clear
   every earlier operation or disclose other workers' records.
5. **Retained phone journey and status:** preserve foreground worker-triggered
   Sync, progress/Stop and the existing bounded transient retry policy, leaving
   pending or rejected operations saved for subsequent action. Do not replace it
   with automatic background upload or treat stopping/timing out as proof that
   the server rolled back. Android behavior is verified against the separate
   project's accepted contract; this roadmap authorizes no APK code change.
   Browser operational status/report presentation is connected in Part 4.
6. **Verification:** plan isolated valid/mixed batches, ownership/type/schema
   refusal, payload/count boundaries, duplicate/conflicting batch and operation
   IDs, missing parents/revisions, soft deletion, concurrent devices and same-device
   overlap. Verify rollback before commit, response loss after commit, partial
   completion/restart/retry, safe status fields, expiry/revocation/trust admission
   and temporary storage/refusal responses. Include exact accepted receipts,
   retained pending/rejected data and unchanged active encounter counts on retry.
   After isolated checks, plan real-phone enrollment-to-sync and renewal-to-sync
   journeys with outage/retry evidence, using independent stores/listeners and
   protecting the installed demo. Native results and fixtures remain distinct.

**Cross-part acceptance:** complete the post-enrollment/post-renewal sync checks
deferred from Part 2 before integrated Phase 8 acceptance. Part 3 verifies durable
acceptance and retry handling; Part 4 separately verifies that current-state
reporting excludes deleted encounters and never counts retries as extra visits.
Retain the accepted phone cleanup/retention rules: exact acknowledgements are
required, pending data remains durable, and a status indicator or server outage
must not trigger deletion. Do not invent a new phone retention policy here.

**Coordination and evidence:** define local writer-interface/refusal behavior
and secret-free diagnostics now. Part 5 implements and verifies the actual
Outreach-only snapshot coordination and its applicable admission/refusal behavior
with sync and security-state writes. The later complete-dashboard backup phase
implements cross-store barriers; post-restore identity/retry safety is verified
under the applicable scoped or complete recovery contract.
Use the base API contract, accepted fixtures and Parts 1-2's trust rules. 08's
source inventory and disabled-route observations are not live sync acceptance;
earlier installed-PC passes identify different artifacts and do not certify the
new backend.

**Deliverable and completion condition:** documented upload/status, transaction,
validation, partial-result and retry contracts; connected services/repositories
and device APIs; and reviewable isolated/native evidence for the accepted phone
journey and failure cases. Acceptance requires no lost pending operations, false
acknowledgements or duplicate current records under the selected contracts.
This is a future implementation gate, not a demonstrated pass. Part 4 follows;
Part 5 and the overall Phase 8 gate follow. This update performs no
implementation, phone synchronization or application testing.

### Outreach Part 4 - Reports and screens

**Purpose:** make accepted Outreach records usable through the retained Summary
and Records views, filters and hotspot drill-down, with authorized operational
status/audit access. Reports describe service encounters, not unique clients or
MIS-linked clinical histories. No map or new reporting export is introduced.

**Dependencies:** consume Part 1's separate current-state projections and Part 3's
accepted operation results; reuse Part 2's device lifecycle/status contracts,
Phase 3 browser authorization and the established interface conventions. Isolated
report fixtures may be used before live synchronization is available, but the
integrated gate requires the sync-to-report journey. No loaded MIS/LMIS, clinical
KPI or Supervision dependency is introduced.

Plan implementation in this order:

1. **Data access:** query active current encounters with worker/hotspot identities
   through Outreach repositories. Exclude deleted encounters and never count
   operation history or retries as extra records. Group workers/hotspots by stable
   IDs so same-name entities stay separate; retiring/revoking a phone does not
   erase its previously accepted service records. Define consistent reads during
   synchronization and request/refresh behavior so screens do not silently combine
   different filter selections or pretend separate requests are one atomic snapshot.
2. **Reporting service:** preserve visit_date calendar-month boundaries, shared
   worker/hotspot filters, available-month/options behavior and selected-month
   hotspot summaries. Count recognized performed tests separately from commodity
   sums and DIC referrals; do not combine unlike service measures into one total.
   Preserve the accepted test-label aliases, not-performed labels and separate
   unrecognized-value counts from the reporting mapping. This normalization is
   reporting-only; do not change sync admission or rewrite stored phone payloads.
   Retain detail labels, quantity units and missing-value behavior; explicitly
   record any still-unconfirmed unit label rather than inventing one.
3. **API and privacy:** retain browser
   `GET /api/outreach/report/months`, `/options`, `/summary` and `/records` under
   their shared report prefix. Preserve consumed month/workerId/hotspotId/search/
   page inputs and response fields/envelopes, including existing 25-record pages,
   sorting, search scope/limits and page-boundary handling. Specify these from
   source before implementation. Apply Phase 3's selected effective admin/officer/
   assistant reporting policy. Routine responses and search must not expose client
   codes, remarks, coordinates, device IDs, raw operations or secrets; frontend
   hiding is not sufficient. Device APIs keep their separate authentication.
4. **Screens:** retain Outreach navigation, Summary/Records tabs, month/worker/
   hotspot controls, service totals, test-result warnings, hotspot summary and
   drill-down into Records. Preserve debounced record search, pagination, expanded
   permitted details and responsive presentation. Specify filter/page reset and
   stale-request handling; record search is not automatically a summary filter.
   Distinguish disabled reporting, empty month/no matches, unavailable storage,
   loading, denied access and expired sessions. No synthetic preview is enabled
   as a normal product fallback or presented as actual office data.
5. **Operational status/audit:** retain `GET /api/outreach/status` and `/audit`
   with their existing status/events envelopes and validated audit-limit contract.
   Apply the distinct policies: status is available to permitted admin/officer/
   assistant users, audit to permitted admin/officer users. Account for their
   actual existing UI/support consumers without inventing a new audit screen.
   Keep operational diagnostics separate from routine reports and ensure permitted
   support fields do not expose credentials, QR/JWS secrets or raw service payloads.
   Phone and renewal administration remain in Part 2, not implied by report access.
6. **Verification:** plan fixed-date isolated cases for month boundaries, delayed
   upload, updates/deletion, retry duplicates, partial rejection, same-name IDs,
   retired/revoked phones and recognized/unrecognized test labels. Compare summary,
   hotspot drill-down, Records filters/counts/pages/details and search against
   the exact intended scopes, including zero-record cases and quantity units.
   Check direct endpoint access and forbidden fields, audit/status role differences,
   disabled/storage/session failures, concurrent sync/refresh and responsive browser
   journeys. Complete real accepted sync-to-report and restart-persistence checks
   with separate evidence from fixtures and old installed-PC observations.

**References and evidence:** use the
[reporting mapping](../Outreach_Minimal_Reporting_Data_Mapping.md), 02/03's
privacy/counting boundaries and 07's source/routes. 08 observed a disabled
reporting response and records other enabled reporting routes as source-only;
that is not full enabled reporting, visual or live-phone acceptance. Capture
new-system outputs and explicit dispositions for missing references separately.

**Deliverable and completion condition:** documented reporting/status/audit
contracts, privacy-safe repository/service projections, authorized browser APIs
and retained Summary/Records journeys, with reviewable evidence for correct
encounter-based counts, outputs, filters and failure/access behavior. This is
a future implementation gate, not a demonstrated pass. Part 5 follows; the overall
Phase 8 gate follows it. This update performs no implementation,
phone operation or application testing.

### Outreach Part 5 - Outreach-only backup and recovery

**Purpose:** preserve and verify the separate Outreach database and its associated
backup metadata, and define safe scoped recovery. This is not a complete-dashboard
archive, private-key recovery set or whole-computer restore.

**Dependencies:** use Part 1's schema/WAL/transaction contracts, Parts 2-3's device
identity and retry state, Part 4's report verification and Phase 2's protected
paths/coordination interface. Outreach owns this capability under 03; share
low-level utilities with later complete-backup work without merging artifact
scope or claiming those later workflows are already implemented.

**Coordination ownership:** implement and verify the real coordination required
for Outreach-only snapshot consistency in this part, including synchronization,
device/trust/renewal writes and scoped backup status/event updates. Select the
SQLite snapshot/locking or admission-control mechanism explicitly; an injected
busy response or always-allow interface alone is not implementation evidence.
This does not require pausing unrelated dashboard stores. The later complete-
dashboard backup phase owns coordinated capture/barriers across all included
stores and verifies their integration with this scoped capability.

Plan implementation in this order:

1. **Storage and artifacts:** configure a protected dedicated backup destination
   separate from live storage and application code. Preserve the scoped SQLite
   snapshot, checksum and minimal manifest contract: format/schema/application
   versions, UTC creation time, byte size, integrity result, required entity counts,
   reason and verified status. Preserve non-sensitive naming and backup-event
   records. Define consistent WAL-aware snapshot capture and source-snapshot count
   comparison; copying only an active main database file is insufficient. Do not
   infer that a scoped SQLite backup is encrypted or contains separately protected
   TLS/renewal keys, pairing pepper, accounts or other dashboard stores.
2. **Creation and verification service:** retain manual creation, the daily-sync
   backup capability and pre-migration/pre-deletion/baseline safeguards described
   in the runbook. Specify the daily trigger, timezone/day boundary, retry after
   backup failure and interaction with Part 3's committed acknowledgements before
   implementation. A post-sync backup failure cannot undo a committed operation
   or justify falsely acknowledging an uncommitted one. Verify each snapshot
   read-only for integrity, application/schema identity, required tables, counts,
   checksum and manifest before marking it successful; record failure honestly.
   Block destructive maintenance if its required verified pre-action backup fails.
3. **Status/manual API and existing consumers:** retain browser
   `GET /api/outreach/backups/status` and `POST /api/outreach/backups` with their
   consumed envelopes and status/manual-creation metadata. Apply Phase 3's selected
   status access for admin/officer/assistant and creation access for admin/officer.
   Return safe identifiers/filenames/time/size/checksum/status rather than record
   payloads or internal server paths. Account for existing UI/support consumers;
   a dedicated backup reporting screen or browser restore button is not implied.
   Keep disabled, unavailable, permission/session and verification failures distinct.
4. **Restore drill and scoped recovery:** preserve an isolated test-directory drill
   that checks snapshot integrity, schema, counts, device state and report queries
   without replacing live storage. The existing restoreDrill helper is not an
   implemented live restore or key-restoration tool. Define a separately reviewed
   administrator maintenance procedure for future live recovery: preserve current
   state as an incident copy, quiesce affected listeners/writers, verify and stage
   the selected backup, control database/WAL handles and files, apply protected
   permissions and verify health/data before reopening admission. Keep failed
   staging and prior accepted state recoverable; never create a blank replacement
   as recovery. Record format/schema compatibility and rollback criteria explicitly.
5. **Device and retry safety:** reconcile restored device/trust/grant/receipt and
   accepted-operation state with newer phone-local state before permitting sync.
   Specify the applicable retirement/re-enrollment and pending-data policy with
   Parts 2-3 and the owning recovery contracts; do not assume restoring an older
   snapshot permits continuing every credential, certificate generation or receipt.
   Verify duplicate/revision/status behavior after recovery without discarding
   pending records. Separate database recovery, protected-key recovery and complete
   machine recovery; success in one does not establish the others.
6. **Verification and operator guidance:** plan isolated manual/daily snapshots,
   WAL activity, concurrent sync, write/integrity/checksum/manifest failures,
   insufficient space, corrupt/incompatible backups and restart/status persistence.
   Verify isolated restore content and post-recovery reports/identity/retries with
   synthetic inputs, recording native boundaries separately. Document operator
   steps and retention/capacity decisions; do not silently delete live records or
   verified backups under an unapproved retention policy. Keep all live backups
   and private recovery material out of ordinary release/installation packages.

**Off-computer and operational boundaries:** the existing runbook records a manual
weekly encrypted, verified copy to restricted Google Drive; its exact protection,
access and separate recovery-secret procedure remains to be agreed/tested before
real-data use. Carry that open operational decision forward; no automatic cloud
upload, new cloud integration or performed transfer is selected here. Historical
encrypted-USB instructions are not a second mandatory weekly workflow. Distinguish
the scoped backup's triggers/retention from later complete-dashboard scheduling.

**References and evidence:** use the
[Outreach runbook](../Outreach_Backup_Restore_Runbook.md), current backup producer,
02/03's scope/security boundaries and 07/08's evidence labels. Neither an existing
method name nor earlier fixture results establish native live restore or whole-PC
recovery acceptance. Reconcile procedure/source differences explicitly rather
than silently claiming they are all implemented. Complete-dashboard backup later
verifies capture/restore of Outreach alongside the other application stores and
real shared barriers; it does not replace this scoped capability's contract.

**Deliverable and completion condition:** a documented scoped artifact, trigger,
verification, API and recovery contract; selected retention/device-safety policies;
and reviewable evidence for verified creation and isolated restoration, with live
recovery and off-computer procedure limitations explicitly dispositioned before
real-data/release acceptance. This is a future implementation gate, not a new
backup or recovery pass. The overall Phase 8 completion gate follows.
This update performs no implementation, backup, restore, upload or phone testing.

### Phase 8 - Integrated completion gate

**Purpose:** accept the five Outreach parts together as an integrated phone-to-
dashboard capability after implementation. This gate does not merge Outreach
with MIS/LMIS, replace complete-dashboard recovery or authorize changes to the APK.

Phase 8 is functionally complete when:

- **All five parts meet their conditions:** separate SQLite storage, enrollment/
  trust/renewal, synchronization, reporting and scoped backup/recovery have their
  required contracts, implementation and reviewable evidence accounted for.
- **The full phone journey works:** an authorized assistant enrolls a phone,
  initial trust is confirmed, permitted operations sync durably and the resulting
  current encounters appear correctly in Summary/Records. Verify renewal followed
  by ordinary sync without losing device identity, credentials or pending data;
  retirement/revocation and subsequent admission follow their selected policies.
- **Durability and retries agree:** operation/projection/batch state survives
  restart, partial acceptance and response loss. Exact acknowledgements alone
  authorize phone cleanup. Identical retries do not duplicate records/counts;
  rejected/pending operations stay recoverable. Preserve revision, ownership,
  prerequisite and timestamp/visit-date distinctions across storage, API and reports.
- **Security and privacy hold across parts:** separate device/browser credentials,
  exact accepted wire contracts, phone HTTPS/pinning, protected keys and selected
  effective browser roles are enforced. Reporting access does not grant phone
  administration or expose client codes, remarks, coordinates, raw operations or
  secrets. Disabled/expired/revoked/untrusted states do not appear ready or permit
  prohibited sync. No MIS linkage, source writes or fabricated production preview
  is introduced.
- **Reporting matches accepted current state:** reconcile totals, recognized/
  unrecognized test labels, quantities, visit-month/worker/hotspot filters,
  drill-down, record search/pages and status/audit access with Part 4's scopes.
  Updates and deletion affect current encounters once; retries and retired phones
  do not incorrectly add or erase accepted service history.
- **Scoped protection is verified:** demonstrate WAL-consistent Outreach backup
  creation, integrity/checksum/manifest verification, correct status and an isolated
  restore drill. Verify real Outreach-only snapshot coordination with sync and
  security-state writes, not only interface fixtures. Exercise recovery
  identity/retry policies. Clearly disposition live-recovery, off-computer
  protection, retention and exceptional recovery limitations; do not relabel an
  isolated database drill as live restore, key recovery or whole-PC recovery.
- **Integration evidence is reviewable:** record source/build/APK identities,
  accepted fixture versions, isolated inputs, expected/actual results, failure
  cases and remaining limitations. Separate fixture/service, native Windows/TLS,
  rendered browser and actual-phone evidence. Full live-phone compatibility needs
  its own observed results; old installed-PC passes, method names or disabled-route
  checks cannot establish acceptance of the new backend. Recheck earlier shared
  identity/configuration/core flows where Outreach integration changed them.

**Completion decision:** accept Phase 8 only after the five part conditions and
integrated journeys above are satisfied or have explicit approved dispositions.
Outstanding or deferred evidence remains labelled as such, never as an executed
pass. Document decisions before implementing affected behavior, not after a
failed acceptance run. Preserve isolated stores/listeners during development;
this gate authorizes no operation on the existing demo or real phones now.

Handoff protected paths, schema/version mapping, device/trust/receipt state,
Outreach artifacts and writer/admission interfaces to the later complete-backup
and operational phases. Those phases verify actual shared barriers, multi-store
capture/restore, protected-key/whole-machine recovery and release rehearsal.
Real-data activation must resolve its applicable off-computer protection and
recovery requirements; Phase 8 functional acceptance alone is not permission to
deploy, replace the demo or claim full-system protection.

**Roadmap status:** all five Phase 8 parts and the integrated gate are defined.
No implementation, phone compatibility, backup/recovery or verification pass is
claimed. Phase 9 Parts 1-5 follow; later operational/deployment work remains to
be planned. This update performs no application
testing, synchronization, backup, restore or deployment.

## Phase 9 - Build complete-dashboard backup and recovery

**Goal:** protect the defined dashboard data together in verified encrypted
archives and provide controlled recovery, building on the module handoffs in
Phases 1-8. This is distinct from Phase 8's Outreach-only backup and from a
complete computer image or private-key recovery set.

| Part | Planned scope | Current roadmap status |
| --- | --- | --- |
| 1 | Backup contents, exclusions, encryption and protected setup | Defined below |
| 2 | Consistent multi-store capture, verification and publication | Defined below |
| 3 | Scheduling/catch-up, catalog, status/manual controls and retention | Defined below |
| 4 | Staged restore, scoped/whole-system recovery boundaries and verification | Defined below |
| 5 | Integrated completion conditions and operational handoffs | Defined below |

These are future development requirements; writing this outline does not create
an archive, initialize credentials or authorize restore/deployment.

### Complete backup Part 1 - Contents and protection

**Purpose:** define exactly which data a complete-dashboard archive protects,
what it excludes and how backup/recovery secrets are managed before implementing
capture or restore. An encrypted file alone is not evidence of complete recovery.

**Dependencies and ownership:** the complete-backup service owns orchestration,
protected setup and artifact contracts under 03. Use Phase 2's validated paths,
security/configuration and coordination interfaces; Phase 3's account/access
contracts; Phase 4's source mapping; Phase 7's filesystem stores; and Phase 8's
SQLite/device-state handoffs. Reuse lower-level utilities without making the
Outreach-only artifact and complete archive interchangeable.

Define and validate the planned contents:

| Data group | Required scope to specify |
| --- | --- |
| MIS/LMIS | Explicit configured Access sources, original file identities/relative names and stable read-only capture; no parsed RAM cache is an authoritative backup source |
| Accounts | The actual fresh-system account store shared with login: users/password hashes, active state, roles, permissions, assignments and management audit data; do not substitute a stale legacy users.json |
| Documents | Stored document files and catalog metadata together, with staging/recovery content explicitly accounted for |
| Client registry | The configured archived/inactive registry CSV and its selected recovery requirements |
| Supervision | Saved review snapshots, comments, status/actor/version metadata and applicable retained recovery files |
| Outreach | A consistent separate SQLite snapshot including operation history, projections, devices and trust/renewal state, plus associated artifact metadata selected by the format |
| Archive identification | Format/application/schema versions, archive/dashboard identity, capture time, group presence and file sizes/hashes needed for verification and recovery |

**Source-scope decision before implementation:** 03 describes selected MIS/LMIS;
the existing operations guide describes all `.accdb`/`.mdb` files in configured
source folders, not merely the active loaded pair. Specify the new configured
capture set explicitly and reconcile it with the existing producer and Phase 4.
Do not silently narrow coverage to two filenames or claim all-folder coverage
when only the active pair was captured. Define required versus optional groups,
including a fresh system's legitimately absent stores, and distinguish that from
a required store disappearing or becoming unreadable during capture.

Plan protection and setup in this order:

1. **Paths and boundaries:** define validated live-source, output, secret and
   private-work paths with restrictive service/administrator permissions. Keep
   writable runtime stores external to application code and prevent source/output/
   scratch overlap or unsafe links. Reuse the single validated account path from
   Phases 2-3; configured office paths are not hard-coded developer defaults.
2. **Archive protection:** preserve encrypted, authenticated archive protection,
   format/version identification and portable recovery using the owner-held
   password. Record the algorithm/KDF, limits and compatibility contract before
   implementation, using the existing producer as reference. Do not silently
   replace encryption with ZIP or equate checksums with tamper authentication.
3. **Protected setup:** retain guided password choice/confirmation and the existing
   minimum-length baseline, with Windows-protected service-side storage for later
   scheduled/manual creation. Prove the Python/runtime integration with the
   protected-store mechanism and intended service SID/ACLs rather than assuming
   current Node helpers transfer unchanged. Handle cancellation, mismatched
   confirmation and incomplete/corrupt setup without silently replacing secrets.
   Login remains available when backup setup is missing; status must say setup
   required rather than imply Outreach-only copies protect the whole dashboard.
4. **Recovery-secret custody:** keep the recovery password outside the dashboard
   PC and separate from archives. A machine-protected local credential blob is
   not a portable recovery password; changing setup cannot decrypt older archives
   whose password is lost. Define operator custody/instructions without putting
   passwords in command lines, logs, browser responses or ordinary packages.
5. **Exclusions and recovery map:** exclude raw configuration, browser sessions,
   CA/server private keys, renewal-authority private material, pairing pepper,
   ordinary application code and old update recovery copies from the data archive.
   Account for excluded configuration/key recovery through separate protected
   procedures; do not add every file in a shared directory automatically. Outreach
   enrollment verifiers/history remain sensitive included data even though keys
   are excluded. Capture of a backup catalog is an explicit format choice, not an
   automatic extra data group or assumption that all metadata belongs in the archive.
6. **Verification plan:** use isolated stores to check configured group coverage,
   fresh/missing-store distinctions, exclusions, unsafe/overlapping paths and
   secret-free metadata. Plan protected setup/access/cancellation and recovery-
   password portability checks with native Windows evidence separate from mocks.
   Full round-trip decryption/capture/publication is Part 2; actual restore and
   key/configuration/device reconciliation are completed in Part 4 and operations.

**Evidence and later boundaries:** use 02/03's capability/scope decisions, 07's
store inventory, 08's known backup failures and the existing complete-backup
operations/security guides as source-identified references. Old guide claims do
not establish a current successful archive or justify reproducing BEH-09/12.
Clean installation needs no conversion of old demo archives. Future updates to
the new system still require version/compatibility and data-preserving migration
planning; private-key and whole-computer recovery remain separately accounted for.

**Deliverable and completion condition:** a reviewed group/exclusion manifest,
explicit MIS/LMIS coverage decision, archive/protected-setup contracts and
recovery-responsibility map, with isolated/native evidence for the implemented
setup and boundary checks. This is a future implementation gate, not proof of
verified capture or restore. Parts 2-5 follow. This update performs
no implementation, credential setup, backup, restore or application testing.

### Complete backup Part 2 - Consistent creation and verification

**Purpose:** capture the Part 1 data groups into one authenticated encrypted
archive, verify its contents and publish it safely. Backup success requires a
consistent verified artifact and completed safety checks, not merely a created
file or a checksum. Actual live restore remains in Part 4.

**Dependencies:** resolve Part 1's source/group/protection contracts first. Use
the shared coordination interface from Phase 2 and implement its real cross-store
integration with accounts, registry, documents, reviews and Outreach writers.
Reuse Phase 8 Part 5's scoped SQLite expertise without treating its backup as
the complete archive. Define the job-result/catalog-publication handoff with
Part 3 now; implementing capture does not require the whole scheduler or UI first.

Plan implementation in this order:

1. **Capture plan and private workspace:** resolve the explicit source set and
   required/optional groups through their owning adapters. Create a fresh private
   job workspace with validated native permissions before writing plaintext.
   Keep sources, encrypted output and secret/work paths separate. Establish
   per-job identity, capacity/size limits, cancellation points and failure cleanup;
   do not scan arbitrary directories or use default development paths as sources.
2. **Cross-store coordination:** admit only one complete-backup job, pause new
   affected mutations and drain in-flight/queued writes before inventory/capture.
   Cover account/role changes, registry replacement, document upload/delete,
   review create/refresh/save/issue and Outreach sync/device/trust/renewal writes.
   Recheck multipart writes after parsing so an upload cannot cross the capture
   boundary. Specify lock ordering, drain timeouts and interactions with scoped
   Outreach backups to avoid deadlocks or inconsistent snapshots. Preserve the
   existing retryable phone-unavailable contract and pending-data safety; define
   safe browser busy/error handling without falsely reporting saved changes.
   Read-only reporting may continue against its defined consistent data views.
3. **Stable source capture:** record presence, file sets/identities and hashes;
   capture Access/filesystem groups and consistent account/Outreach SQLite
   snapshots with WAL-aware mechanisms. Treat files/metadata as a coherent group,
   not independent successful copies. Reject selected required-source loss,
   instability, unsafe links/locks or failed snapshot/integrity checks. Application
   barriers do not control external Access exports: define operator source-stability
   requirements and detect changes without claiming to freeze external writers.
   Never write into the source Access databases or silently change selected files.
4. **Encryption and verification:** use Part 1's selected authenticated format,
   manifest and recovery-secret contract. Reopen/decrypt and reconstruct the
   captured contents in protected isolated work storage; compare group presence,
   names, lengths and hashes, and verify SQLite identity/schema/integrity plus
   the selected source-snapshot counts. Validate archive structure/limits and
   reject corruption or missing authentication rather than accepting a readable
   container alone. Recheck source stability over the recorded capture boundary.
5. **Cleanup, release and publication:** specify the safe ordering of verification,
   final stability checks, private-workspace cleanup, writer-lease completion and
   no-overwrite final archive publication, preserving the existing safety outcome.
   Release acquired barriers on every failure path. Publish success only after
   required checks finish; cleanup/lease/publication failure must not masquerade
   as a completed backup. Preserve earlier verified backups. Hand verified job
   metadata to Part 3 for durable catalog recording before success is advertised
   through its normal status/retention workflow; distinguish a verified file whose
   catalog recording failed from a fully registered successful job.
6. **Failure and interruption policy:** define handling for private-workspace,
   encryption/decryption, source/snapshot, destination-space and publication errors.
   Preserve interrupted encrypted partials or private recovery evidence under
   controlled access when cleanup cannot safely finish; do not adopt them as
   successful archives or broadly delete orphan files. Keep safe diagnostics
   separate from plaintext records, passwords and internal paths. Failed capture
   cannot trigger pruning or overwrite the previous accepted archive.
7. **Verification:** plan isolated multi-store content comparisons, actual async
   writer draining, queued-review failure recovery, late multipart writes and
   concurrent sync/scoped-backup attempts. Include source changes, missing groups,
   WAL activity, corrupt/wrong-password/truncated archives, cleanup failure,
   cancelled/interrupted jobs, restart and no-overwrite publication. Prove barriers
   are released safely and rejected phone writes remain retryable. Native service
   identity/ACL/DPAPI and real Access cases need their own evidence; fixtures alone
   cannot establish target-PC behavior or content/period compatibility.

**Contracts and ownership:** services orchestrate the job; repositories/platform
adapters provide filesystem/SQLite/native security operations; API adapters do
not implement a second backup engine. Record exact acquisition/publication and
failure-state contracts before implementation. Part 3 supplies scheduling,
catalog, public status/manual actions and retention; Part 4 supplies staged
restore and identity/key/configuration reconciliation. An isolated verification
reconstruction is not live restore or a new browser restore feature.

**Evidence boundary:** 08 records BEH-09/12 creation failures, not a successful
current-source full archive. Preserve the capability and selected safe outcomes,
not undefined helpers or missing asynchronous waits. Existing engine/operations
guides are references; earlier native artifacts or mocked checks do not certify
the rebuilt producer. Old demo archive conversion remains outside clean-install
scope, while future new-system archive/version compatibility is explicitly planned.

**Deliverable and completion condition:** a documented capture/verification/
publication lifecycle, actual cross-store writer integration, protected archive
producer and reviewable evidence that all selected groups survive authenticated
reconstruction and required failures preserve sources/prior backups. Part 3's
catalog handoff must be specified; complete catalog/status acceptance occurs
there. This is a future implementation gate, not a backup or restore pass.
Parts 3-5 follow. This update performs no implementation,
credential operation, backup, restore or application testing.

### Complete backup Part 3 - Scheduling, status, catalog and retention

**Purpose:** make Part 2's verified archive producer usable through the existing
automatic schedule and Backups dialog, while tracking completed jobs and safely
retaining recovery points. A requested/running job is not a successful backup.

**Dependencies:** use Part 1's protected setup/destination and Part 2's single-job
capture/publication contract and verified results. Reuse Phase 3 authorization,
shared error conventions and the retained frontend shell. Complete-dashboard
scheduling/catalog/pruning belongs here, independently of Phase 8's Outreach-only
daily-sync artifacts and retention policy. No live restore is added.

Plan implementation in this order:

1. **Catalog and job state:** maintain a private durable versioned catalog through
   backup-owned storage adapters, recording verified artifact identity, filename,
   time, size/hash and applicable scheduled-day metadata. Specify validation,
   atomic publication, file/catalog reconciliation and restart state; do not
   expose source paths, credentials or records. A published encrypted file whose
   catalog update failed remains review evidence, not automatically adopted success.
   Catalog history is service state, not an implied new browser history screen
   or a mandatory archive data group.
2. **Schedule and retries:** preserve daily 17:00 scheduling in the dashboard PC's
   local timezone, one latest catch-up after downtime and the initial enabled-start
   catch-up. Do not create a job for every missed day. Preserve one active job,
   five-minute automatic failure backoff and manual retry independent of that delay.
   Specify startup/shutdown, clock rollback/forward, timezone/day boundaries and
   scheduled/manual overlap behavior from the actual service before coding.
   Coordinate installer first-backup verification so routine scheduling does not
   race onboarding or falsely complete its acceptance; native installer integration
   is verified with the later deployment work.
3. **Results and failure handling:** publish ordinary successful status only after
   Part 2's verification/publication and required catalog/context completion.
   Preserve the difference between latest attempt, latest verified backup, running,
   setup-required, error and retention-review warning. Missing/corrupt latest
   artifacts must not remain advertised as intact; attempt replacement according
   to the selected schedule while retaining damaged evidence and stopping unsafe
   pruning. Catalog/read/context failures need explicit recoverable behavior,
   not silent catalog reset or broad directory cleanup. A missing backup setup
   leaves normal login available with an accurate status.
4. **API and screen:** retain `GET /api/lan-backups/status` and
   `POST /api/lan-backups` with their consumed `{ success, backup }` envelopes,
   no-store handling and effective admin/officer/assistant access. Preserve the
   distinction from Outreach-only creation, which has a different role boundary.
   Retain asynchronous manual acceptance (202) and already-running conflict (409)
   with frontend handling; 202 is not verification success. Connect the existing
   account-menu Backups dialog, latest-backup/schedule/error status and Back Up
   Now action without daily password entry. Preserve responsive, denied/session,
   setup-required and pending/polling behavior; no browser restore, archive download
   or new catalog-list endpoint is selected merely because the catalog exists.
5. **Retention:** preserve the union of 14 most recent recorded daily buckets,
   eight weekly buckets and six monthly buckets under the existing selection
   rules. Recent daily buckets also retain their manual snapshots; this is not
   a fixed 28-file limit. Preserve the newly captured archive despite clock rollback.
   Run pruning only after verified publication and durable catalog completion;
   validate exact catalog-owned targets before removal and never delete unknown
   files, source data, Outreach-only bundles, keys or unrelated backups. Record
   pruning failures as review warnings without turning a successful new capture
   into a false creation failure. Do not silently apply these rules to live
   Outreach records or Phase 8's unapproved scoped-retention decisions.
6. **Operator handoff and verification:** document approved manual off-computer
   copying of encrypted archives, verification of the copied bytes and separate
   recovery-password custody; automatic cloud upload is not introduced. Plan
   isolated fixed-clock daily/catch-up/initial-start cases, automatic/manual retries,
   overlap, restart and catalog publication failures. Test bucket selection with
   multiple manual snapshots, clock changes, corrupt/missing latest files, unsafe
   deletion targets and interrupted pruning. Check direct API roles, setup/error/
   warning transitions, actual dialog behavior and responsive rendering. Record
   target service/timezone evidence separately from simulated-clock fixtures.

**Acceptance and evidence boundaries:** resolve detailed schedule/retention/error
contracts before affected implementation, using the current producer, operations
guide and 02/03/07/08. Existing source registration, historical scheduling tests or
the Backups dialog's presence do not establish successful capture in the rebuilt
system. Retention must consume genuinely verified Part 2 artifacts; do not use
fabricated product-success records to bypass that dependency. Installer checks,
live recovery, protected-key recovery and full release acceptance remain owned
by their later work, with explicit handoffs rather than implied completion.

**Deliverable and completion condition:** documented catalog/job/schedule/API/
retention contracts; integrated verified capture and status/manual controls; and
reviewable evidence that scheduled/manual jobs register honest results and retain
only the intended recovery points without unsafe removal. This is a future
implementation gate, not a scheduled-backup or retention pass. Part 4 follows;
Part 5 follows. This update performs no implementation, scheduling, backup,
pruning, off-computer transfer, restore or application testing.

### Complete backup Part 4 - Staged restore and recovery

**Purpose:** restore the defined dashboard data to a selected archive's point in
time through controlled administrator maintenance, preserving prior stores and
rollback evidence. Restore is not a merge, recovery of later changes or an
application downgrade. It does not implicitly restore excluded keys/configuration.

**Dependencies and boundaries:** use Parts 1-3's artifact, recovery-password,
catalog and setup contracts; module-specific data validation; Phase 8's device/
retry safety; and the proved Windows service/HTTPS approach. The destination
requires a compatible reviewed application, configured service and independently
validated certificates/renewal authority. Document deployment prerequisites now;
full replacement-PC installation and key recovery are verified with later
operational work. Old demo archive conversion remains outside rebuild scope.

Plan implementation in this order:

1. **Check and compatibility:** provide a guided Windows-administrator CLI/tool
   with read-only-to-live-state Check as its default, preserving the existing
   separation from browser backup status/manual creation. Check may use protected
   verification scratch; it must not stop services, switch live settings or replace
   stores. Validate archive authentication/password, structure, format/application/
   schema compatibility, account/admin viability, review identities, document
   references, SQLite integrity and required groups. Define the new system's
   compatibility matrix explicitly rather than treating equal package strings as
   proof of equal builds or automatically migrating/downgrading unknown schemas.
2. **Protected staging:** reconstruct to a new separate protected data destination,
   verify bytes/group metadata and leave original stores untouched. Reject unsafe
   paths, overlap, insufficient space, corrupt references and missing required
   data. Restored Access copies remain service-read-only; staging copies are not
   authorization to write into the original MIS/LMIS databases. Record the archive
   point-in-time and show what later changes cannot be recovered from it.
3. **Review and journal:** show verified archive/destination identities, date,
   coverage and proposed path changes before explicit operator restore confirmation.
   Bind that decision to the checked archive/configuration identities; recheck on
   change. Persist a protected recovery journal and exact rollback configuration,
   applicable local backup-password/setup/catalog state and original service state
   before mutation. A LAN application-admin role alone does not grant Windows
   administrator access or waive this maintenance confirmation.
4. **Controlled switch:** drain/quiesce affected activity, stop only the verified
   service and require its relevant listeners to be free without killing unknown
   processes. Validate destination security identity, reconcile staged phone state
   and atomically switch only the reviewed data-path settings. Preserve unrelated
   configuration and original data. Rebind the destination's existing local backup
   setup to new source paths without replacing it with the archive's password;
   if setup was absent, report setup required. Preserve catalog history and mark
   a fresh post-restore complete backup due under Part 3's contract.
5. **Phones after restore:** preserve archived records/history but retire restored
   active enrollments and cancel unused pairing codes/outstanding grants under
   the existing complete-restore policy. Bind staged state to the destination's
   validated identity through the recorded recovery mechanism, never by importing
   or activating keys from the data archive. Old credentials must not silently
   resume against rolled-back state. Fresh enrollment follows the unchanged
   contract with administrator reconciliation of pending records; never reset,
   clear or uninstall a phone merely to make enrollment succeed. Records already
   cleared from a phone after the archive date cannot be invented by restore.
6. **Readiness and acceptance:** start the service and verify trusted, pinned and
   CA-validated browser/phone HTTPS with no insecure fallback. Users sign in again;
   verify restored accounts/roles, documents, registry, reviews, source loading
   and representative calculation/report results. Loading retains Phase 4's
   supported automatic/manual options. Before accepting recovered operation,
   verify Phase 6's configured reporting year against restored source coverage
   and Phase 5's matching target resources (EDB dropped) under Phase 4's source/year policy.
   Do not assume preserved destination settings fit the restored data, silently
   change the year or reuse another year's targets. Resolve mismatches through
   an explicit authorized configuration/resource decision and reverify resulting
   figures and labels; unavailable resources remain clearly identified and need
   an explicit acceptance disposition. Raw configuration stays excluded from the
   data archive; this check does not authorize automatic configuration import.
   Check old-device refusal, approved fresh
   enrollment/retry behavior and a new complete backup under Parts 2-3 before
   declaring restored operation accepted. A service-running signal or database
   integrity check alone is insufficient.
7. **Failure and interrupted recovery:** define stage-specific rollback to the
   original configuration and local backup state, keeping original data and failed
   staged data separate. Restart/verify the original service only as appropriate
   to its recorded prior state. Preserve a recovery-required state if stopping,
   rollback or readiness cannot finish; do not claim a guaranteed stopped service
   when stopping failed. Provide an explicit administrator Recover operation
   bound to the protected journal/lock and checked rollback evidence. Preserve
   ambiguous external edits, missing journals and interrupted private scratch for
   review rather than guessing settings, blindly continuing or broadly deleting.
8. **Verification:** plan isolated correct/wrong-password, corrupt/incompatible
   archives, missing/admin-less accounts, invalid references, unsafe destinations,
   source/configuration changes after confirmation and low-space cases. Exercise
   stop/switch/setup-rebind/start/readiness failures and interrupted jobs at each
   durable boundary. Verify original stores remain unchanged, rollback restores
   exact prior configuration, and post-restore capture/catalog behavior works.
   Include a destination-year/restored-source mismatch and missing year-specific
   resources, verifying authorized resolution and consistent screen/report labels.
   Record actual Windows admin/service-token/ACL/TLS/reboot evidence and phone
   recovery evidence separately from synthetic fixtures and database-only drills.

**Recovery scopes and evidence:** use the
[restore guide](../Complete_LAN_Restore.md), selected new-system contracts and
02/03/07/08's evidence limits. Distinguish isolated archive reconstruction,
authorized live data restore, protected-key recovery and whole-computer recovery.
The existing guide's native observations have their own artifact identity and
limitations; they do not certify the rebuilt tooling. Recovery jobs can contain
raw configuration/local secret material and remain private, excluded from normal
USB/releases and ordinary off-computer archive copying. No browser restore
button, automatic original-data deletion or automatic installer rerun is added.

**Deliverable and completion condition:** a versioned restore/check/recover
contract, guided maintenance tool and protected journal/rollback mechanism, with
reviewable evidence for staged validation, controlled switching, restored-data
acceptance and failures/interruption. Account for device/pending-state and fresh
post-restore backup checks explicitly; unresolved native/whole-machine/key
recovery evidence remains a release handoff, not an asserted pass. This is a
future implementation gate. Part 5 follows. This update performs
no implementation, credential setup, backup, restore, service action or testing.

### Complete backup Part 5 - Integrated completion conditions and handoffs

**Purpose:** accept contents/protection, verified capture, scheduling/status/
retention and staged restore as one complete-dashboard capability after
implementation. This gate joins Parts 1-4; it does not add automatic cloud upload,
browser restore or an implicit whole-computer recovery feature.

Phase 9 is functionally complete when:

- **Scope and protection are explicit:** Part 1's reviewed source/group/exclusion
  manifest resolves selected-pair versus configured-folder coverage. Required and
  legitimately absent stores are distinguished. The actual login/account path,
  file/metadata groups and Outreach state are accounted for, with protected setup,
  encryption/authentication and separate recovery-secret custody verified.
- **Consistent capture is demonstrated:** Part 2's real cross-store barriers
  drain all affected writers, coordinate with Outreach-only snapshots and prevent
  late uploads/queued writes crossing the selected capture boundary. Selected
  sources remain read-only/stable; SQLite snapshots account for WAL. Authenticated
  reconstruction matches the recorded contents before safe publication, with
  no false success, prior-archive overwrite or unsafe cleanup on failure.
- **Jobs and retention operate honestly:** Part 3's daily/catch-up/manual actions,
  retry/overlap rules, durable catalog and responsive status controls consume
  genuinely verified archives. Check setup-required, running, failed, verified
  and retention-warning states; asynchronous acceptance is not completion.
  Verify retention buckets and exact catalog-owned deletion boundaries without
  deleting unrelated data or applying complete-backup policy to Outreach-only
  bundles/live records.
- **The full recovery loop works:** create a verified archive, check/decrypt it,
  stage a separate destination, perform the authorized controlled switch and
  verify restored accounts/data/documents/registry/reviews/Outreach. Verify the
  configured reporting year, restored sources and matching target resources (EDB dropped)
  together under Phases 4-6; resolve mismatches explicitly without silent year
  changes or cross-year resource substitution. Exercise
  unchanged-source preservation, rollback/interrupted recovery and a fresh
  post-restore complete backup with correct catalog/setup behavior. Do not accept
  service-running status, integrity checks or isolated extraction as equivalent
  to accepted restored operation.
- **Phone and security state are reconciled:** complete restore follows Part 4's
  retirement/cancellation and fresh-enrollment rules, protecting pending records
  and refusing old credentials against rolled-back state. Destination trust,
  certificates and authority are validated independently of the data archive.
  Keep scoped Outreach recovery, complete data restore and protected-key/whole-PC
  recovery distinct; record remaining evidence/operational requirements explicitly.
- **Access and earlier workflows remain sound:** verify browser status/manual
  actions, administrator maintenance boundaries and safe phone busy responses.
  Check expiry/denial and selected multiple-role behavior at endpoints, not only
  controls. Reverify affected earlier-module write/read/source-loading workflows
  after barrier/restore integration without revising accepted KPI meaning.
- **Evidence supports the claimed boundary:** record source/build identities,
  archive versions, inputs, hashes, expected/actual contents and failure outcomes.
  Separate fixtures from actual Windows service/ACL/DPAPI/TLS/reboot and real-phone
  evidence. Carry 08's BEH-09/12 and other bounded observations as references,
  not a substitute for successful rebuilt capture/recovery. Unknown or deferred
  results remain labelled, never reported as passes.

**Completion decision:** accept Phase 9 only when Parts 1-4 and the integrated
conditions are met or have explicit approved dispositions. Resolve source-scope,
format/compatibility, protection and failure policies before affected
implementation. A completed roadmap is not implementation acceptance, and a
disposition for missing native evidence does not establish an observed native pass.

### Phase 9 - Operational and deployment handoffs

Phases 10-12 own the following duties before real-data release/replacement:

- Native installation and guided first-backup verification on the intended
  Windows service identity, including private storage/keys, trusted listeners,
  offline prerequisites and initial setup without scheduler races.
- Replacement-PC rehearsal that combines compatible software, restored data,
  configuration/network/certificate recovery and applicable protected-key
  procedures; a data archive alone does not establish that full recovery.
- Operator instructions, off-computer encrypted-copy verification, separate
  recovery-password/key custody, training and retention/capacity responsibilities.
  No transfer or cloud automation is performed by recording these handoffs.
- Exact release/package identity, reproducible builds, integrated performance/
  failure/security checks, office compatibility and explicit release acceptance.
  Future updates to the new system retain data/schema/version compatibility;
  replacing the synthetic demo does not authorize later data loss.
- Reviewed fresh-install/demo-replacement and recovery procedures after owner
  acceptance, followed by the agreed pilot/rollout criteria. Keep original
  source/reference evidence and required recovery material under explicit policy;
  no uninstall, automatic cleanup or rollout is authorized by this roadmap update.

**Roadmap status:** Phase 9's five parts and integrated completion conditions are
defined. No backup, restore or implementation pass is claimed. Phase 10 Parts 1-5
follow; Phases 11-12 define the operational/release handoffs. The superseded
week-based draft is reconciled in the closing note, not a second executable plan. This update performs no code change,
credential setup, scheduling, backup, restore, service action or application test.

## Phase 10 - Build packaging and installation

**Goal:** turn Phase 1's native feasibility proof and Phases 2-9's implemented
capabilities into an identified, offline-installable release with guided setup
and a separate data-preserving update lifecycle. Packaging feasibility is not
equivalent to a complete installer or permission to deploy.

| Part | Planned scope | Current roadmap status |
| --- | --- | --- |
| 1 | Offline package contents, reproducible build and release identification | Defined below |
| 2 | Guided installation: protected paths, prerequisites, service, HTTPS and fresh configuration/accounts | Defined below |
| 3 | First-start acceptance: login, sources, access and first verified complete backup | Defined below |
| 4 | Future data-preserving updates, schema compatibility and recovery | Defined below |
| 5 | Integrated packaging/installation/update completion conditions | Defined below |

Phases 11-12 define integrated release rehearsal, replacement-PC recovery,
operator readiness and pilot/rollout acceptance. Their detailed execution plans
and dates are selected before action; old week-based estimates do not apply.

### Packaging Part 1 - Offline installation package

**Purpose:** define and produce the complete identified package needed to install
the new dashboard offline on a supported Windows PC. The package carries software
and approved resources, not an office's live data or reusable private identity.

**Dependencies:** use Phase 1's tested technology/Access-driver/service packaging
choices, Phase 2's pinned dependencies and runtime-resource/asset manifest, and
Phases 3-9's application/tool contracts. Build useful package slices earlier as
features become available; full candidate acceptance must account for all required
implemented capabilities. This phase does not reopen KPI rules or require old
demo data/archives to be imported.

Plan implementation in this order:

1. **Package contract:** map the selected Python frozen executable or bundled
   runtime, retained React production assets, domain resources, schema initialization/
   migration assets, reviewed maintenance tools and operator instructions to exact
   destinations and owners. Include restore/check/recover and protected-setup
   tooling as selected in Phase 9. Do not assume old Node `server.cjs`/restore
   bundles or current installer commands can run the Python backend unchanged.
   Runtime prerequisites follow the proven target, not the old package's Node
   dependency list by default.
2. **Offline prerequisites:** identify required supported Windows/runtime/driver
   versions and bitness, service wrapper and any native libraries. Bundle verified
   installers where redistribution is permitted; otherwise define a reviewed
   offline provisioning route and fail clearly when a required dependency is
   absent. Resolve Access-driver licensing/compatibility before claiming offline
   installation readiness. Do not require office-PC internet downloads or a
   development toolchain as an undocumented installation step.
3. **Resources and initial state:** package the approved catalog, year-specific
   target resources (EDB dropped), deployment policy and frontend assets under Phase 2's
   manifest. Retain the selected offline-font/appearance approach. Ship only safe
   configuration templates and initialization logic; guided setup creates fresh
   accounts, stores, certificates and secrets through the owning workflows.
   No preloaded real accounts, default office passwords, live databases, reports,
   backup archives, private keys or phone credentials belong in the package.
4. **Build and identity:** build from a reviewed clean source checkpoint with
   tested pinned dependencies and documented build inputs. Record source revision,
   application/package versions, toolchain, prerequisite identities and relevant
   format/schema/wire compatibility. Produce an exact-file manifest with hashes
   and verification instructions. Document reproducibility limits such as build
   timestamps explicitly; rebuilding is not proof of byte identity. Checksums
   establish integrity against a trusted manifest, not publisher authenticity
   when both package and manifest are untrusted.
5. **Verification and handoff:** verify the staged package before copying to USB
   and verify the received candidate against its trusted identity. Check missing/
   extra/changed files, prerequisite mismatches, safe layout and sensitive-data
   exclusions. Use isolated clean Windows checks for launching the selected runtime,
   locating resources/static assets and resolving native/offline dependencies.
   Record target service/ACL/driver evidence separately from build-machine tests.
   Guided installation and first-start verification are completed in Parts 2-3;
   candidate integrity alone is not installer or release acceptance.

**Existing tooling and boundaries:** use the current USB builder's clean-checkpoint,
exact-file, dependency and manifest protections as reference requirements. Design
the new build adapter for the selected runtime rather than weakening those checks
or relabelling an old release as the new one. Keep staging, release candidates
and office data separate; package preparation must not clear source folders,
overwrite an installed demo or collect secrets from developer configuration.
Compatibility with future new-system updates and archives is specified with
Part 4/Phase 9; no old-demo archive conversion requirement is introduced.

**Deliverable and completion condition:** a documented offline contents/prerequisite
contract, repeatable build process, exact identified candidate/manifest and
reviewable isolated/native evidence for package integrity, required resources,
dependency resolution and exclusions. This is a future implementation gate, not
a built package or deployment pass. Parts 2-5 follow. This update
performs no implementation, build, download, USB copy, installation or testing.

### Packaging Part 2 - Guided installation

**Purpose:** provide a guided fresh-installation workflow that prepares the
identified package, protected stores, service and configuration without extra
repair commands in its normal supported flow. Safe cancellation/continuation is
included; arbitrary pre-existing or damaged state is not automatically repaired.
Installation preparation is distinct from Part 3's first-start acceptance.

**Dependencies:** use Part 1's verified offline candidate/prerequisites and
Phase 1's native runtime/service proof. Reuse Phase 2 validated settings/paths,
Phase 3 first-admin/identity workflows, Phase 4 source loading/configuration,
Phase 6 reporting-year setup, Phase 8 listener/security contracts and Phase 9
protected backup setup. These domain services remain authoritative; do not
reimplement their rules inside the installer or reuse Node-specific stages
without adapting and proving them for the selected new runtime.

Plan implementation in this order:

1. **Preflight and review:** verify package/manifest identity, required Windows
   administrator privilege, supported OS/bitness, offline dependencies, capacity,
   candidate destinations and existing service/process/port state before mutation.
   Present the intended installation locations/actions. Existing installations,
   unknown files, partial state or conflicting listeners must follow a reviewed
   continuation/replacement path rather than be silently deleted, overwritten or
   killed. Fresh installation is not the data-preserving updater in Part 4.
2. **Folders and configuration:** guide selection of MIS and LMIS source folders
   and a dedicated backup destination, plus the reviewed application/runtime-store
   locations. Preserve validated local-path, overlap/link and protected-store
   rules; revalidate identities/permissions before writes. Keep source contents
   intact and grant only the intended service read access. Separate writable
   accounts/documents/reviews/registry/Outreach and backup secret/work/output paths
   from application code. Pass settings as validated data, not executable command
   text; preserve special-character/space round trips. Select reporting year via
   the owning setup mechanism, with matching source/resource checks.
3. **Prerequisites and service:** provision only approved offline prerequisites
   through identified installers with recorded outcomes/reboot handling. Copy the
   exact verified application/resources and register the service using the wrapper
   proven in Phase 1, with WinSW as the baseline; an alternative requires the
   recorded finding that WinSW cannot meet requirements and a reviewed native
   proof. Establish the intended service identity before assigning its required
   permissions. Retain dedicated service
   SID/ACL protections rather than granting broad LocalService access. Verify
   configuration/native dependency access under the actual service identity;
   administrator-run success alone does not establish service readiness.
4. **Network and security:** guide the reviewed LAN address/browser HTTPS settings,
   certificate/trust and firewall setup through infrastructure-owned workflows.
   Preserve separate phone port-3443 TLS/device credentials and explicit Outreach
   enablement. Provision or validate protected renewal-authority/key readiness as
   required for the selected state; phone enrollment remains the authorized
   Phase 8 workflow, not an automatic installer action. Do not bypass certificate
   checks, import keys from the data package or claim an intentionally disabled
   phone listener has passed enabled-phone acceptance.
5. **Fresh accounts and backup setup:** initialize fresh application stores using
   their owning schema/version contracts and guide first-administrator creation
   through Phase 3's protected bootstrap flow. Retain one-time backup-password
   choice/confirmation and service-protected storage from Phase 9, without raw
   passwords in configuration, journals or arguments. Cancellation/mismatch must
   not publish completed setup or replace existing credentials. Old demo identities,
   records and phone enrollments need not be imported; no existing source/backup/
   key/pending-data deletion is authorized by that clean-install decision.
6. **Checkpoints and continuation:** record bounded, protected, installation-bound
   stage results only after their outcomes are verified. Preserve cancellation and
   process-interruption evidence; allow continuation only after checking package,
   configuration, paths, service/security assets and checkpoint integrity. Unknown
   edits, torn publication or ambiguous outcomes require review, not guessed
   checkpoints, password reset or broad cleanup. Define supported continuation
   cases before implementation and make their operator messages actionable.
7. **Verification and Part 3 handoff:** plan isolated fresh setup, folder cancellation,
   missing prerequisites, special-character paths, unsafe destinations, existing
   service/port conflicts and interrupted stages. Verify exact files/settings,
   fresh stores, certificate/key boundaries, dedicated-service access and supported
   continuation under native Windows separately from mocks. Hand stage/configuration
   identities to first-start acceptance; do not print final installation success
   merely because files copied, service registration or secret setup succeeded.

**Source availability and completion:** source folders may legitimately be empty
or unavailable during preparation; keep Phase 4's application/login/manual-recovery
behavior separate from installer success criteria. Part 3 must reconcile required
loading/first-backup inputs with Phase 9's selected group policy. Missing required
inputs leave acceptance pending with a diagnostic, not fabricated data or a false
first-backup pass. Routine scheduling must not race installer-owned verification.

**References and boundaries:** use the existing folder-selection, installer-
continuation, service/HTTPS and protected-setup contracts as evidence-qualified
references. Older statements predating Issue 16 do not remove approved automatic
pair loading. Guided fresh setup does not authorize overwriting the current demo;
its replacement still requires the later reviewed owner-approved procedure.
Native installation evidence from another source/runtime does not certify this
new installer, and this document performs no installation or service operation.

**Deliverable and completion condition:** a reviewed stage/continuation contract,
guided fresh-install workflow and protected setup records, with isolated/native
evidence that permitted preparation completes safely or leaves honest recoverable
state. Final installation completion remains conditional on Part 3; that is a
forward acceptance handoff, not a requirement to build every first-start check
before developing preparation. Parts 3-5 follow. This update performs
no code change, download, credential/key setup, firewall change, installation,
service action, backup or application testing.

### Packaging Part 3 - First-start verification and installation completion

**Purpose:** verify the prepared installation through its real installed service
before reporting completion. File copying, a running process, first-admin creation
or backup-secret setup alone does not establish a working protected installation.
This is a bounded installation gate, not repetition of every module's full tests.

**Dependencies:** use Parts 1-2's identified installed package and protected
checkpoints, Phase 3 identity/access, Phase 4 source loading, Phase 6 year/resource
setup, Phase 8's selected enablement state and Phase 9's verified archive/catalog
contracts. Reuse those implementations rather than adding installer-only login,
calculation or backup paths that bypass the installed service.

Plan implementation in this order:

1. **Identity and service readiness:** bind checks to the exact candidate,
   installed runtime/resources, reviewed configuration, service executable/arguments,
   account/SID and protected paths. Start through the intended service, not a
   developer console process. Verify trusted HTTPS for the configured browser
   address and required listener state; record actual TLS/ACL/dependency failures
   and timeouts. A listening port or ignored certificate error is not readiness.
2. **First account and access:** verify guided first-administrator completion,
   valid/invalid login, guarded setup after initialization and representative
   backend allowed/denied requests. Confirm session/logout/restart behavior under
   Phase 3 and retained screen navigation. Do not add a second bootstrap identity,
   publish credentials or bypass authorization for first-start automation.
3. **Sources, year and representative output:** verify configured automatic MIS/
   LMIS pair loading where valid, plus retained manual pair/individual loading
   and failure diagnostics. Check source/period/site labels and warnings, selected
   year and required matching target resources (EDB dropped) under Phases 4-6. Exercise one
   representative read-only calculation/report journey against recorded inputs;
   this demonstrates installed integration, not a claim of every KPI's correctness.
   Missing source settings still leave login/manual recovery available, but any
   required installation-acceptance inputs remain pending until supplied.
4. **First verified complete backup:** initiate Phase 9's producer through the
   installed service with its protected setup, real writer coordination and chosen
   source-group policy. Verify the actual encrypted artifact, authenticated content
   checks, successful catalog registration and secret-free status. Bind the result
   to this installation/configuration/source identity, not an unrelated old archive
   or an Outreach-only snapshot. Keep routine scheduling from racing the installer-
   owned attempt; a pending/asynchronous response or protected-secret ready marker
   is not a verified backup. Required missing groups, write permission failures or
   any failed safety check prevent final completion without deleting accepted data.
5. **Outreach and lifecycle:** verify the selected enabled/disabled Outreach state
   and its honest status. If enabled for the installation profile, check the actual
   separate listener, protected identity/trust readiness and relevant access controls
   using Phase 8's contracts. Intentionally disabled phone operation is not a passed
   live-phone workflow or authority to enable real-data use. Verify service restart/
   reboot readiness, session invalidation and persistent settings/stores with
   identified synthetic inputs; full field-phone and release rehearsals retain
   their own evidence/acceptance requirements.
6. **Completion record and continuation:** publish installation-complete state
   only after all required checks succeed and their package/configuration/security/
   source/backup identities are verified. Protect the acceptance record and ensure
   operator output reflects completed, pending or failed state accurately. Define
   cancellation, retry and interrupted verification behavior without replaying
   completed setup or replacing passwords/stores. A legitimate later Phase 9
   restore/source rebind or Part 4 update must validate its own controlled transition;
   historical installer evidence must not permanently block supported maintenance
   or silently authorize arbitrary changed configuration.
7. **Verification:** plan clean target-PC checks with no developer services,
   missing native dependencies, incorrect service permissions/TLS, failed account/
   source setup, missing year resources and first-backup/catalog failure. Include
   schedule overlap, cancelled/terminated verification, altered inputs between
   checks and supported retry/continuation, preserving source/secret evidence.
   Record actual service-backed and reboot results separately from fixtures and
   prior Node installer trials. Failure must leave useful diagnostics and honest
   incomplete state, not a falsely successful installer or automatic cleanup.

**Scope and handoffs:** a complete first-start gate proves the selected installed
profile's required workflows on the recorded candidate. It does not establish
whole-computer recovery, office-wide schema compatibility, all phone workflows,
future update safety or release authorization. Those remain explicit Part 4/5
and later operational/release duties. No existing demo uninstall, phone reset,
source-data change or deployment is performed by this roadmap definition.

**Deliverable and completion condition:** a documented service-backed first-start
acceptance contract, protected completion/continuation mechanism and reviewable
native evidence for identity, access, source/year integration, required listener
state and the first verified complete backup. Final success requires the recorded
checks; unavailable required evidence remains pending or explicitly dispositioned
without a fabricated pass. This is a future implementation gate. Part 4 follows;
Part 5 follows. This update performs no implementation, installation, account/key
setup, backup, reboot, service action or application testing.

### Packaging Part 4 - Future data-preserving updates

**Purpose:** update an installed release of the new system without uninstalling
or discarding its operational data. Distinguish code/resource-only updates from
releases that change application-owned schemas, dependencies or configuration.
This is not migration of the old synthetic Node demo into the clean rebuild.

**Dependencies:** use Part 1's identified packages, Parts 2-3's installation/
maintenance records and service-backed readiness, Phase 9's verified protection/
recovery, and each domain's schema/resource/contract ownership. Phase 8's server
SQLite version, phone-local storage and wire schema remain independent. Preserve
MIS/LMIS as read-only sources; an updater cannot migrate their Access schemas.

Plan implementation in this order:

1. **Update package contract:** record exact source/target release identities,
   supported upgrade paths, touched files/resources, required native dependencies,
   configuration transitions and before/after application-store schema versions.
   Declare no-schema-change explicitly when appropriate. Verify the trusted
   manifest/hashes and compatibility before mutation; refuse unknown baselines,
   unsupported jumps, damaged packages and unreviewed dependency operations.
   Do not overwrite protected configuration, runtime stores or keys from package
   templates, or treat an installed fresh-setup package as an updater.
2. **Preflight and protection:** inspect the actual service/runtime, paths,
   identities, permissions, free space and current database/schema/resource state.
   Plan the maintenance window and operator-visible effects. Coordinate writers
   and create/verify the required pre-update protection through Phase 9, with
   recovery material sufficient for the selected code/schema transition. Bind
   the recovery point to the quiesced update boundary so intervening acknowledged
   writes cannot be lost by rollback. Failed required backup/preflight blocks
   mutation without resetting stores, credentials or first-admin setup.
3. **Code-only path:** stage the exact candidate and preserve touched-file/runtime
   recovery copies before controlled service replacement. Keep account assignments,
   documents/metadata, registry, reviews, Outreach operation/device/trust state,
   source paths, reporting-year settings, backup setup/catalog and protected keys
   intact. Confirm unrelated dependencies/files remain unchanged. Do not rerun
   clean-install initialization or weaken TLS/access just to start the candidate.
4. **Schema/dependency/configuration path:** define versioned, ordered migrations
   only for the new system's owned writable stores, with transaction boundaries,
   supported retry/restart states, data transformation checks and failure outcomes.
   Multiple SQLite/filesystem stores and native installers are not one atomic
   transaction: coordinate their stages and durable journal/recovery explicitly.
   Select rollback or controlled forward recovery for each irreversible operation;
   replacing an old executable alone is not safe against an incompatible migrated
   schema. Preserve domain values and identifiers, and review any changed phone
   wire/credential/resource contract separately rather than inferring it from
   a local migration number. Year/resource updates do not authorize KPI-rule changes.
5. **Verification and admission:** start the candidate through the intended service
   and verify exact runtime/schema identity, trusted HTTPS, login/access, stores,
   source/year/resource matching and affected workflows/outputs. Verify enabled
   phone admission/retry compatibility and backup setup/catalog usability under
   their owning contracts. Keep ordinary mutations/sync paused until the selected
   acceptance boundary is met; health checks alone are insufficient. Only then
   resume normal admission and record update completion. Failures must not leave
   a success-labelled installation or expose a partially migrated system as ready.
6. **Rollback and interrupted recovery:** provide a guided, journal-bound recovery
   path that identifies the last durable stage and compatible code/data/configuration
   combination. Preserve prior accepted stores and failed candidate evidence.
   Specify how verified pre-update data is restored if migration rollback requires
   it; never silently roll back across newer accepted writes after normal admission
   has resumed. Stop for explicit recovery review where safe automatic rollback
   cannot be proved. Full archive restoration follows Phase 9's phone-retirement
   policy; do not blindly use that procedure as a credential-preserving updater
   rollback. Define/test any narrower maintenance recovery with its own device/
   trust/pending-state guarantees. No automatic uninstall/reinstall or broad cleanup
   is an acceptable substitute.
7. **Verification plan:** test code-only success, invalid package/baseline refusal,
   failed start/readiness and unchanged-store preservation. Separately test schema
   migrations with populated synthetic accounts/roles, documents, reviews, registry
   and Outreach state: supported version steps, partial stages, repeated recovery,
   incompatible dependencies, configuration changes and real pre-update backup
   failure. Compare data/permissions/identifiers and affected outputs before/after,
   plus rollback/forward-recovery results. Record native service, dependency and
   phone boundaries separately from mocks; do not claim schema-update acceptance
   from a code-only rehearsal.

**Historical evidence boundary:** the Issue 13/16 updater trials establish their
recorded code-update/rollback scope for the old artifacts. They neither implement
this new-runtime updater nor prove schema migration/dependency handling. Retain
their useful safety lessons and explicit limitations without turning them into
mandatory demo-import requirements or claimed passes for future releases.

**Deliverable and completion condition:** a versioned update/compatibility contract,
guided staged updater and recovery mechanism, with reviewable evidence for both
code-only and selected schema-changing transitions on isolated populated stores.
Preserve accepted data/security identity under the documented maintenance policy;
explicitly report unsupported paths and recovery-required states. This is a
future implementation gate, not an executed update or migration pass. Part 5
follows. This update performs no code change, package operation,
schema migration, installation, service action, backup, restore or testing.

### Packaging Part 5 - Integrated completion conditions

**Purpose:** accept offline packaging, guided fresh installation, first-start
verification and future data-preserving updates as one deployment capability
after implementation. This gate does not authorize pilot replacement or rollout.

Phase 10 is functionally complete when:

- **All four parts meet their conditions:** the package, prerequisites, staged
  installer, first-start verification and separate updater/recovery workflows
  have explicit supported contracts and reviewable results. Retain Phase 1's
  proven technology choices unless a new reviewed proof justifies changing them.
- **The exact candidate installs offline:** verify source/build/package identities,
  trusted manifest, native dependencies and runtime resources on a supported
  clean Windows target without undocumented developer tools or office internet
  downloads. Exclude live data, passwords, keys, backups and device credentials;
  a verified package is not a portable copy of an existing office identity.
- **Guided preparation preserves boundaries:** native preflight, protected folder/
  settings selection, dedicated service access, HTTPS/trust and fresh account/
  backup setup follow their owning phases. Cancellation and supported continuation
  leave honest state; unknown existing installations, files or interrupted native
  changes are not silently adopted, erased or repaired through fresh setup.
- **First-start success is earned:** verify the installed service and exact
  configuration, required trusted listener state, login/access, automatic/manual
  source loading, year/resource consistency and the first verified complete
  backup with catalog registration. A copied file, running service, ready secret
  or accepted asynchronous job is not final installation completion. Verify
  restart/reboot and record intentionally disabled features without claiming
  their enabled workflows passed.
- **Future updates preserve operational data:** demonstrate code-only updates and
  selected versioned schema/dependency/configuration changes with verified
  pre-update protection, maintenance admission control and affected-workflow
  checks. Preserve identifiers, permissions, files, source/year settings, device/
  trust/pending state and backup setup under the selected policy. Unsupported
  upgrade paths must be refused. Do not infer migration safety from old Issue
  13/16 code-update evidence or use fresh installation as an updater.
- **Failure/recovery paths are coherent:** exercise failed readiness, interrupted
  setup/update, incompatible migration and recovery-required states. Verify safe
  compatible code/data/configuration recovery before reopening normal writes;
  no silent rollback across later accepted changes. Distinguish updater recovery
  from Phase 9 full data restore and its phone-retirement policy. Historical
  installation records must permit verified later maintenance transitions
  without authorizing arbitrary configuration drift.
- **Evidence matches the claim:** record exact packages/prerequisites, supported
  Windows/runtime/profile, source inputs, expected/actual results and limitations.
  Distinguish native service/ACL/DPAPI/TLS/driver/reboot and real-phone evidence
  from fixtures and developer-machine results. Reverify earlier phase contracts
  affected by packaging/update changes. Missing evidence or approved deferrals
  are labelled explicitly, never presented as observed success.

**Completion decision:** accept Phase 10 only after Parts 1-4 and the integrated
conditions are satisfied or have explicit approved dispositions. Required
first-start checks cannot be skipped while still displaying installation-complete
success. Resolve packaging, provisioning, version/compatibility and maintenance
policies before affected implementation; roadmap agreement alone is not a built
or accepted installer/update release.

**Operational handoffs:** Phases 11-12 define the complete candidate's
integrated acceptance rehearsal on the spare PC, replacement-PC recovery including
configuration/keys, operator training and secret/off-computer-copy procedures,
office prerequisites/compatibility, owner release decision and controlled pilot/
rollout. Use Phase 9's operational handoffs and the clean demo-replacement scope;
use the superseded draft only through its closing reconciliation note. No current demo
uninstall or transfer to office machines is authorized by this phase definition.

**Roadmap status:** Phase 10's five parts and integrated gate are defined. No
package build, installation, update, migration or verification pass is claimed.
Phases 11-12 define the remaining operational/release work. This update performs
no code change, build, download, USB copy, installation, credential/key setup,
service action, backup, restore or application testing.

## Phase 11 - Complete-system acceptance and recovery rehearsal

**Goal:** verify that the exact Phase 10 candidate works as an integrated system
on its supported Windows deployment, with recovery evidence sufficient for a
release decision. Reuse module results from Phases 1-10; concentrate on integration,
the delivered artifact and previously unproved boundaries. This phase does not
reopen completed existing-system documentation or implement new features.

| Part | Planned work | Required result |
| --- | --- | --- |
| 1. Acceptance plan | Identify candidate/manifest, Windows/runtime/driver versions, hardware, configuration, isolated stores/certificates, input hashes, roles and feature enablement. Map 02/03/07/08 capabilities and prior results to required journeys, references and pass conditions | A reviewable plan stating what earlier evidence remains valid and what this candidate still needs to demonstrate |
| 2. Integrated journeys | Rehearse guided offline install, first-start/backup, login/access, source/year changes, calculations, outputs, Client Services, Documents and Supervision. Exercise enabled Outreach enrollment, trust, sync, renewal, reporting and scoped backup separately from a deliberately disabled profile | Correct end-to-end behavior and preserved boundaries for the claimed supported profiles, without treating unavailable features or old observations as passes |
| 3. Reliability/security/performance | Verify direct API access, expiry/role changes, concurrent activity, interrupted writes, storage failures, network outage/retry, service restart/reboot and offline operation. Measure cold/warm timings and memory on fixed representative inputs/hardware | Selected failure policies hold; no lost accepted data, false readiness or unmeasured performance claims. Set acceptable operating limits before deciding results |
| 4. Recovery and maintenance rehearsal | Exercise complete backup/restore and a fresh post-restore backup; rehearse compatible code-only and selected schema-changing updates/recovery. On an agreed isolated replacement environment, combine installation, data restore, protected configuration/key recovery, service permissions and phone-state reconciliation | Evidence distinguishes database-only drills from native live restore, updater recovery and whole-computer recovery; unresolved required recovery paths block their release claim |
| 5. Evidence and acceptance decision | Assemble results, source/artifact identities, native versus fixture boundaries, coverage, defects, intentional differences and owner dispositions. Recheck affected workflows after fixes and regenerate/reidentify the candidate when its bytes change | A candidate-specific accepted scope or a clear failed/pending decision, not a general claim that all builds are safe |

**Isolation and execution:** agree the spare-PC/replacement environment and exact
actions before execution. Use synthetic/sanitized protected inputs and independent
writable stores, certificates and listeners; an alternate port does not isolate
data or prove phone compatibility. Do not overwrite the demo's service or run two
phone listeners against the same identity/store. No VM, additional hardware or
real-data transfer is assumed by this plan. Real-data use needs its own approved
scope and safeguards. Do not place records, secrets or recovery jobs in public
repositories or ordinary release packages.

**Evidence rules:** retain current executable KPI meaning and the selected access/
storage dispositions; parity is distinct from independent business correctness.
The 98 catalog identities, helpers and 60 actual cross-checks retain Phase 5's
coverage requirements; this phase does not replace those with one smoke test.
Likewise, archive existence, valid ZIP structure or a running service cannot
substitute for the relevant content/recovery checks. Old Issue 13/16 trials and
08's known failures keep their artifact-specific limits. A changed candidate
requires impact review and repetition of affected acceptance evidence, not an
unrelated complete retest merely because this phase exists.

**Completion gate:** required integrated and native cases for the selected release
profile have results, differences have explicit dispositions and no unresolved
issue prevents safe operation/recovery in the claimed scope. Missing or deferred
evidence stays visibly pending and cannot support that claim. Record the tested
candidate, operating envelope, known limitations and a go/no-go recommendation.
Owner approval for pilot/real-data use belongs to Phase 12. No test, installation,
phone operation, restore or release is executed by defining this gate.

## Phase 12 - Operator readiness, pilot, stabilization and rollout

**Goal:** turn an accepted candidate into controlled office use with clear
responsibilities and recovery options. This is operational adoption of the
clean rebuild, not migration of the synthetic demo's accounts or records.

| Part | Planned work | Required result |
| --- | --- | --- |
| 1. Operator readiness | Prepare version-matched installation, daily operation, year/source loading, account/phone management, backup-copy and incident/recovery guides. Train the designated operator; assign support, secret/key custody and backup/capacity duties | The operator can perform the agreed routine and recovery/escalation steps; no invented second operator or cloud automation is assumed |
| 2. Release and replacement review | Review Phase 11 evidence, prerequisites, office/schema compatibility, remaining risks, protected recovery material and the exact candidate. Reconcile 05/06 with 03/04 before using their deployment/checklist instructions | A recorded owner decision for the specific site, profile and maintenance window; stale preservation/migration commands cannot override the clean-build decision |
| 3. Controlled pilot | Prepare an office-specific checklist and success/stop/recovery criteria before action. After authorization, install the accepted release and verify the actual paths, accounts, source/year/resources, HTTPS, required phone state and first complete backup | One controlled deployment with observed results; retain original sources/recovery evidence and avoid accidental duplicate live phone/identity processing |
| 4. Stabilization | For an agreed observation period, review operating logs, figures, failures, responsiveness, permissions, sync acknowledgements, schedules and backup-copy/restore readiness. Record and prioritize defects; use Phase 10's controlled updater and repeat affected checks | Stable operation under the recorded workload and explicit owner acceptance. A fixed number of days alone does not establish stability or parity |
| 5. Broader rollout and handover | Approve each further site's prerequisites/configuration and deployment window; use the same identified accepted package or review/retest a changed one. Record site-specific results, trained operator, support owner and recovery material | Controlled expansion and maintained ownership without claiming one site's evidence proves every office's data/schema/network compatibility |

**Demo replacement:** uninstalling the synthetic demo is permitted only after
the replacement/recovery prerequisites and owner-approved procedure are ready.
Review exact application/service targets and preserve MIS/LMIS sources, backups,
private recovery material and any new-system data. Freshly initialize application
accounts/stores and enroll phones as selected; no old-demo data/archive conversion
is required. Do not clear a phone with pending data merely to make enrollment
work. Reconcile any real writes accepted during the pilot before invoking a
fallback; reverting an executable or old snapshot cannot silently erase them.
No automatic old-folder deletion or arbitrary two-week cleanup is introduced.

**Operational protection:** agree and verify off-computer protection, destination
access, password/key custody, applicable retention/capacity and incident handling
before real data. Keep Outreach-only and complete-backup artifacts, schedules and
restore scopes explicit; an organizational procedure may coordinate their duties
but cannot silently replace one capability with the other. Do not claim automatic
Google Drive/cloud backup or complete machine recovery without the corresponding
approved procedure and evidence.

**Completion gate:** the pilot's required evidence, stability criteria, operator
handover and recovery responsibilities are accepted; rollout decisions identify
their approved sites/profiles and limitations. Outstanding site work remains
tracked rather than reported as a universal deployment pass. Keep a maintained
release/support record and use the new system's data-preserving update policy
after adoption. This gate authorizes no actual uninstall, pilot or rollout now.

## Decisions and detailed work before implementation

The roadmap sequence is complete. The following are intentionally owned detailed
decisions, not unfinished phases or implied approvals. Resolve each before the
affected implementation/acceptance boundary and record its rationale and contract
impact. Escalate material changes to 03's approved scope instead of silently
changing calculations, access, phone protocols or recovery policy.

| Decision group | Owning phase / point of resolution |
| --- | --- |
| Runtime pins, Access adapter/driver/license, packaging form and service wrapper | Phase 1 proceed decision, then verified release pins in Phase 10 |
| Shared state/resource ownership and fonts/offline appearance | Phase 2, before consuming feature implementation |
| Disabled sessions, multiple-role mapping and permission/legacy-guard policy | Phase 3, before affected endpoint/screen rules |
| Source/year matching, cutoff persistence and concurrent publication | Phase 4; matching resources/calculations in Phase 5 and setup controls in Phase 6 |
| Calculation references, unconfirmed cases and permitted differences | Phase 5 / owning output; KPI-rule revision stays deferred beyond architecture work |
| Client Services wording, matching, export policy and safe registry replacement | Phase 7, before each affected part |
| Document file/metadata consistency and review refresh/version/error policy | Phase 7, before affected mutations |
| Outreach admission, storage/wire mapping, daily-backup boundary and scoped recovery/retention | Phase 8, before affected part and real-data acceptance |
| Complete capture set, required/optional groups, archive format/compatibility and protected recovery | Phase 9, before capture/restore implementation |
| Installer continuation, supported update/migration paths and safe maintenance recovery | Phase 10, before implementation of those paths |
| Candidate profiles, acceptance limits, native/phone evidence and replacement-PC rehearsal | Phase 11 plan, before execution and scope acceptance |
| Operators, office readiness, off-computer protection, pilot/stabilization criteria and rollout windows | Phase 12, before real-data/release actions |

No start date, staffing level, cost or fixed phase duration is promised. Re-estimate
after Phase 1 and as actual feature/integration effort becomes known; AI assistance
is not an assumed substitute for two full-time developers. Implementation records
should track owner, build/input identity, status, results and open decisions under
the owning phase. Preserve the completed 02/07/08 baseline; new reference capture
does not reopen it or require repairing the current application first.

## Clean rebuild scope - Area 1 decision

The existing installation contains synthetic demo data. Build the new dashboard
in a separate project/repository, using the existing source and baseline documents
as references. This is a clean rebuild followed by a fresh installation.

The replacement sequence is:

1. Build separately and retain the existing source/reference material for comparison.
2. Prepare fresh accounts, configuration and application databases. Keep MIS/LMIS
   source databases read-only; replacing the demo does not authorize deleting them.
3. Verify fresh installation, login, source loading and required features, plus
   backup and recovery of the new system, before accepting the replacement.
4. After owner acceptance, uninstall the old demo and install the accepted release
   using reviewed replacement instructions. No uninstall or deletion is performed
   by this roadmap revision.

Importing the demo's accounts, IDs, password hashes, stored records, documents,
reviews, registry entries, backup archives or phone enrollments is not required.
Phones may be enrolled afresh. Preserve the required capabilities and protect
new-system data during normal operation; old demo archive conversion is outside
the initial replacement scope.

Future updates to the new system are a separate lifecycle requirement, including
data-preserving updates and schema migrations when a later release changes its
database schema. Permission to replace this demo does not authorize discarding
data during those future updates.

## Superseded draft reconciliation and document status

The former week-based draft is superseded by the single active 12-phase roadmap
above. Its duplicated task lists and unmeasured staffing/week estimates have
been removed from this working document. The relevant duties are retained here:

| Former topic | Active owner |
| --- | --- |
| Baseline/reference capture | Completed 02/07/08; additional proof references in Phase 1 and owning feature phases |
| Feasibility and foundations | Phases 1-2 |
| Calculations/cross-checks and core UI | Phases 4-6 |
| Accounts and browser supporting features | Phases 3 and 7 |
| Phone and operational data protection | Phases 8-9 |
| Installation, update and recovery tools | Phases 9-10 |
| Native acceptance and replacement-PC rehearsal | Phase 11 |
| Conditional demo replacement, pilot, monitoring and rollout | Phase 12 |
| Progress/evidence and estimates | Owning phase gates and the decision register above; re-estimate from actual proof/work |

Historical Issue 13 Phase 5 code-update results retain their recorded scope in
[the test results](../implementation/ISSUE_13_PHASE_5_TEST_RESULTS.md) and the
[wider release status](../LAN_VERIFICATION_AND_RELEASE_STATUS.md). They do not
mark any rebuild task implemented or verify future schema-changing updates.

**Final roadmap-definition status:** the complete sequence, phase ownership,
acceptance conditions, detailed-decision owners and operational handoffs are
written. Documents 02, 03, 07 and 08 retain their own roles; 05/06 require the
Phase 12 reconciliation before operational use. No current application tests,
implementation, dates/resources, production release or rollout are approved by
this documentation finalization. Start future execution with Phase 1's proof
selection and pass conditions; resolve detailed decisions at their recorded
boundaries rather than treating this roadmap as completed software.
