# Phase 7 Execution Plan: Supporting Modules (Client Services, Documents, Supervision)

**Version:** 1.0  
**Date:** 25 January 2027  
**Status:** Draft - Awaiting Owner Approval  
**Phase:** 7 of 12  
**Prepared by:** Claude Code

---

## Executive Summary

**Goal:** Implement three critical supporting modules that extend the dashboard beyond reporting: Client Services (search, details, untested lists, NS tracking, archived registry), Documents (browse, upload, delete), and Supervision (draft creation, collaborative editing, export).

**Current State:** Phases 2-6 complete and merged to master. All backend calculation services operational. All 5 core reports (Clinical KPIs, Logistics, Cross-Checks, SOH, Targets) functional with enhanced UI. Phase 7 builds NEW functional modules with their own data access, business logic, APIs, and screens.

**Scope:** 10 work packages across 3 major modules:
- **Module 1: Client Services** (4 work packages)
- **Module 2: Documents** (3 work packages)  
- **Module 3: Supervision** (3 work packages)

**Timeline Estimate:** 24-30 weeks (sequential module implementation, single developer)
- Client Services: 10-12 weeks (4 work packages)
- Documents: 7-9 weeks (3 work packages)
- Supervision: 7-9 weeks (3 work packages)

**Approach:** Sequential by module per Migration Roadmap guidance. Complete Client Services entirely, then Documents, then Supervision. Each module has integrated UAT before moving to the next.

**Key Deliverables:**
- Client search and details view (MIS data)
- Untested-client directory with filtering/CSV export
- NS (Needle/Syringe) summary and detail tracking
- Archived/inactive client registry
- Document browse, search, upload, and safe delete
- Supervision draft creation, collaborative commenting, issuing workflow
- Excel export and print for supervision reports

---

## Phase 7 Overview

### Goal Statement

Implement supporting modules that provide clinicians and administrators with essential non-reporting functionality: finding and viewing client information, managing documents, and creating supervision reports. Build on Phases 2-6's foundations while adding new data models, business logic, and user workflows.

### Dependencies (Prerequisites)

**Phase 2 - Shared Foundations:** ✅ COMPLETE
- Frontend build system (Vite + React + TypeScript + Tailwind)
- API error conventions and middleware
- Configuration and storage conventions

**Phase 3 - Identity and Access:** ✅ COMPLETE
- Authentication guards and session management
- Role-based permissions (admin/officer)
- Authorization framework for new endpoints

**Phase 4 - Data Access:** ✅ COMPLETE
- MIS/LMIS source loading
- Snapshot versioning and lifecycle
- Consistent dataset access patterns

**Phase 5 - Calculation Services:** ✅ COMPLETE
- Shared clinical rules and calculations
- Reusable service patterns
- API endpoint conventions

**Phase 6 - Enhanced UI and Reports:** ✅ COMPLETE (Merged 25 Jan 2027)
- All 5 core reports functional
- Export functionality (Excel/PDF)
- Print layouts and mobile responsive design
- UI component library established

**Additional Prerequisites:**
- Review of 02 (Existing System), 03 (Architecture), 07 (Interface Inventory), 08 (Findings)
- Clear understanding of retained vs. changed interface behaviors
- Decision on supervision storage format (database vs. file-based)

### Exclusions (Out of Scope for Phase 7)

The following are **explicitly excluded** and belong to later phases:
- Outreach and phone synchronization (Phase 8)
- Backup and recovery workflows (Phase 9)
- Installation and packaging (Phase 10)
- Training materials and deployment (Phase 11-12)
- Modifications to Phase 1-6 deliverables (unless critical bugs found)

### Current System State

**What Exists (From Phases 2-6):**
- ✅ Complete authentication and session management
- ✅ MIS/LMIS data loading and snapshot versioning
- ✅ 5 operational calculation services with 98 KPIs, logistics metrics, cross-checks, SOH, targets
- ✅ Full dashboard UI with enhanced reports, charts, export, print
- ✅ Mobile-responsive design
- ✅ Error handling and loading states
- ✅ Component library (Cards, Charts, Export Buttons, etc.)

**What's Missing (Phase 7 Scope):**
- ❌ Client search and individual client details view
- ❌ Untested-client directory and filtering
- ❌ NS (Needle/Syringe) summary and details
- ❌ Archived/inactive client registry
- ❌ Document management (browse, upload, delete)
- ❌ Supervision report creation and collaborative editing
- ❌ Supervision commenting and issuing workflow
- ❌ Supervision export to Excel and print

---

## Module 1: Client Services (WP-07A through WP-07D)

### Module Overview

**Goal:** Let authorized users find clients, view their information from MIS, track untested clients, monitor NS program participation, and access archived records.

**Timeline:** 10-12 weeks (4 work packages)

**Dependencies:**
- Phase 4's MIS data access patterns
- Phase 5's shared clinical rules
- Phase 3's authorization framework

### WP-07A: Client Search and Details

**Goal:** Implement client search functionality and individual client detail views showing all MIS-sourced information.

**Duration:** 3-4 weeks

**Technical Scope:**
- **Backend:**
  - New API endpoint: `GET /api/clients/search?q=<query>`
  - New API endpoint: `GET /api/clients/<client_id>`
  - Query logic against MIS tables (client demographics, visits, services, tests)
  - Proper indexing for search performance
  - Authorization guards (require authenticated user, respect role permissions)
  
- **Frontend:**
  - New route: `/clients`
  - Search interface (name, MIS ID, phone, village)
  - Results list with key identifiers
  - Client detail view (demographics, visit history, services received, test results)
  - Loading and error states
  - Mobile-responsive layout

**Deliverables:**
- Functional client search with <2 second response for typical queries
- Client details view showing complete MIS history
- Proper authorization (admin/officer access, no unauthorized data exposure)
- Unit and integration tests (backend search logic, API endpoints)
- UAT checklist for search accuracy and detail completeness

**Acceptance Criteria:**
- Search returns correct clients matching query
- Detail view displays all MIS-sourced data accurately
- Authorization enforced (401 for unauthenticated, 403 for unauthorized roles)
- Performance: Search <2s, Details <1s for typical dataset
- Mobile-responsive (readable on 375px viewport)

---

### WP-07B: Untested-Client Lists

**Goal:** Reproduce existing untested-client directory - clients with zero HIV tests recorded, with filtering and CSV export.

**Duration:** 2-3 weeks

**Technical Scope:**
- **Backend:**
  - New API endpoint: `GET /api/clients/untested?filters=<criteria>`
  - Query logic: Join clients with HIV test records, filter WHERE test_count = 0
  - Apply risk filters (age, gender, township) per 02/08 findings
  - Sort options (name, age, township, risk level)
  - CSV generation endpoint: `GET /api/clients/untested/export`
  - Authorization guards

- **Frontend:**
  - New route: `/clients/untested`
  - List view with filtering controls (age range, gender, township, risk level)
  - Sort controls (name, age, risk)
  - CSV download button
  - Pagination for large lists
  - Display: Client name, MIS ID, age, gender, township, risk indicators
  - Source-change consistency (reload when snapshot changes)

**Deliverables:**
- Functional untested-client list with filtering and sorting
- CSV export with all columns per 02 specification
- Proper handling of source changes (clear stale data on reload)
- Access control (read-only, authorized users only)
- Integration tests for query logic and filter combinations
- UAT checklist for selection rules and CSV contents

**Acceptance Criteria:**
- List shows only clients with zero HIV tests
- Filters and sort work correctly
- CSV contains all required columns with accurate data
- Source reload clears old results
- Performance: List load <3s for 1000 clients
- Authorization enforced

---

### WP-07C: NS Summary and Details

**Goal:** Implement NS (Needle/Syringe) program summary and individual client NS details showing distribution history and risk assessment.

**Duration:** 3-4 weeks

**Technical Scope:**
- **Backend:**
  - New API endpoint: `GET /api/clients/ns/summary` (aggregate NS stats)
  - New API endpoint: `GET /api/clients/<client_id>/ns` (individual NS history)
  - Query logic against MIS NS distribution tables
  - Risk calculation (frequency, quantity, consistency patterns)
  - Authorization guards

- **Frontend:**
  - New route: `/clients/ns`
  - Summary dashboard (total participants, distributions this period, risk categories)
  - Charts: Distribution trends, risk category breakdown
  - Searchable participant list
  - Individual NS detail view (distribution history, risk indicators, referrals)
  - Mobile-responsive

**Deliverables:**
- NS summary dashboard with aggregate statistics
- Individual NS detail view with complete distribution history
- Risk assessment logic per program guidelines
- Charts visualizing trends and categories
- Authorization and error handling
- Integration tests for NS query logic and risk calculations
- UAT checklist for data accuracy and risk categorization

**Acceptance Criteria:**
- Summary shows accurate aggregate NS statistics
- Detail view displays complete distribution history for client
- Risk assessment matches program guidelines
- Charts render correctly with real data
- Performance: Summary <2s, Details <1s
- Authorization enforced

---

### WP-07D: Archived/Inactive Registry

**Goal:** Implement archived and inactive client registry for viewing historical records of clients no longer active in the program.

**Duration:** 2-3 weeks

**Technical Scope:**
- **Backend:**
  - New API endpoint: `GET /api/clients/archived?status=<active|inactive|archived>`
  - Query logic: Filter clients by status flags in MIS
  - Reason tracking (died, moved, dropped out, completed treatment)
  - Date filters (archived in period, inactive since date)
  - Read-only access (no editing archived records)
  - Authorization guards

- **Frontend:**
  - New route: `/clients/archived`
  - List view with status filters (archived, inactive)
  - Reason display (why archived/inactive)
  - Date range filters
  - Search within archived (name, MIS ID)
  - View archived client details (read-only, historical snapshot)
  - Mobile-responsive

**Deliverables:**
- Archived/inactive client registry with filtering
- Read-only access to historical records
- Reason and date tracking
- Search functionality within archived records
- Authorization (view-only, no modifications)
- Integration tests for status filtering and historical data integrity
- UAT checklist for archive accuracy and reason tracking

**Acceptance Criteria:**
- Registry shows only archived/inactive clients based on status filter
- Reason and dates displayed accurately
- Read-only enforcement (no edit/delete operations)
- Search works within archived records
- Performance: List load <3s for 5000 archived clients
- Authorization enforced

---

### Module 1 Completion Conditions

**Client Services Module is complete when:**
1. All 4 parts (Search, Untested, NS, Archived) are functional with data
2. Authorization is enforced for all endpoints
3. Integration tests pass for all query logic and business rules
4. UAT checklists completed for each part showing accurate data and proper behavior
5. Performance meets requirements (<3s for lists, <1s for details)
6. Mobile-responsive design verified on 375px and 768px viewports
7. No critical bugs blocking clinician workflows
8. Owner acceptance received for Client Services module

---

## Module 2: Documents (WP-07E through WP-07G)

### Module Overview

**Goal:** Provide secure document management allowing authorized users to browse, search, upload, and safely delete documents associated with the program.

**Timeline:** 7-9 weeks (3 work packages)

**Dependencies:**
- Phase 2's storage conventions
- Phase 3's authorization framework
- Decision on storage backend (file system vs. cloud storage)
- Decision on document metadata schema

**High-Level Scope:**
- Browse documents by category, date, uploader
- Search documents by filename, tags, content (if OCR available)
- Upload documents with metadata (category, tags, description)
- Safe delete with audit trail and confirmation
- Access control (role-based permissions for view/upload/delete)

### WP-07E: Browse, Search, and Download

**Duration:** 3 weeks

**Scope:**
- Document listing API with filtering (category, date range, uploader)
- Search functionality (filename, metadata)
- Download endpoint with authorization
- Frontend browse interface with filters
- Preview support for common formats (PDF, images)
- Mobile-responsive document list

---

### WP-07F: Upload Documents

**Duration:** 2-3 weeks

**Scope:**
- Multipart file upload API endpoint
- Metadata capture (category, tags, description)
- File validation (type, size limits)
- Virus scanning (if required)
- Upload progress indication
- Frontend upload form with drag-drop
- Error handling for failed uploads

---

### WP-07G: Delete Documents Safely

**Duration:** 2-3 weeks

**Scope:**
- Soft delete with audit trail
- Confirmation dialog with reason
- Restore capability (admin only)
- Authorization (delete permission required)
- Frontend delete UI with safeguards
- Audit log of deletions

---

### Module 2 Completion Conditions

**Documents Module is complete when:**
1. All 3 parts (Browse, Upload, Delete) are functional
2. Authorization enforced (role-based permissions)
3. File validation and security measures implemented
4. Audit trail for all operations
5. Integration tests pass
6. UAT checklist completed
7. No critical security vulnerabilities
8. Owner acceptance received

---

## Module 3: Supervision (WP-07H through WP-07J)

### Module Overview

**Goal:** Implement supervision report creation, collaborative editing with comments, and export functionality to support supervisor-supervisee workflows.

**Timeline:** 7-9 weeks (3 work packages)

**Dependencies:**
- Phase 2's storage conventions
- Phase 3's authorization framework
- Decision on storage format (database records vs. structured files)
- Supervision report schema definition

**High-Level Scope:**
- Create supervision draft with visit details
- Reopen existing drafts for editing
- Add comments and collaborative notes
- Save drafts in progress
- Issue final supervision reports
- Excel export of supervision data
- Print-friendly supervision report format

### WP-07H: Create and Reopen Draft

**Duration:** 3 weeks

**Scope:**
- API endpoint: Create supervision draft
- API endpoint: Get draft by ID
- API endpoint: Update draft
- Frontend form for supervision details (supervisor, supervisee, date, facility, topics)
- Save draft functionality
- Reopen draft for continued editing
- Authorization (supervisor role required)

---

### WP-07I: Comments, Saving, and Issuing

**Duration:** 2-3 weeks

**Scope:**
- Commenting system (add, edit, delete comments)
- Real-time or near-real-time comment display
- Save draft with all changes
- Issue workflow (mark report as final, lock editing)
- Notification to supervisee (if implemented)
- Authorization (issue permission for supervisors only)

---

### WP-07J: Excel Export and Printing

**Duration:** 2-3 weeks

**Scope:**
- Excel export of supervision reports
- Print-friendly layout (similar to Phase 6 print functionality)
- Include all report details, comments, signatures
- Authorization (view permission required)
- Download as XLSX or PDF

---

### Module 3 Completion Conditions

**Supervision Module is complete when:**
1. All 3 parts (Draft, Comments, Export) are functional
2. Authorization enforced
3. Draft and issued report states properly managed
4. Comments system works reliably
5. Export formats (Excel, PDF) contain all required data
6. Integration tests pass
7. UAT checklist completed
8. Owner acceptance received

---

## Phase 7 Overall Completion Conditions

**Phase 7 is complete when:**

1. **All Three Modules Complete:**
   - ✅ Client Services (WP-07A through WP-07D) - Owner accepted
   - ✅ Documents (WP-07E through WP-07G) - Owner accepted
   - ✅ Supervision (WP-07H through WP-07J) - Owner accepted

2. **Quality Gates Passed:**
   - All integration tests passing for new modules
   - UAT checklists completed for all 10 work packages
   - No P0 or P1 bugs blocking workflows
   - Performance requirements met for all APIs and screens

3. **Documentation Complete:**
   - API documentation for all new endpoints
   - User guide sections for Client Services, Documents, Supervision
   - Integration test documentation
   - UAT reports for each module

4. **Owner Acceptance:**
   - Owner has reviewed and accepted all three modules
   - Owner confirms Phase 7 meets requirements
   - Ready to proceed to Phase 8

---

## Execution Approach

### DECISION POINT: Sequential vs. Parallel Execution

The three modules have **NO blocking dependencies between them**. All depend only on completed Phases 2-6, and they work in separate code areas with no file conflicts. This enables parallel development.

**Owner Decision Required:** Choose execution approach based on coordination capacity and UAT preference.

---

### Option 1: Aggressive Parallel (FASTEST) ⚡

**Timeline: 10-12 weeks total (60-65% faster than sequential)**

**Approach:**
- Launch all 10 work packages simultaneously using multiple sessions/agents
- Client Services sets critical path (longest module at 10-12 weeks)
- Documents and Supervision complete earlier but wait for Client Services

**Week 1-2: Launch ALL Part 1s**
- Session 1: WP-07A Client Search/Details (3-4 weeks)
- Session 2: WP-07E Documents Browse/Search (3 weeks)  
- Session 3: WP-07H Supervision Draft Creation (3 weeks)

**Week 1-4: Launch ALL Part 2-4s**
- Session 4: WP-07B Untested Lists (2-3 weeks)
- Session 5: WP-07C NS Summary (3-4 weeks)
- Session 6: WP-07D Archived Registry (2-3 weeks)
- Session 7: WP-07F Documents Upload (2-3 weeks)
- Session 8: WP-07G Documents Delete (2-3 weeks)
- Session 9: WP-07I Supervision Comments (2-3 weeks)
- Session 10: WP-07J Supervision Export (2-3 weeks)

**Week 10-12: Integration**
- Cross-module integration testing
- Full system regression
- One massive integrated UAT (all 10 work packages together)

**Pros:**
- ✅ Maximum speed: 60-65% time savings (19 weeks saved)
- ✅ All modules complete together
- ✅ Technically feasible (no blocking dependencies)

**Cons:**
- ❌ Highest coordination overhead (10 parallel sessions)
- ❌ Complex integration (10 feature branches merging)
- ❌ One massive UAT session (high cognitive load for owner)
- ❌ Higher risk of integration issues discovered late

---

### Option 2: Moderate Parallel (RECOMMENDED) ⭐

**Timeline: 12-15 weeks total (45-55% faster than sequential)**

**Approach:**
- Staggered launch: "Part 1" of each module first to establish patterns
- Remaining parts launch once contracts/patterns clear
- Balances speed with manageability

**Week 1-2: Establish Module Foundations**
- Session 1: WP-07A Client Search/Details (3-4 weeks) - Establishes client data contracts
- Session 2: WP-07E Documents Browse/Search (3 weeks) - Establishes document storage patterns
- Session 3: WP-07H Supervision Draft Creation (3 weeks) - Establishes supervision schema

**Week 3-5: Launch Remaining Parts**
- Session 4: WP-07B Untested Lists (2-3 weeks) - Uses WP-07A's client contracts
- Session 5: WP-07C NS Summary (3-4 weeks) - Uses WP-07A's client contracts
- Session 6: WP-07D Archived Registry (2-3 weeks) - Uses WP-07A's client contracts
- Session 7: WP-07F Documents Upload (2-3 weeks) - Uses WP-07E's storage patterns
- Session 8: WP-07G Documents Delete (2-3 weeks) - Uses WP-07E's storage patterns
- Session 9: WP-07I Supervision Comments (2-3 weeks) - Uses WP-07H's schema
- Session 10: WP-07J Supervision Export (2-3 weeks) - Uses WP-07H's schema

**Week 12-15: Integration**
- Cross-module integration testing
- Full system regression
- One integrated UAT with clear module boundaries

**Pros:**
- ✅ 50-55% time savings (13-16 weeks saved)
- ✅ Manageable coordination (3 initial sessions, then 7 more)
- ✅ Each module's Part 1 establishes patterns for subsequent parts
- ✅ Lower risk than aggressive parallel

**Cons:**
- ❌ Still requires coordinating 10 parallel sessions
- ❌ One integrated UAT (but module boundaries clearer)
- ❌ 2-3 weeks slower than aggressive approach

---

### Option 3: Two-Track Parallel (BALANCED)

**Timeline: 15-18 weeks total (35-45% faster than sequential)**

**Approach:**
- Run two modules in parallel, then third sequential
- Lower coordination overhead than full parallel

**Week 1-9: Track 1 + Track 2 in Parallel**
- **Track 1 - Client Services (10-12 weeks):**
  - Session 1: WP-07A Client Search/Details (3-4 weeks)
  - Session 2: WP-07B Untested Lists (2-3 weeks)
  - Session 3: WP-07C NS Summary (3-4 weeks)
  - Session 4: WP-07D Archived Registry (2-3 weeks)
  
- **Track 2 - Documents (7-9 weeks):**
  - Session 5: WP-07E Browse/Search/Download (3 weeks)
  - Session 6: WP-07F Upload (2-3 weeks)
  - Session 7: WP-07G Delete (2-3 weeks)

**Week 10-18: Track 3 Sequential**
- **Track 3 - Supervision (7-9 weeks):**
  - Session 8: WP-07H Create/Reopen Draft (3 weeks)
  - Session 9: WP-07I Comments/Saving/Issuing (2-3 weeks)
  - Session 10: WP-07J Excel Export/Print (2-3 weeks)

**Week 18: Final Integration**
- Cross-module integration testing
- Two UAT sessions: (1) Client Services + Documents, (2) Supervision + Integration

**Pros:**
- ✅ 35-45% time savings (10-13 weeks saved)
- ✅ Lower coordination overhead (max 7 parallel sessions)
- ✅ Two smaller UAT sessions instead of one massive session
- ✅ Supervision can learn from Client Services/Documents patterns

**Cons:**
- ❌ Slower than aggressive or moderate parallel
- ❌ Supervision waits for other modules (not technically necessary)

---

### Option 4: Sequential (ORIGINAL PLAN)

**Timeline: 25-31 weeks total (baseline)**

**Approach:**
- Complete each module entirely before starting next
- Lowest coordination overhead, highest predictability

**Week 1-12: Client Services**
**Week 13-21: Documents**  
**Week 22-31: Supervision**

**Pros:**
- ✅ Lowest coordination overhead (one work package at a time)
- ✅ Three separate module UATs (lower cognitive load per session)
- ✅ Each module learns from previous module's patterns
- ✅ Most predictable timeline

**Cons:**
- ❌ Slowest approach (baseline, no time savings)
- ❌ 60% longer than aggressive parallel
- ❌ Underutilizes development capacity

---

### Execution Comparison Table

| Approach | Timeline | Sessions | UAT Style | Time Savings | Coordination | Risk |
|----------|----------|----------|-----------|--------------|--------------|------|
| **Aggressive Parallel** | 10-12 weeks | 10 parallel | 1 massive | 60-65% | High | Medium |
| **Moderate Parallel** ⭐ | 12-15 weeks | 3→7 staggered | 1 integrated | 45-55% | Medium | Low-Med |
| **Two-Track Parallel** | 15-18 weeks | 7 parallel | 2 smaller | 35-45% | Low-Med | Low |
| **Sequential** | 25-31 weeks | 1 at a time | 3 separate | 0% (baseline) | Lowest | Lowest |

---

### Recommended Approach: Moderate Parallel ⭐

**Why:**
- Balances speed (50% faster) with manageability
- Part 1s establish patterns before launching remaining parts
- Proven similar to Phase 6's parallel work package approach
- One integrated UAT but with clear module structure
- 13-16 weeks saved vs. sequential

**Owner Decision Needed:**
1. **Which approach do you prefer?** (Aggressive / Moderate / Two-Track / Sequential)
2. **Are you willing to do one integrated UAT** reviewing all 10 work packages together?
3. **Maximum parallel sessions you're comfortable with?** (3? 7? 10?)

### Branch Strategy (Parallel Execution)

**For Moderate/Aggressive Parallel Approaches:**

```
master
  └─ phase-07/integration (long-lived integration branch)
       ├─ phase-07/client-services/wp-07a (Session 1: Client Search)
       ├─ phase-07/client-services/wp-07b (Session 2: Untested Lists)
       ├─ phase-07/client-services/wp-07c (Session 3: NS Summary)
       ├─ phase-07/client-services/wp-07d (Session 4: Archived Registry)
       ├─ phase-07/documents/wp-07e (Session 5: Browse/Search/Download)
       ├─ phase-07/documents/wp-07f (Session 6: Upload)
       ├─ phase-07/documents/wp-07g (Session 7: Delete)
       ├─ phase-07/supervision/wp-07h (Session 8: Create/Reopen Draft)
       ├─ phase-07/supervision/wp-07i (Session 9: Comments/Saving/Issuing)
       └─ phase-07/supervision/wp-07j (Session 10: Export/Print)
```

**Code Separation to Prevent Conflicts:**
- **Client Services:** `backend/app/services/clients/`, `backend/app/api/clients.py`, `frontend/src/components/clients/`, routes `/api/clients/*`
- **Documents:** `backend/app/services/documents/`, `backend/app/api/documents.py`, `frontend/src/components/documents/`, routes `/api/repository/*`
- **Supervision:** `backend/app/services/supervision/`, `backend/app/api/supervision.py`, `frontend/src/components/supervision/`, routes `/api/supervision-reviews/*`

**Merge Pattern:**
- Each session merges to `phase-07/integration` as work completes
- Integration branch continuously integrates all modules
- Final merge: `phase-07/integration` → `master` after all UAT passes

**Conflict Mitigation:**
- Clear ownership boundaries in each session's brief
- Shared utilities (if needed) established in Week 1
- Weekly sync to identify and resolve conflicts early

### Testing Strategy

- Unit tests for all new backend logic
- Integration tests for all new API endpoints
- Frontend component tests for new UI
- End-to-end tests for critical user workflows
- UAT checklists for each work package
- Regression testing before merging to master

---

## Risk Assessment

### High Risks

1. **Scope Creep**
   - Risk: Phase 7 is massive (3 modules, 10 work packages)
   - Mitigation: Strict adherence to defined scope, defer enhancements to Phase 8+

2. **Performance Issues**
   - Risk: Client search and document queries may be slow with large datasets
   - Mitigation: Database indexing strategy, query optimization, performance testing

3. **Parallel Coordination Overhead (If Parallel Approach Chosen)**
   - Risk: Managing 7-10 simultaneous sessions may overwhelm coordination capacity
   - Mitigation: Clear ownership boundaries, staggered launches, weekly sync meetings, automated merge conflict detection

4. **Integration Complexity (If Parallel Approach Chosen)**
   - Risk: 10 feature branches merging to one integration branch may cause conflicts
   - Risk: Late discovery of integration issues between modules
   - Mitigation: Separate code boundaries (different services/routes), continuous integration to phase-07/integration, integration tests run on every merge

### Medium Risks

1. **Storage Backend Decisions**
   - Risk: Unclear whether documents/supervision use file system or database
   - Mitigation: Decide in first week of relevant module, prototype if needed

2. **Legacy System Interface Matching**
   - Risk: Need to review 02/07/08 to understand expected behaviors
   - Mitigation: Allocate time for document review before each module

3. **Timeline Uncertainty**
   - Risk: Sequential 25-31 week estimate could slip; Parallel 10-15 week estimate has less buffer
   - Mitigation: Weekly progress updates, adjust plan if delays occur, prioritize critical paths

4. **UAT Cognitive Load (If Parallel Approach Chosen)**
   - Risk: Reviewing 10 work packages in one integrated UAT is high cognitive load
   - Mitigation: Provide clear module boundaries, staged UAT (test each module's features separately within integrated session), comprehensive UAT checklists

---

## Success Criteria

**Phase 7 is successful if:**

1. ✅ All three modules (Client Services, Documents, Supervision) are fully functional
2. ✅ Clinicians and administrators can perform essential non-reporting workflows
3. ✅ All integration and UAT tests pass
4. ✅ Performance meets requirements (search/details <3s, documents upload <10s)
5. ✅ Authorization properly enforced for all new endpoints
6. ✅ Mobile-responsive design works on 375px+ viewports
7. ✅ Owner acceptance received for Phase 7
8. ✅ Ready to proceed to Phase 8 (Outreach and Phone Sync)

---

## Owner Approval

**Next Steps:**

1. **Review this execution plan**
2. **Approve or request modifications**
3. **Confirm priority: Start with Client Services Module as planned?**
4. **Authorize creation of `phase-07/integration` branch to begin work**

**Upon approval:**
- Create phase-07/integration branch
- Begin WP-07A: Client Search and Details
- Weekly progress updates in PROGRESS.md

---

**Prepared by:** Claude Code  
**Date:** 25 January 2027  
**Version:** 1.0 - Draft awaiting owner approval
