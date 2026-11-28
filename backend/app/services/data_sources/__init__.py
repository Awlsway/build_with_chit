"""Data sources service package.

Supports all 18 MIS/LMIS tables from old demo investigation:
- MIS: 12 tables (3 required + 9 optional)
- LMIS: 6 tables (5 required + 1 optional)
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
]

