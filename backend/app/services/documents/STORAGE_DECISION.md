# Document Storage Backend Decision

**Date:** 2026-12-08  
**Work Package:** WP-07E (Documents Browse, Search, and Download)  
**Decision Made By:** Claude Code

---

## Decision

**Selected Approach:** Option A - Filesystem-based storage

---

## Options Considered

### Option A: Filesystem-based Storage
- Documents stored in configured directory (e.g., `.private/documents/`)
- Metadata in SQLite database
- Files named with UUIDs internally, original filename in metadata
- Subdirectories organized by category or date

**Pros:**
- Simple, proven pattern
- Matches existing codebase patterns (config.toml storage paths)
- Better performance for large files
- Easier debugging (can inspect files directly)
- Standard practice for document management systems
- Easier backup/restore (separate files from database)
- No size limitations (SQLite BLOB has practical limits)

**Cons:**
- Requires filesystem permissions management
- Two-phase operations (file + metadata)
- Potential for orphaned files if cleanup fails

### Option B: Database-based Storage
- Documents as BLOBs in SQLite
- All metadata in same database
- Single atomic operations

**Pros:**
- Atomic operations (file + metadata together)
- Single backup target
- No filesystem permissions needed
- Transactional guarantees

**Cons:**
- Poor performance for large files
- Database size growth (harder to manage)
- Memory pressure when serving files
- SQLite BLOB practical limit (~2GB, but performance degrades much earlier)
- Not standard practice for document management
- Harder to inspect/debug

---

## Rationale

Option A (Filesystem-based) was selected because:

1. **Consistency with Existing Patterns:**
   - All existing storage in this project uses filesystem paths from config.toml
   - `state_root`, `accounts_db`, `audit_db` all use filesystem paths
   - Maintaining consistency reduces cognitive overhead

2. **Performance:**
   - Direct file serving is significantly faster than BLOB extraction
   - No memory pressure from loading entire files into memory
   - Streaming support is straightforward

3. **Scalability:**
   - No practical file size limits (filesystem supports much larger files than SQLite BLOBs)
   - Database remains small and fast (only metadata)
   - Can move to network storage (NAS, S3) later without schema changes

4. **Operational Simplicity:**
   - Files can be inspected/verified directly on disk
   - Backup strategies are well-understood (separate file backup + DB backup)
   - Disaster recovery is simpler (restore files + restore DB)

5. **Security:**
   - File permissions can be set at OS level
   - Easier to integrate with antivirus/scanning tools
   - Clear separation between metadata (DB) and content (filesystem)

6. **Industry Standard:**
   - Most document management systems use filesystem storage
   - Well-documented patterns and best practices available
   - Aligns with expectations for maintenance/operations

---

## Implementation Details

### Storage Structure

```
.private/
└── documents/
    ├── metadata.db          # Document metadata database
    └── files/
        ├── 2026/            # Year-based organization
        │   ├── 12/          # Month-based organization
        │   │   ├── <uuid1>.pdf
        │   │   ├── <uuid2>.docx
        │   │   └── ...
        │   └── ...
        └── ...
```

### Metadata Schema (SQLite)

```sql
CREATE TABLE documents (
    id TEXT PRIMARY KEY,                    -- UUID
    filename TEXT NOT NULL,                 -- Original filename
    category TEXT NOT NULL,                 -- reports|policies|forms|other
    description TEXT,
    uploader TEXT NOT NULL,                 -- Username who uploaded
    upload_date TEXT NOT NULL,              -- ISO8601 timestamp
    file_size INTEGER NOT NULL,             -- Bytes
    mime_type TEXT NOT NULL,                -- application/pdf, etc.
    storage_path TEXT NOT NULL,             -- Relative path: 2026/12/uuid.pdf
    tags TEXT,                              -- JSON array of tags
    deleted INTEGER DEFAULT 0,              -- Soft delete flag
    deleted_at TEXT,                        -- When deleted
    deleted_by TEXT                         -- Who deleted
);

CREATE INDEX idx_category ON documents(category);
CREATE INDEX idx_uploader ON documents(uploader);
CREATE INDEX idx_upload_date ON documents(upload_date);
CREATE INDEX idx_deleted ON documents(deleted);

-- Full-text search table
CREATE VIRTUAL TABLE documents_fts USING fts5(
    filename,
    description,
    tags,
    content=documents,
    content_rowid=rowid
);
```

### Security Measures

1. **Filename Sanitization:** Use UUIDs internally, never trust user-provided filenames for storage
2. **Path Validation:** All file operations validate paths are within allowed directory
3. **Type Validation:** Whitelist allowed MIME types (PDF, DOC, DOCX, XLS, XLSX, PNG, JPG)
4. **Size Limits:** Enforce maximum file size (50MB default)
5. **Authorization:** Every read/download requires permission check
6. **Audit Trail:** Log all document operations (upload, view, download, delete)

### Orphan Prevention

- Use database transactions with file operations
- Implement cleanup job to remove orphaned files (files without metadata records)
- Implement cleanup job to remove orphaned records (metadata without files)

---

## Future Considerations

If requirements change significantly (e.g., need for distributed storage, cloud storage, or very high transaction volumes), this decision can be revisited. The service layer abstraction allows migration to a different backend without changing API contracts.

Potential future enhancements:
- Cloud storage backend (S3, Azure Blob)
- Content versioning
- File deduplication
- Advanced search (OCR, content extraction)
- Thumbnail generation
- Virus scanning integration

---

## References

- Phase 2 storage patterns: `backend/app/core/storage.py`
- Configuration: `config.toml` [storage] section
- Existing file serving: `backend/app/api/exports.py`
