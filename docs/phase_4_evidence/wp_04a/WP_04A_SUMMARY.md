# WP-04A correction summary

**Date:** 29 November 2026
**Baseline:** cf48e63 plus existing owner/developer working edits.
**Status:** Corrections implemented; independent developer review and integration pending.

## Changes

- Replaced guessed schema labels with the independently recorded ADO field names
  and types. Six proof-table definitions match ADO_CANDIDATE_RESULT.json; service
  date/code fields were checked against the representative D:/LAN schema metadata.
- Kept Dimtowns and 25towns as distinct canonical entries and retained the town
  aliases. Shared physical tables are read once. Added distinct-record tests.
- Native ACE rejected the previously proposed SELECT TOP 0 query. Replaced it
  with SELECT * FROM [table] WHERE 1=0, verified on protected Access copies.
- Replaced vacuous type tests with exact datetime (including time), None, empty
  string, numeric zero and Decimal assertions through production row extraction.
- Added controlled tests of every required table: missing column and incompatible
  type rejection, valid empty tables, extra columns, physical-name aliases, and
  resource cleanup. Fixed the baseline sum to include the six proof tables only.
- Removed appended conflicting decision and inventory drafts. Retained recorded
  approvals without creating new owner approvals or claiming phase acceptance.

## Verification

- Focused tests with the existing native proof fixture and COM initialization:
  **47 passed**, including all six reference-file regression tests. One pytest
  plugin import/rewrite warning; no failed or skipped focused checks.
- Native LMIS direct read: 12 / 353 / 178 / 230 / 405 baseline rows, plus 11PSite
  (1 row) and 4Location (55 rows); input hash unchanged.
- Native regression verifies protected MIS and LMIS inputs unchanged and the
  six-table total of 2,128. Credentials reused from the existing proof fixture
  in memory only; never written to this report or sent in command arguments.
- Exact-value controlled tests establish reader behavior. The native baseline
  establishes actual reading/schema/count/integrity behavior for the recorded
  files; it does not establish every possible native type or every office schema.
- Broader backend run: **262 passed, 9 failed, 6 skipped** (211.46 seconds).
  Failures are in test_config.py (6), test_integration_config.py (1), and
  test_logging.py (2). All nine reproduce in an isolated archive of the unchanged
  baseline cf48e63: **25 passed, 9 failed** for those three files. Thus the broader
  suite is not green; these pre-existing configuration/year/path/logging failures
  remain outside this correction scope and require disposition before a phase gate.
  The broad run began during the correction cycle; the final changed reader code
  was subsequently verified by the 47-pass focused/native run above.

## Message to the next developer

Investigate the actual source and schema evidence before coding names or types.
A pointer file is not the schema. Replace superseded sections instead of appending
new implementations or duplicate documents. A test must fail for the defect it
claims to catch: use known values and negative cases, never `assert True`, `or True`
or a search that succeeds without finding the expected value. Run the changed
checks yourself and distinguish mocks, native results, independent review and
owner acceptance. Report failures and skips explicitly. These corrections still
need review by a developer who did not author them before integration.
