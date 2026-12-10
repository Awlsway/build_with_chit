# Outreach Data Backup and Restore Runbook

Reference updated: 2026-10-28. This guide owns its specific procedure.
[Current state](LAN_CURRENT_STATE.md) and [release status](LAN_VERIFICATION_AND_RELEASE_STATUS.md)
own implementation and acceptance; historical source-only progress is archived.

## 1. Storage Locations

Live database:

```text
C:\ProgramData\KSC_Dashboard\outreach\outreach.db
```

Local verified backups:

The fresh installer now asks for an empty dedicated local folder and saves it as
`OUTREACH_BACKUP_DIR` in the protected backend `.env`. This replaces the fixed
`C:\ProgramData\KSC_Dashboard\outreach-backups` installation default.
See [Installation Folder Selection](Installation_Folder_Selection.md).

The latest owner decision is weekly manual Google Drive copies by the data
assistant. The encrypted-USB steps below describe the earlier procedure; the
Google Drive protection/access procedure still needs completion before real-data
activation. No automatic cloud upload is implemented.

Current off-computer backup choice: the data assistant makes weekly encrypted,
verified copies to restricted Google Drive. Exact encryption, sharing and
separate recovery-secret custody must be agreed and tested before real-data use;
the application does not encrypt or upload these copies automatically.

Historical encrypted-USB alternative (retained, not the chosen weekly workflow):

- organization-approved encrypted USB drive;
- stored in a locked location controlled by the office administrator;
- never use the ordinary dashboard installation USB for real-data backups;
- never copy Outreach data to an unencrypted USB drive.

## 2. Responsibilities

The assigned office administrator/deployment lead is responsible for:

- checking daily local-backup status;
- overseeing the data assistant's approved encrypted weekly Google Drive copy;
- controlling destination access and separate password/key custody;
- performing and documenting restore drills;
- responding to low-storage, integrity, or backup failures;
- preventing installation/update packages from containing live data or backups.
- starting certificate replacement at least 30 days before annual expiry and responding to the 60-, 30-, 14-, and 7-day warnings.

Training an authorized backup person is recommended when one is available; the
current owner has not appointed one. Do not invent an approved second person.

The data assistant checks routine backup status and performs the agreed weekly
copy after its protection/verification procedure is completed. The historical
administrator-run encrypted-USB alternative is retained in section 6; it is not
an additional required weekly copy.

The application is responsible for:

- creating transactionally consistent local backups;
- verifying each backup before marking it successful;
- displaying the latest successful backup time and failures to authorized staff;
- refusing destructive maintenance when the required pre-action backup fails;
- never logging client/service payloads in backup logs.

The P1.7 browser API exposes backup status to `admin`, `officer`, and `assistant` roles. Manual backup creation is restricted to `admin` and `officer`. The API returns a backup identifier, filename, time, size, checksum, and status; it does not return record payloads or the server filesystem path. A full backup reporting screen is not part of P1.7.

## 3. Backup Schedule

| Trigger | Required action |
| --- | --- |
| First successful sync of each local calendar day | Create one automatic verified local backup. |
| Weekly | Data assistant makes the approved encrypted, verified manual copy to restricted Google Drive; exact protection/recovery procedure remains a release gate. |
| Before application/database migration | Create and verify a local backup before changing the schema. |
| Before manual server-data deletion | Create and verify a local backup; stop if it fails. |
| Before restore | Preserve the current database as a dated incident copy. |
| Before controlled real-data UAT | Create a verified baseline backup. |

Repeated syncs on the same day do not create unnecessary daily backups. An authorized administrator may create an additional verified backup at any time.

## 4. Backup Naming

Use UTC timestamps and never include worker, client, hotspot, or office-sensitive names:

```text
outreach-YYYYMMDDTHHMMSSZ.sqlite
outreach-YYYYMMDDTHHMMSSZ.sqlite.sha256
outreach-YYYYMMDDTHHMMSSZ.json
```

The JSON manifest contains only:

- backup format version;
- source database schema version;
- UTC creation time;
- application version;
- file size;
- SHA-256 checksum;
- integrity-check result;
- counts of workers, devices, operations, hotspots, and encounters;
- backup reason and success/failure status.

It must not contain record payloads, client codes, remarks, test results, quantities, or coordinates.

## 5. Verification Requirements

A backup is marked successful only when all checks pass:

1. SQLite backup operation completes without error.
2. Backup opens read-only as a SQLite database.
3. `PRAGMA integrity_check` returns `ok`.
4. Expected schema version is present.
5. Required tables exist.
6. Entity and operation counts match the source snapshot.
7. SHA-256 checksum and manifest are written.

A copied USB backup is verified again from the USB. A file-copy success message alone is not sufficient.

## 6. Encrypted Off-Computer Copy Procedure

Historical alternative procedure, not the current chosen weekly destination.
Do not treat these steps as the unfinished Google Drive protection procedure.

1. Office administrator signs in and checks that the latest local backup is verified.
2. Connect the approved encrypted USB and unlock it.
3. Copy the backup, checksum, and manifest into a dated Outreach backup folder.
4. Verify the copied file checksum from the USB.
5. Record the copy time, result, and administrator identity in the protected audit log.
6. Safely eject the USB.
7. Return it to its locked storage location.

If encryption is unavailable or the USB is not the approved device, do not copy the data. Record a backup warning and escalate to the office administrator.

## 7. Restore Procedure

Restore is an administrator-only maintenance action. The numbered steps below
are the retained operational procedure, not an implemented one-command production
restore or evidence of a completed office drill. The existing
`OutreachBackupService.restoreDrill` verifies/copies a database into a separate
test directory; it does not replace the live installation or restore keys.
Do not execute live-path replacement without a separately reviewed procedure
and owner authorization.

1. Stop the LAN Dashboard and Outreach HTTPS API.
2. Do not overwrite or delete the current database.
3. Preserve it as a dated incident copy.
4. Verify the selected backup against its SHA-256 checksum and manifest.
5. Restore the backup into a temporary directory.
6. Open it read-only and run the integrity and schema checks.
7. Compare required table and entity counts with the manifest.
8. Move the verified database into the live path.
9. Apply restrictive Windows permissions.
10. Start the services and check browser health and device API health.
11. Verify device states, latest synchronization times, and read-only Outreach reports.
12. Run synthetic status and duplicate-retry tests before allowing real synchronization.
13. Record the administrator, backup identifier, reason, time, and result.

If any verification fails, stop. Keep the current database and failed restore copy unchanged for investigation; do not create a blank replacement database.

## 8. Restore Drill

Before real-data use and after major storage changes:

- restore the latest verified backup into a separate test directory;
- do not overwrite the live database;
- confirm integrity, schema, entity counts, device states, and report queries;
- document elapsed time and any manual steps;
- mark the release gate failed until the drill succeeds.

Repeat the drill at an interval set by the future organizational data policy. During the pilot, perform it before controlled real-data UAT and after any backup/restore implementation change.

### Three Different Recovery Checks

- Database restore drill: verify an Outreach backup in an isolated directory,
  without replacing the live database. Native office evidence remains pending.
- Encrypted key-copy Create/Verify: separately protect and verify the CA and
  phone-renewal key copies using [Office Key Recovery Set](Office_Key_Recovery_Set.md).
  It does not restore those keys into an active installation.
- Whole-computer recovery: reconcile users, configuration, database/device state,
  certificates, keys and service permissions on a replacement computer. This
  controlled procedure and production renewal-key adoption are not complete.

Passing any one of these does not establish the other two. The installation USB
must not contain live backups, private keys or key-recovery outputs.

## 9. Retention and Capacity

The organization has not yet approved a data-retention period. During the pilot:

- do not automatically delete live Outreach records;
- do not automatically delete verified backups;
- monitor free disk space and warn authorized staff before capacity becomes critical;
- do not solve low storage by silently deleting backups;
- escalate storage decisions to the PM and office administrator.

## 10. Installation and Upgrade Protection

- The installer creates the live and backup directories as Administrator.
- It grants backup access only to the dedicated `NT SERVICE\KscDashboard` runtime
  identity, Windows Administrators and SYSTEM. The underlying logon account is
  LocalService; permissions are not granted to every LocalService process.
- It performs a write/read permission check.
- It never packages the live database, backups, TLS private key, or pairing pepper onto the installation USB.
- Application replacement under `C:\KSC_Dashboard` never deletes the ProgramData directories.
- Upgrade stops if the required pre-migration backup or integrity check fails.

The application has pre-migration backup/integrity guards, but no data-preserving
application updater is delivered. The replacement/upgrade statements above are
requirements for authorized maintenance, not permission to rerun the fresh
installer over existing data. A future updater remains separate development.
