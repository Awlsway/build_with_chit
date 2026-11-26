# Spare-PC interactive result - 25 November 2026

Evidence source: the owner pasted reports\INTERACTIVE_TEST_RESULT.json in chat,
then confirmed that all three Reach values match the existing dashboard using
the same files. This is owner-supplied native evidence, not remote observation.

| Item | Result |
| --- | --- |
| Computer | DESKTOP-D0MOCER |
| Environment | Existing dashboard remains installed; coexistence test |
| ACE provider | 16.0.5320.1000 |
| Executable SHA256 | 0f24adaa1836c6cf7be19ccdc3e58a9c26a06bfeb695dcd97ac5df61cdb7d30b |
| MIS SHA256 | 9bcff6aba944a7228fc40915eed9d2b78de0d58be8c35f84cdc8e456d86be5e5 |
| LMIS SHA256 | f2a328fdecdc7ff003afbea965433f2161f81d3daf4b8e6998376fdf602d6eef |
| Selected MIS rows | 01Client: 1,193 |
| Selected LMIS rows | Essential: 12; 2Description: 353; 5Receive: 195; 6Issue: 247; 7Consumption: 639 |
| Reach 2026 annual | 1,123; owner confirmed match |
| Reach January-June | 719; owner confirmed match |
| Reach July-December | 404; owner confirmed match |

All 20 listed checks passed, including actual encrypted MIS/LMIS reads,
incorrect MIS password rejection, anonymous/incorrect-login denial, fresh officer
access, source identity for every period, guest denial and session invalidation
after process restart. The owner confirmed the page worked and the existing
dashboard still works. Selected originals and protected copies were unchanged.

The supplied report correctly says referenceInputPair=false: these are different
files from the developer reference pair. Its calculationParity field therefore
remains unestablished automatically. The owner's subsequent confirmation closes
the manual comparison of the three headline Reach values only; no independent
full-table or demographic-breakdown parity is inferred for this second pair.

interactiveTestPassed=true; automatedChecksPassed=true; automatedOnly=false.
nativeServiceAccepted=false; trustedHttpsAccepted=false; phase1Complete=false.
The launcher terminated its own process. This is not a graceful WinSW shutdown,
service-account/ACL, reboot/recovery, clean-install or trusted HTTPS result.

Next plan: ../deployment/SERVICE_HTTPS_TEST_PLAN.md. No architecture change was
made. The separate service operating profile and ACE vendor caveat remain open.
