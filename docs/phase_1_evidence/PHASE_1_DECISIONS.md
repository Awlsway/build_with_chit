# Phase 1 feasibility decisions

## Final owner decision - 26 November 2026

**Phase 1 CLOSED WITH OWNER-APPROVED EXCEPTIONS; Phase 2 may proceed.**
Authoritative local decision: [PHASE_1_CLOSURE.md](PHASE_1_CLOSURE.md).

Owner deferred the clean-install test and explicitly accepted continuing with
the implemented ADO/ACE reader despite its documented Microsoft service-support
limitation. Retain the four layers. This does not select DAO/Node/desktop imports,
grant production approval, waive applicable license terms, or claim Microsoft
endorsement. Clean-install/offline prerequisite verification and unresolved native
timing limits remain visible for later deployment acceptance. Original test
reports and their failed/pending flags are unchanged.

This final decision supersedes the pending-decision and unaccepted-risk wording
in the historical review below. No Phase 2 implementation has started here.

## Pre-closure review (historical)

## Current decision status - 26 November 2026

Phase 1 remains IN PROGRESS. Phase 2 has no proceed decision. This section takes
precedence over historical recommendations and pending-status descriptions below.
Current requirement/evidence map: PHASE_1_PROGRESS.md, current status section.

Prerequisite/support research completed 26 November:
ACCESS_PREREQUISITE_SUPPORT_REVIEW.md. Microsoft documents service/server-side
usage limits; current technical passes do not establish a supported direct ACE
service profile. The 2016 redistributable is out of support; evaluate official
Microsoft 365 Access Runtime rather than promote that legacy installer for new
deployment. Exact package terms/Office compatibility/offline supply and clean
installation remain open. Recommendation: retain four layers, resolve the narrow
reader operating-profile decision before Phase 2. No replacement or risk acceptance
has been selected by the owner; no further native test is requested now.

- Retained architecture: React -> FastAPI -> Python services -> repositories.
- Selected proof candidate: Python 3.11.9 x64, ADO / ACE OLE DB 16.0;
  PyInstaller 6.17.0 and WinSW 2.12.0. This is not final production adoption.
- Protected reads and full selected reference-table/KPI parity passed. Native
  dedicated standard-account reads, trusted HTTPS, negative-user ACL checks,
  graceful stop/start and controlled own-process recovery passed on coexistence PC.
- Fresh recorded reboot result confirms successful service/API/source operation
  after the recorded boot; before-first-interactive-logon checks remain false.
  04 does not explicitly demand that event ordering; our supporting plan added it.
  Preserve the failure and give it an explicit disposition in the final review.
  No gate change or acceptance is made by this reconciliation.
- Selected device-contract fixture evidence meets that selected proof scope;
  neither 03 section 9 nor 04 requires claiming full live-phone acceptance from it.
- Isolated clean-Windows evidence is explicitly required by 04 and still missing.
  The old dashboard must not be removed merely to manufacture a clean target.
- Review driver installation/distribution terms, Office/bitness compatibility,
  offline prerequisite supply and ACE service/server-side operating constraints
  before final technology adoption. Technical passes do not settle vendor support.
- Final proceed/adjust decision remains pending. No architecture substitution,
  additional product feature, test rerun or production action is authorized here.

Developer verification record: 64 Python tests passed before native handoff (see
PERSISTENT_SERVICE_PACKAGE_CHECKS.md); no suite rerun was needed for this doc review.
The owner has no new test action until the remaining roadmap work is prepared.

## Historical investigation and decisions (not current instructions)

25 November 2026. Status: HOLD; no Phase 2 proceed decision.

LATEST OWNER DECISION: approve updating the plan and continuing Phase 1 with
Python ADO / ACE OLE DB 16.0 as a candidate (not final production adoption).
The earlier investigation pause is superseded; see PHASE_1_PROOF.md for ordered
gates. Node helper is not selected. ACE deployment-support caveats remain open.

Current ADO evidence: all six selected tables/fields match reference multisets
(2,128 rows), all three reach periods match, and the ADO API/UI slice displays
885. Current suite: 46 tests pass. Historical helper tests are retained outside
the current command, not counted as ADO acceptance. The isolated Python worker
preserves typed datetime/Decimal/bytes/Unicode/null values over a private pipe.

PyInstaller 6.17.0 one-folder candidate runs locally from a copied independent
directory with Python/Node removed from PATH. HTTP and dedicated client-trusted
TLS smoke checks pass; source reading works and restart clears sessions. No OS
trust/service changes occurred. Package excludes databases, accounts, passwords,
keys/certificates and Node. Exact file identities: PROOF_PACKAGE_MANIFEST.json.

Owner clarified the spare PC already has the existing dashboard. DESKTOP-D0MOCER
passed all seven preflight checks in the owner-shared report, ACE 16.0.5320.1000.
This is coexistence evidence, not clean-install evidence. The subsequent owner-
supplied interactive report passes all 20 checks, encrypted reads, visual checks,
source immutability and old-dashboard coexistence. The owner confirms headline
Reach values 1,123 / 719 / 404 match. See SPARE_PC_INTERACTIVE_REVIEW.md.
The subsequent HTTPS owner report passes functionality/browser checks, but cleanup
was declined by the owner; see SPARE_PC_HTTPS_REVIEW.md. The next package removes
that exact trust entry and runs a temporary WinSW standard-account read probe.
See deployment/SERVICE_HTTPS_TEST_PLAN.md and SERVICE_ACCOUNT_PACKAGE_CHECKS.md.
No native WinSW/reboot/recovery acceptance is claimed from developer tests. The
ACE support operating profile remains unresolved. Phase 1 is not complete.

HISTORICAL INVESTIGATION PAUSE (superseded by the latest owner decision above):
no architecture decision until Access investigation
steps 1–3 are shared. See ACCESS_READER_INVESTIGATION.md and the 25-case
ACCESS_CONTROLLED_TEST_RESULTS.json. Python ADO/OLE DB and DAO successfully read
the encrypted copy; the earlier Node-helper recommendation is not a decision to
adopt it. Step 4 is deferred. Only investigation tools/documents were changed;
no new method has been integrated into the application.

## Access adapter and service operation (critical, unresolved)

Observed: Python 3.11.9 x64 / pyodbc 5.3.0 detects ACE. Installed ACEODBC.DLL
file/product version: 16.0.19127.20800. The five selected LMIS tables read with
unchanged hash. Protected MY6 ODBC fails (password rejection and registry-key
diagnostics), while the existing Node mdb-reader accepts the same credential on
the same copied bytes. This does not yet identify a root cause. No source or
copy was decrypted, repaired, re-encrypted or otherwise rewritten.

An OLE DB diagnostic script was prepared but Windows refused its execution with
AuthorizationManager/UnauthorizedAccess. It has NOT established OLE DB success
or failure. No registry changes or Office reinstallation were attempted.

Operator-run ODBC diagnostic completed outside the restricted command session:
the same MY6 failure persists for default and Admin UID with SQLSTATE 42000;
registry-key diagnostics disappear. LMY6 still succeeds and hashes are unchanged.
The credential tested was taken from existing application code, not freshly
confirmed by the owner. Verify the actual MIS password locally before concluding
that the file/driver encryption combination is incompatible. Driver password
rejection alone does not prove that the owner's password is incorrect.

Owner subsequently entered the actual password through the hidden local prompt.
ACCESS_PAIR_ATTEMPT.json still records SQLSTATE 42000/password rejection with no
registry error. Password entry is no longer the missing step. Native connection/
encryption compatibility needs investigation; do not ask for the password in chat
or decrypt/change the protected source to force a pass.

Further default-PowerShell .NET OLE DB diagnostic (using the old application
credential, not the owner's transient input) reached connection.Open with
Microsoft.ACE.OLEDB.16.0 but failed as 'Could not find installable ISAM'. No data
was read. Earlier OLEDB_DIAGNOSTIC.json records preliminary ArgumentException
failures; those must not be mistaken for completed provider connection tests.
There is still no working OLE DB fallback and no provider/runtime reinstall.

Next independent evidence: whether the exact protected private MY6 copy opens
read-only in Microsoft Access with the same owner-entered password. An Access
success would distinguish the file/password from the failing external-driver
connection. Do not assume the password is wrong from the ODBC error alone.

A header-metadata diagnostic also failed to establish a successful Python pair
read. The parser's reported header value differs from the application's supplied
password, but it is NOT assumed to be the actual credential for the current
encryption scheme. No password is printed or saved by that diagnostic. This
observation does not establish incorrect owner credentials or a root cause.

Microsoft's runtime documentation states that ACE is not intended for system
service/server-side use under a system account, concurrent user identities, or
highly reentrant stateless applications. This is a deployment-support constraint,
distinct from the current password failure. An interactive successful read would
not resolve it. Review before committing to ACE under WinSW/LocalService.

Primary references consulted:

- https://support.microsoft.com/en-us/access/download-and-install-microsoft-365-access-runtime
  (Details / Additional Information: intended usage and supported scenarios;
  x86/x64 and Office compatibility; distribution terms need chosen installer review).
- https://github.com/mkleehammer/pyodbc/wiki/Connecting-to-Microsoft-Access
  (driver bitness, DSN-less connection and registry diagnostic guidance).

Options for a reviewed decision: establish a suitable supported adapter/profile;
evaluate a narrowly isolated read-only helper using the existing working parser;
or revise the loading architecture. A Node helper would retain a Node runtime
dependency, so it must not be presented as an already-approved pure-Python
replacement. Moving back to PostgreSQL or decrypting source files is not selected.
No alternative has been silently installed or made the application's data source.

## Subsequent alternative-reader experiment (not final adoption)

The owner confirmed the exact MY6 copy opens read-only in Access. Further ODBC
variants still fail. A separate bundled mdb-reader 3.2.0 helper now reads both
copies with unchanged hashes behind the Python repository boundary. Selected
three-period parity and browser/API results pass; the card visibly rendered 885
with an experimental-reader banner. This does not prove pure-Python Access reads.

Explicit opt-in only: PROOF_ACCESS_ADAPTER=node-helper-experiment. Default remains
pyodbc; there is no automatic fallback. The helper owns no HTTP/auth/calculation
logic, accepts credentials over stdin, returns six required MIS fields internally
and only uses Node built-ins as external imports. The bundled runtime does not
import D:\LAN. Development build/baseline tools still read that reference.

Tradeoff: a second runtime (Node 22.18.0) plus child-process lifecycle/version
management. Prototype limits: 30-second timeout, 256 MiB V8 heap, 64 MiB per input
file and 32 MiB JSON result. These are bounds, not measured office capacity.
Native service/TLS/recovery/offline proof remains pending. Build manifest records
nine bundled packages; @nodable/entities and xml-naming had no separate license
files. Resolve required notices before creating a distributable candidate.

Recommendation for review: continue native feasibility with this marked helper
candidate. Final adoption requires the native proof and recorded architecture
decision; Phase 2 remains on hold. No original database/driver/service was changed.

## Dependencies and evidence

Bcrypt 5.0.0 was installed successfully by the owner using the supplied launcher.
The previously skipped browser-security test module now executes and passes.
See VERIFICATION_RESULT.json for the latest exact test result.

Frontend build uses read-only reference tooling at exact versions recorded in
frontend/package.json. Independent npm installation/lockfile and clean Python
dependency resolution remain pending. This development bootstrap is not an
offline release package. Git initialization is denied by the current session.

## Scope decisions already applied

The retained card omits target/achievement display with an explicit unavailable
label; targets are outside this selected proof. Parity compares KPI identity,
name/category, value and demographic breakdown, excluding target-derived fields.
No invented zero target or achievement is returned. Full-view/API equivalence
belongs to later phases. Arial is a temporary offline proof fallback, not a
final font/appearance decision. This proof extracts the desktop card; full
responsive/mobile-view preservation is not yet visually accepted.

Device proof covers separate SQLite credential/status reads and v1 response
contracts only. No ingestion, pairing, certificate trust/expiry, renewal, device
listener or real-phone acceptance is established. Test-injected IDs/clock/state
are not deployment configuration or successful unfinished product responses.
