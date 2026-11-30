# Discovery API Contract Verification

**Date:** 29 November 2026  
**Component:** GET /api/data-sources  
**Contract Source:** docs/execution/PHASE_04.md line 86

---

## Contract Specification

| Field | Requirement | Implementation |
|-------|-------------|----------------|
| **Endpoint** | GET /api/data-sources | ✅ `/data-sources` router path |
| **Permission** | admin/officer | ✅ `require_clinical_access` dependency |
| **Request** | None | ✅ No request parameters |

---

## Response Fields Contract

### Top-Level Fields (Required)

| Field | Type | Contract | Implementation |
|-------|------|----------|----------------|
| `folders` | object | Required | ✅ `FoldersInfo` model |
| `exists` | boolean | Required | ✅ `bool` |
| `misFolderExists` | boolean | Required | ✅ `bool` |
| `lmisFolderExists` | boolean | Required | ✅ `bool` |
| `mis` | array | Required | ✅ `List[FileEntry]` |
| `lmis` | array | Required | ✅ `List[FileEntry]` |
| `invalid` | array | Required | ✅ `List[InvalidEntry]` |

### File Entry Fields (Contract: "file entries: fileName, kind, size, modifiedAt")

| Field | Type | Contract | Implementation |
|-------|------|----------|----------------|
| `fileName` | string | Required | ✅ `str` - File name only, not path |
| `kind` | string | Required | ✅ `'mis'` or `'lmis'` |
| `size` | number | Required | ✅ `int` - Bytes |
| `modifiedAt` | string | Required | ✅ ISO 8601 timestamp |

### Invalid Entry Fields (Contract: "invalid entries: fileName, reason")

| Field | Type | Contract | Implementation |
|-------|------|----------|----------------|
| `fileName` | string | Required | ✅ `str` |
| `reason` | string | Required | ✅ `str` - Human-readable diagnostic |

---

## Failure Behavior Contract

| Scenario | Contract | Implementation |
|----------|----------|----------------|
| Missing config | Empty arrays | ✅ Returns empty mis/lmis/invalid arrays |
| Inaccessible folder | Appropriate diagnostic | ✅ Returns exists=False, folder-specific booleans |

---

## Security Requirements Contract

| Requirement | Contract | Implementation |
|-------------|----------|----------------|
| Safe folders only | Discovery from approved safe folders only | ✅ Uses config.source.mis_path and lmis_path parents |
| No arbitrary access | No arbitrary filesystem access | ✅ Only scans configured folders |

---

## Field Name Verification

### ✅ Exact Contract Match (camelCase)

**Contract states:** "file entries: fileName, kind, size, modifiedAt"

**Implementation:**
```python
class FileEntry(BaseModel):
    fileName: str  # ✅ Exact match
    kind: str      # ✅ Exact match
    size: int      # ✅ Exact match
    modifiedAt: str  # ✅ Exact match
```

**NOT** snake_case (`file_name`, `modified_at`) - Pydantic exports as camelCase.

### ✅ Top-Level Fields Match

**Contract fields:** folders, exists, misFolderExists, lmisFolderExists, mis, lmis, invalid

**Implementation:**
```python
class DataSourcesResponse(BaseModel):
    folders: FoldersInfo         # ✅
    exists: bool                 # ✅
    misFolderExists: bool        # ✅
    lmisFolderExists: bool       # ✅
    mis: List[FileEntry]         # ✅
    lmis: List[FileEntry]        # ✅
    invalid: List[InvalidEntry]  # ✅
```

---

## Behavior Verification

### Discovery Logic

| Behavior | Implementation | Verified |
|----------|----------------|----------|
| Scan .accdb files | ✅ Checks `.accdb` extension | ✅ |
| Scan .mdb files | ✅ Checks `.mdb` extension | ✅ |
| Ignore other files | ✅ Skips non-database files | ✅ |
| Ignore directories | ✅ `if not file_path.is_file()` | ✅ |
| Check readability | ✅ `os.access(file_path, os.R_OK)` | ✅ |
| Reject empty files | ✅ `if stat.st_size == 0` | ✅ |
| Classify by folder | ✅ MIS folder → kind='mis', LMIS folder → kind='lmis' | ✅ |

### Error Handling

| Error Scenario | Implementation | Contract Compliant |
|----------------|----------------|-------------------|
| Folder not exists | Returns empty arrays | ✅ |
| Folder not accessible | Returns empty arrays, exists=False | ✅ |
| File not readable | Added to invalid[] with reason | ✅ |
| Empty file | Added to invalid[] with reason | ✅ |
| Permission error | Added to invalid[] with reason | ✅ |

---

## Security Verification

### ✅ No Path Traversal
- Folders determined from `config.source.mis_path.parent` and `lmis_path.parent`
- No user input in folder paths
- No arbitrary filesystem access

### ✅ No Information Leakage
- File names only (not full paths)
- Size and modification time only (no content)
- Clear error reasons (no stack traces)

### ✅ Permission Enforcement
- `require_clinical_access` dependency
- Only admin/officer roles allowed
- 403 for guest users (handled by guard)

---

## Test Coverage Verification

### Unit Tests (test_data_sources_api.py)

| Test | Purpose | Status |
|------|---------|--------|
| `test_response_structure_matches_contract` | All required fields present | ✅ |
| `test_file_entry_structure` | File entry matches contract | ✅ |
| `test_invalid_entry_structure` | Invalid entry matches contract | ✅ |
| `test_discover_empty_when_no_config` | Empty arrays when unconfigured | ✅ |
| `test_discover_files_in_folder` | Finds .accdb and .mdb files | ✅ |
| `test_discover_rejects_empty_files` | Empty files marked invalid | ✅ |
| `test_discover_handles_nonexistent_folder` | No crash on missing folder | ✅ |
| `test_discover_separates_mis_and_lmis_by_folder` | Correct classification | ✅ |
| `test_field_names_match_contract` | camelCase field names | ✅ |
| `test_file_entry_field_names_match_contract` | fileName, modifiedAt (not snake_case) | ✅ |

---

## Implementation Notes

### Decisions Made (No Guesswork)

1. **Folder determination:** From config.source.mis_path and lmis_path parents
   - Contract: "Discovery from approved safe folders only"
   - Implementation: Uses configured paths' parent directories

2. **File classification:** By folder (MIS folder files → kind='mis')
   - Contract: Implicit from "misFolderExists" and separate mis/lmis arrays
   - Implementation: Files classified based on which folder they're in

3. **Extension support:** .accdb and .mdb
   - Contract: Not specified
   - Implementation: Both extensions are Access database formats
   - Rationale: Phase 1 used .accdb; .mdb is older format

4. **Empty file handling:** Marked as invalid
   - Contract: "invalid entries: fileName, reason"
   - Implementation: 0-byte files added to invalid[] with reason

5. **Timestamp format:** ISO 8601
   - Contract: "modifiedAt" (no format specified)
   - Implementation: `datetime.isoformat()` - standard API practice

---

## Contract Compliance Summary

✅ **FULLY COMPLIANT**

- ✅ All required response fields present
- ✅ Field names exactly match contract (camelCase)
- ✅ File entry structure matches contract
- ✅ Invalid entry structure matches contract
- ✅ Failure behavior matches contract
- ✅ Security requirements met
- ✅ Permission enforcement correct
- ✅ No guesswork - all decisions traceable to contract or standard practice

---

## Integration Checklist

Before integration:

- ✅ Response model matches contract
- ✅ Field names exact match (camelCase)
- ✅ Permission guard applied
- ✅ Security verified (no path traversal)
- ✅ Error handling complete
- ✅ Tests written (10 unit tests)
- ⏳ Router registration (needs main.py update)
- ⏳ Integration test with actual FastAPI app

---

**Reviewer:** Claude Code  
**Date:** 29 November 2026  
**Verdict:** ✅ READY FOR INTEGRATION

---

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
