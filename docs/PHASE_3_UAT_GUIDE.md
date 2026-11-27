# Phase 3 User Acceptance Testing Guide

Simple guide to test Phase 3 authentication and user management features.

## Prerequisites

1. Backend server running (see commands below)
2. Fresh install (delete `storage/` folder if starting clean)
3. Use Postman, curl, or any HTTP client

**Important:** All commands run from the repository root (D:\LAN2), not from the `backend` folder.

---

## Test Journey 1: First-Admin Setup (One-time)

**Goal:** Create the first admin account

**Steps:**
1. Open command prompt in repository root (D:\LAN2)
2. Run: `.venv\Scripts\python backend\setup.py`
3. Enter admin username (e.g., `admin`)
4. Enter password (at least 8 characters, e.g., `admin123`)
5. Confirm password

**Expected Result:**
- ✅ Success message shown
- ✅ Admin account created
- ✅ Running setup again should fail with "already initialized"

---

## Test Journey 2: Admin Login

**Goal:** Admin can log in and access protected endpoints

**Start the server first:**
```powershell
.venv\Scripts\python -m uvicorn backend.app.main_v2:create_app --factory --port 8454
```

**Steps:**
1. Login:
   - POST `http://localhost:8454/api/login`
   - Body: `{"username": "admin", "password": "admin123"}`

2. Access admin endpoint (use the cookie from login):
   - GET `http://localhost:8454/api/users`

**Expected Result:**
- ✅ Login returns 200 with user info
- ✅ `/api/users` returns list of users (at least the admin)

---

## Test Journey 3: Create Users (Different Roles)

**Goal:** Admin can create users with different roles

**Steps:**
1. Login as admin (see Journey 2)

2. Create officer:
   - POST `http://localhost:8454/api/users`
   - Body: `{"username": "officer1", "password": "officer123", "role": "officer"}`

3. Create guest:
   - POST `http://localhost:8454/api/users`
   - Body: `{"username": "guest1", "password": "guest123", "role": "guest"}`

4. List users:
   - GET `http://localhost:8454/api/users`

**Expected Result:**
- ✅ Both users created successfully
- ✅ User list shows all 3 users (admin, officer1, guest1)
- ✅ All users are active by default

---

## Test Journey 4: Permission Testing

**Goal:** Verify different roles have correct access

**Test 4a: Officer Access**
1. Login as officer1
2. Try to list users: GET `/api/users`
   - **Expected:** ❌ 403 Forbidden (officers can't manage users)
3. Access own profile: GET `/api/me`
   - **Expected:** ✅ 200 OK (can see own profile)

**Test 4b: Guest Access**
1. Login as guest1
2. Try to list users: GET `/api/users`
   - **Expected:** ❌ 403 Forbidden
3. Try to access data: GET `/api/data?period=annual`
   - **Expected:** ❌ 403 Forbidden (guests have no clinical data access)
4. Access own profile: GET `/api/me`
   - **Expected:** ✅ 200 OK

**Test 4c: Admin Access**
1. Login as admin
2. Access users: GET `/api/users`
   - **Expected:** ✅ 200 OK
3. Access data: GET `/api/data?period=annual`
   - **Expected:** ✅ 200 OK (or 500/503 if data sources not configured - that's fine)

---

## Test Journey 5: BEH-03 - Deactivated Account

**Goal:** Deactivated users immediately lose access

**Steps:**
1. Login as officer1 and keep the session
2. Verify access works: GET `/api/me` → ✅ 200 OK
3. In another session, login as admin
4. Admin deactivates officer1:
   - PUT `http://localhost:8454/api/users/officer1/deactivate`
5. Go back to officer1's session and try: GET `/api/me`

**Expected Result:**
- ✅ Officer1 deactivation succeeds
- ✅ Officer1's next request returns ❌ 401 Unauthorized (immediate session invalidation)
- ✅ Officer1 cannot log in again (login returns 401)

**Reactivate:**
- Admin can reactivate: PUT `/api/users/officer1/activate`
- Officer1 can now log in again

---

## Test Journey 6: Password Management

**Goal:** Users can change own password, admins can reset any password

**Test 6a: Self-Service Password Change**
1. Login as officer1
2. Change own password:
   - PUT `http://localhost:8454/api/users/me/password`
   - Body: `{"current_password": "officer123", "new_password": "newpass123"}`
3. Logout and login with new password

**Expected Result:**
- ✅ Password change succeeds
- ✅ Can login with new password
- ✅ Cannot login with old password

**Test 6b: Admin Password Reset**
1. Login as admin
2. Reset guest1 password:
   - PUT `http://localhost:8454/api/users/guest1/password`
   - Body: `{"new_password": "resetpass123"}`
3. Guest1 can now login with new password

**Expected Result:**
- ✅ Admin can reset any user's password without knowing current password
- ✅ User can login with new password immediately

---

## Test Journey 7: Audit Log Verification

**Goal:** Admin can view audit trail of all actions

**Steps:**
1. Login as admin
2. Query audit logs:
   - GET `http://localhost:8454/api/admin/audit`
3. Export audit logs:
   - GET `http://localhost:8454/api/admin/audit/export?format=csv`

**Expected Result:**
- ✅ Audit logs show all previous actions:
  - First-admin setup
  - All logins (success and failures)
  - User creations
  - User deactivations
  - Password changes
  - Logouts
- ✅ Each log entry shows: timestamp, actor, action, target, result
- ✅ CSV export downloads successfully

**Filter Example:**
- GET `/api/admin/audit?actor=officer1` - Shows only officer1's actions
- GET `/api/admin/audit?action=login` - Shows only login events

---

## Test Journey 8: Session Timeout

**Goal:** Sessions expire after inactivity

**Steps:**
1. Login as any user
2. Access endpoint immediately: GET `/api/me` → ✅ Works
3. Wait 16 minutes (default timeout is 15 minutes)
4. Try accessing again: GET `/api/me`

**Expected Result:**
- ✅ After 15 minutes: ❌ 401 Unauthorized (session expired)
- ✅ Must login again to get new session

---

## Quick Reference: Access Matrix

| Endpoint | Admin | Officer | Guest |
|----------|-------|---------|-------|
| POST /api/login | ✅ | ✅ | ✅ |
| GET /api/me | ✅ | ✅ | ✅ |
| POST /api/logout | ✅ | ✅ | ✅ |
| GET /api/data | ✅ | ✅ | ❌ |
| GET /api/users | ✅ | ❌ | ❌ |
| POST /api/users | ✅ | ❌ | ❌ |
| PUT /api/users/{user}/deactivate | ✅ | ❌ | ❌ |
| PUT /api/users/{user}/activate | ✅ | ❌ | ❌ |
| PUT /api/users/me/password | ✅ | ✅ | ✅ |
| PUT /api/users/{user}/password | ✅ | ❌ | ❌ |
| GET /api/admin/audit | ✅ | ❌ | ❌ |

---

## Cleanup Audit Logs (Optional)

**When:** After testing or periodically

**Steps:**
1. Open command prompt in repository root (D:\LAN2)
2. Run: `.venv\Scripts\python backend\audit_cleanup.py`
3. Or specify retention: `.venv\Scripts\python backend\audit_cleanup.py --retention-days 30`

**Expected Result:**
- ✅ Old audit logs removed
- ✅ Message shows how many records deleted

---

## Troubleshooting

**Problem: First-admin setup says "already initialized"**
- Solution: To start fresh, delete the `storage/` folder entirely, then run setup again
- Warning: This deletes all users and audit logs

**Problem: 401 Unauthorized on all requests**
- Check cookie is being sent with requests
- Try logging in again
- Check session hasn't expired

**Problem: Officer can't access clinical data (403)**
- This is correct if data sources are not configured
- Check error message - should mention permissions or data sources

**Problem: Audit logs not showing**
- Login as admin (only admins can view audit logs)
- Check `storage/audit.db` file exists

**Problem: Commands fail with "module not found"**
- Ensure you're running commands from repository root (D:\LAN2), not from `backend/` folder
- Verify virtual environment is activated or use `.venv\Scripts\python` as shown

---

## Success Criteria

✅ First-admin setup works once and blocks second attempt  
✅ Admin can create users with all three roles  
✅ Permissions enforced correctly per access matrix  
✅ Deactivated accounts immediately lose access (BEH-03)  
✅ Single role per user (BEH-04 - enforced by system)  
✅ Password changes work (self-service and admin reset)  
✅ Audit logs capture all actions  
✅ Sessions expire after 15 minutes of inactivity  

**If all checkmarks pass, Phase 3 UAT is successful! ✅**
