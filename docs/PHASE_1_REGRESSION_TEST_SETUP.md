# Phase 1 Regression Test Setup

**Work Package:** WP-04A  
**Date:** 26 November 2026  
**Status:** Ready for Execution

---

## Test Files Located

Phase 1 reference files found in project:
- **MIS:** `/d/LAN2/.private/guided-smoke/27d752fe-de69-4517-aed0-1924d20892d7/.private/b11c1d67-56ce-48ad-aec6-7fed0192f2d8/inputs/MY6.accdb` (5.9M)
- **LMIS:** `/d/LAN2/.private/guided-smoke/27d752fe-de69-4517-aed0-1924d20892d7/.private/b11c1d67-56ce-48ad-aec6-7fed0192f2d8/inputs/LMY6.accdb` (6.0M)

---

## Expected Results (Phase 1 Baseline)

| Source | Table | Expected Rows |
|--------|-------|---------------|
| MIS | 01Client | 950 |
| LMIS | Essential | 12 |
| LMIS | 2Description | 353 |
| LMIS | 5Receive | 178 |
| LMIS | 6Issue | 230 |
| LMIS | 7Consumption | 405 |
| **Total** | **6 tables** | **2,128** |

---

## Test Execution Instructions

### Environment Setup

Set environment variables pointing to Phase 1 reference files:

```powershell
$env:MIS_TEST_PATH = "D:\LAN2\.private\guided-smoke\27d752fe-de69-4517-aed0-1924d20892d7\.private\b11c1d67-56ce-48ad-aec6-7fed0192f2d8\inputs\MY6.accdb"
$env:LMIS_TEST_PATH = "D:\LAN2\.private\guided-smoke\27d752fe-de69-4517-aed0-1924d20892d7\.private\b11c1d67-56ce-48ad-aec6-7fed0192f2d8\inputs\LMY6.accdb"
$env:MIS_TEST_PASSWORD = ""  # Empty for unencrypted test file
```

### Run Tests

```powershell
# From project root
cd D:\LAN2

# Run all data source tests
pytest backend/tests/test_data_sources.py -v

# Run only Phase 1 regression tests
pytest backend/tests/test_data_sources.py::TestPhase1Regression -v

# Run specific regression test
pytest backend/tests/test_data_sources.py::TestPhase1Regression::test_phase1_total_row_count -v
```

---

## Test Coverage

### Unit Tests (No Reference Files Needed)
- ✅ Table normalization (lowercase, space removal)
- ✅ MIS required tables definition (3 required)
- ✅ LMIS required tables definition (5 required)
- ✅ All tables inventory (12 MIS + 6 LMIS)
- ✅ File validation (extension checking)
- ✅ Error handling (missing files, invalid extensions)

### Phase 1 Regression Tests (Require Reference Files)
- ⏳ MIS table count verification (950 rows)
- ⏳ LMIS table counts verification (12+353+178+230+405)
- ⏳ Total row count (2,128 rows)
- ⏳ File hash unchanged verification
- ⏳ Schema capture verification

---

## Verification Checklist

After running tests, verify:

- [ ] All unit tests pass
- [ ] Phase 1 MIS count: 950 rows in 01Client
- [ ] Phase 1 LMIS counts: 12+353+178+230+405 = 1,178 rows
- [ ] Phase 1 total: 2,128 rows across 6 tables
- [ ] File hashes unchanged during read
- [ ] Schema metadata captured for all tables
- [ ] Type preservation verified (dates, numbers, text, nulls)

---

## Notes

- Python environment must have pyodbc installed
- Microsoft Access Database Engine (ACE) required
- Tests skip if environment variables not set
- Reference files are read-only, never modified

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
