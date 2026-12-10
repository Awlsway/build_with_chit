# Outreach Phone Certificate Renewal Contract v1

Status updated 2026-10-01: shared contract, initial trust, LAN grants/claims/confirmation and controlled activation, APK renewal verification/durable recovery and signed candidate 0.9.11+26 are implemented. Recorded synthetic physical-phone pairing, certificate generation 1 -> 2 renewal with pending-data preservation, post-renewal Sync and ordinary outage/retry passed. Some interrupted/exceptional recovery and office acceptance remain unproved. Each project's source-of-truth index/release-status document owns current evidence and artifact provenance. The earlier pre-install status is superseded; this update changes no wire contract or fixture.

Date: 2026-09-29

## 1. Scope and Existing Contracts

This contract covers one paired phone moving to a new phone-server TLS certificate while keeping its device ID, worker ID, dashboard/project binding, permanent device credential, local records, and sync receipts.

It adds a certificate-renewal purpose alongside accepted QR pairing v1. It does not change QR v1, pairing requests/responses, API version 1, sync batch schema 6, sync acknowledgements, or retention semantics. Renewal server calls use the same HTTPS API base URL and device credential, but separate routes and strict bodies.

Owner-approved policy: renewal QR expires after exactly five minutes. Phones trust a separate Ed25519 renewal verification key for five years; its replacement is prepared 12 months before expiry. If the trusted key is missing/expired, or an interrupted transition cannot reach its approved successor, sync pauses while records remain saved until an administrator resolves it. Renewal approval is LAN admin or data assistant; pairing, retirement, and revocation remain assistant-only.

The first version keeps the saved office IPv4 endpoint and uses one active phone TLS certificate. It requires an online claim. It has no address-migration or automatic recovery for a missing/expired renewal key or unavailable successor.

## 2. Fixed Encodings and Bounds

- HTTPS URL: exactly `https://<office-IPv4>:3443/api/v1`, canonical dotted IPv4; no DNS name, credentials, query, fragment, or alternate path.
- TLS leaf: full SHA-256 digest of DER, 64 lowercase hexadecimal characters; verify current validity and exact typed IPv4 SAN on the actual TLS connection before sending the device credential.
- Generations: positive JSON integer tokens no greater than 2,147,483,647. Reject booleans, strings, decimals, exponent notation, negatives, and overflow.
- UTC times: positive integer Unix seconds no greater than 253,402,300,799. Fresh claim requires `iat <= now < exp` and `exp == iat + 300`, without tolerance or overflow.
- IDs: require the exact existing LAN/APK validators and exact saved identity values. Do not add an ASCII restriction that excludes an existing valid paired ID. `grant_id` and `bootstrap_id` are canonical lowercase UUIDs.
- JSON: exact fields and types; no duplicate, unknown, or missing fields. Enforce encoded size before decoding. Strict UTF-8 and canonical unpadded base64url are required.
- JWS Compact: exactly three nonempty dot-separated segments; Ed25519 uses a 64-byte signature over the original ASCII `protected64 + "." + payload64` bytes. Never verify reserialized JSON or use a prehash variant.
- Producer emits UTF-8 JSON with fields in the documented order. That order makes fixtures repeatable; verifiers validate the signed original bytes and schema, not a reserialized object.
- Renewal QR total text is at most 2048 UTF-8 bytes.

The renewal authority key is a separate 32-byte Ed25519 signing key, not the CA key, phone TLS private key, or browser TLS private key. Its protected public JWK has exactly `kty: "OKP"`, `crv: "Ed25519"`, `x` (32 raw key bytes encoded unpadded base64url), and `kid` (lowercase SHA-256 of the raw public key). The APK accepts that public key only from the authenticated bootstrap response on its already pinned, current, date-valid, SAN-valid TLS connection. A renewal QR cannot introduce a trust key. The online signer alone reads the protected private key; approval users do not download it or directly activate certificates.

The JWS protected header has exactly these fields in this order:

```json
{"alg":"Ed25519","typ":"ansvk-outreach-certificate-renewal+jws","kid":"<saved-authority-kid>"}
```

Reject `EdDSA`, every other algorithm, unknown header fields, `crit`, `b64`, detached payload, and embedded or remote keys (`jwk`, `jku`, `x5c`, `x5u`). RFC 9864's fully specified JOSE algorithm identifier is `Ed25519`.

## 3. Renewal QR v1

Prefix: `ansvk-outreach://renew-certificate/v1#`; suffix: the JWS Compact value. Pairing and renewal decoders reject one another's prefix.

The payload has exactly these fields, emitted in this order:

| Field | Exact value or rule |
| --- | --- |
| `version` | Integer `1` |
| `purpose` | `ansvk-outreach-certificate-renewal` |
| `dashboard_id` | Current paired dashboard ID |
| `project_id` | `ansvk_outreach` |
| `device_id` | Current paired phone's ID |
| `worker_id` | Current paired worker ID |
| `api_base_url` | Exact saved office HTTPS API endpoint |
| `grant_id` | Unique canonical lowercase UUID |
| `from_certificate_sha256` | Exact committed phone TLS pin |
| `from_generation` | Exact committed phone generation and LAN-confirmed device generation |
| `to_certificate_sha256` | Exact digest of the currently active candidate leaf, different from the from pin |
| `to_generation` | Current published generation, greater than the from generation |
| `iat` | LAN UTC integer seconds |
| `exp` | Exactly `iat + 300` |

The to pin/generation must describe the phone certificate currently served by LAN, not a merely staged candidate. A grant is for one active device only. LAN atomically replaces its one prior unused grant for that device; it cannot overwrite an unresolved claimed transition. A direct generation leap is allowed when the phone is at a confirmed older generation and there is no unresolved claim.

## 4. Device API Messages

Every body has exact fields, UTF-8 JSON, and the existing bearer device credential in `Authorization`. Credential, QR, and JWS values are never logged. Success uses `ok: true` and `request_id`; errors retain the existing Outreach error envelope `ok`, `request_id`, `error_code`, `message`, `retryable`, and `details`.

### 4.1 Trust bootstrap and confirmation

`POST /api/v1/certificate-trust` with action `bootstrap` has exactly:

```json
{"api_version":1,"protocol":"ansvk-outreach-sync","protocol_version":1,"action":"bootstrap","project_id":"ansvk_outreach","dashboard_id":"<paired-dashboard-id>","device_id":"<paired-device-id>","worker_id":"<paired-worker-id>","api_base_url":"https://192.168.1.50:3443/api/v1","certificate_sha256":"<current-live-leaf-sha256>"}
```

The authenticated server checks every value against the paired device, current dashboard configuration, actual loaded certificate and endpoint. It returns an idempotent `bootstrap_id`, the same bound identity, current leaf pin, current generation, and a `renewal_authority` object containing `authority_id`, `kid`, `public_jwk`, integer UTC `not_before`, and integer UTC `expires_at`. It never silently replaces a previously saved authority binding. HTTP status is 200.

After committing that exact binding in encrypted SQLite, the APK posts action `confirm_bootstrap` to the same endpoint with exactly:

```json
{"api_version":1,"protocol":"ansvk-outreach-sync","protocol_version":1,"action":"confirm_bootstrap","bootstrap_id":"<returned-bootstrap-id>","authority_kid":"<returned-kid>","certificate_sha256":"<returned-current-pin>","generation":1}
```

The success response names the same bootstrap, authority, pin and generation with `state: "confirmed"`. Repeating the exact confirmation returns the same result. HTTP status is 200. Fresh pairing can finish while bootstrap is pending; preserve its credential/config and retry bootstrap without another pairing code. Ordinary sync stays blocked until initial trust is committed and confirmed; local recording remains available.

### 4.2 Claim a renewal and receive a receipt

`POST /api/v1/certificate-renewals/claim` has exactly:

```json
{"api_version":1,"protocol":"ansvk-outreach-sync","protocol_version":1,"grant_id":"<grant-id>","grant_digest":"<64-lowercase-hex>"}
```

`grant_digest` is SHA-256 over the exact ASCII bytes of the JWS Compact value, excluding the QR prefix; do not decode or reserialize before hashing. The database records the same digest when it issues the grant.

Before a fresh claim, LAN verifies that the phone is active and its confirmed from identity/pin/generation matches the grant; the signed to pin/generation is the currently active certificate; the renewal key is valid; the grant is unused and unexpired; and endpoint and project bindings match. Claim and cancel race in one database transaction. LAN persists an immutable receipt before returning it.

The first successful claim uses HTTP 201; a matching replay uses HTTP 200. The JSON response has exactly `ok`, `request_id`, and `receipt`. The receipt has exactly `receipt_id`, `grant_id`, `grant_digest`, `dashboard_id`, `project_id`, `device_id`, `worker_id`, `api_base_url`, `from_certificate_sha256`, `from_generation`, `to_certificate_sha256`, `to_generation`, and integer `claimed_at`. It never contains a credential or service data.

### 4.3 Commit and confirm on the phone

The APK first validates the JWS against the saved authority and complete local identity. It persists that verified grant before contacting the successor. On the actual successor TLS connection it checks the exact JWS-authorized pin, current validity, and exact typed office IPv4 SAN before transmitting the existing credential.

After validating the full immutable claim receipt against the saved grant, the APK commits the new pin, generation, receipt and confirmation-pending state in one encrypted SQLite transaction. Its permanent device credential remains unchanged in Android secure storage.

It then posts `POST /api/v1/certificate-renewals/confirm` with exactly:

```json
{"api_version":1,"protocol":"ansvk-outreach-sync","protocol_version":1,"receipt_id":"<receipt-id>","grant_id":"<grant-id>","grant_digest":"<64-lowercase-hex>","dashboard_id":"<dashboard-id>","project_id":"ansvk_outreach","device_id":"<device-id>","worker_id":"<worker-id>","api_base_url":"https://192.168.1.50:3443/api/v1","certificate_sha256":"<committed-to-pin>","generation":2}
```

LAN checks the authenticated active device, exact receipt and all bindings, active served leaf and generation, and records `confirmed`. The APK clears confirmation-pending only after the matching success response. HTTP status is 200. The exact success body is `{"ok":true,"request_id":"<request-id>","receipt_id":"<receipt-id>","grant_digest":"<digest>","device_id":"<device-id>","certificate_sha256":"<to-pin>","generation":2,"state":"confirmed"}`. It is idempotent for the exact receipt. LAN readiness shows **Awaiting phone confirmation** after claim; receipt issuance alone does not mean that the phone committed the new pin.

## 5. State, Replay, and Recovery

| Stored grant state | Allowed action |
| --- | --- |
| Issued and unused | Fresh claim, cancellation, or expiry |
| Claimed; immutable receipt saved | Exact receipt recovery and confirmation; cancellation forbidden |
| Confirmed | Exact idempotent confirmation/replay; retained as confirmed history |
| Cancelled or expired before claim | Reject; staff may issue a fresh grant |

For retry, LAN looks up a previous receipt before fresh expiry or from-generation checks. It returns the same receipt only after checking the exact grant/device/dashboard/worker/project/digest, active credential, saved renewal authority, and currently served valid successor pin/generation. Fresh claims after expiry fail. Replays never authorize another device, pin, endpoint or purpose.

Cancellation and regeneration apply only before claim. After claim, neither revokes nor rewinds phone trust. A claimed transition must be confirmed or administratively resolved before issuing another grant for that device. A revoked or retired device cannot claim, replay or confirm.

If the phone durably saved a valid grant but lost the claim response, it may reconcile after QR expiry using that stored grant and the same active valid successor. It cannot newly scan an expired grant to get this exception. A matching already-claimed response is recoverable; an expired/cancelled unused grant returns an explicit matching rejection. Clear that pending grant only after receiving that authenticated rejection; an uncertain network result leaves it saved.

If LAN confirmed a transition but its response was lost, the phone keeps the confirmation proof. If LAN later issued a fresh grant from that already committed/confirmed state, the phone may process it and retire the old confirmation retry only after the new claim receipt proves LAN accepted the from state. Apply the same rule to an initial confirmed bootstrap. Never apply it to missing or uncommitted trust or an unresolved claim.

Retain unresolved and confirmed receipts for the active device lifetime. Keep at most one unresolved claim per device. Do not prune lifecycle history automatically in this version. Activation blocks on an active phone without confirmed bootstrap or with an unresolved claim. Pairing, bootstrap, claim, confirmation, and grant changes share one activation maintenance gate: stop new changes, drain in-flight work, check readiness while held, publish the next generation atomically, restart/verify the actual served leaf, then reopen. No published phone-certificate rollback is allowed in version 1.

Every restore starts with the Outreach device API disabled. An administrator reconciles backups, generations, device trust, bootstrap confirmations and grants before re-enabling it. If the records cannot establish a safe current state, keep secure operations disabled and preserve available records for recovery. The system does not promise automatic recovery if the renewal authority expires/is lost or a claimed successor becomes unavailable.

## 6. LAN Operator Routes and Authorization

Staff-session routes:

- `GET /api/outreach/certificate-renewals/readiness`: admin or assistant; shows certificate/authority dates, bootstrap readiness and unresolved transitions.
- `POST /api/outreach/certificate-renewals/devices/:deviceId/grants`: admin or assistant; approve/create a five-minute grant only for an active, bootstrapped, confirmed device and active certificate generation.
- `GET /api/outreach/certificate-renewals/grants/:grantId`: admin or assistant; display claim/confirmation status and public fingerprints.
- `POST /api/outreach/certificate-renewals/grants/:grantId/cancel`: admin or assistant; cancel an unused grant only.

Permission is checked in LAN backend routes, not only by button visibility. These routes do not change assistant-only pairing, retirement or revocation; officers, guests, unknown roles and unauthenticated users are denied.

## 7. Audits and Safe Errors

Audit UTC time, actor/role, device, grant/receipt/bootstrap IDs, old/new fingerprints and generations, authority ID, action, result, and request ID. Do not record the QR/JWS, bearer credential, private key, raw authorization header, or service/client payload.

Use the accepted error response envelope with bounded stable codes. Required conditions: `certificate_trust_mismatch`, `certificate_authority_unavailable`, `certificate_renewal_maintenance`, `renewal_from_state_mismatch`, `renewal_grant_expired`, `renewal_grant_cancelled`, `renewal_transition_pending`, `renewal_receipt_mismatch`, and the existing `device_revoked` / `device_retired`. Distinguish retryable service interruption from a permanently invalid grant. Do not reveal whether a guessed grant ID belongs to another device.

Initial trust uses `invalid_payload` (400) for a malformed request; `certificate_trust_mismatch` (409) for a wrong paired identity, live pin, bootstrap ID or confirmation binding; `certificate_trust_required` (409) for ordinary sync/status before confirmed bootstrap; and `certificate_authority_unavailable` (503) for invalid authority dates. These errors do not authorize clearing pairing, pending records, or trust proofs. The existing `service_unavailable` (503) covers invalid TLS material or inconsistent persisted server state. These initial failures are not transient network retries; preserve state and show the next staff action.

## 8. Shared Fixture Bundle

`docs/fixtures/outreach/certificate-renewal-v1/` contains a synthetic valid JWS/QR, synthetic bootstrap/claim/receipt/confirmation examples, required invalid-case matrix, manifest, and SHA-256 checksums. The valid signature was generated from a throwaway test key; no private key is included. The compact JWS, QR, public JWK, and digest are shared byte-for-byte.

Both projects must verify the same compact JWS signing bytes and fixture checksums. Node uses the Ed25519 public key built from the raw JWK bytes; Dart uses `SimplePublicKey(..., type: KeyPairType.ed25519)`. Local validators must reject duplicate JSON object keys rather than relying on ordinary `JSON.parse` / Dart `jsonDecode` behavior. Unknown fields, incorrect lexical number tokens, malformed UTF-8/base64url, wrong purpose/context, and untrusted keys fail closed.

The invalid-case matrix includes prefix/purpose confusion, malformed or padded JWS, changed header/payload/signature bytes, duplicate/unknown fields, unsupported algorithm/key, invalid key length/kid, expired/not-yet-valid time, `exp != iat + 300`, JSON booleans/fractions/exponents/strings, range overflow, unsafe/changed endpoint, stale or wrong generation/pin, wrong device/worker/dashboard/project, replay to another device, cancellation race, and exact-receipt retry after QR expiry.

## 9. Verification Before Application Flows

1. Both projects accept the identical static synthetic Ed25519 vector and calculate the same lowercase SHA-256 grant digest.
2. Both projects reject the same malformed/ambiguous encoding, wrong signature/key/algorithm, QR-purpose conflict, identity/from-state mismatch, unsafe endpoint, invalid validity window, and over-size cases.
3. Cross-language generated signatures round-trip in both directions using disposable keys; test keys are never installed in office configuration or committed.
4. Fixture manifests and checksums match byte-for-byte in both repositories.
5. Existing QR pairing and sync fixtures/checksums remain unchanged.

These checks cover the data contract only. They do not prove Android MethodChannel/certificate behavior, server authorization/state transitions, Windows certificate activation, backup recovery, or office deployment.

## References

- [Accepted QR pairing v1](36_qr_pairing_v1.md)
- [Accepted Outreach API contract v1](Outreach_LAN_API_Technical_Contract_v1.md)
- [JWS Compact signing and verification, RFC 7515](https://www.rfc-editor.org/rfc/rfc7515.html)
- [Fully specified Ed25519 JOSE algorithm name, RFC 9864 section 2.2](https://www.rfc-editor.org/rfc/rfc9864.html#section-2.2)
- [TLS service identity and IP SAN verification, RFC 9525](https://www.rfc-editor.org/rfc/rfc9525.html)
