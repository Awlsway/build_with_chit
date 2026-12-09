# Stage 1 — What exists in the current dashboard

Version: 1.2  
Recorded: 23 November 2026; scope wording clarified 24 November 2026  
Status: Source inventory complete. Runtime behavior is not established by this inventory; testing is not a completion requirement for this document.

## 1. Scope and evidence meaning

This is the first step in checking the existing dashboard before rebuilding it:
features, screens, APIs, database declarations and file storage. It does not
execute the application or establish that a feature works correctly.

The source checkpoint is 945ed94d1ca618d844cd3e70e9569a00d2e18f1a. The checkout also contains uncommitted
updater files; their individual hashes are recorded separately. The full
[machine-readable inventory](07_Existing_Inventory.json) records source hashes,
route registrations/mounts, component imports, JSX references, UI state values,
client request references, environment variable NAMES and schema table declarations.
Environment-name extraction covers direct process.env.NAME references; validators
also accept keys through env parameters/helper functions. The JSON name list is
therefore not a complete configuration schema.

Evidence labels:

| Label | Meaning |
| --- | --- |
| Source-confirmed | Definition, call/mount or data reference exists in inspected source |
| File-present | File exists in this workspace; contents/deployment not certified |
| Runtime-unverified | No browser/device/Windows-service or live-store check performed in this step |
| Needs investigation | Identified ambiguity that must be resolved before accepting behavior |

No application module was imported/executed, server started, database connection
opened, migration run or service changed. Actual environment files, private keys,
password records and clinical rows were not inspected. Supporting code was read
statically; credential literals are not reproduced in this handoff.

### Inventory totals

| Item | Source-confirmed count |
| --- | --- |
| Application source files scanned (src/, server/, server.ts; excluding tests/data/declarations) | 93 |
| Main system states | 6 |
| Component TSX files, excluding tests | 23 |
| Browser API method/path declarations | 72 |
| Device API method/path declarations | 7 |
| Non-API registrations | 2 |
| Account schema table declarations | 7 |
| Outreach schema table declarations | 17 |

The six systems are state-driven views of one SPA, not six separate URL routes.
Counts do not establish runtime availability, correct permissions or passing tests.

## 2. Application entry and connection map

| Entry | Connections confirmed in source |
| --- | --- |
| src/main.tsx | Creates React root, AppErrorBoundary, AuthProvider and App |
| src/App.tsx | System/tab selection, database state/loading, global dialogs and print portals |
| server.ts | Express app, browser transport, API authentication/gate, mounts, Vite or production SPA, optional device listener and backup services |
| server/routes.ts | Initializes account database; starts legacy password-file preparation and startup loading; exposes main router and mounts role/permission router |
| server/outreach/device-server.ts | Constructs optional device runtime and HTTPS application |
| server/lan-backup/installed-provider.ts | Connects backup security/settings to stores and backup engine |
| package.json | Development start, frontend/backend/restore build, production Node entry and test/check commands |

Browser mounts: /api/outreach → Outreach browser router; /api/lan-backups →
complete-backup router; /api → main router and its role/permission child router.
The separate device app owns /api/v1 paths; it is not mounted under browser /api.

The browser server exempts login, logout, setup-status and setup-first-admin from
its global authentication middleware. Other API paths inherit requireAuth and
the backup gate. Individual routers add guards and handler checks. This is a
connection inventory; Step 2 documents effective access, exceptions and evidence limits.

Device routes are registered conditionally on their supplied runtime services.
The listener is optional and defaults disabled in its configuration loader.
With the current QR contract, device HTTPS is restricted to port 3443. Browser
HTTPS defaults to 3444 when enabled; development HTTP has separate settings.

## 3. Screens and feature surfaces

All entries below are source-confirmed and runtime-unverified in this step.

| Surface | Views/features present | Source connection |
| --- | --- | --- |
| Login/setup | Existing login and conditional first-administrator form | LoginScreen → setup-status, setup-first-admin, login |
| Clinical (MIS) | Performance Overview, Data Quality Audit, Targets, EDB verification; database setup, cutoff, status/warnings | App states kpis/crosschecks/targets/edb-verify → four tab components |
| Logistics (LMIS) | Essential/item and lot stock ledgers, expiry, receipt/issue/consumption log, filters, SOH print; mobile overview/expiry/soh | App → LogisticsDashboard and SohPrintReport |
| Client Search | Lookup/details, untested, inactive CSV, NS summary/detail | App → ClientSearchTab, UntestedClientsView, InactiveClientsView, NsStatusView |
| Repository | SOP/Guideline/Format documents, list/search, download and guarded upload/delete | App → CentralRepository → repository API |
| Phones | Enrollment QR, pairing state, device listing, revoke/retire | Assistant navigation → PhoneManagement → Outreach browser API |
| Outreach | Month/worker/hotspot selection; Summary and Records; hotspot drill-down, records paging/search | App → OutreachSummary → OutreachRecords |
| Certificate renewal | Readiness, grants, status/cancel and renewal QR handling | App Outreach section → CertificateRenewalManagement |
| User management | Account listing/create/update/disable/delete and role assignment controls | App → UserManagementModal |
| Role management | Role list/details/create/update/delete and permission selection | App → RoleManagementModal |
| Audit viewer | Management audit listing/filtering/pagination | App → AuditLogModal |
| Supervision | Findings/snapshots, comments, draft/issued handling, Excel and print | App → SupervisionReviewModal → supervision APIs |
| Complete backup dialog | Status, latest backup, schedule/error messaging and Back Up Now | App → CompleteBackupModal → two backup APIs |
| Supporting shell | User menu, logout, reminders, error boundary, responsive layouts and print portals | main.tsx, App.tsx, AuthContext and apiFetch |

The App source conditionally hides Clinical Performance Overview and EDB on
mobile. Phone management is assistant-only in the rendered App. Renewal controls
are in Outreach for mapped admin/assistant roles. These are source conditions,
not evidence that backend permissions match every rendered control.

Mapping is a button to a placeholder external address, not an implemented map
system. Restoration is separate backend/CLI/PowerShell tooling; this inventory
found no restore action in CompleteBackupModal and no browser restore API.

### Exact component files and their local JSX children

Only named local components are listed as children; third-party icons/charts
are omitted. Presence is not a claim of successful rendering.

| Component file | Local component children referenced |
| --- | --- |
| [src/components/AppErrorBoundary.tsx](../../src/components/AppErrorBoundary.tsx) | None |
| [src/components/AuditLogModal.tsx](../../src/components/AuditLogModal.tsx) | None |
| [src/components/CentralRepository.tsx](../../src/components/CentralRepository.tsx) | None |
| [src/components/CertificateRenewalManagement.tsx](../../src/components/CertificateRenewalManagement.tsx) | None |
| [src/components/ClientSearchTab.tsx](../../src/components/ClientSearchTab.tsx) | None |
| [src/components/ClinicalKPITab.tsx](../../src/components/ClinicalKPITab.tsx) | None |
| [src/components/CompleteBackupModal.tsx](../../src/components/CompleteBackupModal.tsx) | None |
| [src/components/CrossChecksTab.tsx](../../src/components/CrossChecksTab.tsx) | None |
| [src/components/EdbVerifyTab.tsx](../../src/components/EdbVerifyTab.tsx) | None |
| [src/components/InactiveClientsView.tsx](../../src/components/InactiveClientsView.tsx) | None |
| [src/components/LoginScreen.tsx](../../src/components/LoginScreen.tsx) | None |
| [src/components/LogisticsDashboard.tsx](../../src/components/LogisticsDashboard.tsx) | None |
| [src/components/NsStatusView.tsx](../../src/components/NsStatusView.tsx) | None |
| [src/components/OutreachNavigation.tsx](../../src/components/OutreachNavigation.tsx) | None |
| [src/components/OutreachRecords.tsx](../../src/components/OutreachRecords.tsx) | None |
| [src/components/OutreachSummary.tsx](../../src/components/OutreachSummary.tsx) | OutreachRecords |
| [src/components/PhoneManagement.tsx](../../src/components/PhoneManagement.tsx) | None |
| [src/components/RoleManagementModal.tsx](../../src/components/RoleManagementModal.tsx) | None |
| [src/components/SohPrintReport.tsx](../../src/components/SohPrintReport.tsx) | None |
| [src/components/SupervisionReviewModal.tsx](../../src/components/SupervisionReviewModal.tsx) | None |
| [src/components/TargetsTab.tsx](../../src/components/TargetsTab.tsx) | None |
| [src/components/UntestedClientsView.tsx](../../src/components/UntestedClientsView.tsx) | None |
| [src/components/UserManagementModal.tsx](../../src/components/UserManagementModal.tsx) | None |

## 4. Database and durable-store inventory

| Store | Selection/format confirmed in source | Source | Boundary |
| --- | --- | --- | --- |
| MIS | MIS_SOURCE_DIR; optional MIS_DB_PATH for startup; Access file | data-source-config.ts, data-source-service.ts, routes.ts | Read bytes/parse, no source database write API in these loaders |
| LMIS | Distinct LMIS_SOURCE_DIR; optional LMIS_DB_PATH; Access file | Same source loaders | Read-only source role |
| Account store | LAN_AUTH_DB_PATH or development server/data/auth.db; SQLite | auth-db.ts; migration 001 | Users/roles/permissions/audit are writable |
| Legacy users | LAN_USERS_PATH or server/data/users.json; old src/users.json relocation code | routes.ts; migration 001 | Fallback/preparation exists alongside SQLite; not the sole account store |
| Outreach | OUTREACH_DB_PATH; separate SQLite, WAL, version/application identity checks | outreach/config.ts; storage/database.ts and migrations.ts | Durable operations/projections/device/trust data; no MIS join/write |
| Documents | REPOSITORY_PATH or development docs/repository; files plus metadata.json | routes.ts | Upload/delete and metadata writes |
| Reviews | SUPERVISION_REVIEW_DIR; ProgramData then per-user/development fallbacks; per-ID JSON, schema version 1 | supervision-review-store.ts | Saved review snapshots and atomic/conflict-aware write paths |
| Inactive registry | INACTIVE_CLIENTS_PATH or src/old_clients.csv | routes.ts | CSV read/write |
| Complete backup catalog | complete-backup-catalog.json in protected work/state directory | lan-backup/service.ts; installed-provider.ts | Persistent backup records and scheduling state |
| Backup archives | OUTREACH_BACKUP_DIR selected by installed provider; .lanbackup archive names | lan-backup/engine.ts, service.ts, installed-provider.ts | Distinct from update-file recovery copies |
| Protected secrets/trust | Configured TLS/private-key/renewal paths and protected ProgramData stores | browser-transport.ts; outreach/config.ts; backup security and service scripts | Preserve identity/ACLs; exclude secrets from ordinary packages |

Standard service helpers select runtime-root users/users.json, repository,
supervision-reviews, registry/old_clients.csv and auth.db paths. These are producer
definitions; actual office settings were not read during this stage.

Backup source selection derives auth.db relative to LAN_USERS_PATH, whereas
authentication uses LAN_AUTH_DB_PATH. They coincide in the standard layout but
custom paths need verification. This is a confirmed source difference, not proof
that the current installed backup is wrong.

### Access table references (not a complete live schema)

MIS loader list: 01Client, 02IService, 03RService, 04HEService, 05HIV, PE, ICG,
PSEA, 34CBS_testing, 35CBS_tester, 33Testing and DimRisk. It also reads site metadata
through Dimtowns/25towns aliases and a separate 25towns lookup.

LMIS normalized keys: Essential, 2Description, 5Receive, 6Issue, 7Consumption,
11PSite and 4Location. Discovery accepts named aliases. These are tables consumed
by this code, not evidence that every workspace/office Access file has exactly
this schema or every field. Subsequent evidence in
[08 section 9](08_Existing_Behavior_Checks.md) records schema metadata inspections
for three workspace pairs (MY6/LMY6, PB6/LPB6 and TM6/LTM6); its structured
companion holds detailed columns/types/nullability. This does not establish full
office/schema compatibility, remaining constraints or all missing-table behavior.
Reuse that evidence rather than treating all schema capture as unstarted; Step 1
remains complete as source-inventory documentation.

### SQLite table declarations

Names below come from migration source, not a database connection. Account
migration version 1 and Outreach storage version 8 are independent. Their
existence does not mean the general updater supports schema-changing releases.

| Store | Table | Evidence |
| --- | --- | --- |
| Accounts | schema_version | [server/migrations/001-role-permission-system.mjs:46](../../server/migrations/001-role-permission-system.mjs#L46) |
| Accounts | users | [server/migrations/001-role-permission-system.mjs:55](../../server/migrations/001-role-permission-system.mjs#L55) |
| Accounts | roles | [server/migrations/001-role-permission-system.mjs:73](../../server/migrations/001-role-permission-system.mjs#L73) |
| Accounts | permissions | [server/migrations/001-role-permission-system.mjs:91](../../server/migrations/001-role-permission-system.mjs#L91) |
| Accounts | user_roles | [server/migrations/001-role-permission-system.mjs:106](../../server/migrations/001-role-permission-system.mjs#L106) |
| Accounts | role_permissions | [server/migrations/001-role-permission-system.mjs:125](../../server/migrations/001-role-permission-system.mjs#L125) |
| Accounts | audit_log | [server/migrations/001-role-permission-system.mjs:144](../../server/migrations/001-role-permission-system.mjs#L144) |
| Outreach | outreach_schema_migrations | [server/outreach/storage/migrations.ts:17](../../server/outreach/storage/migrations.ts#L17) |
| Outreach | outreach_workers | [server/outreach/storage/migrations.ts:23](../../server/outreach/storage/migrations.ts#L23) |
| Outreach | outreach_devices | [server/outreach/storage/migrations.ts:34](../../server/outreach/storage/migrations.ts#L34) |
| Outreach | outreach_pairing_codes | [server/outreach/storage/migrations.ts:64](../../server/outreach/storage/migrations.ts#L64) |
| Outreach | outreach_sync_batches | [server/outreach/storage/migrations.ts:86](../../server/outreach/storage/migrations.ts#L86) |
| Outreach | outreach_operations | [server/outreach/storage/migrations.ts:111](../../server/outreach/storage/migrations.ts#L111) |
| Outreach | outreach_hotspots | [server/outreach/storage/migrations.ts:136](../../server/outreach/storage/migrations.ts#L136) |
| Outreach | outreach_hotspot_peers | [server/outreach/storage/migrations.ts:155](../../server/outreach/storage/migrations.ts#L155) |
| Outreach | outreach_encounters | [server/outreach/storage/migrations.ts:162](../../server/outreach/storage/migrations.ts#L162) |
| Outreach | outreach_device_events | [server/outreach/storage/migrations.ts:204](../../server/outreach/storage/migrations.ts#L204) |
| Outreach | outreach_pairing_attempt_limits | [server/outreach/storage/migrations.ts:232](../../server/outreach/storage/migrations.ts#L232) |
| Outreach | outreach_backup_events | [server/outreach/storage/migrations.ts:261](../../server/outreach/storage/migrations.ts#L261) |
| Outreach | outreach_certificate_state | [server/outreach/storage/migrations.ts:304](../../server/outreach/storage/migrations.ts#L304) |
| Outreach | outreach_device_trust | [server/outreach/storage/migrations.ts:316](../../server/outreach/storage/migrations.ts#L316) |
| Outreach | outreach_certificate_renewal_grants | [server/outreach/storage/migrations.ts:338](../../server/outreach/storage/migrations.ts#L338) |
| Outreach | outreach_certificate_renewal_receipts | [server/outreach/storage/migrations.ts:369](../../server/outreach/storage/migrations.ts#L369) |
| Outreach | outreach_certificate_activation_history | [server/outreach/storage/migrations.ts:401](../../server/outreach/storage/migrations.ts#L401) |

### Workspace database files

File presence only. These are development/workspace files, not an inventory of
the spare PC or office computer. No account or clinical records were read.

| Relative path | Bytes |
| --- | --- |
| database/LMY6.accdb | 6266880 |
| database/LPB6.accdb | 5185536 |
| database/LTM6.accdb | 6266880 |
| database/MY6.accdb | 6164480 |
| database/PB6.accdb | 9306112 |
| database/TM6.accdb | 5111808 |
| server/data/auth.db | 131072 |

## 5. Non-database state and runtime resources

- Active parsed MIS/LMIS tables, indexes, cutoff and dataset caches: server/state.ts (RAM).
- Browser sessions and permission cache: server/middleware/auth.ts (RAM).
- Selected source filenames: two dashboard.selectedLocalMis/selectedLocalLmis localStorage keys in App.tsx.
- Browser login token: cookie/session code, not a full clinical data store in localStorage.
- KPI/target metadata: resources/98formatKPI.csv and resources/target.csv through server/targets.ts.
- EDB runtime CSVs: src/edb_column.csv, src/edb_logic.csv, src/edb_output_format.csv.
- Cross-check workbook is a specification/resource; runtime rules are implemented in code, not dynamically executed from Excel.
- Office deployment policy: resources/office-deployment.json and installation/service helpers.
- Build output: dist frontend, server.cjs, lan-restore.cjs; generated output is not source authority.
- Styling: src/index.css imports Tailwind and Google-hosted Inter, Space Grotesk and JetBrains Mono fonts, with local fallbacks. Network/cache behavior and offline appearance are not tested here. No public/ folder exists at this checkpoint; the old plan's instruction to copy one was an assumption.

The 98 catalog rows and 60 static cross-check identities are inventoried in
[Document 02](02_Existing_Heart.md). Formula correctness is outside this stage.

## 6. Installation, recovery and update surfaces

| Entry/tool | Presence/connection | Acceptance boundary |
| --- | --- | --- |
| install.bat | Guided fresh installation | Not an in-place updater |
| prepare_usb.bat; release-policy.mjs; prepare-release.mjs | Controlled source/dependency/artifact packaging | Current checkpoint/manifest policy remains authoritative |
| install-dashboard-service.ps1; service-functions.ps1 | WinSW service, runtime paths, account environment and protection | Native permissions/service behavior not re-tested here |
| configure-install-folders.ps1 | Installed folder choices | Does not establish current office path values |
| setup-lan-backup.ps1 | Protected backup setup | Password/native setup not executed |
| restore-lan-backup.ps1; lan-restore-cli.ts; server/lan-backup/restore*.ts | Complete restore check/staging/restore/recovery tooling | Source exists; restore UI not established |
| update-production.ps1; update-functions.ps1; rollback-update.ps1; build-update-package.ps1 | Separate code-update package and selective recovery | Uncommitted work; scoped spare-PC evidence is in release status |

## 7. Exact API inventory

The source has 72 browser and 7 device method/path
registrations after mount composition. Two loop-expanded revoke/retire paths
share a source line. A root backup route is shown without a trailing slash.

The guard column shows route-local middleware names only. Browser global auth,
router-level backup guards, runtime conditions and checks inside handlers also
apply. It is not an effective permission matrix or a tested API contract.
Conditional registrations are visible in the JSON inventory.

### Browser API

| Method | Path | Local middleware | Evidence |
| --- | --- | --- | --- |
| GET | /api/lan-backups/status | See inherited/handler checks | [server/lan-backup/router.ts:9](../../server/lan-backup/router.ts#L9) |
| POST | /api/lan-backups | See inherited/handler checks | [server/lan-backup/router.ts:10](../../server/lan-backup/router.ts#L10) |
| GET | /api/outreach/report/months | requireRole("admin", "officer", "assistant") | [server/outreach/browser-router.ts:52](../../server/outreach/browser-router.ts#L52) |
| GET | /api/outreach/report/options | requireRole("admin", "officer", "assistant") | [server/outreach/browser-router.ts:62](../../server/outreach/browser-router.ts#L62) |
| GET | /api/outreach/report/summary | requireRole("admin", "officer", "assistant") | [server/outreach/browser-router.ts:76](../../server/outreach/browser-router.ts#L76) |
| GET | /api/outreach/report/records | requireRole("admin", "officer", "assistant") | [server/outreach/browser-router.ts:89](../../server/outreach/browser-router.ts#L89) |
| GET | /api/outreach/certificate-renewals/readiness | requireRole("admin", "assistant") | [server/outreach/browser-router.ts:117](../../server/outreach/browser-router.ts#L117) |
| POST | /api/outreach/certificate-renewals/devices/:deviceId/grants | requireRole("admin", "assistant") | [server/outreach/browser-router.ts:129](../../server/outreach/browser-router.ts#L129) |
| GET | /api/outreach/certificate-renewals/grants/:grantId | requireRole("admin", "assistant") | [server/outreach/browser-router.ts:148](../../server/outreach/browser-router.ts#L148) |
| POST | /api/outreach/certificate-renewals/grants/:grantId/cancel | requireRole("admin", "assistant") | [server/outreach/browser-router.ts:157](../../server/outreach/browser-router.ts#L157) |
| POST | /api/outreach/pairing-codes | requireRole("assistant") | [server/outreach/browser-router.ts:176](../../server/outreach/browser-router.ts#L176) |
| GET | /api/outreach/devices | requireRole("assistant") | [server/outreach/browser-router.ts:187](../../server/outreach/browser-router.ts#L187) |
| POST | /api/outreach/pairing-codes/:id/cancel | requireRole("assistant") | [server/outreach/browser-router.ts:193](../../server/outreach/browser-router.ts#L193) |
| GET | /api/outreach/pairing-codes/:id | requireRole("assistant") | [server/outreach/browser-router.ts:207](../../server/outreach/browser-router.ts#L207) |
| POST | /api/outreach/pairing-codes/:id/regenerate | requireRole("assistant") | [server/outreach/browser-router.ts:215](../../server/outreach/browser-router.ts#L215) |
| POST | /api/outreach/devices/:id/revoke | requireRole("assistant") | [server/outreach/browser-router.ts:231](../../server/outreach/browser-router.ts#L231) |
| POST | /api/outreach/devices/:id/retire | requireRole("assistant") | [server/outreach/browser-router.ts:231](../../server/outreach/browser-router.ts#L231) |
| GET | /api/outreach/audit | requireRole("admin", "officer") | [server/outreach/browser-router.ts:258](../../server/outreach/browser-router.ts#L258) |
| GET | /api/outreach/status | requireRole("admin", "officer", "assistant") | [server/outreach/browser-router.ts:268](../../server/outreach/browser-router.ts#L268) |
| GET | /api/outreach/backups/status | requireRole("admin", "officer", "assistant") | [server/outreach/browser-router.ts:278](../../server/outreach/browser-router.ts#L278) |
| POST | /api/outreach/backups | requireRole("admin", "officer") | [server/outreach/browser-router.ts:288](../../server/outreach/browser-router.ts#L288) |
| GET | /api/data | requireRole("admin", "officer") | [server/routes.ts:1001](../../server/routes.ts#L1001) |
| GET | /api/audit-print-data | requireRole("admin", "officer") | [server/routes.ts:1012](../../server/routes.ts#L1012) |
| GET | /api/soh-print-data | requireRole("admin", "officer") | [server/routes.ts:1030](../../server/routes.ts#L1030) |
| GET | /api/client-search | requireRole("admin", "officer", "assistant") | [server/routes.ts:1047](../../server/routes.ts#L1047) |
| GET | /api/client-details | requireRole("admin", "officer", "assistant") | [server/routes.ts:1068](../../server/routes.ts#L1068) |
| GET | /api/ns-status | requireRole("admin", "officer", "assistant") | [server/routes.ts:1092](../../server/routes.ts#L1092) |
| GET | /api/untested-clients | requireRole("admin", "officer", "assistant") | [server/routes.ts:1145](../../server/routes.ts#L1145) |
| GET | /api/inactive-clients | requireRole("admin", "officer", "assistant") | [server/routes.ts:1194](../../server/routes.ts#L1194) |
| POST | /api/upload-inactive-clients | upload.single("file"); requireRole("admin", "officer"); browserBackupGate | [server/routes.ts:1261](../../server/routes.ts#L1261) |
| POST | /api/reload | requireRole("admin", "officer") | [server/routes.ts:1297](../../server/routes.ts#L1297) |
| POST | /api/reset | requireRole("admin") | [server/routes.ts:1302](../../server/routes.ts#L1302) |
| POST | /api/upload | upload.single("file"); requireRole("admin", "officer") | [server/routes.ts:1312](../../server/routes.ts#L1312) |
| GET | /api/lmis-data | requireRole("admin", "officer") | [server/routes.ts:1377](../../server/routes.ts#L1377) |
| GET | /api/data-sources | requireRole("admin", "officer") | [server/routes.ts:1388](../../server/routes.ts#L1388) |
| GET | /api/coverage-cutoff | requireRole("admin", "officer") | [server/routes.ts:1396](../../server/routes.ts#L1396) |
| POST | /api/coverage-cutoff | requireRole("admin", "officer") | [server/routes.ts:1410](../../server/routes.ts#L1410) |
| POST | /api/data-sources/load-pair | requireRole("admin", "officer") | [server/routes.ts:1434](../../server/routes.ts#L1434) |
| POST | /api/data-sources/load | requireRole("admin", "officer") | [server/routes.ts:1470](../../server/routes.ts#L1470) |
| GET | /api/supervision-reviews | requireRole("admin", "officer", "assistant") | [server/routes.ts:1544](../../server/routes.ts#L1544) |
| GET | /api/supervision-reviews/:id | requireRole("admin", "officer", "assistant") | [server/routes.ts:1555](../../server/routes.ts#L1555) |
| POST | /api/supervision-reviews | requireRole("admin", "officer") | [server/routes.ts:1567](../../server/routes.ts#L1567) |
| PUT | /api/supervision-reviews/:id | requireRole("admin", "officer") | [server/routes.ts:1598](../../server/routes.ts#L1598) |
| POST | /api/supervision-reviews/:id/issue | requireRole("admin", "officer") | [server/routes.ts:1611](../../server/routes.ts#L1611) |
| GET | /api/supervision-reviews/:id/export.xlsx | requireRole("admin", "officer", "assistant") | [server/routes.ts:1623](../../server/routes.ts#L1623) |
| GET | /api/supervision-reviews/:id/print | requireRole("admin", "officer", "assistant") | [server/routes.ts:1639](../../server/routes.ts#L1639) |
| GET | /api/export/pilot-review.xlsx | requireRole("admin", "officer") | [server/routes.ts:1653](../../server/routes.ts#L1653) |
| POST | /api/upload-lmis | upload.single("file"); requireRole("admin", "officer") | [server/routes.ts:1682](../../server/routes.ts#L1682) |
| POST | /api/edb-verify | upload.single("file"); requireRole("admin", "officer") | [server/routes.ts:1764](../../server/routes.ts#L1764) |
| GET | /api/repository | requireAuth | [server/routes.ts:1831](../../server/routes.ts#L1831) |
| POST | /api/repository/upload | repositoryUpload.single("file"); requireRole("admin", "officer"); browserBackupGate | [server/routes.ts:1868](../../server/routes.ts#L1868) |
| GET | /api/repository/download/:id | requireAuth | [server/routes.ts:1931](../../server/routes.ts#L1931) |
| DELETE | /api/repository/docs/:id | requireRole("admin") | [server/routes.ts:1960](../../server/routes.ts#L1960) |
| GET | /api/setup-status | See inherited/handler checks | [server/routes.ts:2016](../../server/routes.ts#L2016) |
| GET | /api/me | See inherited/handler checks | [server/routes.ts:2022](../../server/routes.ts#L2022) |
| POST | /api/setup-first-admin | See inherited/handler checks | [server/routes.ts:2031](../../server/routes.ts#L2031) |
| POST | /api/login | See inherited/handler checks | [server/routes.ts:2096](../../server/routes.ts#L2096) |
| POST | /api/logout | See inherited/handler checks | [server/routes.ts:2200](../../server/routes.ts#L2200) |
| GET | /api/users | requireRole("admin") | [server/routes.ts:2210](../../server/routes.ts#L2210) |
| POST | /api/users | requireRole("admin") | [server/routes.ts:2227](../../server/routes.ts#L2227) |
| PUT | /api/users/:username | requireRole("admin") | [server/routes.ts:2277](../../server/routes.ts#L2277) |
| DELETE | /api/users/:username | requireRole("admin") | [server/routes.ts:2332](../../server/routes.ts#L2332) |
| GET | /api/roles | requirePermission('view_users', 'manage_roles') | [server/routes/role-permission.ts:44](../../server/routes/role-permission.ts#L44) |
| GET | /api/roles/:id | requirePermission('view_users', 'manage_roles') | [server/routes/role-permission.ts:82](../../server/routes/role-permission.ts#L82) |
| POST | /api/roles | requirePermission('manage_roles') | [server/routes/role-permission.ts:148](../../server/routes/role-permission.ts#L148) |
| PUT | /api/roles/:id | requirePermission('manage_roles') | [server/routes/role-permission.ts:214](../../server/routes/role-permission.ts#L214) |
| DELETE | /api/roles/:id | requirePermission('manage_roles') | [server/routes/role-permission.ts:282](../../server/routes/role-permission.ts#L282) |
| GET | /api/permissions | requirePermission('view_users', 'manage_roles') | [server/routes/role-permission.ts:324](../../server/routes/role-permission.ts#L324) |
| PUT | /api/roles/:id/permissions | requirePermission('manage_roles') | [server/routes/role-permission.ts:348](../../server/routes/role-permission.ts#L348) |
| GET | /api/users/:id | requirePermission('view_users') | [server/routes/role-permission.ts:409](../../server/routes/role-permission.ts#L409) |
| PUT | /api/users/:id/roles | requirePermission('edit_users') | [server/routes/role-permission.ts:468](../../server/routes/role-permission.ts#L468) |
| GET | /api/audit-log | requirePermission('view_audit_log') | [server/routes/role-permission.ts:558](../../server/routes/role-permission.ts#L558) |

### Device API

| Method | Path | Local middleware | Evidence |
| --- | --- | --- | --- |
| POST | /api/v1/certificate-trust | express.raw({ type: "application/json", limit: "16kb", inflate: false }); backupGate; requireDeviceAuthentication(dependencies.deviceAuthentication, dependencies.rateLimiter) | [server/outreach/device-app.ts:60](../../server/outreach/device-app.ts#L60) |
| POST | /api/v1/certificate-renewals/claim | rawJson; requireDeviceAuthentication(dependencies.deviceAuthentication, dependencies.rateLimiter) | [server/outreach/device-app.ts:83](../../server/outreach/device-app.ts#L83) |
| POST | /api/v1/certificate-renewals/confirm | rawJson; requireDeviceAuthentication(dependencies.deviceAuthentication, dependencies.rateLimiter) | [server/outreach/device-app.ts:99](../../server/outreach/device-app.ts#L99) |
| GET | /api/v1/health | See inherited/handler checks | [server/outreach/device-app.ts:120](../../server/outreach/device-app.ts#L120) |
| POST | /api/v1/pairing/requests | See inherited/handler checks | [server/outreach/device-app.ts:138](../../server/outreach/device-app.ts#L138) |
| POST | /api/v1/sync/batches | requireDeviceAuthentication(dependencies.deviceAuthentication, dependencies.rateLimiter) | [server/outreach/device-app.ts:172](../../server/outreach/device-app.ts#L172) |
| GET | /api/v1/sync/status | requireDeviceAuthentication(dependencies.deviceAuthentication, dependencies.rateLimiter) | [server/outreach/device-app.ts:204](../../server/outreach/device-app.ts#L204) |

### Non-API routes

| Method | Path | Local middleware | Evidence |
| --- | --- | --- | --- |
| GET | /favicon.ico | See inherited/handler checks | [server.ts:27](../../server.ts#L27) |
| GET | * | See inherited/handler checks | [server.ts:80](../../server.ts#L80) |

## 8. Findings and corrections to Document 02

| ID | Source finding | Disposition |
| --- | --- | --- |
| INV-01 | Backup dialog exposes status/manual creation; restore is separate CLI/backend tooling | Clarified in Document 02; browser restore remains unestablished |
| INV-02 | Six App system states, with phone management separate from Outreach reports/renewal | Screen inventory now explicit |
| INV-03 | Old loadMISTables/loadLMISTables definitions exist in routes.ts without same-file call sites; active loading uses data-source-service | Definition presence alone is not proof of active path; continue call tracing before changing/removing anything |
| INV-04 | Database-backed roles/permissions coexist with legacy role mappings/guards | Source-confirmed structure; effective behavior and limitations recorded in Step 2 |
| INV-05 | Authentication and complete-backup code select auth.db differently | Verify custom-path backup coverage in the next stage; no defect fix in this task |
| INV-06 | Development-only Outreach reporting preview hook exists | Not production synthetic data or an automatically running preview; normal startup does not install it |
| INV-07 | Old current-state guide predates auth.db and automatic startup loading | Use current code and this checkpoint for inventory; wider guide correction not silently claimed |
| INV-08 | Phone configuration fixes HTTPS 3443 under the QR v1 contract | A browser test port alone cannot isolate a second live phone service |
| INV-09 | Stylesheet references externally hosted fonts; public/ directory is absent | Record actual styling assets/dependencies; verify offline rendering later |

## 9. Documentation completion and next step

Step 1 is complete for the source/structure inventory at this checkpoint.
[Step 2 - Existing behavior record](08_Existing_Behavior_Checks.md) is also
finalized: it documents how the items work, their inputs/outputs/storage,
known limitations and what is source-described, observed or unconfirmed.

The owner clarified that these are baseline-collection steps for a new project,
not a campaign to make every current feature pass testing. Unconfirmed runtime
behavior and recorded failures do not prevent closing the documentation step.
They remain explicit evidence limits and future decision inputs.

Next is Step 3: capture representative current outputs, screenshots/exports and
formats. Use the existing KPI calculations as requested; revise KPI rules only
after the new architecture. Keep defects/uncertainties for the later decision
record rather than silently fixing or approving them.

No application code, original accounts/data, office services or Windows telemetry
settings were changed by this finalization. Earlier native outcomes remain in
[LAN release status](../LAN_VERIFICATION_AND_RELEASE_STATUS.md); documentation
completion does not expand those outcomes or authorize production deployment.
