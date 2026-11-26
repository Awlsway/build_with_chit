# Persistent service/HTTPS candidate preparation

25 November 2026. Native execution on DESKTOP-D0MOCER remains pending.

The owner's latest post-restart cleanup report confirms service/account/profile
removal all passed. R2 service-account encrypted reading remains valid. Its earlier
loaded-hive diagnostic explains why removal now defers profile cleanup if needed.

The persistent candidate verifies its standard-account SID, decrypts machine-DPAPI
configuration, reads protected sources at startup and serves the retained card
over loopback HTTPS. It records startup/source-read times, aggregate figures and
parent working-set observations. Source failure leaves login/health available.
Reads are serialized; separately authenticated proof controls cannot select another
process, reject browser-session authentication and refuse failure injection while
a source read is active. Secrets are absent from arguments, reports and logs.

Native setup uses the pinned WinSW 2.12.0 wrapper, explicit start/stop arguments,
a graceful HTTPS stop helper and Windows recovery actions set through SC. The
random service account password goes directly to New-Service as PSCredential,
not plaintext XML. A second temporary standard account tests actual read denial
for BOTH inputs, configuration, key and account store through impersonation.
Those native operations await the spare PC; compilation is not acceptance.

The candidate stays installed for a separate reboot check. That check never
starts the service. It verifies a new boot/instance, prior graceful shutdown and
source reading before the first real-user interactive logon, using bounded
Security 4624 metadata. Missing logon evidence does not silently pass. Removal
disables/unregisters the exact owned service before account/profile cleanup;
loaded hives cause pending-restart status rather than forced unload.

Developer evidence: 64 Python tests passed (17.50 seconds), including identity,
schema, control isolation, serialization, fresh hashed-state bootstrap and source
startup failure with working login. Windows PowerShell 5.1 helper tests passed
for XML, Unicode stdin and worker tracking. Native ACL helper compiles. No Windows
service, local account/profile, logon right or trust entry was changed on the laptop.

PERSISTENT_SERVICE_DEVELOPER_SMOKE.json records a copied frozen runtime under the
developer's existing standard/filtered identity: actual encrypted startup reads,
TLS/auth/authorization/data, packaged graceful stop and controlled exit of its
OWN process passed. Dedicated client trust only; no browser or trust-store writes.
This is NOT WinSW, a fresh service identity, negative-user ACL, SCM recovery or
reboot evidence. Source copies stayed unchanged. Native reports remain required.

DESKTOP-D0MOCER is a coexistence target. Clean-Windows repetition and the ACE
vendor-support operating-profile review remain open; no Phase 1 completion or
production-adoption decision is implied. Owner guide:
../deployment/SERVICE_LIFECYCLE_README.md.

References reviewed for the planned controls:
- https://github.com/winsw/winsw/blob/v3/docs/xml-config-file.md
- https://github.com/winsw/winsw/releases
- https://learn.microsoft.com/en-us/windows/win32/services/configuring-a-service-using-sc

The online WinSW specification is v3; behavior of the pinned v2.12.0 candidate is
explicitly a native acceptance gate, not inferred from newer documentation alone.
