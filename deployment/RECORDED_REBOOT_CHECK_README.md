# Recorded reboot check

This reporting launcher uses the original, already-installed Phase 1 candidate
on DESKTOP-D0MOCER. It does not install, stop, restart or reconfigure the service.
It does not change the original acceptance conditions or Windows sign-in settings.

1. Extract this small package into a new local folder on the spare PC.
2. Run Run-Recorded-Reboot-Check.bat. No new reboot is requested for this diagnosis.
3. Select Check-After-Reboot.bat from the EXISTING service-test package when asked.
4. Follow the existing check's elevation, test login and browser prompts if shown.
5. A results folder opens. Share its REBOOT_CHECK_BUNDLE.json only.

The bundle records a unique run ID, UTC start/end times, the selected package,
live Windows boot times, checker exit status and fresh native/browser results.
Earlier reports are copied into the unique run folder before the old checker runs;
they are not deleted. A missing or unchanged old report is marked fresh=false and
is not presented as the current run's result. The original checker may overwrite
its usual report files as before. No passwords or database records are collected.

Original package file hashes are verified against the pinned original manifest.
The installed application executable and service are unchanged. Browser checks
can still be skipped by the original checker if the native gate fails; the bundle
preserves the native reason and launch evidence rather than claiming a browser pass.
No further restart or repeated attempt should be requested until this bundle is reviewed.
