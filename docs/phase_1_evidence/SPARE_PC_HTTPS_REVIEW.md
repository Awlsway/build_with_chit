# Spare-PC HTTPS result - 25 November 2026

Evidence: owner-pasted HTTPS_TEST_RESULT.json from DESKTOP-D0MOCER. All 24
listed checks passed, including temporary trust import, encrypted reads,
HTTPS cookie flags and cleartext HTTP refusal. Owner confirmed the view worked,
no browser certificate warning or bypass, and existing dashboard still works.
Original files and private copies were unchanged.

Runtime SHA256: 2501c8f08c8f12d08413672acd43ddbc4aacb5d824d1720d9655025981dcef6d.
ACE 16.0.5320.1000. Same input hashes as SPARE_PC_INTERACTIVE_REVIEW.md.
Reach remains 1,123 / 719 / 404, previously owner-confirmed against the old view.

Cleanup did NOT pass: temporaryTrustRemoved=false, so interactiveTestPassed and
trustedHttpsAccepted correctly remain false in the original report. The owner
explained that Windows asked to delete the certificate and they selected No,
then stopped. This explains the cleanup failure; it does not contradict the
functional HTTPS results. Do not rewrite the historical JSON as passing.

Outstanding exact CurrentUser Root thumbprint:
49C3141A963D63535548A4D98F7461D80D832C5A.

Owner authorized continuing after cleanup. The next package includes a separate
current-user exact-thumbprint cleanup launcher with CERTIFICATE_CLEANUP_RESULT.json,
then the temporary service-account probe. No repeat HTTPS functional test is
required solely for the declined removal. Run cleanup under the ORIGINAL HTTPS
operator's Windows user, before elevation. A successful cleanup report is still
needed; nothing has yet confirmed that this certificate is absent on the target.

Native service, reboot/recovery, clean-target and vendor-support gates remain open.

Subsequent owner-uploaded CERTIFICATE_CLEANUP_RESULT.json confirms presentBefore
true and absentAfter true for that exact thumbprint on DESKTOP-D0MOCER. Cleanup
is now confirmed separately. The historical HTTPS report remains unchanged;
there is no requirement to rerun the functional HTTPS test solely for cleanup.
See SERVICE_ACCOUNT_R1_REVIEW.md for the subsequent service-account failure.
