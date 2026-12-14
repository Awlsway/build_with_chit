# LAN Dashboard - System Requirements

**Version:** 2.0  
**Last Updated:** December 2026  
**Audience:** System Administrators, IT Procurement, Management

---

## Table of Contents

1. [Introduction](#introduction)
2. [Operating System Requirements](#operating-system-requirements)
3. [Hardware Requirements](#hardware-requirements)
4. [Software Prerequisites](#software-prerequisites)
5. [Network Requirements](#network-requirements)
6. [Browser Requirements](#browser-requirements)
7. [Security Requirements](#security-requirements)
8. [Known Limitations](#known-limitations)
9. [Deployment Scenarios](#deployment-scenarios)
10. [Capacity Planning](#capacity-planning)

---

## Introduction

This document specifies the complete system requirements for installing and running the LAN Dashboard. All requirements must be met for successful deployment and operation.

**Purpose:** Define minimum and recommended specifications for LAN Dashboard deployment.

**Scope:** Covers hardware, software, network, and security requirements.

**Related Documentation:**
- [Installation Guide](INSTALLATION_GUIDE.md) - Installation procedures
- [Configuration Reference](CONFIGURATION_REFERENCE.md) - Configuration options
- [Administrator Manual](ADMINISTRATOR_MANUAL.md) - Operations guide

---

## Operating System Requirements

### Supported Operating Systems

The LAN Dashboard is **Windows-only** and requires a 64-bit operating system.

| Operating System | Version | Build | Support Status |
|------------------|---------|-------|----------------|
| **Windows 10** | 1507+ | 10240 or higher | ✅ Supported |
| **Windows 11** | All versions | Any build | ✅ Supported |
| **Windows Server 2019** | Standard/Datacenter | 17763 or higher | ✅ Supported |
| **Windows Server 2022** | Standard/Datacenter | 20348 or higher | ✅ Supported |

### Unsupported Operating Systems

| Operating System | Support Status | Notes |
|------------------|----------------|-------|
| Windows 7 | ❌ Not Supported | End of life |
| Windows 8/8.1 | ❌ Not Supported | End of life |
| Windows Server 2012/2012 R2 | ❌ Not Supported | .NET Framework limitations |
| Windows Server 2016 | ⚠️ May work | Not tested, not recommended |
| Linux | ❌ Not Supported | Windows-specific dependencies (ACE driver) |
| macOS | ❌ Not Supported | Windows-specific dependencies |

### Architecture Requirements

**Required:** 64-bit (x64) architecture

**Not Supported:**
- 32-bit (x86) systems
- ARM/ARM64 processors
- Windows on ARM

**Why 64-bit only:**
- Microsoft Access Database Engine (ACE) must be 64-bit
- PyInstaller bundle is 64-bit
- Better performance with large datasets
- Future-proof architecture

### Verification

**Check Windows version:**
```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture
```

**Expected output:**
```
Caption                : Microsoft Windows 10 Pro
Version                : 10.0.19045
BuildNumber            : 19045
OSArchitecture         : 64-bit
```

---

## Hardware Requirements

### Minimum Requirements

These are the absolute minimum specifications for running the LAN Dashboard.

| Component | Minimum Specification | Notes |
|-----------|----------------------|-------|
| **Processor (CPU)** | Dual-core x64 processor | 2.0 GHz or faster |
| **Memory (RAM)** | 2 GB available | Total system RAM should be 4 GB+ |
| **Storage (Disk)** | 500 MB free space | For application only |
| **Display** | 1024×768 resolution | For administrative access |
| **Network** | 100 Mbps Ethernet | For LAN access |

⚠️ **Warning:** Minimum specifications will provide basic functionality but may result in slow performance, especially with:
- Multiple concurrent users
- Large MIS/LMIS databases
- Frequent report generation
- Backup operations

### Recommended Requirements

These specifications provide good performance for typical deployments (10-20 concurrent users).

| Component | Recommended Specification | Notes |
|-----------|--------------------------|-------|
| **Processor (CPU)** | Quad-core x64 processor | 2.5 GHz or faster (Intel i5/Xeon or AMD Ryzen 5 equivalent) |
| **Memory (RAM)** | 4 GB available | Total system RAM should be 8 GB+ |
| **Storage (Disk)** | 2 GB free space | Includes growth for data, logs, backups |
| **Storage (Type)** | SSD | Significantly faster than HDD |
| **Display** | 1920×1080 resolution | For better dashboard viewing |
| **Network** | 1 Gbps Ethernet | For optimal performance |

### High-Performance Configuration

For large deployments (20+ concurrent users, enterprise environments):

| Component | Specification |
|-----------|---------------|
| **Processor (CPU)** | 6-8 core x64 processor (Intel i7/Xeon or AMD Ryzen 7 equivalent) |
| **Memory (RAM)** | 8 GB available (16 GB total system RAM) |
| **Storage** | NVMe SSD with 10 GB+ free space |
| **Network** | 1 Gbps Ethernet with dedicated network segment |
| **Backup Storage** | Separate drive or network storage for backups |

### Storage Breakdown

**Application footprint:**
- Backend executable: 50-100 MB
- Frontend assets: ~1 MB
- Configuration and scripts: ~1 MB
- **Total application:** ~55-105 MB

**Data storage (grows over time):**
- Application databases: 1-20 MB (initial), grows to 50-200 MB
- Audit logs: 1 MB/month (high activity) to 50 MB/year
- Uploaded documents: Varies (user-dependent)
- Backups: 40-100 MB per backup × retention days
- Service logs: Up to 80 MB (8 files × 10 MB, auto-rotated)

**Example storage calculation (1 year, daily backups):**
- Application: 100 MB
- Databases: 100 MB
- Audit logs: 50 MB
- Documents: 500 MB (estimated)
- Backups (90 days retention): 90 × 50 MB = 4.5 GB
- Logs: 80 MB
- **Total: ~5.3 GB**

**Recommendation:** Provision 10 GB minimum, 20 GB for comfortable growth.

### CPU Considerations

**Single-core performance vs. multi-core:**
- Dashboard uses multi-threading (default: 4 worker threads)
- Benefits from 4+ cores for concurrent user requests
- Single-core performance matters for database queries and calculations

**Recommended processors:**
- Intel: Core i5-8400 or better, Xeon E3-1200 v6 or better
- AMD: Ryzen 5 2600 or better, EPYC 7000 series

### Memory Considerations

**Typical memory usage:**
- Backend process: 50-100 MB idle, up to 200 MB under load
- Windows system overhead: 1-2 GB
- Other applications: Variable

**Memory requirements by deployment size:**
- Small (1-5 users): 2 GB available (4 GB total)
- Medium (5-20 users): 4 GB available (8 GB total)
- Large (20+ users): 8 GB available (16 GB total)

---

## Software Prerequisites

### Required Software

#### 1. .NET Framework 4.6.1 or Higher

**Purpose:** Required by WinSW service wrapper

**Minimum version:** 4.6.1 (Release 394254)  
**Recommended version:** 4.8 or higher

**Included with:**
- Windows 10 version 1607 (Anniversary Update) and later
- Windows 11 (all versions)
- Windows Server 2016 and later

**Download (if needed):**
https://dotnet.microsoft.com/download/dotnet-framework

**Verification:**
```powershell
Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full\' | 
    Get-ItemPropertyValue -Name Release |
    ForEach-Object { 
        if ($_ -ge 394254) { 
            Write-Host ".NET Framework 4.6.1+ is installed (Release: $_)" -ForegroundColor Green 
        } else { 
            Write-Host ".NET Framework 4.6.1+ is NOT installed (Release: $_)" -ForegroundColor Red 
        }
    }
```

---

#### 2. Microsoft Access Database Engine (ACE) - x64

**Purpose:** Read MIS and LMIS Access database files (.mdb/.accdb)

**Required version:** Microsoft.ACE.OLEDB.16.0 (64-bit)

**Source:** Microsoft 365 Access Runtime (x64)

**Download:**
https://www.microsoft.com/en-us/download/details.aspx?id=50040

**File:** AccessDatabaseEngine_X64.exe (~30 MB)

**Important Requirements:**
- ✅ **MUST** be 64-bit (x64) version
- ✅ **MUST** match Office architecture if Office is installed
- ❌ **CANNOT** install both 32-bit and 64-bit ACE on same machine
- ❌ **CANNOT** install 64-bit ACE if 32-bit Office is installed

**Verification:**
```powershell
# Check registry for ACE driver
$aceKeys = @(
    "HKLM:\SOFTWARE\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE",
    "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Office\16.0\Access Connectivity Engine\Engines\ACE"
)

$found = $false
foreach ($key in $aceKeys) {
    if (Test-Path $key) {
        Write-Host "✓ ACE driver found at: $key" -ForegroundColor Green
        $found = $true
    }
}

if (-not $found) {
    Write-Host "✗ ACE driver NOT found" -ForegroundColor Red
}
```

**Alternative sources:**
- Microsoft 365 Access (full application) - includes ACE driver
- Office 365 subscription with Access
- Standalone Access 2019/2021

**NOT recommended:**
- Access Database Engine 2016 Redistributable (reached end of support October 2025)

---

### Office Compatibility

**Scenario 1: No Office installed**
- ✅ Install Microsoft 365 Access Runtime (x64)
- No conflicts

**Scenario 2: 64-bit Office installed**
- ✅ Install Microsoft 365 Access Runtime (x64)
- Or 64-bit Office already includes ACE driver

**Scenario 3: 32-bit Office installed**
- ❌ **CANNOT** install 64-bit ACE
- ❌ **CANNOT** run LAN Dashboard (requires 64-bit ACE)
- **Solution:** Uninstall 32-bit Office, install 64-bit Office, then install dashboard

**Scenario 4: Mixed Office versions**
- ❌ Not supported by Microsoft
- Causes conflicts

**Checking Office architecture:**
```powershell
# Check Word architecture (if installed)
$wordPath = "C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE"
if (Test-Path $wordPath) {
    $arch = [System.Reflection.Assembly]::LoadFile($wordPath).GetName().ProcessorArchitecture
    Write-Host "Office architecture: $arch"
}
```

---

### Optional Software

#### SQLite Command-Line Tools

**Purpose:** Database maintenance and manual queries

**Required for:** Direct database access, troubleshooting

**Download:** https://www.sqlite.org/download.html

**File:** sqlite-tools-win32-x86-*.zip

**Installation:**
1. Extract sqlite3.exe to `C:\Windows\System32` (or add to PATH)
2. Verify: `sqlite3 --version`

---

## Network Requirements

### Network Connectivity

**Required:**
- TCP/IP networking enabled
- Network adapter configured with static or DHCP IP address

**Recommended:**
- Static IP address for server (easier for users to remember URL)
- Dedicated network segment for server traffic (optional)

### Port Requirements

| Port | Protocol | Purpose | Direction | Required |
|------|----------|---------|-----------|----------|
| **8000** | TCP (HTTPS) | Main dashboard access | Inbound | ✅ Yes |
| **3443** | TCP (HTTPS) | Outreach phone sync | Inbound | ⚠️ If outreach enabled |

**Firewall rules:**
- Port 8000 must be open for inbound connections from local network
- Port 3443 only needed if outreach phone integration is enabled
- Outbound connections: Not required (no internet access needed)

**Network profiles:**
- Domain: Enable firewall rules
- Private: Enable firewall rules
- Public: Do NOT enable (security risk)

### Bandwidth Requirements

**Per user session:**
- Initial page load: ~1 MB (compressed)
- API requests: 10-100 KB per request
- Report generation: 100 KB - 5 MB depending on data size
- Excel/PDF export: 500 KB - 20 MB

**Recommended bandwidth:**
- Small deployment (5 users): 10 Mbps minimum
- Medium deployment (20 users): 100 Mbps minimum (Fast Ethernet)
- Large deployment (50+ users): 1 Gbps (Gigabit Ethernet)

### Network Latency

**Acceptable latency:**
- Local network: < 10 ms (typical: 1-2 ms)
- VPN: < 50 ms
- Remote sites: < 100 ms

**High latency impact:**
- Slow page loads
- Timeout errors
- Poor user experience

### DNS Requirements

**Not required:** Dashboard accessed via IP address

**Optional:** Configure local DNS entry for user-friendly hostname
- Example: `lan-dashboard.local` → `192.168.1.100`
- Makes URL easier to remember: `https://lan-dashboard.local:8000`

---

## Browser Requirements

### Supported Browsers

The dashboard is a modern web application requiring a current browser.

| Browser | Minimum Version | Recommended Version | Notes |
|---------|----------------|---------------------|-------|
| **Google Chrome** | 90+ | Latest | ✅ Recommended |
| **Microsoft Edge** | 90+ (Chromium) | Latest | ✅ Recommended |
| **Mozilla Firefox** | 88+ | Latest | ✅ Supported |
| **Safari** | 14+ | Latest | ⚠️ macOS only, limited testing |

### Unsupported Browsers

| Browser | Status | Reason |
|---------|--------|--------|
| Internet Explorer | ❌ Not supported | End of life, lacks modern features |
| Edge Legacy (pre-Chromium) | ❌ Not supported | Replaced by Chromium Edge |
| Opera, Vivaldi, Brave | ⚠️ May work | Chromium-based, should work but not tested |

### Browser Requirements

**JavaScript:** Must be enabled (required)  
**Cookies:** Must be enabled (required for sessions)  
**Local Storage:** Used for preferences (optional)  
**TLS 1.2+:** Required for HTTPS

**Minimum screen resolution:** 1024×768  
**Recommended resolution:** 1920×1080 or higher

### Mobile Browsers

**Status:** ⚠️ Responsive design implemented, but optimal experience on desktop

**Supported mobile browsers:**
- Chrome for Android
- Safari for iOS
- Edge for Android/iOS

**Limitations on mobile:**
- Small screen may require horizontal scrolling
- Touch gestures supported but limited
- Large reports may be difficult to view
- Excel/PDF downloads may require additional steps

---

## Security Requirements

### Administrator Access

**Required:** Administrator (elevated) privileges for:
- Installation
- Service management
- Configuration changes
- Database maintenance
- Firewall rule configuration

**Standard users:** Cannot install or manage the dashboard

### Account Requirements

**Service account options:**

1. **Local System (default)**
   - No configuration needed
   - Automatic
   - Has excessive privileges (security concern)

2. **Custom local account (recommended for production)**
   - Dedicated service account
   - Principle of least privilege
   - Better audit trail
   - Requires manual setup

3. **Domain account (enterprise)**
   - Centralized management
   - Group Policy support
   - Domain auditing

### File System Permissions

**Installation directory:**
- Administrators: Full Control
- Service account: Modify
- Users: Read & Execute

**Data directory (.private/):**
- Administrators: Full Control
- Service account: Modify
- Users: No access (protected)

**MIS/LMIS databases:**
- Service account: Read
- Administrators: Full Control

### Network Security

**HTTPS only:** Dashboard uses HTTPS for all connections

**Default certificate:** Self-signed (browser warning expected)

**Production recommendation:** Install proper SSL certificate from trusted CA

**No internet access required:** Dashboard operates entirely on local network

**Firewall:**
- Windows Firewall must allow inbound connections on port 8000
- Corporate firewall may require exception

---

## Known Limitations

### Critical Limitation: ACE Driver Service Use

⚠️ **IMPORTANT: Service Use of Microsoft Access Database Engine**

**Issue:** The LAN Dashboard uses the Microsoft Access Database Engine (ACE) in a Windows service context. Microsoft's documentation indicates that service/server-side, unattended, and highly reentrant scenarios are among unintended uses.

**What this means:**

1. **Technical Operation:** The dashboard functions correctly for reading MIS/LMIS databases. This has been verified in Phase 1 testing with encrypted Access files.

2. **Support Limitation:** Microsoft's support documentation describes service/server-side use as not fully supported. While the technical operation works, vendor support for this specific use case may be limited.

3. **Not a License Violation:** This is an operating-support finding, not a determination that the usage violates license terms.

4. **Owner Acknowledgment:** This limitation has been explicitly reviewed, documented, and accepted as a known operational constraint.

**Direct quote from Phase 1 research:**
> "Service use of Microsoft Access Database Engine not fully Microsoft-supported. Technical operation verified, but vendor support limited. Owner-accepted documented risk."

**Implications:**

- ✅ **Dashboard will function correctly** for reading MIS/LMIS data
- ✅ **Technical operation verified** in testing
- ⚠️ **Microsoft support may be limited** for service-use scenarios
- ⚠️ **This is a documented risk** accepted by project owner

**Reference:** See `docs/phase_1_evidence/ACCESS_PREREQUISITE_SUPPORT_REVIEW.md` for complete analysis.

**Decision:** Project owner has explicitly accepted continuing with the Python ADO/ACE solution despite this limitation (26 November 2026).

---

### Other Limitations

#### 1. Windows-Only Platform

**Limitation:** Dashboard only runs on Windows (no Linux, macOS support)

**Reason:** Dependency on Microsoft Access Database Engine (Windows-only)

**Impact:** Cannot deploy on Linux servers

**Workaround:** None (architectural constraint)

---

#### 2. 64-bit Architecture Only

**Limitation:** No 32-bit support

**Reason:** 
- ACE driver must be 64-bit
- PyInstaller bundle is 64-bit
- Better performance with 64-bit

**Impact:** Cannot run on 32-bit Windows systems

**Workaround:** Upgrade to 64-bit Windows (recommended anyway for security and support)

---

#### 3. Office Architecture Conflicts

**Limitation:** Cannot install if 32-bit Office is present

**Reason:** Cannot install 64-bit ACE driver with 32-bit Office

**Impact:** Organizations with 32-bit Office installations must upgrade to 64-bit Office first

**Workaround:**
1. Uninstall 32-bit Office
2. Install 64-bit Office
3. Then install LAN Dashboard

---

#### 4. Single-Server Deployment

**Limitation:** No distributed/clustered deployment

**Reason:** 
- SQLite databases are file-based (no network access)
- No load balancing support
- No horizontal scaling

**Impact:** All users connect to single server

**Capacity:** Single server supports up to ~50 concurrent users (depending on hardware)

**Workaround:** Provision adequate hardware for expected load

---

#### 5. No Offline Mode

**Limitation:** Dashboard requires constant service availability

**Reason:** Web-based application, no offline client

**Impact:** Users cannot access dashboard if service is down

**Workaround:** 
- High availability server
- Regular backups
- Quick restore procedures

---

#### 6. Browser Certificate Warnings

**Limitation:** Self-signed HTTPS certificate causes browser warnings

**Reason:** Default configuration uses self-signed certificate

**Impact:** Users see "Not secure" or "Certificate error" on first access

**Workaround:**
- Users add certificate exception (one-time)
- Or install proper SSL certificate (production recommendation)

---

## Deployment Scenarios

### Scenario 1: Small Clinic (5-10 users)

**Hardware:**
- Dedicated Windows 10 PC or repurposed desktop
- Intel Core i3 or equivalent
- 4 GB RAM
- 500 GB HDD (or 128 GB SSD)
- 100 Mbps network

**Software:**
- Windows 10 Pro
- .NET Framework 4.8 (included)
- Microsoft 365 Access Runtime (x64)

**Network:**
- Single subnet
- Port 8000 open in Windows Firewall

**Expected performance:** Good for typical usage

---

### Scenario 2: Medium Health Center (20-50 users)

**Hardware:**
- Dedicated server or high-end desktop
- Intel Core i5/i7 or Xeon E3
- 8 GB RAM
- 256 GB SSD
- 1 Gbps network

**Software:**
- Windows 10 Pro or Windows Server 2019
- .NET Framework 4.8
- Microsoft 365 Access Runtime (x64)

**Network:**
- Dedicated IP address
- Firewall rules configured
- Possibly VPN for remote access

**Expected performance:** Good with occasional slowness during peak usage

---

### Scenario 3: Regional Hospital (50+ users)

**Hardware:**
- Dedicated server
- Intel Xeon or AMD EPYC (6-8 cores)
- 16 GB RAM
- 512 GB NVMe SSD
- 1 Gbps network with dedicated segment
- RAID for data redundancy

**Software:**
- Windows Server 2019/2022 Standard
- .NET Framework 4.8
- Microsoft 365 Access Runtime (x64)

**Network:**
- Static IP address
- Load balancer (if multiple dashboards)
- Proper SSL certificate
- VPN for remote access

**Additional:**
- Regular backup schedule
- Disaster recovery plan
- Dedicated IT support

**Expected performance:** Excellent

---

## Capacity Planning

### Users per Server

**Conservative estimate (minimum hardware):**
- 5-10 concurrent users
- Light report usage
- Monthly data updates

**Typical estimate (recommended hardware):**
- 20-30 concurrent users
- Moderate report usage
- Weekly data updates

**Maximum estimate (high-performance hardware):**
- 50+ concurrent users
- Heavy report usage
- Daily data updates

**Factors affecting capacity:**
- Hardware specifications (CPU, RAM, disk speed)
- MIS/LMIS database sizes
- Report complexity
- User activity patterns
- Network bandwidth

### Data Growth

**Database growth rates (typical):**
- Accounts: Minimal (< 1 MB/year)
- Audit: 1-5 MB/month (depending on activity)
- Supervision: 1-10 MB/month (depending on usage)
- Outreach: 1-5 MB/month (if enabled)
- Backups: 50-100 MB per backup

**Annual growth estimate:**
- Year 1: 500 MB - 2 GB
- Year 2: 1 GB - 4 GB
- Year 3: 2 GB - 6 GB

**Recommendation:** Provision 20 GB minimum, check every 6 months

### Performance Benchmarks

**Phase 1 baseline measurements:**
- MIS encrypted file read: 0.734 seconds
- API request response: ~0.5 seconds
- Working set memory: ~54 MB
- Service startup time: 15-30 seconds

**Expected performance:**
- Page load: < 2 seconds
- Report generation: 2-10 seconds (depending on complexity)
- Excel export: 5-30 seconds (depending on data size)
- Database query: < 1 second

---

## Checklist

Use this checklist to verify requirements before installation:

**Operating System:**
- [ ] Windows 10 (1507+), Windows 11, or Windows Server 2019/2022
- [ ] 64-bit (x64) architecture
- [ ] Latest Windows updates applied

**Hardware:**
- [ ] Minimum 2 GB RAM available (4 GB+ total)
- [ ] Minimum 500 MB disk space free (2 GB+ recommended)
- [ ] Dual-core processor or better
- [ ] Network adapter configured

**Software Prerequisites:**
- [ ] .NET Framework 4.6.1 or higher installed
- [ ] Microsoft 365 Access Runtime (x64) installed or ready to install
- [ ] No conflicting 32-bit Office installation

**Network:**
- [ ] Port 8000 available (not in use)
- [ ] Network connectivity working
- [ ] Firewall rules can be configured

**Access:**
- [ ] Administrator account available
- [ ] MIS database file accessible
- [ ] LMIS database file accessible

**Browser (for testing):**
- [ ] Chrome 90+, Edge 90+, or Firefox 88+ available

---

## Related Documentation

- **[Installation Guide](INSTALLATION_GUIDE.md)** - Installation procedures
- **[Configuration Reference](CONFIGURATION_REFERENCE.md)** - Configuration options
- **[Administrator Manual](ADMINISTRATOR_MANUAL.md)** - Operations guide
- **[Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md)** - Problem resolution
- **[Update Guide](UPDATE_GUIDE.md)** - Update procedures

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Part of:** LAN Dashboard Phase 10 Documentation Suite
