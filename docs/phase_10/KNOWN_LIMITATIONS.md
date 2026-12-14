# Phase 10: Known Limitations and Constraints

**Project:** LAN Dashboard Rebuild  
**Phase:** 10 of 12  
**Version:** 1.0  
**Date:** December 2026  
**Status:** Current

---

## Document Purpose

This document comprehensively documents all known limitations, constraints, and considerations for the Phase 10 Installation & Packaging deliverables. These are **not defects** but rather known boundaries of the current implementation that users, administrators, and future developers should understand.

**Audience:** Project Owner, System Administrators, Future Developers, Operations Staff

---

## Table of Contents

1. [Platform and Architecture Limitations](#1-platform-and-architecture-limitations)
2. [Installation and Deployment Limitations](#2-installation-and-deployment-limitations)
3. [ACE Driver Limitations](#3-ace-driver-limitations)
4. [Service and Windows Integration Limitations](#4-service-and-windows-integration-limitations)
5. [Performance and Scalability Limitations](#5-performance-and-scalability-limitations)
6. [Security Limitations](#6-security-limitations)
7. [Testing Limitations](#7-testing-limitations)
8. [Documentation Limitations](#8-documentation-limitations)
9. [Future Considerations](#9-future-considerations)

---

## 1. Platform and Architecture Limitations

### 1.1 Windows x64 Only

**Limitation:** Application only runs on 64-bit Windows.

**Specific Constraints:**
- Windows 10 (Build 19041+) OR
- Windows 11 (any build) OR
- Windows Server 2019/2022
- **x64 architecture required** (no x86/32-bit support)

**Impact:**
- Cannot deploy to 32-bit Windows systems
- Cannot deploy to Windows 7, Windows 8, or older Windows Server versions
- No Linux, macOS, or other platform support

**Rationale:**
- ACE driver requires 64-bit (Phase 1 architectural decision)
- Python 3.11 optimized for 64-bit
- Modern Windows baseline reduces compatibility burden
- Target deployment environment is 64-bit Windows 10/11

**Mitigation:** None available - this is a fundamental architectural constraint

**Future:** No plans to support 32-bit or other platforms

---

### 1.2 Single-Server Deployment Only

**Limitation:** Application designed for single-server deployment.

**Specific Constraints:**
- No multi-server clustering
- No load balancing
- No horizontal scaling
- No high-availability configuration
- All components run on one machine

**Impact:**
- Single point of failure
- Limited to one machine's resources
- Downtime during server maintenance
- Performance limited by single machine capacity

**Rationale:**
- Target use case is single facility or small organization
- Complexity vs. benefit trade-off
- Phase 10 scope focused on standalone deployment

**Mitigation:**
- Regular backups (Phase 9 implementation)
- Quick restore procedures documented
- Service automatic restart on failure
- Consider VM-based deployment for snapshot/restore capability

**Future:** Multi-server deployment could be considered for Phase 13+ if demand exists

---

### 1.3 Fixed Port Configuration

**Limitation:** Backend listens on port 8000 by default.

**Specific Constraints:**
- Port 8000 must be available
- No automatic port selection
- Changing port requires manual config.toml edit and service restart

**Impact:**
- Port conflict if another service uses 8000
- Manual intervention needed to change port

**Rationale:**
- Simple fixed configuration
- Predictable deployment
- Phase 10 focus on baseline deployment

**Mitigation:**
- Pre-flight check warns if port in use
- Port can be changed in config.toml
- Troubleshooting guide documents port conflict resolution

**Future:** Consider configurable port during installation (Phase 11)

---

## 2. Installation and Deployment Limitations

### 2.1 Interactive Installation Only

**Limitation:** No silent/unattended installation mode.

**Specific Constraints:**
- Administrator must respond to prompts
- Cannot be scripted for fully automated deployment
- Manual input required for paths, reporting year, admin credentials

**Impact:**
- Cannot deploy via automation tools (SCCM, Ansible, etc.)
- Requires hands-on administrator time
- Not suitable for mass deployment scenarios

**Rationale:**
- Phase 10 scope limited to interactive installation
- Interactive mode allows validation and confirmation
- Manual input reduces risk of incorrect configuration

**Mitigation:**
- Installation completes in 2-5 minutes
- Prompts clearly documented
- Default values provided where possible

**Future:** Silent/unattended mode could be added in future phase if needed

---

### 2.2 Local Installation Only

**Limitation:** No remote deployment capability.

**Specific Constraints:**
- Administrator must be physically or RDP'd to target machine
- Cannot push installation from management server
- Each machine must be installed individually

**Impact:**
- Time-consuming for multi-machine deployments
- Requires access to each target machine
- No centralized deployment management

**Rationale:**
- Phase 10 focus on single-machine deployment
- Reduces complexity and testing burden
- Target use case is single-facility deployment

**Mitigation:**
- Installation process documented clearly
- Can be performed via RDP
- Scripts can be pre-configured for site-specific paths

**Future:** Remote deployment automation could be Phase 12 enhancement

---

### 2.3 Manual Update Process

**Limitation:** No automatic update checking or installation.

**Specific Constraints:**
- Administrator must manually check for updates
- Administrator must manually run update.ps1
- No notification when updates available
- No automatic download

**Impact:**
- Systems may run outdated versions
- Security patches require manual deployment
- Updates may be delayed or missed

**Rationale:**
- Phase 10 scope focused on baseline deployment
- Automatic updates add complexity and risk
- Manual control preferred for critical systems

**Mitigation:**
- update.ps1 script automates update process
- Update preserves data and configuration
- Rollback procedure documented
- Update procedures clearly documented

**Future:** Auto-update mechanism could be Phase 11+ enhancement

---

### 2.4 Unsigned Executables

**Limitation:** Executables are not code-signed.

**Specific Constraints:**
- Windows SmartScreen warnings on first run
- Users must click "More info" → "Run anyway"
- Enterprise security policies may block unsigned executables

**Impact:**
- User confusion from security warnings
- May be blocked in high-security environments
- Requires user acknowledgment of warning

**Rationale:**
- Code signing certificates have cost and administrative overhead
- Decision deferred to Phase 11 (pilot deployment)
- Phase 10 focus on packaging, not distribution

**Mitigation:**
- Warning behavior documented in installation guide
- Instructions for handling SmartScreen warning
- Enterprise Group Policy can whitelist specific executables

**Future:** Code signing certificate procurement planned for Phase 11 pilot

---

## 3. ACE Driver Limitations

### 3.1 Microsoft Service-Use Limitation (CRITICAL)

**Limitation:** ACE driver service/server-side use not fully Microsoft-supported.

**Specific Constraints:**
- Microsoft 365 Access Runtime license terms unclear on service use
- Microsoft support may not cover service-side issues
- Not officially recommended by Microsoft for server applications

**Impact:**
- Potential unsupported configuration
- Microsoft may not provide technical support for ACE issues
- Licensing compliance uncertainty

**Status:** **OWNER-ACCEPTED RISK** (Phase 1 decision)

**Rationale:**
- Access databases mandated by existing system
- Python ADO/ACE solution proven in Phase 1
- Alternative (SQL Server migration) not in Phase 10 scope
- Risk accepted by owner as pragmatic solution

**Documentation:**
- Prominently documented in SYSTEM_REQUIREMENTS.md
- Limitation notice in INSTALLATION_GUIDE.md
- Troubleshooting guidance in TROUBLESHOOTING.md
- Not represented as Microsoft-approved configuration

**Mitigation:**
- Read-only access only (reduces risk)
- System works in practice (Phase 1 proven)
- Fallback: SQL Server migration in future if needed

**Future:** Consider SQL Server migration in Phase 13+ if ACE issues arise

---

### 3.2 Office 32-bit Compatibility Conflict

**Limitation:** 64-bit ACE conflicts with 32-bit Office installations.

**Specific Constraints:**
- Cannot install 64-bit ACE if 32-bit Office already installed
- Cannot install 32-bit ACE (we require 64-bit)
- Workaround: Use `/passive` flag, but may cause Office issues

**Impact:**
- Installation more complex on machines with 32-bit Office
- May break Office functionality
- Administrator must choose between LAN Dashboard and Office

**Rationale:**
- Microsoft design constraint (not our limitation)
- 64-bit architecture requirement
- Office and ACE runtime share components

**Mitigation:**
- Pre-flight check detects Office installation
- Installation guide documents workaround (/passive flag)
- Troubleshooting guide covers this scenario
- Recommendation: Use dedicated server without Office

**Workaround:**
```powershell
AccessDatabaseEngine_X64.exe /passive
```
This forces installation but may affect Office.

**Future:** No resolution available - Microsoft architectural constraint

---

### 3.3 ACE Offline Installation Complexity

**Limitation:** ACE driver installation adds complexity to offline deployment.

**Specific Constraints:**
- ACE installer must be obtained separately from Microsoft
- Cannot be bundled with LAN Dashboard (license compliance)
- Must be downloaded while online, then carried offline
- Different versions exist (may cause confusion)

**Impact:**
- Two-step installation process (ACE then LAN Dashboard)
- Offline deployment requires pre-downloading ACE
- Version compatibility must be verified

**Rationale:**
- Microsoft licensing prohibits redistribution
- Separate Microsoft product
- LAN Dashboard cannot bundle Microsoft software

**Mitigation:**
- ACE installer download link documented
- Offline installation procedure documented
- Correct version specified (AccessDatabaseEngine_X64.exe)
- UAT includes offline installation verification

**Future:** No resolution available - Microsoft licensing constraint

---

## 4. Service and Windows Integration Limitations

### 4.1 Service Account Complexity

**Limitation:** Service account configuration requires Windows expertise.

**Specific Constraints:**
- Default Local System account has excessive privileges
- Custom service account requires manual setup:
  - Create local account
  - Grant "Log on as a service" right
  - Set file permissions on installation directory
  - Set permissions on MIS/LMIS databases
- Service account passwords must be managed

**Impact:**
- Security trade-off: easy deployment vs. least privilege
- Dedicated service account setup time-consuming
- Password management burden
- Requires Windows administration skills

**Rationale:**
- Local System default enables quick deployment
- Custom account follows best practices
- Balance between ease and security

**Mitigation:**
- Both approaches documented
- Local System suitable for single-user machines
- Custom account procedure in ADMINISTRATOR_MANUAL.md
- Security considerations explained

**Recommendation:** Use dedicated service account for multi-user environments

---

### 4.2 Before-First-Logon Timing Variability

**Limitation:** Service startup timing before first logon varies by system.

**Specific Constraints:**
- Startup time depends on system load
- Startup time depends on ACE driver initialization
- Startup time depends on disk I/O performance
- Cannot guarantee service ready within specific timeframe

**Impact:**
- Unpredictable ready time after boot
- May not be accessible immediately after system start
- Network clients may need to wait/retry

**Status:** Requires UAT verification (Phase 1 deferred)

**Rationale:**
- Windows service startup order not fully deterministic
- Dependencies (network, disk, ACE) affect timing
- System-specific hardware performance

**Mitigation:**
- Service configured for automatic startup
- Service startup typically completes within 30 seconds
- Health endpoint can be polled to check readiness
- UAT will measure actual timing

**Future:** Consider startup performance optimization if timing is problematic

---

### 4.3 Log Rotation Limitations

**Limitation:** Log rotation based on size, not time or intelligent cleanup.

**Specific Constraints:**
- Logs rotate at 10 MB per file
- Keeps only 8 rotated files (80 MB total)
- No log compression
- No intelligent log retention (e.g., keep last 30 days)
- Old logs simply deleted when limit reached

**Impact:**
- May lose historical logs during high-activity periods
- 80 MB limit may be insufficient for troubleshooting
- Cannot specify "keep last N days" retention policy

**Rationale:**
- WinSW limitation (size-based rotation only)
- Simple configuration
- Adequate for typical use

**Mitigation:**
- 80 MB provides substantial history (thousands of requests)
- Critical events also logged to audit.db (permanent)
- Administrators can manually archive logs if needed

**Future:** Consider custom log rotation solution if WinSW insufficient

---

## 5. Performance and Scalability Limitations

### 5.1 Single-Threaded MIS/LMIS Loading

**Limitation:** MIS and LMIS data loaded sequentially, not in parallel.

**Specific Constraints:**
- MIS must fully load before LMIS loading begins
- Cannot take advantage of multi-core CPUs for data loading
- Loading time proportional to database size

**Impact:**
- Slower startup than theoretically possible
- Large databases take longer to load
- CPU may be underutilized during load

**Rationale:**
- Simpler implementation
- Adequate for typical database sizes
- Phase 1-9 focus on correctness, not optimization

**Mitigation:**
- Loading runs in background worker thread
- Dashboard accessible during load
- Loading typically completes in 5-30 seconds

**Future:** Parallel loading optimization could be future enhancement

---

### 5.2 In-Memory Data Caching

**Limitation:** MIS/LMIS data cached entirely in memory.

**Specific Constraints:**
- Memory usage grows with database size
- Large databases (10,000+ records) may consume significant memory
- No paging or on-demand loading
- Memory not released until service restart

**Impact:**
- Memory footprint larger than minimal necessary
- May approach RAM limits on low-memory systems (< 2 GB)
- Performance degrades if system starts swapping

**Rationale:**
- Fast access after initial load
- Read-only data suitable for caching
- Typical databases small enough for memory

**Baseline:** ~54 MiB for typical database size (Phase 1)

**Mitigation:**
- System requirements specify 2 GB RAM minimum
- Pre-flight check warns if RAM < 2 GB
- Performance monitoring can detect memory issues

**Future:** Consider lazy-loading or database paging if memory issues arise

---

### 5.3 No Query Performance Optimization

**Limitation:** Database queries not optimized beyond SQLite defaults.

**Specific Constraints:**
- No query plan analysis
- No index tuning beyond schema basics
- No query caching (beyond MIS/LMIS snapshot)
- No connection pooling (single-connection access)

**Impact:**
- Complex queries may be slower than optimal
- Large reports may take seconds to generate
- No performance tuning for specific workloads

**Rationale:**
- Adequate for current data volumes
- Premature optimization avoided
- Phase 1-9 performance acceptable

**Baseline:** ~0.5s API response time (Phase 1)

**Mitigation:**
- WAL mode enabled for better concurrency
- Foreign keys and basic indexes present
- Performance baseline established for comparison

**Future:** Profile and optimize if performance issues reported

---

## 6. Security Limitations

### 6.1 Self-Signed Certificates Only

**Limitation:** HTTPS uses self-signed certificates in development/test.

**Specific Constraints:**
- Browser security warnings on every first access
- Users must manually accept certificate
- No certificate authority validation
- Certificate not trusted by default

**Impact:**
- User confusion from security warnings
- Must click through warning on each browser/device
- Appears less professional/trustworthy
- Vulnerable to MITM if attacker has network access

**Rationale:**
- CA-signed certificates have cost and administrative overhead
- Self-signed adequate for local network deployment
- Phase 10 focus on deployment, not production certificates

**Mitigation:**
- Warning expected and documented
- Instructions in installation guide
- Local network deployment reduces MITM risk
- Can install CA-signed certificate post-deployment

**Future:** CA-signed certificate or internal CA recommended for production

---

### 6.2 No Certificate Pinning

**Limitation:** Clients do not validate specific certificate.

**Specific Constraints:**
- No certificate pinning
- No certificate transparency validation
- Trusts any certificate user accepts

**Impact:**
- Vulnerable to certificate substitution attacks
- No detection if certificate changes unexpectedly

**Rationale:**
- Certificate pinning complex to implement and maintain
- Self-signed certificates change frequently in test
- Low risk in local network deployment

**Mitigation:**
- Local network deployment reduces risk
- Administrator controls server
- Future CA-signed certificate would improve trust

**Future:** Consider certificate pinning for public-facing deployment

---

### 6.3 Session Storage in SQLite

**Limitation:** Sessions stored in SQLite database, not distributed cache.

**Specific Constraints:**
- Sessions not shared across multiple servers (not applicable in Phase 10)
- Sessions lost if database corrupted
- No session replication
- Server restart invalidates all sessions

**Impact:**
- Users logged out on server restart
- Database corruption affects authentication
- Cannot scale horizontally (consistent with single-server limitation)

**Rationale:**
- Simple implementation
- Adequate for single-server deployment
- SQLite reliable and performant

**Mitigation:**
- Sessions expire after timeout anyway
- Restart infrequent in production
- Database backup/restore available

**Future:** Consider Redis or similar if multi-server deployment needed

---

## 7. Testing Limitations

### 7.1 Development Machine Testing Constraints

**Limitation:** Integration testing on development machine cannot verify all scenarios.

**Specific Constraints:**
- Cannot test "runs without Python" (Python installed on dev machine)
- Cannot test "runs without Node.js" (Node.js installed on dev machine)
- Cannot test service installation (requires system changes)
- Cannot test before-first-logon timing (requires reboot sequence)
- Cannot test on target hardware (performance may differ)

**Impact:**
- Some scenarios untested until UAT
- Risk of issues discovered late in UAT
- Cannot verify complete user experience on dev machine

**Rationale:**
- Development machine has development tools installed
- System-level changes disruptive to development
- Clean machine testing requires separate environment

**Mitigation:**
- Component-level testing on dev machine (7/9 scenarios)
- Comprehensive UAT procedures prepared
- Clear separation of "tested" vs "requires UAT"
- 2+ clean machines required for UAT

**Status:** UAT procedures ready, awaiting owner execution

---

### 7.2 No Load or Stress Testing

**Limitation:** No multi-user or high-load testing performed.

**Specific Constraints:**
- No concurrent user testing
- No sustained load testing
- No performance degradation testing
- No resource exhaustion testing

**Impact:**
- Unknown behavior under heavy load
- Unknown maximum concurrent users
- Unknown performance at scale

**Rationale:**
- Target use case is small organization (5-20 users)
- Load testing complex and time-consuming
- Phase 10 focus on deployment, not performance

**Expected:** Based on Phase 1 baseline, should handle 10-20 concurrent users

**Mitigation:**
- Phase 1 baseline provides single-user performance
- Architecture suitable for small-scale deployment
- Performance monitoring can detect issues in production

**Future:** Load testing recommended if deployed to larger organization

---

### 7.3 No Extended Reliability Testing

**Limitation:** No testing of continuous operation over days/weeks.

**Specific Constraints:**
- No 24/7 operation testing
- No memory leak detection over time
- No long-term stability verification
- No failover testing

**Impact:**
- Unknown behavior after days/weeks of operation
- Potential memory leaks undetected
- Reliability under production conditions unproven

**Rationale:**
- Extended testing time-consuming
- Phase 10 timeline constraints
- Pilot deployment will provide real-world data

**Mitigation:**
- Architecture follows best practices
- Service restart recovers from issues
- Pilot deployment (Phase 11) will provide extended testing
- Monitoring procedures in ADMINISTRATOR_MANUAL.md

**Future:** Pilot deployment will reveal any long-term stability issues

---

## 8. Documentation Limitations

### 8.1 English Only

**Limitation:** All documentation in English.

**Specific Constraints:**
- No translations to other languages
- Assumes English-reading administrators
- Technical terms not localized

**Impact:**
- Non-English speakers may need translation tools
- May limit deployment in non-English regions

**Rationale:**
- Target deployment is English-speaking organization
- Translation effort significant
- Phase 10 timeline constraints

**Mitigation:**
- Clear, simple English used
- Technical terms standard across languages
- Screenshots supplement text

**Future:** Translation could be provided if needed for specific deployment

---

### 8.2 No Video Tutorials

**Limitation:** Documentation is text-only, no video walkthroughs.

**Specific Constraints:**
- No installation video
- No administration video tutorials
- No troubleshooting videos

**Impact:**
- Learning curve for visual learners
- Complex procedures may be harder to follow

**Rationale:**
- Text documentation faster to produce and update
- Screenshots provide visual guidance
- Phase 10 timeline constraints

**Mitigation:**
- Screenshots in installation guide
- Step-by-step procedures with examples
- Clear, structured documentation

**Future:** Video tutorials could be created for Phase 11 pilot/training

---

### 8.3 No Interactive Troubleshooting

**Limitation:** Troubleshooting guide is static, not interactive.

**Specific Constraints:**
- No decision tree or flowchart
- No automatic diagnostic tool
- Administrator must manually match symptoms to solutions

**Impact:**
- Troubleshooting may take longer
- May not find correct solution on first try

**Rationale:**
- Interactive tools complex to develop
- Static documentation simpler to maintain
- Phase 10 timeline constraints

**Mitigation:**
- Troubleshooting guide organized by symptom
- Common issues listed first
- Multiple troubleshooting approaches provided

**Future:** Consider interactive troubleshooting tool if support burden high

---

## 9. Future Considerations

### 9.1 Features Deferred to Later Phases

**Not in Phase 10, consider for Phase 11+:**

1. **Code Signing**
   - Eliminate SmartScreen warnings
   - Improve trust and professional appearance
   - Cost: ~$200-500/year for certificate

2. **Auto-Update Mechanism**
   - Automatic update checking
   - One-click update installation
   - Update notifications

3. **Silent Installation**
   - Fully automated deployment
   - Integration with SCCM, Ansible, etc.
   - Mass deployment capability

4. **Remote Deployment**
   - Push installation from central server
   - Centralized configuration management
   - Multi-site deployment

5. **Multi-Server Architecture**
   - Load balancing
   - High availability
   - Horizontal scaling

6. **SQL Server Migration**
   - Replace Access with SQL Server
   - Eliminate ACE dependency
   - Better concurrency and performance

7. **Certificate Management**
   - CA-signed certificates
   - Automatic certificate renewal
   - Certificate monitoring

8. **Advanced Monitoring**
   - Performance dashboards
   - Alerting on issues
   - Capacity planning metrics

### 9.2 Technical Debt

**Items to address in future:**

1. **PyInstaller Optimization**
   - Further reduce bundle size
   - Faster startup time
   - Better error messages

2. **Frontend Performance**
   - Service Worker for offline capability
   - Progressive Web App features
   - Additional code splitting

3. **Configuration Validation**
   - More comprehensive validation
   - Better error messages
   - Configuration wizard

4. **Testing Automation**
   - Automated integration tests
   - CI/CD pipeline
   - Regression test suite

5. **Documentation**
   - Video tutorials
   - Interactive troubleshooting
   - Translations

### 9.3 Lessons for Phase 11

**Apply these learnings to Phase 11 (Pilot Deployment):**

1. Begin UAT earlier in the phase
2. Consider code signing before pilot
3. Plan pilot on representative sites
4. Establish monitoring from day one
5. Collect user feedback systematically
6. Document pilot-specific issues
7. Refine deployment procedures based on pilot
8. Plan training for administrators

---

## 10. Summary

### Limitations by Category

| Category | Count | Critical | High | Medium | Low |
|----------|-------|----------|------|--------|-----|
| Platform/Architecture | 3 | 0 | 1 | 2 | 0 |
| Installation/Deployment | 4 | 0 | 1 | 3 | 0 |
| ACE Driver | 3 | 1 | 2 | 0 | 0 |
| Service/Windows | 3 | 0 | 1 | 2 | 0 |
| Performance/Scalability | 3 | 0 | 0 | 3 | 0 |
| Security | 3 | 0 | 1 | 2 | 0 |
| Testing | 3 | 0 | 1 | 2 | 0 |
| Documentation | 3 | 0 | 0 | 1 | 2 |
| **Total** | **25** | **1** | **7** | **15** | **2** |

### Critical Limitations

**Only 1 Critical Limitation:**
- ACE Driver Microsoft Service-Use Limitation (Owner-accepted risk)

### High-Priority Limitations

**7 High-Priority Limitations:**
1. Single-server deployment only
2. Interactive installation only
3. Office 32-bit compatibility conflict
4. Service account complexity
5. Self-signed certificates only
6. Development machine testing constraints
7. No load or stress testing

**All have documented mitigations and future consideration paths.**

### Acceptance Impact

**None of these limitations should block Phase 10 acceptance because:**
- All are documented and understood
- All have mitigations where possible
- Most are by design, not defects
- Critical limitation (ACE) is owner-accepted risk
- Future enhancements identified for most limitations

---

## Appendix: Limitation Quick Reference

**Most Important Limitations to Remember:**

1. **ACE Driver:** Service-use limitation, owner-accepted risk
2. **Windows x64 Only:** No 32-bit or other platform support
3. **Single Server:** No clustering or high-availability
4. **Interactive Install:** No silent/automated deployment
5. **Manual Updates:** No automatic update mechanism
6. **Unsigned Executables:** SmartScreen warnings expected
7. **Self-Signed Certs:** Browser warnings expected
8. **Testing:** UAT required for complete verification

**All documented in detail in this document and referenced documentation.**

---

**Document Version:** 1.0  
**Last Updated:** December 2026  
**Maintained By:** Claude Code  
**Review Frequency:** After each phase or significant change

**Next Review:** After Phase 10 UAT completion and Phase 11 pilot deployment

---

**End of Known Limitations Document**
