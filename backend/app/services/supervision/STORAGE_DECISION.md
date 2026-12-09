# Supervision Storage Decision

## Decision Date
2026-12-08

## Decision
**Use SQLite Database with Schema Versioning**

---

## Options Considered

### Option A: SQLite Database ✅ SELECTED
Store supervision drafts and action items in SQLite database with schema versioning.

**Structure:**
```
.private/
  supervision.db          # Supervision reports database
    - supervision_drafts table
    - supervision_action_items table
    - schema_version table (versioning)
```

**Pros:**
- ✅ Easy querying and filtering (by status, supervisee, date range)
- ✅ Atomic updates with ACID transactions
- ✅ Referential integrity with foreign keys
- ✅ Efficient indexes for fast lookups
- ✅ Aligns with existing storage patterns (accounts.db)
- ✅ Schema versioning for safe migrations
- ✅ No file I/O complexity
- ✅ Concurrent access with SQLite locking

**Cons:**
- Single database file (but SQLite handles this well)
- Requires schema migrations (but we have existing pattern)

### Option B: Structured Files (JSON)
Store each draft as individual JSON file with metadata index in SQLite.

**Structure:**
```
.private/
  supervision/
    drafts/
      550e8400-e29b-41d4-a716-446655440000.json
      ...
  supervision_index.db    # Metadata for fast queries
```

**Pros:**
- Easy to inspect individual files
- Simple backup (copy directory)

**Cons:**
- ❌ Complex querying (need to parse multiple files)
- ❌ No atomic updates across files
- ❌ File I/O overhead for list operations
- ❌ Race conditions with concurrent access
- ❌ Still need SQLite for index (dual storage)
- ❌ More code complexity

---

## Rationale for Selection

### Why SQLite Database?

1. **Consistency with Existing Architecture**
   - Follows pattern established in Phase 2-3 (accounts.db)
   - Reuses schema versioning infrastructure
   - Same migration patterns

2. **Query Performance**
   - List drafts by supervisee: `SELECT ... WHERE supervisee = ?`
   - Filter by status: `SELECT ... WHERE status = 'draft'`
   - Date range queries: `SELECT ... WHERE visit_date BETWEEN ? AND ?`
   - All indexed for O(log n) performance

3. **Data Integrity**
   - Foreign keys ensure supervisor/supervisee exist
   - CHECK constraints enforce valid status values
   - CASCADE delete removes orphaned action items
   - Transactions ensure atomic updates

4. **Simplicity**
   - Single database file
   - Standard SQL operations
   - No file management complexity
   - Existing backup patterns apply

5. **Scalability**
   - SQLite handles thousands of records efficiently
   - Indexes scale logarithmically
   - B-tree storage optimized for reads
   - Reasonable for single-facility deployment

---

## Implementation Details

### Database Location
```python
# From config.storage.root (default: .private/)
supervision_db = config.storage.root / 'supervision.db'
```

### Schema Versioning
Following `backend/app/core/storage.py` pattern:

```python
class SupervisionSchemaVersion:
    V1 = 1  # Initial schema

def init_supervision_db(db_path: Path) -> None:
    """Initialize supervision database with schema versioning."""
    # Check existing version
    # Run migrations if needed
    # Initialize v1 schema if fresh
```

### Initialization on Startup
```python
# In backend/app/core/storage.py or new supervision_storage.py
def init_supervision_storage(config: Config) -> Path:
    """Initialize supervision storage and return database path."""
    db_path = config.storage.root / 'supervision.db'
    init_supervision_db(db_path)
    return db_path
```

### Service Access Pattern
```python
# In backend/app/services/supervision/repository.py
import sqlite3
from pathlib import Path

class SupervisionRepository:
    def __init__(self, db_path: Path):
        self.db_path = db_path
    
    def create_draft(self, draft_data: dict) -> str:
        """Create new supervision draft, return draft ID."""
        conn = sqlite3.connect(self.db_path)
        try:
            # INSERT into supervision_drafts
            # INSERT action items if present
            conn.commit()
            return draft_id
        finally:
            conn.close()
```

---

## Migration Strategy

### Schema Version Table
```sql
CREATE TABLE schema_version (
    version INTEGER NOT NULL,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
```

### Future Migrations
- v1 → v2: Add comments table (WP-07I)
- v2 → v3: Add export templates (WP-07J)

---

## Backup and Recovery

### Backup
- Copy `supervision.db` file to backup location
- Include in existing backup procedures
- Consider WAL mode for concurrent backups

### Recovery
- Restore `supervision.db` from backup
- Schema version checked on startup
- Automatic migrations applied if needed

---

## Performance Considerations

### Expected Load
- Single facility: ~10-50 supervision reports/month
- Read-heavy workload (list/view drafts)
- Writes are infrequent (create/update drafts)

### Optimization
- Indexes on status, supervisee, supervisor, visit_date
- Prepared statements for common queries
- Connection pooling not needed (FastAPI handles concurrency)

### Benchmarks (Expected)
- Create draft: < 10ms
- List drafts: < 20ms (with indexes)
- Get draft with action items: < 5ms
- Update draft: < 10ms

---

## Security Considerations

### Access Control
- Database file readable only by application user
- No direct database access from frontend
- All access through API with authorization checks

### Data Privacy
- Sensitive performance data
- Authorization enforced at API layer
- Audit trail via existing audit system

### Injection Prevention
- Parameterized queries only
- No string concatenation for SQL
- Input validation at API layer

---

## Alternative Considered: Document Storage Pattern

For context, Phase 7 Module 2 (Documents) uses a different pattern:
- Files stored in configured directory
- Metadata in SQLite for fast queries
- Suitable for binary files (PDF, DOCX)

Supervision drafts are **not** binary files:
- Structured data (not documents)
- Frequent queries and filters
- Relational data (action items)
- Pure SQLite is more appropriate

---

## Conclusion

SQLite database with schema versioning is the optimal choice for supervision storage:
- ✅ Aligns with existing patterns
- ✅ Efficient querying and filtering
- ✅ Data integrity guarantees
- ✅ Simple implementation
- ✅ Scalable for expected load

This decision establishes the foundation for WP-07H and supports future work packages (WP-07I comments, WP-07J export).
