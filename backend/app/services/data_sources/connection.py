"""Read-only Access database connection management.

Uses proved ADO/COM connection via windows_automation Dispatch.
Based on proved implementation in repositories/ado_worker.py.
"""
import hashlib
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple


def normalize_table_name(name: str) -> str:
    """Normalize table name for matching (lowercase, remove spaces).

    Args:
        name: Raw table name

    Returns:
        Normalized name (lowercase, no spaces)
    """
    return name.lower().replace(' ', '')


def find_table_match(available_tables: List[str], candidates: List[str]) -> Optional[str]:
    """Find first matching table from candidates in available tables.

    Args:
        available_tables: List of actual table names from database
        candidates: List of candidate names to search for (will be normalized)

    Returns:
        Actual table name from database, or None if no match
    """
    # Create normalized lookup
    normalized_lookup = {normalize_table_name(actual): actual for actual in available_tables}

    for candidate in candidates:
        normalized = normalize_table_name(candidate)
        if normalized in normalized_lookup:
            return normalized_lookup[normalized]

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

    def open(self):
        """Open read-only ADO connection using proved implementation.

        Must be called from worker thread with COM initialized.

        Returns:
            ADO Connection object (via windows_automation Dispatch)

        Raises:
            ValueError: Invalid path
            ComFailure: Connection failed
        """
        from backend.app.repositories.windows_automation import Dispatch

        connection = Dispatch.create('ADODB.Connection')

        try:
            # Set connection properties
            connection.put('Mode', 1)  # Read-only
            connection.put('ConnectionTimeout', 5)
            connection.put('CommandTimeout', 30)

            # Build connection string with quoted values
            def quote(value):
                return '"' + str(value).replace('"', '""') + '"'

            conn_str = (
                'Provider=Microsoft.ACE.OLEDB.16.0;'
                f'Data Source={quote(self.path)};'
                f'Jet OLEDB:Database Password={quote(self.password)};'
            )

            # Open connection
            connection.invoke('Open', conn_str)

            return connection

        except Exception:
            connection.release()
            raise

    def get_table_names(self, connection) -> List[str]:
        """Get list of actual table names from database.

        Args:
            connection: Open ADO connection (Dispatch object)

        Returns:
            List of actual table names (preserves case and spaces as in database)
        """
        # Query system tables to get user table names
        recordset = connection.invoke('OpenSchema', 20)  # 20 = adSchemaTables

        try:
            table_names = []

            while not recordset.get('EOF'):
                fields = recordset.get('Fields')
                try:
                    # Get table name and type
                    table_name = fields.get('Item', 'TABLE_NAME').get('Value')
                    table_type = fields.get('Item', 'TABLE_TYPE').get('Value')

                    # Only include user tables (not system tables or views)
                    if table_type == 'TABLE' and not table_name.startswith('MSys'):
                        table_names.append(table_name)

                finally:
                    fields.release()

                recordset.invoke('MoveNext')

            return table_names

        finally:
            recordset.invoke('Close')
            recordset.release()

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
    connection,
    table_names: List[str]
) -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
    """Read multiple tables from open ADO connection.

    Args:
        connection: Open ADO connection (Dispatch object)
        table_names: List of actual table names to read (as they exist in database)

    Returns:
        Tuple of (data_dict, schema_dict)
        - data_dict: {table_name: [row_dicts]}
        - schema_dict: {table_name: [column_info]}

    Raises:
        ComFailure: Query failed
    """
    result = {}
    schema = {}

    for table in table_names:
        # Read table using ADO
        recordset = connection.invoke('Execute', f'SELECT * FROM [{table}]')

        fields = None
        try:
            fields = recordset.get('Fields')
            columns = []

            # Extract column information
            for index in range(fields.get('Count')):
                field = fields.get('Item', index)
                try:
                    columns.append({
                        'name': field.get('Name'),
                        'adoType': field.get('Type')
                    })
                finally:
                    field.release()

            # Read all rows
            values = [] if recordset.get('EOF') else recordset.invoke('GetRows')

            # Validate field count
            if any(len(row) != len(columns) for row in values):
                raise ValueError(f'ADO field count mismatch in table {table}')

            # Build row dictionaries
            column_names = [col['name'] for col in columns]
            result[table] = [dict(zip(column_names, row)) for row in values]

            # Build schema with type information
            for column in columns:
                column['pythonTypes'] = sorted({
                    type(row[column['name']]).__name__
                    for row in result[table]
                })
                column['nullCount'] = sum(
                    row[column['name']] is None
                    for row in result[table]
                )

            schema[table] = columns
            recordset.invoke('Close')

        finally:
            if fields:
                fields.release()
            recordset.release()

    return result, schema


def get_table_counts(data: Dict[str, List[Dict]]) -> Dict[str, int]:
    """Get row counts from data dictionary.

    Args:
        data: {table_name: [row_dicts]}

    Returns:
        {table_name: row_count}
    """
    return {table: len(rows) for table, rows in data.items()}
