# Phase 10: Installation & Packaging - Requirements Analysis

**Project:** LAN Dashboard Rebuild  
**Analysis Date:** December 2026  
**Status:** 90 requirements identified across 5 domains  
**Sources:** PHASE_10_SUMMARY.md, 04_Migration_Roadmap.md, PHASE_1_CLOSURE.md, ACCESS_PREREQUISITE_SUPPORT_REVIEW.md

---

## Executive Summary

Phase 10 has **90 discrete requirements** to transform the development codebase into a production-ready deployment package.

**Critical Blockers (Must complete before deployment):**
1. Clean Installation Test (deferred from Phase 1)
2. ACE Driver offline preparation and license compliance
3. Offline installation capability
4. Complete documentation set

**Key Deliverable:** Installation package that passes clean installation testing on 2+ fresh Windows machines.

---

## 1. FUNCTIONAL REQUIREMENTS (8 areas)

### FR-1: PyInstaller Backend Packaging (Must-Have)
Bundle Python 3.11.9 x64 and all dependencies into standalone executable.
- Include all hidden imports (uvicorn, FastAPI, cryptography, bcrypt)
- Include schemas directory and resources/target.csv
- Entry point: run_server.py
- Target size: 50-100 MB

### FR-2: Frontend Production Build (Must-Have)
Production-optimized React build with Vite.
- Minify JavaScript/CSS
- Optimize assets
- Output to frontend/dist/

### FR-3: Windows Service Configuration (Must-Have)
WinSW 2.12.0 service wrapper (proven in Phase 1).
- Service name: LANDashboard
- Automatic startup
- Failure recovery: restart after 1 minute
- Run under dedicated standard account

### FR-4: Automated Installation (Must-Have)
PowerShell script with validation.
- System requirements check
- ACE driver prerequisite check
- Service installation
- Database initialization
- Configuration file creation
- Firewall rule (port 8000 HTTPS)
- Shortcuts

### FR-5: Automated Uninstallation (Must-Have)
Clean removal with optional data preservation.

### FR-6: Configuration Management (Must-Have)
Externalized config.toml with environment variable support.

### FR-7: Database Initialization (Must-Have)
Auto-create accounts.db, audit.db, supervision.db, outreach.db, backup_catalog.db

### FR-8: Update Mechanism (Should-Have)
In-place updates without full reinstall.

---

## 2. TECHNICAL REQUIREMENTS (5 areas)

### TR-1: PyInstaller Optimization
All runtime dependencies bundled, tested on clean machine.

### TR-2: Windows Service Integration
.NET Framework 4.6.1+ required, service account permissions configured.

### TR-3: Security Requirements
HTTPS, bcrypt, DPAPI, AES-256-GCM, session auth, RBAC, audit logging.

### TR-4: Database Requirements
SQLite in .private/ with WAL mode, foreign keys, schema versioning.

### TR-5: File System Layout
Standard deployment structure (see detailed structure in full requirements).

---

## 3. DEPLOYMENT REQUIREMENTS (6 areas)

### DR-1: Target Platform Support
Windows 10/11, Server 2019/2022 (x64 only).

### DR-2: System Prerequisites
- **Microsoft 365 Access Runtime x64** (ACE 16.0 provider) - CRITICAL
- .NET Framework 4.6.1+
- 2 GB RAM minimum
- 500 MB disk space

### DR-3: ACE Driver Deployment (CRITICAL - Deferred from Phase 1)
- Source: Microsoft 365 Access Runtime x64 (not 2016 redistributable - EOL)
- Office compatibility check required
- License terms review required
- **Service use limitation documented (owner-accepted risk)**

### DR-4: Offline Installation Support (BLOCKER - Deferred from Phase 1)
Installation without internet using ODT offline payload.

### DR-5: Installation Location
Default: C:\Program Files\LAN Dashboard\ (custom path supported)

### DR-6: Firewall Configuration
TCP port 8000 HTTPS, local subnet scope.

---

## 4. TESTING REQUIREMENTS (7 areas)

### TEST-1: Clean Installation Test (BLOCKER - Deferred from Phase 1)
**NOT PASSED in Phase 1 - Must complete**
- Fresh Windows VM (no Python/Node.js)
- Install prerequisites (ACE, .NET)
- Run install.ps1
- Verify all functionality
- Test on 2+ machines (Windows 10/11, Server)
- Verify service auto-starts on reboot

### TEST-2: Offline Installation Test
Installation with network disabled.

### TEST-3: Upgrade/Update Test
In-place update preserves data.

### TEST-4: Uninstall Test
Clean removal verification.

### TEST-5: PyInstaller Bundle Verification
Test on machine without Python.

### TEST-6: Security Verification
All security features operational.

### TEST-7: Performance Verification
Phase 1 baseline: 0.734s encrypted read, ~0.5s API, ~54 MiB memory.

---

## 5. DOCUMENTATION REQUIREMENTS (6 areas)

### DOC-1: Installation Guide
Step-by-step with screenshots.

### DOC-2: Configuration Reference
Complete config.toml documentation.

### DOC-3: Administrator Manual
Operations guide (service management, user admin, backups).

### DOC-4: Troubleshooting Guide
Common issues and resolutions.

### DOC-5: System Requirements Document
Formal specification including ACE driver limitation.

### DOC-6: Update Guide
How to update existing installations.

---

## 6. PHASE 1 DEFERRED ITEMS (MUST COMPLETE - 4 areas)

### DEFERRED-1: Clean Installation Test (BLOCKER)
**Status:** NOT PASSED - Required before deployment
- This is TEST-1 expanded
- Must document offline prerequisites
- Must verify service startup before first logon

### DEFERRED-2: Before-First-Logon Timing
**Status:** Unproved
- Verify service starts before user logon
- Part of TEST-1 service verification

### DEFERRED-3: ACE Driver Support Limitation (Documented Risk)
**Status:** Owner accepted risk; must be documented
- Include limitation notice in all deployment docs
- State: "Service use of ACE driver not fully Microsoft-supported"
- Do not represent as Microsoft-approved

### DEFERRED-4: Driver Installer and License Terms (Must-Have)
**Status:** Not completed
- Review Microsoft 365 Access Runtime license terms
- Verify distribution rights
- Prepare offline ODT payload
- Include official notices

---

## 7. SUCCESS CRITERIA (12 criteria)

Phase 10 complete when ALL are met:

✅ **SC-1:** Backend packaged as standalone .exe  
✅ **SC-2:** Service configuration working  
✅ **SC-3:** Installation automation complete  
✅ **SC-4:** Uninstallation working  
✅ **SC-5:** Configuration externalized  
✅ **SC-6:** Database initialization automated  
✅ **SC-7:** Update mechanism implemented  
✅ **SC-8:** Documentation complete  
✅ **SC-9:** **Clean installation testing passed (BLOCKER)**  
✅ **SC-10:** Offline installation verified  
✅ **SC-11:** License compliance verified  
✅ **SC-12:** Security verification passed  

---

## 8. TIMELINE ESTIMATE

**Total Effort:** 8-12 days

**Critical Path:**
Backend Packaging → Service Config → Installation Scripts → Clean Testing

**Parallel Opportunities:**
- Frontend build during backend packaging
- Documentation during implementation

---

## 9. KEY CONSTRAINTS

- **Single Developer:** No peer review (owner reviews)
- **ACE Driver Limitation:** Service use not Microsoft-supported (documented risk)
- **Windows Only:** No cross-platform support
- **64-bit Only:** No 32-bit support

---

## 10. ACCEPTANCE

Phase 10 passes when:
1. All 12 Success Criteria met
2. All 4 Phase 1 Deferred Items completed
3. All 7 Testing Requirements pass
4. All 6 Documentation Requirements delivered
5. **Clean Installation Test passes on 2+ machines (BLOCKER)**
6. Owner UAT approval received

---

**Next Step:** System Design (Step 2)
