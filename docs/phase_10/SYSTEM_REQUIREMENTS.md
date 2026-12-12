# System Requirements

**Phase 10: Installation & Packaging**  
**Last Updated:** December 11, 2026

---

## Overview

This document specifies the hardware, software, and network requirements for deploying the LAN Dashboard system.

---

## Operating System Requirements

### Supported Windows Versions

**Desktop:**
- ✅ Windows 10 (version 1809 or later)
- ✅ Windows 11 (all versions)

**Server:**
- ✅ Windows Server 2019
- ✅ Windows Server 2022

**Architecture:**
- ✅ x64 (64-bit) - **Required**
- ❌ x86 (32-bit) - Not supported

**Edition Requirements:**
- Professional, Enterprise, or Education editions
- Server Standard or Datacenter editions
- Home editions: Not recommended (lacks service management features)

---

## Hardware Requirements

### Minimum Requirements

| Component | Requirement |
|-----------|-------------|
| Processor | 2 GHz dual-core CPU |
| RAM | 4 GB |
| Disk Space | 2 GB free (500 MB app + 1.5 GB for data/backups) |
| Network | 100 Mbps Ethernet |
| Display | 1024x768 (server) / 1280x720 (client browsers) |

**Notes:**
- These minimums support 1-5 concurrent users
- May experience slow performance with large datasets (>100,000 records)
- Backups will be slower on minimum specs

### Recommended Requirements

| Component | Requirement |
|-----------|-------------|
| Processor | 2.5 GHz quad-core CPU or better |
| RAM | 8 GB or more |
| Disk Space | 10 GB free (SSD strongly recommended) |
| Network | 1 Gbps Ethernet |
| Display | 1920x1080 (client browsers) |

**Benefits:**
- Supports 10-20 concurrent users comfortably
- Fast report generation and data processing
- Smooth backup operations
- Room for growth

### Production Server Recommendations

| Component | Specification |
|-----------|---------------|
| Processor | Intel Xeon or AMD EPYC, 4+ cores |
| RAM | 16 GB ECC memory |
| System Disk | 100 GB SSD (OS and application) |
| Data Disk | 500 GB+ (databases and backups) |
| Network | Dual 1 Gbps NICs (redundancy) |
| Backup | RAID 1 or regular off-site backups |

---

## Software Prerequisites

### Required Software

#### 1. Microsoft .NET Framework

**Version:** 4.6.1 or later  
**Purpose:** Required by WinSW (Windows Service Wrapper)

**Check Version:**
```powershell
Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full\' | Get-ItemProperty -Name Version
```

**Download:** [Microsoft .NET Framework](https://dotnet.microsoft.com/download/dotnet-framework)

**Installation:**
- Usually pre-installed on Windows 10/11 and Server 2019/2022
- If missing, download and install from Microsoft

---

#### 2. Microsoft Access Database Engine

**Version:** 2016 or later (64-bit)  
**Purpose:** Required for reading MIS/LMIS Access databases (.accdb files)

**Component:** Microsoft.ACE.OLEDB.16.0 provider

**Check Installation:**
```powershell
# Check if ACE provider is registered
Get-ChildItem "HKLM:\SOFTWARE\Classes\CLSID" | Where-Object {
    (Get-ItemProperty $_.PSPath).'(default)' -like '*ACE.OLEDB*'
}
```

**Download Options:**

1. **Microsoft 365 Access Runtime (Recommended)**
   - Free download from Microsoft
   - Latest version with updates
   - 64-bit version: `AccessRuntime_x64_en-us.exe`
   - Download: [Microsoft Access Runtime](https://www.microsoft.com/en-us/download/details.aspx?id=50040)

2. **Microsoft Access 2016+ (Full Product)**
   - If already installed, no additional download needed
   - Must be 64-bit version

**Installation Notes:**
- ⚠️ **Architecture must match:** Install 64-bit Access Runtime for 64-bit application
- Cannot mix 32-bit and 64-bit Office components
- If 32-bit Office is installed, uninstall it before installing 64-bit Runtime
- Reboot may be required after installation

---

#### 3. Visual C++ Redistributable

**Version:** Microsoft Visual C++ 2015-2022 Redistributable (x64)  
**Purpose:** Required by Python cryptography libraries bundled in backend.exe

**Check Installation:**
```powershell
Get-WmiObject -Class Win32_Product | Where-Object {
    $_.Name -like '*Visual C++*Redistributable*'
}
```

**Download:** [Microsoft Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)

**Installation:**
- Run `vc_redist.x64.exe`
- Follow installation wizard
- Usually pre-installed on modern Windows

---

### Optional Software

#### Web Browser (Client Machines)

**Supported Browsers:**
- ✅ Google Chrome (version 90+)
- ✅ Microsoft Edge (Chromium-based, version 90+)
- ✅ Mozilla Firefox (version 88+)
- ⚠️ Safari (macOS/iOS) - Supported but not tested
- ❌ Internet Explorer - Not supported

**Recommended:** Chrome or Edge (Chromium) for best compatibility

---

#### Reverse Proxy (Production Deployment)

**Purpose:** 
- Serve HTTPS with valid certificates
- Load balancing (multiple backend instances)
- Advanced access control

**Options:**
- **IIS (Internet Information Services)** - Native Windows, recommended
- **nginx** - Lightweight, requires separate installation
- **Apache HTTP Server** - Full-featured, requires separate installation

**Configuration:** See separate reverse proxy setup guide

---

## Network Requirements

### Ports

#### Backend Service

| Port | Protocol | Purpose | Required |
|------|----------|---------|----------|
| 8000 | TCP | FastAPI backend (HTTP) | Yes |

**Firewall Rules:**
- Allow inbound TCP 8000 on server
- Restrict to trusted IP ranges (internal network)
- Do NOT expose directly to Internet without reverse proxy

#### Frontend (Browser Access)

| Port | Protocol | Purpose | Required |
|------|----------|---------|----------|
| 80 | TCP | HTTP (redirects to HTTPS) | Recommended |
| 443 | TCP | HTTPS (secure access) | Recommended |

**Setup:**
- Configure reverse proxy (IIS, nginx) to handle HTTPS
- Proxy forwards to backend on localhost:8000
- Users access via https://dashboard.yourorganization.org

---

### Network Connectivity

**Server Requirements:**
- Static IP address or DHCP reservation
- DNS hostname (for user-friendly access)
- Accessible from client machines on internal network
- Access to file shares (if MIS/LMIS databases on network storage)

**Client Requirements:**
- Network access to server (TCP port 443 or 80)
- DNS resolution for server hostname
- Modern web browser installed

**Bandwidth:**
- Minimum: 100 Mbps LAN
- Recommended: 1 Gbps LAN
- Internet: Not required (can operate on air-gapped network)

---

## Database Requirements

### MIS/LMIS Source Databases

**Format:** Microsoft Access (.accdb or .mdb)

**Required Tables (MIS):**
- `01Client` - Client registration records
- `02IService` - Immunization services
- `05HIV` - HIV testing and services
- Plus 10 optional/metadata tables

**Required Tables (LMIS):**
- `tblReceives` - Commodity receipts
- `tblIssue` - Issues to service points
- `tblConsumption` - Consumption records
- `tblLots` - Lot tracking
- `tblItems` - Commodity master data

**Version Compatibility:**
- Access 2007-2021 formats (.accdb)
- Access 2003 format (.mdb) - supported but not recommended

**Protection:**
- Password-protected databases: Supported (use environment variables)
- Encrypted databases: Not supported
- Read-only files: Supported (application only reads, never writes)

---

## Storage Requirements

### Disk Space Breakdown

| Component | Space Required | Notes |
|-----------|----------------|-------|
| Application (backend.exe) | 50-100 MB | PyInstaller bundle |
| Frontend (static files) | 5-10 MB | React build |
| System databases | 50-200 MB | Accounts, audit, supervision, outreach |
| Backups | 500 MB - 10 GB | Depends on retention policy, grows over time |
| Logs | 50-100 MB | Rotated, max ~80 MB |
| Temp files | 50-100 MB | Windows temp directory |
| **Total** | **700 MB - 10.5 GB** | Minimum 2 GB recommended |

### Recommended Storage Configuration

**Production:**
- **System Drive (C:):** OS + application binaries (100 GB SSD)
- **Data Drive (D: or E:):** Databases + backups (500 GB or more)
- **Separation Benefit:** 
  - Better performance (databases on dedicated disk)
  - Easier backup management
  - Protects system drive from data disk issues

**Example Paths:**
```
C:\Program Files\LANDashboard\       (Application)
D:\LANDashboardData\.private\        (Databases)
D:\LANDashboardData\backups\         (Backup archives)
D:\LANDashboardData\logs\            (Log files)
```

---

## Security Requirements

### User Accounts

**Service Account:**
- Local service account or domain account
- Permissions:
  - Read access to MIS/LMIS databases
  - Read/write access to application data directories
  - Log on as a service right
- **Recommended:** Dedicated account (e.g., `LANDashboardService`)
- **Not recommended:** Local System account (excessive privileges)

**Administrator Account:**
- Created during first-time setup
- Strong password required (12+ characters)
- Used for user management and system configuration

---

### Firewall Configuration

**Windows Firewall Rules:**

```powershell
# Allow inbound on port 8000 (from trusted network only)
New-NetFirewallRule -DisplayName "LAN Dashboard Backend" `
    -Direction Inbound -LocalPort 8000 -Protocol TCP `
    -Action Allow -Profile Domain,Private

# Or restrict to specific IP range
New-NetFirewallRule -DisplayName "LAN Dashboard Backend" `
    -Direction Inbound -LocalPort 8000 -Protocol TCP `
    -Action Allow -RemoteAddress 192.168.1.0/24
```

**Network Firewall:**
- Allow internal network access to server
- Block external Internet access to port 8000
- Allow HTTPS (443) if exposed externally via reverse proxy

---

### Antivirus Exclusions

**Recommended Exclusions:**
- `C:\Program Files\LANDashboard\backend.exe` (application executable)
- `D:\LANDashboardData\.private\*.db` (SQLite databases)
- `D:\LANDashboardData\backups\*.lanbackup` (encrypted backups)

**Reason:** 
- Avoid performance issues from real-time scanning
- Prevent database locking conflicts
- Backup encryption operations are CPU-intensive

**Note:** Exclusions should be reviewed by security team

---

## Performance Considerations

### Expected Performance

**Data Loading:**
- Initial load: 5-15 seconds (depends on database size)
- Background refresh: 10-30 seconds
- Snapshot versioning: Instant switch (lock-free)

**Report Generation:**
- Clinical KPIs (98 indicators): 300-800 ms
- Logistics report: 200-600 ms
- Cross-checks (60 rules): 400-900 ms
- Target comparisons: 100-300 ms

**Backup Operations:**
- Backup creation: 10-30 seconds (depends on data size)
- Archive encryption: 5-15 seconds
- Restore: 15-45 seconds

**Concurrent Users:**
- Recommended: 10-20 users per server instance
- Maximum tested: 50 concurrent users (may need scaling)

---

### Optimization Tips

**Hardware:**
- Use SSD for database storage (5-10x faster than HDD)
- More RAM = better database caching (8+ GB recommended)
- Faster CPU = quicker report calculations

**Configuration:**
- Keep MIS/LMIS databases on local disk (network access is slower)
- Schedule backups during off-peak hours (5:00 PM default is good)
- Adjust session timeout based on usage patterns

**Network:**
- Use Gigabit Ethernet for server
- Keep server and client machines on same LAN segment
- Avoid VPN access if possible (higher latency)

---

## Compatibility Matrix

### Tested Configurations

| OS | .NET | Access Runtime | Status |
|----|------|----------------|--------|
| Windows 10 (21H2) | 4.8 | 2016 (16.0) | ✅ Fully Tested |
| Windows 11 (22H2) | 4.8 | 2021 (16.0) | ✅ Fully Tested |
| Server 2019 | 4.7.2 | 2016 (16.0) | ✅ Tested |
| Server 2022 | 4.8 | 2021 (16.0) | ✅ Tested |
| Windows 10 (1803) | 4.6.1 | 2016 (16.0) | ⚠️ Works but older |
| Server 2016 | 4.6.1 | 2016 (16.0) | ⚠️ Not tested |

**Legend:**
- ✅ Fully tested and supported
- ⚠️ Should work but not officially tested
- ❌ Not supported

---

## Deployment Scenarios

### Scenario 1: Small Office (5-10 Users)

**Hardware:**
- Desktop PC or small server
- Intel i5 or equivalent, 8 GB RAM
- 500 GB HDD or 256 GB SSD
- 100 Mbps network

**Software:**
- Windows 10 Pro or Windows Server 2019 Essentials
- Databases on local disk
- No reverse proxy needed (direct HTTP access on internal network)

---

### Scenario 2: Medium Organization (20-50 Users)

**Hardware:**
- Dedicated server
- Intel Xeon or equivalent, 16 GB RAM
- 1 TB SSD or RAID array
- 1 Gbps network

**Software:**
- Windows Server 2019/2022 Standard
- IIS reverse proxy for HTTPS
- Databases on network file share or local disk

---

### Scenario 3: Large Organization (50+ Users)

**Hardware:**
- Enterprise server or VM
- Multi-core Xeon, 32+ GB RAM
- SSD RAID 10 for performance and redundancy
- Dual 10 Gbps network

**Software:**
- Windows Server 2022 Datacenter
- Load-balanced IIS or nginx
- Multiple backend instances (horizontal scaling)
- Separate database server for MIS/LMIS

---

## Virtualization Support

### Supported Platforms

- ✅ Hyper-V (Windows Server 2019/2022)
- ✅ VMware vSphere / ESXi (6.7+)
- ✅ Citrix XenServer / Hypervisor
- ⚠️ VirtualBox (works but not recommended for production)

### VM Configuration

**Recommended:**
- 4 vCPUs
- 8 GB RAM
- 100 GB thin-provisioned disk (system)
- 500 GB thin-provisioned disk (data)
- E1000E or VMXNET3 network adapter

**Notes:**
- Allocate dedicated CPU cores (avoid oversubscription)
- Use SSD-backed storage for data disks
- Enable VM tools (Hyper-V Integration Services / VMware Tools)

---

## See Also

- [CONFIGURATION_REFERENCE.md](CONFIGURATION_REFERENCE.md) - Complete configuration guide
- [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md) - Step-by-step installation
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues and solutions
- [ADMINISTRATOR_MANUAL.md](ADMINISTRATOR_MANUAL.md) - Daily operations
