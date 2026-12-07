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

### Sequential Module Implementation

Per Migration Roadmap guidance: "Plan one module at a time: Client Services first, then Documents, then Supervision."

**Execution Order:**

1. **Sprint 1-5: Client Services Module** (10-12 weeks)
   - WP-07A: Client Search and Details (3-4 weeks)
   - WP-07B: Untested-Client Lists (2-3 weeks)
   - WP-07C: NS Summary and Details (3-4 weeks)
   - WP-07D: Archived/Inactive Registry (2-3 weeks)
   - Client Services UAT and fixes (1 week)

2. **Sprint 6-9: Documents Module** (7-9 weeks)
   - WP-07E: Browse, Search, Download (3 weeks)
   - WP-07F: Upload Documents (2-3 weeks)
   - WP-07G: Delete Safely (2-3 weeks)
   - Documents UAT and fixes (1 week)

3. **Sprint 10-13: Supervision Module** (7-9 weeks)
   - WP-07H: Create and Reopen Draft (3 weeks)
   - WP-07I: Comments, Saving, Issuing (2-3 weeks)
   - WP-07J: Excel Export and Printing (2-3 weeks)
   - Supervision UAT and fixes (1 week)

4. **Final Phase 7 Integration and UAT** (1 week)
   - Cross-module integration testing
   - Full system regression testing
   - Owner final acceptance

**Total Timeline: 25-31 weeks**

### Branch Strategy

- **Integration branch:** `phase-07/integration` (long-lived)
- **Feature branches:** 
  - `phase-07/claude/wp-07a` (Client Search)
  - `phase-07/claude/wp-07b` (Untested Lists)
  - ... and so on for each work package
- **Merge pattern:** Feature branches → phase-07/integration → (at phase end) → master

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

3. **Data Model Complexity**
   - Risk: Client, document, and supervision data models are complex
   - Mitigation: Thorough schema design upfront, early prototyping, review with owner

4. **Authorization Complexity**
   - Risk: Fine-grained permissions for different roles and operations
   - Mitigation: Reuse Phase 3's authorization framework, clearly document permission matrix

### Medium Risks

1. **Storage Backend Decisions**
   - Risk: Unclear whether documents/supervision use file system or database
   - Mitigation: Decide in first week of relevant module, prototype if needed

2. **Legacy System Interface Matching**
   - Risk: Need to review 02/07/08 to understand expected behaviors
   - Mitigation: Allocate time for document review before each module

3. **Timeline Uncertainty**
   - Risk: 25-31 week estimate is substantial, could slip
   - Mitigation: Weekly progress updates, adjust plan if delays occur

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
