# Phase 4 Table and Alias Documentation

**Version:** 1.3 - consolidated corrections
**Date:** 29 November 2026
**Scope:** WP-04A representative source adapter; native verification remains separate.

## Authoritative inventory

| Source | Required classification tables | Optional service/lookup tables | Optional metadata dataset entries |
| --- | --- | --- | --- |
| MIS | 01Client, 02IService, 05HIV | 03RService, 04HEService, PE, ICG, PSEA, 34CBS_testing, 35CBS_tester, 33Testing, DimRisk | Dimtowns, 25towns |
| LMIS | Essential, 2Description, 5Receive, 6Issue, 7Consumption | None beyond this inventory | 11PSite, 4Location |

There are 14 MIS and 7 LMIS canonical entries. These are dataset entries, not
necessarily 21 distinct physical tables: Dimtowns may fall back to 25towns.
Classification presence is distinct from column/type validation. Missing optional
metadata generates warnings; missing required structure rejects the candidate.
The database is never modified and no calculation rules are changed.

## Table aliases and mapping

| Canonical entry | Search candidates in priority order |
| --- | --- |
| Dimtowns | Dimtowns, 25towns, 25town, towns, township |
| 25towns | 25towns only |
| 2Description | 2Description, 2 Description |
| 5Receive | 5Receive, 5 Receive |
| 6Issue | 6Issue, 6 Issue |
| 7Consumption | 7Consumption, 7 Consumption |
| 4Location | 4Location, 4 Location |
| Other entries | Their canonical names |

Matching ignores case and whitespace. Query the actual physical name, then return
canonical keys. If both town tables exist, retain their distinct records. If only
25towns exists, both canonical entries use it. If another town alias alone exists,
25towns remains unavailable. Read shared physical tables once per load.

## Column/type contract and provenance

The executable source of required columns is
`backend/app/services/data_sources/schema_definitions.py`.

- The six proof tables use the names and ADO types recorded in
  `docs/phase_1_evidence/ADO_CANDIDATE_RESULT.json`.
- 02IService requires ISDate (date/time) and CCode (text).
- 05HIV requires Testing Date (date/time) and CCode (text).
- Those service columns were checked against the representative schema metadata
  at `D:/LAN/scratch/access-schema-798ae765-bde0-4063-8638-de256c3c59b1/results.json`.
  `access-schema-current.json` is a pointer to that directory, not the schema itself.
- 01Client includes Genders, Marrital, Risk1/Risk2 and Previous HTC Status;
  do not substitute guessed labels such as Sex, Marital or Previous HIV Status.
- 5Receive includes ExDate, Rtype and OB, not invented alternate field names.
- Extra columns are accepted; nulls are retained. No unverified column aliases are
  introduced. Later calculation work must extend requirements from actual consumers.
- ADO Numeric (131) is not text. DBTimeStamp is 135; DBTime (134) alone is not a date.

Validate field names and compatible ADO types using SELECT * FROM [table] WHERE 1=0, including empty
tables. Missing required columns or incompatible types raise validation errors
before candidate acceptance. This representative profile does not establish
compatibility with every office/schema version. Full clinical/logistics engines
remain Phase 5 scope.

## Source safety and discovery handoff

Active behavioral reference: read-only `D:/LAN/server/data-source-service.ts`.
Discovery/classification remains a later service responsibility: retain approved
roots, Windows path handling, extension support, source-kind classification and
site warnings. This adapter inventory does not authorize arbitrary path access.

## Verification and limits

The six-table native baseline is 950 + 12 + 353 + 178 + 230 + 405 = 2,128 rows,
only for the exact recorded input files. Other tables do not enter that sum.

Controlled tests exercise production readers with independent recorded schema
metadata: valid empty tables, extra columns, rejected missing columns/types,
actual-name aliases, separate town entries and exact datetime/None/empty-text/
zero/Decimal preservation through row extraction. Native encrypted reads, COM/ACE
conversion and file integrity require their own observed results; mocks cannot
establish those results.

## Revision history

1.0-1.2: earlier inventory drafts (preserved in Git history).
1.3: removed conflicting appended inventories; reconciled independent schema
metadata, separate town entries, alias behavior and honest evidence boundaries.
