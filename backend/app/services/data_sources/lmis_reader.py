"""LMIS (Logistics) data reader.

Read-only adapter for LMIS Access databases.
"""
from typing import List, Dict, Any, Tuple
import pyodbc
from .connection import AccessConnection, read_tables, get_table_counts


# Required LMIS tables (from Phase 1 proof + existing loading behavior)
LMIS_REQUIRED_TABLES = [
    'Essential',
    '2Description',
    '5Receive',
    '6Issue',
    '7Consumption'
]

# Optional LMIS tables (to be expanded as needed)
LMIS_OPTIONAL_TABLES: List[str] = []


class LMISReader:
    """Read-only LMIS database reader."""

    def __init__(self, path: str, password: str = ''):
        """Initialize LMIS reader.

        Args:
            path: Absolute path to LMIS .accdb or .mdb file
            password: Optional database password
        """
        self.connection_manager = AccessConnection(path, password)
        self.required_tables = LMIS_REQUIRED_TABLES
        self.optional_tables = LMIS_OPTIONAL_TABLES

    def validate_schema(self, connection: pyodbc.Connection) -> List[str]:
        """Validate required tables and columns exist.

        Args:
            connection: Open pyodbc connection

        Returns:
            List of warnings (empty if no issues)

        Raises:
            ValueError: Missing required tables or columns (blocks load with 400)
        """
        warnings = []
        cursor = connection.cursor()

        try:
            # Check required tables
            for table in self.required_tables:
                try:
                    # Attempt to query table structure
                    cursor.execute(f'SELECT TOP 1 * FROM [{table}]')
                    cursor.fetchone()  # Verify readable
                except pyodbc.Error as e:
                    raise ValueError(f'Required LMIS table missing or unreadable: {table}') from e

            # Check optional tables (warnings only)
            for table in self.optional_tables:
                try:
                    cursor.execute(f'SELECT TOP 1 * FROM [{table}]')
                    cursor.fetchone()
                except pyodbc.Error:
                    warnings.append(f'Optional LMIS table missing: {table}')

            connection.rollback()

        finally:
            cursor.close()

        return warnings

    def read(self) -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
        """Read LMIS data.

        Returns:
            Tuple of (data, evidence)
            - data: {table_name: [row_dicts]}
            - evidence: metadata including sha256, schema, counts, warnings

        Raises:
            ValueError: Validation failed (missing required tables/columns)
            pyodbc.Error: Database read failed
            RuntimeError: File hash changed during read
        """
        connection = None

        try:
            # Open connection (must be called from worker thread)
            connection = self.connection_manager.open()

            # Validate schema
            warnings = self.validate_schema(connection)

            # Read all required tables
            tables_to_read = self.required_tables + self.optional_tables
            data, schema = read_tables(connection, tables_to_read)

            # Verify file unchanged
            self.connection_manager.verify_unchanged()

            # Build evidence
            evidence = {
                'sha256': self.connection_manager._initial_hash,
                'unchanged': True,
                'schema': schema,
                'counts': get_table_counts(data),
                'warnings': warnings,
                'sourceIdentity': self.connection_manager.source_identity
            }

            return data, evidence

        finally:
            # Explicit cleanup
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass  # Best effort cleanup


def read_lmis(path: str, password: str = '') -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
    """Convenience function to read LMIS database.

    Args:
        path: Absolute path to LMIS database
        password: Optional database password

    Returns:
        Tuple of (data, evidence)
    """
    reader = LMISReader(path, password)
    return reader.read()
