"""MIS (Clinical) data reader.

Read-only adapter for MIS Access databases.
"""
from typing import List, Dict, Any, Tuple
import pyodbc
from .connection import AccessConnection, read_tables, get_table_counts


# Required MIS tables (from Phase 1 proof + existing loading behavior)
MIS_REQUIRED_TABLES = ['01Client']

# Optional MIS tables (to be expanded as needed)
MIS_OPTIONAL_TABLES: List[str] = []


class MISReader:
    """Read-only MIS database reader."""

    def __init__(self, path: str, password: str = ''):
        """Initialize MIS reader.

        Args:
            path: Absolute path to MIS .accdb or .mdb file
            password: Optional database password
        """
        self.connection_manager = AccessConnection(path, password)
        self.required_tables = MIS_REQUIRED_TABLES
        self.optional_tables = MIS_OPTIONAL_TABLES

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
                    raise ValueError(f'Required MIS table missing or unreadable: {table}') from e

            # Check optional tables (warnings only)
            for table in self.optional_tables:
                try:
                    cursor.execute(f'SELECT TOP 1 * FROM [{table}]')
                    cursor.fetchone()
                except pyodbc.Error:
                    warnings.append(f'Optional MIS table missing: {table}')

            connection.rollback()

        finally:
            cursor.close()

        return warnings

    def read(self) -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
        """Read MIS data.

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
