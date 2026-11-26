# Phase 3 Execution Plan - Identity, Session and Permission Management

**Version:** 1.1 (Revised Draft for Owner Approval)  
**Phase:** 3 of 12  
**Prepared By:** Claude Code  
**Date:** 26 November 2026  
**Status:** DRAFT — Awaiting owner approval (Revised to address conflicts)

---

## 1. Phase Objective and Scope

### Goal
Establish complete identity, session and authorization module that later features use to identify people and control their actions. Build on Phase 2's shared configuration, storage, API/error conventions and security boundaries.

### In Scope
- **Access matrix** for relevant journeys and endpoints (04 requirement)
- Complete session lifecycle management
- Role and permission system
- **Resolution of BEH-03/04/05** (08 findings - required before implementation)
- User administration (admin-managed)
- **First-admin setup** (one-time initialization, disabled after use)
- Login/logout flows with documented exemptions
- Session timeout and renewal
- Permission cache and invalidation
- Audit logging for identity events
- Browser-based authentication (same-origin cookies)

### Out of Scope (Later Phases or Never)
- Device API authentication (separate /api/v1 paths - Phase 7)
- JWT tokens (browser uses cookies, Phase 1 decision preserved)
- Persistent browser sessions (memory sessions cleared on restart, Phase 2 decision)
- Multi-factor authentication (future enhancement if needed)
- Self-service registration (admin creates accounts only)
- Importing demo identities (use fresh application accounts per 04)

### Success Criteria
Phase 3 is complete when:
1. Access matrix documented and implemented
2. BEH-03/04/05 findings resolved and tested
3. Complete session lifecycle implemented and tested
4. Role/permission system works with documented policies
5. First-admin setup works and disables itself
6. User administration endpoints functional (admin-only)
7. Audit logging captures identity events
8. Owner UAT confirms ready for Phase 4
9. Phase 2 behavior preserved where not explicitly changed

---

## 2. Prerequisites and Dependencies

### Phase 2 Completion
✅ **Met:** Phase 2 merged to master on 26 November 2026

**Available from Phase 2:**
- Configuration system (TOML + env)
- Storage with schema versioning
- Authentication guards (get_current_user, require_clinical_access)
- Error handling (ErrorCode enum)
- Diagnostic logging with secret redaction
- 86 tests passing

### Reference Documents
- ✅ 04_Migration_Roadmap.md Phase 3 section
- ✅ 03_Target_Architecture.md (identity layer, section 6)
- ✅ 02_Existing_Heart.md (baseline journeys)
- ✅ 07_API_And_Routes_Specification.md (identity endpoints)
- ✅ 08_Cross_Cutting_Behaviors.md (BEH-03/04/05/09/12 findings)

### Required Decisions Before Implementation (Per 04)

**Must be resolved and documented before WP-03A begins:**

1. **BEH-03:** Disabled account session handling
   - Immediate invalidation or grace period?
   - What error code/message?

2. **BEH-04:** Multiple role combination
   - Union of permissions or most restrictive?
   - Single role per user or multiple roles allowed?

3. **BEH-05:** Permission vs legacy role guard conflict
   - Which takes precedence?
   - Migration strategy for Phase 1 role checks?

4. **Access matrix:** Document intended access for:
   - Setup/login exemptions (unauthenticated routes)
   - User administration endpoints (admin-only)
   - Clinical data endpoints (admin/officer only preserved)
   - Audit log queries (admin-only)

5. **Session policies:**
   - Concurrent sessions: One per user or multiple?
   - Renewal strategy: Every request or throttled?
   - Timeout configuration

6. **First-admin setup:**
   - How is it triggered? (empty database, special env var, command)
   - What credentials? (prompt, env var, config file)
   - How is it disabled after use?

---

## 3. Work Packages and Implementation Plan

### Work Package Breakdown

| WP ID | Component | Scope | Estimated Effort |
|-------|-----------|-------|------------------|
| WP-03A | Decisions and Access Matrix | Resolve BEH-03/04/05, document access matrix, exemptions | 2-3 days |
| WP-03B | First-Admin Setup | One-time initialization, disable after use, bootstrap testing | 2-3 days |
| WP-03C | Session Management | Lifecycle, timeout, renewal (defer BEH-03 to WP-03E) | 2-3 days |
| WP-03D | User Administration | CRUD, role assignment, account activation/deactivation | 2-3 days |
| WP-03E | Role and Permission System + BEH | Permissions, BEH-03/04/05 implementation | 3-4 days |
| WP-03F | Audit Logging | Identity events, admin actions, BEH events | 2-3 days |
| WP-03G | Integration and Testing | Full flows, BEH verification, regression | 2-3 days |
| WP-03H | UAT Preparation | Documentation, UAT guide, handoff to Phase 4 | 1-2 days |

**Total Estimated Duration:** 16-24 days (single developer, sequential work)

### Implementation Order and Dependencies

```
WP-03A (Decisions & Matrix) → Must complete before implementation
    ↓
WP-03B (First-Admin) → Need admin user to test everything
    ↓
WP-03C (Session) → Session lifecycle (BEH-03 deferred)
    ↓
WP-03D (User Admin) → Can now create/disable users
    ↓
WP-03E (Permissions + BEH) → Now can implement BEH-03/04/05
    ↓
WP-03F (Audit) → Log complete flows
    ↓
WP-03G (Integration) → Full BEH verification with all components
    ↓
WP-03H (UAT) → Final verification
```

**Key Dependencies:**
- First-admin (WP-03B) needed before any authenticated testing
- User admin (WP-03D) needed before BEH-03 (disabled accounts) can be implemented
- BEH-03/04/05 implementation (WP-03E) requires user admin to be complete

---

## 4. Work Package Details

### WP-03A: Decisions and Access Matrix (NEW)

**Implementer:** Claude Code (proposes) + Owner (decides)  
**Reviewer:** Owner  
**Autonomy:** Level C (requires owner approval for each decision)  
**Branch:** `phase-03/claude/wp-03a`

**Scope:**
- Resolve BEH-03/04/05 findings with owner
- Document access matrix for all Phase 3 endpoints
- Document setup/login exemptions
- Document session policies
- Define first-admin setup approach
- Create decision record document

**Deliverables:**
- `docs/PHASE_03_DECISIONS.md` - All BEH and policy decisions
- `docs/PHASE_03_ACCESS_MATRIX.md` - Endpoint access rules
- Decision on session storage (memory vs Redis)
- Decision on concurrent sessions
- Decision on password policy
- Decision on user deletion approach
- Decision on audit retention

**Acceptance Criteria:**
- BEH-03/04/05 explicitly resolved and documented
- Access matrix covers all endpoints
- Setup/login exemptions documented
- Session policies defined
- First-admin approach defined
- Owner has approved all decisions
- Decision documents committed to docs/ (no new directory needed)

**Key Decisions Required:**
1. BEH-03: Disabled account session handling
2. BEH-04: Multiple role combination rules
3. BEH-05: Permission vs legacy guard precedence
4. Session storage: Memory or Redis option?
5. Concurrent sessions: One per user or multiple?
6. Password policy: Rules and enforcement level
7. User deletion: Hard delete or soft delete?
8. Audit retention: Duration policy
9. First-admin: Setup trigger and credential method

---

### WP-03B: First-Admin Setup

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B (autonomous within approved WP-03A decisions)  
**Branch:** `phase-03/claude/wp-03b`  
**Depends On:** WP-03A complete and approved

**Scope:**
- Implement first-admin setup per WP-03A decision
- One-time initialization (triggered per WP-03A approach)
- Credential handling per WP-03A decision
- Disable mechanism after successful initialization
- Security checks (cannot re-initialize)
- Bootstrap admin account for testing

**Deliverables:**
- `/api/setup/first-admin` endpoint OR command-line tool (per WP-03A)
- First-admin setup logic (one-time use)
- First-admin disable mechanism
- Configuration/state to track initialization
- Tests for setup, disable, re-initialization prevention
- Bootstrap admin for all subsequent WP testing

**Acceptance Criteria:**
- First-admin setup works per WP-03A approach
- Creates first admin account successfully
- Becomes unavailable after first use
- Cannot be re-initialized (security test)
- Clear error if attempted after initialization
- Provides admin account for WP-03C+ testing
- Tests verify one-time use and disable

**Why First:**
- All subsequent WPs need an admin user for testing
- Cannot test authenticated endpoints without first-admin
- Establishes baseline for user administration testing

---

### WP-03C: Session Management Extensions

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B (autonomous within approved WP-03A decisions)  
**Branch:** `phase-03/claude/wp-03c`  
**Depends On:** WP-03A, WP-03B

**Scope:**
- **Extend** Phase 2 session implementation (NOT rewrite)
- Add session renewal per WP-03A decision
- Add logout endpoint (session destruction)
- Add admin session revocation endpoint
- Concurrent session handling per WP-03A decision (if multiple allowed)
- **Preserve** existing session validation from Phase 2 guards
- **Note:** BEH-03 (disabled account session handling) deferred to WP-03E

**What Phase 2 Already Has:**
- Session creation (main_v2.py login endpoint)
- Session validation (guards.py get_current_user)
- Expiration checking (time.monotonic() + 900)
- Scheme validation (http/https)
- 15-minute TTL

**What Phase 3 Adds:**
- Session renewal logic (extend expiration on activity)
- POST /api/logout endpoint
- POST /api/admin/sessions/{session_id}/revoke endpoint
- Concurrent session tracking (if WP-03A allows multiple)
- Session storage abstraction (if WP-03A chooses Redis)
  - **Note:** Redis choice requires adding `redis` to requirements.txt
  - **Note:** Redis must be installed and configured separately

**Deliverables:**
- Session renewal logic in existing guards OR new session manager
- `/api/logout` endpoint
- `/api/admin/sessions/{session_id}/revoke` endpoint (admin list for revocation)
- Session list/query for admin (if needed for revocation)
- Configuration for renewal policy per WP-03A
- If Redis chosen: redis dependency, connection config, abstraction layer
- Tests for renewal, logout, revocation

**Acceptance Criteria:**
- Phase 2 session validation **still works** (no breaking changes)
- Renewal works per WP-03A decision
- Logout destroys session
- Admin can list and revoke sessions
- 15-minute default TTL preserved
- Tests verify new functionality without breaking Phase 2
- **BEH-03 explicitly deferred** (need user admin from WP-03D)

**Migration Strategy:**
- Keep Phase 2 `app.state.sessions` dict
- Add renewal to existing validation in guards
- Add new endpoints only (no refactoring of existing code)
- If Redis chosen in WP-03A, create abstraction layer

---

### WP-03D: User Administration API

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B (autonomous within approved WP-03A decisions)  
**Branch:** `phase-03/claude/wp-03d`  
**Depends On:** WP-03A, WP-03B, WP-03C

**Scope:**
- **Wrap** existing Accounts class with API endpoints (NOT rewrite)
- Add account activation/deactivation
- Add role assignment API
- Add password change API per WP-03A policy
- Add user listing and search
- Admin-only access controls per access matrix

**What Phase 2 Already Has:**
- `Accounts` class with create() and verify()
- `users` table with username, hash, role
- Schema versioning via init_accounts_db()
- Password hashing with bcrypt
- Three roles: admin, officer, guest

**What Phase 3 Adds:**
- GET /api/users (list users)
- POST /api/users (create user - wraps Accounts.create())
- PUT /api/users/{id} (update user)
- DELETE /api/users/{id} OR /api/users/{id}/deactivate
- PUT /api/users/{id}/role (assign role)
- PUT /api/users/{id}/password (change password)
- PUT /api/users/{id}/activate and /api/users/{id}/deactivate
- User search/filter
- **Active flag** in users table (for soft delete if chosen in WP-03A)

**Deliverables:**
- API endpoints wrapping existing Accounts class
- Database migration: ALTER TABLE users ADD COLUMN active INTEGER DEFAULT 1
  - **Strategy:** Use core.storage pattern - check schema_version, run migration if needed
  - **Schema version bump:** v1 → v2 (accounts with active column)
- Password change logic (wraps bcrypt from Accounts)
- Role assignment validation
- Permission checks on all endpoints (admin-only)
- Tests for all CRUD operations

**Acceptance Criteria:**
- Phase 2 Accounts.create() **still works** (backward compatible)
- Phase 2 Accounts.verify() **still works** (checks active flag if present)
- Admin can list/create/update/delete users via API
- Admin can activate/deactivate accounts
- Password changes work per WP-03A policy
- Deactivated users cannot login (Accounts.verify returns None)
- Database migration runs safely on existing databases
- Tests verify backward compatibility + new features

**Migration Strategy:**
- Keep existing Accounts class
- Add `active` column via schema migration (default 1 for existing users)
- Schema version: increment to v2
- Update Accounts.verify() to check active=1
- Wrap create/verify in API endpoints
- No breaking changes to Phase 2 code

---

### WP-03E: Permission System and BEH Implementation

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B (autonomous within approved WP-03A decisions)  
**Branch:** `phase-03/claude/wp-03e`  
**Depends On:** WP-03A, WP-03B, WP-03C, WP-03D

**Scope:**
- **Layer permissions ON TOP OF** existing Phase 2 roles (NOT replace)
- Implement BEH-03/04/05 decisions from WP-03A
- Add permission checks alongside existing role checks
- **BEH-03: Disabled account session handling** (now possible with WP-03D)
- **BEH-04: Multiple role combination** per decision
- **BEH-05: Permission/guard precedence** per decision
- Permission cache

**What Phase 2 Already Has:**
- Three roles: admin, officer, guest
- `require_clinical_access` guard (checks admin/officer)
- Role stored in users table
- Guards use FastAPI Depends()

**What Phase 3 Adds:**
- Permission model (actions on resources) ON TOP OF roles
- Permission table in database
- Role-permission mapping
- New guard: `require_permission(action, resource)`
- BEH-03: Session invalidation when account deactivated
- BEH-04: Multiple role handling (if allowed in WP-03A)
- BEH-05: Permission precedence over legacy guards
- Permission cache with invalidation

**Deliverables:**
- `backend/app/core/permissions.py` - Permission system
- Database schema for permissions and role_permissions
- New guard: `require_permission()` dependency
- **BEH-03 implementation** (hook WP-03D deactivation to kill sessions)
- **BEH-04 implementation** (role combination logic if multiple roles)
- **BEH-05 implementation** (precedence rules)
- Permission configuration
- **Keep** existing `require_clinical_access` working
- Tests for permissions, BEH-03/04/05

**Acceptance Criteria:**
- Phase 2 roles **still work** (admin/officer/guest)
- Phase 2 `require_clinical_access` **still works**
- New permission system works alongside roles
- **BEH-03: Deactivated accounts' sessions handled per decision**
- **BEH-04: Multiple roles (if allowed) handled per decision**
- **BEH-05: Conflicts resolved per decision**
- Permission cache invalidates on role/permission changes
- Tests verify Phase 2 compatibility + new BEH scenarios

**Migration Strategy:**
- Keep Phase 2 role-based guards
- Add permission layer as optional enhancement
- BEH-03: Hook into WP-03D deactivation
- BEH-05: Permission checks run AFTER role checks (or per decision)
- No breaking changes to existing guards

---

### WP-03F: Audit Logging

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B (autonomous within approved WP-03A decisions)  
**Branch:** `phase-03/claude/wp-03f`  
**Depends On:** WP-03A, WP-03B, WP-03C, WP-03D, WP-03E

**Scope:**
- Audit log structure and storage
- Identity events (login, logout, session expire, BEH-03 session kill)
- Admin actions (user CRUD, role changes, first-admin setup)
- Permission denials (403 events, BEH-05 conflicts)
- Audit log API (admin query/export)
- Retention policy per WP-03A decision
- **Storage:** Separate audit.db in storage root (not accounts.db)

**Deliverables:**
- `backend/app/core/audit.py` - Audit logging
- Database schema for audit logs (separate audit.db)
  - Table: audit_log (id, timestamp, actor, action, target, result, details)
  - Schema version tracking (same pattern as accounts.db)
- Audit log API endpoints: GET /api/admin/audit (query/export)
- Configuration for retention per WP-03A
- Audit log rotation/cleanup task (if retention policy set)
- Tests for event capture, queries, retention

**Acceptance Criteria:**
- All identity events logged
- BEH-03 events logged (account disabled, session terminated)
- Admin actions logged with actor/target
- Permission denials logged (BEH-05 conflicts)
- First-admin setup logged
- Audit logs queryable by admin
- No sensitive data in logs (passwords redacted via Phase 2 logging.py)
- Retention policy enforced per WP-03A
- Audit database separate from accounts (isolation)
- Tests verify event capture and retention

---

### WP-03G: Integration and Testing

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B  
**Branch:** `phase-03/claude/wp-03g`  
**Depends On:** All previous WPs

**Scope:**
- Full authentication flows (first-admin → user admin → login → use → logout)
- **BEH-03/04/05 verification tests**
- First-admin setup → disable verification
- Permission enforcement across all endpoints per access matrix
- Session lifecycle integration
- Audit log completeness
- Phase 2 regression (86 tests)
- Phase 1 behavior regression
- Security testing (bypass attempts)

**Deliverables:**
- Integration tests for complete flows
- BEH-03/04/05 test cases
- First-admin setup tests
- Access matrix verification tests
- Regression test results
- Security test results

**Acceptance Criteria:**
- All Phase 2 tests still pass (86 tests)
- Full auth flows work end-to-end
- **BEH-03: Disabled account sessions handled correctly**
- **BEH-04: Multiple roles combine per decision**
- **BEH-05: Permission/guard conflicts resolved per decision**
- First-admin setup works once and becomes unavailable
- Permissions enforced per access matrix
- No permission bypasses possible
- Audit logs complete for all flows

---

### WP-03H: UAT Preparation

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-03/claude/wp-03h`  
**Depends On:** WP-03G

**Scope:**
- Phase 3 UAT guide (identity journeys including BEH tests)
- User administration guide
- Permission configuration guide
- First-admin setup guide
- Phase 3 summary document
- Handoff to Phase 4 notes

**Deliverables:**
- `docs/PHASE_3_UAT_GUIDE.md` - UAT journeys with BEH scenarios
- `docs/USER_ADMINISTRATION.md` - Admin guide
- `docs/PERMISSIONS.md` - Permission configuration
- `docs/FIRST_ADMIN_SETUP.md` - First-admin guide
- `docs/PHASE_3_SUMMARY.md` - Handoff document

**Acceptance Criteria:**
- UAT guide has 7+ journeys including:
  - First-admin setup
  - User lifecycle
  - BEH-03 disabled account
  - BEH-04 multiple roles
  - BEH-05 permission conflicts
  - Session timeout/renewal
  - Audit log verification
- Admin guide covers all user management tasks
- First-admin guide clear for one-time setup
- Summary documents all Phase 3 deliverables including BEH resolutions
- Owner can execute UAT independently

---

## 5. Team Assignments and Roles

### Current Team Structure
- **Owner:** Approvals, UAT, acceptance, material decisions, BEH resolutions
- **Claude Code:** Implementation, testing, documentation, BEH proposals
- **Codex:** Independent review (if available)

### Roles by Work Package

| WP | Implementer | Reviewer | UAT |
|----|-------------|----------|-----|
| WP-03A | Claude Code (proposes) | Owner (decides) | N/A |
| WP-03B | Claude Code | Codex / Owner | Owner |
| WP-03C | Claude Code | Codex / Owner | Owner |
| WP-03D | Claude Code | Codex / Owner | Owner |
| WP-03E | Claude Code | Codex / Owner | Owner |
| WP-03F | Claude Code | Codex / Owner | Owner |
| WP-03G | Claude Code | Codex / Owner | Owner |
| WP-03H | Claude Code | Owner | Owner |

---

## 6. Autonomy Level and Decision Authority

### Approved Autonomy: Level B (Proposed)

**BUT: WP-03A is Level C** (requires owner approval for each decision)

**Claude Code may autonomously:**
- Design and implement per approved WP-03A decisions
- Implement session management per approved policies
- Implement role/permission model per approved BEH resolutions
- Implement user administration endpoints
- Implement first-admin setup per approved approach
- Implement audit logging
- Write tests and run checks
- Make routine technical decisions within approved scope
- Commit to feature branches
- Open PRs to `phase-03/integration`

**Owner approval required for:**
- **All WP-03A decisions** (BEH-03/04/05, access matrix, policies)
- Material changes to Phase 1/2 behavior not covered by WP-03A
- Changes to approved BEH resolutions
- Integration merges to `phase-03/integration`
- Final merge to `master`

---

## 7. Git and Integration Strategy

Same as Phase 2:

```
master (protected)
  └── phase-03/integration
       ├── phase-03/claude/wp-03a (decisions + matrix)
       ├── phase-03/claude/wp-03b (first-admin setup)
       ├── phase-03/claude/wp-03c (sessions)
       ├── phase-03/claude/wp-03d (user admin)
       ├── phase-03/claude/wp-03e (permissions + BEH)
       ├── phase-03/claude/wp-03f (audit)
       ├── phase-03/claude/wp-03g (integration)
       └── phase-03/claude/wp-03h (UAT)
```

---

## 8. Testing and Verification Strategy

### Test Categories

**Unit Tests:**
- Session lifecycle
- BEH-03 disabled account handling
- BEH-04 multiple role combination
- BEH-05 permission precedence
- Permission checks
- Role enforcement
- Audit event capture
- User CRUD operations
- First-admin setup and disable

**Integration Tests:**
- Full auth flows
- BEH-03/04/05 scenarios
- First-admin → user creation → first-admin disabled
- Permission enforcement per access matrix
- Session renewal/expiration
- Audit log completeness

**Regression Tests:**
- Phase 2: 86 tests must pass
- Phase 1: Preserved behavior (login, clinical access)

**Security Tests:**
- Permission bypass attempts
- BEH-05 conflict exploits
- First-admin re-initialization attempts
- Session hijacking prevention

---

## 9. UAT Plan

7+ Guided Journeys (to be detailed in WP-03G):
1. First-admin setup (one-time, then disabled)
2. Complete user lifecycle (create, login, use, logout)
3. **BEH-03:** Disabled account session handling
4. **BEH-04:** Multiple role permissions
5. **BEH-05:** Permission conflict resolution
6. Session timeout and renewal
7. Audit log verification

---

## 10. Risks and Mitigation

### Risk 1: Breaking Phase 1/2 Behavior
**Impact:** High  
**Probability:** Medium  
**Mitigation:** Comprehensive regression tests. WP-03A defines what changes.

### Risk 2: BEH Decisions Delayed
**Impact:** High (blocks implementation)  
**Probability:** Medium  
**Mitigation:** WP-03A must complete first. Clear decision questions.

### Risk 3: First-Admin Security Gap
**Impact:** High  
**Probability:** Low  
**Mitigation:** Thorough testing. Clear disable mechanism. Security review.

### Risk 4: Performance Impact (Session Overhead)
**Impact:** Medium  
**Probability:** Low  
**Mitigation:** Performance tests. Optimize session validation. Cache permissions.

---

## 11. Timeline and Milestones

**Estimated Duration:** 16-24 days (single developer)

**Critical Path:** WP-03A must complete before any implementation begins

Milestones:
- Day 2-3: **WP-03A decisions approved** (BLOCKS all implementation)
- Day 5-6: First-admin setup complete (bootstrap for testing)
- Day 8-9: Session management complete
- Day 12-13: User administration complete (enables BEH-03)
- Day 16-17: Permissions + BEH-03/04/05 complete
- Day 19-20: Audit logging complete
- Day 22-23: Integration testing complete (BEH verification)
- Day 24: UAT ready

---

## 12. Required Decisions for Owner (WP-03A)

**These MUST be resolved before implementation begins:**

### A. BEH Findings (from 08 Cross-Cutting Behaviors)

1. **BEH-03: Disabled account session handling**
   - What happens to active session when account is disabled?
     - [ ] Immediate invalidation (session killed on next request)
     - [ ] Grace period (session remains valid for X minutes)
     - [ ] Manual revocation required
   - What error code/message should user see?

2. **BEH-04: Multiple role combination**
   - Are multiple roles per user allowed?
     - [ ] Yes - union of permissions
     - [ ] Yes - intersection of permissions (most restrictive)
     - [ ] No - single role only per user
   
3. **BEH-05: Permission vs legacy guard conflict**
   - When new permission system conflicts with Phase 1 role check:
     - [ ] Permission system takes precedence
     - [ ] Legacy role check takes precedence
     - [ ] Most restrictive wins
     - [ ] Error/warning logged, permission wins

### B. Session Policies

4. **Session storage:**
   - [ ] Memory only (Phase 2 pattern, simpler, no dependencies)
   - [ ] Add Redis option (scalable, persistent across restarts)
   - **Note:** Redis choice requires installing Redis server and adding redis-py to requirements.txt

5. **Concurrent sessions:**
   - [ ] One session per user (most secure, simpler)
   - [ ] Multiple sessions allowed (multi-device)

6. **Session renewal:**
   - [ ] Every request renews session
   - [ ] Throttled renewal (once per 5 minutes)

### C. User Management Policies

7. **Password policy:**
   - [ ] No enforcement (recommendations only)
   - [ ] Minimum length only (e.g., 8 characters)
   - [ ] Full enforcement (length + complexity + history)

8. **User deletion:**
   - [ ] Hard delete (remove from database)
   - [ ] Soft delete (set active=false, preserve audit trail)

9. **Password changes:**
   - [ ] Admin-only (manual provisioning)
   - [ ] Self-service allowed (users can change own password)

### D. Audit Policies

10. **Audit retention:**
    - [ ] 90 days fixed
    - [ ] 1 year fixed
    - [ ] Configurable (specify default: ___ days)
    - **Note:** Retention enforcement requires cleanup task (cron or manual)

### E. First-Admin Setup

11. **First-admin trigger:**
    - [ ] Automatic on first startup if no admin exists
    - [ ] Special endpoint `/api/setup/first-admin` (one-time use)
    - [ ] Command-line tool (e.g., `python -m backend.setup`)
    - **Note:** Endpoint approach requires checking initialization state before allowing access

12. **First-admin credentials:**
    - [ ] Prompt during setup (interactive)
    - [ ] From environment variables
    - [ ] From secure config file

### F. Access Matrix Approval

13. **Confirm intended access** (will document in WP-03A):
    - Setup/first-admin: Unauthenticated (one-time use, then blocked)
    - Login/logout: Unauthenticated
    - Health: Unauthenticated
    - User management: Admin only
    - Clinical data: Admin/Officer only (Phase 1 preserved)
    - Audit logs: Admin only
    - Self-password-change: Authenticated user (if enabled in #9)

---

## 13. Changes from Previous Version

**Version 1.0 → 1.1 → 1.2 → 1.3 Changes:**

**v1.0 → v1.1:**
- Added WP-03A (Decisions & Access Matrix)
- Added BEH-03/04/05 resolution requirement
- Added first-admin setup
- Resolved self-service contradictions
- Made roadmap requirements explicit

**v1.1 → v1.2:**
- Fixed sequence order (first-admin early, BEH late)
- 8 WPs instead of 6
- BEH-03 deferred to WP-03E

**v1.2 → v1.3:**
- **Critical: Changed from "rewrite" to "extend" Phase 2**
- WP-03C: Extends existing sessions (not complete rewrite)
- WP-03D: Wraps existing Accounts class (not new implementation)
- WP-03E: Layers permissions ON TOP OF existing roles (not replacement)
- Explicit preservation of Phase 2 code
- Backward compatibility requirements added
- Migration strategies documented

**v1.3 → v1.4:**
- Fixed file paths: docs/phase_3_evidence/ → docs/ (no new directory)
- Clarified Redis requires dependency installation
- Added database migration strategy (schema v1 → v2)
- Specified audit storage (separate audit.db)
- Added retention enforcement note (requires cleanup task)
- Made all assumptions explicit

---

## 14. Approval

**Prepared By:** Claude Code  
**Date Prepared:** 26 November 2026  
**Revision:** 1.1 (Conflicts resolved)

**Owner Approval:**
- [ ] Approved as written
- [ ] Approved with modifications (specify below)
- [ ] Revisions required

**Owner Decisions:** Please answer questions 1-13 in Section 12 above.

**Owner Signature/Confirmation:** ___________________________  
**Date:** ___________________________

**Modifications/Conditions:** (if any)

---

**Once approved with decisions, this plan will be committed to master and Phase 3 implementation will begin with WP-03A.**

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B  
**Branch:** `phase-03/claude/wp-03b`  
**Depends On:** WP-03A

**Scope:**
- Role model (admin, officer, guest from Phase 1 + extensible)
- Permission model (actions on resources)
- Permission checks integrated with guards
- Policy engine for complex rules
- Permission cache (invalidated on role changes)

**Deliverables:**
- `backend/app/core/permissions.py` - Permission system
- Database schema for roles and permissions
- Guard updates (require_permission dependency)
- Permission configuration
- Tests for role checks, permissions, caching

**Acceptance Criteria:**
- Three Phase 1 roles work (admin, officer, guest)
- Clinical access enforcement preserved
- New permissions definable without code changes
- Permission cache invalidates correctly
- Guard dependencies enforce permissions
- Tests verify enforcement and caching

**Key Decisions:**
- Permission model: RBAC only or RBAC + resource-level?
- Permission storage: Database or configuration file?
- Default permissions for Phase 1 roles?

---

### WP-03C: User Administration

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B  
**Branch:** `phase-03/claude/wp-03c`  
**Depends On:** WP-03A, WP-03B

**Scope:**
- API endpoints for user CRUD
- Role assignment/revocation
- Account activation/deactivation
- Password change (admin and self-service)
- User listing and search
- Admin-only access controls

**Deliverables:**
- `/api/users` endpoints (list, create, update, delete, change password)
- User management UI integration points
- Permission checks on all admin endpoints
- Tests for CRUD operations, permissions

**Acceptance Criteria:**
- Admin can create/update/delete users
- Admin can assign/revoke roles
- Users can change own password
- Non-admin cannot access user management
- Deleted users cannot login
- Tests verify all operations and permissions

**Key Decisions:**
- Self-service password change: Allowed or admin-only?
- User deletion: Hard delete or soft delete (deactivate)?
- Password policy: Enforced or recommendations only?

---

### WP-03D: Audit Logging

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B  
**Branch:** `phase-03/claude/wp-03d`  
**Depends On:** WP-03A, WP-03B, WP-03C

**Scope:**
- Audit log structure and storage
- Identity events (login, logout, session expire)
- Admin actions (user CRUD, role changes)
- Permission denials (403 events)
- Audit log API (admin query/export)
- Retention policy (configurable)

**Deliverables:**
- `backend/app/core/audit.py` - Audit logging
- Database schema for audit logs
- Audit log API endpoints
- Configuration for retention
- Tests for event capture, queries

**Acceptance Criteria:**
- All identity events logged
- Admin actions logged with actor/target
- Permission denials logged
- Audit logs queryable by admin
- No sensitive data in logs (passwords redacted)
- Retention policy enforced
- Tests verify event capture

**Key Decisions:**
- Audit storage: Database or separate log files?
- Retention period: 90 days, 1 year, or configurable?
- Export format: JSON, CSV, or both?

---

### WP-03E: Integration and Testing

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B  
**Branch:** `phase-03/claude/wp-03e`  
**Depends On:** All previous WPs

**Scope:**
- Full authentication flows (login → use → logout)
- Permission enforcement across all endpoints
- Session lifecycle integration
- Audit log verification
- Phase 1 regression (64 original tests if applicable)
- Phase 2 regression (86 tests)
- New Phase 3 tests

**Deliverables:**
- Integration tests for complete flows
- Regression test results
- Performance verification (session overhead)
- Security verification (permission bypass attempts)

**Acceptance Criteria:**
- All Phase 2 tests still pass
- Full auth flows work end-to-end
- Permissions enforced on all protected endpoints
- Session lifecycle tested under load
- No permission bypasses possible
- Audit logs complete for all flows

---

### WP-03F: UAT Preparation

**Implementer:** Claude Code  
**Reviewer:** Owner  
**Autonomy:** Level B  
**Branch:** `phase-03/claude/wp-03f`  
**Depends On:** WP-03E

**Scope:**
- Phase 3 UAT guide (identity journeys)
- User administration guide
- Permission configuration guide
- Phase 3 summary document
- Handoff to Phase 4 notes

**Deliverables:**
- `docs/PHASE_3_UAT_GUIDE.md` - UAT journeys
- `docs/USER_ADMINISTRATION.md` - Admin guide
- `docs/PERMISSIONS.md` - Permission configuration
- `docs/PHASE_3_SUMMARY.md` - Handoff document

**Acceptance Criteria:**
- UAT guide has 5+ identity/permission journeys
- Admin guide covers all user management tasks
- Permission guide explains configuration
- Summary documents all Phase 3 deliverables
- Owner can execute UAT independently

---

## 5. Team Assignments and Roles

### Current Team Structure
- **Owner:** Approvals, UAT, acceptance, material decisions
- **Claude Code:** Implementation, testing, documentation
- **Codex:** Independent review (if available)

### Roles by Work Package

| WP | Implementer | Reviewer | UAT |
|----|-------------|----------|-----|
| WP-03A | Claude Code | Codex / Owner | Owner |
| WP-03B | Claude Code | Codex / Owner | Owner |
| WP-03C | Claude Code | Codex / Owner | Owner |
| WP-03D | Claude Code | Codex / Owner | Owner |
| WP-03E | Claude Code | Codex / Owner | Owner |
| WP-03F | Claude Code | Owner | Owner |

---

## 6. Autonomy Level and Decision Authority

### Approved Autonomy: Level B (Proposed)

**Claude Code may autonomously:**
- Design and implement session management
- Design role/permission model
- Implement user administration endpoints
- Implement audit logging
- Write tests and run checks
- Make routine technical decisions
- Commit to feature branches
- Open PRs to `phase-03/integration`

**Owner approval required for:**
- Material changes to Phase 1/2 behavior
- Permission model design (RBAC vs resource-level)
- Session storage changes (memory vs Redis)
- Password policy enforcement
- Audit retention policy
- Integration merges to `phase-03/integration`
- Final merge to `master`

---

## 7. Git and Integration Strategy

Same as Phase 2:

```
master (protected)
  └── phase-03/integration
       ├── phase-03/claude/wp-03a
       ├── phase-03/claude/wp-03b
       ├── phase-03/claude/wp-03c
       ├── phase-03/claude/wp-03d
       ├── phase-03/claude/wp-03e
       └── phase-03/claude/wp-03f
```

---

## 8. Testing and Verification Strategy

### Test Categories

**Unit Tests:**
- Session lifecycle
- Permission checks
- Role enforcement
- Audit event capture
- User CRUD operations

**Integration Tests:**
- Full auth flows
- Permission enforcement
- Session renewal/expiration
- Audit log completeness

**Regression Tests:**
- Phase 2: 86 tests must pass
- Phase 1: Preserved behavior (login, clinical access)

**Security Tests:**
- Permission bypass attempts
- Session hijacking prevention
- SQL injection (if using raw queries)
- XSS in audit logs

---

## 9. UAT Plan

5+ Guided Journeys (to be detailed in WP-03F):
1. Complete user lifecycle (create, login, use, logout)
2. Role and permission enforcement
3. User administration operations
4. Session timeout and renewal
5. Audit log verification

---

## 10. Risks and Mitigation

### Risk 1: Breaking Phase 1/2 Behavior
**Impact:** High  
**Probability:** Medium  
**Mitigation:** Comprehensive regression tests. Explicit preservation checklist.

### Risk 2: Performance Impact (Session Overhead)
**Impact:** Medium  
**Probability:** Low  
**Mitigation:** Performance tests. Optimize session validation. Cache permissions.

### Risk 3: Security Gaps (Permission Bypasses)
**Impact:** High  
**Probability:** Low  
**Mitigation:** Security-focused testing. Guard all endpoints. Code review.

---

## 11. Timeline and Milestones

**Estimated Duration:** 13-19 days (single developer)

Milestones:
- Day 3-4: Session management complete
- Day 7-8: Permissions complete
- Day 10-11: User admin complete
- Day 13-14: Audit logging complete
- Day 16-17: Integration testing complete
- Day 18-19: UAT ready

---

## 12. Open Questions for Owner

Before approval, please decide:

1. **Permission Model:** RBAC only (simpler) or resource-level permissions (flexible)?
2. **Session Storage:** Keep memory-only or add Redis option?
3. **Concurrent Sessions:** One session per user or allow multiple?
4. **Password Policy:** Enforced rules or recommendations only?
5. **User Deletion:** Hard delete or soft delete (deactivate)?
6. **Audit Retention:** 90 days, 1 year, or configurable?
7. **Self-Service:** Can users change their own passwords?

---

## 13. Approval

**Prepared By:** Claude Code  
**Date Prepared:** 26 November 2026

**Owner Approval:**
- [ ] Approved as written
- [ ] Approved with modifications (specify below)
- [ ] Revisions required

**Owner Signature/Confirmation:** ___________________________  
**Date:** ___________________________

**Modifications/Conditions:** (if any)

---

**Once approved, this plan will be committed to master and Phase 3 implementation will begin.**
