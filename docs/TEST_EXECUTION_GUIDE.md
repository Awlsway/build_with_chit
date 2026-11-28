# Test Execution Guide - LAN Dashboard Rebuild

**Version:** 1.0  
**Last Updated:** 29 November 2026  
**Purpose:** Document how to execute and verify test suites

---

## Overview

This guide documents test execution procedures for the LAN Dashboard rebuild. Tests are organized by scope and require specific environment setup for native verification.

---

## Test Categories

### 1. Unit Tests (Isolated)
**Location:** `backend/tests/test_*.py` (excluding integration tests)  
**Requirements:** Python environment only  
**Execution:** Fast, no external dependencies

### 2. Integration Tests
**Location:** `backend/tests/test_integration_*.py`  
**Requirements:** Python + test stores  
**Execution:** Medium speed, isolated test data

### 3. Native Regression Tests (Phase 1 Baseline)
**Location:** `backend/tests/test_data_sources.py` (Phase1Regression class)  
**Requirements:** Native Access databases + credentials  
**Execution:** Slow, requires protected test fixtures

---

## Python Environment Setup

### Prerequisites
- Python 3.11+ (verify with `python --version`)
- Virtual environment (recommended)
- Backend dependencies installed

### Installation
```bash
cd D:\LAN2\backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

### Verification
```bash
python -c "import backend; print(backend.__file__)"
pytest --version
```

---

## Running Tests

### Full Backend Suite
```bash
cd D:\LAN2\backend
python -m pytest tests/ -v
```

**Expected Results (as of 29 Nov 2026):**
- **WP-04A focused tests:** 47 passed
- **Known failures:** 9 (test_config.py: 6, test_integration_config.py: 1, test_logging.py: 2)
- **Status:** Known issues documented in KNOWN_ISSUES.md

### WP-04A Focused Tests Only
```bash
cd D:\LAN2\backend
python -m pytest tests/test_data_sources.py -v
```

**Expected:** 47 passed (all WP-04A adapter tests)

### Phase 1 Regression Tests (Native)
**⚠️ Requires protected test fixtures and credentials**

```bash
cd D:\LAN2\backend

# Set environment variables (from secure location, never commit)
export MIS_TEST_PATH="<path_to_phase1_mis_reference.accdb>"
export LMIS_TEST_PATH="<path_to_phase1_lmis_reference.accdb>"
export MIS_TEST_PASSWORD="<encrypted_password_if_required>"

# Run Phase 1 regression tests only
python -m pytest tests/test_data_sources.py::TestPhase1Regression -v
```

**Expected Results:**
- 6 tests passed
- Total rows: 2,128 (950 + 12 + 353 + 178 + 230 + 405)
- File integrity: SHA-256 unchanged
- Schema metadata: Captured for all tables

**Reference Files:**
- Phase 1 MIS reference: Exact file from Phase 1 proof (950 rows in 01Client)
- Phase 1 LMIS reference: Exact file from Phase 1 proof (5 required tables)
- Credentials: Stored in secure location per security guidelines

---

## Test Execution Environments

### Local Development
- **Purpose:** Unit tests, rapid iteration
- **Data:** Mocks and controlled fixtures
- **Speed:** Fast (<30 seconds for focused tests)

### Native Verification
- **Purpose:** Phase 1 regression, actual ADO/COM behavior
- **Data:** Protected Access copies (never modified)
- **Speed:** Slower (ADO connection overhead)
- **Platform:** Windows only (requires ACE driver)

### CI/CD (Future)
- **Purpose:** Automated verification on commits
- **Data:** Sanitized test fixtures
- **Platform:** TBD

---

## Troubleshooting

### "Python was not found"
**Cause:** Python not in PATH or virtual environment not activated

**Resolution:**
```bash
# Check Python installation
where python
python --version

# Activate virtual environment
cd D:\LAN2\backend
venv\Scripts\activate

# Verify pytest available
pytest --version
```

### "MIS_TEST_PATH not set"
**Cause:** Native regression tests require environment variables

**Resolution:**
```bash
# Skip native tests if fixtures unavailable
python -m pytest tests/test_data_sources.py -v -k "not Phase1Regression"

# Or set environment variables from secure location
export MIS_TEST_PATH="<path>"
export LMIS_TEST_PATH="<path>"
export MIS_TEST_PASSWORD="<password>"
```

### "Module 'backend' not found"
**Cause:** Backend package not installed in development mode

**Resolution:**
```bash
cd D:\LAN2\backend
pip install -e .
```

### COM Initialization Errors
**Cause:** ADO/COM operations require thread initialization

**Resolution:**
- Tests use proper COM initialization via windows_automation
- Verify Windows platform (Linux/Mac cannot run ADO tests)
- Check ACE driver installed: Microsoft.ACE.OLEDB.16.0

---

## Test Data Management

### Controlled Fixtures (Safe)
- **Location:** `backend/tests/` (embedded in test code)
- **Type:** FakeConnection, FakeRecordset objects
- **Purpose:** Unit tests without file I/O
- **Commit:** ✅ Safe to commit (no sensitive data)

### Protected Test Copies (Sensitive)
- **Location:** `.private/test-fixtures/` (gitignored)
- **Type:** Actual Access databases
- **Purpose:** Native regression verification
- **Commit:** ❌ Never commit (contains representative data)

### Phase 1 Reference Files (Evidence)
- **Location:** Secure external location
- **Type:** Original Phase 1 proof databases
- **Purpose:** Regression baseline (2,128 rows)
- **Access:** Restricted, credentials required

---

## Expected Test Counts by Work Package

### WP-04A (Read-Only Adapters)
- **Focused tests:** 47
- **Phase 1 regression:** 6 (subset of focused tests)
- **Status:** ✅ All passing (as of 29 Nov 2026)

### WP-04B (Startup Loading)
- **TBD:** To be defined during WP-04B implementation

### Phase 2/3 Regression
- **Configuration:** ~10 tests (6 currently failing, needs investigation)
- **Authentication:** ~15 tests (should pass)
- **Audit:** ~12 tests (should pass)

---

## Continuous Verification

### During Development
1. Run focused tests for changed modules
2. Fix failures immediately
3. Commit only when tests pass

### Before PR/Review
1. Run full WP test suite
2. Document any known failures with context
3. Verify Phase 1 regression if data sources changed

### Before Integration
1. Run combined regression across integrated WPs
2. Verify no new failures introduced
3. Check Phase 2/3 foundation tests still pass

### Before Phase Gate
1. Full backend suite must be green (0 failures)
2. All known issues resolved or documented as deferred
3. Native regression verified with actual fixtures

---

## Review Protocol

When reviewing test results:

1. **Distinguish test categories:** Unit vs integration vs native
2. **Check execution environment:** Mocks vs actual ADO
3. **Verify baseline:** Compare against known expected counts
4. **Document failures:** Known issues vs new regressions
5. **Preserve evidence:** Commit test results for review

**Never:**
- Claim native verification from mocked tests
- Alter expected results to make tests pass
- Skip failing tests without investigation
- Commit sensitive test data

---

## References

- **Phase 1 Evidence:** `docs/phase_1_evidence/ADO_PARITY_RESULT.json`
- **Known Issues:** `docs/KNOWN_ISSUES.md`
- **WP-04A Summary:** `docs/WP_04A_SUMMARY.md`

---

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
