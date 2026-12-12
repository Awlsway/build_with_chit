# Phase 10: Installation & Packaging

**Status:** 📋 Planning Required  
**Prerequisites:** ✅ Phases 1-9 Complete  
**Next Phase After:** Phase 9 (Backup & Restore System)  
**Date:** December 11, 2026

---

## Overview

Phase 10 focuses on making the completed LAN Dashboard system deployable as a standalone Windows application with professional installation, service management, and update capabilities.

**Goal:** Transform the development codebase into a production-ready deployment package that can be installed on target machines without requiring Python, Node.js, or development tools.

---

## Current State Analysis

### ✅ What's Complete (Phases 1-9)

**Backend (Python/FastAPI):**
- Core infrastructure and configuration
- Identity, authentication, authorization
- MIS/LMIS data loading with snapshots
- 98 clinical KPIs + logistics + cross-checks + targets (461 tests passing)
- Client Services, Documents, Supervision modules
- Outreach phone integration
- Complete backup/restore system

**Frontend (React/TypeScript):**
- 5 core reports with charts and exports
- Supporting module UIs
- Mobile-responsive design
- Print layouts

**Security & Operations:**
- Role-based access control
- Audit logging
- DPAPI-protected credentials
- Encrypted backups (AES-256)

### 🎯 What Phase 10 Needs to Deliver

**Installation Package** that includes:
1. Backend executable (no Python required)
2. Frontend static assets
3. Windows service configuration
4. Installation scripts
5. Database initialization
6. Configuration management
7. Update mechanism

---

## Phase 10 Scope (Based on Roadmap)

### 1. Backend Packaging (PyInstaller)

**Objective:** Create standalone backend.exe that runs without Python installation

**Tasks:**
- Configure PyInstaller spec file
- Bundle all Python dependencies
- Include cryptography libraries (for DPAPI, AES-256)
- Include database drivers (pyodbc for Access)
- Optimize bundle size
- Test on clean Windows machine (no Python)

**Deliverable:** `lan-dashboard-backend.exe` (~50-100 MB)

### 2. Frontend Build Optimization

**Objective:** Production-optimized React build

**Tasks:**
- Configure Vite production build
- Minify JavaScript/CSS
- Optimize assets (images, fonts)
- Configure base path for relative URLs
- Generate source maps (optional)

**Deliverable:** `frontend/dist/` directory with optimized static files

### 3. Windows Service Configuration (WinSW)

**Objective:** Run backend as Windows service (starts on boot, restarts on failure)

**Tasks:**
- Create WinSW XML configuration
- Configure service name, description
- Set startup mode (automatic)
- Configure failure recovery (restart after 1 min)
- Set log rotation
- Test service install/uninstall/start/stop

**Deliverable:** `lan-dashboard-service.xml` and `winsw.exe`

### 4. Installation Scripts

**Objective:** Automated installation and setup

**Tasks:**
- PowerShell installation script
- System requirements validation (Windows version, .NET Framework)
- Service installation
- Firewall configuration (port 8000)
- Database initialization
- Configuration file creation
- Desktop shortcut creation
- Start menu entry

**Deliverable:** `install.ps1` and `uninstall.ps1`

### 5. Configuration Management

**Objective:** Externalized configuration for different environments

**Tasks:**
- Production-ready config.toml template
- Environment variable support
- Secure credential storage guidance
- Configuration validation on startup
- Migration guide from development to production

**Deliverable:** `config.production.toml` template

### 6. Database Initialization

**Objective:** Automated database setup

**Tasks:**
- Schema creation scripts
- Initial data seeding (first admin setup)
- Database migration scripts (for future updates)
- Backup/restore verification
- Database path configuration

**Deliverable:** `init-database.ps1`

### 7. Update Mechanism

**Objective:** In-place updates without full reinstall

**Tasks:**
- Version comparison logic
- Backup before update
- Stop service, replace files, restart service
- Rollback on failure
- Update notification system

**Deliverable:** `update.ps1` and version manifest

### 8. Documentation

**Objective:** Deployment and operations guides

**Tasks:**
- Installation guide (step-by-step)
- System requirements document
- Configuration reference
- Troubleshooting guide
- Administrator manual
- Update procedures

**Deliverable:** `docs/INSTALLATION_GUIDE.md` and related docs

### 9. Clean Installation Testing (Deferred from Phase 1)

**Objective:** Verify installation on fresh Windows machine

**Tasks:**
- Test on Windows Server 2019/2022
- Test on Windows 10/11
- Verify service startup
- Verify database initialization
- Verify frontend access
- Verify backup system
- Document any issues

**Deliverable:** Clean installation test report

---

## Technical Considerations

### PyInstaller Configuration

**Key Challenges:**
- **Cryptography libraries:** DPAPI, AES-256 require correct DLL bundling
- **pyodbc:** Access database driver requires ODBC configuration
- **FastAPI:** ASGI server must be bundled correctly
- **Hidden imports:** Some modules need explicit inclusion

**Solution Approach:**
- Use `--hidden-import` for implicit dependencies
- Bundle cryptography DLLs explicitly
- Test on machine without Python to catch missing dependencies

### Windows Service Management

**Using WinSW (Windows Service Wrapper):**
- Wraps any executable as Windows service
- No .NET code required in application
- XML-based configuration
- Built-in log rotation and restart policies

**Configuration Example:**
```xml
<service>
  <id>LANDashboard</id>
  <name>LAN Dashboard</name>
  <description>LAN Dashboard Backend Service</description>
  <executable>lan-dashboard-backend.exe</executable>
  <arguments>--config config.toml</arguments>
  <log mode="roll-by-size">
    <sizeThreshold>10240</sizeThreshold>
    <keepFiles>8</keepFiles>
  </log>
</service>
```

### File Structure

**Deployment Package Structure:**
```
lan-dashboard/
├── backend/
│   ├── lan-dashboard-backend.exe     # PyInstaller bundle
│   ├── config.toml                   # Configuration
│   └── .private/                     # Databases, backups
│       ├── accounts.db
│       ├── audit.db
│       ├── supervision.db
│       ├── outreach.db
│       └── backups/
├── frontend/
│   └── dist/                         # React build
│       ├── index.html
│       ├── assets/
│       └── ...
├── service/
│   ├── winsw.exe
│   └── lan-dashboard-service.xml
├── scripts/
│   ├── install.ps1
│   ├── uninstall.ps1
│   ├── update.ps1
│   └── init-database.ps1
└── docs/
    ├── INSTALLATION_GUIDE.md
    └── ...
```

---

## Success Criteria

Phase 10 is complete when:

1. ✅ Backend packaged as standalone .exe
2. ✅ Frontend built for production
3. ✅ Windows service configured and tested
4. ✅ Installation scripts work on clean Windows machine
5. ✅ Configuration externalized and documented
6. ✅ Database initialization automated
7. ✅ Update mechanism implemented and tested
8. ✅ All documentation complete
9. ✅ Clean installation testing passed on 2+ machines

---

## Estimated Timeline

**Total Effort:** 8-12 days

| Task | Effort | Priority |
|------|--------|----------|
| Backend Packaging | 2-3 days | High |
| Frontend Build | 1 day | High |
| Windows Service | 1 day | High |
| Installation Scripts | 2-3 days | High |
| Configuration | 1 day | Medium |
| Database Init | 1 day | Medium |
| Update Mechanism | 1-2 days | Medium |
| Documentation | 1-2 days | Medium |
| Testing | 2 days | High |

**Parallel Work Opportunities:**
- Frontend build can happen while backend packages
- Documentation can be written while scripts are developed
- Testing reveals issues to fix in earlier tasks

---

## Risks & Mitigation

### Risk 1: PyInstaller Bundle Size
**Issue:** Backend bundle could be 100+ MB  
**Mitigation:** Accept size or use PyInstaller optimization flags

### Risk 2: Missing Dependencies on Target Machine
**Issue:** DLLs or system components not bundled  
**Mitigation:** Test on completely clean VM, document system requirements

### Risk 3: Access Database Compatibility
**Issue:** 32-bit vs 64-bit Access driver issues  
**Mitigation:** Bundle appropriate pyodbc version, document requirements

### Risk 4: DPAPI Key Portability
**Issue:** DPAPI credentials tied to Windows user account  
**Mitigation:** Document credential migration process, provide reset script

### Risk 5: Service Permissions
**Issue:** Service may not have file/network access  
**Mitigation:** Configure service account with correct permissions

---

## Dependencies (External)

**Required on Target Machine:**
- Windows 10/11 or Windows Server 2019/2022
- Microsoft Access Database Engine (for MIS/LMIS reading)
- .NET Framework 4.6.1+ (for WinSW)
- 2 GB RAM minimum
- 500 MB disk space (more for backups)

**Not Required:**
- Python (bundled in .exe)
- Node.js (frontend is static files)
- Visual Studio or development tools

---

## Next Steps After Phase 10

**Phase 11:** Training Materials  
**Phase 12:** Production Deployment

---

## Questions for Planning

1. **Target Windows version?** (Windows 10/11, Server 2019/2022?)
2. **Service account?** (Local System, Network Service, or dedicated account?)
3. **Installation location?** (Program Files, custom path?)
4. **Firewall rules?** (Allow inbound on port 8000?)
5. **Update frequency?** (Manual vs. automatic checks?)
6. **Backup schedule?** (Already configured: daily 5:00 PM)
7. **Database location?** (Application data vs. custom path?)

---

**Status:** Ready to begin Phase 10 planning and implementation  
**Last Updated:** December 11, 2026
