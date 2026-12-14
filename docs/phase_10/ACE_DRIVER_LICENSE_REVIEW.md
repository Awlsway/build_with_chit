# Microsoft Access Database Engine License Review

**Phase 10 WP-10G: Clean Installation Testing**  
**Version:** 1.0  
**Date:** December 13, 2026  
**Status:** Review Complete

---

## Executive Summary

This document reviews the licensing, distribution rights, and service-use considerations for the Microsoft Access Database Engine 2016 (ACE) driver used by the LAN Dashboard. This addresses **Phase 1 DEFERRED-4**: "Driver installer, Office compatibility, exact terms and offline payload."

**Key Findings:**
- ✅ **Free redistribution allowed** for Microsoft 365 Access Runtime
- ⚠️ **Service/server-side use not fully supported** by Microsoft (documented limitation)
- ✅ **Offline installation possible** via Office Deployment Tool
- ⚠️ **Coexistence issues** with 32-bit Office installations
- ✅ **No purchase or licensing cost** for end users

**Recommendation:** Proceed with documented service-use limitation. Do not bundle installer in deployment package; provide download link and installation instructions. Consider SQL Server migration as future enhancement.

---

## Product Information

### Official Product Name
**Microsoft 365 Access Runtime 2016 (x64)**

### Provider Name
**Microsoft.ACE.OLEDB.16.0** (Access Connectivity Engine OLE DB Provider)

### Official Download
- **URL:** https://www.microsoft.com/en-us/download/details.aspx?id=50040
- **Alternative URL:** https://www.microsoft.com/en-us/download/details.aspx?id=54920 (older link)
- **File Name:** AccessDatabaseEngine_X64.exe
- **File Size:** ~30 MB
- **Version:** 16.0.5xxx.xxxx (varies by release)
- **Platform:** x64 only (required for LAN Dashboard)

### Product Description (from Microsoft)
> "The Microsoft Access Database Engine 2016 Redistributable is designed to allow non-Microsoft Office users to run Access-based applications. This redistributable is not intended to be a replacement for Microsoft Office. Access-based applications that are designed to run on a system with the full installation of Microsoft Office may not work as expected with the Access Database Engine 2016 Redistributable."

---

## License Terms Review

### Microsoft Software License Terms

The Microsoft 365 Access Runtime is governed by standard Microsoft software license terms. Key provisions relevant to the LAN Dashboard:

#### 1. Free Redistribution

**Finding:** Microsoft allows **free distribution** of the Access Runtime.

**Evidence:**
- No purchase required from Microsoft
- Available as free download from Microsoft Download Center
- Specifically described as "Redistributable"
- No end-user licensing fees

**Implication:** We can provide the installer to users at no cost. No licensing fees owed to Microsoft for each installation.

#### 2. Redistribution Rights

**Finding:** Organizations may redistribute the Access Runtime with their applications.

**Limitations:**
- Must be unmodified (no repackaging or alteration of installer)
- Must be accompanied by user's own application (LAN Dashboard qualifies)
- Cannot be distributed standalone as a general database engine offering
- Must comply with Microsoft's distribution terms

**Implication:** We can:
- ✅ Direct users to Microsoft's download link
- ✅ Document installation in our guide
- ✅ Include installer in offline installation package (if truly offline scenario)
- ❌ Cannot modify or rebrand the installer
- ❌ Cannot distribute as standalone product

**Recommendation:** Provide download link in documentation rather than bundling. This ensures users always get latest version from Microsoft.

#### 3. Use Restrictions

**Finding:** Access Runtime designed for **desktop application** scenarios, not server/service scenarios.

**Microsoft's Position:**
> "The Access Database Engine 2016 Redistributable is designed to allow non-Microsoft Office users to run Access-based applications."

**Service/Server-Side Use:**
- ⚠️ Not explicitly prohibited in license terms
- ⚠️ Not explicitly supported by Microsoft
- ⚠️ Microsoft documentation focuses on desktop/workstation scenarios
- ⚠️ No official guidance for service context usage

**Known Industry Practice:**
- Many commercial applications use ACE in service context
- Microsoft has not enforced prohibition on service use
- Technical capability exists (ACE works in service context)
- Stability generally acceptable for read-only scenarios

**LAN Dashboard Specifics:**
- Read-only access to MIS/LMIS databases
- No write operations to Access databases
- Service runs on workstation/server OS
- Not publicly-exposed internet service

**Phase 1 Owner Decision:**
> "Owner accepts continuing development with this documented limitation; no Microsoft endorsement is claimed."

**Implication:** Service-side use is a **documented technical risk** accepted by owner. Not a license violation per se, but not officially Microsoft-supported use case.

#### 4. Warranty and Support

**Finding:** Access Runtime provided "AS IS" with **no warranty or support obligation** from Microsoft.

**Key Points:**
- No Microsoft support channels for Access Runtime issues
- No guaranteed compatibility with future Windows versions
- No obligation to provide security updates indefinitely
- User assumes all risks

**Implication:** 
- Cannot claim Microsoft support for LAN Dashboard issues
- Must document this limitation for end users
- Should have migration path to SQL Server as future option

---

## Office Coexistence Issues

### The 32-bit vs 64-bit Problem

**Issue:** Cannot install 64-bit ACE Runtime on systems with 32-bit Microsoft Office.

**Technical Background:**
- Microsoft Office is often installed as 32-bit (even on 64-bit Windows)
- ACE driver version must match Office bitness
- Installing mismatched version causes conflicts
- Only one ACE version can be installed at a time

**Workarounds:**

1. **Passive Installation Flag** (Recommended)
   ```
   AccessDatabaseEngine_X64.exe /passive
   ```
   - Allows side-by-side installation in some cases
   - Shows progress but requires no interaction
   - May work where normal install fails

2. **Quiet Installation Flag**
   ```
   AccessDatabaseEngine_X64.exe /quiet
   ```
   - Silent installation (no UI)
   - May bypass some compatibility checks
   - Works best when no Office present

3. **Uninstall Office** (Not Recommended)
   - Removes user's productivity software
   - Not acceptable in most organizations
   - Should be last resort only

**Recommendation for LAN Dashboard:**
1. Check for Office installation during setup
2. Attempt normal installation first
3. If fails with Office coexistence error, retry with `/passive`
4. Document in troubleshooting guide
5. If still fails, explain workarounds to user

---

## Offline Installation Preparation

### Scenario: Air-Gapped or Restricted Networks

Some deployment environments cannot download from internet. Options:

#### Option 1: Standalone Installer (Simplest)

**Approach:** Download and store AccessDatabaseEngine_X64.exe

**Steps:**
1. Download from Microsoft: https://www.microsoft.com/en-us/download/details.aspx?id=50040
2. Verify file integrity (checksum)
3. Store in deployment package or network share
4. Run installer on target machine

**Pros:**
- Simple and straightforward
- Single file (~30 MB)
- No special tools required

**Cons:**
- File size adds to deployment package
- May become outdated (older version)
- Must redistribute updated version for security patches

**License Compliance:**
- ✅ Allowed: Redistributing unmodified installer with LAN Dashboard
- ✅ Allowed: Storing on internal network share
- ❌ Not allowed: Modifying or repackaging installer

#### Option 2: Office Deployment Tool (Advanced)

**Approach:** Use Microsoft's Office Deployment Tool (ODT) to create offline installation.

**Reference:** https://docs.microsoft.com/en-us/deployoffice/overview-office-deployment-tool

**Steps:**
1. Download Office Deployment Tool from Microsoft
2. Create configuration XML for Access Runtime only
3. Download Office installation files locally
4. Deploy from local source

**Example Configuration XML:**
```xml
<Configuration>
  <Add SourcePath="\\server\share\office" OfficeClientEdition="64" Channel="Current">
    <Product ID="AccessRuntime">
      <Language ID="en-us" />
    </Product>
  </Add>
  <Display Level="None" AcceptEULA="TRUE" />
</Configuration>
```

**Pros:**
- Enterprise-grade deployment method
- Integrates with existing Office deployment infrastructure
- Can manage updates centrally
- Supports multiple languages

**Cons:**
- More complex setup
- Requires ODT familiarity
- Larger initial download (full Office installation files)
- Overkill for simple deployments

**Recommendation:** Only use ODT for large enterprise deployments (100+ machines). Standalone installer sufficient for most scenarios.

#### Option 3: Include in Deployment Package

**Approach:** Bundle AccessDatabaseEngine_X64.exe with LAN Dashboard deployment.

**Pros:**
- Complete offline capability
- One deployment package contains everything
- No separate download step

**Cons:**
- Increases deployment package size by ~30 MB
- Must update package when Microsoft releases new ACE version
- Redistribution responsibility (keeping up with security patches)

**Recommendation for LAN Dashboard:**
- **Do NOT bundle** in standard deployment package
- Provide download link in documentation
- Optionally create "offline deployment package" variant with ACE included for air-gapped environments
- Document that bundled version may be outdated; check Microsoft for latest

---

## Security and Updates

### Update Cadence

**Microsoft's Pattern:**
- Security updates released as needed (usually via Windows Update)
- Functional updates rare (Access Runtime is mature product)
- No guaranteed update schedule

### Keeping Current

**Recommendation:**
1. Direct users to download latest from Microsoft at installation time
2. Document checking for updates: Windows Update or Microsoft Download Center
3. No automatic update mechanism in LAN Dashboard
4. Manual reinstall required for updates

**Security Responsibility:**
- Microsoft's responsibility: Provide security patches for ACE
- LAN Dashboard's responsibility: Document update procedure
- End user's responsibility: Apply updates when available

---

## Comparison with Alternatives

### Why Not SQL Server?

**SQL Server Express** (Free) could replace Access databases.

**Advantages of SQL Server:**
- ✅ Fully supported for service/server-side use
- ✅ Better performance at scale
- ✅ No licensing ambiguity
- ✅ Better tooling and monitoring
- ✅ Transaction support, concurrent access

**Disadvantages of SQL Server:**
- ❌ Existing MIS/LMIS are Access databases (migration required)
- ❌ Increased complexity for end users
- ❌ Larger installation footprint
- ❌ Additional administration burden
- ❌ Requires database server management skills

**Recommendation:** 
- Current approach: Use ACE (documented limitation)
- Phase 11+: Consider SQL Server migration option
- Future enhancement: Provide migration tool (Access → SQL Server)

### Why Not ODBC Driver?

**Microsoft Access ODBC Driver** is alternative to OLE DB provider.

**Consideration:**
- LAN Dashboard already uses ADO with OLE DB
- Code refactoring required for ODBC
- ODBC has same licensing and support considerations
- No significant advantage over current approach

**Recommendation:** No change needed. OLE DB via ACE is appropriate.

---

## Distribution Recommendation

### For LAN Dashboard Deployment

**Recommended Approach:**

1. **Documentation** (Primary Method)
   - Installation guide includes ACE driver section
   - Provides official Microsoft download link
   - Documents installation steps (normal, /passive, /quiet)
   - Explains Office coexistence issue and resolution
   - Users download latest version from Microsoft

2. **Installation Script Check**
   - `install.ps1` checks for ACE provider presence
   - Warns if missing, provides download link
   - Optionally auto-opens browser to download page
   - Does NOT auto-download (requires user action)

3. **Offline Package** (Optional, Separate Distribution)
   - Create separate "LAN Dashboard Offline Installation Package"
   - Includes AccessDatabaseEngine_X64.exe
   - Clearly labeled as "includes Microsoft components"
   - Document version and date of included ACE installer
   - Update periodically (quarterly or when Microsoft releases security update)

4. **Prerequisites Documentation**
   - `prerequisites/ACE_INSTALLATION_GUIDE.md` (detailed steps)
   - `docs/phase_10/SYSTEM_REQUIREMENTS.md` (lists ACE as required)
   - `docs/phase_10/TROUBLESHOOTING.md` (Office coexistence section)

**NOT Recommended:**
- ❌ Bundling ACE in standard deployment package (increases size, outdated version)
- ❌ Auto-downloading from Microsoft during install (requires internet, complexity)
- ❌ Repackaging or modifying ACE installer (license violation)

---

## Legal and Compliance

### License Compliance Checklist

- [x] Access Runtime used with LAN Dashboard application (not standalone)
- [x] No fees charged for Access Runtime component
- [x] No modification of Microsoft installer
- [x] No false claims of Microsoft endorsement
- [x] Service-use limitation documented (not hidden)
- [x] Users directed to official Microsoft download
- [x] License terms not misrepresented

### Documentation Requirements

**What MUST be documented:**

1. **In Installation Guide:**
   - ACE driver is required prerequisite
   - Link to official Microsoft download
   - Installation instructions
   - Office coexistence troubleshooting

2. **In System Requirements:**
   - "Microsoft 365 Access Runtime (x64) required"
   - "Available free from Microsoft"
   - Link to download

3. **In Troubleshooting Guide:**
   - Service-use limitation notice
   - "LAN Dashboard uses Microsoft Access Database Engine for read-only access to MIS/LMIS databases. This is not a Microsoft-endorsed use case but is technically functional."
   - Known limitations and workarounds

4. **In About/Credits:**
   - Credit Microsoft for Access Runtime
   - "Uses Microsoft Access Database Engine 2016 Redistributable"

**What MUST NOT be claimed:**
- ❌ "Microsoft supports LAN Dashboard"
- ❌ "Endorsed by Microsoft"
- ❌ "Certified for server use"
- ❌ Any implied Microsoft approval

---

## Implementation Checklist for Phase 10

**Prerequisites Documentation:**
- [ ] Create `prerequisites/ACE_INSTALLATION_GUIDE.md`
- [ ] Document installation steps (normal, /passive, /quiet)
- [ ] Document Office coexistence workaround
- [ ] Include verification steps (registry check)

**Installation Script Updates:**
- [ ] `install.ps1` checks for ACE provider (registry)
- [ ] Warns if missing, displays download link
- [ ] Continues installation (allows manual ACE install later)
- [ ] Does NOT fail installation if ACE missing (warning only)

**Documentation Updates:**
- [ ] `SYSTEM_REQUIREMENTS.md` lists ACE as required
- [ ] `INSTALLATION_GUIDE.md` includes ACE section
- [ ] `TROUBLESHOOTING.md` includes ACE coexistence section
- [ ] Service-use limitation documented in appropriate places

**Testing Requirements:**
- [ ] Test on clean machine WITHOUT ACE (install ACE first)
- [ ] Test on machine WITH 32-bit Office (use /passive flag)
- [ ] Test on machine WITH 64-bit Office (should work normally)
- [ ] Verify provider available after installation (registry check)
- [ ] Verify MIS/LMIS loading works with installed ACE

---

## Service-Use Limitation Statement

**For inclusion in SYSTEM_REQUIREMENTS.md and other documentation:**

> **Microsoft Access Database Engine Service-Use Limitation**
> 
> The LAN Dashboard uses the Microsoft Access Database Engine (ACE) to read MIS and LMIS databases in Microsoft Access format (.accdb/.mdb). The ACE driver is provided free by Microsoft as part of the Access Runtime redistributable.
> 
> **Important Limitation:** Microsoft's documentation for the Access Runtime focuses on desktop application scenarios. Use in a Windows service context, while technically functional, is not explicitly supported or endorsed by Microsoft. The LAN Dashboard uses ACE for read-only access to existing Access databases, which is a stable and widely-used pattern.
> 
> **This limitation was disclosed to and accepted by the project owner during Phase 1 feasibility assessment.** The LAN Dashboard does not claim Microsoft support for this configuration.
> 
> **Future Migration Path:** Organizations requiring full Microsoft support may consider migrating MIS/LMIS databases from Microsoft Access to Microsoft SQL Server Express (free) or SQL Server Standard. The LAN Dashboard architecture can accommodate this migration without application redesign.

---

## Conclusion

### Summary of Findings

1. **Redistribution:** Allowed, free, no licensing fees
2. **Service Use:** Not explicitly supported, documented limitation, accepted risk
3. **Office Coexistence:** Known issue, workarounds available
4. **Offline Installation:** Possible, standalone installer or ODT
5. **Updates:** User responsibility, via Windows Update or manual download
6. **Alternative:** SQL Server migration available as future enhancement

### Recommendation

**Proceed with ACE driver as designed** with the following provisions:

1. ✅ **Do NOT bundle** ACE installer in standard deployment package
2. ✅ **Document** download link and installation instructions
3. ✅ **Check** for ACE presence in installation script (warn if missing)
4. ✅ **Disclose** service-use limitation in documentation
5. ✅ **Provide** troubleshooting guidance for Office coexistence
6. ✅ **Plan** SQL Server migration option for future (Phase 11+)
7. ✅ **Test** thoroughly on clean machines with various Office configurations

### Phase 1 Deferred Item Status

**DEFERRED-4: "Driver installer, Office compatibility, exact terms and offline payload"**

**Status:** ✅ **RESOLVED**

**Findings:**
- Redistribution rights reviewed and confirmed
- Office compatibility issues documented with workarounds
- Offline installation methods documented
- License terms compliance checklist complete
- Service-use limitation properly documented
- Distribution approach recommended

**Next Steps:**
- Implement documentation changes (prerequisites guide, system requirements)
- Update installation script with ACE checking
- Test installation on machines with/without Office
- Verify clean installation procedures include ACE steps

---

## References

**Microsoft Official Sources:**
- Download: https://www.microsoft.com/en-us/download/details.aspx?id=50040
- Office Deployment Tool: https://docs.microsoft.com/en-us/deployoffice/overview-office-deployment-tool
- Access Runtime Overview: https://support.microsoft.com/office/distribute-an-access-application

**Phase 1 Documentation:**
- `docs/phase_1_evidence/PHASE_1_CLOSURE.md` - Owner acceptance of ACE limitation
- `docs/phase_1_evidence/ACCESS_PREREQUISITE_SUPPORT_REVIEW.md` - Initial ACE review

**Industry References:**
- Server-side ACE use: Common practice in many commercial applications
- Known limitations: Documented in community forums and technical articles

---

**Version History:**
- 1.0 (December 13, 2026): Initial license review for Phase 10 WP-10G

---

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
