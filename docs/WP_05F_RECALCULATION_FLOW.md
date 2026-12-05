# WP-05F Recalculation Flow Documentation

## Overview

WP-05F implements automatic frontend refresh when backend data changes.
Two trigger types: data loading and cutoff updates.

## Architecture

**Components:**
1. **Phase 4 StateManager**: Manages versioned immutable snapshots
2. **Phase 5 API Endpoints**: Serve calculation results from current snapshot
3. **Phase 5 Frontend Hook**: Polls snapshot version and triggers refresh
4. **Phase 5 Cutoff API**: Updates cutoff state with new snapshot

## Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│ Trigger: Data Loading (Phase 4)                                 │
├─────────────────────────────────────────────────────────────────┤
│ 1. User action or startup triggers load                         │
│ 2. DataLoader loads MIS/LMIS in background worker thread       │
│ 3. On success: create_next_snapshot(mis_data, lmis_data, ...)  │
│ 4. StateManager.swap_snapshot(new_snapshot)                     │
│ 5. Snapshot version increments (e.g., v3 → v4)                 │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Trigger: Cutoff Update (Phase 5 WP-05F)                        │
├─────────────────────────────────────────────────────────────────┤
│ 1. Admin calls POST /api/cutoff with new cutoff config         │
│ 2. create_next_snapshot(cutoff=new_cutoff) [preserves data]    │
│ 3. StateManager.swap_snapshot(new_snapshot)                     │
│ 4. Snapshot version increments (e.g., v4 → v5)                 │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Detection: Frontend Polling (Phase 5 WP-05F)                   │
├─────────────────────────────────────────────────────────────────┤
│ 1. useSnapshotVersion() hook polls /api/data-sources/status    │
│ 2. Polls every 5 seconds (configurable)                        │
│ 3. Detects snapshot.version change (v4 → v5)                   │
│ 4. Hook returns new version to components                       │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Refresh: Component Re-fetch (Phase 5 WP-05F)                   │
├─────────────────────────────────────────────────────────────────┤
│ 1. ClinicalKPITab: useEffect([version, period])                │
│ 2. LogisticsDashboard: useEffect([version])                    │
│ 3. CrossChecksTab: useEffect([version])                        │
│ 4. SohPrintReport: useEffect([version])                        │
│ 5. Each fetches fresh data from API endpoints                  │
│ 6. Calculations run with new snapshot                           │
└─────────────────────────────────────────────────────────────────┘
```

## Implementation Details

### Backend: Snapshot Versioning

**DataSnapshot** (immutable):
```python
@dataclass(frozen=True)
class DataSnapshot:
    version: int                    # Monotonic version number
    mis_data: Optional[Dict]        # MIS tables
    lmis_data: Optional[Dict]       # LMIS tables
    cutoff: Optional[Dict] = None   # Cutoff configuration
```

**StateManager** (thread-safe):
```python
class StateManager:
    def get_snapshot(self) -> DataSnapshot:
        # Lock-free read - concurrent safe
        return self._current
    
    def create_next_snapshot(self, cutoff=None, ...) -> DataSnapshot:
        # Creates new snapshot with version++
        # None parameters preserve current values
        pass
    
    def swap_snapshot(self, new_snapshot):
        # Atomic swap with lock
        # In-flight requests continue using old snapshot
        pass
```

### Frontend: Polling Hook

**useSnapshotVersion()**:
```typescript
function useSnapshotVersion() {
  const [version, setVersion] = useState(0);
  
  useEffect(() => {
    async function checkVersion() {
      const response = await fetch('/api/data-sources/status');
      const status = await response.json();
      setVersion(status.snapshot.version);
    }
    
    checkVersion();
    const interval = setInterval(checkVersion, 5000);
    return () => clearInterval(interval);
  }, []);
  
  return version;
}
```

**Component Usage**:
```typescript
function ClinicalKPITab({period}) {
  const version = useSnapshotVersion();
  const [data, setData] = useState(null);
  
  useEffect(() => {
    // Refetch when version or period changes
    async function loadData() {
      const response = await fetch(`/api/data?period=${period}`);
      setData(await response.json());
    }
    loadData();
  }, [version, period]);
  
  // Render data...
}
```

## API Endpoints

### GET /api/data-sources/status
**Purpose:** Frontend polls this to detect version changes  
**Returns:** `{snapshot: {version: 5, mis: {...}, lmis: {...}}}`  
**Polling Rate:** 5 seconds (frontend configurable)

### POST /api/cutoff
**Purpose:** Update cutoff state (admin only)  
**Request:** `{cutoff: {period: "jan-jun", type: "semester"}}`  
**Returns:** `{success: true, version: 6, message: "..."}`  
**Effect:** Creates new snapshot with version++, triggers frontend refresh

### GET /api/data (and others)
**Purpose:** Serve calculation results  
**Behavior:** Calls `get_state_manager().get_snapshot()` for consistent read  
**Thread Safety:** Lock-free, uses immutable snapshot

## Acceptance Criteria Verification

✅ **Cutoff changes trigger recalculation:**
- POST /api/cutoff creates new snapshot with version++
- Frontend detects version change via polling
- Components refetch data from API endpoints
- Calculations run with updated snapshot

✅ **Loading changes trigger recalculation:**
- DataLoader creates new snapshot with version++
- Same detection and refresh flow as cutoff changes

✅ **Responsiveness maintained:**
- Phase 4 established: lock-free reads, background loading
- Main thread never blocks on data access
- Calculations happen on-demand in API request handlers

✅ **Failed preparation retains accepted data/cutoff state:**
- StateManager.swap_snapshot() is atomic
- If new snapshot creation fails, current snapshot unchanged
- Failed loads don't overwrite good data

## Testing

**Manual Test: Cutoff Update**
```bash
# 1. Load data sources
# 2. View clinical KPIs in browser
# 3. Update cutoff via API:
curl -X POST http://localhost:8000/api/cutoff \
  -H "Content-Type: application/json" \
  -d '{"cutoff": {"period": "jan-jun", "test": true}}'

# 4. Observe:
#    - Response shows new version number
#    - Within 5 seconds, frontend refetches data
#    - New calculations reflect cutoff state
```

**Automated Test:** See backend/tests/integration/test_calculations_api.py

## Performance Characteristics

- **Polling overhead:** 1 HTTP request every 5 seconds (minimal)
- **Snapshot swap:** O(1) atomic pointer swap
- **Memory:** Old snapshots garbage collected when no references remain
- **Concurrency:** Lock-free reads support unlimited concurrent API requests

## Future Enhancements (Phase 6+)

- WebSocket push notifications instead of polling
- Incremental updates for large datasets
- Client-side caching with ETag/Last-Modified
- Optimistic UI updates

---

**Document Version:** 1.0  
**Date:** Current Session  
**Phase:** 5 WP-05F Batch 3
