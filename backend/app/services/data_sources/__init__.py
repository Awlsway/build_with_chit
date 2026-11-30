"""Data sources service package.

Supports all MIS/LMIS tables with loading orchestration:
- WP-04A: Read-only adapters (MIS: 13 tables, LMIS: 7 tables)
- WP-04B: Snapshot management and background loading
"""

from .connection import (
    AccessConnection,
    read_tables,
    get_table_counts,
    normalize_table_name,
    find_table_match
)
from .mis_reader import (
    MISReader,
    read_mis,
    MIS_REQUIRED_TABLES,
    MIS_ALL_TABLES,
    MIS_SHAPE_REQUIRED
)
from .lmis_reader import (
    LMISReader,
    read_lmis,
    LMIS_REQUIRED_TABLES,
    LMIS_ALL_TABLES,
    LMIS_SHAPE_REQUIRED,
    LMIS_TABLE_ALIASES
)
from .snapshot import (
    DataSnapshot,
    create_empty_snapshot,
    create_snapshot_with_pair,
    create_snapshot_with_mis,
    create_snapshot_with_lmis
)
from .state_manager import (
    StateManager,
    get_state_manager,
    reset_state_manager
)
from .loader import (
    DataLoader,
    LoadOperation,
    get_data_loader,
    reset_data_loader
)

__all__ = [
    'AccessConnection',
    'read_tables',
    'get_table_counts',
    'normalize_table_name',
    'find_table_match',
    'MISReader',
    'read_mis',
    'MIS_REQUIRED_TABLES',
    'MIS_ALL_TABLES',
    'MIS_SHAPE_REQUIRED',
    'LMISReader',
    'read_lmis',
    'LMIS_REQUIRED_TABLES',
    'LMIS_ALL_TABLES',
    'LMIS_SHAPE_REQUIRED',
    'LMIS_TABLE_ALIASES',
    # WP-04B: Snapshot and loading
    'DataSnapshot',
    'create_empty_snapshot',
    'create_snapshot_with_pair',
    'create_snapshot_with_mis',
    'create_snapshot_with_lmis',
    'StateManager',
    'get_state_manager',
    'reset_state_manager',
    'DataLoader',
    'LoadOperation',
    'get_data_loader',
    'reset_data_loader',
]

