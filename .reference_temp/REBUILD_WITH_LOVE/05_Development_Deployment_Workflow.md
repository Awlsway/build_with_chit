# Development and deployment workflow

Version: 1.2  
Updated: 25 November 2026  
Status: Current Node update references retained; rebuilt-system fresh installation and future update procedures are planned, not implemented or accepted here.

## 1. Three different operations

| Operation | Current status | Correct procedure |
| --- | --- | --- |
| Issue 16 update of the existing Node dashboard | Spare-PC code-update/recovery checks passed | [Current operator guide](../deployment/UPDATE_SCRIPT_USAGE.md) and [production checklist](../deployment/PRODUCTION_UPDATE_CHECKLIST.md) |
| Fresh installation of the rebuilt dashboard, replacing the synthetic demo | Future work under 03/04 | Guided fresh setup with new accounts/settings/application stores; [06 fresh installation checklist](06_Migration_Checklist_Exact_Steps.md); no demo-data migration tool required |
| Updates to the rebuilt dashboard after it enters use | Future requirement under 04 Phase 10 Part 4 | Separate verified updater preserving operational data, with versioned schema/configuration/dependency handling when required |

Fresh installation is not an existing-installation update. Do not assume a
fresh installer preserves an existing installation's accounts, configuration,
data, certificates or enrollment. The first rebuilt installation deliberately
starts fresh; original MIS/LMIS sources, backups and protected recovery keys
remain safe. Later updates must preserve the rebuilt system's data.

The current Node application still serves the existing dashboard. References
to a Python production server in the imported guide were target-state examples,
not observations.

## 2. Development workflow

1. Work in the rebuild repository on a focused branch.
2. Record the behavior being preserved or the separately approved change.
3. Use disposable/private copies of data and configuration.
4. Run tests relevant to the change and parity comparisons for affected outputs.
5. Review API, permission, data/schema, phone and operational implications.
6. Complete the release candidate's required regression, native and packaging gates.
7. Record exact source and dependency identities before building.

For the existing Node repository, the documented verification commands are
npm run lint, npm run build and npm test. Known failures remain in
[release status](../LAN_VERIFICATION_AND_RELEASE_STATUS.md).
Python commands and CI jobs must be introduced with the implemented project;
the old examples were not working scripts already present in this repository.

Hotfixes still require affected regression and release checks. A single passing
KPI test cannot establish that a production package is safe.

## 3. Build a reviewable release

A release must identify:

- Application version, source commit and immutable package checksum.
- Locked dependencies and native prerequisites.
- Installation layout and, for updates, supported source/target versions.
- Files to add/replace and expected prior identity where applicable.
- Required schema/configuration/dependency operations, including explicit "none."
- Whether the package is for fresh installation or future updating, with explicit source/data/key/pending-phone protection boundaries.
- Validation, restart/readiness, operator acceptance and recovery instructions.

Build from the reviewed source checkpoint, not the entire development folder.
Package the compiled/frozen runtime that the service executes, frontend assets
and required static resources. Exclude secrets, office data, development
databases and intentional-failure fixtures.

A single Python executable remains a packaging candidate, not an existing
deliverable or proof that an Access driver is unnecessary.

## 4. Transfer

USB is the intended practical offline delivery route. A network copy may be used
as a transport if appropriate, with the same manifest/hash validation. Neither
transport replaces the updater, backup or readiness checks.

Copy the reviewed archive to the target computer's local folder and verify its
checksum. Keep a healthy-only operator package separate from spare-PC failure
fixtures. Identify the actual installation and data paths before proceeding.

CI may test/build an artifact in future. It does not grant permission to deploy
to offices and must not upload sensitive datasets, credentials or keys.

## 5. Existing Node code updates

Use the [current operator guide](../deployment/UPDATE_SCRIPT_USAGE.md) for exact
commands. The general updater validates the package and installed service,
obtains an exclusive operation lock, stops the service without cascading to
dependents, backs up touched files, replaces them, starts the service and checks
trusted readiness using installed settings.

Its version-2 selective backup records replaced/new files and hashes. Manual
and automatic recovery use that record; they do not delete the whole application
directory or restore accounts/configuration over later changes.

The current updater refuses packages declaring database migrations, dependency
installation/removal or automatic configuration changes. It is not a complete
migration engine. Issue 16 required none of those operations.

Observed trial paths were C:\KSC_Dashboard and
C:\ProgramData\KSC_Dashboard. They are examples from the trial, not defaults for
every office. Do not substitute C:\KSC-Dashboard or D:\KSC from the old guide.

## 6. Future updates to the rebuilt dashboard

The rebuilt dashboard must support updating an existing installation without
uninstalling the dashboard or discarding operational data after it enters use.
Preserve accounts/password hashes/roles, settings, documents/metadata, reviews,
registry, Outreach history/device/trust/pending state, backup setup/catalog and
protected security material. Keep original MIS/LMIS sources read-only.

Required behavior:

- Read-only preview/preflight before downtime.
- Exact release/payload verification and supported-version checks.
- Safe service stop and consistent backup/recovery state.
- Data-preserving application replacement.
- Explicit versioned schema/configuration/dependency handling when required, limited to owned application stores; no MIS/LMIS schema migration.
- Trusted readiness, application checks and nonzero failure reporting.
- Recovery tested against the actual package and prior installation.

A code-only release and a schema-changing release need different evidence.
Coordinate the verified pre-update recovery point with the maintenance boundary,
pause ordinary mutations/sync until acceptance and never silently roll back over
later accepted writes. Select and rehearse compatible rollback or forward recovery
for each migration; code replacement alone cannot undo incompatible data changes.
Full data restore has its own phone-retirement policy and is not automatically
a credential-preserving updater rollback. See 04 Phase 10 Part 4 and Phase 9.
Do not reuse the Node updater unchanged for a Python executable or merely rename
the package. Validate its runtime/service assumptions first.

The desired nontechnical entry point is a guided "Update Dashboard" launcher
that explains success/failure and retains logs/recovery copies. That launcher
and a normal office Issue 16 bundle have not been established as completed here.

## 7. Fresh installation and synthetic demo replacement

This is the agreed first-install procedure, to be implemented and rehearsed
under 04 Phases 10-12 and [06](06_Migration_Checklist_Exact_Steps.md):

1. Build/identify the offline package using the technology proven in Phase 1;
   use the proven service wrapper with WinSW as the baseline.
2. Rehearse guided fresh setup on an isolated installation, with independent
   writable stores/listeners and protected source copies. Initialize fresh
   accounts, settings and application databases. No import of demo accounts,
   hashes, records, documents, reviews, archives or phone enrollments is required.
3. Configure protected read-only access to the existing MIS/LMIS sources, the
   reporting year/matching resources, service/HTTPS and backup-password setup.
   Verify first-admin login, automatic pair loading, manual pair/individual
   loading, expected figures, permissions and the first verified complete backup.
4. Rehearse backup AND restore on isolated new-system data, including a fresh
   post-restore backup and the applicable phone/recovery rules. Fresh phone
   enrollment/trust/sync is verified where enabled; protect any phone with pending
   records and do not reset it to obtain a passing pairing result.
5. Review the exact release, rehearsal results, limitations, protected backups/
   keys and target-specific replacement/recovery instructions. Obtain explicit
   owner approval before removing the demo or deploying the replacement.
6. Only during the approved window, follow the reviewed demo-removal/fresh-install
   procedure. Protect original MIS/LMIS files, backups, keys and new-system data;
   do not use generic directory-clearing or whole-folder rollback commands.
   Verify the actual installation and monitor the pilot before wider rollout.

The rebuilt application does not inherit the demo's credentials or enrollment
merely by using its old address/ports. Select and validate new configuration and
phone identities through the approved setup/security workflows. A failed pilot
after new writes requires reconciliation/recovery of those writes, not a silent
return to an older empty demo. This workflow authorizes no current removal or
installation and does not require a Node-to-Python demo-data migration tool.

## 8. Verify and recover

Check trusted HTTPS readiness, login, intended data sources and expected
calculations. Verify affected permissions and user/role state; include phone
and backup checks when their implementation changes.

"Service Running" alone is insufficient. A port can listen while the application
is unusable. Do not bypass certificate validation to declare success.

For an update failure, preserve logs and follow the package's verified recovery
procedure. Verify restored runtime identity and application behavior.
A code rollback is safe only with compatible persistent state. Schema rollback
requires a rehearsed plan that preserves accepted operational writes. For a
fresh-install/replacement failure, use its separately reviewed recovery procedure;
do not import demo stores or rerun initialization as an automatic repair.

Retain all recovery copies until operator acceptance and an agreed retention
decision. Cleanup is separate maintenance.

## 9. Configuration and reporting year

Back up configuration before changes, validate the new values, restart where
required and verify the affected behavior.

The current Node code contains 2026-specific logic. The Python plan aims to
centralize the year, but changing CURRENT_YEAR alone is not sufficient until
targets, catalog fields, filters and boundary tests support that year.

## 10. Version and deployment record

Use a consistent version scheme and record the deployed application/package
identity, source, dependency lock, source/target schema versions, target computer,
time, operator, checks, retained backups and outcome.

Review one pilot office before wider rollout. Scheduling and rollout require an
explicit production decision; a successful spare-PC test is not that decision.

This replaces the imported generic copy/delete/install commands and
unmeasured 5/15/40-minute promises. Actual timing must be observed.
