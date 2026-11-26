# Reboot reporting investigation - 26 November 2026

Owner confirms completing the requested sign-out/restart/wait sequence. The
available report still records boot 2026-11-26T04:25:13.5000000Z and instance
c0bd4279612d4d5286772c2154f5e61d. Request timings changed in the later copy.
This mismatch is unresolved; do not infer that the owner skipped a restart.

## Code findings

- Check mode reads LastBootUpTime live through Get-CimInstance. It does not obtain
  currentBootUtc from the install baseline or a previous JSON report.
- Service start identity/timestamps come from the running frozen check, not the
  old exported report. Boot ordering criteria remain unchanged.
- Native elevation and helper initialization occur before the native script's
  try/finally. Failure there can leave its old named JSON file in place.
- The UI throws when the native stage exits unsuccessfully and skips browser
  prompts. It reports only RuntimeException, without a clear skipped state.
- Original reports have no per-invocation identifier, generated timestamp or
  package path. They cannot reliably distinguish mixed or old handoff copies.

The early-failure path is a confirmed code gap, not a confirmed diagnosis of this
specific attempt. Successful encrypted reading/API checks remain valid within the
reported boot. Pre-login startup remains unaccepted; do not relax its gate.

## Narrow correction

Use a separate reporting launcher around the exact existing checker. Verify its
original manifest and files; record run ID, package path, live boot before/after,
invocation time, exit status and report freshness. Copy previous reports before
the check and combine only fresh native/browser contents in a single bundle.
Old or absent reports are explicitly excluded. An initial incomplete bundle is
written before launching the child so early child exit cannot reuse old success.

No installed runtime, service/account, certificate or Windows policy changes.
No original acceptance condition or original service-test ZIP changes. This is
not a new installation candidate or a full test rerun. Use the existing boot for
the first recorded check; no further restart is requested until its bundle review.

## Validation and handoff

Windows PowerShell fixture passed: syntax, missing/old/unchanged/malformed report
rejection, fresh identical-content rewrite recognition and atomic bundle saving.
This fixture made no native service, registry, trust, reboot or event-log changes.
ZIP entries and bytes verified against source; original ZIP identity verified.
Native execution of this reporting launcher is pending.

Run Run-Recorded-Reboot-Check.bat on DESKTOP-D0MOCER, select the existing package's
Check-After-Reboot.bat, complete its prompts if reached, and share the one
REBOOT_CHECK_BUNDLE.json from the results folder that opens. Do not delete reports,
reinstall or restart Windows for this reporting diagnosis.
