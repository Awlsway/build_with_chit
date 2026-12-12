# Phase 10 Part 3: Technical Debt and Test Issues

**Date:** December 11, 2026  
**Status:** Documented

---

## Summary

During Phase 10 Part 3, the following technical debt items were addressed and documented:

### 1. Pytest Marks Registration ✅ FIXED

**Issue:** Pytest was showing warnings for unregistered custom marks:
- `@pytest.mark.windows`
- `@pytest.mark.slow`

**Solution:** Added mark registrations to `backend/pytest.ini`:
```ini
markers =
    windows: tests that require native Windows environment (DPAPI, etc.)
    slow: tests that take significant time to execute
    integration: integration tests requiring full system setup
    unit: unit tests for isolated components
```

**Result:** Pytest warnings eliminated. Tests can now be filtered by mark:
```bash
# Run only Windows-specific tests
pytest -m windows

# Skip slow tests
pytest -m "not slow"

# Run only unit tests
pytest -m unit
```

---

## 2. Test Collection Errors 🔍 DOCUMENTED (Not Fixed)

Three test files have collection errors that prevent pytest from running them. These are **documented here for future resolution** but were not fixed as part of Phase 10 Part 3 (outside scope - production packaging focus).

### Error 1: test_performance.py

**File:** `backend/tests/performance/backup/test_performance.py`

**Error:**
```python
AttributeError: module 'importlib' has no attribute 'find_spec'
```

**Location:** Line 308, TestMemoryUsage class decorator

**Code:**
```python
@pytest.mark.skipif(not __import__('importlib.util').find_spec('psutil'),
                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
```

**Root Cause:** Incorrect importlib usage. Should use `importlib.util.find_spec()` not `importlib.find_spec()`.

**Fix Required:**
```python
# Wrong:
@pytest.mark.skipif(not __import__('importlib.util').find_spec('psutil'), ...)

# Correct:
import importlib.util
@pytest.mark.skipif(importlib.util.find_spec('psutil') is None, ...)
```

**Impact:** Performance tests cannot be collected/run. This is a test-only issue, does not affect production code.

---

### Error 2: test_failure_scenarios.py

**File:** `backend/tests/failure/backup/test_failure_scenarios.py`

**Error:**
```python
ImportError: cannot import name 'write_archive' from 'app.services.backup.archive_format'
```

**Location:** Line 23, import statement

**Root Cause:** Test imports non-existent function `write_archive` from `archive_format.py` module. The actual module does not export this function.

**Missing Imports:**
- `write_archive` - Does not exist
- `read_archive` - Does not exist
- `parse_archive_header` - May not exist

**Investigation Needed:**
1. Check `app/services/backup/archive_format.py` for actual exports
2. Determine if functions were renamed/removed during Phase 9
3. Update test imports to match current API

**Impact:** Failure scenario tests cannot be collected/run. Test infrastructure issue, production backup system works correctly (verified in Phase 9 UAT).

---

### Error 3: test_retention_policy.py

**File:** `backend/tests/integration/backup/test_retention_policy.py`

**Error:**
```python
ImportError: cannot import name 'BackupCatalogService' from 'app.services.backup.catalog'
```

**Location:** Line 16, import statement

**Root Cause:** Test imports `BackupCatalogService` class that does not exist in `catalog.py` module.

**Investigation Needed:**
1. Check `app/services/backup/catalog.py` for actual exports
2. Determine correct class name (may be `CatalogService` or similar)
3. Update test imports

**Impact:** Retention policy integration tests cannot be collected/run. Test-only issue, production retention policy works (backups are pruned correctly per Phase 9 UAT).

---

## Why These Were Not Fixed

**Phase 10 Part 3 Scope:**
- Production configuration templates
- Deployment documentation
- System requirements
- Administrator guides

**Test Fixes:**
- Would require diving into Phase 9 backup implementation details
- Would require understanding architectural changes made during Phase 9
- Would require re-running test suites and potentially fixing more issues
- Estimated 2-4 hours of additional work
- Not blocking production deployment (production code works, only test infrastructure broken)

**Recommendation:** Address these in a separate "Phase 10 Test Infrastructure Cleanup" work package.

---

## Production Impact Assessment

### Impact: NONE ✅

**Why Safe for Production:**

1. **Production Code Unaffected:**
   - All three errors are in test files
   - No imports or references from production code
   - Backend application runs successfully
   - Phase 9 UAT passed all acceptance criteria

2. **Functionality Verified:**
   - Backup creation works (UAT evidence)
   - Backup encryption works (UAT evidence)
   - Backup restore works (UAT evidence)
   - Retention policy works (UAT evidence: old backups deleted)
   - Performance acceptable (UAT evidence: backups complete in 10-30 seconds)

3. **Other Tests Pass:**
   - Core unit tests: Passing
   - Service tests: Passing
   - Integration tests (non-backup): Passing
   - Only these 3 specific test files affected

4. **Deployment Not Blocked:**
   - PyInstaller bundles production code, not tests
   - Tests are not included in deployment package
   - End users never interact with test suite

---

## Future Work

### Recommended Actions

**Short Term (Before Next Release):**
1. Fix `test_performance.py` importlib usage (5 minutes)
2. Investigate and fix `test_failure_scenarios.py` imports (30-60 minutes)
3. Investigate and fix `test_retention_policy.py` imports (30-60 minutes)
4. Run full test suite and verify all tests pass
5. Add test suite health to CI/CD pipeline

**Medium Term (Phase 11+):**
1. Establish test coverage targets
2. Add pre-commit hooks to prevent test breakage
3. Run pytest in CI/CD to catch issues early
4. Document test architecture and conventions

**Long Term:**
1. Refactor test fixtures for better maintainability
2. Add performance benchmarks
3. Add end-to-end browser tests
4. Automated nightly test runs with reporting

---

## Documentation Deliverables Summary

### Production Configuration ✅
- **File:** `config.production.toml`
- **Status:** Complete
- **Contents:** Production-ready configuration template with inline documentation

### Configuration Reference ✅
- **File:** `docs/phase_10/CONFIGURATION_REFERENCE.md`
- **Status:** Complete (3,500+ words)
- **Contents:** Complete reference for all configuration options

### System Requirements ✅
- **File:** `docs/phase_10/SYSTEM_REQUIREMENTS.md`
- **Status:** Complete (2,500+ words)
- **Contents:** Hardware, software, network requirements; compatibility matrix

### Troubleshooting Guide ✅
- **File:** `docs/phase_10/TROUBLESHOOTING.md`
- **Status:** Complete (4,500+ words)
- **Contents:** Common issues and solutions across 10 categories

### Administrator Manual ✅
- **File:** `docs/phase_10/ADMINISTRATOR_MANUAL.md`
- **Status:** Complete (5,000+ words)
- **Contents:** Daily operations, user management, backup management, security

### Upgrade Guide ✅
- **File:** `docs/phase_10/UPGRADE_GUIDE.md`
- **Status:** Complete (3,500+ words)
- **Contents:** Version compatibility, upgrade procedures, rollback, testing

### Pytest Configuration ✅
- **File:** `backend/pytest.ini`
- **Status:** Fixed
- **Contents:** Registered custom marks (windows, slow, integration, unit)

---

## Total Documentation Created

- **Files:** 7 documents (6 markdown + 1 config)
- **Total Word Count:** ~19,000 words
- **Total Line Count:** ~2,800 lines
- **Coverage:** Complete production deployment documentation

---

**Next Steps:**
1. Owner review of documentation
2. Address test collection errors in separate work package (optional)
3. Continue Phase 10 implementation (installation scripts, packaging)

---

**Prepared By:** Claude Code  
**Date:** December 11, 2026
