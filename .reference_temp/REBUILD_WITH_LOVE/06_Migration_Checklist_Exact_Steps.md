# Fresh Installation and Demo Replacement Checklist

Version: 2.1  
Updated: 25 November 2026  
Status: Future-work checklist aligned with 03/04. No installation, test, restore, demo removal or release item is marked complete.

The filename is retained so existing links continue to work. This checklist
supersedes the former Node-to-Python demo-migration checklist. Follow
[03 - Architecture](03_Target_Architecture.md),
[04 - Roadmap](04_Migration_Roadmap.md) and
[05 - Workflow](05_Development_Deployment_Workflow.md). It contains future
requirements, not executable commands or authorization to change an installation.

## 1. Scope and protected material

The first rebuilt installation replaces a synthetic demo. Create fresh accounts,
settings and application databases; importing demo accounts/IDs/hashes, records,
documents, reviews, registry entries, backup archives or phone enrollments is not
required. Keep the required workflows and outputs, not a mandatory demo-data copy.
Future updates after real use must preserve the rebuilt system's operational data.

- [ ] Record the exact candidate/source/manifest and intended Windows environment.
- [ ] Identify the existing demo's application/service targets separately from protected data locations; trial paths are not universal office defaults.
- [ ] Identify the original MIS and LMIS files/folders and establish read-only access; retain source fingerprints for comparison.
- [ ] Identify existing backups and protected recovery keys/password material; keep them safe without copying secrets into reports or packages.
- [ ] Identify any phone with pending records and agree its safe reconciliation before replacement/enrollment; do not clear, reset or uninstall it to make pairing work.
- [ ] Select reporting year and matching sources/target/EDB resources through the approved configuration/setup policy.
- [ ] Record supported browser/phone addresses, certificates, service identity and enablement; port reuse does not inherit trusted enrollment.

## 2. Isolated package and fresh-install rehearsal

Perform the future rehearsal on an agreed isolated installation before seeking
approval to remove the demo. Use independent writable stores, identities and
listeners; do not install a conflicting service or use an alternate port as the
only data-isolation measure. Phone port 3443 requires an isolated host/environment
when the demo already owns that listener.

- [ ] Verify the healthy-only offline candidate, trusted manifest, exact files and pinned prerequisite identities.
- [ ] Verify the runtime/Access driver, bitness, redistribution/provisioning and service wrapper proven in Phase 1, with WinSW as the baseline.
- [ ] Confirm the package excludes office databases, real accounts, backups, passwords, private keys and phone credentials.
- [ ] Rehearse guided folder/configuration selection, cancellation and supported interruption/continuation cases.
- [ ] Initialize fresh application stores and settings; do not import the demo's accounts or require its stored records.
- [ ] Verify service-scoped permissions, source read-only access, protected secret/work/output paths and trusted browser HTTPS without insecure fallback.
- [ ] Rehearse first-admin creation and successful login; confirm bootstrap is closed after setup and representative denied requests are enforced by the backend.
- [ ] Configure and verify automatic startup loading of the valid MIS/LMIS pair.
- [ ] Verify manual UI loading of the selected MIS/LMIS pair together.
- [ ] Verify manual UI loading of MIS and LMIS individually, including accurate missing-source/status behavior.
- [ ] Verify failed loading retains required accepted state and leaves login/manual recovery available under Phase 4.
- [ ] Verify expected dashboard figures and source/month/year labels against the recorded current-executable references; do not revise KPI rules during the rebuild.
- [ ] Verify required reports, exports, responsive views and supporting-module journeys through the Phase 11 acceptance coverage record.
- [ ] Verify new account/role/permission management under the selected policy; no demo-password-hash compatibility test is an import requirement.
- [ ] Where Outreach is enabled, rehearse fresh authorized QR enrollment, initial trust, sync/retry/acknowledgements, renewal and reporting with safe test devices and independent stores.
- [ ] Where Outreach is disabled, verify accurate disabled status; do not mark enabled-phone checks passed.
- [ ] Verify restart/reboot readiness, session invalidation, persistent fresh stores and read-only source preservation.

Full Phase 5/11 acceptance accounts for the 98 catalog identities, required helper
metrics, 60 actual cross-checks and agreed output families. A few expected figures
in an installer smoke check do not replace that coverage or certify every formula.

## 3. Isolated backup-and-restore rehearsal

Use data created for the rebuilt-system rehearsal, not a requirement to convert
old demo archives. Keep all originals and live office stores untouched. Distinguish
Outreach-only snapshots, complete encrypted archives and separate key recovery.

- [ ] Complete guided backup-password setup with separate recovery-password custody; no plaintext password in settings/logs/arguments.
- [ ] Create the first verified complete backup through the installed service, with the agreed source/group scope and successful catalog registration.
- [ ] Verify coordinated writes, SQLite/WAL consistency, source stability, archive authentication/content and failure handling.
- [ ] Rehearse scheduling/catch-up, manual status, retention and actual backup-path permissions using the identified candidate.
- [ ] Run Check/decryption/staging and an authorized data restore in a separate isolated destination/installation, preserving prior stores and rollback evidence.
- [ ] Verify restored accounts/roles, files/metadata, registry, Supervision and Outreach contents using the rehearsal inputs.
- [ ] Verify restored sources, configured reporting year and matching resources together; resolve mismatches explicitly.
- [ ] Verify trusted service/browser/required-phone readiness and a fresh post-restore complete backup.
- [ ] Verify complete restore's old-device retirement/cancellation and safe fresh-enrollment/pending-record handling; do not confuse it with ordinary updater rollback.
- [ ] Rehearse failed/interrupted recovery and preservation of original stores; record native versus fixture evidence and unresolved limitations.
- [ ] Account separately for replacement-PC configuration/certificate/private-key recovery under Phase 11; a data-only restore does not prove whole-computer recovery.

## 4. Owner approval before demo removal

- [ ] Review candidate-specific results, required coverage and limitations; no unresolved issue prevents the claimed safe use/recovery scope.
- [ ] Record the exact target, release/profile, office prerequisites and maintenance window.
- [ ] Prepare reviewed target-specific demo-removal, fresh-install and recovery instructions; no generic service/directory deletion commands.
- [ ] Confirm original MIS/LMIS files, existing backups, protected recovery keys and any new-system data are outside removal targets.
- [ ] Confirm every phone's pending-record plan and prevent accidental duplicate live enrollment/writes.
- [ ] Agree pilot success/stop criteria, operator duties, protected off-computer copy/recovery-secret procedures and later rollout decision.
- [ ] Review the Phase 11 results for this candidate. Confirm that the team rehearsed both a code-only update and a selected update that changes the rebuilt dashboard's database schema on an isolated installation. Verify that recovery after failure preserved the test data in both cases.
- [ ] Obtain explicit owner approval for this specific demo removal and replacement before executing either action.

Checklist preparation, historic Node tests and approval of the roadmap are not
that execution approval. Retaining the demo's synthetic stores or importing its
accounts/archives is not a release requirement; protecting the original source
files, backups, keys and pending phone records remains required.

## 5. Approved replacement and actual-install checks

Only after section 4 approval, use the rehearsed target-specific procedure.
All items below remain future work; this document removes nothing.

- [ ] Confirm the approved target/package/window and protected recovery material again before changes.
- [ ] If removal is needed, stop/remove only the reviewed demo components without cascading to unrelated services or deleting protected sources/stores/keys/backups.
- [ ] Install the rebuilt candidate using guided fresh setup and new accounts/settings/application databases.
- [ ] Verify the actual first-admin login, permissions, service-scoped paths and trusted HTTPS.
- [ ] Verify automatic MIS/LMIS loading, manual pair loading and individual MIS/LMIS UI loading on the actual installation.
- [ ] Verify selected year/resources, expected figures and required report/module journeys against accepted references.
- [ ] Perform safe fresh phone enrollment/trust/sync where enabled; protect/reconcile pending records before any reset or re-enrollment action.
- [ ] Verify the actual first complete backup, catalog/status and required first-start/reboot checks before reporting installation complete.
- [ ] Record observed results, exact identities and limitations; invoke the reviewed recovery path if acceptance fails.

Address/port retention is subject to actual configuration and trusted certificate
checks. Do not re-create the old service with copied commands or treat fresh
installation as a data-preserving update. If the new system has accepted writes,
a fallback must reconcile/preserve them; reverting to the old demo cannot undo
or recover those writes safely by itself.

## 6. Stabilization, handover and future updates

- [ ] Monitor real use, permissions, figures, sync, scheduled backups and recovery readiness for the agreed observation period.
- [ ] Train the designated operator; record support, secret/key custody, capacity and incident responsibilities.
- [ ] Keep source/reference evidence and protected recovery copies until an explicit retention decision; no automatic two-week deletion.
- [ ] Obtain the separate acceptance decision before broader office rollout.
- [ ] Record future-update requirements under 04 Phase 10 Part 4 and 05 section 6: preserve accounts/settings/data/security state and verify the pre-update recovery boundary.
- [ ] For each later release, rehearse the applicable code-only or schema-changing update and its rollback or forward recovery. Limit schema changes to the rebuilt dashboard's own stores and keep MIS/LMIS read-only.
- [ ] Preserve accepted writes and phone pending state during update/recovery; do not rerun fresh initialization or silently restore over newer data.

No fixed week/hour estimate is imposed. Detailed technology, permissions,
coverage and office decisions remain owned by 03/04's gates. All checkboxes stay
unchecked until their own future execution has identified evidence; no item is
marked passed by this documentation update.
