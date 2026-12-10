# Outreach APK to LAN Dashboard Technical Contract v1

## Current authority notice - 2026-10-01

The operation/pairing wire contract and v1 fixtures remain accepted. Historical
implementation paragraphs are not current evidence; read
[LAN release status](LAN_VERIFICATION_AND_RELEASE_STATUS.md).

Later approved contracts supersede these original onboarding descriptions:

- [QR pairing v1](36_qr_pairing_v1.md): worker QR-only, five-minute code,
  assistant-only enrollment/device lifecycle, no manual-entry fallback.
- [Renewal v1](37_certificate_renewal_contract_v1.md): initial trust, signed
  successor/claim/confirmation, admin-or-assistant approval and recovery limits.
- [Current LAN state](LAN_CURRENT_STATE.md): production browser HTTPS 3444,
  separate phone HTTPS 3443, backend roles/configuration.

Old manual workflow, ten-minute expiry, broad administration permissions and HTTP
browser-route descriptions below are historical/superseded where conflicting.
This notice changes no message field, protocol version or fixture.

**Status:** PM-approved and accepted by both teams; byte-identical v1 fixture bundle confirmed on 2026-09-16; joint synthetic UAT and deployment remain pending
**Date:** 2026-09-15
**Scope:** Device pairing, one-way operation upload, durable storage, acknowledgement, and operational review
**Implementation status:** LAN Phase 1 foundation implemented locally through P1.8 automated gates; APK Phase 2 and joint UAT remain separate work

## 1. Contract Authority

This document translates the approved decisions in `Outreach_Mobile_LAN_Integration_Decision_Plan.md` into an implementable v1 contract. Both teams must approve this contract and shared fixtures before coding.

The following boundaries are permanent:

- Outreach data is stored and reported separately from MIS and LMIS.
- APK `client_code` is never linked to MIS `CCode`.
- Outreach data never changes MIS KPIs, targets, validation, reconciliation, client search, or LMIS calculations.
- Synchronization is phone-to-LAN only and manually started by the worker.
- Real data must never be synchronized over plain HTTP.

## 2. Deployment Topology

During synthetic integration UAT, the existing browser dashboard remains available on its current endpoint:

```text
http://<office-server-ip>:3000
```

The device API uses a separate HTTPS listener:

```text
https://<office-server-ip>:3443/api/v1
```

The browser dashboard is also exposed on a parallel HTTPS endpoint for migration testing:

```text
https://<office-server-ip>:3444
```

Separating the listeners avoids changing the established browser pilot while ensuring phone payloads use authenticated encryption. Before real Outreach data is enabled, HTTPS port `3444` must pass UAT, become the official browser URL, and HTTP port `3000` must be disabled. HTTP remains a synthetic-UAT rollback path only.

Required LAN environment settings:

```text
OUTREACH_API_ENABLED=false
OUTREACH_HTTPS_PORT=3443
LAN_BROWSER_HTTPS_PORT=3444
OUTREACH_TLS_CERT_PATH=<protected absolute path>
OUTREACH_TLS_KEY_PATH=<protected absolute path>
OUTREACH_DB_PATH=C:\ProgramData\KSC_Dashboard\outreach\outreach.db
OUTREACH_BACKUP_DIR=C:\ProgramData\KSC_Dashboard\outreach-backups
OUTREACH_PAIRING_PEPPER=<256-bit random base64url secret>
OUTREACH_DASHBOARD_ID=<stable UUID generated once during installation>
OUTREACH_DASHBOARD_NAME=<office display name>
```

`OUTREACH_API_ENABLED` remains `false` until certificate installation and synthetic UAT are ready. The certificate must include the deployed server IP address in its Subject Alternative Name.

The private key, device credentials, pairing codes, and raw authorization headers must never be logged, sent to the browser, committed, or included in ordinary support exports.

## 3. Server Routing Boundary

The current LAN server applies browser-cookie authentication to `/api`. Device routes must not pass through that middleware.

The implementation must create an isolated device API application or router with:

- HTTPS-only listener on port `3443`;
- its own JSON size limit;
- device authentication rather than browser cookies;
- no static frontend files;
- no MIS/LMIS state imports;
- no access to browser session tokens;
- stable JSON error envelopes;
- request IDs for support correlation.

Browser administration routes remain on port `3000` under `/api/outreach/*` and require normal LAN sessions plus role checks.

## 4. Version and Compatibility Rules

Every pairing and sync request includes:

| Field | Required value for v1 |
| --- | --- |
| `api_version` | `1` |
| `protocol` | `ansvk-outreach-sync` |
| `protocol_version` | `1` |
| `project_id` | `ansvk_outreach` |
| `schema_version` | Synced payload schema version `6` initially |
| `app_version` | APK build string, for example `0.9.2+17` |

Rules:

- Unknown `api_version` or `protocol_version` is rejected permanently.
- Unsupported synced payload `schema_version` is rejected permanently until the server is upgraded.
- `app_version` is recorded but is not used as the only compatibility control.
- Adding optional response fields is backward compatible.
- Removing or changing existing fields requires a new protocol version.

`schema_version` identifies the synchronized wire payload schema used by pairing and sync envelopes. It is independent of both applications' internal storage migrations. The APK may use local SQLite storage version 7 while continuing to send synced payload schema version 6, and LAN may evolve its own SQLite storage version independently. A local storage migration does not change `schema_version` unless the synchronized envelope or entity payload contract changes.

## 5. Certificate Trust

Before pairing, the data assistant obtains the approved full certificate SHA-256 fingerprint from the LAN administration screen and verifies it on the phone.

The APK stores the approved full certificate fingerprint in Android secure storage. After pairing:

- only the pinned certificate is accepted;
- an unexpected fingerprint blocks pairing and sync;
- the APK shows `Dashboard certificate changed. Ask the data assistant before syncing.`;
- no trust bypass or continue-anyway action is available to a worker.

The APK must inspect the presented HTTPS certificate and compare it with the user-approved fingerprint before submitting the pairing request. Certificate verification is therefore a prerequisite to pairing, not a result of pairing.

Certificate rotation is an explicit Admin, Officer, or Assistant device-management action. Rotation requires the existing device credential, user confirmation, and display of both old and replacement fingerprints during the approved rotation window.

## 6. Pairing Model

### 6.1 v1 workflow

1. An Admin, Officer, or Assistant opens Outreach Device Management.
2. LAN generates a random six-digit one-time pairing code.
3. The code expires after 10 minutes, permits at most five failed attempts, and is stored only as an HMAC using the protected `OUTREACH_PAIRING_PEPPER`.
4. The staff member gives the HTTPS address, certificate fingerprint, and code to the worker.
5. The APK verifies and pins the certificate, then submits its device and worker identity with the code.
6. A valid code is the staff approval for that pairing. The server creates or confirms the Outreach worker and device records.
7. The server returns a device credential exactly once.
8. The APK stores the credential in Android secure storage and deletes the pairing code.

For v1, generating the pairing code is the explicit approval action. A second approval screen is not required. An unused code can be cancelled, and a paired device can be revoked or retired.

One active phone is permitted per `worker_id`. Replacing a phone requires revoking or retiring the prior device. A `worker_id` is an Outreach identity and is not a LAN browser-user ID.

Attempting to pair a second device to a worker that already has an active device is rejected as `worker_has_active_device`. Repeating a consumed pairing request never returns the prior credential and is rejected as `pairing_code_used`.

### 6.2 Device endpoint

```text
POST /api/v1/pairing/requests
```

Request:

```json
{
  "api_version": 1,
  "protocol": "ansvk-outreach-sync",
  "protocol_version": 1,
  "project_id": "ansvk_outreach",
  "project_name": "ANSVK Outreach",
  "schema_version": 6,
  "app_version": "0.9.2+17",
  "device_id": "8c8df2a3-8f46-4f1f-98e6-a2c7f8cbb801",
  "device_created_at": "2026-09-12T07:00:00Z",
  "worker_id": "65d24c79-807e-45a4-ae3b-719214ed8d3e",
  "username": "worker1",
  "pairing_code": "123456",
  "requested_at": "2026-09-12T08:35:00Z"
}
```

Success uses HTTP `201`:

```json
{
  "ok": true,
  "request_id": "01J7PAIRINGREQUEST0000000000",
  "dashboard_id": "5ec5d6c7-8b79-49b5-90b0-190cc778a68d",
  "dashboard_name": "Office dashboard",
  "device_id": "8c8df2a3-8f46-4f1f-98e6-a2c7f8cbb801",
  "worker_id": "65d24c79-807e-45a4-ae3b-719214ed8d3e",
  "device_credential": "<32-byte-or-longer-base64url-secret>",
  "paired_at": "2026-09-12T08:35:20Z",
  "server_time": "2026-09-12T08:35:20Z"
}
```

The credential is at least 256 random bits. LAN stores only a cryptographic hash/verifier. Repeating a completed pairing request never returns the old credential. Credential loss requires device replacement or re-pairing after revocation. The pairing pepper is independent from TLS keys and device credentials and is never included in a backup intended for ordinary reporting data.

### 6.3 Browser administration endpoints

| Endpoint | Roles | Purpose |
| --- | --- | --- |
| `POST /api/outreach/pairing-codes` | Admin, Officer, Assistant | Create one expiring code. |
| `GET /api/outreach/devices` | Admin, Officer, Assistant | List device and sync status without credentials. |
| `POST /api/outreach/pairing-codes/:id/cancel` | Admin, Officer, Assistant | Cancel an unused code. |
| `POST /api/outreach/devices/:id/revoke` | Admin, Officer, Assistant | Immediately block future uploads. |
| `POST /api/outreach/devices/:id/retire` | Admin, Officer, Assistant | Mark planned replacement/end of use. |
| `GET /api/outreach/audit` | Admin, Officer | Review pairing, device, and data-change history. |

Guest has no Outreach device-management permissions.

## 7. Device Authentication

All device endpoints except health and pairing require:

```text
Authorization: Bearer <device_credential>
```

The server hashes the supplied credential and looks up an active device using a unique indexed verifier. Authentication fails closed for unknown, revoked, retired, or malformed credentials.

Credential comparison must be timing-safe where applicable. Authentication failures are rate-limited and audited without storing the credential or header.

Planned device-credential rotation is not a separate v1 protocol. Revoke or retire the existing credential and complete a new pairing. This rule does not alter the separate certificate-rotation workflow.

## 8. Device Endpoints

### 8.1 Health

```text
GET /api/v1/health
```

No authentication is required. Response is minimal:

```json
{
  "ok": true,
  "service": "ksc-outreach-ingestion",
  "api_version": 1,
  "protocol": "ansvk-outreach-sync",
  "protocol_version": 1,
  "supported_schema_versions": [6],
  "dashboard_id": "5ec5d6c7-8b79-49b5-90b0-190cc778a68d",
  "dashboard_name": "Office dashboard",
  "server_time": "2026-09-12T08:30:00Z"
}
```

### 8.2 Batch upload

```text
POST /api/v1/sync/batches
```

Limits:

- HTTPS and active device credential required;
- maximum JSON body: 1 MiB;
- maximum operations per batch: 100;
- operations sorted by ascending phone `sequence`;
- one foreground request timeout: 30 seconds;
- only one active upload per device;
- server may process uploads from different devices concurrently;
- `batch_id` is a UUID and is reused only when retrying the same exact batch body;
- after a partial result, a new batch contains only remaining operations and receives a new `batch_id`.
- an empty operation list is rejected as `invalid_payload`; the APK calls `/sync/status` when nothing is pending.

Request header fields:

```json
{
  "api_version": 1,
  "protocol": "ansvk-outreach-sync",
  "protocol_version": 1,
  "project_id": "ansvk_outreach",
  "project_name": "ANSVK Outreach",
  "schema_version": 6,
  "app_version": "0.9.2+17",
  "batch_id": "3cd9e5ad-b812-4942-b1d3-218f24fd4b1b",
  "device_id": "8c8df2a3-8f46-4f1f-98e6-a2c7f8cbb801",
  "device_created_at": "2026-09-12T07:00:00Z",
  "worker_id": "65d24c79-807e-45a4-ae3b-719214ed8d3e",
  "batch_created_at": "2026-09-12T08:40:00Z",
  "operations": []
}
```

Each operation preserves the APK field names:

```json
{
  "sequence": 12,
  "operation_id": "264a3b9f-6d55-4b7c-9fa2-c523950317c6",
  "actor_id": "65d24c79-807e-45a4-ae3b-719214ed8d3e",
  "entity_type": "hotspot",
  "entity_id": "22246ce5-b7a2-4bb6-868d-bfc2ca96ac15",
  "revision": 1,
  "action": "create",
  "occurred_at": "2026-09-12T07:15:00Z",
  "payload": {}
}
```

The authenticated device must match request `device_id`. Its assigned worker must match `worker_id`, every operation `actor_id`, and every payload `owner_id` where present.

Partial response uses HTTP `200` because the request itself was processed:

```json
{
  "ok": true,
  "batch_id": "3cd9e5ad-b812-4942-b1d3-218f24fd4b1b",
  "request_id": "01J7REQUEST0000000000000000",
  "dashboard_received_at": "2026-09-12T08:40:05Z",
  "accepted": [
    {
      "operation_id": "264a3b9f-6d55-4b7c-9fa2-c523950317c6",
      "entity_type": "hotspot",
      "entity_id": "22246ce5-b7a2-4bb6-868d-bfc2ca96ac15",
      "revision": 1,
      "sequence": 12,
      "accepted_at": "2026-09-12T08:40:05Z",
      "duplicate": false
    }
  ],
  "rejected": [
    {
      "operation_id": "55b78ba5-862e-494f-b06e-6983888c55f8",
      "entity_type": "encounter",
      "entity_id": "6eb48071-4787-4939-a122-3cd763b2404b",
      "revision": 1,
      "sequence": 13,
      "error_code": "missing_parent_operation",
      "retryable": true,
      "message": "Required hotspot has not been accepted yet."
    }
  ],
  "warnings": [],
  "retry_after_seconds": null
}
```

`ok` means the batch envelope was valid and processed; it does not mean every operation was accepted. The APK marks only entries listed in `accepted` as acknowledged.

### 8.3 Sync status

```text
GET /api/v1/sync/status
```

Response:

```json
{
  "ok": true,
  "device_id": "8c8df2a3-8f46-4f1f-98e6-a2c7f8cbb801",
  "worker_id": "65d24c79-807e-45a4-ae3b-719214ed8d3e",
  "device_status": "active",
  "last_successful_sync_at": "2026-09-12T08:40:05Z",
  "last_accepted_sequence": 13,
  "last_accepted_operation_id": "55b78ba5-862e-494f-b06e-6983888c55f8",
  "cleanup_keep_days": 7,
  "server_time": "2026-09-12T08:41:00Z",
  "warnings": []
}
```

This endpoint never returns client, hotspot, encounter, or other worker data. `last_accepted_sequence` and `last_accepted_operation_id` are support indicators only; cleanup authority comes from exact accepted operation ID and revision responses.

## 9. Operation Validation and Transactions

Allowed entity types are `worker`, `hotspot`, and `encounter`. Allowed actions are `create`, `update`, and `delete` where supported by the APK schema.

For each operation, in ascending sequence order:

1. Validate the envelope and entity-specific payload.
2. Canonicalize the accepted JSON representation and hash it.
3. Look up `operation_id`.
4. If an identical operation already exists, return its original acknowledgement with `duplicate: true`.
5. If that ID exists with different canonical content, reject `duplicate_conflict` permanently.
6. Validate worker ownership, parent existence, action, and expected revision.
7. In one SQLite transaction, insert the immutable operation, update derived current state, and update device/batch status.
8. Return acceptance only after commit succeeds.

One invalid operation does not roll back separately committed valid operations. A temporary database error rejects the affected operation as retryable and does not acknowledge it.

Revision rules:

- Create expects revision `1` and no existing entity.
- Update/delete expects current revision plus one.
- An identical already-accepted revision is a duplicate acknowledgement.
- An older or conflicting revision is rejected permanently as `revision_conflict`.
- A skipped revision is retryable `missing_prior_revision`.
- A missing worker or hotspot prerequisite is retryable `missing_parent_operation`.
- Deleted encounters are excluded from current views but remain in operation history.

Worker provisioning rules:

- Successful pairing creates a provisional server worker using the paired `worker_id` and normalized display `username`.
- The first revision-1 `worker/create` operation for that worker is accepted when its identity matches the pairing record, stored in operation history, and marks the worker record confirmed.
- A different username for the same paired worker is rejected as `worker_identity_conflict`; it is never silently merged.
- Child operations remain retryable until the matching worker operation has been accepted and confirmed.

## 10. Time Rules

- `occurred_at`, `created_at`, `updated_at`, `deleted_at`, device timestamps, and batch timestamps are ISO-8601 UTC values ending in `Z`.
- `visit_date` is the worker's local service date in `YYYY-MM-DD` and is never rewritten from UTC.
- Invalid timestamps are rejected as `invalid_payload`.
- A difference of more than five minutes between `batch_created_at` and server time adds a `clock_drift` warning but does not reject otherwise valid historical operations.
- Future service dates remain visible as data-quality warnings; the server does not silently correct them.
- Server receipt and acknowledgement timestamps always use the LAN server clock.

## 11. Retry Rules

Synchronization remains a foreground, worker-triggered action. After the initial request, the APK may retry transient network/storage failures up to three times while that action remains active, using jittered delays of approximately 5, 15, and 30 seconds. The UI must show progress and provide a Stop action. After the third retry it leaves operations pending for the next manual Sync action.

Permanent validation failures require correction, device management, or an app/server upgrade. The phone must show the server's safe message and retain the operation.

Every server response carries `request_id`. The APK may show it under support details and retain it with the safe error status, but ordinary users do not need to transcribe payloads or credentials for support.

## 12. Error Envelope

Envelope-level failures use:

```json
{
  "ok": false,
  "request_id": "01J7REQUEST0000000000000000",
  "error_code": "invalid_payload",
  "message": "The upload contains invalid fields.",
  "retryable": false,
  "details": []
}
```

Initial error registry:

| HTTP | Error code | Retryable | Meaning |
| --- | --- | --- | --- |
| 400 | `invalid_payload` | No | Missing, malformed, or out-of-range field. |
| 400 | `invalid_batch_id` | No | Batch ID is not a valid UUID. |
| 400 | `invalid_pairing_code` | No | Pairing code does not match an active code. |
| 401 | `invalid_device_credential` | No | Credential is absent or invalid. |
| 403 | `device_revoked` | No | Device was revoked. |
| 403 | `device_retired` | No | Device is no longer active. |
| 403 | `worker_device_mismatch` | No | Authenticated device and worker do not match payload. |
| 409 | `worker_has_active_device` | No | Worker already has a different active device. |
| 409 | `pairing_code_used` | No | Pairing code has already completed pairing. |
| 409 | `pairing_code_cancelled` | No | Pairing code was cancelled by authorized staff. |
| 410 | `expired_pairing_code` | No | Pairing code expired before use. |
| 409 | `worker_identity_conflict` | No | Worker operation conflicts with the paired identity. |
| 404 | `missing_parent_operation` | Yes | Required worker or hotspot is not accepted yet. |
| 409 | `duplicate_conflict` | No | Operation ID was reused with different content. |
| 409 | `revision_conflict` | No | Stale or conflicting entity revision. |
| 409 | `missing_prior_revision` | Yes | An earlier entity revision must be uploaded first. |
| 413 | `batch_too_large` | No | Body or operation count exceeds the limit. |
| 422 | `unsupported_api_version` | No | API version is unsupported. |
| 422 | `unsupported_protocol_version` | No | Protocol version is unsupported. |
| 422 | `unsupported_schema_version` | No | Synced payload schema is unsupported. |
| 429 | `rate_limited` | Yes | Too many attempts; response supplies retry delay. |
| 429 | `pairing_attempts_exhausted` | No | Pairing code was blocked after five failed attempts. |
| 500 | `temporary_storage_error` | Yes | Durable storage could not complete. |
| 503 | `service_unavailable` | Yes | API or storage is intentionally unavailable. |

Certificate failures are detected by the APK before an HTTP response. APK-visible codes are `untrusted_dashboard_certificate`, `dashboard_certificate_changed`, and `certificate_rotation_required`.

## 13. Durable LAN Storage

Use a dedicated SQLite database outside the installation directory. Recommended runtime behavior:

- foreign keys enabled;
- WAL journal mode;
- busy timeout of 5 seconds;
- schema migrations in ordered transactions;
- database startup integrity check;
- parameterized SQL only;
- indexes for credential verifier, operation ID, entity revision, worker/date, hotspot/date, device status, and sync receipt time.

The database directory, backup directory, TLS private key, and pairing pepper must use restrictive Windows ACLs limited to the dashboard runtime account and Administrators. Real-data use also requires approved full-disk encryption on the office server and encrypted removable/offline backups. Application logs must contain identifiers and error codes only when needed for support and must not include encounter payloads, remarks, credentials, pairing codes, or raw authorization headers.

Minimum tables:

| Table | Purpose |
| --- | --- |
| `outreach_schema_migrations` | Applied server schema versions. |
| `outreach_workers` | Approved mobile worker identities. |
| `outreach_devices` | Device identity, credential verifier, state, pairing and sync times. |
| `outreach_pairing_codes` | Hashed one-time codes, expiry, attempts, issuer, and use/cancel state. |
| `outreach_sync_batches` | Batch envelope, payload hash, receipt, completion, and request ID. |
| `outreach_operations` | Immutable accepted operation envelope, canonical payload, and payload hash. |
| `outreach_hotspots` | Derived latest hotspot state. |
| `outreach_hotspot_peers` | Ordered latest peer labels. |
| `outreach_encounters` | Derived latest encounter state including soft deletion. |
| `outreach_device_events` | Pair, revoke, retire, rotation, and authentication audit events. |

The storage module must not import, query, or mutate uploaded Access tables.

## 14. Backup, Restore, and Upgrade

The database and certificate/private key are outside `C:\KSC_Dashboard`, because the installer replaces that directory.

Before enabling real data:

1. Define a backup destination accessible only to authorized office administrators.
2. Create a consistent SQLite backup using the database backup API or a WAL checkpoint plus verified copy.
3. Back up the TLS certificate and private key separately with restricted access.
4. Record backup time, result, file size, and integrity-check result without client content in ordinary logs.
5. Perform a restore drill on a test directory.
6. Verify restored operation counts, current-state counts, device states, and database integrity.

During the pilot there is no automatic server deletion. Manual data deletion requires an Admin, verified backup, reason, confirmation, and audit event.

Every application upgrade must back up the database before migration and must not remove the prior application package until migration checks pass.

## 15. Reporting and Authorization Boundary

The first LAN Outreach module is read-only for accepted operational data.

- Admin and Officer can review current Outreach records, summaries, devices, sync health, and audit history.
- Assistant can review current Outreach operational data and manage pairing/revocation, but cannot inspect historical change audit.
- Guest has no Outreach access.
- Routine views and all Assistant views hide `client_code`. Only Admin and Officer support/detail views may use it for Outreach continuity and duplicate review.
- Hotspot coordinates are labelled as hotspot locations, never encounter locations.

## 16. Shared Synthetic Fixtures

Both repositories must carry byte-equivalent JSON fixtures for:

1. successful pairing;
2. invalid, expired, exhausted, reused, and cancelled pairing code;
3. worker creation;
4. hotspot creation with GPS;
5. hotspot creation without GPS;
6. encounter creation;
7. encounter update;
8. encounter deletion;
9. identical operation retry;
10. conflicting operation-ID retry;
11. missing parent hotspot;
12. missing prior revision;
13. partial batch acceptance;
14. unsupported schema/protocol version;
15. revoked and retired device;
16. oversized body and excessive operation count;
17. clock-drift warning;
18. server restart between commit and client receipt;
19. backup and restore verification;
20. unexpected certificate fingerprint.

No fixture contains real client or worker data. Both repositories keep byte-equivalent fixture files, but request idempotency does not depend on Dart JSON key order: LAN parses each operation and applies one documented server-side canonical JSON representation before hashing and comparison.

## 17. Acceptance Gates

Implementation planning may begin after both teams confirm:

- endpoint paths, port, and HTTPS responsibility;
- certificate fingerprint onboarding and rotation behavior;
- pairing-code workflow, expiry, and attempt limit;
- credential format and secure storage;
- versions, payload limits, batch identity, and retry behavior;
- operation validation, revision, and partial acknowledgement semantics;
- error registry and user-safe messages;
- worker provisioning and one-phone-per-worker rule;
- SQLite location, migration approach, and backup/restore ownership;
- shared synthetic fixture set.

Coding must remain separate on each repository. Joint UAT begins with synthetic data only and requires explicit PM authorization after both implementations pass their local contract tests.

## 18. PM-Approved Technical Defaults

The following concrete v1 defaults are approved:

1. Use HTTPS port `3443` for the isolated device API. During synthetic UAT, keep HTTP browser port `3000` and add parallel HTTPS browser port `3444`. After HTTPS browser UAT and certificate onboarding pass, make `https://<office-IP>:3444` official and disable HTTP before enabling real Outreach data. **Approved 2026-09-15.**
2. Six-digit pairing code, 10-minute expiry, five failed attempts maximum, one successful use, and cancellation by Admin, Officer, or Assistant. **Approved 2026-09-15.**
3. Pairing-code creation by an authorized LAN user acts as approval; successful valid submission pairs the phone without a second approval screen. **Approved 2026-09-15.**
4. Preserve the APK-generated `worker_id`. Pairing creates a provisional Outreach worker, the first matching worker operation confirms it, and only one active device is permitted per worker. Replacement requires revocation or retirement while historical data remains. **Approved 2026-09-15.**
5. Opaque bearer device credential with at least 256 bits of entropy, returned once, stored in Android secure storage, used automatically for device API authentication, never displayed or logged, and stored only as a verifier/hash on LAN. Replacement requires revocation or retirement followed by re-pairing. **Approved 2026-09-15.**
6. Use `api_version=1`, `protocol=ansvk-outreach-sync`, `protocol_version=1`, `project_id=ansvk_outreach`, and initially support synced payload `schema_version=6`. APK local SQLite storage version 7 and LAN internal storage versions remain independent. Unsupported wire versions fail safely and remain pending on the phone. **Approved 2026-09-15.**
7. Maximum 100 operations and 1 MiB of JSON per batch. Larger pending queues are split automatically; oversized unaccepted records remain pending with a clear error. **Approved 2026-09-15.**
8. Each request has a 30-second timeout. After the initial request, allow at most three foreground retries after approximately 5, 15, and 30 seconds, with visible progress and a Stop action. Unacknowledged records remain pending when stopped or exhausted. **Approved 2026-09-15.**
9. More than five minutes of difference between phone and LAN server time generates a warning but does not reject otherwise valid records or rewrite `visit_date`. Future or suspicious service dates remain visible as data-quality warnings. **Approved 2026-09-15.**
10. Admin and Officer review current data, summaries, device/sync status, audit history, and support-only `client_code`. Assistant reviews current data and summaries and manages pairing/revocation/retirement, but cannot see audit history or `client_code`. Guest has no Outreach access. Synchronized service records are read-only in LAN. **Approved 2026-09-15.**
11. Store the database at `C:\ProgramData\KSC_Dashboard\outreach\outreach.db` and backups under `C:\ProgramData\KSC_Dashboard\outreach-backups`. The administrator-run installer creates both directories, grants the dashboard runtime account required access, verifies write/read access, and preserves them during updates. **Approved 2026-09-15.**

The Outreach developer has confirmed architectural compatibility. Final cross-team acceptance follows review of the shared fixtures and security/operations artifacts; silence is not approval.
