# Phase 3 Access Matrix

**Version:** 1.0  
**Date:** 26 November 2026  
**Status:** Approved for Implementation

---

## Overview

This document defines the access control rules for all LAN Dashboard endpoints in Phase 3. It implements the security model approved in PHASE_03_DECISIONS.md.

---

## Access Control Principles

1. **Unauthenticated routes** - Setup, login, health (public)
2. **Authenticated routes** - Require valid session cookie
3. **Role-based routes** - Require specific role (admin, officer, guest)
4. **Permission-based routes** - Require specific permission (Phase 3 adds this layer)

---

## Endpoint Access Matrix

### Public Endpoints (No Authentication Required)

| Endpoint | Method | Purpose | Access Rule |
|----------|--------|---------|-------------|
| /api/health | GET | Health check | Public |
| /api/login | POST | User authentication | Valid credentials required |
| / | GET | Frontend (static files) | Public |

---

### Setup Endpoints (One-Time Initialization)

| Endpoint | Method | Purpose | Access Rule |
|----------|--------|---------|-------------|
| CLI: `python -m backend.setup` | - | First-admin setup | No admin exists (checked) |

**Note:** No HTTP endpoint for first-admin per approved decision #11.

---

### Authenticated Endpoints (Any Logged-In User)

| Endpoint | Method | Purpose | Access Rule |
|----------|--------|---------|-------------|
| /api/me | GET | Get current user | Authenticated |
| /api/logout | POST | Destroy session | Authenticated |
| /api/users/me/password | PUT | Change own password | Authenticated + current password |

**Implementation:** Uses `get_current_user` guard from Phase 2.

---

### Clinical Data Endpoints (Admin or Officer Only)

| Endpoint | Method | Purpose | Access Rule |
|----------|--------|---------|-------------|
| /api/data | GET | Get clinical data (MIS/LMIS) | admin OR officer |

**Implementation:** Uses `require_clinical_access` guard from Phase 2.  
**Preserved:** Phase 1/2 behavior maintained.

---

### User Administration Endpoints (Admin Only)

| Endpoint | Method | Purpose | Access Rule |
|----------|--------|---------|-------------|
| /api/users | GET | List users | admin |
| /api/users | POST | Create user | admin |
| /api/users/{id} | GET | Get user details | admin |
| /api/users/{id} | PUT | Update user | admin |
| /api/users/{id} | DELETE | Deactivate user | admin |
| /api/users/{id}/activate | PUT | Activate user | admin |
| /api/users/{id}/deactivate | PUT | Deactivate user | admin |
| /api/users/{id}/role | PUT | Assign role | admin |
| /api/users/{id}/password | PUT | Change user password | admin |

**Implementation:** New guard `require_admin` or extend existing guards.

---

### Session Management Endpoints (Admin Only)

| Endpoint | Method | Purpose | Access Rule |
|----------|--------|---------|-------------|
| /api/admin/sessions | GET | List active sessions | admin |
| /api/admin/sessions/{id}/revoke | POST | Revoke session | admin |

**Implementation:** Admin-only guard.

---

### Audit Log Endpoints (Admin Only)

| Endpoint | Method | Purpose | Access Rule |
|----------|--------|---------|-------------|
| /api/admin/audit | GET | Query audit logs | admin |
| /api/admin/audit/export | GET | Export audit logs | admin |

**Implementation:** Admin-only guard.

---

## Role Definitions

### Admin
**Can:**
- All user management operations
- All system administration
- View audit logs
- Access clinical data
- Revoke sessions
- Everything officer and guest can do

**Cannot:**
- Nothing (highest privilege)

### Officer
**Can:**
- Access clinical data
- View own profile
- Change own password
- Logout

**Cannot:**
- User management
- Audit log access
- Session revocation

### Guest
**Can:**
- View own profile
- Change own password
- Logout

**Cannot:**
- Clinical data access
- User management
- Audit log access

---

## Permission Model (Phase 3 Layer)

Phase 3 adds permissions **on top of** existing roles.

### Permission Structure
```
permission = (action, resource)
Examples:
- ("read", "users")
- ("write", "users")
- ("read", "clinical_data")
- ("read", "audit_log")
```

### Role-Permission Mapping (Initial)

**Admin:**
- ("*", "*") - All permissions

**Officer:**
- ("read", "clinical_data")
- ("read", "own_profile")
- ("write", "own_password")

**Guest:**
- ("read", "own_profile")
- ("write", "own_password")

**Note:** Permission system optional in Phase 3. Legacy role checks sufficient. Permissions added for extensibility.

---

## BEH Implementation

### BEH-03: Disabled Account Session Handling
**Rule:** When account deactivated (active=0):
- Accounts.verify() returns None
- Next request with that session → 401 authentication_required
- No grace period

**Enforcement Point:** `get_current_user` guard checks session, which uses Accounts.verify()

---

### BEH-04: Multiple Role Combination
**Rule:** Single role only per user
- users.role = single value ('admin', 'officer', or 'guest')
- CHECK constraint enforces

**Enforcement Point:** Database schema + user creation validation

---

### BEH-05: Permission vs Legacy Guard Conflict
**Rule:** Permission system takes precedence when both exist

**Example:**
```python
# New route with permission
@app.get("/api/resource")
def route(user = Depends(require_permission("read", "resource"))):
    # Permission check runs first
    pass

# Legacy route with role
@app.get("/api/data")
def data(user = Depends(require_clinical_access)):
    # Legacy check preserved for backward compatibility
    pass
```

**Migration:** New routes use permissions, existing routes keep legacy guards.

---

## Guard Implementation

### Phase 2 Guards (Existing)
```python
get_current_user(request: Request) -> dict
require_clinical_access(user = Depends(get_current_user)) -> dict
optional_user(request: Request) -> Optional[dict]
```

### Phase 3 Guards (New)
```python
require_admin(user = Depends(get_current_user)) -> dict
require_permission(action: str, resource: str) -> Callable
```

---

## Setup and Login Exemptions

### Setup Exemptions
- CLI tool `python -m backend.setup` checks:
  - No admin exists in database
  - Initialization marker not present
  - If either check fails → refuse with clear error

### Login Exemptions
- /api/login requires NO authentication (by definition)
- Validates credentials via Accounts.verify()
- Creates session on success

### Health Exemptions
- /api/health requires NO authentication
- Always returns 200 + reporting year
- Used for availability checks

---

## Session Validation Flow

```
Request → Cookie → Session Dict → Validate:
1. Session exists in app.state.sessions?
2. Session not expired? (time.monotonic() < expires)
3. Scheme matches? (http/https)
4. User account active? (Accounts.verify())
5. User has required role/permission?

Success → Allow
Failure → 401 (steps 1-4) or 403 (step 5)
```

---

## Error Codes

| Code | HTTP | Meaning |
|------|------|---------|
| authentication_required | 401 | No valid session |
| invalid_credentials | 401 | Login failed |
| session_expired | 401 | Session timeout (implicit in auth_required) |
| clinical_access_denied | 403 | Officer/Admin only |
| insufficient_permissions | 403 | Missing permission |
| resource_not_found | 404 | Endpoint not found |
| source_pair_unavailable | 503 | MIS/LMIS unavailable |

**Preserved:** Phase 1/2 error codes maintained.

---

## Implementation Notes

### Backward Compatibility
- All Phase 2 endpoints work unchanged
- Phase 2 guards remain functional
- No breaking changes

### Migration Path
- WP-03C: Session extensions (renewal, logout, revoke)
- WP-03D: User admin API wraps existing Accounts
- WP-03E: Permission system layers on top

### Testing
- Access matrix verified in integration tests
- Each endpoint tests authentication/authorization
- BEH scenarios have dedicated test cases

---

## Approval

**Owner Approval:** ✅ APPROVED  
**Date:** 26 November 2026  
**Implements:** PHASE_03_DECISIONS.md decision #13

**Next:** WP-03B begins first-admin setup implementation.
