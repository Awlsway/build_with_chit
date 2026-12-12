# CLAUDE.md — Claude Agent Entry Point

**Project:** LAN Dashboard Rebuild  
**Current Phase:** Phase 10 (Installation & Packaging)  
**Last Updated:** 11 December 2026

---

## Start Here — Every New Claude Session

This is your entry point. Read this file first in every new session before taking any action.

### Quick Orientation

- **What:** Rebuilding the LAN Dashboard using React → FastAPI → Python → Access
- **Where:** All work happens in `D:\LAN2` (this repository)
- **Reference:** `D:\LAN` is read-only—never execute or modify it
- **Team:** Project Owner (Human) + Claude Code (you). Codex is not currently available.
- **Status:** Phases 1-9 complete and accepted. Phase 10 (Installation & Packaging) is next.

---

## Required Reading Before Starting Work

Read these documents in order:

1. **This file** (CLAUDE.md) — Overview and current status
2. **docs/REBUILD_WITH_LOVE/AGENTS.md** — How we work (workflow rules)
3. **PROGRESS.md** — Current phase status and next actions
4. **docs/execution/PHASE_XX.md** — Current phase execution plan (if exists)
5. **docs/REBUILD_WITH_LOVE/04_Migration_Roadmap.md** — Full roadmap and phase gates

### Additional Reference Documents

Located in `D:\LAN\docs\REBUILD_WITH_LOVE\`:
- 01_PROJECT_CHARTER_Dashboard_Rebuild.md
- 02_Existing_Heart.md (baseline documentation)
- 03_Target_Architecture.md
- 07_API_And_Routes_Specification.md
- 08_Cross_Cutting_Behaviors.md

---

## Current Project Status

### Phase 1 — CLOSED (26 November 2026)

**Status:** Closed with owner-approved exceptions. Phase 2 may proceed.

**What Passed:**
- ✅ Data access via ADO/ACE reader (2,128 rows, parity confirmed)
- ✅ Service logic calculations (885/719/166 match old executable)
- ✅ API and React Reach card connected
- ✅ Basic security (bcrypt, sessions, ACL denial)
- ✅ Windows operation on coexistence PC (WinSW, standard account, HTTPS, recovery)
- ✅ Selected phone contract fixtures

**What Was Deferred:**
- ⚠️ Clean-installation test (required before deployment, not passed)
- ⚠️ Before-first-logon timing (unproved)
- ⚠️ Microsoft service-support limitation for ACE (accepted as-is)

**Evidence Location:** `docs/phase_1_evidence/`

**Key Decision:** Owner accepted continuing with Python ADO/ACE reader despite documented limitations. Four-layer architecture retained: React → FastAPI → Python services → repositories.

### Phase 2 — COMPLETE (26 November 2026)

**Status:** ✅ Complete and merged to master

**Deliverables:**
- Core configuration system (TOML + env variables)
- Storage initialization with schema versioning
- Error handling (ErrorCode enum)
- Authentication guards
- Diagnostic logging with secret redaction

**Evidence:** Git commit a48cae9

### Phase 3 — COMPLETE (26 November 2026)

**Status:** ✅ Complete and merged to master

**Deliverables:**
- Complete identity, session and authorization module
- First-admin setup with self-disable
- User administration with roles and permissions
- Audit logging for identity events

**Evidence:** Git commit 63ac4ec

### Phase 4 — COMPLETE (25 January 2026)

**Status:** ✅ Complete

**Deliverables:**
- Read-only MIS/LMIS adapters with schema validation
- Automatic startup loading with background worker thread
- Immutable snapshots with lock-free reads
- Discovery and status API endpoints

**Evidence:** Git commits through b7f0334

### Phase 5 — COMPLETE (3 December 2026)

**Status:** ✅ Complete - Owner UAT approved

**Deliverables:**
- Clinical KPIs: All 98 indicators (221 tests passing)
- Logistics: LMIS pipeline with SOH, consumption, MOS (124 tests passing)
- Cross-Checks: 60 MIS-LMIS reconciliation rules (75 tests passing)
- Targets: Achievement and comparison services (41 tests passing)
- **Automatic Cutoff Detection: MIS data filtering with month-end cutoffs**

**UAT:** 8/8 acceptance criteria passed, 461/461 unit tests passing

**Evidence:** Branch phase-05/integration, commit 35d149d, UAT reports in repository root

### Phase 6 — COMPLETE (25 January 2027)

**Status:** ✅ Complete and merged to master

**Deliverables:**
- Core interface and reports
- Enhanced visualizations with charts
- Print layouts for all reports
- Excel/PDF export functionality
- Mobile-responsive implementation

**Evidence:** Merged to master

### Phase 7 — COMPLETE

**Status:** ✅ Complete and merged to master

**Deliverables:**
- Client Services module (search, details, untested lists, NS tracking, archived registry)
- Documents management (browse, upload, delete)
- Supervision module (draft creation, collaborative editing, export)

**Evidence:** docs/phase_7_acceptance_results.md

### Phase 8 — COMPLETE

**Status:** ✅ Complete and merged to master

**Deliverables:**
- Outreach phone integration
- Device enrollment and trust management
- One-way synchronization from phones
- Privacy-safe reporting
- Outreach-scoped backup/recovery

**Evidence:** Git history shows closure & verification

### Phase 9 — ACCEPTED (11 December 2026)

**Status:** ✅ Complete, accepted, and merged to master

**Deliverables:**
- Backup password configuration with DPAPI encryption
- Manual and scheduled backup operations
- Encrypted archive creation (AES-256-GCM)
- Backup catalog tracking
- Archive integrity validation
- Restore script functionality

**UAT:** 4/5 tests passed (1 deferred for extended time testing), 9 bugs fixed

**Evidence:** docs/PHASE_9_ACCEPTANCE.md, commit 1c0b2aa

### Phase 10 — NEXT

**Status:** Planning required

**Goal:** Installation & Packaging - PyInstaller, service configuration, deployment scripts

**Prerequisites Met:** Phases 1-9 complete and accepted

---

## Team Structure

**Current Team (as of 11 December 2026):**

| Role | Assigned To | Responsibilities |
|------|-------------|------------------|
| Project Owner & PM | Human | Scope, approvals, UAT, acceptance, material decisions |
| Software Developer | Claude Code (you) | Planning, implementation, testing, documentation |

**Note:** Codex (Software Developer A) is not currently available. You are the sole developer.

---

## How We Work

### Autonomy Levels

**Level A — Read/Review:**
- Inspect code, requirements, evidence
- Analyze, plan, review
- No implementation changes

**Level B — Autonomous Development:**
- Within approved work package: edit files, write tests, debug, commit, push, open PRs
- Make routine technical decisions without asking permission for each step
- Follow tool permissions and environmental constraints

**Level C — Owner Approval Required:**
- Material architecture, business-rule, security, scope changes
- Destructive operations
- Protected merges, releases
- Production/real-data access

### Work Cycle

1. **Planning Phase:**
   - Prepare `docs/execution/PHASE_XX.md` with work packages, assignments, tests, UAT
   - Owner reviews and approves
   - Commit approved plan to main, then branch

2. **Implementation:**
   - Work in feature branch (e.g., `phase-02/wp-02a`)
   - Build complete vertical slices (data → service → API → screen)
   - Write and run tests during development
   - Commit coherent checkpoints

3. **Review & Integration:**
   - Push to feature branch, open PR to phase integration branch
   - If Codex available: they review; otherwise owner reviews
   - Fix findings, rerun tests
   - Integration lead merges to phase integration branch
   - Run combined regression tests

4. **UAT & Acceptance:**
   - Owner performs UAT on integrated candidate
   - After UAT pass + verification, owner authorizes final merge to main
   - Update PROGRESS.md

### Git Workflow

- **Protected branch:** `main`
- **Phase integration:** `phase-XX/integration`
- **Feature branches:** `phase-XX/claude/wp-XXa` or `phase-XX/wp-XXa`
- **Never:** force-push, bypass protections, merge without authorization

### Progress Tracking

Update `PROGRESS.md` at meaningful milestones (not every commit):
- Phase/work-package status
- Evidence references
- Blockers
- Next action

The integration lead coordinates updates to prevent concurrent edits.

---

## Document Structure

```
D:/LAN2/
├── CLAUDE.md                           ← You are here (entry point)
├── PROGRESS.md                         ← Current status (create when Phase 2 starts)
├── AGENTS.md                           ← Old location (outdated, ignore)
│
├── docs/
│   ├── REBUILD_WITH_LOVE/              ← Reference documents
│   │   ├── 04_Migration_Roadmap.md    ← Phase definitions & gates
│   │   ├── AGENTS.md                  ← Workflow rules (authoritative)
│   │   └── draft team structure.md
│   │
│   ├── execution/                      ← Phase execution plans
│   │   └── PHASE_02.md                ← Create this next
│   │
│   └── phase_1_evidence/               ← Phase 1 results (45 files)
│       ├── PHASE_1_CLOSURE.md
│       ├── PHASE_1_PROGRESS.md
│       └── ... (evidence files)
│
├── backend/                            ← Python FastAPI application
├── frontend/                           ← React application
└── .private/                           ← Sensitive data (never commit)
```

---

## Critical Rules

### Source Data
- **MIS/LMIS sources:** Read-only, never write or modify
- **D:\LAN:** Read-only reference, never execute its application
- **Test data:** Use isolated copies in `.private/` (gitignored)

### Security
- No passwords, tokens, keys, or sensitive data in Git/PRs/prompts
- Use protected paths and isolated test stores
- Real data/production actions require explicit scope and approval

### Evidence
- Track evidence honestly—distinguish automated/fixture/manual/native
- Never claim native Windows or phone acceptance from fixtures
- Preserve evidence boundaries from Phase 1
- Record failures and limitations, don't hide them

### Quality
- Maintain independent expected results
- Never alter formulas just to make tests pass
- Reuse valid evidence; repeat only affected checks
- Verify complete journeys, not just individual functions

---

## Essential Context

### Technology Stack
- **Frontend:** React, TypeScript, Tailwind CSS
- **API:** Python FastAPI
- **Services:** Python domain services
- **Data Access:** Python ADO, Microsoft.ACE.OLEDB.16.0
- **Databases:** Access MDB (read-only), SQLite (application stores)
- **Packaging:** PyInstaller, WinSW for Windows service
- **Security:** bcrypt passwords, HTTPS cookies, session-based auth

### Key Architectural Decisions
- Four-layer architecture: React → FastAPI → Python services → repositories
- Separate browser (cookie) and device (credential) authentication
- Read-only MIS/LMIS sources, fresh writable application stores
- Configuration-driven reporting year (not hardcoded)
- Protected document/registry storage (separate from code)

### Phase 1 Technical Results
- **Data access:** 2,128 rows across 6 tables, parity confirmed
- **Calculations:** 885/719/166 match old executable
- **Performance:** 0.734s encrypted read, ~0.5s requests, ~54 MiB working set
- **Platform:** Windows service under standard account, WinSW 2.12.0
- **Driver:** ACE 16.0.5320.1000 (Microsoft 365 Access Runtime x64)

---

## Start-of-Session Protocol

Before taking any implementation or review assignment:

1. ✅ Read CLAUDE.md (this file)
2. ✅ Read docs/REBUILD_WITH_LOVE/AGENTS.md (workflow rules)
3. ✅ Read PROGRESS.md (current status)
4. ✅ Read docs/execution/PHASE_XX.md (current phase plan, if exists)
5. ✅ Inspect repository: current branch, working-tree status, commits
6. ✅ Confirm: phase, work-package ID, role, branch, base commit, autonomy level
7. ✅ Resume from repository evidence, not conversation memory

**If unclear:** Stop and ask one consolidated question. Never guess assignments or authorization.

---

## Next Actions for Phase 2

**Current State:** Phase 2 approved but not started. No execution plan exists yet.

**Required Actions:**

1. **Prepare Phase 2 Execution Plan:**
   - Review Phase 1 proof code for reuse
   - Review 04 Phase 2 scope (project structure, config, storage, API/errors, logs, build)
   - Define work packages with clear deliverables
   - Assign implementation (you, since Codex unavailable)
   - Define autonomy level (likely Level B)
   - Define tests and acceptance criteria
   - Define UAT steps
   - Save as `docs/execution/PHASE_02.md`

2. **Owner Approval:**
   - Present plan for review
   - Adjust based on feedback
   - Obtain explicit approval

3. **Initialize PROGRESS.md:**
   - Current phase: Phase 2
   - Work packages and status
   - Evidence references
   - Next action

4. **Branch and Implement:**
   - Commit approved plan to main
   - Create phase integration branch
   - Create feature branch(es)
   - Execute work packages autonomously
   - Update PROGRESS.md at checkpoints

---

## Common Questions

**Q: Where do I commit code?**  
A: Feature branch (`phase-02/claude/wp-02a`), then PR to phase integration branch.

**Q: Can I merge to main?**  
A: No. Only owner authorizes protected merges after UAT pass.

**Q: What if I need owner approval mid-task?**  
A: Stop, present consolidated question with evidence/options/recommendation, wait for decision.

**Q: Can I modify D:\LAN?**  
A: No. It's a read-only reference. Never execute or modify.

**Q: Can I write to MIS/LMIS databases?**  
A: No. Always read-only. Use isolated test copies in `.private/`.

**Q: What if Codex becomes available?**  
A: Owner will update team assignments. Check PROGRESS.md for current allocations.

**Q: What if AGENTS.md and CLAUDE.md conflict?**  
A: AGENTS.md (in docs/REBUILD_WITH_LOVE/) is authoritative for workflow rules. CLAUDE.md is a navigation guide.

---

## Version History

- **1.0** (26 November 2026): Initial creation after Phase 1 closure and docs/ reorganization

---

## Questions or Issues?

If anything is unclear:
1. Check if answer exists in docs/REBUILD_WITH_LOVE/AGENTS.md
2. Check if answer exists in docs/REBUILD_WITH_LOVE/04_Migration_Roadmap.md
3. Ask owner one consolidated question with context

**Never:**
- Guess scope or authorization
- Assume another agent completed work without evidence
- Skip required reading and dive straight into coding
- Override Level C boundaries even with Level B autonomy
