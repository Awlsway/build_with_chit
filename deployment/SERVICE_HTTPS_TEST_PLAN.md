# Phase 1 service and HTTPS test plan

## 26 November reconciliation with roadmap 04

Current evidence/status is in ../docs/PHASE_1_PROGRESS.md. Native persistent
installation, intended-account encrypted reads, trusted browser HTTPS, negative
ACL access, graceful stop/start and controlled recovery have passed on the
coexistence PC. The fresh reboot bundle confirms source/API operation, but the
stricter before-first-logon condition in stage 6 below has not passed. That exact
ordering is an added supporting-plan condition, not explicit wording in 03/04.
It remains visible for explicit disposition; no reports/gates are changed here.

No more reboot/diagnostic repetitions are requested. Required clean-Windows proof,
offline prerequisites/driver operating-profile review and final Phase 1 decision
remain open. Full live-phone operation is not added to the selected Phase 1
contract-fixture scope. No new package or installed runtime changes in this review.

The dated preparation sequence below is retained as history and a record of
the test conditions, not instructions to repeat completed installation/probes.

25 November 2026. Status: target HTTPS functionality and subsequent exact
certificate cleanup passed. Service-account attempt R1 stopped at profile creation
(0x800706F7), with successful cleanup and no service/read result. Corrected R2
retry passed actual non-admin service-account encrypted reading and its later
post-restart cleanup passed. The persistent service/HTTPS candidate is implemented
and locally checked; native install/reboot acceptance remains pending. Use
SERVICE_LIFECYCLE_README.md for the next owner test. No production-adoption or
Phase 1 completion decision is implied.

## Starting point

The owner-supplied DESKTOP-D0MOCER report passes interactive ADO loading,
authentication, the retained card and restart/session checks. The owner confirmed
that 2026 Reach values 1,123 / 719 / 404 match the existing dashboard. See
../docs/SPARE_PC_INTERACTIVE_REVIEW.md for exact input/runtime identities.

Retain React -> FastAPI -> Python services -> repositories and the ADO candidate.
No automatic fallback, source conversion or change to KPI rules is proposed.

Next bounded step: first remove only the old CurrentUser trust entry with
thumbprint 49C3141A963D63535548A4D98F7461D80D832C5A, under the original HTTPS
operator's user. Then run the manually started KscPhase1Proof WinSW probe under a
new random standard local account. It reads protected copies and emits aggregate
results, then its exact service/profile/right/account are removed. This isolates
the service-account Access gate before investing in persistent service, TLS and
reboot provisioning. It intentionally does not set automatic startup/recovery
or claim full native service acceptance. A new clean-target candidate is still
required later; the current artifact refuses other computer names.

## Test sequence and pass conditions

| Stage | Work to prepare and execute | Evidence required to pass |
| --- | --- | --- |
| 1. Package and isolate | Create a new data-free native candidate and manifest. Use a separate local installation folder and fresh private stores. Rerun hash/port/provider checks. Retain the tested ZIP separately. | Exact runtime/wrapper/config hashes; offline prerequisites; before-state inventory; no collisions with the old dashboard. |
| 2. Trusted HTTPS | Generate a new localhost/127.0.0.1 server certificate on the target. Protect its private key. Explicitly trust only the proof certificate for the test operator. Use loopback HTTPS 8454. | Browser opens without a certificate warning or bypass; hostname/expiry/chain verification succeeds; Secure + HttpOnly + SameSite cookies; HTTP cannot access the HTTPS session. |
| 3. Service identity | Use WinSW 2.12.0, pinned by hash, with an explicitly selected dedicated non-administrator local test account and initialized profile. Do not use LocalSystem, the old dashboard account or the interactive owner's account as a substitute. | Exact identity and profile recorded; required logon-as-service right; runtime read/execute, inputs read-only, state writable, secrets/key access limited to intended identities; unintended standard account denied. |
| 4. Credential provisioning | Prompt locally for the database passwords and fresh proof account. Provision service-readable encrypted credentials with restrictive ACLs and a documented recovery/removal procedure. | Unattended restart can load the sources without plaintext passwords in XML, scripts, arguments, reports or logs. Validate the selected Windows protection mechanism under the actual service identity before packaging installation. |
| 5. Native service run | Install only the uniquely named KscPhase1Proof service after collision checks. Start through WinSW, load both protected copies and open the retained card through HTTPS. Serialize the proof's Access reads rather than introduce concurrent ACE calls. | Service runs under the recorded intended identity; sources remain unchanged; fresh login/role checks pass; selected figures match; failure to read sources leaves login available. |
| 6. Lifecycle and recovery | Verify stop/start/restart, child-worker cleanup, a controlled own-process failure and recovery. Let the owner restart Windows when convenient; verify automatic service startup without an interactive login. | Timed observations; no orphan ADO workers/listeners; sessions invalidated after restart; service recovery works; post-reboot source access succeeds. No forced laptop/spare-PC reboot from an automated script. |
| 7. Coexistence and cleanup | Check the original dashboard before/after. Provide removal using the exact proof service name, certificate thumbprint and owned account/files only. Preserve reports and protected source originals. | Old dashboard settings/service/data/certificate unchanged; only proof resources removed; remaining files explained. Never remove certificates by display name or stop a service by port. |
| 8. Completion review | Review native results, clean-target evidence, timing/memory and the ACE deployment limitation. | Separate technical-pass and vendor-support status. No Phase 1 completion or Phase 2 proceed flag set by a launcher. |

## Environment boundaries

DESKTOP-D0MOCER is an existing-dashboard coexistence target. Its interactive pass
does not satisfy the roadmap's isolated clean-Windows proof. A separate clean PC
or disposable Windows VM must repeat the accepted candidate's native checks
before final Phase 1 acceptance. Do not uninstall the old dashboard to make this
PC clean. Do not install the proof service or trust certificate on the development
laptop merely because the USB is connected.

Only 127.0.0.1 HTTPS port 8454 is planned here; no LAN exposure, DNS changes or
firewall openings. Actual phone/device listener 3443 remains outside this browser
test; the existing device listener must not be stopped or replaced.

## ACE support condition

Microsoft documents desktop/data-transfer scenarios and cautions against ACE in
system-service/server-side scenarios involving system accounts, concurrent user
identities or highly reentrant/stateless operation. A dedicated local account and
serialized reads are proposed feasibility controls; they do NOT establish that
Microsoft supports this deployment. A working WinSW experiment cannot settle the
support question. Record the limitation and review the chosen operating profile
before final adoption. No replacement architecture is selected by this plan.

Authoritative source reviewed 25 November 2026, Details and Additional Information:
https://support.microsoft.com/en-us/access/download-and-install-microsoft-365-access-runtime

## Package work required before asking the owner to run anything

- Implement the bootstrap/protected configuration, certificate provisioning,
  restricted ACL setup, collision checks, service controls and exact rollback.
- Pin the WinSW configuration against the bundled 2.12.0 documentation; wrapper
  supply already has SHA256 b5066b7bbdfba1293e5d15cda3caaea88fbeab35bd5b38c41c913d492aadfc4f.
- Verify installer stop/failure behavior and sanitization without native changes
  to the development laptop. Clearly distinguish those checks from real service,
  browser trust and service-account acceptance.
- Stage only runtime, launchers, licenses, manifest and instructions. Exclude
  databases, accounts, passwords, service credentials, certificates and keys.
- Supply simple Install / Check / Remove launchers with reports. The native
  setup needs administrator elevation on the chosen test PC; password prompts
  stay local and are never answered in chat.

Planned reports: NATIVE_SETUP_RESULT.json, SERVICE_HTTPS_RESULT.json,
SERVICE_REBOOT_RESULT.json and NATIVE_CLEANUP_RESULT.json. Include actual account
SID, certificate thumbprint, candidate/input hashes, ACL test results, startup
timings and working-set observations. Omit secrets and client-level records.

USB handoff on the development laptop: E: was enumerated as removable, but
access to E:\ was denied to this session on 25 November 2026. No USB copy was
performed. The next artifact is KscPhase1-ServiceAccountTest-R2.zip, a temporary
service-account read probe with exact old certificate cleanup. It is not the
persistent service/reboot/HTTPS installer. That larger lifecycle work remains
pending, along with actual target acceptance of the temporary probe.
