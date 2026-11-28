"""LMIS (Logistics) data reader.

Read-only adapter for LMIS Access databases.
Supports all LMIS tables (5 required + optional) from active reference.
"""
from typing import List, Dict, Any, Tuple
from .connection import AccessConnection, read_tables, get_table_counts, normalize_table_name, find_table_match


# LMIS shape validation: these 5 tables must be present to classify as LMIS
LMIS_SHAPE_REQUIRED = [
    'Essential',
    '2Description',
    '5Receive',
    '6Issue',
    '7Consumption'
]

# Table name aliases (for matching with variations)
LMIS_TABLE_ALIASES = {
    'Essential': ['essential'],
    '2Description': ['2description', '2 description'],
    '5Receive': ['5receive', '5 receive'],
    '6Issue': ['6issue', '6 issue'],
    '7Consumption': ['7consumption', '7 consumption'],
    '4Location': ['4location', '4 location'],  # Location metadata
}

# Optional LMIS tables
LMIS_OPTIONAL_TABLES = [
    '11PSite',   # Site metadata
    '4Location'  # Location metadata
]

# All LMIS tables
LMIS_ALL_TABLES = LMIS_SHAPE_REQUIRED + LMIS_OPTIONAL_TABLES


class LMISReader:
    """Read-only LMIS database reader."""

    def __init__(self, path: str, password: str = ''):
        """Initialize LMIS reader.

        Args:
            path: Absolute path to LMIS .accdb or .mdb file
            password: Optional database password
        """
        self.connection_manager = AccessConnection(path, password)
        self.shape_required = LMIS_SHAPE_REQUIRED
        self.all_tables = LMIS_ALL_TABLES
        self.aliases = LMIS_TABLE_ALIASES

    def validate_shape(self, available_tables: List[str]) -> bool:
        """Validate LMIS shape (required tables present).

        Args:
            available_tables: List of actual table names from database

        Returns:
            True if valid LMIS shape (has all 5 required tables)
        """
        for table in self.shape_required:
            aliases = self.aliases.get(table, [table])
            if not find_table_match(available_tables, aliases):
                return False
        return True

    def map_to_actual_tables(
        self,
        available_tables: List[str],
        tables_to_find: List[str]
    ) -> Tuple[Dict[str, str], List[str]]:
        """Map canonical table names to actual database table names.

        Args:
            available_tables: List of actual table names from database
            tables_to_find: List of canonical table names to map

        Returns:
            Tuple of (canonical_to_actual_map, missing_tables)
        """
        mapping = {}
        missing = []

        for canonical in tables_to_find:
            aliases = self.aliases.get(canonical, [canonical])
            actual = find_table_match(available_tables, aliases)

            if actual:
                mapping[canonical] = actual
            else:
                missing.append(canonical)

        return mapping, missing

    def validate_schema(
        self,
        connection
    ) -> Tuple[Dict[str, str], List[str], List[str]]:
        """Validate required tables and columns, map canonical to actual names.

        Args:
            connection: Open ADO connection

        Returns:
            Tuple of (canonical_to_actual_map, present_canonical_names, warnings)

        Raises:
            ValueError: Missing required shape tables or columns (blocks load with 400)
        """
        warnings = []

        # Get available tables from database
        available_tables = self.connection_manager.get_table_names(connection)

        # Validate shape
        if not self.validate_shape(available_tables):
            missing_shape = []
            for table in self.shape_required:
                aliases = self.aliases.get(table, [table])
                if not find_table_match(available_tables, aliases):
                    missing_shape.append(table)

            raise ValueError(
                f'Invalid LMIS database: missing required tables {missing_shape}. '
                f'LMIS databases must have: {", ".join(self.shape_required)}'
            )

        # Map all tables to actual names
        mapping, missing = self.map_to_actual_tables(available_tables, self.all_tables)

        # Generate warnings for missing optional tables
        missing_optional = [t for t in missing if t not in self.shape_required]
        for table in missing_optional:
            if table == '11PSite':
                warnings.append('Site metadata table (11PSite) missing; site consistency not confirmed')
            elif table == '4Location':
                warnings.append('Location metadata table (4Location) missing')
            else:
                warnings.append(f'Optional LMIS table missing: {table}')

        # Validate required columns and types (placeholder for now)
        # TODO: Implement column/type validation per Decision 13

        present_canonical = list(mapping.keys())
        return mapping, present_canonical, warnings

    def read(self) -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
        """Read LMIS data.

        Returns:
            Tuple of (data, evidence)
            - data: {canonical_table_name: [row_dicts]} for present tables only
            - evidence: metadata including sha256, schema, counts, warnings

        Raises:
            ValueError: Validation failed (missing required shape tables)
            ComFailure: Database read failed
            RuntimeError: File hash changed during read
        """
        connection = None

        try:
            # Open connection (must be called from worker thread with COM initialized)
            connection = self.connection_manager.open()

            # Validate schema and get table mapping
            canonical_to_actual, present_canonical, warnings = self.validate_schema(connection)

            # Read tables using actual database names
            actual_names = [canonical_to_actual[c] for c in present_canonical]
            data_by_actual, schema_by_actual = read_tables(connection, actual_names)

            # Remap data/schema back to canonical names
            data = {
                canonical: data_by_actual[canonical_to_actual[canonical]]
                for canonical in present_canonical
            }
            schema = {
                canonical: schema_by_actual[canonical_to_actual[canonical]]
                for canonical in present_canonical
            }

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
                'presentTables': present_canonical,
                'tableMapping': canonical_to_actual
            }

            return data, evidence

        finally:
            # Explicit cleanup
            if connection is not None:
                try:
                    connection.release()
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


# Export required tables for shape validation
LMIS_REQUIRED_TABLES = LMIS_SHAPE_REQUIRED


# LMIS shape validation: these 5 tables must be present to classify as LMIS
LMIS_SHAPE_REQUIRED = [
    'Essential',
    '2Description',
    '5Receive',
    '6Issue',
    '7Consumption'
]

# Table name aliases (for matching with variations)
LMIS_TABLE_ALIASES = {
    'Essential': ['essential'],
    '2Description': ['2description', '2 description'],
    '5Receive': ['5receive', '5 receive'],
    '6Issue': ['6issue', '6 issue'],
    '7Consumption': ['7consumption', '7 consumption'],
}

# Optional LMIS tables
LMIS_OPTIONAL_TABLES = [
    '11PSite'  # Site metadata
]

# All LMIS tables
LMIS_ALL_TABLES = LMIS_SHAPE_REQUIRED + LMIS_OPTIONAL_TABLES


class LMISReader:
    """Read-only LMIS database reader."""

    def __init__(self, path: str, password: str = ''):
        """Initialize LMIS reader.

        Args:
            path: Absolute path to LMIS .accdb or .mdb file
            password: Optional database password
        """
        self.connection_manager = AccessConnection(path, password)
        self.shape_required = LMIS_SHAPE_REQUIRED
        self.all_tables = LMIS_ALL_TABLES
        self.aliases = LMIS_TABLE_ALIASES

    def validate_shape(self, available_tables: Set[str]) -> bool:
        """Validate LMIS shape (required tables present).

        Args:
            available_tables: Set of normalized available table names

        Returns:
            True if valid LMIS shape (has all 5 required tables)
        """
        for table in self.shape_required:
            # Check all aliases for this table
            aliases = self.aliases.get(table, [table])
            if not any(normalize_table_name(alias) in available_tables for alias in aliases):
                return False
        return True

    def identify_missing_tables(
        self,
        available_tables: Set[str]
    ) -> Tuple[List[str], List[str]]:
        """Identify which LMIS tables are present and which are missing.

        Args:
            available_tables: Set of normalized available table names

        Returns:
            Tuple of (present_tables, missing_tables)
        """
        present = []
        missing = []

        for table in self.all_tables:
            # Check all aliases
            aliases = self.aliases.get(table, [table])
            if any(normalize_table_name(alias) in available_tables for alias in aliases):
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
            missing_shape = []
            for table in self.shape_required:
                aliases = self.aliases.get(table, [table])
                if not any(normalize_table_name(alias) in available_tables for alias in aliases):
                    missing_shape.append(table)

            raise ValueError(
                f'Invalid LMIS database: missing required tables {missing_shape}. '
                f'LMIS databases must have: {", ".join(self.shape_required)}'
            )

        # Identify present and missing tables
        present, missing = self.identify_missing_tables(available_tables)

        # Generate warnings for missing optional tables
        missing_optional = [t for t in missing if t not in self.shape_required]
        for table in missing_optional:
            if table == '11PSite':
                warnings.append('Site metadata table (11PSite) missing; site consistency not confirmed')
            else:
                warnings.append(f'Optional LMIS table missing: {table}')

        return present, warnings

    def read(self) -> Tuple[Dict[str, List[Dict]], Dict[str, Any]]:
        """Read LMIS data.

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


# Export required tables for shape validation
LMIS_REQUIRED_TABLES = LMIS_SHAPE_REQUIRED
