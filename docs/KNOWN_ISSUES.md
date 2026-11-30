# Known Issues - LAN Dashboard Rebuild

**Last Updated:** 29 November 2026  
**Current Phase:** Phase 4 (Data Access and Loading)

---

## Pre-Existing Test Failures (Outside WP-04A Scope)

**Status:** ⚠️ OPEN - Requires investigation and resolution before Phase 4 gate  
**Discovered:** 29 November 2026 during WP-04A review  
**Scope:** Backend test suite issues unrelated to data source adapters

### Affected Tests (9 failures total)

#### test_config.py - 6 failures
- Configuration/year handling issues
- Path resolution problems
- Requires investigation in separate work package

#### test_integration_config.py - 1 failure
- Integration configuration test failure
- Related to config system interaction

#### test_logging.py - 2 failures
- Diagnostic logging test failures
- May be path or environment-related

### Verification

These failures reproduce in an isolated archive of the unchanged baseline commit cf48e63, confirming they existed before WP-04A work began.

**Evidence:** WP_04A_SUMMARY.md section "Broader backend run"

### Impact Assessment

- ✅ **WP-04A Integration:** Not blocking - WP-04A focused tests (47/47) pass
- ⚠️ **Phase 4 Gate:** Blocking - must be resolved before phase acceptance
- ⚠️ **Phase 2/3 Regression:** May indicate regression in foundation layers

### Next Actions

1. **Assign ownership:** Determine which work package will address these
2. **Root cause analysis:** Investigate configuration/year/path/logging failures
3. **Resolution:** Fix issues and verify Phase 2/3 regression suite passes
4. **Verification:** Re-run full backend suite before Phase 4 gate

### Notes

- WP-04A implementation is correct and ready for integration
- These failures are in foundation layers (config, logging) not data sources
- Full green test suite required before Phase 4 completion per execution plan

---

## Phase 1 Deferred Items (Carry Forward)

**Status:** ⚠️ OPEN - Required before deployment

### Clean Installation Test
- **Deferred from:** Phase 1 (26 November 2026)
- **Impact:** Required before deployment
- **Resolution:** Must be completed in Phase 11 or 12

### Before-First-Logon Timing
- **Deferred from:** Phase 1 (26 November 2026)
- **Impact:** Unproved timing behavior
- **Resolution:** Verify during deployment preparation

### Microsoft ACE Support Limitations
- **Deferred from:** Phase 1 (26 November 2026)
- **Decision:** Accepted as-is by owner
- **Impact:** Known limitation, documented
- **Notes:** Python ADO/ACE reader chosen despite documented limitations

**Reference:** docs/phase_1_evidence/PHASE_1_CLOSURE.md

---

## Update Protocol

Add new known issues with:
- Clear title and status
- Discovery date and context
- Impact assessment (blocking vs non-blocking)
- Assigned owner or "unassigned"
- Next actions

Remove resolved issues by moving to resolved section with resolution date.

---

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
