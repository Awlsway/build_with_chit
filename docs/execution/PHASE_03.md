# Phase 3 Execution Plan - Identity, Session and Permission Management

**Version:** 1.0 (Draft for Owner Approval)  
**Phase:** 3 of 12  
**Prepared By:** Claude Code  
**Date:** 26 November 2026  
**Status:** DRAFT — Awaiting owner approval

---

## 1. Phase Objective and Scope

### Goal
Establish complete identity, session and permission management building on Phase 2 foundations. Replace Phase 1's minimal role check with a complete policy system ready for multi-user operation.

### In Scope
- Complete session lifecycle management
- Role and permission system
- User administration
- Login/logout flows
- Session timeout and renewal
- Permission cache and invalidation
- Audit logging for identity events
- Browser-based authentication (same-origin cookies)

### Out of Scope (Later Phases or Never)
- Device API authentication (separate /api/v1 paths - Phase 7)
- JWT tokens (browser uses cookies, Phase 1 decision preserved)
- Persistent browser sessions (memory sessions cleared on restart, Phase 2 decision)
- Multi-factor authentication (future enhancement if needed)
- Password reset flows (manual admin provisioning for now)
- Self-service account management (admin-managed only)

### Success Criteria
Phase 3 is complete when:
1. Complete session lifecycle implemented and tested
2. Role/permission system works with configurable policies
3. User administration endpoints functional
4. Audit logging captures identity events
5. Owner UAT confirms ready for Phase 4
6. Phase 2 behavior preserved where not explicitly changed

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
- ✅ 03_Target_Architecture.md (identity layer)
- ✅ 07_API_And_Routes_Specification.md (identity endpoints)
- ✅ 08_Cross_Cutting_Behaviors.md (audit, session policies)

### Unresolved Decisions
To be resolved during planning:
1. Permission granularity (role-based only, or resource-level?)
2. Session storage (continue memory-only or add Redis option?)
3. Audit log format and storage

---

## 3. Work Packages and Implementation Plan

### Work Package Breakdown

| WP ID | Component | Scope | Estimated Effort |
|-------|-----------|-------|------------------|
| WP-03A | Session Management | Lifecycle, timeout, renewal, cache invalidation | 3-4 days |
| WP-03B | Role and Permission System | Role model, permission checks, policy engine | 3-4 days |
| WP-03C | User Administration | Create/update/delete users, role assignment | 2-3 days |
| WP-03D | Audit Logging | Identity events, session events, admin actions | 2-3 days |
| WP-03E | Integration and Testing | Full auth flows, permission enforcement, regression | 2-3 days |
| WP-03F | UAT Preparation | Documentation, UAT guide, handoff to Phase 4 | 1-2 days |

**Total Estimated Duration:** 13-19 days (single developer, sequential work)

### Implementation Order and Dependencies

```
WP-03A (Session) → Foundation for all auth
    ↓
WP-03B (Permissions) → Needs session context
    ↓
WP-03C (User Admin) → Needs permission checks
    ↓
WP-03D (Audit) → Needs complete flows to log
    ↓
WP-03E (Integration) → Validates all components together
    ↓
WP-03F (UAT) → Final verification
```

---

## 4. Work Package Details

### WP-03A: Session Management

**Implementer:** Claude Code  
**Reviewer:** Codex (if available) / Owner  
**Autonomy:** Level B (autonomous within approved scope)  
**Branch:** `phase-03/claude/wp-03a`

**Scope:**
- Complete session lifecycle (create, validate, renew, destroy)
- Configurable timeout (default 15 minutes from Phase 1)
- Session renewal on activity
- Session invalidation (logout, admin revoke)
- Session storage abstraction (memory default, extensible)
- Concurrent session handling (allow/deny multiple sessions per user)

**Deliverables:**
- `backend/app/core/sessions.py` - Session manager
- Configuration for session timeout
- Session renewal logic
- Tests for lifecycle, timeout, renewal, invalidation

**Acceptance Criteria:**
- Sessions expire after configured timeout
- Activity renews session (configurable)
- Logout destroys session
- Admin can revoke sessions
- Phase 1 15-minute TTL preserved as default
- Tests verify all lifecycle states

**Key Decisions:**
- Session storage: Memory (Phase 2) vs Redis (Phase 3+)
- Concurrent sessions: One per user or multiple allowed?
- Renewal strategy: Every request or throttled?

---

### WP-03B: Role and Permission System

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
