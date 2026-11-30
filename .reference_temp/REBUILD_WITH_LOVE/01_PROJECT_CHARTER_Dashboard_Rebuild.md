# Dashboard rebuild charter

Version: 1.2  
Updated: 25 November 2026  
Status: Charter aligned with 03/04; implementation, installation, testing and release acceptance remain future work.

## Purpose

Rebuild the KSC Clinical & Logistics Dashboard in a separate repository so its
code is easier to understand, test, maintain and update. Preserve the useful
workflows and capabilities of the existing dashboard. The first rebuilt
installation replaces a synthetic demo with fresh accounts, settings and
application databases; it is not a demo-data import or an in-place Node-to-Python
upgrade. Read the existing MIS/LMIS files as protected read-only sources.

This revision aligns the charter with the owner's decisions in 03 and 04.
It is documentation work, not evidence that a replacement backend, installer or
updater has been built, tested or approved for production.

The original documents carried a creation date of 2025-06-01 despite describing
later 2026 work. That provenance is unverified; this revision records the actual
reconciliation date and replaces unsupported "LOCKED/100% verified" claims.

## Authority and reading order

| Document | Responsibility |
| --- | --- |
| [02 — Existing heart](02_Existing_Heart.md) | Current source inventory, preservation boundaries and gaps |
| [03 — Target architecture](03_Target_Architecture.md) | Proposed structure and technical proof required |
| [04 — Roadmap](04_Migration_Roadmap.md) | Sequence, dependencies and acceptance gates |
| [05 — Development and deployment](05_Development_Deployment_Workflow.md) | Release workflow and current updater limits |
| [06 - Fresh installation and demo replacement checklist](06_Migration_Checklist_Exact_Steps.md) | Future installation, rehearsal and replacement evidence |

[Project source of truth](../PROJECT_SOURCE_OF_TRUTH.md) defines the wider LAN
reading order. Executable code and runtime resources resolve technical conflicts.
[Verification and release status](../LAN_VERIFICATION_AND_RELEASE_STATUS.md)
owns acceptance; proposed designs cannot override it.

The older current-state guide contains pre-RBAC and pre-Issue-16 descriptions.
Document 02 identifies those conflicts. This folder does not claim to have
updated the wider documentation.

## What preservation means

Preserve capabilities during the rebuild and preserve the new system's data
during normal operation and future updates. Importing demo accounts, IDs, hashes,
records, documents, reviews, registry entries, backup archives or phone enrollments
is not required. New accounts/settings/application stores and fresh authorized
phone enrollment are permitted. This does not authorize deleting original
MIS/LMIS files, existing backups or protected recovery keys/material.

| Area | Required outcome |
| --- | --- |
| Clinical and Logistics | Same accepted calculations, breakdowns, filters, warnings, targets, cross-checks, stock and print results |
| Interface | Same screens, styling, navigation, mobile behavior, exports and user journeys |
| Persistent stores | Retain account/role/permission/audit, review, document, registry and Outreach capabilities; initialize fresh application stores and protect their data after creation |
| Access databases | Preserve MIS/LMIS schemas and files; read-only access |
| Outreach | Preserve separate SQLite, phone contracts, enrollment/trust/renewal and retry capabilities; fresh enrollment for the rebuild, protected credentials/records/pending operations during subsequent use |
| Operations | Preserve HTTPS, protected storage, backup/restore and Windows service behavior |
| Startup loading | Preserve Issue 16 automatic MIS/LMIS pair loading and UI manual pair/individual loading |

Keep original MIS/LMIS files, backups and protected recovery keys safe throughout
development and demo replacement. Do not reset, clear or uninstall a phone with
pending records to make enrollment work; reconcile those records before the
approved replacement/enrollment procedure. Once the rebuilt dashboard enters
real use, updates must preserve its accounts, settings, records, files, security
state and recovery capability, with versioned migrations when required. A fresh
installer is not a data-preserving updater.

No silent changes to formulas, role boundaries, source schemas or phone protocols.
Record existing defects separately. Correcting a defect is a reviewed behavior
change, not a hidden part of translation.

"Same UI" means equivalent visible behavior, not a promise that every component
can be copied without integration work.

## Intended changes and separate proposals

The technical direction in the original plan is Python/FastAPI with the React
frontend retained. Smaller modules separate requests, business rules and storage.
This direction is subject to the feasibility gate in 03.

Centralized reporting-year configuration is a target requirement. Preserve 2026
behavior first; prove other years against their own targets and rules before
claiming year-independent operation.

The following are separate proposals, not automatically included in parity:

- Stronger password policy or forced password resets.
- Expanded audit events, retention and tamper-evidence mechanisms.
- JWT authentication, persistent sessions or changed expiry behavior.
- Replacing WinSW with NSSM.
- Arbitrary domain-schema changes or a different database engine during the rebuild; versioned owned-store migrations required by future updates remain part of the update lifecycle.
- New maps, reports or redesigned permission semantics.

Existing role/permission management and audit history ARE part of parity.

### Owner preservation decision — 23 November 2026

The owner explicitly decided to preserve the current executable KPI behavior
during the architecture rebuild, including the identified differences from the
calculation-logic catalog. Revisions to KPI rules are deferred until the new
architecture is finished. This applies to the rebuild baseline; it does not
declare every current formula independently checked or correct.

The owner also accepts the existing limitation that role changes may not update
all access in an already-open login session. Preserve and document that behavior
for now. This is not blanket acceptance of unrelated account-disablement or
permission-enforcement defects. Track those observations separately.

Outreach-to-MIS linkage or writes are excluded by the existing contract. The
earlier roadmap's proposed synchronization into MIS is withdrawn.

## Work stages

1. Use completed 02/07/08 baseline documentation and capture references needed for the proof.
2. Prove Access reading, fresh account/security behavior, contracts and packaging.
3. Rebuild and compare one functional slice at a time.
4. Validate complete feature, security, backup and phone parity.
5. Rehearse fresh installation and isolated backup/restore/replacement-PC recovery.
6. Review evidence and obtain owner approval before demo removal, pilot deployment and wider rollout.

The detailed sequence and gates are the 12 phases in [04](04_Migration_Roadmap.md).
First installation and future data-preserving updates are separate procedures;
neither is implemented or accepted by this charter.

Mocks do not substitute for native Windows service, permission, certificate or
device evidence. The current application remains usable during development.

## Schedule

The active roadmap does not promise fixed durations or assume two full-time
developers. Re-estimate staffing, effort and calendar after feasibility and as
implementation evidence becomes available. Superseded week/hour estimates are
not a commitment or an AI completion forecast.

## Rules and acceptance

- Record source paths, checkpoints, observations and uncertainties.
- Keep rebuild work in a separate repository.
- Protect original MIS/LMIS files, backups, recovery keys and any pending phone records; demo application data need not be imported.
- Preserve the rebuilt system's accounts, settings and data after real use begins, including during updates and schema changes.
- Keep sensitive reference data private; exclude secrets from Git and packages.
- Review and verify each task against explicit criteria.
- Historical command examples are not deployment instructions.
- Retain recovery material until an agreed retention decision.

Acceptance requires matching accepted outputs and workflows; verified role
boundaries; fresh installation and safe phone enrollment; native service/HTTPS/
restart and isolated backup/restore checks; a rehearsed future data-preserving
update/recovery procedure; owner UI acceptance; and clear module ownership.
Owner approval precedes any demo removal. All such checks/actions remain future
work; no live replacement is authorized by this documentation update.

Performance and delivery times must be measured. No percentage speed gain,
uptime guarantee or compliance certification is established here.

## Revision record

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | Original date unverified | Imported charter |
| 1.1 | 2026-11-23 | Reconciled scope, authority, schedule and preservation boundaries |
| 1.2 | 2026-11-25 | Aligned with 03/04: clean demo replacement, capability preservation, protected sources/recovery material and future data-preserving updates; removed superseded schedule assumptions |
