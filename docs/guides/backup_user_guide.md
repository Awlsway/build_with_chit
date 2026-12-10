# Backup System User Guide

**Version:** 1.0  
**Last Updated:** 10 December 2026  
**For:** Dashboard administrators and power users

---

## Overview

The LAN Dashboard backup system provides automated and manual backup capabilities to protect your clinical and logistics data. This guide covers basic backup operations for dashboard administrators.

**Key Features:**
- Secure password-protected backups
- Automatic daily backups at 17:00
- Manual backup on demand
- Backup status monitoring
- Automatic retention management (14 daily + 8 weekly + 6 monthly)

---

## Getting Started

### Prerequisites

- Dashboard administrator account
- Access to the Backups dialog in the dashboard
- Recommended: Backup password stored securely offline

### First-Time Setup

1. **Log in as administrator**
   - Open your browser
   - Navigate to the dashboard (https://localhost:8443)
   - Log in with administrator credentials

2. **Navigate to Backups dialog**
   - Click the "Backups" tab or menu item
   - You'll see the backup configuration screen

3. **Set up backup password**
   - Click "Setup Password" button
   - Enter a strong password (minimum 12 characters)
   - **Important:** Write down this password and store it securely offline
   - This password is required to restore backups
   - Click "Save"

4. **Verify setup**
   - Status should show "Password Configured: Yes"
   - Next scheduled backup time should be displayed
   - Configuration is complete!

---

## Daily Operations

### Monitoring Backup Status

The Backups dialog displays current backup status:

- **Last Backup:** Date, time, and status of most recent backup
- **Next Scheduled:** When the next automatic backup will run
- **Status:** Currently running, completed, or error
- **History:** List of recent backups with dates and sizes

### Triggering Manual Backup

To create a backup immediately (outside scheduled time):

1. Navigate to Backups dialog
2. Click "Backup Now" button
3. Confirm the action
4. Monitor progress bar
5. Wait for "Completed Successfully" message

**When to use manual backup:**
- Before major data changes
- Before system updates
- Before restore operations (create safety backup)
- When testing backup system

### Understanding Backup Progress

During backup creation, you'll see:

1. **Capturing data** - System is reading databases and files
2. **Encrypting** - Data is being encrypted with your password
3. **Verifying** - System confirms backup integrity
4. **Complete** - Backup saved and cataloged

**Note:** Dashboard may be read-only during capture phase (1-2 minutes for typical dataset).

---

## Backup Schedule

### Automatic Daily Backups

- **Time:** 17:00 (5:00 PM) local time every day
- **Duration:** Typically 2-5 minutes for 500 MB dataset
- **Impact:** System remains accessible (read-only during brief capture)

### Modifying Schedule

Schedule configuration requires administrator access:

1. Navigate to Backups dialog
2. Click "Configure Schedule"
3. Set desired backup time
4. Click "Save Changes"

**Recommended:** Keep daily backups at 17:00 (after business hours, before evening reports).

---

## Backup Retention

The system automatically manages backup retention:

- **14 Daily:** Most recent 14 days (every day)
- **8 Weekly:** Last 8 weeks beyond 14 days (one per week)
- **6 Monthly:** Last 6 months beyond 8 weeks (one per month)

**Example:** After 90 days, you'll have ~28 backups total (14 + 8 + 6).

Old backups are automatically deleted to save disk space. You cannot prevent automatic deletion unless you manually protect specific backups.

### Protecting Important Backups

To prevent a backup from being deleted:

1. Navigate to Backups dialog
2. Find the backup in history list
3. Right-click and select "Protect from Deletion"
4. Backup will be kept indefinitely

**Use cases:**
- Pre-migration backups
- Known-good baseline backups
- Compliance snapshots

---

## Troubleshooting

### Backup Failed

**Possible causes:**
- Insufficient disk space
- Password not configured
- System under heavy load
- Database lock conflict

**Solutions:**
1. Check disk space (need ~2x dataset size free)
2. Verify password configured
3. Retry backup during quiet period
4. See Troubleshooting Guide for details

### Cannot Trigger Manual Backup

**Possible causes:**
- Backup already running
- Scheduled backup in progress
- Password not configured
- Not logged in as administrator

**Solutions:**
1. Wait for current backup to complete
2. Refresh Backups dialog to see current status
3. Verify administrator role

### Next Scheduled Backup Not Shown

**Possible causes:**
- Schedule not configured
- Service not running
- Recent configuration change

**Solutions:**
1. Verify backup schedule configured
2. Contact system administrator
3. Check Windows service status

---

## Best Practices

### Password Management

✅ **DO:**
- Use a strong, unique password (at least 12 characters)
- Store password in secure password manager
- Keep offline copy of password in safe location
- Share recovery password with trusted backup administrator
- Document password location in operational procedures

❌ **DON'T:**
- Use dashboard login password as backup password
- Store password in browser or sticky notes
- Share password via email or chat
- Forget to document password location

### Backup Verification

Regularly verify backups are working:

1. Check Backups dialog weekly
2. Verify scheduled backups completing successfully
3. Note any consecutive failures
4. Test restore procedure quarterly (coordinate with administrator)

### Storage Management

- Monitor backup storage location disk space
- Expect ~500 MB per backup for typical dataset
- Keep at least 20 GB free for backup operations
- Contact administrator if disk space low

---

## Related Documentation

- **Administrator Guide:** Restore procedures, rollback, disaster recovery
- **Operator Guide:** Off-computer backup copies, recovery password custody
- **Troubleshooting Guide:** Detailed error messages and solutions

---

## Support

For backup issues or questions:

1. Check this user guide
2. Review Troubleshooting Guide
3. Contact system administrator
4. Escalate to technical support if needed

**Remember:** The backup password is critical for disaster recovery. Store it securely and ensure multiple trusted administrators know its location.
