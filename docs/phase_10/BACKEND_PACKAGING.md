# Backend PyInstaller Packaging - Phase 10 Part 1A

**Date:** December 11, 2026  
**Status:** Spec file created, ready for build testing  
**Working Directory:** `D:\LAN2\backend`

---

## Overview

This document describes the PyInstaller packaging configuration for the LAN Dashboard backend application. The goal is to create a standalone Windows executable that bundles Python, all dependencies, and data files so the application can run on target machines without requiring Python installation.

---

## PyInstaller Spec File

**Location:** `D:\LAN2\backend\lan-dashboard.spec`

### Entry Point

- **Main script:** `app/main_v2.py`
- **Application type:** FastAPI web server
- **Console mode:** Enabled (for diagnostics and logging)

### Build Command

```bash
cd D:\LAN2\backend
pyinstaller lan-dashboard.spec
```

### Output Structure

```
dist/
└── lan-dashboard/
    ├── lan-dashboard.exe          # Main executable (~5-10 MB)
    ├── python311.dll              # Python runtime
    ├── _internal/                 # Dependencies and data
    │   ├── app/schemas/          # Schema definitions
    │   ├── resources/            # Resource files (target.csv)
    │   ├── *.dll                 # Cryptography, SSL, etc.
    │   └── *.pyd                 # Compiled Python extensions
    └── ...
```

**Estimated Bundle Size:** 50-100 MB

---

## Bundled Dependencies

### Core Dependencies (from requirements.txt)

| Package | Version | Purpose | Size Impact |
|---------|---------|---------|-------------|
| fastapi | 0.136.1 | Web framework | Medium |
| uvicorn | 0.46.0 | ASGI server | Small |
| bcrypt | 5.0.0 | Password hashing | Small |
| cryptography | 51.0.1 | AES-256, DPAPI | Large (~20 MB) |
| starlette | 1.0.0 | ASGI toolkit | Small |
| pydantic | 2.13.3 | Data validation | Medium |
| httpx | 0.28.1 | HTTP client | Small |
| openpyxl | 3.1.5 | Excel export | Medium |
| python-multipart | 0.0.20 | Form data parsing | Small |
| tomli | 2.2.1 | TOML config parsing | Small |

**Total Python modules:** 151 files in `app/` directory

### Hidden Imports (Explicitly Included)

These modules are not automatically detected by PyInstaller and must be explicitly included:

**FastAPI/Uvicorn:**
- `uvicorn.logging`
- `uvicorn.loops.auto`
- `uvicorn.protocols.http.auto`
- `uvicorn.protocols.websockets.auto`
- `uvicorn.lifespan.on`

**Starlette:**
- `starlette.middleware.cors`
- `starlette.staticfiles`

**Cryptography:**
- `cryptography.hazmat.primitives.ciphers.aead` (AES-256-GCM)
- `cryptography.hazmat.primitives.kdf.scrypt` (Key derivation)
- `cryptography.hazmat.backends.openssl`

**Pydantic:**
- `pydantic.json_schema`
- `pydantic_core`

**Windows-specific:**
- `ctypes.wintypes` (for DPAPI calls)
- `win32com.client` (for ADO/Access)

### Excluded Dependencies

**Explicitly excluded to reduce bundle size:**

- `pytest` and test frameworks (development only)
- `pyodbc` (diagnostic tool, not core functionality)
- `tkinter`, `matplotlib`, `numpy`, `pandas` (not used)
- Standard library test/doc modules

**Note on pyodbc:** The spec file excludes pyodbc since it's only used for diagnostic queries, not core functionality. The main data access uses ADO via `win32com`, which is included.

---

## Data Files

### Schema Definitions

**Source:** `D:\LAN2\backend\app\schemas\`  
**Destination in bundle:** `app/schemas/`  
**Files:**
- `outreach.py` - Outreach module schemas
- `outreach_reports.py` - Outreach reporting schemas

**Purpose:** JSON schema validation for Outreach phone sync payloads

### Resource Files

**Source:** `D:\LAN2\backend\resources\`  
**Destination in bundle:** `resources/`  
**Files:**
- `target.csv` (1,101 bytes) - Clinical KPI target data

**Purpose:** Target comparison calculations (Phase 5)

---

## Known Issues & Limitations

### 1. Access Database Driver (External Dependency)

**Issue:** Microsoft Access Database Engine must be installed separately on target machine.

**Reason:** The ACE OLEDB driver is a system-level COM component that cannot be bundled.

**Required on target:**
- Microsoft Access Database Engine 2016 Redistributable (64-bit)
- Version: 16.0.5320.1000 or later

**Impact:** High - Application cannot read MIS/LMIS databases without it

**Mitigation:** Installation scripts must check for ACE driver and prompt for installation if missing.

### 2. DPAPI Windows User Dependency

**Issue:** DPAPI-encrypted credentials are tied to the Windows user account that created them.

**Reason:** DPAPI uses user profile keys for encryption.

**Impact:** Medium - Backup passwords cannot be shared between users/machines

**Mitigation:** 
- Document credential migration process
- Provide password reset utility
- Consider machine-level DPAPI for service accounts

### 3. Console Window

**Issue:** Executable runs with console window visible.

**Reason:** Set `console=True` in spec file for diagnostics.

**Impact:** Low - Acceptable for backend service

**Mitigation:** Can set `console=False` for production if logs are redirected to files.

### 4. Bundle Size

**Issue:** Bundle is 50-100 MB (mostly cryptography libraries).

**Reason:** OpenSSL and cryptography C extensions are large.

**Impact:** Low - Acceptable for modern systems

**Mitigation:** None needed. Size is reasonable for a complete application.

### 5. First-Run Performance

**Issue:** First execution may be slower as PyInstaller extracts files.

**Reason:** PyInstaller unpacks to temp directory on first run.

**Impact:** Low - Only affects first startup

**Mitigation:** Use `--onedir` mode (already configured) for better performance.

### 6. Antivirus False Positives

**Issue:** Some antivirus software may flag PyInstaller executables.

**Reason:** Packed executables can trigger heuristic detection.

**Impact:** Medium - May block execution on some systems

**Mitigation:**
- Code signing certificate (future work)
- Document antivirus exclusion process
- Provide hash checksums for verification

---

## Technical Details

### PyInstaller Configuration

**Mode:** One-directory bundle (`--onedir` implicit)
- Easier to debug
- Faster startup after first run
- Better for bundling data files

**UPX Compression:** Disabled
- More reliable with DLLs
- Avoids compression-related issues

**Cipher:** None
- No bytecode encryption
- Faster execution

**Architecture:** x64 (64-bit Windows)
- Matches Python interpreter
- Required for 64-bit ACE driver

### Entry Point Behavior

The executable starts `app/main_v2.py`, which:

1. Loads configuration from `config.toml` (must be in working directory)
2. Initializes SQLite databases in `.private/` directory
3. Starts FastAPI application on port 8000
4. Loads MIS/LMIS data sources (if configured)
5. Registers all API routes and middleware
6. Runs uvicorn ASGI server

**Working directory:** The executable must be run from `D:\LAN2\backend` (or wherever deployed) to find `config.toml` and `.private/` directories.

### Runtime File Access

**Files the executable needs to access:**

**Read:**
- `config.toml` - Application configuration
- MIS/LMIS `.mdb` files (paths from config)
- Document files (from configured document storage)

**Write:**
- `.private/accounts.db` - User accounts
- `.private/audit.db` - Audit log
- `.private/supervision.db` - Supervision data
- `.private/outreach.db` - Outreach data
- `.private/backups/` - Backup archives

**Create if missing:**
- All SQLite databases (auto-initialized on first run)
- Backup catalog database
- Document storage directory

---

## Build Testing Checklist

When testing the PyInstaller build:

### 1. Build Success
- [ ] `pyinstaller lan-dashboard.spec` completes without errors
- [ ] `dist/lan-dashboard/` directory created
- [ ] `lan-dashboard.exe` exists and is ~5-10 MB
- [ ] Check bundle size (should be 50-100 MB total)

### 2. Dependency Verification
- [ ] All `.dll` files present in bundle
- [ ] `python311.dll` (or appropriate Python version) included
- [ ] Cryptography DLLs present (OpenSSL libraries)
- [ ] `app/schemas/` directory in bundle
- [ ] `resources/target.csv` in bundle

### 3. Execution Test (Development Machine)
- [ ] Run `lan-dashboard.exe` from backend directory
- [ ] Application starts without import errors
- [ ] FastAPI server binds to port 8000
- [ ] Console shows startup logs
- [ ] Configuration loads successfully
- [ ] Can access `http://localhost:8000/docs` (FastAPI docs)

### 4. Missing Import Detection
- [ ] Check console for ImportError or ModuleNotFoundError
- [ ] Add any missing modules to `hiddenimports` in spec file
- [ ] Rebuild and retest

### 5. Data File Verification
- [ ] Application can read `resources/target.csv`
- [ ] Schema validation works (Outreach sync would fail without schemas)
- [ ] No "file not found" errors for bundled data

### 6. Clean Machine Test (Future)
- [ ] Copy `dist/lan-dashboard/` to machine without Python
- [ ] Install ACE driver on target machine
- [ ] Run executable
- [ ] Verify full functionality

---

## Next Steps

### After Spec File Creation (This Task)

1. **Build Testing:** Run PyInstaller and verify bundle creation
2. **Dependency Fixes:** Add missing imports if build fails
3. **Execution Testing:** Run executable in development environment
4. **Documentation Updates:** Record actual bundle size and issues found

### Phase 10 Part 1B: Frontend Build Optimization

- Configure Vite production build
- Minify and optimize assets
- Test frontend integration with packaged backend

### Phase 10 Part 2: Windows Service Configuration

- Create WinSW XML configuration
- Test service installation with packaged executable
- Configure automatic startup and recovery

### Phase 10 Part 3: Installation Scripts

- PowerShell installer that:
  - Checks for ACE driver
  - Runs PyInstaller build (or uses pre-built bundle)
  - Installs Windows service
  - Creates desktop shortcuts
  - Initializes databases

---

## References

**PyInstaller Documentation:**
- Spec file format: https://pyinstaller.org/en/stable/spec-files.html
- Hidden imports: https://pyinstaller.org/en/stable/when-things-go-wrong.html

**Project Documents:**
- Phase 10 Summary: `D:\LAN2\docs\PHASE_10_SUMMARY.md`
- Requirements: `D:\LAN2\backend\requirements.txt`
- Main application: `D:\LAN2\backend\app\main_v2.py`

---

**Status:** Spec file complete, ready for build testing  
**Last Updated:** December 11, 2026
