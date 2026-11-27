# Phase 3 Decisions - Approved by Owner

**Date:** 26 November 2026  
**Status:** APPROVED - Ready for Implementation

---

## A. BEH Findings (from 08 Cross-Cutting Behaviors)

### 1. BEH-03: Disabled Account Session Handling
**Decision:** ✅ Immediate invalidation (session killed on next request)

**Implementation:**
- When account is deactivated (active=0), Accounts.verify() returns None
- Existing session validation in guards.py will reject it on next request
- Error code: 401 authentication_required
- No grace period

**Rationale:** Most secure approach. Prevents disabled accounts from continuing access.

---

### 2. BEH-04: Multiple Role Combination
**Decision:** ✅ No - single role only per user

**Implementation:**
- users.role column remains single value: 'admin', 'officer', or 'guest'
- CHECK constraint enforces single role
- Permission system (WP-03E) handles complex needs beyond roles

**Rationale:** Simpler model, matches Phase 1/2 pattern. Roles are mutually exclusive. Use permissions for fine-grained control.

---

### 3. BEH-05: Permission vs Legacy Guard Conflict
**Decision:** ✅ Permission system takes precedence

**Implementation:**
- require_permission() runs first if permission defined
- Legacy require_clinical_access() runs only if no permission check exists
- Both can coexist during migration
- New routes use permissions, old routes keep legacy guards

**Rationale:** Phase 3 builds the new system. Legacy guards stay for compatibility but new permissions win.

---

## B. Session Policies

### 4. Session Storage
**Decision:** ✅ Memory only (Phase 2 pattern, no Redis)

**Implementation:**
- Continue using app.state.sessions dict
- Sessions cleared on restart (Phase 2 behavior preserved)
- No new dependencies

**Rationale:** Consistent with Phase 2, simpler deployment. Add Redis later only if scaling requires it.

---

### 5. Concurrent Sessions
**Decision:** ✅ One session per user

**Implementation:**
- On login, invalidate any existing session for that user
- Clear previous session before creating new one (already in Phase 2)
- User logs in elsewhere = previous session dies

**Rationale:** More secure, simpler. Matches most secure applications.

---

### 6. Session Renewal
**Decision:** ✅ Throttled renewal (once per 5 minutes)

**Implementation:**
- Track last_renewed timestamp in session dict
- Session dict structure:
  ```python
  sessions[token] = {
      'user': {'username': str, 'role': str},
      'expires': float,  # time.monotonic() + 900
      'scheme': str,     # 'http' or 'https'
      'last_renewed': float  # time.monotonic() when last renewed
  }
  ```
- If (now - last_renewed) > 300 seconds, extend expires
- Reduces updates while keeping session alive

**Rationale:** Balance UX (don't expire too fast) and performance (don't update every request).

---

## C. User Management Policies

### 7. Password Policy
**Decision:** ✅ Minimum length only (8 characters)

**Implementation:**
- Validate password length >= 8 characters
- No complexity requirements (uppercase, numbers, symbols)
- Existing bcrypt hashing preserved
- **Validation points:**
  - First-admin setup (python -m backend.setup)
  - User creation (POST /api/users)
  - Password change (PUT /api/users/{id}/password)
  - Password self-service (PUT /api/users/me/password)
- Error message: "Password must be at least 8 characters"
- Error code: 400 invalid_request

**Rationale:** Balance security and usability. Length is most important factor. Complexity rules lead to weak memorable passwords.

---

### 8. User Deletion
**Decision:** ✅ Soft delete (set active=false)

**Implementation:**
- Add active INTEGER DEFAULT 1 to users table
- DELETE /api/users/{id} sets active=0 (not removed from DB)
- Accounts.verify() checks active=1
- Audit logs preserved for deactivated users

**Rationale:** Preserves audit trail, can reactivate if needed, safer.

---

### 9. Password Changes
**Decision:** ✅ Self-service allowed (users can change own password)

**Implementation:**
- PUT /api/users/me/password (authenticated user, requires current password)
- PUT /api/users/{id}/password (admin only, no current password required)
- Both wrap existing bcrypt from Accounts

**Rationale:** Standard practice, reduces admin burden. Admin can also change any password.

---

## D. Audit Policies

### 10. Audit Retention
**Decision:** ✅ Configurable (default: 365 days)

**Implementation:**
- Configuration: audit.retention_days = 365
- Cleanup command: `python -m backend.audit_cleanup`
- Execution: Manual only initially
  - Run manually when needed
  - User can add to cron if desired (not automated by Phase 3)
- Removes records where `timestamp < (now - retention_days)`
- Logs: "Removed N audit records older than {date}"

**Rationale:** Flexibility for different deployments. 1 year good default. Manual control for security-conscious admins.

---

## E. First-Admin Setup

### 11. First-Admin Trigger
**Decision:** ✅ Command-line tool (python -m backend.setup)

**Implementation:**
- Module: backend/setup.py
- Command: python -m backend.setup
- Checks:
  1. Database: `SELECT COUNT(*) FROM users WHERE role='admin'` → must be 0
  2. File: `.initialized` marker in storage root → must not exist
- If admin exists OR marker exists → refuse with error
- Creates initialization marker: `.initialized` file (empty) in storage root after success
- Marker prevents re-initialization even if admin deleted later
- **Error messages:**
  - If admin exists: "First-admin setup already completed. Admin account(s) exist."
  - If marker exists: "First-admin setup already completed. Initialization marker found."
  - On success: "First admin account created successfully. Username: {username}"

**Rationale:** Most secure - requires server access. No unauthenticated endpoint. Clear one-time process.

---

### 12. First-Admin Credentials
**Decision:** ✅ Prompt during setup (interactive)

**Implementation:**
- getpass for password (not echoed to terminal)
- Confirm password (must match)
- Username input from terminal
- Role defaults to 'admin'

**Rationale:** Most secure - credentials never in files or env vars. Admin types password directly.

---

## F. Access Matrix

### 13. Access Matrix Approval
**Decision:** ✅ Confirmed as documented

**Access Rules:**
| Endpoint Pattern | Authentication | Authorization |
|------------------|----------------|---------------|
| /api/health | None (unauthenticated) | Public |
| /api/setup/* | None (one-time only) | Initialization check |
| /api/login | None (unauthenticated) | Valid credentials |
| /api/logout | Required | Authenticated user |
| /api/me | Required | Authenticated user |
| /api/data | Required | admin OR officer |
| /api/users/* | Required | admin only |
| /api/admin/* | Required | admin only |
| /api/admin/audit | Required | admin only |

**Rationale:** Matches Phase 2 + standard security practices.

---

## Implementation Notes

### Phase 2 Preservation
- All decisions maintain Phase 2 backward compatibility
- No breaking changes to existing behavior
- Existing guards, sessions, and accounts continue working

### Migration Path
- WP-03A documents these decisions
- WP-03B through WP-03G implement per these specifications
- Each WP tests backward compatibility

---

## Approval

**Owner Approval:** ✅ APPROVED  
**Date:** 26 November 2026  
**Approver:** Project Owner

**Next Step:** Commit Phase 3 plan to master and begin implementation with WP-03A.
