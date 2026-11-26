# Encrypted Access reader investigation — steps 1–3

Date: 25 November 2026. Status: steps 1–3 completed and results ready for review.
Architecture implementation paused. Step 4 has NOT started.
Owner approved documentation, authoritative research and controlled tests only.
Step 4 (technology/architecture decision) is explicitly deferred until after
step 3 results are shared. No new adapter is selected by this investigation.

## 1. Evidence to capture

Exact protected input copies: D:\LAN2\.private\inputs\MY6.accdb and LMY6.accdb.
Originals in D:\LAN remain read-only references. Record hashes before/after,
read-only attributes, actual header encryption metadata, Python/driver bitness,
driver file version and secret-free connection settings. Never save passwords,
cryptographic keys, verifier/salt blobs, connection strings containing secrets
or clinical rows in this report. No removal of encryption, repair, conversion or
source writes. Only header metadata was decoded in memory for identification.

Owner evidence: the exact MY6 copy opens in Microsoft Access with the password
entered locally; screenshot shows the exact path and Read-Only status. The yellow
banner is a read-only notice, not a security/password rejection. That evidence
is not a successful external ODBC connection.

Prior result: Python 3.11.9 x64 / pyodbc 5.3.0 / ACEODBC.DLL 16.0.19127.20800.
ODBC name: Microsoft Access Driver (*.mdb, *.accdb). Failed settings:

```text
DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};
DBQ=<absolute protected-copy path>;PWD=<redacted>;READONLY=TRUE;
pyodbc: readonly=True, timeout=10, autocommit=False
```

Earlier variants added ANSI, UID=Admin, ExtendedAnsiSQL=1 or autocommit=True.
They did not fix MY6 in this session; unencrypted LMY6 was readable. Operator-run
test outside this session returned 42000/password rejection without registry errors;
restricted-session failures additionally included ACE temporary-registry messages.
Neither observation alone establishes the reason for the failure.

### Recorded file and driver details

| Item | Observed value |
| --- | --- |
| MIS copy | MY6.accdb, 6,164,480 bytes, OS ReadOnly attribute set |
| MIS SHA-256 | 2bd8f3e5752c83da2a5305aeef6c6474ddd745fa4d9ac8a514892902b2524230 |
| LMIS copy | LMY6.accdb, 6,266,880 bytes, OS ReadOnly attribute set |
| LMIS SHA-256 | 962068a42b7b7e0fdba31be31b4a2c90d4d52d4a10d099b13ba06d4259eded36 |
| File header / page size | Standard ACE DB; format-version byte 3; 4,096-byte pages |
| MIS encryption metadata | Office Agile provider 4.4; AES-CBC, 256-bit data key; SHA-512 |
| MIS password-key derivation metadata | AES-CBC, 256 bits, SHA-512, 100,000 iterations, 16-byte block |
| LMIS encryption metadata | Office page-encoding key is zero; no Office page encryption indicated |
| Python / architecture | CPython 3.11.9, 64-bit |
| ODBC Python bridge | pyodbc 5.3.0 |
| ODBC driver file/product version | ACEODBC.DLL 16.0.19127.20800 |
| Driver location | C:\Program Files\Microsoft Office\root\VFS\ProgramFilesCommonX64\Microsoft Shared\Office16\ACEODBC.DLL |

Encryption values are read from the actual file header using the existing parser's
format/deobfuscation routines. They are not inferred from the .accdb extension
or Access window title, and are not a full Microsoft file-format certification.
No salt, password-verifier value or derived key is exported. Supporting records:
ACCESS_ENCRYPTION_METADATA.json and ACCESS_DRIVER_ENVIRONMENT.json.

## 2. Authoritative research

The reviewed documentation does not establish that encrypted ACCDB is impossible
to access from Python. It describes native interfaces and relevant settings:

| Source | What it supports / limits |
| --- | --- |
| [Microsoft: connect to an Access data source](https://learn.microsoft.com/en-us/sql/integration-services/import-export-data/connect-to-an-access-data-source-sql-server-import-and-export-wizard?view=sql-server-ver17) | Distinguishes user/workgroup credentials from a database-wide password; documents Jet OLEDB:Database Password. ACE OLE DB 16.0 is listed. A configuration example is not a guarantee for every file/encryption combination. |
| [Microsoft: Access Runtime](https://support.microsoft.com/en-us/access/download-and-install-microsoft-365-access-runtime) | Provides ODBC/OLE DB/DAO connectivity and bitness/Office compatibility guidance. Separately cautions against system-account/server-side service scenarios; a local read does not settle deployment suitability. |
| [pyodbc maintainer: module API](https://github.com/mkleehammer/pyodbc/wiki/The-pyodbc-Module) | Documents connection-string forwarding, ANSI, readonly preconnect attributes and autocommit; does not provide its own ACCDB encryption engine. Those options are not claims of universal encrypted-file support. |
| [Microsoft: DAO OpenDatabase](https://learn.microsoft.com/en-us/office/client-developer/access/desktop-database-reference/dbengine-opendatabase-method-dao) | Documents shared/exclusive choice, explicit ReadOnly and connection/password information. |
| [Microsoft: Agile encryption descriptor](https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-offcrypto/87020a34-e73f-4139-99bc-bbdf6cf6fa55) | Defines 4.4 Agile metadata and cipher/hash/key-bit descriptor fields. Used to interpret terminology, not as a complete ACCDB storage-layout specification. |
| [Microsoft: Encryption (Access Driver)](https://learn.microsoft.com/en-us/sql/odbc/microsoft/encryption-access-driver?view=sql-server-ver17) | Describes legacy Jet 4.x; it is not an authoritative compatibility matrix for modern Agile-encrypted ACCDB. |
| [Microsoft: IDispatch Invoke](https://learn.microsoft.com/en-us/windows/win32/api/oaidl/nf-oaidl-idispatch-invoke) and [VARIANT layout](https://learn.microsoft.com/en-us/windows/win32/api/oaidl/ns-oaidl-variant) | Native Automation call/argument structure references for the investigation-only Python ctypes harness. |

These are primary Microsoft/maintainer sources, read on 25 November 2026.
No installation, forced side-by-side Office setup or Trust Center change was made.

## 3. Controlled test specification (before execution)

Pass condition: connect read-only, execute only SELECT COUNT(*) on 01Client (MIS)
or Essential (LMIS control), return an integer and close; verify unchanged hashes.
No writes, schema changes, trust-center changes, Office reinstall or service action.
Use one private MIS/LMIS pair, the existing code credential (verified separately
by the old parser), and keep owner-entered/native observations distinct.

| ID | Method / variable | Required result / evidence |
| --- | --- | --- |
| I-01 | Inspect header metadata and input hashes | Record actual cipher/provider metadata, not a guessed Access version |
| P-01 | Python pyodbc baseline | Read count on MIS and LMIS; retain SQLSTATE and sanitized diagnostic classification |
| P-02 | Python pyodbc ANSI | Same, changing only Unicode/ANSI connect mode |
| P-03 | Python pyodbc read-only placement | Distinguish connection-string ReadOnly from preconnect SQL_ATTR_ACCESS_MODE; files remain OS read-only |
| P-04 | Python pyodbc Admin/ANSI SQL and transaction settings | Record exact tested settings; do not infer other driver versions |
| P-05 | Python direct COM ADO → ACE OLE DB 12.0/16.0 | Use documented database-password property and read-only connection; no Node/PowerShell data-reader adapter |
| P-06 | Python direct COM DAO DBEngine.120 | Shared read-only OpenDatabase and snapshot count; no Access UI automation/macros |
| C-01 | Wrong password negative control | Reject deliberately wrong credential; never treat this as a password search |
| H-01 | Hash comparison after every case | Exact protected bytes unchanged, including failed attempts |

Each test runs in a separate Python process with a timeout. COM testing uses
only Windows Automation interfaces from Python ctypes (investigation harness,
not production code); missing/blocked providers are reported as such. A wrapper
or provider-initialization failure is not an encrypted-file compatibility failure.
No test result is extrapolated to a clean PC or a Windows service account.

### Actual controlled results

25 case executions: 11 connection cases on LMIS, the same 11 on MIS, and three
wrong-password controls on MIS. All 25 before/after hash comparisons matched.
All cases used separate Python processes with pooling disabled and a 20-second
parent timeout. ODBC login timeout was 5 seconds. Files stayed OS read-only.

| Case | Difference from baseline | LMIS control | Encrypted MIS |
| --- | --- | --- | --- |
| P-01 | pyodbc baseline as above; pooling=False, timeout=5 | Pass: 12 rows | Failed at connect; password-rejection/registry diagnostics |
| P-02 | ansi=True only | Pass: 12 | Failed at connect |
| P-03a | readonly=False preconnect; READONLY=TRUE string and protected-file attribute retained | Pass: 12 | Failed at connect |
| P-03b | Omit READONLY string; readonly=True preconnect retained | Pass: 12 | Failed at connect |
| P-04a | Add UID=Admin | Pass: 12 | Failed at connect |
| P-04b | Add ExtendedAnsiSQL=1 | Pass: 12 | Failed at connect |
| P-04c | autocommit=True only | Pass: 12 | Failed at connect |
| P-04d | Supply password through pyodbc keyword instead of literal PWD segment | Pass: 12 | Failed at connect |
| P-05a | Python ctypes → ADO → Microsoft.ACE.OLEDB.12.0, Mode=1/read | Pass: 12 | **Pass: 950 rows** |
| P-05b | Python ctypes → ADO → Microsoft.ACE.OLEDB.16.0, Mode=1/read | Pass: 12 | **Pass: 950 rows** |
| P-06 | Python ctypes → DAO.DBEngine.120; shared read-only database, snapshot count | Pass: 12 | **Pass: 950 rows** |

All positive-read cases ran SELECT COUNT(*) only, then closed their objects.
950 is the 01Client table row count, not the filtered Prevention Reach KPI (885).

The ADO settings used were:

```text
ADODB.Connection.Mode = 1 (adModeRead)
ADODB.Connection.ConnectionTimeout = 5
Provider=Microsoft.ACE.OLEDB.<12.0 or 16.0>;
Data Source="<absolute protected-copy path>";
Jet OLEDB:Database Password="<redacted>";
```

The DAO call used was:

```text
DAO.DBEngine.120.OpenDatabase(path, False, True, ";PWD=<redacted>")
OpenRecordset("SELECT COUNT(*) FROM [01Client]", 4 /* snapshot */)
```

Wrong-password controls: all three methods refused the deliberately wrong
credential. ADO failed at Open with HRESULT 0x80040e21 (general error; not labelled
as a password-specific diagnostic). DAO returned 0x800a0bd7 with password rejection.
ODBC also rejected it, but that adds little diagnostic value because ODBC rejected
the working credential too. No password guessing/search was performed.

### Harness validation and limits

Initial COM harness attempts encountered a Python-wrapper OverflowError before
a provider connection completed. The BSTR allocation wrapper incorrectly used
OleDLL, which assumes HRESULT returns. It was corrected to WinDLL with explicit
native signatures. The final results above are from the corrected harness; LMIS
passed ADO/DAO as a control before MIS was tested. Preliminary harness failures
are not recorded as evidence against encrypted ACCDB support.

Successful tests ran entirely through Python standard-library ctypes and installed
Microsoft components. No Node reader, PowerShell data-reading bridge, external
Python COM package, Access UI/macros or source-file conversion was used in them.
The separate header-identification tool uses the existing Node parser for metadata
only; it is not the successful Python connection method.

The tests demonstrate successful read-only opening/authentication and table counts
on this computer. They do not establish full-field/date/type conversion, complete
table parity, concurrency, clean offline installation or Windows-service support.
The ODBC failure's root cause remains unproven. No new driver was installed and
no registry was changed by the investigation.

### Reproducibility and evidence

- Run `.\.venv\Scripts\python.exe tools\run-access-investigation.py` from LAN2.
- Exact per-case results/settings/hashes: ACCESS_CONTROLLED_TEST_RESULTS.json.
- Python COM harness: tools/access-com-investigation.py (investigation only).
- Header metadata: ACCESS_ENCRYPTION_METADATA.json; environment: ACCESS_DRIVER_ENVIRONMENT.json.
- The existing application credential is read in memory from the read-only
  reference; the user's transient console-entered credential was not saved/reused.
  Successful native opens and rejected wrong-password controls validate the
  credential used in this controlled matrix. No credential is written to JSON.

**Step 3 result:** Python ADO/OLE DB and Python DAO count reads succeeded on the
unchanged encrypted file; the tested Python ODBC variants did not.
**Step 4 remains deferred.** No architecture/adapter adoption decision or application
change follows automatically from this report.
