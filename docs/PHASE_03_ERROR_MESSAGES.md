# Phase 3 Error Messages Reference

**Version:** 1.0  
**Date:** 26 November 2026  

This document specifies user-facing error messages for Phase 3 operations.

---

## Authentication Errors (401)

### authentication_required
```json
{
  "detail": {
    "code": "authentication_required"
  }
}
```
**When:** No session cookie, session expired, session invalid, or account deactivated

---

### invalid_credentials
```json
{
  "detail": {
    "code": "invalid_credentials"
  }
}
```
**When:** Login fails (wrong username or password)

---

## Authorization Errors (403)

### clinical_access_denied
```json
{
  "detail": {
    "code": "clinical_access_denied"
  }
}
```
**When:** Guest user attempts to access /api/data

---

### insufficient_permissions
```json
{
  "detail": {
    "code": "insufficient_permissions",
    "message": "Admin role required"
  }
}
```
**When:** Non-admin attempts admin-only endpoint

---

## Validation Errors (400)

### Password Too Short
```json
{
  "detail": {
    "code": "invalid_request",
    "message": "Password must be at least 8 characters",
    "field": "password"
  }
}
```
**When:** Password < 8 characters at any validation point

---

### Invalid Role
```json
{
  "detail": {
    "code": "invalid_request",
    "message": "Role must be 'admin', 'officer', or 'guest'",
    "field": "role"
  }
}
```
**When:** Invalid role in user creation/update

---

### Username Already Exists
```json
{
  "detail": {
    "code": "invalid_request",
    "message": "Username already exists",
    "field": "username"
  }
}
```
**When:** Duplicate username in user creation

---

## First-Admin Setup Errors

### Admin Already Exists
```
ERROR: First-admin setup already completed. Admin account(s) exist.

To create additional admins, use the user administration API.
```
**When:** CLI setup attempted but admin exists in database

---

### Initialization Marker Exists
```
ERROR: First-admin setup already completed. Initialization marker found.

The system has been initialized. Use the user administration API for account management.
```
**When:** CLI setup attempted but .initialized file exists

---

### Setup Success
```
SUCCESS: First admin account created successfully.

Username: {username}
Role: admin

You can now login at: http://localhost:8454/api/login
```
**When:** First-admin setup completes successfully

---

## Session Management Errors

### Session Revoked by Admin
```json
{
  "detail": {
    "code": "authentication_required"
  }
}
```
**When:** User's session was revoked by admin (next request after revocation)

---

### Account Deactivated (BEH-03)
```json
{
  "detail": {
    "code": "authentication_required"
  }
}
```
**When:** User's account was deactivated (next request after deactivation)

---

## Audit Errors

### Insufficient Permissions (Audit)
```json
{
  "detail": {
    "code": "insufficient_permissions",
    "message": "Admin role required to view audit logs"
  }
}
```
**When:** Non-admin attempts to query audit logs

---

## Service Errors (503)

### source_not_configured
```json
{
  "detail": {
    "code": "source_not_configured",
    "message": "MIS/LMIS source paths not configured"
  }
}
```
**When:** Clinical data request but sources not configured (preserved from Phase 2)

---

### source_pair_unavailable
```json
{
  "detail": {
    "code": "source_pair_unavailable"
  }
}
```
**When:** Clinical data request but source read/parse failed (preserved from Phase 2)

---

## Implementation Notes

- All error codes from Phase 2 preserved
- New error codes use existing ErrorCode enum
- Error messages never expose:
  - Passwords or tokens
  - File paths or database names
  - Internal stack traces
  - System configuration details
- CLI errors written to stderr with clear formatting
- HTTP errors follow Phase 2 structured format
