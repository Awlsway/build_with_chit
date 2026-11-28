# Phase 1 reference regression setup for WP-04A

Updated 29 November 2026.

## Controlled checks

From D:/LAN2:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests/test_data_sources.py -q
```

Controlled schema/type/mapping checks run without Access credentials. Six native
regression cases skip when MIS_TEST_PATH and LMIS_TEST_PATH are not supplied;
those skips must never be described as a native pass.

## Native reference checks

Use the exact protected Phase 1 copies under .private/inputs, not an unidentified
copy under an old smoke-test directory. The MIS file is encrypted: an empty
password is not an adequate setup. Use an existing authorized proof credential
source or hidden interactive entry; never put a password in command arguments,
Git, reports or chat. Initialize COM on the thread running the readers and always
balance initialization with CoUninitialize. Set MIS_TEST_PATH, LMIS_TEST_PATH and
MIS_TEST_PASSWORD in process memory for pytest, then clear the credential.

The correction run reused the existing `backend/tests/test_access_ado.py` proof
fixture in memory and initialized COM around `pytest.main`. No new credential
source or native environment changes were introduced.

Expected six-table counts: 01Client 950; Essential 12; 2Description 353;
5Receive 178; 6Issue 230; 7Consumption 405. Total 2,128 excludes other tables.
Verify recorded schema/input identity and unchanged hashes. Do not modify the
reference databases to obtain a passing result. See WP_04A_SUMMARY.md for actual
results and remaining acceptance boundaries.
