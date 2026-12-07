# Phase 7 Work Package 07J: Supervision Excel Export and Printing

**Status:** Planning  
**Assigned To:** Claude Code  
**Duration:** 2-3 weeks  
**Branch:** `phase-07/supervision/wp-07j` → `phase-07/integration`

---

## Overview

Add Excel export and print-friendly functionality to supervision reports, building on WP-07H foundation.

## Prerequisites

✅ WP-07H complete: Supervision schema, CRUD operations, authorization  
✅ Phase 6 export patterns available (backend/app/api/exports.py)  
✅ Print CSS infrastructure exists (frontend/src/styles/print.css)

---

## Deliverables

### Backend

1. **Excel Export Endpoint**
   - Route: `GET /api/supervision/drafts/<id>/export.xlsx`
   - Authorization: Same as get_draft (supervisor, supervisee, or admin)
   - Returns: Excel file with all report data
   - Format: Single sheet with sections for all fields
   - Reuses openpyxl patterns from Phase 6

### Frontend

1. **View Mode for Drafts**
   - Add read-only view mode to Supervision component
   - Display all draft fields in print-friendly layout
   - Export to Excel button
   - Print button (triggers window.print())
   - Navigation: Edit/Back buttons

2. **Print Styling**
   - Reuse existing print.css patterns
   - Ensure proper page breaks
   - Hide interactive elements in print view
   - Format action items table for printing

---

## Technical Approach

### Backend Implementation

**File:** `backend/app/api/supervision.py`

Add new endpoint:
```python
@router.get("/drafts/{draft_id}/export.xlsx")
async def export_supervision_draft(
    draft_id: str,
    current_user: dict = Depends(get_current_user)
):
    # 1. Get draft using service layer (includes authorization)
    # 2. Create styled workbook
    # 3. Add supervision report sheet with sections:
    #    - Header: Report metadata
    #    - Visit Details
    #    - Topics Covered
    #    - Observations
    #    - Strengths
    #    - Areas for Improvement
    #    - Action Items table
    # 4. Return Excel file
```

**Reuse from Phase 6:**
- `create_styled_workbook()` from exports.py
- `apply_header_style()` for table headers
- `auto_size_columns()` for readability
- BytesIO + Response pattern

### Frontend Implementation

**File:** `frontend/src/components/supervision/Supervision.tsx`

Add fourth view mode:
```typescript
type ViewMode = 'list' | 'create' | 'edit' | 'view';
```

**View mode layout:**
- Header with draft metadata (supervisor, supervisee, visit date, facility)
- Status badge (draft/issued)
- Sections for each field with labels
- Action items as formatted list or table
- Button bar: Export Excel | Print | Edit | Back

**Components to add:**
- SupervisionView component (or inline in Supervision.tsx)
- Use existing PrintButton component
- Export button that downloads from `/api/supervision/drafts/${id}/export.xlsx`

**Print styling:**
- Use `print:hidden` class for buttons
- Use `print:break-inside-avoid` for sections
- Proper typography sizing from print.css

---

## Implementation Steps

### Week 1: Backend Excel Export

1. **Create export endpoint** (2 days)
   - Add route to supervision.py
   - Implement export function with authorization
   - Create workbook with single sheet
   - Add all draft fields in sections

2. **Format and styling** (1 day)
   - Apply header styles
   - Format action items as table
   - Auto-size columns
   - Test with sample data

3. **Testing** (2 days)
   - Unit tests for export function
   - Authorization tests (supervisor, supervisee, admin, unauthorized)
   - Test with drafts containing all fields
   - Test with minimal drafts (optional fields empty)
   - Verify Excel file structure

### Week 2: Frontend View Mode

1. **Add view mode UI** (2 days)
   - Create view mode layout
   - Display all draft fields
   - Format topics_covered list
   - Format action items

2. **Add export and print buttons** (1 day)
   - Export button with download handling
   - Integrate PrintButton component
   - Button layout and styling

3. **Navigation** (1 day)
   - Modify loadDraft to enter view mode (not edit)
   - Add Edit button (transitions to edit mode)
   - Add Back button (returns to list)

### Week 3: Print Styling and Testing

1. **Print layout** (2 days)
   - Apply print CSS classes
   - Test print preview
   - Adjust spacing and page breaks
   - Ensure action items table prints properly

2. **End-to-end testing** (2 days)
   - Test view → export → verify Excel contents
   - Test view → print → verify layout
   - Test view → edit → update → view again
   - Test authorization (different users)

3. **Documentation and cleanup** (1 day)
   - Code comments
   - Update component documentation
   - Clean up any debug code

---

## Acceptance Criteria

### Excel Export

✅ **AC1:** Export endpoint returns valid .xlsx file  
✅ **AC2:** Excel file contains all draft fields:
   - Basic info (supervisor, supervisee, visit_date, facility, status, timestamps)
   - Topics covered (all items listed)
   - Observations (full text)
   - Strengths (full text)
   - Areas for improvement (full text)
   - Action items (description, due_date, status for each)

✅ **AC3:** Authorization enforced (supervisor, supervisee, admin can export; others denied)  
✅ **AC4:** Works for both draft and issued reports  
✅ **AC5:** Excel formatting is readable and suitable for printing

### Print Layout

✅ **AC6:** Print button triggers browser print dialog  
✅ **AC7:** Print layout is properly formatted (no cut-off content, proper page breaks)  
✅ **AC8:** Interactive elements hidden in print view (buttons, navigation)  
✅ **AC9:** All draft content visible in print preview  
✅ **AC10:** Works in Chrome, Firefox, Edge

### UI Integration

✅ **AC11:** View mode displays all draft fields in read-only format  
✅ **AC12:** Export button downloads Excel file with correct filename  
✅ **AC13:** Print button accessible and functional  
✅ **AC14:** Edit button transitions to edit mode (authorization permitting)  
✅ **AC15:** Back button returns to list view

---

## Testing Strategy

### Unit Tests

**Backend:**
- `test_export_supervision_draft_success()` - Valid export
- `test_export_supervision_draft_not_found()` - 404 for missing draft
- `test_export_supervision_draft_unauthorized()` - 403 for unauthorized user
- `test_export_supervision_draft_as_supervisee()` - Supervisee can export
- `test_export_supervision_draft_as_admin()` - Admin can export
- `test_export_excel_structure()` - Verify Excel file contains all fields
- `test_export_with_minimal_data()` - Export draft with only required fields
- `test_export_with_full_data()` - Export draft with all optional fields populated

### Integration Tests

**Frontend:**
- Manual testing of view mode layout
- Export button download verification
- Print preview testing (visual inspection)
- Navigation flow testing (list → view → edit → list)
- Authorization testing (view as different users)

### UAT Checklist

**User Acceptance Testing:**

1. **Export Excel:**
   - [ ] Create a supervision draft with all fields populated
   - [ ] Open draft in view mode
   - [ ] Click Export Excel button
   - [ ] Verify Excel file downloads with proper filename (e.g., `supervision_report_<id>_<date>.xlsx`)
   - [ ] Open Excel file and verify all fields present and formatted correctly
   - [ ] Verify action items table is complete with all items

2. **Print Report:**
   - [ ] Open draft in view mode
   - [ ] Click Print button
   - [ ] Verify print preview shows all content
   - [ ] Verify buttons and navigation hidden in print preview
   - [ ] Verify proper page breaks (no content cut off mid-section)
   - [ ] Print to PDF and verify output quality

3. **Authorization:**
   - [ ] As supervisor: verify can export and print own drafts
   - [ ] As supervisee: verify can export and print drafts about them
   - [ ] As admin: verify can export and print all drafts
   - [ ] As other user: verify cannot access draft (should not reach view mode)

4. **Different Draft States:**
   - [ ] Export and print draft status report
   - [ ] Export and print issued status report
   - [ ] Verify both work identically (status indicated in output)

5. **Edge Cases:**
   - [ ] Export draft with no topics covered
   - [ ] Export draft with no action items
   - [ ] Export draft with minimal required fields only
   - [ ] Verify all cases produce valid Excel files

---

## Dependencies

**Code Reuse:**
- `backend/app/api/exports.py` - Excel export patterns
- `frontend/src/components/ui/PrintButton.tsx` - Print button component
- `frontend/src/styles/print.css` - Print styling

**External Libraries:**
- openpyxl (already in requirements)
- React (existing)

**Services:**
- SupervisionService (authorization via get_draft)
- SupervisionRepository (data access)

---

## Risks and Mitigations

**Risk 1:** Excel export with large observations/strengths text may need cell wrapping
- **Mitigation:** Use openpyxl cell wrapping for text fields, test with long content

**Risk 2:** Print layout may differ across browsers
- **Mitigation:** Test in Chrome, Firefox, Edge; use standard print CSS properties

**Risk 3:** Topics covered array serialization in Excel
- **Mitigation:** Format as numbered list in single cell or multiple rows, test readability

---

## Notes

- Reuse Phase 6 export patterns extensively to maintain consistency
- Keep view mode simple and focused on readability
- Ensure print output is professional quality (supervisor/pilot review)
- Excel format should be suitable for archival and sharing
- Consider adding export date/time to Excel file header

---

## Completion Checklist

Before marking WP-07J complete:

- [ ] All acceptance criteria passed
- [ ] Unit tests passing (backend export endpoint)
- [ ] Integration tests completed (frontend view mode)
- [ ] UAT completed by owner
- [ ] Code reviewed (if Codex available)
- [ ] Merged to phase-07/integration branch
- [ ] Documentation updated (this file marked complete)
- [ ] PROGRESS.md updated

---

**Created:** 2026-01-28  
**Last Updated:** 2026-01-28
