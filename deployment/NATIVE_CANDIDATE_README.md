# Phase 1 native preflight package

Purpose: inspect the owner-selected clean spare Windows PC before native changes.
This is not the finished dashboard, an installer, a production release or an updater.

1. Copy only KscPhase1-NativePreflight.zip to the clean spare PC.
2. Extract it to its own new test folder, for example D:\KscPhase1Proof-Test.
   Do not extract into an existing dashboard installation or its data folders.
3. Double-click Run-Native-Preflight.bat. Administrator privileges are not required
   for these read-only checks. Do not run any service-wrapper commands.
4. Return reports\NATIVE_PREFLIGHT_RESULT.json for review. It contains machine,
   runtime and prerequisite metadata, not clinical records or passwords.

The preflight validates package hashes, standalone runtime, ACE registration,
WinSW supply identity and conflicts. It does not install anything, trust a CA,
open ports, change a firewall, stop a service or open source databases. Its only
writes are the report folder/file inside this new test folder.

The package contains Python runtime/frontend and the pinned WinSW baseline with
its license/lock. It contains no MIS/LMIS files, accounts, passwords, private keys,
certificates, Node runtime or Office driver installer. The standalone runtime
still requires a suitable registered ACE OLE DB 16.0 x64 provider on the target.
Do not install/reconfigure Office to satisfy a failed check without review.

Remaining native plan after preflight review: agree the supported service-account
profile and ACE vendor-support limitations; prepare isolated synthetic/sanitized
protected sources and secure credential/state/certificate paths; validate ACLs
and trusted HTTPS; then test WinSW start/stop/restart/reboot/failure recovery.
No current dashboard service, source, account, certificate or phone listener may
be reused or changed. Native QR listener tests require isolated port 3443; fixture
contract results do not establish live Android acceptance.

Local package/TLS smoke evidence is developer-PC evidence only. Phase 1 remains
incomplete until its critical native proofs and technology decision are reviewed.
