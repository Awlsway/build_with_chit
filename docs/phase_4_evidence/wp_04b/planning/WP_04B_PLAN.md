# WP-04B Implementation Plan - Startup Loading & Responsiveness

**Work Package:** WP-04B  
**Branch:** phase-04/claude/wp-04b  
**Started:** 29 November 2026  
**Autonomy:** Level B (autonomous development)

---

## Objective

Build first complete slice: automatic startup pair loading with responsiveness measurement.

---

## Key Requirements from Execution Plan

### 1. Service Layer Components
- ✅ Read-only adapters (WP-04A complete)
- ⏳ Automatic startup loading orchestration
- ⏳ Dataset preparation and publication
- ⏳ Source validation (schema, year matching)
- ⏳ Snapshot mechanism (Decision 8: immutable versioned snapshots)
- ⏳ State coordinator

### 2. API Endpoints
- ⏳ GET /api/data-sources - Discover safe source folders
  - Response: `folders`, `exists`, `misFolderExists`, `lmisFolderExists`, `mis`, `lmis`, `invalid`
  - File entries: `fileName`, `kind`, `size`, `modifiedAt`
  - Invalid entries: `fileName`, `reason`

### 3. Responsiveness Requirements
- ⏳ Non-blocking loading (Decision 11: worker thread with COM)
- ⏳ Measure login/status latency during actual loading
- ⏳ Propose responsiveness criterion from measurements
- ⏳ Login available during loading
- ⏳ Status/APIs responsive during loading

### 4. Acceptance Criteria
- Automatic startup loading works when config valid
- Failed startup preserves previous state (or leaves clean state at first startup)
- GET /api/data-sources returns correct structure
- Status shows loaded sources
- Login available during loading (measured)
- Status/APIs responsive during loading (measured)
- Responsiveness criterion defined and met
- No stale results published
- Tests pass

---

## Technical Decisions to Implement

### Decision 8: Snapshot Mechanism
```python
# Immutable versioned snapshots
class DataSnapshot:
    version: int
    timestamp: datetime
    mis_data: Dict[str, List[Dict]]
    lmis_data: Dict[str, List[Dict]]
    mis_evidence: Dict
    lmis_evidence: Dict
    cutoff: Optional[CutoffState]
    
# Atomic swap
current_snapshot = DataSnapshot(...)
# API requests read from current_snapshot (no locks)
```

### Decision 11: Worker Thread with COM
```python
# ADO operations require thread-affinity COM
import threading
from backend.app.repositories.windows_automation import initialize_com

def load_worker():
    initialize_com()  # COM per thread
    # Read databases
    # Prepare snapshot
    # Atomically swap
```

### Decision 9: Bounded Queue
```python
# Max 2 pending load operations
# Queue at execution time snapshot version
# Reject if stale
```

---

## Implementation Structure

### Phase 1: Core Snapshot & State Management
**Files to create:**
- `backend/app/services/data_sources/snapshot.py` - Immutable snapshot model
- `backend/app/services/data_sources/state_manager.py` - Thread-safe state coordinator
- `backend/app/services/data_sources/loader.py` - Loading orchestration

**Key Classes:**
```python
class DataSnapshot:
    """Immutable versioned snapshot of loaded data."""
    version: int
    timestamp: datetime
    mis: Optional[Dict]
    lmis: Optional[Dict]
    cutoff: Optional[Dict]

class StateManager:
    """Thread-safe state coordinator with atomic swaps."""
    _current: Optional[DataSnapshot] = None
    _lock: threading.Lock
    
    def get_snapshot(self) -> Optional[DataSnapshot]:
        """Read current snapshot (no lock required)."""
    
    def swap_snapshot(self, new: DataSnapshot) -> None:
        """Atomically swap to new snapshot."""

class DataLoader:
    """Loading orchestration with worker thread."""
    def __init__(self, state_manager: StateManager):
        self._state = state_manager
        self._worker: Optional[threading.Thread] = None
    
    def load_startup_sources(self, mis_path, lmis_path, passwords):
        """Load configured sources in background."""
```

### Phase 2: Source Discovery API
**Files to create:**
- `backend/app/api/routes/data_sources.py` - GET /api/data-sources endpoint

**Implementation:**
```python
from backend.app.core.config import get_config
from pathlib import Path

@router.get('/data-sources')
async def discover_sources(
    current_user: User = Depends(require_clinical_access)
):
    config = get_config()
    
    # Discover from configured folders
    mis_folder = Path(config.source.mis_path).parent if config.source.mis_path else None
    lmis_folder = Path(config.source.lmis_path).parent if config.source.lmis_path else None
    
    # List .accdb/.mdb files
    # Classify by folder (mis vs lmis)
    # Validate basic structure
    
    return {
        'folders': {...},
        'exists': ...,
        'misFolderExists': ...,
        'lmisFolderExists': ...,
        'mis': [...],
        'lmis': [...],
        'invalid': [...]
    }
```

### Phase 3: Startup Integration
**Files to modify:**
- `backend/app/main.py` - Startup event handler

**Implementation:**
```python
@app.on_event('startup')
async def startup_loading():
    """Load configured sources if available."""
    config = get_config()
    
    if config.source.mis_path and config.source.lmis_path:
        # Start background loading
        loader = get_data_loader()
        loader.load_startup_sources(
            mis_path=config.source.mis_path,
            lmis_path=config.source.lmis_path,
            mis_password=config.source.mis_password,
            lmis_password=config.source.lmis_password
        )
```

### Phase 4: Responsiveness Measurement
**Files to create:**
- `backend/tests/test_responsiveness.py` - Measure during actual loading

**Tests:**
```python
def test_login_responsive_during_loading():
    """Login available during background loading."""
    # Start load operation
    # Issue login request
    # Measure response time
    # Assert < threshold

def test_status_responsive_during_loading():
    """Status endpoint responsive during loading."""
    # Start load operation
    # Issue GET /api/status requests
    # Measure response times
    # Assert < threshold
```

---

## Configuration Requirements

### Current Config (Phase 2)
```toml
[app]
reporting_year = 2026

[source]
mis_path = "D:/LAN/data/MIS/current.accdb"
lmis_path = "D:/LAN/data/LMIS/current.accdb"
# Passwords from environment variables only
```

### Discovery Behavior
- If `mis_path` configured: discover from parent folder
- If not configured: discovery returns empty
- Never arbitrary filesystem access
- Security: approved folders only (from config)

---

## Testing Strategy

### Unit Tests
- Snapshot immutability
- State manager atomic swaps
- Loader orchestration
- Discovery file classification

### Integration Tests
- Startup loading with valid config
- Startup loading with invalid config
- Failed load preserves previous state
- Discovery API response structure

### Responsiveness Tests (New)
- Login during loading (actual measurement)
- Status during loading (actual measurement)
- Propose criterion from measurements

---

## Acceptance Verification

| Criterion | Test | Evidence |
|-----------|------|----------|
| Automatic startup loading works | Integration test | Load log, snapshot version |
| Failed startup preserves state | Failure test | Previous snapshot retained |
| GET /api/data-sources correct | API test | Response schema match |
| Status shows loaded sources | API test | Snapshot metadata visible |
| Login responsive during load | Responsiveness test | Latency < threshold |
| Status responsive during load | Responsiveness test | Latency < threshold |
| Criterion defined | Measurement analysis | Documented threshold |
| No stale results | Concurrency test | Version check prevents |
| Tests pass | pytest run | All WP-04B tests green |

---

## Implementation Order

1. **Snapshot & State Management** (Core foundation)
   - DataSnapshot model
   - StateManager with atomic swaps
   - Unit tests

2. **Worker Thread Loader** (Background loading)
   - DataLoader with threading
   - COM initialization per thread
   - Integration with WP-04A readers

3. **Discovery API** (GET /api/data-sources)
   - File discovery from config folders
   - Classification and validation
   - API endpoint and tests

4. **Startup Integration** (Automatic loading)
   - FastAPI startup event
   - Background loader invocation
   - Configuration-driven

5. **Responsiveness Measurement** (Criterion)
   - Measure during actual load
   - Analyze latencies
   - Propose threshold
   - Document criterion

---

## Known Constraints

- **ADO/COM:** Must run on worker thread with COM initialized
- **Windows-only:** Native testing requires Windows + ACE driver
- **Thread safety:** Snapshot reads lock-free, writes use lock
- **Configuration:** Source paths from TOML, passwords from env vars
- **Security:** No arbitrary filesystem access, approved folders only

---

## Dependencies

- ✅ WP-04A: Read-only adapters (complete)
- ✅ Phase 2: Configuration system (complete)
- ✅ Phase 3: Authentication/authorization (complete)
- ⏳ WP-04C: Manual loading (not needed yet)

---

## Next Steps

1. Create snapshot.py with DataSnapshot model
2. Create state_manager.py with thread-safe coordinator
3. Create loader.py with worker thread orchestration
4. Implement GET /api/data-sources endpoint
5. Add startup loading to main.py
6. Write tests (unit, integration, responsiveness)
7. Measure and document responsiveness criterion
8. Update documentation

---

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
