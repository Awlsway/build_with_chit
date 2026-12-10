# LAN Dashboard Backup System User Guide

**Version:** 1.0  
**Last Updated:** [Date]  
**Applies To:** Phase 9 and later

---

## Overview

The LAN Dashboard includes an automated backup system that protects your application data. Backups are encrypted and stored securely on the local server.

### What Gets Backed Up

The backup system protects these application stores:

- **Identity Store** - User accounts, roles, and permissions
- **Audit Store** - Security audit logs and access records
- **Configuration Store** - Application settings and preferences
- Additional stores as configured

### Backup Features

- **Encrypted Archives** - All backups are encrypted with password protection
- **Automatic Scheduling** - Backups run automatically on schedule (once configured)
- **Retention Policy** - Older backups are automatically cleaned up
- **Quick Recovery** - Restore data from any backup point

---

## Getting Started

### First-Time Setup: Configure Backup Password

Before you can create backups, you must configure an encryption password.

**Steps:**

1. **Log in** to the LAN Dashboard with an administrator account

2. **Navigate** to the Backups section:
   - Click the main menu
   - Select "System" or "Administration"
   - Click "Backups"

3. **Set up password**:
   - Click "Configure Backup Password" or "Setup Password"
   - Enter a strong password (minimum 12 characters)
   - Re-enter password to confirm
   - Click "Save"

4. **Record password safely**:
   - **Important:** Store this password in a secure location
   - Without this password, you **cannot restore backups**
   - There is no password recovery mechanism

**Password Requirements:**
- Minimum 12 characters
- Recommended: Mix of uppercase, lowercase, numbers, and symbols
- Example strong password: `BackupLAN2024!@#$`

**⚠️ Warning:** If you lose the backup password, encrypted backups cannot be restored. Keep it secure but accessible.

---

## Creating Backups

### Manual Backup

You can create a backup at any time:

1. Navigate to **Backups** section
2. Click **"Create Backup Now"** or **"Backup"** button
3. Wait for completion (typically 5-10 seconds)
4. Verify backup appears in the backup list

**When to create manual backups:**
- Before major configuration changes
- Before software updates
- Before bulk data operations
- As needed for extra protection

### Automatic Backups

Once configured, backups run automatically:

**Default Schedule:**
- Daily at 2:00 AM local time
- Runs while dashboard service is running

**Customizing Schedule:**
1. Navigate to **Backup Settings**
2. Configure backup schedule
3. Options: Daily, Weekly, Custom times
4. Save settings

---

## Viewing Backup History

The Backup section shows all available backups:

**Backup List Displays:**
- **Backup ID** - Unique identifier
- **Date/Time** - When backup was created
- **Size** - Backup file size
- **Status** - Success or Failed
- **Actions** - Restore, Delete, Download

**Sorting and Filtering:**
- Click column headers to sort
- Use date filter to find specific backups
- Search by backup ID

---

## Restoring from Backup

### When to Restore

Restore from backup when:
- Data corruption occurs
- Accidental deletion of important data
- Recovery from system failure
- Rolling back unwanted changes

### Restore Process

**⚠️ Important:** Restoring overwrites current data. Ensure this is what you want.

**Steps:**

1. **Navigate** to Backups section

2. **Select backup** to restore:
   - Review backup date and size
   - Ensure it's the correct restore point

3. **Click "Restore"** button for that backup

4. **Enter password**:
   - Enter the backup encryption password
   - Click "Confirm"

5. **Wait for completion**:
   - Restore typically takes 10-30 seconds
   - Do not interrupt the process
   - Service may restart automatically

6. **Verify data**:
   - Log back in if needed
   - Check that data is restored correctly

### Restore Safety

- **Staged Restore:** System restores to temporary location first
- **Rollback:** If restore fails, original data is preserved
- **Validation:** System validates backup integrity before restoring

---

## Managing Backups

### Deleting Old Backups

Backups are automatically cleaned per retention policy, but you can manually delete:

1. Navigate to Backups section
2. Find backup to delete
3. Click **"Delete"** or trash icon
4. Confirm deletion

**Note:** Deleted backups cannot be recovered.

### Retention Policy

The system automatically manages backup storage:

**Default Retention:**
- **14 daily backups** - Last 2 weeks
- **8 weekly backups** - Last 2 months (Sundays)
- **6 monthly backups** - Last 6 months (First Sunday)

This provides coverage while managing disk space.

### Backup Storage Location

Backups are stored on the server at:
```
D:\LAN2\.private\backups\
```

**Note:** This directory is protected and only accessible to administrators and the service account.

---

## Changing Backup Password

You can change the backup password:

**Steps:**

1. Navigate to **Backup Settings**
2. Click **"Change Password"**
3. Enter **current password**
4. Enter **new password** (min 12 characters)
5. Confirm new password
6. Click **"Save"**

**Important:**
- Existing backups remain encrypted with OLD password
- New backups will use NEW password
- Keep track of which password protects which backups
- Consider creating a new backup immediately after changing password

---

## Monitoring Backup Status

### Backup Status Indicators

**Dashboard Overview:**
- **Last Backup:** Shows date/time of most recent backup
- **Next Scheduled:** Shows when next automatic backup runs
- **Backup Health:** Overall status indicator

**Status Values:**
- **✅ Healthy** - Recent backup successful, no issues
- **⚠️ Warning** - Backup older than expected
- **❌ Failed** - Last backup attempt failed

### Backup Notifications

You may receive notifications for:
- Backup completion (success or failure)
- Missed scheduled backups
- Storage space warnings
- Backup system errors

---

## Troubleshooting

### "Cannot Create Backup"

**Possible Causes:**
- Insufficient disk space
- Database files locked
- Service permission issues

**Solutions:**
1. Check available disk space (need at least 100MB free)
2. Ensure no other processes accessing databases
3. Check service is running with correct account
4. Review error logs for details

### "Wrong Password" During Restore

**Cause:** Incorrect backup password entered

**Solutions:**
1. Verify password (check for typos)
2. Check if password was changed
3. Try password from password manager or secure notes
4. If password lost, backup cannot be restored

### "Backup Failed"

**Check:**
1. Service logs for error details
2. Available disk space
3. File permissions on `.private/backups/` directory

**Contact Administrator** if problem persists.

### Backups Very Large

**Causes:**
- Large audit logs
- Many configuration changes
- Database growth

**Solutions:**
- Review retention policy (may clean up old backups)
- Consider archiving old audit logs
- Monitor backup sizes over time

---

## Best Practices

### Backup Strategy

1. **Rely on automatic backups** - Ensure they're running
2. **Manual backups before changes** - Create backup before major updates
3. **Test restores periodically** - Verify backups are restorable
4. **Monitor backup health** - Check dashboard status regularly

### Password Management

1. **Strong password** - Use 16+ characters with mixed types
2. **Secure storage** - Use password manager or secure vault
3. **Document password location** - Ensure others can find it in emergency
4. **Change periodically** - Consider changing annually

### Storage Management

1. **Monitor disk space** - Ensure adequate space for backups
2. **Review retention policy** - Adjust if needed for your requirements
3. **Archive important backups** - Copy critical backups to separate storage

### Recovery Planning

1. **Know how to restore** - Review restore procedure
2. **Document password location** - Ensure team knows where it is
3. **Test recovery process** - Practice restore in test environment
4. **Plan for downtime** - Restore requires brief service interruption

---

## Technical Details

### Encryption

- **Algorithm:** ChaCha20-Poly1305 (authenticated encryption)
- **Key Derivation:** scrypt with high work factor
- **Archive Format:** Custom format with tamper detection

### Backup Contents

Each backup contains:
- Complete SQLite database files
- Application configuration
- Backup metadata (timestamp, version)

### Security

- **Password Protection:** DPAPI (Windows Data Protection API)
- **User-Scoped:** Only service account can decrypt password
- **Tamper Detection:** Backups detect unauthorized modifications

---

## FAQ

### How long does backup take?

Typical backup: **5-10 seconds** for normal data volumes (< 10MB)

### How much disk space do backups use?

- Each backup: **Similar to original database size**
- With retention policy: Approximately **20-30 backups stored**
- Estimate: **100MB - 500MB** total for typical usage

### Can I backup to network location?

Not currently supported. Backups are stored locally on server.

### What happens if backup runs during active use?

Backup system is designed to safely backup while system is in use. Users may continue working.

### Can I schedule backups at different times?

Yes, via Backup Settings you can customize schedule.

### How do I know backups are working?

Check the Dashboard for:
- Last successful backup timestamp
- Backup health status indicator
- Recent backups in backup list

### What if I forget backup password?

**Backups cannot be restored** without password. There is no recovery mechanism. This ensures your data remains secure.

### Can I copy backups to external storage?

Yes, backup files can be copied from:
```
D:\LAN2\.private\backups\
```

However, they remain encrypted and require the password to restore.

---

## Getting Help

### Support Resources

- **Technical Documentation:** See `docs/` directory
- **System Logs:** `D:\LAN2\backend\logs\`
- **Administrator Contact:** [Your organization's IT contact]

### Reporting Issues

When reporting backup issues, provide:
1. Error message (if any)
2. Backup ID or timestamp
3. What you were trying to do
4. Screenshots if relevant

---

## Appendix: Command-Line Tools

### Advanced Users: CLI Tools

**List backups:**
```powershell
python backend/scripts/lan-backup.py list
```

**Create backup:**
```powershell
python backend/scripts/lan-backup.py create
```

**Restore backup:**
```powershell
python backend/scripts/lan-backup.py restore --backup-id <id>
```

**Note:** CLI tools require appropriate permissions and may prompt for password.

---

**Document Version:** 1.0  
**Last Updated:** [Date]  
**For assistance, contact your system administrator.**
