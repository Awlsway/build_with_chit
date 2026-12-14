# Phase 10 Execution Plan: Installation & Packaging

**Version:** 1.0  
**Date:** 11 December 2026  
**Status:** Draft - Awaiting Owner Approval  
**Phase:** 10 of 12  
**Prepared by:** Claude Code

---

## Executive Summary

**Goal:** Transform the LAN Dashboard from a development codebase into a production-ready Windows deployment package. Deliver automated installation, service configuration, and complete operational documentation. Close Phase 1 deferred item (clean installation testing).

**Current State:** Phase 9 (Complete Backup and Recovery) accepted and merged to master. All backend services operational (Phases 1-5), UI complete (Phase 6), supporting modules functional (Phase 7), Outreach integration live (Phase 8), backup/restore verified (Phase 9). Development codebase runs successfully in development environment with Python/Node.js tooling.

**Scope:** 8 work packages building production deployment capability:
- **Part A: PyInstaller Backend Packaging** (2-3 days)
- **Part B: Frontend Production Build** (1-2 days)
- **Part C: Installation Scripts & Configuration** (2-3 days)
- **Part D: Service Integration & Windows Configuration** (1-2 days)
- **Part E: Database Initialization Scripts** (1-2 days)
- **Part F: Documentation Suite** (2-3 days)
- **Part G: Clean Installation Testing** (2-3 days) - **BLOCKER FROM PHASE 1**
- **Part H: Integration Testing & UAT** (2-3 days)

**Timeline Estimate:** 8-12 days (single developer, some parallel opportunities)

**Key Deliverables:**
- PyInstaller executable bundle (50-100 MB, Python 3.11.9 x64)
- Optimized frontend production build (~1 MB, 3-chunk split)
- PowerShell installation automation (install.ps1, uninstall.ps1)
- Windows service configuration (WinSW 2.12.0, proven in Phase 1)
- Database initialization with first-admin setup
- Complete documentation (6 guides: Installation, Administrator, Configuration, Troubleshooting, System Requirements, Upgrade)
- **Clean installation verification on 2+ fresh machines (Phase 1 deferred item)**
- Deployment package ready for Phase 11 pilot

**Critical Constraints:**
- ✋ **PHASE 1 DEFERRED BLOCKER** - Clean installation test NOT PASSED, required before deployment
- ✋ **ACE DRIVER PREREQUISITE** - Microsoft 365 Access Runtime x64 required, offline preparation needed
- ✋ **LICENSE COMPLIANCE** - Review ACE redistribution rights, service-use limitation documented
- ✋ **NATIVE EVIDENCE REQUIRED** - Real Windows testing (not fixtures), 2+ clean machines
- ✋ **SECURITY** - HTTPS required, no insecure fallback, service account permissions
- ✋ **NO PYTHON/NODE DEPENDENCY** - Target machines must NOT require Python or Node.js installation

---

## Phase 10 Overview

### Goal Statement

Package the LAN Dashboard for production deployment: bundle Python backend into standalone executable, optimize frontend assets, automate installation/uninstallation, configure Windows service, provide complete operational documentation, and **pass clean installation testing on fresh machines** (Phase 1 deferred requirement).

This phase delivers a self-contained deployment package installable by Windows administrators on target PCs without Python, Node.js, or development tooling. It closes the critical Phase 1 gap: verification that the system installs and operates correctly on clean machines.

### Dependencies (Prerequisites Met)

**Phase 1 - Feasibility:** ✅ COMPLETE
- Native Windows service operation (WinSW 2.12.0 proven)
- ACE/ADO data access patterns working
- Security baseline (bcrypt, sessions, HTTPS)
- **DEFERRED**: Clean installation test, ACE driver preparation

**Phase 2 - Shared Foundations:** ✅ COMPLETE
- Configuration system (TOML + environment variables)
- Storage initialization with schema versioning
- Error handling and logging
- Protected paths (.private/, documents/)

**Phase 3 - Identity and Access:** ✅ COMPLETE
- Authentication and session management
- Role-based permissions
- First-admin setup capability

**Phase 4-9:** ✅ ALL COMPLETE
- Data access, calculations, UI, supporting modules, Outreach, backup/restore

**Additional Prerequisites:**
- Access to Phase 1 proof-of-concept code (backend/dist/ patterns)
- Access to WinSW 2.12.0 configuration from Phase 1
- Access to existing deployment documentation (D:\LAN\docs\)
- Native Windows 10/11 and Server 2019/2022 test environments
- Microsoft 365 Access Runtime installer

### Exclusions (Out of Scope for Phase 10)

**Features NOT Being Added:**
- ❌ No auto-update mechanism (manual update procedure only)
- ❌ No GUI installer wizard (PowerShell scripting approved)
- ❌ No MSI/EXE installer packaging (direct file deployment)
- ❌ No code signing certificates (operational decision for Phase 11)
- ❌ No domain Group Policy templates (future operational enhancement)
- ❌ No unattended/silent installation (interactive only)
- ❌ No 32-bit support (x64 only, per architecture decision)
- ❌ No cross-platform support (Windows-only architecture)

**Deferred to Later Phases:**
- ⏭️ Pilot deployment planning (Phase 11)
- ⏭️ Training materials (Phase 11)
- ⏭️ Production rollout (Phase 12)
- ⏭️ Post-deployment monitoring setup (Phase 12)

**Outstanding Operational Decisions:**
- ⚠️ ACE driver redistribution (license review required)
- ⚠️ Service account strategy (Local System vs dedicated account)
- ⚠️ Code signing procurement (Phase 11 decision)
- ⚠️ Update distribution mechanism (manual vs hosted)

### Current System State

**What Exists (From Phases 1-9):**
- ✅ Complete functional backend (FastAPI, Python 3.11.9)
- ✅ Complete functional frontend (React, TypeScript, Vite)
- ✅ All 5 calculation services (Clinical KPIs, Logistics, Cross-Checks, SOH, Targets)
- ✅ All 7 supporting modules (Client Services, Documents, Supervision)
- ✅ Outreach phone integration
- ✅ Complete backup/restore capability
- ✅ Development environment runs successfully

**What's Missing (Phase 10 Scope):**
- ❌ Standalone executable (requires PyInstaller packaging)
- ❌ Production-optimized frontend build
- ❌ Automated installation scripts
- ❌ Windows service configuration files
- ❌ Database initialization automation
- ❌ Operational documentation
- ❌ **Clean installation verification (Phase 1 deferred BLOCKER)**
- ❌ Deployment package structure

---

## Work Package Breakdown

### WP-10A: PyInstaller Backend Packaging & Testing

**Goal:** Bundle Python 3.11.9 backend and all dependencies into standalone Windows executable using PyInstaller. Verify executable runs on machine without Python installed.

**Duration:** 2-3 days

**Dependencies:**
- Phase 1-9 backend code complete
- Phase 1 PyInstaller proof-of-concept patterns
- Python 3.11.9 x64 installed in development environment

**Technical Scope:**

1. **PyInstaller Configuration:**
   - Create `backend/lan-dashboard.spec` file
   - Entry point: `backend/app/main.py` or dedicated `run_server.py`
   - One-directory bundle mode (not one-file, for performance)
   - Windows x64 target platform
   - Console mode (service wrapper handles window)

2. **Hidden Imports and Dependencies:**
   - Explicitly include all runtime dependencies:
     - `uvicorn`, `fastapi`, `pydantic`, `sqlalchemy`
     - `cryptography`, `bcrypt`, `python-multipart`
     - `openpyxl`, `pandas`, `win32com.client` (ADO)
     - `tomli`, `jinja2`, `python-jose`
   - Add hook files for dynamic imports if needed
   - Include C extensions and DLLs

3. **Resource Bundling:**
   - Include `app/schemas/*.json` (validation schemas)
   - Include `resources/target.csv` (target data)
   - Include `resources/98formatKPI.csv` (KPI catalog)
   - Fonts: Inter, Space Grotesk, JetBrains Mono (if bundled)
   - Preserve relative path structure in bundle

4. **Configuration File Handling:**
   - Config.toml NOT bundled (external file)
   - Support `--config` command-line argument
   - Default config path: `../config.toml` (relative to executable)
   - Environment variable support preserved

5. **Build Process:**
   - Clean previous build artifacts
   - Run PyInstaller with spec file
   - Output to `backend/dist/lan-dashboard/`
   - Executable: `lan-dashboard.exe` (~50-100 MB)
   - Verify no missing dependencies in build warnings

6. **Testing on Clean Machine:**
   - VM or PC without Python installed
   - Copy `dist/lan-dashboard/` directory
   - Create minimal `config.toml`
   - Run `lan-dashboard.exe`
   - Verify server starts on port 8000
   - Verify health endpoint responds: GET /api/health
   - Test MIS/LMIS loading with sample databases
   - Verify all API endpoints functional
   - Check working set memory (~54 MiB target from Phase 1)

7. **Troubleshooting Common Issues:**
   - Missing DLLs: add to `binaries` in spec
   - Import errors: add to `hiddenimports`
   - Resource not found: verify `datas` paths
   - Slow startup: check for unnecessary imports
   - Large bundle size: review included packages

**Deliverables:**
- `backend/lan-dashboard.spec` - PyInstaller specification
- `backend/dist/lan-dashboard/` - Bundled executable directory
- `backend/dist/lan-dashboard/lan-dashboard.exe` - Main executable
- `backend/scripts/build-backend.ps1` - Build automation script
- Build verification test results
- Clean-machine test evidence (screenshots, logs)

**Acceptance Criteria:**
- AC-1: PyInstaller builds without errors
- AC-2: Executable bundle size 50-100 MB
- AC-3: Runs on Windows 10/11 without Python installed
- AC-4: Server starts and listens on port 8000
- AC-5: Health endpoint responds correctly
- AC-6: MIS/LMIS data loads successfully
- AC-7: All API endpoints return valid responses
- AC-8: Memory usage ~54 MiB (Phase 1 baseline)
- AC-9: Startup time < 10 seconds
- AC-10: No console errors or warnings
- AC-11: Configuration file loading works
- AC-12: Resource files accessible from bundle

**Testing:**
- Build tests: PyInstaller execution, artifact verification
- Dependency tests: import verification, DLL checking
- Resource tests: file access from bundle
- Functional tests: server startup, API endpoints, database loading
- Clean machine tests: VM without Python, fresh Windows install
- Performance tests: memory usage, startup time

**Branch:** `phase-10/wp-10a`

**Estimate:** 2-3 days

---

### WP-10B: Frontend Production Build & Asset Optimization

**Goal:** Create production-optimized React build with Vite. Minimize bundle size, optimize assets, enable code splitting for efficient loading.

**Duration:** 1-2 days

**Dependencies:**
- Phase 6 frontend code complete
- Vite build configuration from development
- Node.js and npm in development environment

**Technical Scope:**

1. **Vite Production Configuration:**
   - Configure `frontend/vite.config.ts` for production
   - Set `base: '/'` for backend serving
   - Enable minification (terser or esbuild)
   - Enable CSS minimization
   - Configure chunk splitting strategy

2. **Code Splitting Strategy:**
   - Main bundle: app shell, routing, common components
   - Vendor bundle: React, React Router
   - Charts bundle: Recharts library (heavy)
   - Excel bundle: xlsx/ExcelJS (heavy)
   - Route-based lazy loading for report screens

3. **Asset Optimization:**
   - Minify JavaScript (target ES2020)
   - Minify CSS (Tailwind purge enabled)
   - Optimize images (if any embedded)
   - Remove console.log statements
   - Remove source maps from production (optional: external maps)

4. **Build Output Structure:**
   - Output directory: `frontend/dist/`
   - Entry: `index.html`
   - Assets: `assets/` directory
   - Chunk naming: `[name]-[hash].js`
   - Target size: ~1 MB uncompressed, ~320 KB gzipped

5. **Verification:**
   - Build completes without errors or warnings
   - All routes load correctly
   - API calls work (against development backend)
   - Charts render properly
   - Excel export functions
   - Mobile responsive layouts work
   - Browser compatibility (Chrome 90+, Edge 90+, Firefox 88+)

6. **Build Automation:**
   - Create `frontend/scripts/build-production.ps1`
   - Clean previous build
   - Run npm install (production dependencies only)
   - Run vite build
   - Verify output structure
   - Calculate bundle sizes

**Deliverables:**
- `frontend/dist/` - Production build output
- `frontend/dist/index.html` - Entry point
- `frontend/dist/assets/` - Optimized bundles
- `frontend/scripts/build-production.ps1` - Build automation
- Bundle size analysis report
- Browser compatibility test results

**Acceptance Criteria:**
- AC-1: Build completes successfully
- AC-2: Total bundle size ~1 MB uncompressed
- AC-3: Gzipped size ~320 KB
- AC-4: 3-5 chunk files generated
- AC-5: All routes load without errors
- AC-6: API integration works
- AC-7: Charts render correctly
- AC-8: Excel export functions
- AC-9: Mobile layouts responsive
- AC-10: Chrome/Edge/Firefox compatible
- AC-11: No console errors in production
- AC-12: index.html references correct asset paths

**Testing:**
- Build tests: Vite execution, output verification
- Size tests: bundle analysis, compression ratios
- Functional tests: routing, API calls, components
- Performance tests: load time, Time to Interactive
- Compatibility tests: multiple browsers
- Integration tests: with backend serving static files

**Branch:** `phase-10/wp-10b`

**Estimate:** 1-2 days

---

### WP-10C: Installation Scripts & Configuration Management

**Goal:** Create PowerShell installation automation for Windows administrators. Handle prerequisites, file deployment, configuration generation, and clean uninstallation.

**Duration:** 2-3 days

**Dependencies:**
- WP-10A complete (backend executable ready)
- WP-10B complete (frontend build ready)
- Phase 2 configuration patterns

**Technical Scope:**

1. **Main Installation Script (install.ps1):**
   - **Pre-flight checks:**
     - Administrator privileges required
     - Windows version (10/11, Server 2019/2022)
     - .NET Framework 4.6.1+ (for WinSW)
     - ACE driver detection (warning if missing)
     - RAM ≥ 2 GB (warning)
     - Disk space ≥ 500 MB (warning)
   - **User input collection:**
     - Installation path (default: `C:\Program Files\LAN Dashboard`)
     - MIS database path (validation: file exists, .mdb/.accdb)
     - LMIS database path (validation: file exists)
   - **File deployment:**
     - Create directory structure
     - Copy backend executable and dependencies
     - Copy frontend production build
     - Copy service configuration files
     - Copy management scripts
     - Copy documentation
   - **Firewall configuration:**
     - Create rule for port 8000 (HTTPS)
     - Domain and Private profiles only
     - Inbound TCP traffic allowed
   - **Shortcuts creation:**
     - Desktop: LAN Dashboard (https://localhost:8000)
     - Start Menu: LAN Dashboard folder with documentation links
   - **Post-install verification:**
     - Run verify-installation.ps1
     - Display installation summary
     - Show next steps

2. **Configuration Template (config.production.toml):**
   - Template with placeholders: `%INSTALL_PATH%`, `%MIS_PATH%`, `%LMIS_PATH%`
   - Replacement during installation by configure.ps1
   - Path normalization (backslashes → forward slashes for TOML)
   - Validation: TOML syntax, required keys present

3. **Configuration Script (configure.ps1):**
   - Load production template
   - Replace placeholders with user-provided paths
   - Normalize paths for TOML compatibility
   - Validate configuration:
     - Reporting year reasonable (2020-2030)
     - Database paths exist and readable
     - Port numbers valid (1-65535)
   - Write final config.toml to backend directory
   - Set appropriate file permissions

4. **Uninstallation Script (uninstall.ps1):**
   - Administrator privileges required
   - Confirm uninstallation
   - Option: Keep data or remove all
   - Stop service (if running)
   - Uninstall service
   - Remove firewall rules
   - Remove shortcuts
   - Option to backup data before removal
   - Remove installation directory (preserve data if requested)
   - Display uninstall summary

5. **Verification Script (verify-installation.ps1):**
   - 30+ automated checks:
     - Service installed and running
     - Backend executable exists
     - Frontend files exist
     - Configuration file valid
     - All 6 databases created
     - Firewall rules configured
     - HTTP endpoint responding
     - Admin account created
     - Shortcuts created
     - Log files being written
   - Color-coded output (green pass, yellow warning, red fail)
   - Summary report

6. **Error Handling and Rollback:**
   - Transaction-like pattern: track changes for rollback
   - On failure: cleanup partial installation
   - Preserve error logs
   - User-friendly error messages
   - Exit codes: 0 success, 1 error

**Deliverables:**
- `scripts/install.ps1` - Main installer (~600 lines)
- `scripts/uninstall.ps1` - Uninstaller (~350 lines)
- `scripts/configure.ps1` - Configuration wizard (~300 lines)
- `scripts/verify-installation.ps1` - Verification (~400 lines)
- `config.production.toml` - Configuration template
- Installation log samples
- Error handling test results

**Acceptance Criteria:**
- AC-1: Install.ps1 runs with administrator privileges
- AC-2: Pre-flight checks validate system requirements
- AC-3: User inputs collected and validated
- AC-4: Files deployed to correct directories
- AC-5: Configuration generated with correct paths
- AC-6: Firewall rules created successfully
- AC-7: Shortcuts created on desktop and Start Menu
- AC-8: Verification passes all checks
- AC-9: Uninstall removes all components cleanly
- AC-10: Uninstall with data preservation works
- AC-11: Error handling triggers rollback
- AC-12: Installation log created
- AC-13: Meaningful error messages shown

**Testing:**
- Pre-flight tests: privilege check, OS version, prerequisites
- Input tests: path validation, file existence
- Deployment tests: file copying, permissions
- Configuration tests: template replacement, TOML validation
- Firewall tests: rule creation, port accessibility
- Uninstall tests: clean removal, data preservation
- Error tests: rollback on failure, partial installations
- Native tests: actual Windows environments

**Branch:** `phase-10/wp-10c`

**Estimate:** 2-3 days

---

### WP-10D: Service Integration & Windows Configuration

**Goal:** Configure Windows service with WinSW (proven in Phase 1). Enable automatic startup, failure recovery, and correct service account permissions.

**Duration:** 1-2 days

**Dependencies:**
- WP-10A complete (backend executable)
- WP-10C complete (installation scripts)
- Phase 1 WinSW configuration patterns

**Technical Scope:**

1. **WinSW Configuration (lan-dashboard-service.xml):**
   ```xml
   <service>
     <id>LANDashboard</id>
     <name>LAN Dashboard</name>
     <description>LAN Dashboard Backend Service</description>
     <executable>%BASE%\..\backend\dist\lan-dashboard\lan-dashboard.exe</executable>
     <arguments>--config "%BASE%\..\backend\config.toml"</arguments>
     <workingdirectory>%BASE%\..\backend</workingdirectory>
     <startmode>Automatic</startmode>
     <log mode="roll-by-size">
       <sizeThreshold>10240</sizeThreshold>
       <keepFiles>8</keepFiles>
     </log>
     <onfailure action="restart" delay="1 min"/>
     <onfailure action="restart" delay="2 min"/>
     <onfailure action="restart" delay="5 min"/>
   </service>
   ```

2. **Service Installation Script (install-service.ps1):**
   - Verify WinSW executable exists
   - Run `lan-dashboard-service.exe install`
   - Configure service properties:
     - Startup type: Automatic
     - Recovery: Restart after 1, 2, 5 minutes
     - Reset failure count: 1 day
   - Verify service installed: `Get-Service LANDashboard`
   - Start service
   - Wait for startup (up to 30 seconds)
   - Verify endpoint responds

3. **Service Management Scripts:**
   - `start-service.ps1`: Start service, verify running
   - `stop-service.ps1`: Stop service gracefully
   - `restart-service.ps1`: Stop, wait, start
   - `service-status.ps1`: Check status, show logs

4. **Service Account Strategy:**
   - **Default: Local System account**
     - Pros: No configuration needed, full access
     - Cons: Excessive privileges
     - Use case: Development, testing, simple deployments
   - **Recommended: Dedicated service account**
     - Create local account: `LANDashboardService`
     - Grant permissions:
       - Installation directory: Full Control
       - MIS/LMIS databases: Read
       - Log directory: Write
     - Grant "Log on as a service" right
     - Configure in service XML
   - **Documentation: Service account setup guide**

5. **Permissions Configuration:**
   - `.private/` directory:
     - Administrators: Full Control
     - System: Full Control
     - Service account: Modify (if custom account)
     - Remove inheritance, explicit permissions only
   - `documents/` directory: Same as .private/
   - MIS/LMIS sources: Read-only for service account
   - Logs: Write access for service account

6. **Service Verification:**
   - Service installs without errors
   - Service starts automatically on boot
   - Service restarts on failure
   - Service stops gracefully (30-second timeout)
   - Logs written to correct location
   - Log rotation works (10 MB × 8 files)
   - Backend responds on port 8000
   - Configuration loaded correctly

7. **WinSW Acquisition:**
   - WinSW 2.12.0 (proven in Phase 1)
   - Download from: https://github.com/winsw/winsw/releases
   - Rename to: `lan-dashboard-service.exe`
   - Include in deployment package OR download during install
   - License: MIT (verify redistribution allowed)

**Deliverables:**
- `service/lan-dashboard-service.xml` - Service configuration (~150 lines)
- `service/lan-dashboard-service.exe` - WinSW executable (download)
- `service/install-service.ps1` - Service installer (~250 lines)
- `service/uninstall-service.ps1` - Service uninstaller (~150 lines)
- `service/start-service.ps1` - Start script (~100 lines)
- `service/stop-service.ps1` - Stop script (~80 lines)
- `service/QUICK_REFERENCE.md` - Quick service commands
- `service/README.md` - Service documentation
- Service account setup guide

**Acceptance Criteria:**
- AC-1: WinSW configuration correct
- AC-2: Service installs successfully
- AC-3: Service starts automatically on boot
- AC-4: Service restarts on failure (1, 2, 5 min delays)
- AC-5: Service stops gracefully
- AC-6: Logs written to correct location
- AC-7: Log rotation works (10 MB × 8 files)
- AC-8: Backend responds after service start
- AC-9: Configuration loaded from correct path
- AC-10: Permissions correct on .private/ and documents/
- AC-11: Service account setup documented
- AC-12: Service management scripts functional

**Testing:**
- Installation tests: service install, configuration
- Startup tests: automatic start, manual start
- Failure tests: restart on crash, restart delays
- Shutdown tests: graceful stop, force stop
- Logging tests: log creation, rotation
- Permissions tests: file access, directory ACLs
- Reboot tests: service auto-starts
- Native tests: actual Windows service manager

**Branch:** `phase-10/wp-10d`

**Estimate:** 1-2 days

---

### WP-10E: Database Initialization & First Admin Setup

**Goal:** Automate creation of all SQLite databases with correct schemas. Provide guided first-admin setup wizard.

**Duration:** 1-2 days

**Dependencies:**
- Phase 2-9 database schemas defined
- Phase 3 first-admin setup logic
- WP-10C complete (installation scripts)

**Technical Scope:**

1. **Database Initialization Script (init-database.ps1):**
   - Create `.private/` directory if not exists
   - Set restrictive permissions:
     - Administrators: Full Control
     - System: Full Control
     - Service account: Modify (if custom)
     - Hidden attribute applied
   - Create 6 SQLite databases:
     - `accounts.db` - Users, sessions, roles
     - `audit.db` - Audit trail
     - `supervision.db` - Supervision records
     - `outreach.db` - Outreach phone data
     - `backup_catalog.db` - Backup metadata
     - `backup_jobs.db` - Scheduled job state
   - Apply schemas from embedded SQL files or Python code
   - Set PRAGMA settings:
     - `journal_mode = WAL`
     - `foreign_keys = ON`
     - `synchronous = NORMAL`
   - Insert schema version records
   - Verify database creation and integrity

2. **Schema Application:**
   - **accounts.db:**
     - `schema_version` table
     - `users` table (id, username, password_hash, role, created_at, last_login, is_active)
     - `sessions` table (id, user_id, created_at, expires_at, ip_address, user_agent)
     - `roles` table (if needed)
     - `permissions` table (if needed)
     - Indexes on user_id, expires_at
   - **audit.db:**
     - `audit_log` table (id, timestamp, user_id, action, resource, details, ip_address)
     - Indexes on timestamp, user_id
   - **supervision.db:**
     - `supervision_snapshots` table
     - `supervision_comments` table
     - Indexes as needed
   - **outreach.db:**
     - `devices` table
     - `trust_state` table
     - `sync_history` table
     - Indexes as needed
   - **backup_catalog.db:**
     - `backups` table
     - `backup_groups` table
     - `backup_events` table
   - **backup_jobs.db:**
     - `jobs` table
     - `job_state` table

3. **First Admin Setup Wizard:**
   - Interactive PowerShell wizard OR web-based setup
   - Prompt for username:
     - Validation: 3-50 characters
     - Validation: Alphanumeric + underscore only
     - Validation: Not reserved keywords
   - Prompt for password:
     - Validation: Minimum 12 characters
     - Validation: Mix of upper, lower, digit, special
     - Confirm password (must match)
     - Strength indicator
   - Hash password with bcrypt (cost factor 12)
   - Insert admin user into accounts.db:
     - username: user-provided
     - password_hash: bcrypt hash
     - role: 'admin'
     - created_at: current timestamp
     - is_active: 1
   - Set `first_setup_complete` flag in database or config
   - Display success message with credentials reminder
   - Warn: Write down credentials securely

4. **Database Migration Framework:**
   - Schema version tracking in each database
   - Migration scripts for future updates
   - Naming convention: `migrate_<db>_<from>_to_<to>.sql`
   - Apply migrations in order
   - Track applied migrations
   - Rollback capability (future)

5. **Verification:**
   - All 6 databases created
   - Correct schemas applied
   - Schema versions recorded
   - PRAGMA settings correct
   - Databases integrity check passes: `PRAGMA integrity_check`
   - Admin user created with correct role
   - Password hash verifiable

6. **Error Recovery:**
   - Database creation failure: cleanup, retry
   - Schema application error: report SQL error
   - Permission denied: check administrator privileges
   - Disk full: report space requirements
   - Corrupt database: delete and recreate

**Deliverables:**
- `scripts/init-database.ps1` - Database initialization (~400 lines)
- `backend/schemas/*.sql` - Database schema files (or embedded in Python)
- First-admin setup wizard (PowerShell or web)
- Database migration framework design
- Verification test results

**Acceptance Criteria:**
- AC-1: All 6 databases created successfully
- AC-2: Correct schemas applied to each database
- AC-3: Schema versions recorded
- AC-4: PRAGMA settings applied (WAL, foreign keys)
- AC-5: Integrity check passes on all databases
- AC-6: `.private/` permissions correct
- AC-7: First-admin setup prompts for credentials
- AC-8: Password validation enforces complexity
- AC-9: Bcrypt hashing with cost factor 12
- AC-10: Admin user inserted with 'admin' role
- AC-11: Can login with created credentials
- AC-12: `first_setup_complete` flag set
- AC-13: Error handling works (disk full, permissions)

**Testing:**
- Creation tests: database files, schemas
- Schema tests: table structure, indexes, constraints
- PRAGMA tests: journal mode, foreign keys
- Integrity tests: PRAGMA integrity_check
- Permissions tests: ACLs on .private/
- Setup tests: username validation, password complexity
- Login tests: bcrypt verification
- Error tests: disk full, permissions, corrupt database
- Native tests: actual Windows file system

**Branch:** `phase-10/wp-10e`

**Estimate:** 1-2 days

---

### WP-10F: Documentation Suite

**Goal:** Create complete operational documentation for installation, administration, configuration, troubleshooting, and system requirements. Document ACE driver limitation (Phase 1 deferred).

**Duration:** 2-3 days

**Dependencies:**
- WP-10A-E complete (all installation components ready)
- Phase 1 ACE driver limitation documented
- Existing documentation in D:\LAN\docs\ for reference

**Technical Scope:**

1. **Installation Guide (INSTALLATION_GUIDE.md):**
   - **Audience:** Windows administrators
   - **Sections:**
     - Overview and what gets installed
     - System requirements (detailed)
     - Pre-installation checklist
     - Step-by-step installation procedure:
       - Running install.ps1 as administrator
       - Providing MIS/LMIS paths
       - Configuration options
       - Post-install verification
     - First-time login
     - Troubleshooting common installation issues
     - Screenshots of key steps
   - **Length:** ~500 lines
   - **Format:** Markdown with screenshots

2. **Administrator Manual (ADMINISTRATOR_MANUAL.md):**
   - **Audience:** System administrators
   - **Sections:**
     - Service management (start, stop, restart)
     - User administration (add, remove, roles)
     - Backup operations (manual, scheduled, retention)
     - Restore procedures
     - Database maintenance
     - Log management and rotation
     - Performance monitoring
     - Security best practices
     - Firewall configuration
     - Service account management
     - Update procedures
     - Troubleshooting operational issues
   - **Length:** ~1000 lines

3. **Configuration Reference (CONFIGURATION_REFERENCE.md):**
   - **Audience:** Administrators, advanced users
   - **Sections:**
     - config.toml structure
     - [server] section: host, port, debug, log_level
     - [security] section: secret_key, session_timeout, bcrypt_rounds
     - [database] section: MIS/LMIS paths, timeouts
     - [storage] section: private_dir, documents_dir, max_upload_size
     - [backup] section: schedule, retention, password
     - [reporting] section: year, export options
     - [outreach] section: enabled, port, trust settings
     - Environment variable overrides
     - Validation rules for each setting
     - Examples of common configurations
   - **Length:** ~700 lines

4. **Troubleshooting Guide (TROUBLESHOOTING.md):**
   - **Audience:** Administrators
   - **Sections:**
     - Common installation problems
     - Service won't start
     - Database connection errors
     - MIS/LMIS loading failures
     - ACE driver issues (**prominent section with limitation notice**)
     - Performance problems
     - Memory usage
     - Disk space issues
     - Firewall blocking
     - Certificate errors
     - Backup failures
     - Restore failures
     - Device enrollment issues
     - Log analysis
     - Error code reference
     - Contact information for support
   - **Length:** ~900 lines

5. **System Requirements Document (SYSTEM_REQUIREMENTS.md):**
   - **Audience:** Decision makers, procurement
   - **Sections:**
     - Supported Windows versions (10/11, Server 2019/2022)
     - Hardware requirements:
       - CPU: x64, 2+ cores recommended
       - RAM: 2 GB minimum, 4 GB recommended
       - Disk: 500 MB minimum, 2 GB recommended
       - Network: LAN connectivity
     - Software prerequisites:
       - **Microsoft 365 Access Runtime x64 (ACE 16.0 provider)** - **REQUIRED**
       - .NET Framework 4.6.1+ (for WinSW)
       - Modern web browser (Chrome 90+, Edge 90+, Firefox 88+)
     - **ACE Driver Limitation Notice:**
       - Service/server-side use not fully Microsoft-supported
       - Owner accepted risk (Phase 1 decision)
       - Not represented as Microsoft-approved
       - Alternative: Convert Access to SQL Server (future consideration)
     - Network requirements: port 8000, 3443
     - Browser requirements
     - Mobile device requirements (for Outreach)
   - **Length:** ~500 lines

6. **Upgrade Guide (UPGRADE_GUIDE.md):**
   - **Audience:** Administrators
   - **Sections:**
     - Version compatibility matrix
     - Backup before upgrade (mandatory)
     - Upgrade procedure:
       - Stop service
       - Backup configuration and data
       - Replace files
       - Run database migrations (if needed)
       - Verify configuration compatibility
       - Start service
       - Verify functionality
     - Rollback procedure
     - Breaking changes by version
     - Migration notes
   - **Length:** ~700 lines

7. **Quick Reference Cards:**
   - `service/QUICK_REFERENCE.md` - Service commands
   - `scripts/INSTALLATION_QUICK_START.md` - Installation summary
   - `docs/phase_10/TROUBLESHOOTING_QUICK_GUIDE.md` - Top 10 issues

8. **README.md (Package Root):**
   - **Audience:** Everyone
   - **Sections:**
     - Project overview
     - Quick start
     - System requirements summary
     - Installation pointer
     - Documentation index
     - License and credits
     - Contact information
   - **Length:** ~200 lines

**Deliverables:**
- `docs/phase_10/INSTALLATION_GUIDE.md` (~500 lines)
- `docs/phase_10/ADMINISTRATOR_MANUAL.md` (~1000 lines)
- `docs/phase_10/CONFIGURATION_REFERENCE.md` (~700 lines)
- `docs/phase_10/TROUBLESHOOTING.md` (~900 lines)
- `docs/phase_10/SYSTEM_REQUIREMENTS.md` (~500 lines)
- `docs/phase_10/UPGRADE_GUIDE.md` (~700 lines)
- `service/QUICK_REFERENCE.md`
- `README.md` (package root)
- Screenshots for installation guide (10-15 images)

**Acceptance Criteria:**
- AC-1: All 6 main guides complete
- AC-2: Installation guide with screenshots
- AC-3: ACE driver limitation prominently documented
- AC-4: Configuration reference covers all settings
- AC-5: Troubleshooting covers common issues
- AC-6: System requirements accurate and complete
- AC-7: Upgrade procedures safe (backup first)
- AC-8: Quick reference cards available
- AC-9: README provides good overview
- AC-10: Documentation technically accurate
- AC-11: Writing clear and concise
- AC-12: Formatting consistent (Markdown)

**Testing:**
- Accuracy review: verify all procedures work
- Completeness review: all features documented
- Clarity review: understandable by target audience
- Technical review: no errors or omissions
- Link checking: all cross-references valid
- Screenshot verification: current UI

**Branch:** `phase-10/wp-10f`

**Estimate:** 2-3 days

---

### WP-10G: Clean Installation Testing (Phase 1 Deferred - BLOCKER)

**Goal:** **Pass clean installation test on 2+ fresh Windows machines.** This is the Phase 1 deferred requirement and a BLOCKER for Phase 10 completion.

**Duration:** 2-3 days

**Dependencies:**
- WP-10A-F complete (full deployment package ready)
- Access to 2+ clean Windows environments (VMs or physical PCs)
- Microsoft 365 Access Runtime installer
- Sample MIS/LMIS databases for testing

**Phase 1 Deferred Context:**
- **DEFERRED-1:** Clean installation test NOT PASSED
- **DEFERRED-2:** Before-first-logon timing unproved
- **DEFERRED-3:** ACE driver service-use limitation (documented, not tested)
- **DEFERRED-4:** Driver installer and license terms (must review)

**Technical Scope:**

1. **Test Environment Setup:**
   - **Machine 1:** Fresh Windows 10 Pro (Build 19045 or later)
     - Clean install or factory reset
     - No Python, Node.js, or development tools
     - Standard user account + administrator account
     - Vanilla OS with updates
   - **Machine 2:** Fresh Windows 11 Pro OR Windows Server 2019
     - Same clean conditions
     - Different hardware/VM if possible
   - **Machine 3 (Optional):** Additional configuration variant
     - Different Windows version
     - Different hardware specs
   - Network connectivity available
   - Sample MIS/LMIS databases accessible

2. **ACE Driver Preparation (DEFERRED-4):**
   - **License Review:**
     - Review Microsoft 365 Access Runtime license terms
     - Verify redistribution rights
     - Document service/server-side use limitation
     - Obtain official license text
     - Include in package: `prerequisites/ACE_LICENSE.txt`
   - **Driver Installer:**
     - Download: Microsoft 365 Access Runtime (x64)
     - URL: https://www.microsoft.com/en-us/download/details.aspx?id=50040
     - Version: Latest available (16.0.5xxx)
     - File: AccessDatabaseEngine_X64.exe
     - Include in package OR document download location
   - **Installation Instructions:**
     - Document Office compatibility (32-bit vs 64-bit)
     - Document silent install: `/quiet`
     - Document prerequisites
     - Create: `prerequisites/ACE_INSTALLATION_GUIDE.md`

3. **Clean Installation Test Procedure:**
   - **Phase 1: Prerequisites**
     - Verify .NET Framework 4.6.1+ present
     - Install ACE driver (if not present)
     - Verify ACE provider available
     - Document installation time
   - **Phase 2: Installation**
     - Copy deployment package to machine
     - Run install.ps1 as Administrator
     - Provide sample MIS/LMIS database paths
     - Accept defaults or specify custom paths
     - Complete installation
     - Document installation time (~2-5 minutes target)
   - **Phase 3: Service Verification**
     - Service installs successfully
     - Service starts automatically
     - Backend responds on port 8000
     - GET /api/health returns 200 OK
     - Service logs written to correct location
   - **Phase 4: Before-First-Logon Test (DEFERRED-2)**
     - Reboot machine WITHOUT logging in
     - Verify service starts before user logon
     - Verify backend accessible from another machine on network
     - Document startup timing
   - **Phase 5: First Login**
     - Open browser: https://localhost:8000
     - Accept self-signed certificate (expected)
     - Reach first-admin setup
     - Create admin account
     - Login with created credentials
     - Reach dashboard
   - **Phase 6: Functional Verification**
     - MIS/LMIS data loads automatically
     - Clinical KPIs report loads
     - Logistics report loads
     - Cross-Checks report loads
     - Charts render correctly
     - Excel export works
     - User administration accessible
     - Documents upload/download works
     - Backup setup accessible
   - **Phase 7: Performance Verification**
     - Memory usage ~54 MiB (Phase 1 baseline)
     - API response time ~0.5s (Phase 1 baseline)
     - Encrypted MIS read ~0.734s (Phase 1 baseline)
     - No memory leaks over 1 hour
   - **Phase 8: Reboot Test**
     - Reboot machine
     - Verify service auto-starts
     - Verify backend accessible
     - Login and verify functionality

4. **Evidence Collection:**
   - **Installation Evidence:**
     - Screenshots of install.ps1 execution
     - Installation log files
     - Verification script output
     - Service status screenshots
   - **Functional Evidence:**
     - Screenshots of dashboard loaded
     - Screenshots of reports with data
     - API response logs
     - Performance metrics (memory, response time)
   - **Native Evidence:**
     - Windows Event Viewer logs (service start)
     - Service Manager screenshots
     - Task Manager screenshots (memory usage)
     - Browser DevTools screenshots (network timing)
   - **System Evidence:**
     - Windows version: `winver` screenshot
     - ACE driver version: Registry screenshot
     - .NET version: Registry screenshot
     - Hardware specs: `systeminfo` output

5. **Defect Tracking:**
   - **Severity P0 (Blocker):**
     - Installation fails
     - Service won't start
     - Backend doesn't respond
     - Critical functionality broken
     - Security vulnerability
     - Action: Must fix before Phase 10 completion
   - **Severity P1 (High):**
     - Degraded functionality
     - Poor performance
     - User experience issues
     - Action: Fix before Phase 10 completion if possible
   - **Severity P2 (Medium):**
     - Minor bugs
     - Documentation errors
     - Cosmetic issues
     - Action: Document, fix in future update
   - **Severity P3 (Low):**
     - Enhancement requests
     - Nice-to-have features
     - Action: Document for future consideration

6. **Test Matrix:**
   | Test Case | Windows 10 | Windows 11 | Server 2019 | Expected Result |
   |-----------|------------|------------|-------------|-----------------|
   | Prerequisites check | ✓ | ✓ | ✓ | Passes or warns |
   | ACE driver install | ✓ | ✓ | ✓ | Installs successfully |
   | Installation | ✓ | ✓ | ✓ | Completes in 2-5 min |
   | Service install | ✓ | ✓ | ✓ | Installs and starts |
   | Before-first-logon | ✓ | ✓ | ✓ | Service accessible |
   | First admin setup | ✓ | ✓ | ✓ | Account created |
   | MIS/LMIS loading | ✓ | ✓ | ✓ | Data loads correctly |
   | Reports functional | ✓ | ✓ | ✓ | All reports work |
   | Performance | ✓ | ✓ | ✓ | Meets Phase 1 baseline |
   | Reboot | ✓ | ✓ | ✓ | Auto-starts, functions |

7. **Acceptance Criteria for PASS:**
   - Installation completes on all test machines
   - Service installs and starts automatically
   - Before-first-logon verified (service accessible)
   - First-admin setup works
   - MIS/LMIS data loads
   - All 5 reports functional
   - Performance meets Phase 1 baseline
   - No P0 or P1 defects remaining
   - Native evidence collected
   - ACE driver license reviewed and documented

**Deliverables:**
- `prerequisites/ACE_INSTALLATION_GUIDE.md` - ACE setup instructions
- `prerequisites/ACE_LICENSE.txt` - Microsoft license text
- `docs/phase_10/CLEAN_INSTALLATION_TEST_REPORT.md` - Test results
- Test evidence package:
  - Screenshots (installation, service, dashboard, reports)
  - Log files
  - Performance metrics
  - System information
- Defect log (if any)
- Test matrix with results

**Acceptance Criteria:**
- AC-1: 2+ clean machines tested successfully
- AC-2: Windows 10 and Windows 11 (or Server 2019) covered
- AC-3: ACE driver license reviewed and documented
- AC-4: ACE driver installs successfully on all machines
- AC-5: Installation completes in 2-5 minutes
- AC-6: Service installs and starts automatically
- AC-7: Before-first-logon verified (service accessible)
- AC-8: First-admin setup creates account successfully
- AC-9: Login with created credentials works
- AC-10: MIS/LMIS data loads automatically
- AC-11: All 5 reports display correctly
- AC-12: Performance meets Phase 1 baseline
- AC-13: Reboot test passes (auto-start verified)
- AC-14: No P0 defects remaining
- AC-15: No P1 defects remaining (or documented for future fix)
- AC-16: Complete evidence package collected
- AC-17: **PHASE 1 DEFERRED REQUIREMENT CLOSED**

**Testing:**
- Installation tests: 2+ clean machines
- Service tests: install, start, auto-start
- Functional tests: all major features
- Performance tests: memory, response time
- Reboot tests: auto-start verification
- Native tests: Windows environments, actual hardware
- Compatibility tests: multiple Windows versions

**Branch:** `phase-10/wp-10g`

**Estimate:** 2-3 days

---

### WP-10H: Integration Testing & UAT Preparation

**Goal:** Verify complete deployment package end-to-end. Prepare UAT procedure for owner. Ensure all Phase 10 components work together correctly.

**Duration:** 2-3 days

**Dependencies:**
- WP-10A-G complete (all components ready and tested)
- Clean installation testing passed
- Owner available for UAT

**Technical Scope:**

1. **End-to-End Integration Tests:**
   - **Full Deployment Cycle:**
     - Start with clean machine
     - Install prerequisites (ACE, .NET)
     - Run install.ps1
     - Verify installation with verify-installation.ps1
     - Complete first-admin setup
     - Login and use dashboard
     - Configure backup
     - Create manual backup
     - Perform restore test
     - Uninstall with data preservation
     - Reinstall and verify data preserved
   - **Service Lifecycle:**
     - Install service
     - Start/stop service manually
     - Restart service
     - Verify auto-start on reboot
     - Uninstall service
   - **Configuration Management:**
     - Install with custom paths
     - Modify configuration post-install
     - Restart service with new configuration
     - Verify changes applied
   - **Update Simulation:**
     - Install version 1.0
     - Simulate update to version 2.0 (replace executables)
     - Verify data preservation
     - Verify backward compatibility

2. **Regression Testing:**
   - **Phase 1-9 Functionality:**
     - MIS/LMIS loading (Phase 4)
     - Clinical KPIs calculations (Phase 5)
     - Logistics reports (Phase 5)
     - Cross-Checks (Phase 5)
     - SOH and Targets (Phase 5)
     - UI navigation (Phase 6)
     - Client Services (Phase 7)
     - Documents management (Phase 7)
     - Supervision (Phase 7)
     - Outreach phone integration (Phase 8)
     - Backup/restore (Phase 9)
   - **Performance Regression:**
     - Memory usage
     - API response times
     - MIS/LMIS read times
     - Backup times
     - Frontend load times
   - **Security Regression:**
     - Authentication works
     - Authorization enforced
     - HTTPS required
     - Session management
     - Password hashing

3. **Failure and Error Testing:**
   - **Installation Failures:**
     - Insufficient privileges
     - Missing prerequisites
     - Invalid paths
     - Disk full
     - Rollback verification
   - **Runtime Failures:**
     - Service crash recovery
     - MIS/LMIS unavailable
     - Database corruption
     - Configuration errors
     - Network issues
   - **Uninstallation Failures:**
     - Service won't stop
     - Files locked
     - Permissions denied

4. **Documentation Verification:**
   - **Walkthrough Each Guide:**
     - Follow Installation Guide step-by-step
     - Verify Administrator Manual procedures
     - Test Configuration Reference examples
     - Reproduce Troubleshooting Guide scenarios
     - Confirm System Requirements accuracy
     - Test Upgrade Guide procedures
   - **Screenshot Accuracy:**
     - Verify all screenshots current
     - No outdated UI references
     - Correct file paths shown

5. **UAT Preparation:**
   - **UAT Environment Setup:**
     - Prepare clean test machine for owner
     - Install prerequisites
     - Prepare sample MIS/LMIS databases
     - Create test user accounts
     - Document environment details
   - **UAT Test Cases:**
     - **TC-01: Installation**
       - Run install.ps1
       - Verify installation completes
       - Verify service running
     - **TC-02: First Login**
       - Create admin account
       - Login with credentials
       - Reach dashboard
     - **TC-03: Data Loading**
       - Verify MIS/LMIS data loads
       - View Clinical KPIs report
       - Export to Excel
     - **TC-04: User Administration**
       - Create new user
       - Assign role
       - Login as new user
       - Verify role permissions
     - **TC-05: Backup Operations**
       - Configure backup password
       - Trigger manual backup
       - Verify backup created
       - Check backup status in dialog
     - **TC-06: Service Management**
       - Stop service manually
       - Start service manually
       - Verify functionality after restart
     - **TC-07: Reboot Test**
       - Reboot machine
       - Verify service auto-starts
       - Verify dashboard accessible
     - **TC-08: Uninstall**
       - Run uninstall.ps1 (keep data)
       - Verify service removed
       - Verify data preserved
   - **UAT Checklist:**
     - Detailed step-by-step instructions
     - Expected results for each step
     - Space for owner observations
     - Pass/fail criteria
     - Issue reporting template

6. **Final Package Assembly:**
   - **Package Structure:**
     ```
     lan-dashboard/
     ├── backend/
     │   └── dist/lan-dashboard/
     ├── frontend/
     │   └── dist/
     ├── service/
     │   ├── lan-dashboard-service.exe
     │   └── lan-dashboard-service.xml
     ├── scripts/
     │   ├── install.ps1
     │   ├── uninstall.ps1
     │   ├── configure.ps1
     │   ├── verify-installation.ps1
     │   └── init-database.ps1
     ├── prerequisites/
     │   ├── ACE_INSTALLATION_GUIDE.md
     │   └── ACE_LICENSE.txt
     ├── docs/
     │   └── phase_10/
     ├── config.production.toml
     └── README.md
     ```
   - **Manifest File:**
     - List all files with sizes and checksums
     - Version information
     - Build date and commit SHA
   - **Integrity Verification:**
     - Calculate SHA-256 checksums for executables
     - Create verification script
     - Document expected checksums

7. **Performance Benchmarking:**
   - Installation time: Target < 5 minutes
   - Backend bundle size: 50-100 MB
   - Frontend bundle size: ~1 MB
   - Total package size: ~55-105 MB
   - Memory usage: ~54 MiB
   - Startup time: < 10 seconds
   - API response time: ~0.5s
   - MIS/LMIS read time: ~0.734s

**Deliverables:**
- Integration test suite (50+ tests)
- Regression test results
- UAT test cases and checklist
- UAT environment setup guide
- Final deployment package
- Package manifest with checksums
- Performance benchmark report
- Phase 10 completion evidence package

**Acceptance Criteria:**
- AC-1: All integration tests passing
- AC-2: Regression tests show no degradation
- AC-3: Failure tests handled correctly
- AC-4: Documentation accurate and complete
- AC-5: UAT test cases prepared
- AC-6: UAT environment ready
- AC-7: Final package assembled
- AC-8: Package manifest complete
- AC-9: Performance benchmarks met
- AC-10: No P0 or P1 defects
- AC-11: Ready for owner UAT
- AC-12: All Phase 10 work packages complete

**Testing:**
- Integration tests: full deployment cycle
- Regression tests: all Phase 1-9 functionality
- Failure tests: error scenarios
- Documentation tests: walkthrough procedures
- Performance tests: benchmarks
- UAT tests: owner-executed scenarios

**Branch:** `phase-10/wp-10h`

**Estimate:** 2-3 days

---

## Phase 10 Overall Completion Conditions

**Phase 10 is complete when:**

1. **Backend Packaged:**
   - PyInstaller bundle created (50-100 MB)
   - Runs on machine without Python
   - All dependencies included
   - Performance meets Phase 1 baseline

2. **Frontend Optimized:**
   - Production build created (~1 MB)
   - Code splitting implemented
   - Assets minified
   - Browser compatibility verified

3. **Installation Automated:**
   - install.ps1 script functional
   - Prerequisites checked
   - Configuration generated
   - Database initialization works
   - Service installation works
   - Firewall configured
   - Shortcuts created

4. **Service Configured:**
   - WinSW service configuration correct
   - Auto-start on boot enabled
   - Failure recovery configured
   - Log rotation working
   - Service account documented

5. **Documentation Complete:**
   - All 6 guides written
   - ACE driver limitation documented
   - Screenshots current
   - Procedures verified
   - Quick references available

6. **Clean Installation PASSED (BLOCKER):**
   - Tested on 2+ fresh machines
   - Windows 10 and Windows 11 covered
   - ACE driver license reviewed
   - Before-first-logon verified
   - All functionality working
   - Performance meets baseline
   - No P0/P1 defects
   - **PHASE 1 DEFERRED REQUIREMENT CLOSED**

7. **Integration Verified:**
   - End-to-end tests passing
   - Regression tests passing
   - UAT prepared and ready
   - Final package assembled
   - Owner UAT approved

8. **Evidence Collected:**
   - Build identities recorded
   - Test results documented
   - Native evidence captured
   - Performance benchmarks collected
   - Clean installation evidence preserved

**Completion Decision:** Accept Phase 10 only when all 8 conditions met, all 8 work packages complete, and owner UAT passed.

---

## Testing Strategy

### Test Levels

**Unit Tests (Per Component):**
- Installation scripts: parameter validation, path checking
- Configuration: template replacement, TOML parsing
- Service scripts: service management, error handling
- Database initialization: schema application, integrity

**Integration Tests (Component Combinations):**
- Installation → Service → Database → Verification
- Backend bundle → Configuration → Startup
- Frontend build → Backend serving → Browser loading
- Full deployment cycle end-to-end

**Native Tests (Windows Environment):**
- PyInstaller bundle on clean machine
- Service installation and auto-start
- ACE driver integration
- Firewall configuration
- Reboot behavior
- Performance benchmarks

**UAT Tests (Owner-Executed):**
- Complete installation journey
- First-time usage
- Service management
- Backup operations
- Uninstall with data preservation

### Test Data

**Existing Test Data:**
- Phase 1-9 operational data (MIS/LMIS, accounts, etc.)
- Sample databases from Phase 1 proof-of-concept

**New Test Data Needed:**
- Clean Windows VMs (2+ configurations)
- Sample MIS/LMIS databases for testing
- Test user accounts and credentials

**Test Isolation:**
- Use separate test machines (VMs or physical)
- Use clean installations for each major test
- Preserve evidence from each test run

---

## Timeline and Milestones

### Estimated Duration: 8-12 days

**Days 1-3:** WP-10A, WP-10B (Backend & Frontend Packaging)
- Day 1: PyInstaller configuration and first build
- Day 2: Hidden imports, resources, testing
- Day 3: Frontend production build, optimization

**Days 4-6:** WP-10C, WP-10D, WP-10E (Installation & Service)
- Day 4: Installation scripts (install, configure)
- Day 5: Service configuration, management scripts
- Day 6: Database initialization, first-admin setup

**Days 7-9:** WP-10F, WP-10G (Documentation & Clean Install)
- Day 7-8: Documentation writing (6 guides)
- Day 9: ACE driver preparation, clean install test setup

**Days 10-12:** WP-10G, WP-10H (Testing & UAT)
- Day 10-11: Clean installation testing on 2+ machines
- Day 12: Integration testing, UAT preparation

### Checkpoints

**Checkpoint 1 (End of Day 3):**
- Backend and frontend packaged
- Executables tested on clean machine
- Ready for installation automation

**Checkpoint 2 (End of Day 6):**
- Installation scripts complete
- Service configuration working
- Database initialization functional
- Ready for documentation

**Checkpoint 3 (End of Day 9):**
- Documentation complete
- ACE driver prepared
- Ready for clean installation testing

**Checkpoint 4 (End of Day 12):**
- Clean installation testing passed
- Integration testing complete
- UAT prepared
- Phase 10 complete

---

## Execution Approach

### Sequential vs Parallel Execution

**Sequential Work Packages:**
- WP-10A must complete before WP-10C (need executable for install script)
- WP-10B must complete before WP-10C (need frontend for install script)
- WP-10C, WP-10D, WP-10E must complete before WP-10F (need procedures for documentation)
- WP-10A-F must complete before WP-10G (need full package for clean install)
- WP-10G must complete before WP-10H (need clean install passed for UAT)

**Parallel Opportunities:**
- WP-10A and WP-10B can run in parallel (backend and frontend independent)
- WP-10D and WP-10E can run in parallel (service and database independent)
- WP-10F documentation can start once WP-10A-E procedures finalized

**Recommended Sequence:**
1. Start WP-10A and WP-10B in parallel (Days 1-3)
2. Start WP-10C, WP-10D, WP-10E in parallel (Days 4-6)
3. Start WP-10F (Days 7-8)
4. Start WP-10G (Days 9-11)
5. Start WP-10H (Day 12)

### Branch Strategy

```
master
  └─ phase-10/integration (long-lived integration branch)
       ├─ phase-10/wp-10a (Backend Packaging)
       ├─ phase-10/wp-10b (Frontend Build)
       ├─ phase-10/wp-10c (Installation Scripts)
       ├─ phase-10/wp-10d (Service Configuration)
       ├─ phase-10/wp-10e (Database Initialization)
       ├─ phase-10/wp-10f (Documentation)
       ├─ phase-10/wp-10g (Clean Installation Testing)
       └─ phase-10/wp-10h (Integration & UAT)
```

**Merge Pattern:**
- Complete WP-10A, merge to phase-10/integration, test
- Complete WP-10B, merge to phase-10/integration, test
- Complete WP-10C, merge to phase-10/integration, test
- Complete WP-10D, merge to phase-10/integration, test
- Complete WP-10E, merge to phase-10/integration, test
- Complete WP-10F, merge to phase-10/integration, test
- Complete WP-10G, merge to phase-10/integration, test
- Complete WP-10H, merge to phase-10/integration, test
- Final merge: phase-10/integration → master after owner UAT passes

**Code Organization:**
- **Backend:** `backend/lan-dashboard.spec`, `backend/dist/`
- **Frontend:** `frontend/vite.config.ts`, `frontend/dist/`
- **Scripts:** `scripts/*.ps1`
- **Service:** `service/*.xml`, `service/*.ps1`
- **Prerequisites:** `prerequisites/`
- **Documentation:** `docs/phase_10/`
- **Configuration:** `config.production.toml`

---

## Risk Assessment

### High Risks

1. **Clean Installation Test Failure (BLOCKER)**
   - Risk: Installation fails on clean machines
   - Impact: HIGH - Phase 10 cannot complete, Phase 1 deferred item not closed
   - Mitigation: Early testing on VM, iterative fixes, multiple test machines
   - Fallback: Identify and fix defects, repeat testing until pass

2. **PyInstaller Missing Dependencies**
   - Risk: Runtime import errors due to missing hidden imports
   - Impact: HIGH - Backend won't start
   - Mitigation: Thorough dependency analysis, testing on clean machine
   - Use PyInstaller hooks, explicit hidden imports
   - Test all major features after packaging

3. **ACE Driver Compatibility Issues**
   - Risk: ACE driver doesn't work in service context on some Windows versions
   - Impact: HIGH - MIS/LMIS loading fails
   - Mitigation: Test on multiple Windows versions (10, 11, Server 2019)
   - Document limitations (Phase 1 accepted risk)
   - Consider SQL Server migration path for future (Phase 11 decision)

4. **Service Auto-Start Failure**
   - Risk: Service doesn't start before first logon (Phase 1 deferred item)
   - Impact: HIGH - Before-first-logon requirement not met
   - Mitigation: Test on actual hardware, verify service dependencies
   - Configure service with no user-profile dependencies
   - Test reboot scenarios extensively

### Medium Risks

1. **Large Bundle Size**
   - Risk: PyInstaller bundle > 100 MB
   - Impact: MEDIUM - Longer download, more disk space
   - Mitigation: Analyze bundle contents, exclude unnecessary packages
   - Use one-directory mode (not one-file) for smaller size
   - Target: 50-100 MB acceptable range

2. **Documentation Incompleteness**
   - Risk: Procedures not documented or screenshots outdated
   - Impact: MEDIUM - User confusion, support burden
   - Mitigation: Walkthrough each guide, update screenshots
   - Owner review of documentation before UAT
   - Quick references for common tasks

3. **Installation Script Errors**
   - Risk: Edge cases not handled, rollback fails
   - Impact: MEDIUM - Partial installations, user frustration
   - Mitigation: Comprehensive error handling
   - Transaction-like rollback pattern
   - Test failure scenarios

4. **Performance Regression**
   - Risk: Packaged application slower than development
   - Impact: MEDIUM - User experience degradation
   - Mitigation: Performance benchmarking against Phase 1 baseline
   - Optimize if needed
   - Acceptable range: within 20% of baseline

### Low Risks

1. **Windows Version Compatibility**
   - Risk: Doesn't work on Windows Server 2019
   - Impact: LOW - Most deployments use Windows 10/11
   - Mitigation: Test on Server 2019 during WP-10G
   - Document supported versions

2. **Firewall Configuration Failure**
   - Risk: Firewall rules don't apply on some configurations
   - Impact: LOW - Manual configuration possible
   - Mitigation: Document manual firewall configuration
   - Verify rule creation in install script

3. **Shortcut Creation Failure**
   - Risk: Shortcuts not created in some environments
   - Impact: LOW - Users can manually navigate
   - Mitigation: Error handling in install script
   - Document manual shortcut creation

---

## Success Criteria

**Phase 10 is successful if:**

1. ✅ All eight work packages (10A-10H) fully functional
2. ✅ PyInstaller backend bundle created and tested
3. ✅ Frontend production build optimized
4. ✅ Installation automation working
5. ✅ Windows service configured correctly
6. ✅ Database initialization automated
7. ✅ Complete documentation (6 guides) delivered
8. ✅ **Clean installation test PASSED on 2+ machines (Phase 1 deferred BLOCKER)**
9. ✅ ACE driver license reviewed and documented
10. ✅ Before-first-logon verified
11. ✅ Performance meets Phase 1 baseline
12. ✅ All 12 Phase 10 success criteria met (from PHASE_10_REQUIREMENTS.md)
13. ✅ No P0 or P1 defects remaining
14. ✅ Integration testing complete
15. ✅ Owner UAT approval received
16. ✅ Ready to proceed to Phase 11 (Pilot Deployment)

---

## Outstanding Decisions for Owner

Before proceeding with Phase 10 implementation, please review and decide:

1. **ACE Driver Redistribution:**
   - **Question:** Should we include AccessDatabaseEngine_X64.exe in deployment package?
   - **Options:**
     - Option A: Include installer (verify redistribution rights)
     - Option B: Document download link, manual install required
     - Option C: Provide offline ODT payload (Office Deployment Tool)
   - **Recommendation:** Option B (safest legally) with Option C for offline scenarios

2. **Service Account Strategy:**
   - **Question:** Default service account for installation?
   - **Options:**
     - Option A: Local System (easiest, excessive privileges)
     - Option B: Dedicated service account (best practice, more setup)
     - Option C: Local System default + documentation for dedicated account
   - **Recommendation:** Option C (ease of install + best practice documentation)

3. **WinSW Distribution:**
   - **Question:** How to distribute WinSW executable?
   - **Options:**
     - Option A: Include in package (verify MIT license allows)
     - Option B: Download during installation
     - Option C: Document manual download
   - **Recommendation:** Option A (MIT license allows, simplest for users)

4. **Code Signing:**
   - **Question:** Obtain code signing certificate for executables?
   - **Impact:** Prevents Windows SmartScreen warnings
   - **Options:**
     - Option A: Obtain certificate now (cost, time)
     - Option B: Defer to Phase 11 pilot
     - Option C: Don't sign (users see warnings)
   - **Recommendation:** Option B (defer to Phase 11, not blocking for Phase 10)

5. **Silent Installation Mode:**
   - **Question:** Implement unattended/silent installation?
   - **Options:**
     - Option A: Implement in Phase 10 (adds complexity)
     - Option B: Defer to future enhancement
   - **Recommendation:** Option B (interactive install sufficient for Phase 10)

6. **Update Mechanism:**
   - **Question:** How should updates be distributed?
   - **Options:**
     - Option A: Manual download and run update script
     - Option B: Automatic update checking (future)
     - Option C: Both
   - **Recommendation:** Option A for Phase 10, Option C for future

7. **Timeline Approval:**
   - Is the 8-12 day timeline acceptable?
   - Any hard deadlines we should be aware of?
   - **Question:** Any phases/features that could be deferred if timeline pressure occurs?

---

## Approval and Next Steps

### Approval Required

This Phase 10 execution plan requires owner approval before implementation begins.

**Approval Status:** ⏳ Pending

**Owner Signature:** _____________________

**Date:** _____________________

### After Approval

Upon approval, the following actions will be taken:

1. **Commit this plan to main:**
   - Add to `docs/execution/PHASE_10.md`
   - Commit with message "Phase 10 execution plan approved"
   - Push to main branch

2. **Gather prerequisites:**
   - Set up clean Windows test environments (VMs)
   - Obtain Microsoft 365 Access Runtime installer
   - Prepare sample MIS/LMIS databases
   - Review existing Phase 1 proof-of-concept code

3. **Create phase-10/integration branch:**
   - Branch from main
   - Set as base for all feature branches

4. **Update PROGRESS.md:**
   - Mark Phase 10 as "In Progress"
   - List work packages with pending status

5. **Begin WP-10A and WP-10B implementation:**
   - Create feature branches `phase-10/wp-10a` and `phase-10/wp-10b`
   - Start backend packaging and frontend build in parallel

6. **Regular progress updates:**
   - Demo completed work at checkpoints
   - Update PROGRESS.md
   - Address any blockers

---

**End of Phase 10 Execution Plan**

---

## Appendix A: Reference Documents

### Required Access

**Existing System Code:**
- D:\LAN\server\ (existing Node.js application for reference)
- D:\LAN\docs\ (existing documentation)

**Baseline Documents (From REBUILD_WITH_LOVE):**
- 02_Existing_Heart.md (Existing baseline)
- 03_Target_Architecture.md (Architecture boundaries)
- 04_Migration_Roadmap.md (Phase 10 scope)

**Phase Evidence:**
- Phase 1-9 implementation (backend/app/, frontend/src/)
- Phase 1 proof-of-concept (backend/dist/ patterns if exist)

**External Resources:**
- PyInstaller documentation: https://pyinstaller.org/
- WinSW documentation: https://github.com/winsw/winsw
- Microsoft 365 Access Runtime: https://www.microsoft.com/download/details.aspx?id=50040

### Phase 1 Deferred Items Reference

**From PHASE_1_CLOSURE.md:**
- **DEFERRED-1:** Clean installation test NOT PASSED - **Required before deployment**
- **DEFERRED-2:** Before-first-logon timing unproved
- **DEFERRED-3:** ACE driver service-use limitation (documented as accepted risk)
- **DEFERRED-4:** Driver installer and license terms review

**Phase 10 MUST close DEFERRED-1, 2, and 4.**

---

## Appendix B: Autonomy Level

**Level B - Autonomous Development**

Within approved work packages:
- ✅ Implement installation scripts, packaging, service configuration
- ✅ Write and run tests during development
- ✅ Commit, push, open PRs
- ✅ Make routine technical decisions (script structure, error messages, etc.)
- ✅ Debug and fix in-scope defects
- ✅ Create test VMs and environments

**Requires Owner Approval (Level C):**
- ❌ Changes to deployment package structure (beyond plan)
- ❌ Material architecture changes
- ❌ Security model changes
- ❌ ACE driver redistribution decision
- ❌ Service account default strategy
- ❌ Code signing procurement
- ❌ Scope additions beyond 8 defined parts
- ❌ Protected merge to main

---

**Version History:**
- 1.0 (11 December 2026): Initial draft for owner approval

---

**Prepared by:** Claude Code  
**Date:** 11 December 2026  
**Version:** 1.0 - Draft awaiting owner approval

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
