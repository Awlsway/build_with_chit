# Phase 4 Table and Alias Documentation

**Version:** 1.0  
**Phase:** 4 of 12  
**Work Package:** WP-04A  
**Date:** 26 November 2026  
**Status:** Draft for Codex Review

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
