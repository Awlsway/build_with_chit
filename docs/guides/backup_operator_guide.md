# Backup System Operator Guide

**Version:** 1.0  
**Last Updated:** 10 December 2026  
**For:** Backup operators responsible for off-computer copies and recovery password custody

---

## Overview

The backup operator role is critical for disaster recovery. This guide covers procedures for maintaining off-computer backup copies, secure storage, recovery password custody, and emergency access.

**Key Responsibilities:**
- Maintain current off-computer backup copies
- Secure custody of recovery password
- Verify backup archive integrity
- Provide backups for disaster recovery
- Document backup locations and passwords
- Train backup operators

**Security Level:** HIGH - Recovery password allows complete data restoration

---

## Recovery Password Custody

### What is the Recovery Password?

The recovery password allows backup restoration on any machine, independent of the original server. It is **the only way** to restore backups after hardware failure.

**Critical facts:**
- Required for disaster recovery
- Not stored on server (by design)
- Cannot be recovered if lost
- Must be known by trusted operators
- Different from dashboard login passwords
- Different from DPAPI-protected passwords

### Password Documentation

**Required documentation:**

1. **Password itself** (write exactly as configured)
2. **Date configured:** [YYYY-MM-DD]
3. **Configured by:** [Administrator name]
4. **Witnesses:** [Names of people present]
5. **Storage location:** [Where password is kept]
6. **Backup storage location:** [Secondary location]

**Documentation template:**

```
LAN DASHBOARD BACKUP RECOVERY PASSWORD
========================================
Date Configured: 2026-12-10
Configured By: John Administrator
Witnesses: Jane Backup-Operator, Bob IT-Manager

Password: [WRITE PASSWORD HERE]

Primary Storage: Safe #1, Health Office, Building A
Backup Storage: Bank Safety Deposit Box #4523

This password allows complete restoration of all LAN Dashboard data.
Protect this document as highly sensitive.

Last Verified: 2026-12-10
Verified By: Jane Backup-Operator
Next Verification Due: 2027-03-10 (quarterly)
```

### Secure Storage Locations

**Primary storage requirements:**
- Physical security (locked safe, cabinet, or room)
- Access limited to authorized operators
- Fire-resistant storage
- Climate-controlled if possible
- Access log maintained

**Backup storage requirements:**
- Geographically separate from primary
- Bank safety deposit box recommended
- Off-site secure facility
- Different access control from primary

**Example storage strategy:**

| Location | Type | Access |
|----------|------|--------|
| Health Office Safe #1 | Primary | Backup Operator + IT Manager |
| Bank Box #4523 | Backup | Backup Operator + Director |
| Personal Safe (Backup Operator Home) | Emergency | Backup Operator only |

### Access Control

**Who should have access:**
- Designated backup operator (primary)
- IT Manager (secondary)
- Health Director (oversight)
- Emergency deputy operator (documented)

**Who should NOT have access:**
- General IT staff
- Dashboard users
- Temporary staff
- External contractors (unless specifically authorized)

**Access logging:**

Maintain access log:
```
Date: 2026-12-10 09:30
Person: Jane Backup-Operator
Purpose: Quarterly verification
Result: Password verified working
Returned: Yes
```

### Password Verification

**Quarterly verification procedure:**

1. Retrieve password document from storage
2. Use password to validate a recent backup:
   ```cmd
   backup-restore-check.exe latest-backup.lanbackup
   # Enter password when prompted
   ```
3. Verify validation succeeds
4. Document verification in log
5. Return password to storage
6. Update "Last Verified" date on documentation

**If verification fails:**
- Contact system administrator immediately
- Do NOT discard password document
- Investigate whether password was changed
- Update documentation once resolved

### Password Change Procedure

When recovery password is changed:

1. Administrator notifies backup operator
2. Operator retrieves old documentation
3. Operator witnesses password configuration
4. Operator creates new documentation:
   - New password
   - New date
   - Cross-reference to old password (for old backups)
5. Operator updates all storage locations
6. Operator maintains old password for 6 months (for old backups)
7. Operator documents change in custody log

**Important:** Old backups remain encrypted with old password. Keep old password documented until those backups expire from retention.

---

## Off-Computer Backup Copies

### Purpose

Off-computer copies protect against:
- Server hardware failure
- Building fire/flood/disaster
- Ransomware/malware
- Theft or vandalism
- Accidental deletion

**Requirement:** At least one recent backup copy stored off-computer at all times.

### Copy Schedule

**Recommended schedule:**

| Frequency | Type | Retention |
|-----------|------|-----------|
| Daily | Latest backup | 7 days |
| Weekly | Sunday backup | 4 weeks |
| Monthly | Month-end backup | 12 months |
| Annual | Year-end backup | 7 years (compliance) |

### Copy Procedure

#### Daily/Weekly Copy

1. **Identify source archive:**
   - Connect to dashboard server
   - Navigate to `.private\backups\`
   - Identify latest backup: `backup-YYYY-MM-DD.lanbackup`
   - Note file size and date

2. **Copy to external media:**
   ```cmd
   # From dashboard server
   copy "C:\LAN\Dashboard\.private\backups\backup-2026-12-10.lanbackup" E:\
   ```
   - Use USB external drive (3.0 for speed)
   - Dedicated backup drive recommended
   - Encrypted drive preferred

3. **Verify copy integrity:**
   ```cmd
   fc /b "C:\LAN\Dashboard\.private\backups\backup-2026-12-10.lanbackup" "E:\backup-2026-12-10.lanbackup"
   ```
   Should show: "FC: no differences encountered"

4. **Quick validation:**
   ```cmd
   backup-restore-check.exe E:\backup-2026-12-10.lanbackup
   # Enter recovery password
   # Should show: Validation PASSED
   ```

5. **Label and document:**
   - Label external drive with date
   - Record in backup log
   - Note any issues

#### Monthly/Annual Copy

Same procedure as daily/weekly, but:
- Use permanent media (external HDD)
- Label clearly: "LAN Dashboard Backup - December 2026"
- Store in fireproof/waterproof container
- Document location
- Include recovery password reference in container (sealed envelope)

### Storage Locations

**On-site storage (daily/weekly):**
- Locked cabinet in IT office
- Fireproof safe
- Separate room from server
- Access controlled

**Off-site storage (monthly/annual):**
- Bank safety deposit box
- Off-site facility
- Manager's secure location
- Geographically separate

**Example strategy:**

| Backup Type | Storage Location | Media Type |
|-------------|------------------|------------|
| Daily | IT Office Safe | USB HDD (rotating 7 drives) |
| Weekly | Manager Office Safe | USB HDD (rotating 4 drives) |
| Monthly | Bank Box #4523 | External HDD (1 per month) |
| Annual | Bank Box #4523 | External HDD (permanent) |

### Backup Rotation

**7-day rotation (daily):**
- Day 1 (Mon): Use Drive A
- Day 2 (Tue): Use Drive B
- ...
- Day 7 (Sun): Use Drive G
- Day 8 (Mon): Reuse Drive A (overwrite old backup)

**Benefits:**
- Always have last 7 days available
- Minimal media cost
- Simple to manage

**4-week rotation (weekly):**
- Week 1: Use Drive 1
- Week 2: Use Drive 2
- Week 3: Use Drive 3
- Week 4: Use Drive 4
- Week 5: Reuse Drive 1

### Media Management

**Drive maintenance:**
- Label all drives clearly
- Test drives quarterly
- Replace drives every 2 years
- Keep spares available
- Document drive serial numbers

**Drive testing:**
```cmd
# Test read/write
copy /v backup-test.lanbackup E:\
del E:\backup-test.lanbackup

# Check SMART status (if supported)
wmic diskdrive get status
```

### Backup Log

**Maintain detailed log:**

```
DATE: 2026-12-10 18:00
OPERATOR: Jane Backup-Operator
SOURCE: backup-2026-12-10.lanbackup (487 MB)
DESTINATION: Drive-A (USB HDD SN:WD-12345)
LOCATION: IT Office Safe
VERIFICATION: PASSED
ISSUES: None
NEXT DUE: 2026-12-11 18:00
```

---

## Emergency Procedures

### Disaster Recovery Request

**When administrator requests disaster recovery:**

1. **Verify identity:**
   - In-person verification preferred
   - Phone verification: Use pre-established authentication
   - Emergency contact chain

2. **Retrieve latest backup:**
   - Get most recent off-computer copy
   - Check backup date matches need
   - Verify media readable

3. **Provide recovery password:**
   - Retrieve from secure storage
   - Provide to authorized administrator
   - Document access in log
   - Witness handover if possible

4. **Provide backup archive:**
   - Hand over external drive
   - Or copy to administrator's media
   - Verify copy if time allows

5. **Document emergency access:**
   ```
   EMERGENCY ACCESS LOG
   Date: 2026-12-15 14:30
   Requested by: John Administrator
   Authorized by: Health Director
   Provided: Latest backup (2026-12-14) + Recovery password
   Purpose: Hardware failure - server replacement
   Witness: IT Manager
   ```

6. **Remain available:**
   - Stay contactable during recovery
   - May need to provide older backups
   - May need to verify password

### Lost Recovery Password

**If recovery password is lost:**

1. **Immediate assessment:**
   - Check all documented storage locations
   - Contact all authorized personnel
   - Check backup storage

2. **If password cannot be found:**
   - **ALL EXISTING BACKUPS ARE UNUSABLE**
   - Can only use current live system
   - Must configure new backup password immediately
   - All future backups will use new password
   - Previous backups cannot be restored

3. **Mitigation:**
   - Contact system administrator immediately
   - Set up new backup password
   - Create immediate new backup
   - Document incident
   - Review storage procedures

**Prevention:**
- Always maintain multiple copies of password
- Different secure locations
- Regular verification
- Proper documentation
- Multiple authorized personnel

### Media Failure

**If backup media fails:**

1. **Don't panic:**
   - Try different computer/USB port
   - Check cable connections
   - Try read-only mode

2. **If completely failed:**
   - Use previous day's backup
   - Use on-computer backup (if available)
   - Document media failure

3. **Replace media:**
   - Remove failed drive from rotation
   - Label as "FAILED" with date
   - Add new drive to rotation
   - Update media log

4. **Data recovery attempt:**
   - Only if other copies unavailable
   - Use data recovery service
   - Expensive but may succeed

---

## Operator Handover

### When Backup Operator Changes

**Outgoing operator responsibilities:**

1. **Train new operator:**
   - Review all procedures
   - Show storage locations
   - Demonstrate backup copy process
   - Review security requirements

2. **Transfer custody:**
   - Provide access to storage locations
   - Transfer keys/combinations
   - Update access control lists
   - Document transfer

3. **Handover documentation:**
   ```
   BACKUP OPERATOR HANDOVER
   Date: 2026-12-15
   Outgoing: Jane Backup-Operator
   Incoming: Tom New-Operator
   
   Items transferred:
   - Recovery password custody
   - Storage location access (Safe #1, Bank Box #4523)
   - Backup media set (7 daily + 4 weekly drives)
   - Backup log books
   - Security procedures documentation
   
   Training provided:
   - Daily copy procedure
   - Verification procedure
   - Emergency procedures
   - Recovery password custody
   
   Witnessed by: Health Director
   Effective date: 2027-01-01
   ```

4. **Verification:**
   - New operator performs supervised backup copy
   - New operator retrieves recovery password
   - New operator validates backup with password
   - New operator returns password to storage

5. **Update documentation:**
   - Update contact lists
   - Update access logs
   - Update emergency procedures
   - Notify stakeholders

---

## Compliance and Audit

### Audit Trail

Maintain complete audit trail:

1. **Backup copy log** - Every copy made
2. **Password access log** - Every time password accessed
3. **Verification log** - Quarterly verification results
4. **Media log** - Drive purchases, failures, replacements
5. **Handover log** - Operator changes

### Annual Review

**Conduct annual review of procedures:**

- [ ] Review all documentation for accuracy
- [ ] Verify storage locations still appropriate
- [ ] Test disaster recovery procedure
- [ ] Update contact information
- [ ] Review and update procedures
- [ ] Train backup personnel
- [ ] Replace aging media

### Compliance Requirements

**Data retention (adjust per local regulations):**
- Daily backups: 7 days minimum
- Weekly backups: 1 month minimum
- Monthly backups: 1 year minimum
- Annual backups: 7 years recommended

**Security requirements:**
- Recovery password: Highly sensitive
- Backup archives: Sensitive (encrypted)
- Access logs: Retain for audit (7 years)

---

## Best Practices

### DO:
✅ Maintain multiple password copies in different locations  
✅ Verify backups quarterly  
✅ Label all media clearly  
✅ Document every access  
✅ Store off-site copies  
✅ Test restoration annually  
✅ Keep audit trail  
✅ Update procedures when changed

### DON'T:
❌ Store password on server  
❌ Store password digitally  
❌ Share password via email/chat  
❌ Use same storage location for password and backups  
❌ Skip verification  
❌ Reuse failed media  
❌ Forget to rotate media  
❌ Delay copying backups

---

## Contact Information

**Backup Operator:**  
Name: [Your Name]  
Phone: [Emergency Contact]  
Email: [Email]

**System Administrator:**  
Name: [Admin Name]  
Phone: [Emergency Contact]  
Email: [Email]

**Health Director:**  
Name: [Director Name]  
Phone: [Emergency Contact]  
Email: [Email]

**IT Manager:**  
Name: [Manager Name]  
Phone: [Emergency Contact]  
Email: [Email]

---

## Emergency Contact Card

**Keep this card in wallet:**

```
┌────────────────────────────────────┐
│   LAN DASHBOARD BACKUP OPERATOR    │
│                                     │
│ Recovery Password Location:         │
│ [Primary]: Health Office Safe #1    │
│ [Backup]: Bank Box #4523           │
│                                     │
│ Emergency Contacts:                 │
│ Sys Admin: [Phone]                 │
│ Director: [Phone]                  │
│ IT Mgr: [Phone]                    │
│                                     │
│ Off-Site Backup Location:          │
│ [Location/Address]                 │
│                                     │
│ This role is critical for disaster │
│ recovery. Keep password secure.    │
└────────────────────────────────────┘
```

---

**Remember:** You are the last line of defense against data loss. The recovery password and off-computer backups you maintain are essential for disaster recovery. Take this responsibility seriously and follow procedures exactly.
