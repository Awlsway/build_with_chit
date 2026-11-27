"""MIS (Clinical) data reader.

Read-only adapter for MIS Access databases.
Supports all 12 MIS tables (3 required + 9 optional) from old demo investigation.
"""
from typing import List, Dict, Any, Tuple, Set
import pyodbc
from .connection import AccessConnection, read_tables, get_table_counts, normalize_table_name


# MIS shape validation: these 3 tables must be present to classify as MIS
MIS_SHAPE_REQUIRED = ['01Client', '02IService', '05HIV']

# All MIS tables (required + optional)
MIS_ALL_TABLES = [
    # Required (shape validation)
    '01Client',
    '02IService',
    '05HIV',
    # Optional
    '03RService',
    '04HEService',
    'PE',
    'ICG',
    'PSEA',
    '34CBS_testing',
    '35CBS_tester',
    '33Testing',
    'DimRisk'
]


class MISReader:
    """Read-only MIS database reader."""

    def __init__(self, path: str, password: str = ''):
        """Initialize MIS reader.

        Args:
            path: Absolute path to MIS .accdb or .mdb file
            password: Optional database password
        """
        self.connection_manager = AccessConnection(path, password)
        self.shape_required = MIS_SHAPE_REQUIRED
        self.all_tables = MIS_ALL_TABLES

    def validate_shape(self, available_tables: Set[str]) -> bool:
        """Validate MIS shape (required tables present).

        Args:
            available_tables: Set of normalized available table names

        Returns:
            True if valid MIS shape (has all 3 required tables)
        """
        required_normalized = [normalize_table_name(t) for t in self.shape_required]
        return all(norm in available_tables for norm in required_normalized)

    def identify_missing_tables(
        self,
        available_tables: Set[str]
    ) -> Tuple[List[str], List[str]]:
        """Identify which MIS tables are present and which are missing.

        Args:
            available_tables: Set of normalized available table names

        Returns:
            Tuple of (present_tables, missing_tables)
        """
        present = []
        missing = []

        for table in self.all_tables:
            if normalize_table_name(table) in available_tables:
                present.append(table)
            else:
                missing.append(table)

        return present, missing

    def validate_schema(self, connection: pyodbc.Connection) -> Tuple[List[str], List[str]]:
        """Validate required tables and identify optional missing tables.

        Args:
            connection: Open pyodbc connection

        Returns:
            Tuple of (present_tables, warnings)

        Raises:
            ValueError: Missing required shape tables (blocks load with 400)
        """
        warnings = []

        # Get available tables
        available_tables = self.connection_manager.get_table_names(connection)

        # Validate shape
        if not self.validate_shape(available_tables):
            missing_shape = [
                t for t in self.shape_required
                if normalize_table_name(t) not in available_tables
            ]
            raise ValueError(
                f'Invalid MIS database: missing required tables {missing_shape}. '
                f'MIS databases must have: {", ".join(self.shape_required)}'
            )

        # Identify present and missing tables
        present, missing = self.identify_missing_tables(available_tables)

        # Generate warnings for missing optional tables
        missing_optional = [t for t in missing if t not in self.shape_required]
        for table in missing_optional:
            warnings.append(f'Optional MIS table missing: {table}')

        return present, warnings

    def read(self) -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
        """Read MIS data.

        Returns:
            Tuple of (data, evidence)
            - data: {table_name: [row_dicts]} for present tables only
            - evidence: metadata including sha256, schema, counts, warnings

        Raises:
            ValueError: Validation failed (missing required shape tables)
            pyodbc.Error: Database read failed
            RuntimeError: File hash changed during read
        """
        connection = None

        try:
            # Open connection (must be called from worker thread)
            connection = self.connection_manager.open()

            # Validate schema and get present tables
            present_tables, warnings = self.validate_schema(connection)

            # Read all present tables
            data, schema = read_tables(connection, present_tables)

            # Verify file unchanged
            self.connection_manager.verify_unchanged()

            # Build evidence
            evidence = {
                'sha256': self.connection_manager._initial_hash,
                'unchanged': True,
                'schema': schema,
                'counts': get_table_counts(data),
                'warnings': warnings,
                'sourceIdentity': self.connection_manager.source_identity,
                'presentTables': present_tables
            }

            return data, evidence

        finally:
            # Explicit cleanup
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass  # Best effort cleanup


def read_mis(path: str, password: str = '') -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
    """Convenience function to read MIS database.

    Args:
        path: Absolute path to MIS database
        password: Optional database password

    Returns:
        Tuple of (data, evidence)
    """
    reader = MISReader(path, password)
    return reader.read()


# Export required tables for shape validation
MIS_REQUIRED_TABLES = MIS_SHAPE_REQUIRED
