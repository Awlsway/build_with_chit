# Phase 2 Execution Plan - Establish Shared Foundations

**Version:** 1.1 - revised draft for owner approval  
**Phase:** 2 of 12  
**Prepared by:** Claude Code (v1.0); revised by Codex after owner-requested review  
**Date:** 26 November 2026  
**Status:** DRAFT - revision authorized; implementation and merge permissions not yet approved

## 1. Objective, authority and entry conditions

Turn the accepted Phase 1 approach into a reusable foundation for later modules.
Follow Phase 2 of Document 04 and the layer/state/contract boundaries in 03.
A working integrated example is the result; document count, directory count and
number of passing tests are not completion criteria.

References verified during this revision:

| Record | Actual location / purpose |
| --- | --- |
| Roadmap | `docs/REBUILD_WITH_LOVE/04_Migration_Roadmap.md`, Phase 2; reference original in `D:/LAN/docs/REBUILD_WITH_LOVE/` |
| Architecture and baseline | `D:/LAN/docs/REBUILD_WITH_LOVE/03_Target_Architecture.md` and `02_Existing_Heart.md` |
| Inventory and behaviors | `D:/LAN/docs/REBUILD_WITH_LOVE/07_Existing_Inventory.md` and `08_Existing_Behavior_Checks.md` (JSON companions available) |
| Shared workflow | `docs/REBUILD_WITH_LOVE/AGENTS.md`; check its approval status and root instructions before execution |
| Accepted entry decision | `docs/phase_1_evidence/PHASE_1_CLOSURE.md` |
| Current management record | `PROGRESS.md`; update only at meaningful implementation/review/UAT checkpoints |

Phase 1 is closed with owner-approved exceptions. Continue the implemented
Python ADO / ACE OLE DB 16.0 reader and React -> FastAPI -> Python services ->
repositories. Clean-install testing is deferred until before deployment approval;
ACE service-support risk is accepted for continued development. Pre-login timing
remains unproved. Do not reopen those decisions, switch readers, repeat service
installation, or claim Microsoft endorsement or production readiness.

Phase 1 code must be reviewed before reuse. Its 64-test result is historical
evidence, not a mandatory future test count. No Phase 2 implementation is authorized
by permission to revise this draft.

**Git prerequisite:** read-only checks on 26 November found that `D:/LAN2` is not
a Git repository. There is no verified HEAD, remote, protected branch or committed
baseline here. PROGRESS/entry-point claims to the contrary must be reconciled
before implementation. Do not invent a base commit, push destination or PR.

## 2. Scope and completion gate

| Required foundation in 04 | Phase 2 outcome | Owning package |
| --- | --- | --- |
| Project and layer boundaries | Reusable paths, module responsibilities and a minimal shell; no directory-only scaffolding for every future feature | A |
| Validated configuration | One source of truth for year, paths and operating settings; safe startup/error classification | A |
| Storage/path conventions | Read-only Access separate from fresh writable stores; account path, initialization and schema-version contracts | A |
| Shared state ownership | Explicit memory/persistent/frontend-preference lifecycles following 03 | A |
| API and errors | Preserve consumed contracts; shared diagnostics and finding dispositions with matching frontend handling | B |
| Browser/device boundaries | Separate credential policies; document setup/login exemptions and future guard attachment points | B |
| Backup coordination interface | Define request/writer guard interface and ownership for Phase 8 Part 5 and Phase 9; no fake operational protection | B |
| Logging/utilities | Useful bounded diagnostics, redaction and minimal reuse of existing security helpers | B |
| Runtime resources and assets | Manifest for catalog, year targets, ~~EDB CSVs~~ (dropped), deployment policy, styling/fonts; record offline appearance | B |
| Build/development checks | Independent dependency resolution, reproducible build/start and isolated portable/native checks | A starts; C completes |
| Integrated example and handoff | Retained Reach slice uses the shared foundations, handles errors and documents the next module pattern | A starts; B extends; C verifies |

Out of scope: full identity administration (3), automatic/manual loading workflows
and publication/concurrency implementation (4), new KPI engines (5), complete UI
(6), domain schemas/workflows (7), live phones/Outreach and its backup (8), complete
backup/restore (9), full installer/updater (10), release acceptance/rollout (11-12).
Do not create future domain tables, introduce an ORM/framework, change KPI rules,
add another calculation, or build a new screen solely to prove a shared utility.

Phase 2 is accepted when the foundations and manifest exist, the retained example
uses them successfully, relevant behavior dispositions and limits are recorded,
repeatable isolated build/check instructions work, independent review is resolved,
and owner UAT plus explicit acceptance are recorded. Phase 1 exceptions carry
forward; they do not automatically excuse missing Phase 2 evidence.

## 3. Assignments, ownership and delivery sequence

Proposed for approval: **Owner = PM/acceptance; Claude Code = implementer and
integration lead; Codex = independent technical reviewer.** Both developers retain
equal standing. Owner is not asked to substitute for technical code review.
These assignments are proposals until approved. Do not claim another agent has
reviewed anything without its actual review of the identified candidate.

Use three coherent packages, developed sequentially. Each must leave a runnable
slice. No simultaneous coding in the shared folder is proposed.

| Package | Complete outcome | Writer / reviewer | Allowed areas and dependencies |
| --- | --- | --- | --- |
| WP-02A | Configured retained slice with shared paths, state ownership and minimal store/version conventions; independent build/test bootstrap starts here | Claude / Codex | `backend/app/core/`, repositories, minimal service/app wiring, affected tests, existing development tooling; document frontend boundary without broad moves. Starts after approved baseline |
| WP-02B | Slice presents preserved responses, actionable errors and safe logs; shell/resource manifest/offline appearance and future guard contracts are defined | Claude / Codex | API/core, minimal services wiring, `frontend/`, reviewed `resources/`, affected tests/build assets and existing docs. Depends on A's settings/path contracts |
| WP-02C | Repeatable integrated candidate, regression evidence, concise owner UAT and Phase 3 handoff | Claude / Codex | Build/test tooling, dependency lockfiles, affected regressions, resource packaging, README and phase records. Depends on A/B; avoid unrelated refactors |

Claude is the sole writer for shared configuration/app wiring, manifests, lockfiles
and PROGRESS during implementation. Codex records review findings in the package
PR or this phase record; Claude fixes implementation findings. A change of writer,
allocation or parallel work requires an explicit updated assignment.

Develop against documented contracts before dependent changes. Batch review of
related changes where practical, but review A's shared contracts before B depends
on them. Begin relevant checks/build setup in A, not after all implementation.
Final independent review/correction and one owner UAT cover the integrated phase.
Repeat affected checks when fixes or candidate changes justify it.

## 4. Foundation behavior and acceptance

### WP-02A - Configuration, paths and state

Proposed routine defaults: use existing Pydantic validation and Python's standard
TOML reader for optional non-secret settings, with documented environment overrides.
Retain compatible proof setting names through one mapping; do not duplicate
settings readers. Precedence: explicit environment > local non-secret configuration
> documented safe defaults. Settings are loaded at startup; dynamic reload is not
added. Never silently default an invalid year or reuse another year's resources.
No YAML/.env loader or new configuration framework is selected.

Keep database passwords/tokens/keys outside TOML examples, lockfiles, logs and Git.
Preserve the existing protected service-secret boundary; use local private test
provisioning for development, not credentials extracted from D:/LAN source code.

Configuration classes:

- Unsafe/invalid core settings (for example a nonnumeric reporting year, invalid
  listener settings or unusable writable store) cause a controlled startup refusal
  with a sanitized diagnostic, rather than running with guessed settings.
- Missing/partial/invalid MIS/LMIS paths and failed source reads leave application,
  login and diagnostics available. Data endpoints report source unavailable;
  no fabricated successful KPI or half-pair is published. Complete recovery UI
  and source publication/concurrency workflows stay in Phase 4.

Establish canonical paths in `backend/app/core/`, repositories and infrastructure
as appropriate to 03. Do not replace the module design with a generic utils layer.
Document one validated account-store path shared by login and future complete
backup. Source roots and writable runtime roots stay distinct; runtime stores and
private keys stay outside application code and distributable assets.

Provide an initialization/version pattern for stores actually used by this slice.
Fresh initialization must not reset existing data. An unsupported newer schema
must not be overwritten or silently downgraded. Define schema upgrade behavior
without implementing all future module migrations or demo-data import.

State ownership must explicitly cover:

| State | Owner and lifecycle |
| --- | --- |
| Parsed pair, indexes/caches and cutoff | Data-source/service boundary; memory rebuilt from configured sources; detailed publication/invalidation and manual-cutoff persistence belong to Phase 4 |
| Sessions and permission cache | Identity boundary; memory, invalidated on restart; full policy belongs to Phase 3 |
| Accounts and later writable stores | Respective repositories; persist across restart; only necessary current schemas initialized |
| Browser source-selection preferences | Frontend preference only, validated against server configuration; never authoritative data or client-record storage |
| Immutable catalogs/targets/~~EDB~~ (dropped)/deployment policy | Versioned resource ownership/manifest; distinct from writable stores and executable KPI rules |

Acceptance: changing year/paths requires no code edit; source failure leaves login
available; invalid core settings fail safely; writable data survives restart while
sessions do not; tests isolate stores and verify sources are not written. The
existing Reach example remains runnable through the required layers.

### WP-02B - Contracts, errors, guards, logs and assets

Preserve existing consumed URLs, camelCase fields, missing values and status/error
semantics, including the selected Phase 1 endpoints. Do not wrap every response
in a new universal `{data}` or `{success,data}` envelope. Define reusable adapters
that preserve each accepted contract; any selected behavior change includes its
frontend handling and required owner disposition before affected implementation.

Keep browser same-origin `/api` cookies separate from `/api/v1` device credentials.
Do not introduce JWTs, persistent browser sessions or a device listener. Preserve
backend-enforced 401/403 checks. Document setup/login exemptions and attachment
points for global, route and future backup guards; Phase 3 owns complete policies.

Record disposition/owner/owning phase for 08 findings. BEH-03/04/05 access,
BEH-09/12 backup failures, BEH-10 file/metadata consistency and BEH-11 review errors
are not automatically accepted as new policy. Phase 2 defines the shared error
boundary; decisions affecting a feature are resolved before that feature is built.
Keep BEH-07's validated login/backup path and BEH-08 fixture isolation explicit.
Do not rebuild unimplemented feature behavior or fix/retest the existing dashboard.

Define the interface by which later backup coordinators identify scope, affected
requests/writers, admission and release. Phase 8 Part 5 implements Outreach-only
snapshot barriers; Phase 9 implements complete coordination. Do not connect an
always-allow stub to routes and call it backup protection. No live coordinator or
backup mutation endpoint is implemented in Phase 2. Test the interface contract
with explicit test doubles, clearly confined to tests.

Reuse hashing/token utilities only as needed; keep expanded identity policy out
of scope. Use structured diagnostic codes and bounded local logging; redact
passwords, cookies, bearer tokens, connection strings with secrets, private keys,
raw clinical records and request bodies. Default to console logging in development;
any persisted diagnostic file must have an explicit private path and bounded
rotation. Do not add a logging service or operational monitoring module.

Create a runtime-resource/asset manifest covering:

- `resources/98formatKPI.csv` as catalog metadata, not executable formulas;
- targets with explicit year identity (current `target.csv` is not automatically
  a later-year target source);
- ~~EDB column/logic/output CSVs~~ (dropped), deployment policy and retained styling/assets;
- required/optional status, version/hash, owning module and resolved runtime path;
- fonts, license/notices, packaging and expected offline behavior.

Copy only reviewed non-sensitive reference assets as needed, without changing
D:/LAN. Reference spreadsheets are not runtime calculation engines. Do not assume
an existing `public/` directory or reuse generated Node server bundles as Python
builds. Missing/unimplemented targets or ~~EDB~~ (dropped) features remain unavailable, not zero.

Proposed font decision: use local copies of the retained Inter, Space Grotesk and
JetBrains Mono families once their assets/notices are verified; eliminate a runtime
Google-font dependency. Any unavailable asset or material appearance difference
must be documented and resolved before visual acceptance, not silently approved
as a permanent substitute. Do not add a new visual design or font family.

Keep the minimum React shell and Reach card. Unbuilt controls are explicitly
unavailable; the app must not call all old endpoints to render the slice. One
source-error state is sufficient; no extra screen for each foundation utility.
Acceptance includes real API/frontend error propagation, credential separation,
resource identity/year handling, an offline appearance observation and safe logs.

### WP-02C - Build, verification and handoff

Retain tested pins unless a justified dependency change is approved. Use the
existing pip/npm tooling, lock direct/transitive dependency resolution and record
the actual environment. A package.json alone is not an npm lockfile. Build from
an isolated checkout/working copy without D:/LAN tooling, global-site-package
borrowing, previous generated bundles or credential extraction from reference code.
The current frontend bootstrap and native test fixture have those dependencies;
remove them from the repeatable Phase 2 build/check path without reopening Phase 1.

Native frozen tooling may need compatibility fixes after refactoring; check the
affected entry points. Do not expand this into service reinstallation, packaging
acceptance or a new offline Windows installer. Missing approved dependency supply
is a reported blocker, not permission to fetch/change frameworks or claim success.

Maintain relevant Phase 1 behavior coverage, not a minimum test count. Inventory
which existing tests are active, native-only, historical Node experiments or
superseded; document any move/replacement so coverage is not silently lost. Add
focused tests for meaningful foundation behavior, not tests mirroring trivial code.

The final slice demonstrates configuration -> repository -> service -> API ->
retained React view using the shared foundations. Reuse the accepted Reach rules;
885/719/166 is valid only for the identified 2026 reference pair. The spare-PC pair
has different accepted figures (1123/719/404). Use independently recorded expected
results for each fixture; never force every input pair to the same numbers.

Deliver build/start/check commands and one simple UAT launcher if needed, plus a
short pattern for adding Phase 3's module. Keep evidence in existing tests/PRs,
this phase record and PROGRESS; use one consolidated phase verification artifact
when necessary. Do not require six management reports or a README for every folder.

## 5. Test strategy and one owner UAT session

| Check group | Purpose and isolation | When / owner |
| --- | --- | --- |
| Portable unit/integration | Synthetic fixtures, temporary stores, injected source boundary; config classification, paths/versions, state lifecycle, errors/auth boundaries, redaction and manifest selection | Developer checks during A/B; no Access driver, real client records or D:/LAN access |
| Selected native Access integration | Existing approved protected copies and actual ADO; record input hashes, year, environment and actual result | Developer-only where available; separate explicit command, not silently counted as portable. Credentials privately provisioned; never read from reference source |
| Build/static/resource checks | Independent dependency install/build, actual frontend and resource output, offline font observation | Bootstrap in A; complete in C |
| Integrated regression | Accepted security/Reach/contracts and meaningful new foundation cases on exact integration candidate | Developer and independent reviewer before UAT |
| Owner UAT | Short guided journeys below; owner observes results rather than reviewing code or configuring developer tooling | One coordinated session after technical readiness |

Reuse valid Phase 1 native results. Run affected native checks when changes touch
the reader, its wiring/configuration or runtime packaging; do not pretend fixture
passes establish native compatibility. A required check that cannot run remains
pending and must be resolved or explicitly dispositioned for its claimed scope.
Do not reopen deferred clean-install/pre-login/phone tests as Phase 2 prerequisites.

Owner UAT uses isolated stores and approved protected sources on a free loopback
port (verify it; do not assume 8454 is free while the old proof runs). No service,
trust, firewall, driver or installed-demo change is part of this UAT.

| Journey | Owner observes | Developer evidence prepared beforehand |
| --- | --- | --- |
| Start and use slice | Start from supplied instructions/launcher, log in, switch the three periods and see expected figures for the selected input pair | Clean development build, pins, startup identity and pair-specific expected values |
| Recoverable source error | Missing/invalid test source gives a useful diagnostic while login/shell stay available | Automated wrong-password/missing/partial-pair checks; no real-source mutation |
| Invalid core configuration | Controlled example of invalid year produces a clear refusal; restore valid configuration and start normally | Validation/log sanitization checks; no unsafe fallback |
| Restart and retained state | Restart the development app; writable proof state persists and prior browser session requires login again | Automated state/path/schema regression; no Windows reboot |
| Shell/offline appearance | Retained card/fonts/errors render without requiring unavailable modules or remote fonts | Manifest/assets verified; no new layout redesign |

Developers prepare and restore the temporary failure scenarios. Owner need not
install dependencies, edit Python/TOML, run the test suite, inspect directory trees
or act as code reviewer. Record actual UAT observations; never precheck acceptance.
After a defect fix, repeat affected journeys only. Repeat wider UAT if candidate
changes affect previously accepted behavior.

## 6. Proposed autonomy and Git/review gates

Upon explicit plan approval and assignment, propose Level B for implementation
within the listed scope/files: routine design, focused refactors, tests/fixes,
coherent commits, approved-remote pushes and PRs. Configuration format defaults,
logging placement and test organization are developer decisions within this plan,
not seven separate owner questions.

Owner approval remains required for architecture/KPI/access/recovery-policy or
scope changes, material new dependencies/environment changes, protected/destructive
operations, production/real-data actions, and final stable-branch merge. A developer
must not self-approve this plan or treat revision permission as execution approval.
Escalate one consolidated issue with evidence/options/recommendation; continue safe
unaffected approved work instead of stopping the whole phase unnecessarily.

Before code changes: confirm the effective shared policy, establish the intended
Git repository/remote and approved baseline without replacing/deleting files,
identify branch protections and permissions, and record base/head/branch/worktree.
If unavailable, report the verified blocker and request a bounded workflow decision;
do not invent history or silently bypass independent review/merge requirements.
No Git initialization, remote creation or push is performed by this plan revision.

Proposed branch sequence (actual names/base verified at execution):

| Branch | Purpose |
| --- | --- |
| verified stable branch, normally `main` | Approved baseline; final merge separately authorized |
| `phase-02/integration` | Combined reviewed phase candidate |
| `phase-02/claude/wp-02a` | A; branch from approved baseline |
| `phase-02/claude/wp-02b` | B; use integrated A contracts |
| `phase-02/claude/wp-02c` | C; use integrated A/B candidate |

Review uses an isolated checkout/worktree; developer sessions need not run
concurrently. Claude prepares PRs; Codex independently reviews actual diffs and
results; Claude fixes findings and reruns affected checks. Verify combined behavior
against integration before merging. No direct push or force-push to stable.

**Optional batch authorization requested with plan approval:** owner may authorize
integration merges for A/B/C once independent review, relevant tests, scope and
combined compatibility checks pass and no unresolved material finding remains.
If that authorization is not explicit, integration merges still need owner approval.
Final stable merge always needs explicit approval after integrated UAT/review; this
option does not waive review or permit self-merging unreviewed work.

## 7. Timeboxes, checkpoints and lean evidence

The v1.0 14-21/24-day forecasts were inconsistent and unsupported; they are removed.
Use a first implementation block of up to three focused developer hours to inspect
reuse, establish the verified baseline/build bootstrap and produce A's initial
runnable configuration/path slice. Report actual work, blockers and the remaining
forecast at that checkpoint. This is a checkpoint timebox, not a three-hour promise
to complete A or a reason to omit requirements.

Continue in focused blocks of up to three developer hours. Update PROGRESS at
package readiness, material blockers, review completion and UAT readiness, not
for each file/test. If one blocker consumes a block without a runnable increment,
consolidate diagnosis and options before investing another block in the same loop.
An unresolved material decision blocks only its dependent work. No daily owner
attendance, arbitrary weekly wait, calendar deadline or continuous agent availability
is assumed. Revise the forecast from measured progress after A; provide one integrated
candidate when ready rather than repeated owner test packages.

Required records: this execution plan (scope/decisions/assignments), PROGRESS
(status/evidence/next action), actual commits/PRs when Git exists, relevant existing
tests and a concise module-extension/build guide. Store sensitive evidence privately;
never include databases, passwords, keys or raw records in Git/PRs/report bundles.

## 8. Approval and completion record

Revision permission covers this document only. Owner approval must identify v1.1,
assignments, autonomy and any conditions before implementation begins. The current
shared workflow file is labelled draft; confirm its effective approval rather than
assuming its filename alone grants authority. Keep CLAUDE/PROGRESS status consistent
when the execution approval is recorded; neither is modified by this revision.

- [ ] Owner approves v1.1 Phase 2 scope and proposed Claude implementer / Codex reviewer assignments.
- [ ] Owner authorizes Level B execution after the verified repository/baseline prerequisite is resolved.
- [ ] Optional: owner explicitly authorizes conditional integration merges described in section 6.
- [ ] Conditions, approval date and verified baseline recorded here/PROGRESS.

Completion checks (all remain unchecked until evidence exists):

- [ ] A/B/C integrated: required project, settings, storage, state, errors, logging and guard-interface foundations work.
- [ ] Resource/asset manifest, offline-font decision and finding dispositions recorded; retained shell works.
- [ ] Independent build and isolated test commands validated; meaningful coverage and native evidence boundaries recorded.
- [ ] Independent technical review resolved against the exact candidate; no unaccepted material findings.
- [ ] Owner integrated UAT observations and acceptance recorded.
- [ ] Final stable merge separately authorized and resulting identity verified (where required by approved workflow).
- [ ] Phase 2 accepted; owner approves the Phase 3 execution plan before Phase 3 implementation.

**Approval/conditions:** Pending.  
**Implementation:** Not started by this revision.  
**Plan revision summary:** closes missing 04 requirements, replaces seven component
handoffs with three integrated packages, restores independent developer review,
separates fixture/native evidence, records actual Git absence and preserves
Phase 1 closure/exceptions without reopening its tests.