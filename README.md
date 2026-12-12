# LAN Dashboard Rebuild

**Current Status:** Phase 9 Complete and Accepted  
**Last Updated:** December 11, 2026  
**Production Status:** Ready for Deployment

---

## Project Status

**Completed Phases:**
- ✅ Phase 1: Foundation and Proof of Concept (November 26, 2026)
- ✅ Phase 2: Shared Foundations (November 26, 2026)
- ✅ Phase 3: Identity and Authorization (November 26, 2026)
- ✅ Phase 4: MIS/LMIS Data Access (January 25, 2026)
- ✅ Phase 5: Business Logic and KPIs (December 3, 2026)
- ✅ Phase 9: Backup and Restore System (December 11, 2026) ⭐ **LATEST**

**Current Phase:** Phase 9 accepted and production-ready

---

## Phase 9 Acceptance

**Acceptance Date:** December 11, 2026  
**Decision:** ACCEPTED  
**Documentation:** [docs/PHASE_9_ACCEPTANCE.md](docs/PHASE_9_ACCEPTANCE.md)

**What Was Delivered:**
- Backup password configuration with DPAPI encryption
- Manual and scheduled backup operations
- Encrypted backup archives (AES-256)
- Backup catalog tracking
- Archive validation and restore script
- Complete audit logging

**UAT Results:** 4 of 5 tests passed (1 deferred for extended time testing)  
**Bugs Fixed:** 9 critical bugs identified and resolved during UAT  
**Production Status:** ✅ Ready

---

## Historical Phase 1 Information

Progress: [docs/PHASE_1_PROGRESS.md](docs/PHASE_1_PROGRESS.md).
Proof contract: [docs/PHASE_1_PROOF.md](docs/PHASE_1_PROOF.md).

Phase 1 status (26 November): **Phase 1 closed with owner-approved exceptions.**
Owner deferred the clean-installation test and accepted continuing development 
with the tested ADO/ACE reader's documented service-support limitation.
Decision: [docs/PHASE_1_CLOSURE.md](docs/PHASE_1_CLOSURE.md).

All implementation is in D:\LAN2. D:\LAN is read-only reference material.
This is a partial technical proof, not a replacement release or installer.

## Development verification

From D:\LAN2:

```powershell
.\.venv\Scripts\python.exe -m pytest -c backend\pytest.ini backend\tests -q
node tools\build-frontend.mjs
```

The frontend bootstrap reads existing reference node_modules without changing
them. frontend/package.json records the actual versions used; an independent
clean npm installation/lockfile remains pending. Python development currently
borrows system packages through .venv; requirements.txt records direct pins.

## Run after prerequisites are resolved

1. Install backend/requirements.txt (Install-Proof-Dependencies.bat is supplied).
2. Create a fresh account using `.\.venv\Scripts\python.exe tools\create-account.py`.
3. Set PROOF_MIS_PATH and PROOF_LMIS_PATH to private protected copies, plus
   PROOF_MIS_PASSWORD and optional PROOF_LMIS_PASSWORD in the process environment.
   Never commit passwords or place them in a service command line.
   Default adapter is ado-ace16-candidate. PROOF_INPUT_ROOT may identify an
   explicitly isolated protected-copy folder (default .private/inputs).
4. Run `deployment\start-proof.ps1`, then open http://127.0.0.1:8454.
   It binds only loopback. Optional Certificate/PrivateKey parameters enable TLS;
   trusted HTTPS/service acceptance is a separate native proof.

Login remains available when source reading fails, with an explicit source error.
Bcrypt and the current Python ADO reader are verified locally. ODBC failure is
retained as diagnostic history; no Node helper is used by the application.

To reproduce the ADO proof: run
`.\.venv\Scripts\python.exe tools\browser-smoke-server.py --ado-candidate`.
This test launcher creates a fresh synthetic account (synthetic-ui-check /
Phase1-Synthetic-Only), reads private protected copies, binds loopback 8454 only,
and reads the reference application's credential in memory. It is development
tooling, not an installer or production password/configuration mechanism.
The ADO candidate is the default for Phase 1, not final production adoption.
The earlier helper files are inactive historical experiments. A developer frozen
package and local TLS smoke proof exist; clean-target/native service acceptance
and the supported ACE service operating profile remain pending.

## Build and native handoff

Build tooling pins: backend/requirements-build.txt. Build frozen runtime with
deployment/build-proof.ps1. Test it using tools/smoke-frozen-proof.py (optional
--tls after deployment/new-local-proof-tls.ps1). These are developer-machine
checks; local certificate trust is scoped to the test client, not Windows/browser.

The spare PC DESKTOP-D0MOCER already has the existing dashboard; its owner-shared
preflight passed all seven checks. Keep the old dashboard installed. Transfer
dist/KscPhase1-DashboardTest.zip, extract into a NEW isolated folder and run
Run-Dashboard-Test.bat. It reruns preflight, lets the owner select the databases,
creates protected copies and fresh test accounts, checks the API and opens the
retained card. Share reports/INTERACTIVE_TEST_RESULT.json. Full instructions:
deployment/DASHBOARD_TEST_README.md. No data/credentials/certificates ship in the
ZIP. No services, drivers, firewall rules or trust-store settings are changed.
This is coexistence testing; clean-target and service/HTTPS evidence remain pending.

Current owner result: DESKTOP-D0MOCER passed the interactive test; all three Reach
headline values match the old dashboard. See docs/SPARE_PC_INTERACTIVE_REVIEW.md.
Standalone HTTPS functionality and exact certificate cleanup passed. R2 service-
account encrypted reading passed, followed by successful cleanup after Windows
restart. The persistent service package subsequently passed native installation,
HTTPS, ACL, stop/start and controlled recovery on DESKTOP-D0MOCER. Its reboot
reports demonstrate source/API operation; the added before-first-logon condition
remains false. Keep existing reports and installed proof resources while the
remaining Phase 1 work is reviewed. No further owner test is requested now.
See docs/PHASE_1_PROGRESS.md for the bounded completion sequence. No original
dashboard is uninstalled; clean-target and final acceptance remain pending.

No device listener is started by the browser app. Selected device tests run a
separate ASGI app with isolated SQLite and synthetic fixtures; pairing, upload,
renewal and certificate validation are not implemented in this proof.
