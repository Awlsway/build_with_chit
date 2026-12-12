# Backend PyInstaller Packaging - Build Instructions

**Phase 10 Part 1A**  
**Date:** December 11, 2026

---

## Prerequisites

Before building the PyInstaller bundle:

1. **Python Environment:** Python 3.10 or 3.11 installed
2. **Dependencies Installed:** All packages from `requirements.txt`
3. **PyInstaller Installed:** `pip install pyinstaller`
4. **Working Directory:** `D:\LAN2\backend`

---

## Build Process

### Step 1: Install PyInstaller

```bash
pip install pyinstaller
```

**Recommended version:** PyInstaller 6.0 or later

### Step 2: Navigate to Backend Directory

```bash
cd D:\LAN2\backend
```

### Step 3: Run PyInstaller

```bash
pyinstaller lan-dashboard.spec
```

**Expected output:**
```
Building because lan-dashboard.spec changed
Building EXE from EXE-00.toc
Building EXE from EXE-00.toc completed successfully.
Building COLLECT lan-dashboard
Building COLLECT lan-dashboard completed successfully.
```

**Build time:** 2-5 minutes depending on system

### Step 4: Verify Bundle

Check that the following exist:

```bash
dist/lan-dashboard/lan-dashboard.exe
dist/lan-dashboard/_internal/
dist/lan-dashboard/_internal/app/schemas/
dist/lan-dashboard/_internal/resources/target.csv
```

### Step 5: Test Execution (Development Machine)

```bash
cd dist/lan-dashboard
.\lan-dashboard.exe
```

**Expected behavior:**
- Console window opens
- FastAPI startup logs appear
- Server binds to port 8000
- No ImportError or ModuleNotFoundError

**To stop:** Press Ctrl+C

---

## Common Build Issues

### Issue 1: Missing Module Error

**Symptom:** `ModuleNotFoundError: No module named 'xyz'`

**Solution:**
1. Add module to `hiddenimports` list in `lan-dashboard.spec`
2. Rebuild with `pyinstaller lan-dashboard.spec`

### Issue 2: Data File Not Found

**Symptom:** `FileNotFoundError: [Errno 2] No such file or directory: 'resources/target.csv'`

**Solution:**
1. Verify file exists in `D:\LAN2\backend\resources/`
2. Check `datas` list in spec file
3. Rebuild

### Issue 3: DLL Load Failed

**Symptom:** `ImportError: DLL load failed while importing _ssl`

**Solution:**
1. Reinstall cryptography: `pip uninstall cryptography && pip install cryptography`
2. Rebuild bundle
3. Ensure Visual C++ Redistributable is installed

### Issue 4: Bundle Too Large

**Symptom:** Bundle exceeds 150 MB

**Solution:**
- Review `excludes` list in spec file
- Add unnecessary packages to exclusions
- Acceptable size range: 50-100 MB

---

## Testing the Bundle

### Local Testing (Development Machine)

**Test 1: Startup**
```bash
cd dist/lan-dashboard
.\lan-dashboard.exe
```
✅ Should start without errors

**Test 2: API Access**
```bash
# In another terminal
curl http://localhost:8000/docs
```
✅ Should return FastAPI documentation page

**Test 3: Database Initialization**
```bash
# Check that .private/ directory is created
ls .private/
```
✅ Should show accounts.db, audit.db, etc.

### Clean Machine Testing (Future)

**Requirements:**
- Windows 10/11 or Windows Server 2019/2022
- NO Python installed
- Microsoft Access Database Engine installed

**Steps:**
1. Copy entire `dist/lan-dashboard/` directory to target machine
2. Copy `config.toml` to same directory
3. Run `lan-dashboard.exe`
4. Verify functionality

---

## Bundle Contents Analysis

After successful build, check bundle contents:

```bash
cd dist/lan-dashboard
dir /s /b > bundle_contents.txt
```

**Expected files (~100-200 files):**
- Main executable: `lan-dashboard.exe`
- Python runtime: `python311.dll` (or appropriate version)
- Cryptography DLLs: `libcrypto-*.dll`, `libssl-*.dll`
- Python extensions: `*.pyd` files in `_internal/`
- Application code: `_internal/app/` (Python bytecode)
- Data files: `_internal/app/schemas/`, `_internal/resources/`

---

## Build Optimization

### To Reduce Bundle Size

1. **Remove unnecessary imports** in Python code
2. **Add more exclusions** to spec file
3. **Use UPX compression** (may cause issues)
4. **Strip debug symbols** (already done)

### To Improve Startup Time

1. **Use --onedir mode** (already configured)
2. **Disable UPX** (already disabled)
3. **Optimize Python code** (minimize imports)

### To Debug Issues

1. **Enable debug mode** in spec file: `debug=True`
2. **Check console output** for error messages
3. **Use --log-level DEBUG** flag: `pyinstaller --log-level DEBUG lan-dashboard.spec`
4. **Review build warnings** in console output

---

## Distribution

### For Testing

Package the entire `dist/lan-dashboard/` directory:

```bash
cd dist
tar -czf lan-dashboard-v1.0.0.tar.gz lan-dashboard/
```

or

```bash
cd dist
Compress-Archive -Path lan-dashboard -DestinationPath lan-dashboard-v1.0.0.zip
```

### For Production (Future)

Will be integrated into full installation package with:
- Windows service configuration (WinSW)
- Installation scripts
- Frontend static files
- Documentation

---

## Troubleshooting

### PyInstaller Not Found

```bash
pip install pyinstaller
# or
python -m pip install pyinstaller
```

### Spec File Errors

**Symptom:** `Error: Unable to find "app/main_v2.py"`

**Solution:** Verify working directory is `D:\LAN2\backend`

### Python Version Mismatch

**Symptom:** DLL version conflicts

**Solution:** Use same Python version for build and execution (3.10 or 3.11)

### Antivirus Blocking

**Symptom:** Executable deleted or quarantined after build

**Solution:** Add `dist/` directory to antivirus exclusions during build

---

## Next Steps After Successful Build

1. **Document actual bundle size** in BACKEND_PACKAGING.md
2. **Test on clean VM** without Python
3. **Integrate with WinSW** for Windows service
4. **Create installation script** that uses the bundle
5. **Add to Phase 10 integration** branch

---

**Status:** Build instructions complete  
**Last Updated:** December 11, 2026
