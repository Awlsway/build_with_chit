# Service-account package developer checks

25 November 2026. These are preparation checks, not native service acceptance.

- Current Python suite: 53 passed (10.54 seconds), with the historical Node
  helper suite excluded. Seven new tests cover correct/wrong identity, administrator
  refusal, changed source hashes, sanitized errors, configuration-output boundaries,
  and real local Windows DPAPI roundtrip/corruption rejection.
- Windows PowerShell 5.1 helper checks pass: XML escaping, manual one-shot mode,
  no password/serviceaccount XML element, and cleanup refusal on another computer,
  a changed SID or a different service executable/account binding. These mocks
  never invoke Stop-Service, account creation, rights/profile changes or trust.
- Native account helper C# compiles; its rights/profile methods have NOT been
  exercised on this laptop. All deployment PowerShell scripts parse.
- Frozen .NET machine-DPAPI -> Python boundary smoke passes; a deliberately wrong
  SID is rejected before any source read and no password appears in the report.
  See SERVICE_PROBE_DEVELOPER_SMOKE.json. This is not a service-account pass.
- The rebuilt frozen package's existing automatic HTTPS/ADO flow passes using
  dedicated client trust, including unchanged source hashes and secure cookies.
  No browser or Windows certificate-store operation occurred in that smoke.
  See HTTPS_TEST_DEVELOPER_SMOKE.json.

The native installer is restricted to DESKTOP-D0MOCER. The developer laptop did
not create any proof service, user, profile, logon right or trust entry.
Only the owner-run spare-PC report can establish the service-account read result.

The package retains sources/runtime under its protected dedicated folder for
investigation and automatically removes its service, profile, logon right,
account and encrypted credential file after the probe. Incomplete cleanup is a
failed result and has an exact-ownership recovery launcher. Full lifecycle,
trusted HTTPS under service identity, real unintended-user denial, reboot,
clean-target and ACE support gates remain open.
