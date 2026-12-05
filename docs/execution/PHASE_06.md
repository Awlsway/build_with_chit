# Phase 6 Execution Plan: Core Interface and Reports

**Version:** 1.0  
**Date:** 5 December 2026  
**Status:** Draft - Awaiting Owner Approval  
**Phase:** 6 of 12  
**Prepared by:** Claude Code

---

## Executive Summary

**Goal:** Complete the core dashboard interface and reports, making Phase 5's calculation services fully usable through enhanced React frontend views, reporting controls, and export functionality.

**Current State:** Phase 5 complete with all backend calculation services operational. Substantial frontend foundation exists (630-line React application with 4 functional tabs). Phase 6 will enhance this foundation through **sequential execution with smart batching** - extracting components first, then building enhancements in logical groups.

**Scope:** 9 work packages covering reporting-year setup with component extraction, enhanced visualizations, print layouts, export functionality, mobile optimization, and UAT.

**Timeline Estimate:** 12-14 weeks (12 weeks development + UAT/fixes, single developer sequential execution with smart batching)

**Key Deliverables:**
- Reporting-year setup control with persistence
- Enhanced clinical, logistics, cross-checks, and targets views with charts
- Print-friendly layouts for all 4 core reports
- Excel/PDF export functionality
- Mobile-responsive implementation
- Complete UAT documentation

---

## Phase 6 Overview

### Goal Statement

Make Phase 5's calculation results fully usable through the retained core dashboard screens, reports and exports. Build on Phase 2's frontend shell and conventions, Phase 3's access controls, Phase 4's source/cutoff controls, and Phase 5's calculation services.

### Dependencies (Prerequisites Met)

**Phase 2 - Shared Foundations:** ✅
- Frontend build system (Vite + React + TypeScript + Tailwind)
- API error conventions
- Configuration mechanism

**Phase 3 - Identity and Access:** ✅
- Authentication guards
- Role-based permissions (admin/officer)
- Session management

**Phase 4 - Data Access:** ✅
- Source loading mechanism
- Snapshot versioning
- Status API endpoint

**Phase 5 - Calculation Services:** ✅
- GET /api/data (98 clinical KPIs)
- GET /api/lmis-data (logistics pipeline)
- GET /api/audit-print-data (60 cross-check rules)
- GET /api/soh-print-data (stock on hand)
- GET /api/data-sources/status (cutoff metadata)
- Automatic cutoff detection

### Exclusions (Out of Scope for Phase 6)

The following are **explicitly excluded** and belong to later phases:
- Client search and registration (Phase 7)
- Document management (Phase 7)
- Supervision workflows (Phase 7)
- Outreach and phone sync (Phase 8)
- Backup and recovery (Phase 9)
- Installation packaging (Phase 10)

### Current Frontend State

**What Exists (From Phase 5):**
- ✅ Login/authentication UI
- ✅ Source status display
- ✅ 4-tab navigation (Clinical, Logistics, Cross-Checks, SOH)
- ✅ Clinical KPIs table (98 indicators with targets/achievement)
- ✅ Logistics dashboard (items, alerts, summary cards)
- ✅ Cross-checks table (60 rules with status)
- ✅ SOH report tables (essential/non-essential items)
- ✅ Auto-refresh mechanism (snapshot version polling)
- ✅ Period selector (annual/jan-jun/jul-dec)
- ✅ Responsive Tailwind CSS styling
- ✅ Error handling and loading states

**What's Missing (Phase 6 Scope):**
- ❌ Reporting-year setup control (currently hardcoded to 2026)
- ❌ Charts and visualizations (currently only tables/cards)
- ❌ KPI breakdown detail views (data available but not displayed)
- ❌ Print layouts for reports
- ❌ Export functionality (Excel/PDF downloads)
- ❌ Targets/Mx-ID dedicated comparison view
- ❌ Cutoff date display in UI
- ❌ Mobile optimization (hide Performance Overview on mobile)
- ❌ Advanced filters and search

---

## Work Package Breakdown

### WP-06A: Reporting-Year Setup Control + Component Extraction

**Goal:** Implement user-configurable reporting year AND extract components from monolithic main.tsx to enable clean parallel work in future phases and improve maintainability.

**Current State:** Reporting year is hardcoded to 2026. All functionality exists in 630-line monolithic main.tsx file.

**Deliverables:**

**Part 1: Reporting-Year Setup (Original Scope)**
1. Year selector UI component (dropdown or input)
2. Persistence mechanism (localStorage with backend sync option)
3. Integration with all 4 API endpoints (pass `year` parameter)
4. Permission enforcement (admin can change, officer read-only)
5. Visual indicator showing current reporting year
6. Validation (reasonable year range: 2020-2030)

**Part 2: Component Extraction (Enhanced Scope)**
7. Extract tab components from main.tsx:
   - `components/reports/ClinicalReport.tsx` (Clinical KPI tab)
   - `components/reports/LogisticsReport.tsx` (Logistics tab)
   - `components/reports/CrossChecksReport.tsx` (Cross-checks tab)
   - `components/reports/SohReport.tsx` (SOH report tab)
8. Extract UI components:
   - `components/ui/SourceStatusCard.tsx` (data source status)
   - `components/layout/Tabs.tsx` (tab navigation)
9. Create shared component library skeletons:
   - `components/charts/PieChart.tsx` (skeleton for WP-06B)
   - `components/charts/BarChart.tsx` (skeleton for WP-06B)
   - `components/charts/ProgressBar.tsx` (skeleton for WP-06B)
   - `components/ui/Card.tsx` (reusable card container)
10. Create TypeScript types file: `types.ts` (move type definitions)
11. Establish style contracts (color palette, spacing tokens in style.css)
12. Update main.tsx to import and compose extracted components
13. Verify extracted components work identically to original

**Acceptance Criteria:**
- AC-1: Admin user can select reporting year from UI control
- AC-2: Selected year persists across browser sessions
- AC-3: All API calls use selected year (not hardcoded 2026)
- AC-4: Officer users see year but cannot change it
- AC-5: Invalid years rejected with clear error message
- AC-6: Year change triggers data refresh
- AC-7: All 4 tab components extracted and working identically
- AC-8: main.tsx reduced from 630 lines to <200 lines
- AC-9: Component library structure established
- AC-10: No regression in functionality after extraction

**Technical Approach:**

**Part 1: Reporting-Year Implementation**
- React Context or custom hook for year state
- LocalStorage for persistence
- Validate year server-side in API endpoints
- Display year in header/status bar
- Permission check using Phase 3 auth

**Part 2: Component Extraction Strategy**
- Create new directory structure: `components/reports/`, `components/ui/`, `components/layout/`, `components/charts/`
- Extract one component at a time, test immediately
- Use TypeScript interfaces to maintain type safety
- Preserve existing functionality exactly (no behavior changes)
- Move inline components to separate files
- Update imports in main.tsx
- Extract shared types to types.ts
- Run full regression test suite after extraction

**Testing:**
- Unit tests for year selector component
- Integration tests for API calls with different years
- Permission tests (admin vs officer)
- Persistence tests (reload page, year persists)
- **Regression tests for extracted components** (ensure identical behavior)
- **Visual tests** (UI unchanged after extraction)
- **Performance tests** (no performance degradation)

**Branch:** `phase-06/claude/wp-06a`

**Estimate:** 1.5 weeks (1 week original scope + 0.5 week component extraction)

---

### WP-06B: Enhanced Clinical KPIs View

**Goal:** Add visualizations, breakdown details, and target comparisons to clinical KPIs display.

**Current State:** Clinical tab shows 98 KPIs in a table with summary cards for key indicators.

**Deliverables:**
1. Chart library integration (Recharts recommended)
2. KPI breakdown visualizations:
   - Gender breakdown (pie/bar chart)
   - Age group breakdown (bar chart)
   - Service point breakdown (bar chart)
   - Risk group breakdown (pie chart)
3. Expandable row details showing breakdowns
4. Target vs achievement visual indicators (progress bars)
5. Period comparison charts (annual vs semester)
6. Key KPI trends (if historical data available)

**Acceptance Criteria:**
- AC-1: Each KPI row expandable to show breakdown details
- AC-2: Breakdowns visualized with charts (not just numbers)
- AC-3: Target achievement shown as progress bar
- AC-4: Charts responsive and readable on desktop/tablet
- AC-5: Performance acceptable with all 98 KPIs loaded
- AC-6: Empty/null breakdowns handled gracefully

**Technical Approach:**
- Install Recharts library (`npm install recharts`)
- Create reusable chart components (PieChart, BarChart, ProgressBar)
- Use accordion/expandable rows pattern
- Memoize chart components for performance
- Handle null/zero values in breakdowns

**Dependencies:**
- Phase 5 API provides breakdown data in correct format

**Testing:**
- Visual regression tests for charts
- Interaction tests (expand/collapse rows)
- Performance tests (render time for 98 KPIs)
- Empty state tests

**Branch:** `phase-06/claude/wp-06b`

**Estimate:** 2 weeks

---

### WP-06C: Enhanced Logistics Dashboard

**Goal:** Add charts, trends, and better alert visualization to logistics dashboard.

**Current State:** Logistics tab shows items table, alerts list, and summary cards.

**Deliverables:**
1. Stock level visualizations:
   - Combined SOH bar chart (top 20 items)
   - MOS distribution chart
   - Critical stock items highlighted
2. Alert prioritization:
   - Sort by severity
   - Visual indicators (red/yellow/green)
   - Expandable alert details
3. Consumption trend charts (if historical data available)
4. Expiry timeline visualization (items expiring soon)
5. Filter controls:
   - By status (critical/warning/adequate)
   - By item type/category
   - Search by description

**Acceptance Criteria:**
- AC-1: Stock levels visualized with charts
- AC-2: Alerts sorted by severity with visual indicators
- AC-3: Filters functional and update table in real-time
- AC-4: Expiry timeline shows items expiring within 3/6/12 months
- AC-5: Charts update when data refreshes
- AC-6: Performance acceptable with 100+ items

**Technical Approach:**
- Reuse chart components from WP-06B
- Implement filtering logic client-side
- Create timeline component for expiry visualization
- Use color coding for status (red=critical, yellow=warning, green=adequate)

**Dependencies:**
- Phase 5 API provides complete logistics data

**Testing:**
- Chart rendering tests
- Filter logic tests
- Performance tests with large datasets
- Visual tests for severity indicators

**Branch:** `phase-06/claude/wp-06c`

**Estimate:** 1.5 weeks

---

### WP-06D: Enhanced Cross-Checks & SOH Views

**Goal:** Add expandable failure details, filtering, and trend analysis to cross-checks and SOH views.

**Current State:** Cross-checks shows 60 rules in table. SOH shows items in separate essential/non-essential tables.

**Deliverables:**

**Cross-Checks Enhancements:**
1. Expandable rows showing failure details and clues
2. Category filter (MIS-LMIS reconciliation types)
3. Status filter (passed/failed)
4. Failure count visualization (bar chart)
5. Summary dashboard (passed/failed/total failures)

**SOH Report Enhancements:**
1. Lot details expandable view
2. Expiry severity indicators
3. Combined vs separate store comparison
4. Filter by essential/non-essential
5. Search by item description or ID

**Acceptance Criteria:**
- AC-1: Cross-check rows expandable to show failure clues
- AC-2: Category and status filters functional
- AC-3: Failure visualization clear and actionable
- AC-4: SOH lot details accessible and readable
- AC-5: Expiry severity color-coded (red/yellow/green)
- AC-6: Filters and search update tables in real-time

**Technical Approach:**
- Expandable row component (reusable)
- Client-side filtering and search
- Color-coding for severity levels
- Memoization for performance

**Dependencies:**
- Phase 5 APIs provide failure details and lot information

**Testing:**
- Expand/collapse interaction tests
- Filter logic tests
- Search functionality tests
- Lot detail display tests

**Branch:** `phase-06/claude/wp-06d`

**Estimate:** 1 week

---

### WP-06E: Targets/Mx-ID Dedicated View

**Goal:** Create dedicated view for target comparisons and Mx-ID specific metrics.

**Current State:** Targets are shown in clinical KPIs table but no dedicated comparison view exists.

**Deliverables:**
1. New "Targets" tab in navigation
2. Target vs achievement comparison table
3. Visual progress indicators for each target
4. Mx-ID specific metrics display
5. Remaining-to-target calculations highlighted
6. Status indicators (above/below/on-target)
7. Sortable by achievement percentage

**Acceptance Criteria:**
- AC-1: Targets tab accessible from main navigation
- AC-2: All KPIs with targets displayed in comparison view
- AC-3: Progress bars show achievement visually
- AC-4: Remaining-to-target calculated and displayed
- AC-5: Status color-coded (green=above, yellow=on, red=below)
- AC-6: Sortable by multiple columns

**Technical Approach:**
- Extract target data from clinical KPIs response
- Create dedicated Target comparison component
- Reuse progress bar components
- Implement client-side sorting
- Calculate status based on achievement percentage

**Dependencies:**
- Phase 5 API includes target data in clinical response

**Testing:**
- Target calculation tests
- Status determination tests
- Sorting functionality tests
- Visual rendering tests

**Branch:** `phase-06/claude/wp-06e`

**Estimate:** 1 week

---

### WP-06F: Print Layouts & Reports

**Goal:** Create print-friendly layouts for all 4 core reports with proper styling.

**Current State:** Current views are screen-optimized, not print-optimized.

**Deliverables:**
1. Print CSS for all 4 core reports:
   - Clinical audit report
   - LMIS SOH report
   - Cross-checks report
   - Targets/Mx-ID report
2. Print preview functionality (browser native)
3. Page break handling for multi-page reports
4. Header/footer with report metadata (date, year, snapshot version)
5. Print buttons on each tab
6. Landscape/portrait orientation as appropriate

**Acceptance Criteria:**
- AC-1: Print layouts readable and professional
- AC-2: Page breaks positioned appropriately
- AC-3: Headers and footers on each page
- AC-4: Tables don't break mid-row
- AC-5: Print button triggers browser print dialog
- AC-6: Print preview shows correct layout

**Technical Approach:**
- CSS media queries for `@media print`
- Hide navigation and non-essential UI in print
- Use `page-break-inside: avoid` for table rows
- Create printable header/footer components
- Test in Chrome, Firefox, Edge

**Dependencies:**
- None (uses existing data display components)

**Testing:**
- Visual print preview tests
- Multi-page report tests
- Cross-browser print tests
- Header/footer display tests

**Branch:** `phase-06/claude/wp-06f`

**Estimate:** 1 week

---

### WP-06G: Export Functionality

**Goal:** Implement Excel/PDF download functionality for reports and main-review export.

**Current State:** No export functionality exists. Backend may need new endpoint for pilot-review export.

**Deliverables:**
1. Excel export library integration (xlsx or exceljs)
2. Excel export for each report:
   - Clinical KPIs to Excel
   - Logistics data to Excel
   - Cross-checks to Excel
   - SOH report to Excel
3. PDF export option (using browser print-to-PDF or library)
4. Download buttons on each tab
5. Filename with metadata (report-name_year_date.xlsx)
6. **Backend endpoint:** GET /api/export/pilot-review.xlsx (if not exists)
7. Main-review export download button

**Acceptance Criteria:**
- AC-1: Excel downloads functional for all 4 reports
- AC-2: Excel files formatted with headers and proper columns
- AC-3: PDF export produces readable output
- AC-4: Filenames include report name and date
- AC-5: Main-review export button downloads Excel file
- AC-6: Large reports export without timeout/error

**Technical Approach:**
- Install xlsx library (`npm install xlsx`)
- Create export utility functions
- Format data for Excel (headers, column widths, cell formatting)
- Use Blob API for file download
- Implement backend endpoint if needed (Python openpyxl or xlsxwriter)

**Backend Work (if needed):**
- Create GET /api/export/pilot-review.xlsx endpoint
- Use Phase 5 calculation services to generate data
- Format as Excel using openpyxl
- Return as downloadable file

**Dependencies:**
- Phase 5 APIs provide complete data for export

**Testing:**
- Excel file generation tests
- File download tests
- Large dataset export tests
- Excel file format validation tests

**Branch:** `phase-06/claude/wp-06g`

**Estimate:** 1.5 weeks

---

### WP-06H: Mobile Optimization & Polish

**Goal:** Optimize for mobile devices and add final polish (loading states, error handling, cutoff display).

**Current State:** Desktop-focused responsive design. Some mobile optimization needed per roadmap.

**Deliverables:**
1. Mobile-responsive breakpoints:
   - Hide Performance Overview on mobile (per roadmap requirement)
   - Collapsible tables on mobile
   - Touch-friendly navigation
2. Cutoff date display:
   - Show cutoff metadata from /api/data-sources/status
   - Explain what cutoff means (tooltip/help text)
   - Visual indicator when data is filtered
3. Loading skeletons:
   - Replace spinners with content skeletons
   - Smooth loading transitions
4. Error message improvements:
   - Specific error messages for each failure type
   - Retry buttons where appropriate
   - Offline mode detection
5. Empty state handling:
   - "No data available" states for each view
   - Instructions for loading data
6. Performance optimization:
   - Code splitting for faster initial load
   - Lazy loading for charts
   - Memoization for expensive calculations

**Acceptance Criteria:**
- AC-1: Performance Overview hidden on mobile screens
- AC-2: All tables usable on mobile (horizontal scroll or cards)
- AC-3: Cutoff date displayed prominently with explanation
- AC-4: Loading skeletons match final content layout
- AC-5: Error messages specific and actionable
- AC-6: Initial page load < 2 seconds on 3G

**Technical Approach:**
- CSS breakpoints: mobile (<768px), tablet (768-1024px), desktop (>1024px)
- Use `window.matchMedia` for JS-based responsive behavior
- Fetch cutoff from /api/data-sources/status and display in header
- Create skeleton components matching final layouts
- Implement error boundary components
- Use React.lazy for code splitting

**Dependencies:**
- Phase 5 cutoff detection API

**Testing:**
- Mobile device testing (Chrome DevTools + real devices)
- Performance testing (Lighthouse scores)
- Error scenario testing
- Empty state testing

**Branch:** `phase-06/claude/wp-06h`

**Estimate:** 1.5 weeks

---

### WP-06I: Integration Testing & UAT Preparation

**Goal:** Comprehensive end-to-end testing and UAT documentation preparation.

**Current State:** Unit tests exist for some components. Need full integration testing.

**Deliverables:**
1. End-to-end test scenarios:
   - Complete user journeys (login → view data → export → logout)
   - Cross-tab navigation
   - Reporting-year change affects all views
   - Auto-refresh functionality
   - Permission enforcement (admin vs officer)
2. Cross-browser testing:
   - Chrome, Firefox, Edge
   - Desktop and mobile browsers
3. Performance testing:
   - Page load times
   - API response handling
   - Large dataset rendering
4. UAT documentation:
   - UAT test plan with acceptance criteria
   - UAT test cases with expected results
   - Known issues and limitations
   - User guide for UAT participants
5. Evidence collection:
   - Screenshots of all views
   - Screen recordings of key journeys
   - Performance metrics
   - Test results summary

**Acceptance Criteria:**
- AC-1: All user journeys documented and tested
- AC-2: Cross-browser testing completed (3+ browsers)
- AC-3: Performance targets met (< 2s load, < 500ms API)
- AC-4: UAT documentation complete and reviewed
- AC-5: No critical bugs remaining
- AC-6: Evidence package prepared for owner

**Technical Approach:**
- Write E2E tests using Playwright or Cypress
- Use Lighthouse for performance audits
- Create UAT checklist based on Phase 6 acceptance criteria
- Collect evidence systematically (screenshots, videos, metrics)
- Prepare UAT environment (clean database, fresh deployment)

**Dependencies:**
- All WP-06A through WP-06H complete

**Testing:**
- Run full regression test suite
- Execute all E2E scenarios
- Collect performance metrics
- Document any failures

**Branch:** `phase-06/integration` (integration testing branch)

**Estimate:** 1 week

---

## Technical Architecture

### Frontend Stack

**Core:**
- React 19.2.7 (latest)
- TypeScript 5.8.3
- Vite 6.4.3 (build tool)
- Tailwind CSS 4.3.2

**New Libraries to Add:**
- **Recharts** (~100KB) - Charts and visualizations
- **xlsx** (~50KB) - Excel export
- **React Router** (optional, ~20KB) - If multi-page navigation needed

**State Management:**
- React hooks (useState, useEffect, useContext)
- Custom hooks for shared logic (useSnapshotVersion, useReportingYear)
- No Redux/Zustand needed (simple enough for hooks)

### API Integration Patterns

**Existing Pattern (from main.tsx):**
```typescript
async function fetchData(endpoint: string, params: Record<string, any>) {
  const query = new URLSearchParams(params).toString();
  const res = await fetch(`/api/${endpoint}?${query}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
```

**Authentication:**
- Session-based (cookies)
- 401 responses redirect to login
- Role-based access (admin/officer)

**Auto-Refresh:**
- Poll /api/data-sources/status every 5 seconds
- Compare snapshot version
- Refresh all data when version changes

### Component Architecture

**Directory Structure:**
```
frontend/src/
├── main.tsx              # Entry point & main App component
├── style.css             # Global styles + Tailwind
├── components/           # Reusable components (NEW)
│   ├── charts/
│   │   ├── PieChart.tsx
│   │   ├── BarChart.tsx
│   │   └── ProgressBar.tsx
│   ├── layout/
│   │   ├── Header.tsx
│   │   ├── Tabs.tsx
│   │   └── Footer.tsx
│   ├── reports/
│   │   ├── ClinicalReport.tsx
│   │   ├── LogisticsReport.tsx
│   │   ├── CrossChecksReport.tsx
│   │   └── SohReport.tsx
│   └── ui/
│       ├── Button.tsx
│       ├── Card.tsx
│       ├── Table.tsx
│       └── Skeleton.tsx
├── hooks/                # Custom hooks (NEW)
│   ├── useReportingYear.ts
│   ├── useSnapshotVersion.ts
│   └── useAuth.ts
├── utils/                # Utilities (NEW)
│   ├── export.ts         # Excel/PDF export functions
│   ├── format.ts         # Number/date formatting
│   └── api.ts            # API client functions
└── types.ts              # TypeScript types (NEW)
```

### Responsive Design Strategy

**Breakpoints:**
- Mobile: < 768px
- Tablet: 768px - 1024px
- Desktop: > 1024px

**Mobile-First Approach:**
- Design for mobile first
- Enhance for larger screens
- Use Tailwind responsive modifiers (sm:, md:, lg:)

**Key Mobile Adaptations:**
- Hide Performance Overview on mobile (per roadmap)
- Collapsible sections
- Horizontal scroll for wide tables
- Touch-friendly tap targets (min 44x44px)
- Bottom navigation on mobile (optional)

### Performance Optimization

**Code Splitting:**
- Lazy load chart library (React.lazy)
- Lazy load export functionality
- Route-based code splitting (if using React Router)

**Data Optimization:**
- Memoize expensive computations (useMemo)
- Memoize chart components (React.memo)
- Debounce search/filter inputs
- Virtualize long lists (react-window if needed)

**Caching:**
- Cache API responses (SWR or React Query optional)
- LocalStorage for reporting year
- Service Worker for offline support (optional)

---

## Testing Strategy

### Unit Testing

**Tools:**
- Jest (or Vitest for Vite)
- React Testing Library

**Coverage Targets:**
- Components: 80%+
- Hooks: 90%+
- Utilities: 90%+

**Test Types:**
- Component rendering tests
- User interaction tests
- Hook behavior tests
- Utility function tests

### Integration Testing

**Tools:**
- Playwright or Cypress

**Scenarios:**
- Authentication flow
- Data loading and display
- Cross-tab navigation
- Reporting-year change
- Export functionality
- Error handling

### Visual Testing

**Tools:**
- Percy or Chromatic (optional)
- Manual screenshot comparison

**Targets:**
- Chart rendering
- Print layouts
- Responsive breakpoints
- Loading states
- Error states

### Performance Testing

**Tools:**
- Lighthouse
- Chrome DevTools Performance panel
- WebPageTest

**Metrics:**
- First Contentful Paint < 1.5s
- Largest Contentful Paint < 2.5s
- Time to Interactive < 3s
- Cumulative Layout Shift < 0.1

### UAT Testing

**Participants:**
- Project owner (primary)
- End users (if available)

**Focus Areas:**
- Business logic correctness
- Usability and workflow
- Performance on real hardware
- Mobile device testing
- Print output quality

---

## Acceptance Criteria (Phase 6 Gate)

Phase 6 is complete when ALL of the following criteria are met:

### Core Functionality

1. **Reporting-Year Setup:** ✅
   - Admin can select reporting year
   - Selected year persists across sessions
   - All API calls use selected year
   - Permission enforcement working

2. **Clinical KPIs View:** ✅
   - All 98 KPIs displayed
   - Breakdowns visualized with charts
   - Target comparison clear
   - Expandable detail views working

3. **Logistics Dashboard:** ✅
   - Items, alerts, summary displayed
   - Charts for stock levels and trends
   - Filters and search functional
   - Alert prioritization working

4. **Cross-Checks View:** ✅
   - All 60 rules displayed
   - Failure details expandable
   - Category/status filters working
   - Summary accurate

5. **SOH Report:** ✅
   - Essential/non-essential items displayed
   - Lot details accessible
   - Expiry indicators working

6. **Targets/Mx-ID View:** ✅
   - Dedicated comparison view
   - Visual progress indicators
   - Status color-coding
   - Sortable by achievement

### Reports and Exports

7. **Print Layouts:** ✅
   - All 4 core reports print-friendly
   - Page breaks appropriate
   - Headers/footers on each page
   - Cross-browser print working

8. **Export Functionality:** ✅
   - Excel export for all 4 reports
   - PDF export working
   - Main-review export functional
   - Filenames include metadata

### User Experience

9. **Mobile Responsive:** ✅
   - Performance Overview hidden on mobile
   - All views usable on mobile
   - Touch-friendly interactions

10. **Cutoff Display:** ✅
    - Cutoff date visible in UI
    - Explanation/tooltip provided
    - Visual indicator when data filtered

11. **Loading & Errors:** ✅
    - Loading skeletons instead of spinners
    - Specific error messages
    - Retry mechanisms where appropriate
    - Empty states handled

12. **Performance:** ✅
    - Initial load < 2 seconds
    - API responses < 500ms
    - Smooth interactions (no jank)
    - Large datasets render acceptably

### Quality & Testing

13. **Testing Complete:** ✅
    - Unit tests passing (80%+ coverage)
    - Integration tests passing
    - Cross-browser testing done
    - UAT test plan prepared

14. **Documentation:** ✅
    - Code documented
    - UAT test cases written
    - User guide available
    - Known issues documented

15. **Evidence Collected:** ✅
    - Screenshots of all views
    - Screen recordings of journeys
    - Performance metrics
    - Test results summary

### Owner Approval

16. **UAT Passed:** ✅
    - Owner completes UAT testing
    - All critical issues resolved
    - Owner provides written approval

---

## Timeline and Milestones

### Overall Schedule

**Total Estimated Duration:** 12-14 weeks (calendar time)

**Development Effort:** 11.5 weeks (single developer, sequential execution)

**Single Developer Constraint:**
This plan identifies opportunities for parallel work (WP-06B/C/D could run simultaneously, as could WP-06E/F and WP-06G/H). However, with only Claude Code available as sole developer (Codex unavailable), actual execution will be sequential. The 12-14 week timeline assumes sequential work with realistic buffer for integration and fixes. If a second developer becomes available, timeline could compress to approximately 10-11 weeks through parallelization.

**Milestone Schedule:**

| Milestone | Work Packages | Duration | Completion Date |
|-----------|---------------|----------|-----------------|
| M1: Foundation + Extraction | WP-06A (Reporting-Year + Component Extraction) | 1.5 weeks | Week 1.5 |
| M2: Enhanced Views | WP-06B, WP-06C, WP-06D (sequential) | 4.5 weeks | Week 6 |
| M3: Targets & Reports | WP-06E, WP-06F | 2 weeks | Week 8 |
| M4: Exports & Polish | WP-06G, WP-06H | 3 weeks | Week 11 |
| M5: Integration & UAT | WP-06I | 1 week | Week 12 |
| M6: UAT Execution | Owner testing | 1-2 weeks | Week 14 |
| M7: Fixes & Closure | Bug fixes, documentation | 0.5-1 week | Week 14.5 |

### Checkpoint Schedule

**Weekly Checkpoints:**
- End of each week: Push feature branch, demo progress
- Update PROGRESS.md with status

**Integration Points:**
- End of WP-06A: Merge to phase-06/integration
- End of WP-06D: Integration test of enhanced views
- End of WP-06F: Integration test of print/export
- End of WP-06H: Final integration before UAT

---

## Implementation Workflow

### Git Branching Strategy

**Protected Branch:** `main`

**Phase Branch:** `phase-06/integration`

**Feature Branches:**
- `phase-06/claude/wp-06a` (Reporting-Year Setup)
- `phase-06/claude/wp-06b` (Enhanced Clinical)
- `phase-06/claude/wp-06c` (Enhanced Logistics)
- `phase-06/claude/wp-06d` (Enhanced Cross-Checks/SOH)
- `phase-06/claude/wp-06e` (Targets/Mx-ID View)
- `phase-06/claude/wp-06f` (Print Layouts)
- `phase-06/claude/wp-06g` (Export Functionality)
- `phase-06/claude/wp-06h` (Mobile & Polish)
- `phase-06/claude/wp-06i` (Integration Testing)

**Workflow:**
1. Branch from `main` to create `phase-06/integration`
2. For each work package, branch from `phase-06/integration`
3. Develop, test, commit on feature branch
4. Open PR from feature branch to `phase-06/integration`
5. Code review (self-review or owner review)
6. Merge to `phase-06/integration`
7. After all WPs complete + UAT pass, merge to `main`

### Development Process (Per Work Package)

1. **Plan:**
   - Review work package details
   - Identify dependencies
   - Design component structure

2. **Implement:**
   - Write code following TypeScript/React best practices
   - Follow existing patterns from main.tsx
   - Create reusable components
   - Add inline documentation

3. **Test:**
   - Write unit tests for new components
   - Test integration with backend APIs
   - Manual testing in browser
   - Cross-browser testing

4. **Document:**
   - Update README if needed
   - Document component props
   - Add comments for complex logic

5. **Review:**
   - Self-review code
   - Open PR with description
   - Address review feedback

6. **Integrate:**
   - Merge to phase-06/integration
   - Run regression tests
   - Update PROGRESS.md

### Autonomy Level

**Level B - Autonomous Development**

**Authorized:**
- Edit frontend files in `frontend/src/`
- Add npm dependencies (chart libraries, export libraries)
- Create components, hooks, utilities
- Write and run tests
- Commit and push to feature branches
- Open PRs to phase-06/integration
- Make routine technical decisions

**Requires Owner Approval:**
- Backend API changes (if main-review export endpoint needed)
- Material UX changes from current design
- Security-related changes
- Merge to `main` branch
- Production deployment

---

## Risk Assessment and Mitigation

### Technical Risks

**Risk 1: Chart Library Performance**
- **Impact:** High - Charts with 98 KPIs could be slow
- **Probability:** Medium
- **Mitigation:**
  - Use lightweight library (Recharts)
  - Lazy load chart components
  - Memoize chart data
  - Virtualize if needed
  - Performance test early

**Risk 2: Excel Export Memory**
- **Impact:** Medium - Large datasets might cause browser memory issues
- **Probability:** Medium
- **Mitigation:**
  - Stream large exports
  - Implement pagination for very large reports
  - Test with realistic data volumes
  - Set reasonable size limits

**Risk 3: Mobile Layout Complexity**
- **Impact:** Medium - Complex tables hard to display on mobile
- **Probability:** Medium
- **Mitigation:**
  - Design mobile-first
  - Use card layouts for mobile
  - Horizontal scroll for tables
  - Test on real devices early

**Risk 4: Print Layout Cross-Browser**
- **Impact:** Medium - Print CSS varies across browsers
- **Probability:** High
- **Mitigation:**
  - Test print in Chrome, Firefox, Edge
  - Use standard print CSS patterns
  - Provide PDF export as alternative
  - Document browser-specific issues

### Schedule Risks

**Risk 5: Scope Creep**
- **Impact:** High - Could extend timeline significantly
- **Probability:** Medium
- **Mitigation:**
  - Clear scope definition in this document
  - Explicit exclusions listed
  - Defer nice-to-have features to Phase 7+
  - Weekly progress reviews

**Risk 6: Backend Dependencies**
- **Impact:** Medium - If backend endpoints need changes
- **Probability:** Low - Phase 5 APIs should be sufficient
- **Mitigation:**
  - Verify API contracts early
  - Create main-review export endpoint in WP-06G if needed
  - Minimal backend changes preferred

### UAT Risks

**Risk 7: UAT Availability**
- **Impact:** High - Could delay phase completion
- **Probability:** Low - Owner is committed
- **Mitigation:**
  - Prepare comprehensive UAT documentation
  - Self-test thoroughly before UAT
  - Provide clear UAT instructions
  - Schedule UAT time in advance

**Risk 8: Late Requirements Changes**
- **Impact:** High - Could require significant rework
- **Probability:** Low - Requirements well-defined in roadmap
- **Mitigation:**
  - Review requirements with owner before starting each WP
  - Demo progress weekly
  - Early feedback on prototypes
  - Change control process for scope changes

---

## Success Metrics

### Quantitative Metrics

1. **Performance:**
   - Initial page load: < 2 seconds
   - API response handling: < 500ms
   - Chart render time: < 1 second
   - Export generation: < 5 seconds

2. **Code Quality:**
   - Unit test coverage: > 80%
   - TypeScript strict mode: enabled
   - Zero console errors/warnings
   - Lighthouse score: > 90

3. **Functionality:**
   - All 16 acceptance criteria met
   - Zero critical bugs remaining
   - All 4 reports export successfully
   - Mobile responsive on 3+ screen sizes

### Qualitative Metrics

1. **User Experience:**
   - Intuitive navigation (no training needed)
   - Clear visual hierarchy
   - Consistent design language
   - Helpful error messages

2. **Code Maintainability:**
   - Reusable components
   - Clear naming conventions
   - Documented complex logic
   - Consistent patterns

3. **Owner Satisfaction:**
   - UAT approved without major concerns
   - Usable in production environment
   - Meets business requirements
   - Ready for Phase 7

---

## Deliverables Checklist

### Code Deliverables

- [ ] 9 work packages implemented and merged
- [ ] All new components in `frontend/src/components/`
- [ ] Custom hooks in `frontend/src/hooks/`
- [ ] Utility functions in `frontend/src/utils/`
- [ ] TypeScript types defined
- [ ] Unit tests for all new code
- [ ] Integration tests for key journeys
- [ ] Backend endpoint for main-review export (if needed)

### Documentation Deliverables

- [ ] This Phase 6 execution plan (PHASE_06.md)
- [ ] Updated README with Phase 6 features
- [ ] Component documentation (props, usage)
- [ ] UAT test plan
- [ ] UAT test cases
- [ ] User guide for Phase 6 features
- [ ] Known issues document

### Evidence Deliverables

- [ ] Screenshots of all views (desktop + mobile)
- [ ] Screen recordings of key journeys
- [ ] Performance test results
- [ ] Cross-browser test results
- [ ] Unit test coverage report
- [ ] Integration test results
- [ ] UAT results summary

### Git Deliverables

- [ ] All feature branches merged to phase-06/integration
- [ ] phase-06/integration merged to main (after UAT)
- [ ] All commits have clear messages
- [ ] No merge conflicts
- [ ] Clean git history

---

## Questions for Owner Approval

Before proceeding with Phase 6 implementation, please review and answer:

1. **Scope Confirmation:**
   - Does the work package breakdown align with your expectations?
   - Are there any features missing that you consider essential for Phase 6?
   - Are the exclusions (Phase 7+ items) acceptable?

2. **Timeline:**
   - Is the 12-14 week timeline acceptable?
   - Are there any hard deadlines we should be aware of?

3. **Priorities:**
   - If timeline pressure, which work packages are highest priority?
   - Can any work packages be deferred to Phase 7?

4. **Technical Decisions:**
   - Approve Recharts for charting library?
   - Approve xlsx for Excel export?
   - Any preferences on mobile navigation pattern?

5. **UAT:**
   - When can you allocate time for UAT execution (Week 11-13)?
   - Do you need any additional UAT participants?
   - Any specific UAT scenarios to include?

---

## Approval and Next Steps

### Approval Required

This Phase 6 execution plan requires owner approval before implementation begins.

**Approval Status:** ⏳ Pending

**Owner Signature:** _____________________

**Date:** _____________________

### After Approval

Upon approval, the following actions will be taken:

1. **Commit this plan to main:**
   - Add to `docs/execution/PHASE_06.md`
   - Commit with message "Phase 6 execution plan approved"
   - Push to main branch

2. **Create phase-06/integration branch:**
   - Branch from main
   - Set as base for all feature branches

3. **Update PROGRESS.md:**
   - Mark Phase 6 as "In Progress"
   - List work packages with pending status

4. **Begin WP-06A implementation:**
   - Create feature branch `phase-06/claude/wp-06a`
   - Start reporting-year setup development

5. **Weekly progress updates:**
   - Demo completed work
   - Update PROGRESS.md
   - Address any blockers

---

**End of Phase 6 Execution Plan**

---

## Appendix A: API Endpoint Reference

### Available Phase 5 Endpoints

| Endpoint | Method | Description | Response |
|----------|--------|-------------|----------|
| /api/data | GET | 98 clinical KPIs | ClinicalDataResponse |
| /api/lmis-data | GET | Logistics pipeline data | LogisticsDataResponse |
| /api/audit-print-data | GET | 60 cross-check rules | CrossChecksResponse |
| /api/soh-print-data | GET | Stock on Hand report | SohReportResponse |
| /api/data-sources/status | GET | Snapshot status & cutoff | StatusResponse |
| /api/cutoff | POST | Update cutoff (admin) | CutoffUpdateResponse |

### Query Parameters

All calculation endpoints accept:
- `period`: "annual" | "jan-jun" | "jul-dec"
- `year`: integer (reporting year, e.g. 2026)

### Response Schemas (from Phase 5)

**ClinicalDataResponse:**
```typescript
{
  kpis: Array<{
    r_no: number;
    indicator: string;
    value: number | null;
    breakdown: {
      gender: {Male: number, Female: number, Other: number},
      ageGroup: {'<25': number, '25 & above': number, Unknown: number},
      servicePoint: {Outreach: number, DIC: number, Unknown: number},
      riskGroup: {PWID: number, PWUD: number, Other: number}
    };
    target: number | null;
    achievement_pct: number | null;
    remaining: number | null;
    status: string | null;
  }>;
  reportingYear: number;
  period: string;
  snapshotVersion: number;
  timestamp: string;
}
```

**LogisticsDataResponse:**
```typescript
{
  items: Array<{
    desID: number;
    description: string;
    combinedSoh: number;
    avgConsumption: number;
    mos: number;
    status: string;
    lots: Array<any>;
  }>;
  alerts: Array<{
    type: string;
    severity: string;
    desID: number;
    description: string;
    message: string;
  }>;
  summary: {
    totalItems: number;
    criticalItems: number;
    warningItems: number;
    adequateItems: number;
  };
  referenceDate: string;
  snapshotVersion: number;
  timestamp: string;
}
```

**CrossChecksResponse:**
```typescript
{
  checks: Array<{
    ccid: number;
    s_no: number;
    description: string;
    category: string;
    status: 'pass' | 'fail';
    failureCount: number;
    failures: Array<any>;
  }>;
  summary: {
    total: number;
    passed: number;
    failed: number;
    totalFailures: number;
  };
  timestamp: string;
  snapshotVersion: number;
}
```

**StatusResponse:**
```typescript
{
  loading: boolean;
  lastLoad: {
    state: 'idle' | 'loading' | 'succeeded' | 'failed';
    error: string | null;
  };
  snapshot: {
    version: number;
    mis: {loaded: boolean, fileName: string};
    lmis: {loaded: boolean, fileName: string};
    cutoff: {
      date: string; // ISO 8601
      source: 'automatic' | 'none';
      mis_max: string;
      lmis_max: string;
      cutoff_basis: string;
    } | null;
  } | null;
}
```

---

## Appendix B: Component Library Reference

### Existing Components (from main.tsx)

- `<App>` - Main application shell
- `<SourceStatusCard>` - Data source status display
- `<ClinicalKPITab>` - Clinical KPIs table view
- `<LogisticsDashboard>` - Logistics items and alerts
- `<CrossChecksTab>` - Cross-checks table
- `<SohPrintReport>` - SOH report tables

### New Components to Create

**Charts:**
- `<PieChart>` - Reusable pie chart
- `<BarChart>` - Reusable bar chart
- `<LineChart>` - Line chart for trends
- `<ProgressBar>` - Target achievement indicator

**Layout:**
- `<Header>` - App header with year selector
- `<Tabs>` - Tab navigation component
- `<Footer>` - App footer (if needed)

**UI:**
- `<Button>` - Reusable button component
- `<Card>` - Card container component
- `<Table>` - Enhanced table with sorting/filtering
- `<Skeleton>` - Loading skeleton component
- `<ErrorMessage>` - Error display component
- `<EmptyState>` - No data display component

**Reports:**
- `<PrintableReport>` - Base print layout wrapper
- `<ReportHeader>` - Header for printed reports
- `<ReportFooter>` - Footer for printed reports

---

## Appendix C: Tailwind CSS Conventions

### Color Palette (from existing code)

**Primary (Indigo):**
- `bg-indigo-600` - Primary buttons, active tabs
- `text-indigo-600` - Primary text, links
- `border-indigo-600` - Primary borders

**Success (Green):**
- `bg-green-50` - Success background
- `text-green-700` - Success text
- `border-green-600` - Success borders

**Warning (Yellow/Amber):**
- `bg-amber-50` - Warning background
- `text-amber-700` - Warning text

**Danger (Rose/Red):**
- `bg-rose-50` - Error background
- `text-rose-700` - Error text
- `bg-red-100` - Critical status

**Neutral (Slate):**
- `bg-slate-50` - Light backgrounds
- `text-slate-600` - Secondary text
- `border-slate-300` - Borders

### Typography Scale

- `text-sm` - 0.875rem (14px) - Small text, labels
- `text-base` - 1rem (16px) - Body text
- `text-lg` - 1.125rem (18px) - Subheadings
- `text-xl` - 1.25rem (20px) - Card titles
- `text-2xl` - 1.5rem (24px) - Section headings

### Spacing

- `p-4` - 1rem padding (standard card/section)
- `mb-4` - 1rem bottom margin (vertical spacing)
- `gap-4` - 1rem gap (flex/grid spacing)

### Responsive Modifiers

- `sm:` - 640px and up (mobile landscape)
- `md:` - 768px and up (tablet)
- `lg:` - 1024px and up (desktop)
- `xl:` - 1280px and up (large desktop)

---

**Version History:**
- 1.0 (5 December 2026) - Initial draft for owner approval
