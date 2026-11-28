# Phase 4 Table and Alias Documentation

**Version:** 1.2 (Codex Review - Corrected)  
**Phase:** 4 of 12  
**Work Package:** WP-04A  
**Date:** 26 November 2026  
**Status:** Based on Active Reference (D:\LAN)

---

## 1. Required Tables

Required tables are those that existing loading behavior always reads and publishes. Missing required tables block loading with 400 validation error.

### MIS Required Tables (3 tables - Shape Validation)

| Table Name | Purpose | Classification |
|------------|---------|----------------|
| 01Client | Clinical client records | **Required** (MIS shape validation) |
| 02IService | Immunization services | **Required** (MIS shape validation) |
| 05HIV | HIV services | **Required** (MIS shape validation) |

**Shape Validation:** MIS databases must have all 3 tables to classify as valid MIS.

### LMIS Required Tables (5 tables - Shape Validation)

| Table Name | Purpose | Classification |
|------------|---------|----------------|
| Essential | Essential medicines list | **Required** (LMIS shape validation) |
| 2Description | Item descriptions and categories | **Required** (LMIS shape validation) |
| 5Receive | Stock receipts | **Required** (LMIS shape validation) |
| 6Issue | Stock issues | **Required** (LMIS shape validation) |
| 7Consumption | Consumption records | **Required** (LMIS shape validation) |

**Shape Validation:** LMIS databases must have all 5 tables to classify as valid LMIS.

---

## 2. Optional Tables

Optional tables may be absent without blocking publication. Missing optional tables generate warnings identifying affected outputs.

### MIS Optional Tables

| Table Name | Aliases | Purpose | Notes |
|------------|---------|---------|-------|
| 03RService | - | Reproductive health services | Optional |
| 04HEService | - | Health education services | Optional |
| PE | - | Peer education records | Optional |
| ICG | - | Interest group records | Optional |
| PSEA | - | PSEA records | Optional |
| 34CBS_testing | - | Community-based testing | Optional |
| 35CBS_tester | - | CBS tester records | Optional |
| 33Testing | - | Testing records | Optional |
| DimRisk | - | Risk dimension table | Optional |
| **Dimtowns** | **25towns** | **Site/town metadata** | **Metadata - missing generates site consistency warning** |

### LMIS Optional Tables

| Table Name | Aliases | Purpose | Notes |
|------------|---------|---------|-------|
| 11PSite | - | Site metadata (names, regions) | Metadata - missing generates site consistency warning |
| **4Location** | **4 location** | **Location metadata** | **Metadata - missing generates warning** |

---

## 3. Accepted Aliases

Accepted aliases are alternative table names that existing code recognizes.

### LMIS Table Name Aliases

| Canonical Name | Accepted Aliases | Notes |
|----------------|------------------|-------|
| 2Description | "2description", "2 description" | Case-insensitive, space optional |
| 5Receive | "5receive", "5 receive" | Case-insensitive, space optional |
| 6Issue | "6issue", "6 issue" | Case-insensitive, space optional |
| 7Consumption | "7consumption", "7 consumption" | Case-insensitive, space optional |
| 4Location | "4location", "4 location" | Case-insensitive, space optional |
| Essential | "essential" | Case-insensitive only |

### MIS Table Name Aliases

| Canonical Name | Accepted Aliases | Notes |
|----------------|------------------|-------|
| Dimtowns | "dimtowns", "25towns" | Alternative name for site metadata |

**Case Handling:** All table lookups case-insensitive with whitespace normalization.

**Implementation:** Normalize to lowercase and remove spaces: `table.toLowerCase().replace(/\s/g, "")`

---

## 4. Schema Validation Rules

Based on Decision 13 (Validation Depth) and Decision 4 (Site Warning Policy):

### Discovery Time (GET /api/data-sources)
- File exists and is readable
- File is Access database (.accdb or .mdb)
- **Classification:** Normalize table names (lowercase, remove spaces), check shape:
  - MIS: Must have 01client, 02iservice, 05hiv
  - LMIS: Must have essential, 2description, 5receive, 6issue, 7consumption
- Report: fileName, kind (mis/lmis), size, modifiedAt

### Load Time Validation
- Required tables exist (shape validation)
- **Required columns exist in each required table**
- **Column types compatible** (dates, numbers, text, nulls)
- Extra columns allowed (do not block)
- Missing optional tables: warning only
- Missing required tables/columns or incompatible types: block with 400

### Type Compatibility
- Dates: Access Date/Time → Python datetime
- Numbers: Access Number → Python int/float/Decimal
- Text: Access Text/Memo → Python str
- Nulls: Access Null → Python None

---

## 5. Phase 1 Six-Table Regression Baseline

The Phase 1 proof verified these exact counts as a regression check:

| Source | Table | Rows | Columns | Classification |
|--------|-------|------|---------|----------------|
| MIS | 01Client | 950 | 25 | Required (shape) |
| LMIS | Essential | 12 | 4 | Required (shape) |
| LMIS | 2Description | 353 | 8 | Required (shape) |
| LMIS | 5Receive | 178 | 13 | Required (shape) |
| LMIS | 6Issue | 230 | 10 | Required (shape) |
| LMIS | 7Consumption | 405 | 11 | Required (shape) |
| **Total** | **6 tables** | **2,128** | - | **Phase 1 subset** |

**Source:** ADO_PARITY_RESULT.json

**Note:** Phase 1 proof used only 1 of 3 required MIS tables and all 5 required LMIS tables.

**Regression Test:** WP-04A acceptance requires this exact count verification with Phase 1 reference files.

---

## 6. Complete Table Inventory

### MIS Tables (13 total)

**Required (3):** 01Client, 02IService, 05HIV  
**Optional Service (9):** 03RService, 04HEService, PE, ICG, PSEA, 34CBS_testing, 35CBS_tester, 33Testing, DimRisk  
**Metadata (1):** Dimtowns (alias: 25towns)

### LMIS Tables (7 total)

**Required (5):** Essential, 2Description, 5Receive, 6Issue, 7Consumption  
**Metadata (2):** 11PSite, 4Location

**Total:** 20 tables (13 MIS + 7 LMIS)

---

## 7. Implementation Notes

### Alias Resolution
1. Get actual table names from database
2. For each canonical name, check aliases (case-insensitive, space-normalized)
3. Map canonical name → actual database table name
4. Query using actual table names
5. Return data keyed by canonical names

### Shape Validation
- MIS: Requires 01Client, 02IService, 05HIV (normalized matching)
- LMIS: Requires Essential, 2Description, 5Receive, 6Issue, 7Consumption (normalized matching)
- Missing required: 400 validation error
- Missing optional: warning only

### Column/Type Validation
- For each required table, validate required columns exist
- Validate column types compatible with expected types
- Extra columns allowed
- Missing required columns: 400 validation error
- Incompatible types: 400 validation error

---

## 8. Source Reference

**Active Reference:** D:\LAN (current implementation)
**Historical Sources:** Cross-checked against old demo, Phase 1 proof

**Key Corrections from Codex Review:**
- Added Dimtowns/25towns (MIS metadata)
- Added 4Location (LMIS metadata)
- Fixed alias mapping (canonical → actual before querying)
- Clarified column/type validation requirements

---

**Version History:**
- 1.0 (26 Nov 2026): Initial draft based on Phase 1 proof code
- 1.1 (26 Nov 2026): Complete investigation from old demo source
- 1.2 (26 Nov 2026): Corrected per Codex review - active reference reconciliation

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>

---

## 1. Required Tables

Required tables are those that existing loading behavior always reads and publishes. Missing required tables block loading with 400 validation error.

### MIS Required Tables (3 tables)

Based on old demo `hasMisShape()` validation, MIS databases must have these 3 core tables:

| Table Name | Purpose | Classification |
|------------|---------|----------------|
| 01Client | Clinical client records | **Required** (MIS shape validation) |
| 02IService | Immunization services | **Required** (MIS shape validation) |
| 05HIV | HIV services | **Required** (MIS shape validation) |

**Shape Validation:** Old demo required these 3 tables to classify as valid MIS database.

### LMIS Required Tables (5 tables)

Based on old demo `hasLmisShape()` validation, LMIS databases must have these 5 tables:

| Table Name | Purpose | Classification |
|------------|---------|----------------|
| Essential | Essential medicines list | **Required** (LMIS shape validation) |
| 2Description | Item descriptions and categories | **Required** (LMIS shape validation) |
| 5Receive | Stock receipts | **Required** (LMIS shape validation) |
| 6Issue | Stock issues | **Required** (LMIS shape validation) |
| 7Consumption | Consumption records | **Required** (LMIS shape validation) |

**Shape Validation:** Old demo required all 5 tables to classify as valid LMIS database.

---

## 2. Optional Tables

Optional tables are those that may be absent without blocking publication. Missing optional tables generate warnings identifying affected outputs.

### MIS Optional Tables (9 tables)

Old demo defined additional MIS tables beyond the 3 required for shape validation:

| Table Name | Purpose | Notes |
|------------|---------|-------|
| 03RService | Reproductive health services | Optional - may be missing |
| 04HEService | Health education services | Optional - may be missing |
| PE | Peer education records | Optional - may be missing |
| ICG | Interest group records | Optional - may be missing |
| PSEA | PSEA records | Optional - may be missing |
| 34CBS_testing | Community-based testing | Optional - may be missing |
| 35CBS_tester | CBS tester records | Optional - may be missing |
| 33Testing | Testing records | Optional - may be missing |
| DimRisk | Risk dimension table | Optional - may be missing |

**Total MIS Tables:** 12 (3 required + 9 optional)

### LMIS Optional Tables

Old demo defined site metadata table:

| Table Name | Purpose | Notes |
|------------|---------|-------|
| 11PSite | Site metadata (names, regions) | Optional - missing generates site consistency warning |

**Total LMIS Tables:** 6 (5 required + 1 optional)

---

## 3. Accepted Aliases

Accepted aliases are alternative table or column names that existing code recognizes.

### Table Name Aliases

Old demo recognized table names with or without spaces in numeric prefixes:

| Canonical Name | Accepted Aliases | Notes |
|----------------|------------------|-------|
| 2Description | "2description", "2 description" | Case-insensitive, space optional |
| 5Receive | "5receive", "5 receive" | Case-insensitive, space optional |
| 6Issue | "6issue", "6 issue" | Case-insensitive, space optional |
| 7Consumption | "7consumption", "7 consumption" | Case-insensitive, space optional |
| Essential | "essential" | Case-insensitive only |

**Case Handling:** All table lookups case-insensitive with whitespace normalization.

**Implementation Note:** Old demo used `table.toLowerCase().replace(/\s/g, "")` for normalization.

### Column Name Aliases

**Status:** No explicit column aliases identified in old demo.

**Implementation:** Old demo used column names as-is from Access schema (case-sensitive at column level).

---

## 4. Schema Validation Rules

Based on Decision 13 (Validation Depth) and old demo behavior:

### Discovery Time (GET /api/data-sources)
- File exists and is readable
- File is Access database (.accdb or .mdb)
- **Classification:** Normalize table names (lowercase, remove spaces), check shape:
  - MIS: Must have 01client, 02iservice, 05hiv
  - LMIS: Must have essential, 2description, 5receive, 6issue, 7consumption
- Report: fileName, kind (mis/lmis), size, modifiedAt

### Load Time Validation
- Required tables exist (shape validation)
- Required columns exist in each table with compatible types
- Extra columns allowed (do not block)
- Missing optional tables: warning only
- Missing required tables/columns or incompatible types: block with 400

### Type Compatibility
- Dates: Access Date/Time → Python datetime
- Numbers: Access Number → Python int/float/Decimal
- Text: Access Text/Memo → Python str
- Nulls: Access Null → Python None

---

## 5. Phase 1 Six-Table Regression Baseline

The Phase 1 proof verified these exact counts as a regression check:

| Source | Table | Rows | Columns | Classification |
|--------|-------|------|---------|----------------|
| MIS | 01Client | 950 | 25 | Required (shape) |
| LMIS | Essential | 12 | 4 | Required (shape) |
| LMIS | 2Description | 353 | 8 | Required (shape) |
| LMIS | 5Receive | 178 | 13 | Required (shape) |
| LMIS | 6Issue | 230 | 10 | Required (shape) |
| LMIS | 7Consumption | 405 | 11 | Required (shape) |
| **Total** | **6 tables** | **2,128** | - | **Phase 1 subset** |

**Source:** ADO_PARITY_RESULT.json

**Note:** Phase 1 proof used only 1 of 3 required MIS tables and all 5 required LMIS tables.

**Regression Test:** WP-04A acceptance requires this exact count verification with Phase 1 reference files as additional check.

---

## 6. Complete Table Inventory for Phase 4

### MIS Tables (12 total)

**Required (3):** 01Client, 02IService, 05HIV  
**Optional (9):** 03RService, 04HEService, PE, ICG, PSEA, 34CBS_testing, 35CBS_tester, 33Testing, DimRisk

### LMIS Tables (6 total)

**Required (5):** Essential, 2Description, 5Receive, 6Issue, 7Consumption  
**Optional (1):** 11PSite

### Implementation Strategy

**WP-04A Adapters:**
- Implement readers supporting all 18 tables (12 MIS + 6 LMIS)
- Shape validation: 3 MIS or 5 LMIS required tables
- Optional tables: warnings only when missing
- Table name normalization: lowercase, remove spaces for matching

**Phase 1 Regression:**
- Verify 2,128 rows across 6 Phase 1 tables as baseline
- Full 18-table support verified during WP-04B/C loading operations

---

## 7. Site Warning Policy (Decision 4)

| Condition | Treatment |
|-----------|-----------|
| Missing 11PSite (site metadata) | Warning: "Site metadata missing; site consistency not confirmed" |
| Missing optional service tables | Warning: "Optional table [name] missing; [affected outputs] unavailable" |
| Missing required shape tables | Block: 400 validation error |

---

## 8. Findings Summary

**Investigation Source:** D:\LAN\.local-history\20261028\scratch\release-source-ff188cb-20261028\server\data-source-service.ts

**Key Discoveries:**
1. MIS requires 3 core tables (not just 01Client): 01Client, 02IService, 05HIV
2. MIS has 9 additional optional tables
3. LMIS requires all 5 tables from Phase 1 proof
4. LMIS has 1 optional site metadata table (11PSite)
5. Table name aliases: space-insensitive for numeric-prefixed tables
6. Case-insensitive table matching with whitespace normalization

**Impact on WP-04A:**
- Need to update adapters to support all 18 tables (not just Phase 1 six)
- Need to implement shape validation (3 MIS or 5 LMIS required)
- Need to implement table name normalization and alias matching
- Phase 1 regression remains valid (subset of full inventory)

---

**Version History:**
- 1.0 (26 Nov 2026): Initial draft based on Phase 1 proof code
- 1.1 (26 Nov 2026): Complete investigation from old demo source

**Status:** Investigation complete, ready to update adapters

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>

---

## 1. Required Tables

Required tables are those that existing loading behavior always reads and publishes. Missing required tables block loading with 400 validation error.

### MIS Required Tables

| Table Name | Purpose | Key Columns (Subset) | Notes |
|------------|---------|---------------------|-------|
| 01Client | Clinical client records | ClientID, DateOfBirth, Sex, RegisterDate, etc. | Primary MIS table for clinical calculations |

### LMIS Required Tables

| Table Name | Purpose | Key Columns (Subset) | Notes |
|------------|---------|---------------------|-------|
| Essential | Essential medicines list | ItemCode, ItemDescription, Unit, Category | Defines tracked items |
| 2Description | Item descriptions and categories | ItemCode, Description, Category, etc. | Item metadata |
| 5Receive | Stock receipts | ReceiptDate, ItemCode, Quantity, Source, etc. | Incoming stock transactions |
| 6Issue | Stock issues | IssueDate, ItemCode, Quantity, Recipient, etc. | Outgoing stock transactions |
| 7Consumption | Consumption records | ConsumptionDate, ItemCode, Quantity, etc. | Usage tracking |

---

## 2. Optional Tables

Optional tables are those that may be absent without blocking publication. Missing optional tables generate warnings identifying affected outputs.

**Current Status:** Phase 1 proof uses only the required tables above. Phase 4 scope is "all tables required by existing loading behavior."

**Investigation Needed:** Review old demo source to identify any additional tables that may be optional (e.g., site metadata, targets, EDB templates).

**Provisional List:**
- Site metadata tables (names TBD from old demo investigation)
- Targets tables (year-specific, per Decision 7)
- EDB template tables (semester-specific, per Decision 7)

---

## 3. Accepted Aliases

Accepted aliases are alternative table or column names that existing code recognizes.

### Table Name Aliases

**Current Status:** Phase 1 proof code uses exact table names only. No aliases currently recognized.

**Investigation Needed:** Review old demo source to identify any table name variations that were supported (e.g., different naming conventions across MIS/LMIS versions).

**Provisional:** None identified yet

### Column Name Aliases

**Current Status:** Phase 1 proof code uses column names as-is from Access schema. No explicit alias mapping.

**Investigation Needed:** Review old demo calculation code to identify any column name variations that were handled (e.g., "ItemCode" vs "Item_Code", case variations).

**Provisional:** None identified yet

---

## 4. Schema Validation Rules

Based on Decision 13 (Validation Depth) and Decision 4 (Site Warning Policy):

### Discovery Time (GET /api/data-sources)
- File exists and is readable
- File is Access database (.accdb or .mdb)
- Classify as MIS or LMIS by configured folder location
- Report: fileName, size, modifiedAt

### Load Time Validation
- Required tables exist
- Required columns exist in each table with compatible types
- Extra columns allowed (do not block)
- Missing optional tables: warning only
- Missing required tables/columns or incompatible types: block with 400

### Type Compatibility
- Dates: Access Date/Time → Python datetime
- Numbers: Access Number → Python int/float/Decimal
- Text: Access Text/Memo → Python str
- Nulls: Access Null → Python None

---

## 5. Phase 1 Six-Table Regression Baseline

The Phase 1 proof verified these exact counts as a regression check:

| Source | Table | Rows | Columns |
|--------|-------|------|---------|
| MIS | 01Client | 950 | 25 |
| LMIS | Essential | 12 | 4 |
| LMIS | 2Description | 353 | 8 |
| LMIS | 5Receive | 178 | 13 |
| LMIS | 6Issue | 230 | 10 |
| LMIS | 7Consumption | 405 | 11 |
| **Total** | **6 tables** | **2,128** | - |

**Source:** ADO_PARITY_RESULT.json

**Regression Test:** WP-04A acceptance requires this exact count verification with Phase 1 reference files as additional check beyond all required tables.

---

## 6. Next Steps for WP-04A

1. ✅ Document known required tables (MIS: 1, LMIS: 5)
2. ⏳ Investigate old demo source for optional tables
3. ⏳ Investigate old demo source for accepted aliases
4. ⏳ Build adapters supporting all identified required tables and aliases
5. ⏳ Verify Phase 1 six-table regression (2,128 rows)

---

## 7. Investigation Plan

To complete this documentation, need to:

1. Review old demo TypeScript source for:
   - Additional table references beyond Phase 1 six
   - Table name variations/aliases
   - Column name variations/aliases
   - Optional vs required table handling
   
2. Review old demo for:
   - Site metadata table names
   - Targets table names and structure
   - EDB template table names
   
3. Update this document with findings

4. Implement adapters covering all identified tables

---

**Version History:**
- 1.0 (26 Nov 2026): Initial draft based on Phase 1 proof code

**Status:** Requires investigation of old demo source to complete

---

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
