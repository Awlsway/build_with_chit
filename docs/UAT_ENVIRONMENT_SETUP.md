# UAT Environment Setup - Critical Configuration Guide

**Created:** 14 December 2026  
**Purpose:** Prevent repeated configuration issues during UAT testing  
**Lesson Learned From:** Phase 10 UAT testing session

---

## 🚨 Critical Lesson Learned

**Problem Encountered:**
During Phase 10 UAT testing, the dashboard displayed:
- ❌ "Loading failed"
- ❌ "COM operation failed (0x80040e4d)"
- ❌ "MIS data source not loaded"

**Root Cause:**
Database passwords were **NOT configured** via environment variables before starting the backend server.

**Impact:**
- Testing blocked for 30+ minutes
- Dashboard appeared broken (but was actually just misconfigured)
- Confusion about whether Phase 10 packaging broke the application

---

## ✅ The Solution: Environment Variables

**The LAN Dashboard NEVER hardcodes database passwords.** Passwords must be provided via environment variables.

### Required Environment Variables

| Variable | Purpose | Required? | Example Value |
|----------|---------|-----------|---------------|
| `LAN_MIS_PASSWORD` | Password for MIS database | Only if encrypted | `gf2026` |
| `LAN_LMIS_PASSWORD` | Password for LMIS database | Only if encrypted | `abc123` |

---

## 🛠️ How to Configure Before UAT Testing

### For Development/UAT Testing (PowerShell)

**Set environment variables BEFORE starting the backend:**

```powershell
# Set passwords (adjust based on your actual passwords)
$env:LAN_MIS_PASSWORD = "gf2026"
$env:LAN_LMIS_PASSWORD = ""  # Empty if not encrypted

# Start backend
cd D:\LAN2\backend
python run_server.py
```

### For Production Deployment (Windows Service)

**Option A: User-level environment variables (recommended for testing)**
```powershell
# PowerShell (current session only)
$env:LAN_MIS_PASSWORD = "gf2026"

# PowerShell (persistent for current user)
[System.Environment]::SetEnvironmentVariable('LAN_MIS_PASSWORD', 'gf2026', 'User')
```

**Option B: System-level environment variables (recommended for production)**
```powershell
# Requires Administrator
setx LAN_MIS_PASSWORD "gf2026" /M
```

**Option C: Service configuration (most secure for production)**
- Configure in WinSW service XML
- Or use Windows Service account environment variables

---

## 📋 Pre-UAT Checklist

**Before starting ANY UAT testing session:**

- [ ] **1. Check if databases are encrypted**
  - Open database in Microsoft Access
  - If it prompts for password → encrypted
  - If it opens directly → not encrypted

- [ ] **2. Identify the passwords**
  - MIS database password: `________`
  - LMIS database password: `________`

- [ ] **3. Set environment variables**
  ```powershell
  $env:LAN_MIS_PASSWORD = "your_password_here"
  $env:LAN_LMIS_PASSWORD = "your_password_here"  # or omit if not encrypted
  ```

- [ ] **4. Verify environment variables are set**
  ```powershell
  echo $env:LAN_MIS_PASSWORD
  echo $env:LAN_LMIS_PASSWORD
  ```

- [ ] **5. Start backend server**
  ```powershell
  cd D:\LAN2\backend
  python run_server.py
  ```

- [ ] **6. Check backend logs for successful data loading**
  ```powershell
  # Look for "Data sources loaded" or similar success message
  # Look for NO "COM operation failed" errors
  ```

- [ ] **7. Start frontend (if testing UI)**
  ```powershell
  cd D:\LAN2\frontend
  npm run dev
  ```

- [ ] **8. Verify dashboard loads data**
  - Open http://localhost:5173
  - Log in
  - Clinical KPIs tab should show data (not "Loading failed")

---

## 🔍 Troubleshooting: "COM operation failed (0x80040e4d)"

**If you see this error, check in this order:**

### 1. Environment Variables Not Set
**Symptom:** Error immediately on startup
**Check:**
```powershell
echo $env:LAN_MIS_PASSWORD
echo $env:LAN_LMIS_PASSWORD
```
**Fix:** Set the environment variables and restart backend

### 2. Wrong Password
**Symptom:** Error immediately on startup
**Check:** Try opening database in Access with the password
**Fix:** Use the correct password

### 3. Database Files Locked
**Symptom:** Works sometimes, fails other times
**Check:**
```powershell
# Check for lock files
ls D:\LAN2\database\*.laccdb

# Check if Access is running
tasklist | findstr MSACCESS
```
**Fix:** Close Microsoft Access and delete .laccdb files

### 4. ACE Driver Not Installed
**Symptom:** Error on clean machines
**Check:** See docs/deployment/TROUBLESHOOTING_GUIDE.md
**Fix:** Install Microsoft 365 Access Runtime x64

---

## 📚 Reference: Configuration System

The LAN Dashboard uses a **3-layer configuration system**:

1. **Environment variables** (HIGHEST PRIORITY) ← **Passwords here**
2. **config.toml file** ← **Paths here**
3. **Safe defaults** (LOWEST PRIORITY)

**Why passwords are NOT in config.toml:**
- Security: config.toml is committed to git
- Passwords in git = security risk
- Environment variables = secure, not in git

**From CONFIGURATION.md:**
> **Never put passwords in config.toml**. Use environment variables:
> - `LAN_MIS_PASSWORD` - MIS database password (if required)
> - `LAN_LMIS_PASSWORD` - LMIS database password (if required)

---

## 🎯 For Phase 10 Clean Machine UAT

**When performing Phase 10 UAT on clean Windows machines:**

1. **Install prerequisites:**
   - Microsoft 365 Access Runtime x64
   - .NET Framework 4.6.1+

2. **Copy deployment package** to clean machine

3. **BEFORE running install.ps1:**
   ```powershell
   # Set passwords first!
   $env:LAN_MIS_PASSWORD = "gf2026"
   $env:LAN_LMIS_PASSWORD = ""  # or your LMIS password
   ```

4. **Run installation:**
   ```powershell
   cd "C:\Program Files\LAN Dashboard\deployment\scripts"
   .\install.ps1
   ```

5. **Service will inherit environment variables** from installation session

**Alternative:** Configure passwords in service XML before installation (see Phase 10 documentation)

---

## 📊 Configuration Quick Reference

**Current Project Configuration:**

| Database | File | Encrypted? | Password | Environment Variable |
|----------|------|------------|----------|---------------------|
| MIS | D:\LAN2\database\LMY6.accdb | ✅ Yes | `gf2026` | `LAN_MIS_PASSWORD` |
| LMIS | D:\LAN2\database\LPB6.accdb | ❌ No | (none) | Not needed |

**Note:** "L" prefix in filename means "unencrypted copy" but in this case, LMY6.accdb IS still encrypted. Always verify by trying to open the file.

---

## 🔒 Security Best Practices

**For Development/UAT:**
- ✅ Use session environment variables (`$env:VAR = "value"`)
- ✅ Store actual passwords in password manager
- ✅ Document which databases require passwords
- ❌ Never commit passwords to git
- ❌ Never put passwords in config.toml

**For Production:**
- ✅ Use Windows Service environment variables
- ✅ Use Windows Credential Manager or DPAPI
- ✅ Restrict access to config files and scripts
- ✅ Document password rotation procedures
- ❌ Never use obvious passwords ("password", "123456", etc.)

---

## 📝 Testing Documentation Updates

**This lesson learned should be incorporated into:**

1. **Phase 10 UAT Guide** (docs/phase_10/UAT_GUIDE.md)
   - Add "Configure Environment Variables" as Step 0
   - Include password configuration in prerequisites

2. **Installation Guide** (docs/deployment/INSTALLATION_GUIDE.md)
   - Add environment variable configuration section
   - Add troubleshooting for COM error 0x80040e4d

3. **Administrator Manual** (docs/deployment/ADMINISTRATOR_MANUAL.md)
   - Add environment variable management section
   - Document password change procedures

4. **All Future UAT Guides**
   - Include environment variable checklist in prerequisites
   - Add "verify data loads" as first UAT step

---

## ✅ Verification Checklist

**After configuring environment variables, verify setup is correct:**

```powershell
# 1. Check environment variables are set
echo "MIS password set: $($env:LAN_MIS_PASSWORD -ne $null)"
echo "LMIS password set: $($env:LAN_LMIS_PASSWORD -ne $null)"

# 2. Start backend
cd D:\LAN2\backend
python run_server.py

# 3. In another terminal, check health
curl http://localhost:8000/api/health

# 4. Check data sources status (should not show errors)
curl http://localhost:8000/api/data-sources/status

# 5. Open dashboard and verify data loads
start http://localhost:5173
```

**Expected Results:**
- ✅ Backend starts without COM errors in logs
- ✅ Health check returns 200 OK
- ✅ Dashboard shows Clinical KPIs data (not "Loading failed")
- ✅ All tabs load successfully

---

## 🚀 Summary

**Key Takeaway:** 
> **ALWAYS configure database password environment variables BEFORE starting the backend server or running UAT tests.**

**This prevents:**
- ❌ "COM operation failed" errors
- ❌ "Data source not loaded" errors
- ❌ Confusion about whether the application is broken
- ❌ Wasted UAT testing time

**Remember:**
1. Passwords = Environment Variables (NEVER in config.toml or git)
2. Set passwords BEFORE starting backend
3. Verify data loads BEFORE starting UAT
4. Document passwords securely for testers

---

**Document Owner:** Project Lead  
**Last Updated:** 14 December 2026  
**Related Documents:**
- docs/CONFIGURATION.md
- docs/deployment/INSTALLATION_GUIDE.md
- docs/deployment/TROUBLESHOOTING_GUIDE.md
- docs/phase_10/UAT_GUIDE.md
