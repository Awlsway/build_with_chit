# WP-04B UAT Findings - Fixes Applied

**Date:** 30 November 2026  
**Status:** All 4 findings fixed, ready for re-test  
**Commits:** 3c8ad5c (API fixes), 5d1d570 (UI fix)

---

## Summary

All 4 failed checks from WP-04B UAT results have been fixed:

| Finding | Status | Fix Location | Commit |
|---------|--------|--------------|--------|
| #1 Invalid file accepted | ✅ FIXED | backend/app/api/data_sources.py | 3c8ad5c |
| #2 Wrong folder accepted | ✅ FIXED | backend/app/api/data_sources.py | 3c8ad5c |
| #3 Outside-folder link accepted | ✅ FIXED | backend/app/api/data_sources.py | 3c8ad5c |
| #4 Missing source status UI | ✅ FIXED | frontend/src/main.tsx | 5d1d570 |

---

## Fix #1: Invalid File Detection

**Problem:** Files with `.accdb` extension but invalid database format were listed as valid.

**Root Cause:** Only checked file extension and size, not actual database format.

**Fix Applied:**
- Added `_is_valid_access_database()` function
- Validates Access database magic bytes: `0x00 0x01 0x00 0x00`
- Reads first 16 bytes to verify signature
- Rejects files without proper Access database header

**Result:** Invalid files now appear in `invalid[]` array with reason "File does not have Access database signature"

---

## Fix #2: Wrong Folder Classification

**Problem:** Valid LMIS database in MIS folder was classified as MIS (folder-based classification only).

**Root Cause:** Assigned `kind` based solely on which folder was being scanned, not actual database contents.

**Fix Applied:**
- Added `_classify_database_type()` function
- Opens database and inspects table structure
- MIS databases have '01Client' table
- LMIS databases have 'Essential' table
- Validates actual type matches expected folder

**Result:** Databases in wrong folders now rejected with reason "Database is LMIS but found in MIS folder"

---

## Fix #3: Outside-Folder Symlink Protection

**Problem:** Symlink inside configured folder pointing to file outside that folder was accepted.

**Root Cause:** Checked file location before resolving symlinks, not after.

**Fix Applied:**
- Resolve symlinks with `file_path.resolve(strict=True)`
- Resolve configured folder to canonical path
- After resolution, verify file is within configured folder using `relative_to()`
- Reject if resolved path escapes configured folder

**Result:** Outside-folder links now rejected with reason "File target is outside configured folder"

**Security Impact:** Prevents path traversal attacks via symlinks

---

## Fix #4: Missing Source Status UI

**Problem:** No user-visible status/loading indicator for data sources.

**Root Cause:** Frontend retained Phase 1 UI without WP-04B status components.

**Fix Applied:**
- Created `SourceStatusCard` React component
- Displays after login for admin/officer users
- Shows MIS and LMIS folder status (green/red indicators)
- Lists file counts for each source
- Shows invalid files with reasons (first 3)
- Includes "Refresh" button for real-time updates
- Calls GET /api/data-sources endpoint

**UI Features:**
- 🟢 Green dot: Folder exists, files available
- 🔴 Red dot: Folder not found
- ⚠️ Amber warning box: Invalid files detected
- ✓ Green success: All sources validated
- ⏳ Loading state: "Checking data sources..."

---

## Technical Implementation Details

### Discovery API Changes (data_sources.py)

**New Functions:**
1. `_is_valid_access_database(file_path)` → validates database format
2. `_classify_database_type(file_path, expected_kind)` → inspects table structure

**Updated Function:**
- `discover_database_files(folder_path, kind, validate_classification=True)`
- Added `validate_classification` parameter (default True)
- Now performs 3-stage validation:
  1. Symlink resolution and containment check
  2. Database format validation (magic bytes)
  3. Database type classification (table structure)

**Security Hardening:**
- Canonical path resolution
- Path traversal protection
- Format validation before classification
- Clear rejection reasons

### Frontend Changes (main.tsx)

**New Component:**
- `SourceStatusCard` - 90 lines
- Uses React hooks (useState, useEffect)
- Fetches `/api/data-sources` on mount
- Auto-refreshes on demand
- Handles loading/error states
- Responsive Tailwind CSS styling

**Integration:**
- Inserted after login, before period selector
- Only visible to authenticated users (admin/officer)
- Does not block other UI interactions

---

## Testing Requirements

### Discovery API Re-test

Must verify all 3 fixes with same test cases:

1. **Invalid file test:**
   - Create file with `.accdb` extension but plain text content
   - Expected: Appears in `invalid[]` with database signature error

2. **Wrong folder test:**
   - Copy valid LMIS database to MIS folder
   - Expected: Appears in `invalid[]` with wrong folder error

3. **Symlink test:**
   - Create symlink in MIS folder pointing outside configured folder
   - Expected: Appears in `invalid[]` with outside-folder error

### UI Re-test

Must verify status card displays:

1. **Normal operation:**
   - Green indicators for existing folders
   - Correct file counts
   - Success message when all valid

2. **Invalid files:**
   - Amber warning box appears
   - Shows file names and reasons
   - Lists first 3, indicates "and N more"

3. **Missing folders:**
   - Red indicators for missing folders
   - Clear "Folder not found" message

4. **Refresh functionality:**
   - "Refresh" button works
   - Loading state appears
   - Status updates correctly

---

## Regression Requirements

After fixes, must re-run:

- Journey 2 (Discovery, classification and access) - FULL
- Journey 1 (Automatic startup loading) - Basic smoke test
- Journey 3 (Responsiveness during loading) - Basic smoke test

Must NOT re-run:
- Journey 4 (Configuration failures) - Not affected
- Journey 5 (Reference data) - Not affected

---

## Expected Re-test Results

| Journey | Before Fixes | After Fixes |
|---------|--------------|-------------|
| Journey 1 | PARTIAL / acceptance gap | Should remain PARTIAL (UI now present, criterion pending) |
| Journey 2 | FAIL (4 checks failed) | Should PASS (all checks fixed) |
| Journey 3 | OBSERVED PASS / criterion pending | Should remain same (not affected by fixes) |
| Journey 4 | PASS | Should remain PASS (not affected) |
| Journey 5 | PASS / integration pending | Should remain PASS (not affected) |

---

## Updated Counts

After fixes applied:

- **Before:** 23 PASS, 4 FAIL, 2 PENDING
- **Expected After:** 27 PASS, 0 FAIL, 2 PENDING

The 2 PENDING items remain:
1. Responsiveness criterion (awaiting owner approval)
2. Snapshot consumption integration (WP-04E scope)

---

## Remaining for WP-04B Acceptance

1. ✅ All findings fixed (this document)
2. ⏳ Re-run affected discovery tests
3. ⏳ Obtain independent review of fixes
4. ⏳ Owner performs personal UAT acceptance
5. ⏳ Owner reviews proposed responsiveness criterion
6. ⏳ Update PROGRESS.md to UAT PASSED after owner acceptance

**Do NOT auto-mark as passed.** Owner acceptance required.

---

## Files Changed

- `backend/app/api/data_sources.py` (+147 lines, security fixes)
- `frontend/src/main.tsx` (+107 lines, status UI)

## Evidence

- Original UAT results: `docs/WP_04B_UAT_RESULTS.md` (provided by tester)
- Fixes: Git commits 3c8ad5c and 5d1d570 on phase-04/integration
- Branch: phase-04/integration
- HEAD: 5d1d570

---

**Next Action:** Technical tester should re-run affected tests and verify all 4 findings resolved.
