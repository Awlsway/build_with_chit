"""Read-only Access database connection management.

Provides ADO/ACE connection with COM initialization for worker thread.
Based on Phase 1 proof (repositories/access_ado.py) + old demo investigation.
"""
import hashlib
import threading
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple, Set
import pyodbc


def normalize_table_name(name: str) -> str:
    """Normalize table name for matching (lowercase, remove spaces).

    Args:
        name: Raw table name

    Returns:
        Normalized name (lowercase, no spaces)
    """
    return name.lower().replace(' ', '')


def find_table_match(available_tables: Set[str], candidates: List[str]) -> Optional[str]:
    """Find first matching table from candidates in available tables.

    Args:
        available_tables: Set of normalized available table names
        candidates: List of candidate names to search for (will be normalized)

    Returns:
        First matching table name, or None if no match
    """
    for candidate in candidates:
        normalized = normalize_table_name(candidate)
        if normalized in available_tables:
            return candidate
    return None


class AccessConnection:
    """Manages read-only ADO/ACE connections with COM initialization."""

    def __init__(self, path: str, password: str = ''):
        """Initialize connection parameters.

        Args:
            path: Absolute path to .accdb or .mdb file
            password: Optional database password
        """
        self.path = Path(path).resolve(strict=True)
        self.password = password
        self._validate_path()
        self._initial_hash = self._file_hash()

    def _validate_path(self):
        """Validate file path and extension."""
        if not self.path.exists():
            raise ValueError(f'File not found: {self.path}')

        suffix = self.path.suffix.lower()
        if suffix not in ('.accdb', '.mdb'):
            raise ValueError(f'Access database required (.accdb or .mdb), got: {suffix}')

    def _file_hash(self) -> str:
        """Compute SHA-256 hash of database file."""
        with open(self.path, 'rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()

    def _escape_connection_value(self, value: str) -> str:
        """Escape connection string value.

        ACE interprets braces in DBQ as filename characters. Refuse connection
        delimiters instead of allowing settings injection through a value.
        """
        if any(c in str(value) for c in ';{}\r\n\x00'):
            raise ValueError('Unsupported Access connection value')
        return str(value)

    def open(self) -> pyodbc.Connection:
        """Open read-only connection.

        Must be called from worker thread with COM initialized.

        Returns:
            pyodbc Connection object

        Raises:
            ValueError: Invalid path or password contains forbidden characters
            pyodbc.Error: Connection failed
        """
        # Build connection string
        provider = 'Microsoft.ACE.OLEDB.16.0'
        dbq = self._escape_connection_value(str(self.path))

        conn_str_parts = [
            f'Provider={provider}',
            f'Data Source={dbq}',
            'Mode=Read',  # Read-only
        ]

        if self.password:
            pwd = self._escape_connection_value(self.password)
            conn_str_parts.append(f'Jet OLEDB:Database Password={pwd}')

        conn_str = ';'.join(conn_str_parts)

        # Open connection
        connection = pyodbc.connect(conn_str, autocommit=False)
        connection.readonly = True

        return connection

    def get_table_names(self, connection: pyodbc.Connection) -> Set[str]:
        """Get normalized set of table names from database.

        Args:
            connection: Open pyodbc connection

        Returns:
            Set of normalized table names (lowercase, no spaces)
        """
        cursor = connection.cursor()
        try:
            # Get user tables (not system tables)
            tables = cursor.tables(tableType='TABLE')
            raw_names = [row.table_name for row in tables]
            normalized = {normalize_table_name(name) for name in raw_names}
            return normalized
        finally:
            cursor.close()

    def verify_unchanged(self):
        """Verify database file hash unchanged since initialization.

        Raises:
            RuntimeError: File hash changed
        """
        current_hash = self._file_hash()
        if current_hash != self._initial_hash:
            raise RuntimeError('Protected input hash changed')

    @property
    def source_identity(self) -> Dict[str, Any]:
        """Get source identity for cutoff persistence.

        Returns:
            Dict with path and initial hash
        """
        return {
            'path': str(self.path),
            'sha256': self._initial_hash
        }


def read_tables(
    connection: pyodbc.Connection,
    table_names: List[str]
) -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
    """Read multiple tables from open connection.

    Args:
        connection: Open pyodbc connection (must be read-only)
        table_names: List of table names to read

    Returns:
        Tuple of (data_dict, schema_dict)
        - data_dict: {table_name: [row_dicts]}
        - schema_dict: {table_name: [column_info]}

    Raises:
        pyodbc.Error: Query failed
    """
    result = {}
    schema = {}

    cursor = connection.cursor()

    try:
        for table in table_names:
            # Validate table name (prevent SQL injection)
            if not table.replace('_', '').replace('-', '').isalnum():
                raise ValueError(f'Invalid table name: {table}')

            # Read table
            cursor.execute(f'SELECT * FROM [{table}]')

            # Extract column names and types
            names = [col[0] for col in cursor.description]
            schema[table] = [
                {
                    'name': col[0],
                    'pythonType': col[1].__name__
                }
                for col in cursor.description
            ]

            # Read all rows
            rows = cursor.fetchall()
            result[table] = [dict(zip(names, row)) for row in rows]

        # Rollback any implicit transaction
        connection.rollback()

    finally:
        cursor.close()

    return result, schema


def get_table_counts(data: Dict[str, List[Dict]]) -> Dict[str, int]:
    """Get row counts from data dictionary.

    Args:
        data: {table_name: [row_dicts]}

    Returns:
        {table_name: row_count}
    """
    return {table: len(rows) for table, rows in data.items()}
    """Manages read-only ADO/ACE connections with COM initialization."""

    def __init__(self, path: str, password: str = ''):
        """Initialize connection parameters.

        Args:
            path: Absolute path to .accdb or .mdb file
            password: Optional database password
        """
        self.path = Path(path).resolve(strict=True)
        self.password = password
        self._validate_path()
        self._initial_hash = self._file_hash()

    def _validate_path(self):
        """Validate file path and extension."""
        if not self.path.exists():
            raise ValueError(f'File not found: {self.path}')

        suffix = self.path.suffix.lower()
        if suffix not in ('.accdb', '.mdb'):
            raise ValueError(f'Access database required (.accdb or .mdb), got: {suffix}')

    def _file_hash(self) -> str:
        """Compute SHA-256 hash of database file."""
        with open(self.path, 'rb') as stream:
            return hashlib.file_digest(stream, 'sha256').hexdigest()

    def _escape_connection_value(self, value: str) -> str:
        """Escape connection string value.

        ACE interprets braces in DBQ as filename characters. Refuse connection
        delimiters instead of allowing settings injection through a value.
        """
        if any(c in str(value) for c in ';{}\r\n\x00'):
            raise ValueError('Unsupported Access connection value')
        return str(value)

    def open(self) -> pyodbc.Connection:
        """Open read-only connection.

        Must be called from worker thread with COM initialized.

        Returns:
            pyodbc Connection object

        Raises:
            ValueError: Invalid path or password contains forbidden characters
            pyodbc.Error: Connection failed
        """
        # Build connection string
        provider = 'Microsoft.ACE.OLEDB.16.0'
        dbq = self._escape_connection_value(str(self.path))

        conn_str_parts = [
            f'Provider={provider}',
            f'Data Source={dbq}',
            'Mode=Read',  # Read-only
        ]

        if self.password:
            pwd = self._escape_connection_value(self.password)
            conn_str_parts.append(f'Jet OLEDB:Database Password={pwd}')

        conn_str = ';'.join(conn_str_parts)

        # Open connection
        connection = pyodbc.connect(conn_str, autocommit=False)
        connection.readonly = True

        return connection

    def verify_unchanged(self):
        """Verify database file hash unchanged since initialization.

        Raises:
            RuntimeError: File hash changed
        """
        current_hash = self._file_hash()
        if current_hash != self._initial_hash:
            raise RuntimeError('Protected input hash changed')

    @property
    def source_identity(self) -> Dict[str, Any]:
        """Get source identity for cutoff persistence.

        Returns:
            Dict with path and initial hash
        """
        return {
            'path': str(self.path),
            'sha256': self._initial_hash
        }


def read_tables(
    connection: pyodbc.Connection,
    table_names: List[str]
) -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
    """Read multiple tables from open connection.

    Args:
        connection: Open pyodbc connection (must be read-only)
        table_names: List of table names to read

    Returns:
        Tuple of (data_dict, schema_dict)
        - data_dict: {table_name: [row_dicts]}
        - schema_dict: {table_name: [column_info]}

    Raises:
        pyodbc.Error: Query failed
    """
    result = {}
    schema = {}

    cursor = connection.cursor()

    try:
        for table in table_names:
            # Validate table name (prevent SQL injection)
            if not table.replace('_', '').replace('-', '').isalnum():
                raise ValueError(f'Invalid table name: {table}')

            # Read table
            cursor.execute(f'SELECT * FROM [{table}]')

            # Extract column names and types
            names = [col[0] for col in cursor.description]
            schema[table] = [
                {
                    'name': col[0],
                    'pythonType': col[1].__name__
                }
                for col in cursor.description
            ]

            # Read all rows
            rows = cursor.fetchall()
            result[table] = [dict(zip(names, row)) for row in rows]

        # Rollback any implicit transaction
        connection.rollback()

    finally:
        cursor.close()

    return result, schema


def get_table_counts(data: Dict[str, List[Dict]]) -> Dict[str, int]:
    """Get row counts from data dictionary.

    Args:
        data: {table_name: [row_dicts]}

    Returns:
        {table_name: row_count}
    """
    return {table: len(rows) for table, rows in data.items()}
