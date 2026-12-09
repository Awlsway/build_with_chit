# Supervision Report Schema Design

## Decision Date
- v1: 2026-12-08 (WP-07H)
- v2: 2026-12-08 (WP-07I)

## Schema Version
v2 (Comments and issue workflow added)

## Overview
Supervision reports capture supervisor-supervisee interactions, observations, and action items. Reports support two states: draft (editable) and issued (immutable). Version 2 adds collaborative comments and formal issue workflow.

---

## Database Tables

### supervision_drafts

Primary table storing supervision report metadata and content.

```sql
CREATE TABLE supervision_drafts (
    id TEXT PRIMARY KEY,                     -- UUID
    supervisor TEXT NOT NULL,                -- Username of supervisor
    supervisee TEXT NOT NULL,                -- Username of supervisee
    visit_date TEXT NOT NULL,                -- ISO 8601 date (YYYY-MM-DD)
    facility TEXT NOT NULL,                  -- Facility name
    topics_covered TEXT,                     -- JSON array of topics (nullable)
    observations TEXT,                       -- Free text observations (nullable)
    strengths TEXT,                          -- Free text strengths (nullable)
    areas_for_improvement TEXT,              -- Free text areas for improvement (nullable)
    status TEXT NOT NULL DEFAULT 'draft',    -- 'draft' or 'issued'
    created_at TEXT NOT NULL,                -- ISO 8601 timestamp
    updated_at TEXT NOT NULL,                -- ISO 8601 timestamp
    issued_at TEXT,                          -- ISO 8601 timestamp (null until issued)
    FOREIGN KEY (supervisor) REFERENCES users(username),
    FOREIGN KEY (supervisee) REFERENCES users(username),
    CHECK(status IN ('draft', 'issued'))
)
```

**Indexes:**
```sql
CREATE INDEX idx_supervision_status ON supervision_drafts(status);
CREATE INDEX idx_supervision_supervisee ON supervision_drafts(supervisee);
CREATE INDEX idx_supervision_supervisor ON supervision_drafts(supervisor);
CREATE INDEX idx_supervision_visit_date ON supervision_drafts(visit_date);
```

### supervision_action_items

Related table storing action items for each supervision report.

```sql
CREATE TABLE supervision_action_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    draft_id TEXT NOT NULL,                  -- FK to supervision_drafts
    description TEXT NOT NULL,               -- Action item description
    due_date TEXT,                           -- ISO 8601 date (nullable)
    status TEXT NOT NULL DEFAULT 'pending',  -- 'pending', 'completed', 'cancelled'
    created_at TEXT NOT NULL,                -- ISO 8601 timestamp
    FOREIGN KEY (draft_id) REFERENCES supervision_drafts(id) ON DELETE CASCADE,
    CHECK(status IN ('pending', 'completed', 'cancelled'))
)
```

**Indexes:**
```sql
CREATE INDEX idx_action_items_draft ON supervision_action_items(draft_id);
CREATE INDEX idx_action_items_status ON supervision_action_items(status);
```

### supervision_comments (v2)

**Added in WP-07I** for collaborative commenting on supervision reports.

```sql
CREATE TABLE supervision_comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    draft_id TEXT NOT NULL,                  -- FK to supervision_drafts
    author TEXT NOT NULL,                    -- Username of comment author
    comment_text TEXT NOT NULL,              -- Comment content
    created_at TEXT NOT NULL,                -- ISO 8601 timestamp
    updated_at TEXT NOT NULL,                -- ISO 8601 timestamp
    FOREIGN KEY (draft_id) REFERENCES supervision_drafts(id) ON DELETE CASCADE
)
```

**Indexes:**
```sql
CREATE INDEX idx_comments_draft ON supervision_comments(draft_id);
CREATE INDEX idx_comments_author ON supervision_comments(author);
```

**Rationale:**
- Enables supervisor-supervisee discussion on drafts
- Preserves comment history with timestamps
- Cascade delete maintains referential integrity
- Comments allowed on both draft and issued reports
- Simple structure supports fast queries

---

## Field Specifications

### Required Fields
- `id`: UUID v4 generated on creation
- `supervisor`: Must be existing username with officer/admin role
- `supervisee`: Must be existing username (any role)
- `visit_date`: Cannot be future date
- `facility`: Non-empty string
- `status`: Default 'draft', transitions to 'issued' (one-way)
- `created_at`: Auto-set on creation
- `updated_at`: Auto-updated on modification

### Optional Fields
- `topics_covered`: JSON array of strings, e.g., `["Clinical guidelines", "Patient care", "Data quality"]`
- `observations`: Free text, unlimited length
- `strengths`: Free text, unlimited length
- `areas_for_improvement`: Free text, unlimited length
- `issued_at`: Set when status changes to 'issued'

### Action Items
- `description`: Required, non-empty
- `due_date`: Optional, cannot be past
- `status`: Default 'pending'

---

## Validation Rules

### Business Rules
1. **Supervisor authorization**: Only users with 'officer' or 'admin' role can create supervision reports
2. **Self-supervision prevention**: Supervisor cannot equal supervisee
3. **Visit date validation**: Cannot be future date
4. **State transitions**: 
   - `draft → issued`: Allowed (WP-07I)
   - `issued → draft`: **Not allowed** (immutable after issuing)
5. **Edit permissions**:
   - Draft: Creator (supervisor) can edit
   - Issued: **No edits allowed**

### Data Validation
- Usernames must exist in users table
- Dates must be valid ISO 8601 format
- Status must be valid enum value
- Action item due dates must be valid dates (if provided)

---

## JSON Structures

### topics_covered Format
```json
["Clinical protocols", "Facility management", "Stock management", "Patient safety"]
```

### Complete Draft Example
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "supervisor": "alice",
  "supervisee": "bob",
  "visit_date": "2026-12-01",
  "facility": "Central Health Center",
  "topics_covered": ["Clinical guidelines", "Stock management"],
  "observations": "Overall performance is satisfactory. Good patient interaction observed.",
  "strengths": "Strong clinical knowledge, compassionate patient care",
  "areas_for_improvement": "Documentation timeliness, stock record accuracy",
  "action_items": [
    {
      "id": 1,
      "description": "Complete clinical documentation within 24 hours",
      "due_date": "2026-12-15",
      "status": "pending"
    },
    {
      "id": 2,
      "description": "Attend stock management training",
      "due_date": "2026-12-30",
      "status": "pending"
    }
  ],
  "status": "draft",
  "created_at": "2026-12-01T10:30:00Z",
  "updated_at": "2026-12-01T10:30:00Z",
  "issued_at": null
}
```

---

## Rationale

### Why SQLite?
- Aligns with existing storage patterns (accounts.db)
- Supports atomic transactions
- Efficient querying with indexes
- Simple relationship management with foreign keys

### Why Separate Action Items Table?
- Normalized design prevents JSON parsing complexity
- Easier to query and update individual action items
- Future extensibility (e.g., action item history, notifications)
- Better data integrity with constraints

### Why Soft Delete for Action Items?
- Action items use CASCADE delete for referential integrity
- Parent draft deletion removes all child action items
- No separate soft delete needed (parent draft controls lifecycle)

### Why No Soft Delete for Drafts?
- Status field ('draft' vs 'issued') provides state management
- Issued reports are immutable but remain queryable
- True deletion is rare (admin operation)
- Simplifies queries and storage

---

## Future Considerations (Out of Scope for WP-07H/WP-07I)

1. ✅ **Comments**: COMPLETED in WP-07I - Collaborative comments added
2. ✅ **Issue Workflow**: COMPLETED in WP-07I - Draft to issued transition
3. **Export**: WP-07J will add PDF/DOCX export
4. **Notifications**: Future work package could add due date reminders
5. **Templates**: Future work package could add supervision report templates
6. **History**: Audit trail for draft modifications (use existing audit system)

---

## Migration Path

### Initial Schema (v1)
Create tables as specified in WP-07H: drafts, action_items.

### v1 → v2 Migration (WP-07I)
Add supervision_comments table with indexes. Migration is automatic on application startup.

### Future Migrations
- v3: Add export templates (WP-07J)

---

## Security Considerations

1. **Authorization**:
   - Creation: officer/admin role required
   - View: Creator or participants only
   - Edit: Creator only, draft status only
   - Delete: Admin only (future)

2. **Data Privacy**:
   - Supervision reports may contain sensitive performance data
   - Access strictly limited to participants
   - Audit log all access (use existing audit system)

3. **Validation**:
   - All user inputs sanitized
   - SQL injection prevented by parameterized queries
   - Date validation prevents invalid data

---

## Schema Versioning

This schema is **v2** (WP-07I: Comments and issue workflow). Schema version tracking is handled in `backend/app/services/supervision/supervision_storage.py`.

```python
class SupervisionSchemaVersion:
    V1 = 1  # Initial schema: drafts + action items (WP-07H)
    V2 = 2  # WP-07I: Add comments table and issue workflow
```

**Migration:** Existing v1 databases automatically upgrade to v2 on application startup. Fresh installations create v2 directly.
