# WP-04A Column Requirements Investigation

**Status:** Needs Investigation in D:\LAN  
**Date:** 26 November 2026  
**Codex Finding:** Schema validation incomplete - only checks column count, not names/types

---

## Investigation Needed

To implement proper column/type validation per Decision 13, we need to investigate:

### Primary Sources
1. **D:\LAN\scratch\access-schema-current.json** - Complete schema definitions with column names and ADO types
2. **Existing calculation code** - Which columns are actually used by existing loading/calculation logic
3. **Phase 1 evidence** - Known working column sets from ADO_PARITY_RESULT.json

### Required Information Per Table

For each of the Phase 1 six tables, document:

#### Column Names
- Required column names (must be present)
- Accepted aliases for column names (if any)
- Optional columns (extra columns allowed)

#### ADO Type Numbers
- Compatible ADO type numbers for each required column
- Example: Date columns should accept ADO date types (7, 133, 134)
- Numeric columns should accept numeric types (2, 3, 4, 5, 6, 14, 17, 18, 19, 20, 21)
- Text columns should accept text types (8, 129, 130, 131, 200, 201, 202, 203)

#### Null Handling
- Which columns allow NULL values
- Which columns must have non-null values
- Based on actual existing behavior, not assumptions

---

## Phase 1 Tables to Investigate

### MIS: 01Client (25 columns)
**Known from Phase 1:** 950 rows, 25 columns  
**Needs:** Column names, types, null handling

### LMIS: Essential (4 columns)
**Known from Phase 1:** 12 rows, 4 columns  
**Needs:** Column names, types, null handling

### LMIS: 2Description (8 columns)
**Known from Phase 1:** 353 rows, 8 columns  
**Needs:** Column names, types, null handling

### LMIS: 5Receive (13 columns)
**Known from Phase 1:** 178 rows, 13 columns  
**Needs:** Column names, types, null handling

### LMIS: 6Issue (10 columns)
**Known from Phase 1:** 230 rows, 10 columns  
**Needs:** Column names, types, null handling

### LMIS: 7Consumption (11 columns)
**Known from Phase 1:** 405 rows, 11 columns  
**Needs:** Column names, types, null handling

---

## Implementation Plan

Once investigation is complete:

1. **Create schema_definitions.py** with column requirements:
```python
MIS_SCHEMA = {
    '01Client': {
        'required_columns': [
            {'name': 'ColumnName', 'aliases': [], 'ado_types': [2, 3], 'nullable': True},
            # ... all required columns
        ]
    }
}

LMIS_SCHEMA = {
    'Essential': {
        'required_columns': [...]
    },
    # ... other tables
}
```

2. **Update validate_schema()** to check:
   - Required column names present (with alias matching)
   - Column types compatible with schema definition
   - Use `SELECT TOP 0 * FROM [table]` to get structure without loading records

3. **Add focused tests**:
   - Valid schema passes
   - Missing required column fails with clear error
   - Incompatible type fails
   - Column aliases work
   - Extra columns allowed
   - Empty tables (0 rows) pass structure validation

4. **Verify against Phase 1 reference databases**

---

## Blocking Issue

Cannot read D:\LAN\scratch\access-schema-current.json from this session due to workspace restrictions.

**Options:**
1. User provides schema file content
2. User grants /add-dir permission for D:\LAN
3. Manual investigation and reporting

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
