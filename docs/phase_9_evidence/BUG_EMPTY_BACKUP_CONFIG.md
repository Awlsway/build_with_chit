# Critical Bug: Empty Backup Data Source Configuration

**Discovered:** 2026-12-11 14:35 MST  
**Severity:** CRITICAL  
**Status:** OPEN  
**Blocks:** UAT-02, UAT-03, UAT-04  

---

## Summary

The backup service initialization in `backend/app/main_v2.py` creates an empty data source configuration list, causing all backup operations to fail immediately. No data sources are configured for backup, so the capture orchestrator has nothing to capture.

## Impact

- All manual backup triggers fail immediately
- All scheduled backups will fail
- UAT cannot be completed
- Production deployment would have non-functional backup system

## Root Cause

**File:** `backend/app/main_v2.py`  
**Lines:** 215-230  
**Function:** `backup_callback(backup_id: str)`

The `configs` list is hardcoded as empty:

```python
def backup_callback(backup_id: str):
    """Execute backup operation."""
    from .services.data_sources.models import DataSourceConfig
    try:
        # Get data source configurations (empty list if none configured)
        configs: List[DataSourceConfig] = []  # ❌ PROBLEM: Empty list

        # Get current outreach schema version from config
        outreach_schema_version = 1  # Phase 9 initial version

        # Trigger capture orchestration
        result = capture_orchestrator.capture_backup(
            configs=configs,
            outreach_schema_version=outreach_schema_version
        )
```

## Error Manifestation

**API Response:**
```json
{
    "current_job": {
        "status": "idle",
        "error_message": "CaptureOrchestrator.capture_backup() missing 1 required positional argument: 'outreach_schema_version'"
    }
}
```

**Note:** The error message is misleading. The actual issue is the empty configs list, but the error reporting makes it appear as a signature mismatch.

## Available Data Sources

Based on `DataGroup` enum and existing database files:

| Database | Path | Size | Group | Required? |
|----------|------|------|-------|-----------|
| accounts.db | .private/accounts.db | (not checked) | ACCOUNTS | Yes |
| audit.db | .private/audit.db | 36K | ACCOUNTS or separate | No |
| supervision.db | .private/supervision.db | 60K | SUPERVISION | No |
| outreach.db | .private/outreach.db | 0 bytes | OUTREACH | No |

## Proposed Fix

Replace the empty configs list with proper data source configuration:

```python
def backup_callback(backup_id: str):
    """Execute backup operation."""
    from pathlib import Path
    from .services.backup.capture_orchestrator import DataSourceConfig
    from .services.backup.archive_format import DataGroup
    
    try:
        # Configure data sources for backup
        configs = [
            # Identity and authentication database (required)
            DataSourceConfig(
                group=DataGroup.ACCOUNTS,
                enabled=True,
                required=True,
                source_paths=[Path('.private/accounts.db')],
                capture_type='sqlite'
            ),
            # Audit log database (optional but recommended)
            DataSourceConfig(
                group=DataGroup.ACCOUNTS,  # or create AUDIT group
                enabled=True,
                required=False,
                source_paths=[Path('.private/audit.db')],
                capture_type='sqlite'
            ),
            # Supervision database (optional)
            DataSourceConfig(
                group=DataGroup.SUPERVISION,
                enabled=True,
                required=False,
                source_paths=[Path('.private/supervision.db')],
                capture_type='sqlite'
            ),
            # Outreach database (optional, may be empty)
            DataSourceConfig(
                group=DataGroup.OUTREACH,
                enabled=True,
                required=False,
                source_paths=[Path('.private/outreach.db')],
                capture_type='sqlite'
            )
        ]

        # Get current outreach schema version from config
        outreach_schema_version = 1  # Phase 9 initial version

        # Trigger capture orchestration
        result = capture_orchestrator.capture_backup(
            configs=configs,
            outreach_schema_version=outreach_schema_version
        )
        
        # ... rest of the function unchanged
```

## Alternative: Dynamic Configuration

For better maintainability, consider loading configuration from settings:

```python
def _load_backup_configs() -> List[DataSourceConfig]:
    """Load backup data source configurations."""
    from pathlib import Path
    from .services.backup.capture_orchestrator import DataSourceConfig
    from .services.backup.archive_format import DataGroup
    
    base_path = Path('.private')
    configs = []
    
    # Always include accounts (required)
    accounts_path = base_path / 'accounts.db'
    if accounts_path.exists():
        configs.append(DataSourceConfig(
            group=DataGroup.ACCOUNTS,
            enabled=True,
            required=True,
            source_paths=[accounts_path],
            capture_type='sqlite'
        ))
    
    # Optional: audit logs
    audit_path = base_path / 'audit.db'
    if audit_path.exists():
        configs.append(DataSourceConfig(
            group=DataGroup.ACCOUNTS,
            enabled=True,
            required=False,
            source_paths=[audit_path],
            capture_type='sqlite'
        ))
    
    # Optional: supervision
    supervision_path = base_path / 'supervision.db'
    if supervision_path.exists():
        configs.append(DataSourceConfig(
            group=DataGroup.SUPERVISION,
            enabled=True,
            required=False,
            source_paths=[supervision_path],
            capture_type='sqlite'
        ))
    
    # Optional: outreach (may be empty)
    outreach_path = base_path / 'outreach.db'
    if outreach_path.exists():
        configs.append(DataSourceConfig(
            group=DataGroup.OUTREACH,
            enabled=True,
            required=False,
            source_paths=[outreach_path],
            capture_type='sqlite'
        ))
    
    return configs

# Then in backup_callback:
def backup_callback(backup_id: str):
    """Execute backup operation."""
    try:
        configs = _load_backup_configs()
        
        if not configs:
            raise ValueError("No data sources configured for backup")
        
        # ... rest of function
```

## Testing After Fix

1. **Unit Test:**
   ```python
   def test_backup_configs_not_empty():
       configs = _load_backup_configs()
       assert len(configs) > 0, "At least accounts.db must be configured"
       assert any(c.required for c in configs), "At least one required source"
   ```

2. **Manual Test:**
   - Restart backend
   - Trigger manual backup via API
   - Monitor status - should show progress
   - Verify backup file created in `.private/backups/`
   - Check catalog for entry

3. **Re-run UAT:**
   - UAT-02: Manual backup trigger
   - UAT-03: Backup history and catalog
   - UAT-04: Archive validation

## Prevention

Add startup validation to catch this earlier:

```python
# In main_v2.py startup
if ENABLE_BACKUP_SERVICES:
    # ... initialization code ...
    
    # Validate configuration
    test_configs = _load_backup_configs()
    if not test_configs:
        logger.error("CRITICAL: No backup data sources configured")
        raise RuntimeError("Backup services enabled but no data sources configured")
    
    logger.info(f"Backup configured for {len(test_configs)} data sources")
```

## Related Files

- `backend/app/main_v2.py` - Needs fix
- `backend/app/services/backup/capture_orchestrator.py` - Defines DataSourceConfig
- `backend/app/services/backup/archive_format.py` - Defines DataGroup enum
- `backend/tests/unit/backup/test_capture.py` - Test examples

## Commit History

This bug was introduced when the backup callback was updated to use the new signature with `configs` and `outreach_schema_version` parameters, but the TODO comment to populate the configs list was never addressed:

```python
# Get data source configurations (empty list if none configured)
configs: List[DataSourceConfig] = []  # TODO: This was never implemented
```

The comment suggests this was meant to be filled in later but was missed during integration.

---

**Next Steps:**
1. Apply proposed fix
2. Test manually
3. Re-run UAT-02, UAT-03, UAT-04
4. Update UAT results document
5. Commit fix with clear message
