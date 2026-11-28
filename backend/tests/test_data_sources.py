"""Unit tests for data sources readers.

Tests Phase 1 six-table regression and adapter functionality.
Updated to support all tables and fix Codex findings.
"""
import pytest
from pathlib import Path
from backend.app.services.data_sources import (
    MISReader,
    LMISReader,
    read_mis,
    read_lmis,
    MIS_REQUIRED_TABLES,
    LMIS_REQUIRED_TABLES,
    MIS_ALL_TABLES,
    LMIS_ALL_TABLES,
    normalize_table_name
)


# Phase 1 regression baseline (subset of full tables)
PHASE_1_EXPECTED_COUNTS = {
    '01Client': 950,
    'Essential': 12,
    '2Description': 353,
    '5Receive': 178,
    '6Issue': 230,
    '7Consumption': 405
}

PHASE_1_TOTAL_ROWS = 2128


class TestTableNormalization:
    """Tests for table name normalization."""

    def test_normalize_removes_spaces(self):
        """Normalization removes spaces."""
        assert normalize_table_name('2 Description') == '2description'
        assert normalize_table_name('5 Receive') == '5receive'

    def test_normalize_lowercases(self):
        """Normalization converts to lowercase."""
        assert normalize_table_name('Essential') == 'essential'
        assert normalize_table_name('01Client') == '01client'

    def test_normalize_handles_both(self):
        """Normalization handles spaces and case together."""
        assert normalize_table_name('7 Consumption') == '7consumption'


class TestMISReader:
    """Tests for MIS reader."""

    def test_required_tables_defined(self):
        """MIS required tables list is correct (shape validation)."""
        assert MIS_REQUIRED_TABLES == ['01Client', '02IService', '05HIV']

    def test_all_tables_includes_required_and_optional(self):
        """MIS all tables includes required + optional + metadata."""
        assert len(MIS_ALL_TABLES) >= 13
        # Required
        assert '01Client' in MIS_ALL_TABLES
        assert '02IService' in MIS_ALL_TABLES
        assert '05HIV' in MIS_ALL_TABLES
        # Metadata
        assert 'Dimtowns' in MIS_ALL_TABLES

    def test_mis_reader_initialization(self, tmp_path):
        """MIS reader initializes with valid path."""
        with pytest.raises((ValueError, FileNotFoundError)):
            MISReader('/nonexistent/path.accdb')

    def test_mis_reader_rejects_non_access_file(self, tmp_path):
        """MIS reader rejects non-Access files."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("not an access database")

        with pytest.raises(ValueError, match='Access database required'):
            MISReader(str(txt_file))


class TestLMISReader:
    """Tests for LMIS reader."""

    def test_required_tables_defined(self):
        """LMIS required tables list is correct (shape validation)."""
        expected = ['Essential', '2Description', '5Receive', '6Issue', '7Consumption']
        assert LMIS_REQUIRED_TABLES == expected

    def test_all_tables_includes_required_and_optional(self):
        """LMIS all tables includes required + optional + metadata."""
        assert len(LMIS_ALL_TABLES) >= 7
        # Required
        assert 'Essential' in LMIS_ALL_TABLES
        assert '2Description' in LMIS_ALL_TABLES
        assert '5Receive' in LMIS_ALL_TABLES
        assert '6Issue' in LMIS_ALL_TABLES
        assert '7Consumption' in LMIS_ALL_TABLES
        # Metadata
        assert '11PSite' in LMIS_ALL_TABLES
        assert '4Location' in LMIS_ALL_TABLES

    def test_lmis_reader_initialization(self, tmp_path):
        """LMIS reader initializes with valid path."""
        with pytest.raises((ValueError, FileNotFoundError)):
            LMISReader('/nonexistent/path.accdb')

    def test_lmis_reader_rejects_non_access_file(self, tmp_path):
        """LMIS reader rejects non-Access files."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("not an access database")

        with pytest.raises(ValueError, match='Access database required'):
            LMISReader(str(txt_file))


class TestPhase1Regression:
    """Phase 1 six-table regression tests.

    These tests verify the Phase 1 parity baseline (2,128 rows across 6 tables)
    using the exact reference files from Phase 1 proof.

    Requires:
    - MIS_TEST_PATH environment variable pointing to Phase 1 reference MIS file
    - LMIS_TEST_PATH environment variable pointing to Phase 1 reference LMIS file
    - MIS_TEST_PASSWORD environment variable (if encrypted)
    """

    @pytest.fixture
    def mis_test_path(self):
        """Get MIS test file path from environment."""
        import os
        path = os.environ.get('MIS_TEST_PATH')
        if not path:
            pytest.skip('MIS_TEST_PATH not set')
        return path

    @pytest.fixture
    def lmis_test_path(self):
        """Get LMIS test file path from environment."""
        import os
        path = os.environ.get('LMIS_TEST_PATH')
        if not path:
            pytest.skip('LMIS_TEST_PATH not set')
        return path

    @pytest.fixture
    def mis_test_password(self):
        """Get MIS test password from environment."""
        import os
        return os.environ.get('MIS_TEST_PASSWORD', '')

    def test_phase1_mis_table_count(self, mis_test_path, mis_test_password):
        """Phase 1 regression: MIS table count."""
        data, evidence = read_mis(mis_test_path, mis_test_password)

        # Verify 01Client table present
        assert '01Client' in data
        assert '01Client' in evidence['counts']

        # Verify Phase 1 baseline: 950 rows
        actual_count = evidence['counts']['01Client']
        expected_count = PHASE_1_EXPECTED_COUNTS['01Client']

        assert actual_count == expected_count, (
            f'Phase 1 regression failed: 01Client expected {expected_count} rows, '
            f'got {actual_count}'
        )

    def test_phase1_lmis_table_counts(self, lmis_test_path):
        """Phase 1 regression: LMIS table counts."""
        data, evidence = read_lmis(lmis_test_path)

        # Verify all 5 required tables present
        for table in LMIS_REQUIRED_TABLES:
            assert table in data, f'Missing LMIS table: {table}'
            assert table in evidence['counts']

        # Verify Phase 1 baseline counts
        for table in LMIS_REQUIRED_TABLES:
            actual = evidence['counts'][table]
            expected = PHASE_1_EXPECTED_COUNTS[table]

            assert actual == expected, (
                f'Phase 1 regression failed: {table} expected {expected} rows, '
                f'got {actual}'
            )

    def test_phase1_total_row_count(self, mis_test_path, lmis_test_path, mis_test_password):
        """Phase 1 regression: Total row count across Phase 1 six tables only."""
        mis_data, mis_evidence = read_mis(mis_test_path, mis_test_password)
        lmis_data, lmis_evidence = read_lmis(lmis_test_path)

        # Sum only the Phase 1 six-table baseline (not all loaded tables)
        total = 0
        if '01Client' in mis_evidence['counts']:
            total += mis_evidence['counts']['01Client']

        for table in ['Essential', '2Description', '5Receive', '6Issue', '7Consumption']:
            if table in lmis_evidence['counts']:
                total += lmis_evidence['counts'][table]

        assert total == PHASE_1_TOTAL_ROWS, (
            f'Phase 1 regression failed: expected {PHASE_1_TOTAL_ROWS} total rows '
            f'across 6 baseline tables, got {total}'
        )

    def test_phase1_mis_hash_unchanged(self, mis_test_path, mis_test_password):
        """Phase 1 regression: MIS file unchanged during read."""
        data, evidence = read_mis(mis_test_path, mis_test_password)

        assert evidence['unchanged'] is True
        assert 'sha256' in evidence
        assert len(evidence['sha256']) == 64  # SHA-256 hex length

    def test_phase1_lmis_hash_unchanged(self, lmis_test_path):
        """Phase 1 regression: LMIS file unchanged during read."""
        data, evidence = read_lmis(lmis_test_path)

        assert evidence['unchanged'] is True
        assert 'sha256' in evidence
        assert len(evidence['sha256']) == 64  # SHA-256 hex length

    def test_phase1_schema_captured(self, mis_test_path, lmis_test_path, mis_test_password):
        """Phase 1 regression: Schema metadata captured."""
        mis_data, mis_evidence = read_mis(mis_test_path, mis_test_password)
        lmis_data, lmis_evidence = read_lmis(lmis_test_path)

        # Verify schema captured for each table
        for table in MIS_REQUIRED_TABLES:
            assert table in mis_evidence['schema']
            assert isinstance(mis_evidence['schema'][table], list)
            assert len(mis_evidence['schema'][table]) > 0

        for table in LMIS_REQUIRED_TABLES:
            assert table in lmis_evidence['schema']
            assert isinstance(lmis_evidence['schema'][table], list)
            assert len(lmis_evidence['schema'][table]) > 0



# Controlled ADO objects exercise production validation, table mapping and row
# extraction. Expected schemas come from independent recorded evidence.
import json
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch
from backend.app.services.data_sources.connection import read_tables

PROOF = json.loads((Path(__file__).resolve().parents[2] /
                    'docs/phase_1_evidence/ADO_CANDIDATE_RESULT.json').read_text(encoding='utf-8'))


class FakeField:
    def __init__(self, name, ado_type):
        self.name, self.ado_type = name, ado_type
        self.released = False

    def get(self, key):
        return {'Name': self.name, 'Type': self.ado_type}[key]

    def release(self):
        self.released = True


class FakeFields:
    def __init__(self, columns):
        self.items = [FakeField(name, kind) for name, kind in columns]
        self.released = False

    def get(self, key, index=None):
        return len(self.items) if key == 'Count' else self.items[index]

    def release(self):
        self.released = True


class FakeRecordset:
    def __init__(self, columns, rows):
        self.fields = FakeFields(columns)
        self.rows = rows
        self.closed = self.released = False

    def get(self, key):
        return self.fields if key == 'Fields' else not self.rows

    def invoke(self, key):
        if key == 'Close':
            self.closed = True
            return
        assert key == 'GetRows'
        return self.rows

    def release(self):
        self.released = True


class FakeConnection:
    def __init__(self, columns, rows=None):
        self.columns, self.rows = columns, rows or {}
        self.recordsets = []
        self.released = False

    def invoke(self, operation, query=None):
        if operation == 'Close':
            self.closed = True
            return
        assert operation == 'Execute'
        table = query.split('[', 1)[1].rsplit(']', 1)[0]
        rs = FakeRecordset(self.columns[table], [] if 'WHERE 1=0' in query else self.rows.get(table, []))
        self.recordsets.append(rs)
        return rs

    def release(self):
        self.released = True


def evidence_columns(kind):
    columns = {table: [(c['name'], c['adoType']) for c in metadata]
               for table, metadata in PROOF[kind]['schema'].items()}
    if kind == 'mis':
        # Verified in the independent Access schema metadata from D:/LAN.
        columns.update({'02IService': [('ISDate', 7), ('CCode', 202)],
                        '05HIV': [('Testing Date', 7), ('CCode', 202)]})
    return columns


def reader_fixture(tmp_path, kind):
    path = tmp_path / (kind + '.accdb')
    path.write_bytes(b'controlled adapter fixture; not an Access file')
    return (MISReader if kind == 'mis' else LMISReader)(str(path))


@pytest.mark.parametrize('kind', ['mis', 'lmis'])
def test_recorded_schema_accepts_empty_tables_and_extra_columns(tmp_path, kind):
    reader = reader_fixture(tmp_path, kind)
    columns = evidence_columns(kind)
    for fields in columns.values():
        fields.append(('Extra Unused Column', 202))
    connection = FakeConnection(columns)
    with patch.object(reader.connection_manager, 'get_table_names', return_value=list(columns)), \
         patch.object(reader.connection_manager, 'open', return_value=connection):
        data, evidence = reader.read()
    assert set(reader.shape_required) <= set(data)
    assert all(rows == [] for rows in data.values())
    assert all(count == 0 for count in evidence['counts'].values())
    assert connection.released
    assert all(rs.closed and rs.released and rs.fields.released for rs in connection.recordsets)


SCHEMA_TABLES = [('mis', t) for t in ['01Client', '02IService', '05HIV']] + [
    ('lmis', t) for t in ['Essential', '2Description', '5Receive', '6Issue', '7Consumption']]


@pytest.mark.parametrize('kind,table', SCHEMA_TABLES)
@pytest.mark.parametrize('defect', ['missing', 'wrong_type'])
def test_incompatible_required_schema_rejected(tmp_path, kind, table, defect):
    reader = reader_fixture(tmp_path, kind)
    columns = evidence_columns(kind)
    name, original_type = columns[table][0]
    if defect == 'missing':
        columns[table] = columns[table][1:]
    else:
        columns[table][0] = (name, 204)  # adVarBinary cannot supply date/text/number.
    connection = FakeConnection(columns)
    with patch.object(reader.connection_manager, 'get_table_names', return_value=list(columns)), \
         patch.object(reader.connection_manager, 'open', return_value=connection):
        with pytest.raises(ValueError, match='required column|incompatible type'):
            reader.read()
    assert connection.released
    assert all(rs.closed and rs.released for rs in connection.recordsets)


def test_numeric_ado_type_is_not_accepted_as_text(tmp_path):
    reader = reader_fixture(tmp_path, 'mis')
    columns = evidence_columns('mis')
    columns['01Client'] = [(name, 131 if name == 'CCode' else kind)
                           for name, kind in columns['01Client']]
    with patch.object(reader.connection_manager, 'get_table_names', return_value=list(columns)):
        with pytest.raises(ValueError, match='CCode.*incompatible type'):
            reader.validate_schema(FakeConnection(columns))


def test_exact_values_survive_production_row_extraction():
    expected_date = datetime(2026, 1, 5, 14, 30, 17)
    columns = {'Fixture': [('Date', 7), ('Null', 202), ('Empty', 202), ('Zero', 3), ('Money', 6)]}
    expected = (expected_date, None, '', 0, Decimal('12.50'))
    connection = FakeConnection(columns, {'Fixture': [expected]})
    data, schema = read_tables(connection, ['Fixture'])
    row = data['Fixture'][0]
    assert row['Date'] == expected_date
    assert type(row['Date']) is datetime
    assert 'Null' in row and row['Null'] is None
    assert row['Empty'] == '' and type(row['Empty']) is str
    assert row['Zero'] == 0 and type(row['Zero']) is int
    assert row['Money'] == Decimal('12.50') and type(row['Money']) is Decimal
    assert schema['Fixture'][1]['nullCount'] == 1
    assert schema['Fixture'][0]['pythonTypes'] == ['datetime']


@pytest.mark.parametrize('town_names', [[], ['Dimtowns'], ['25towns'], ['Dimtowns', '25towns'],
                                       ['25town'], ['towns'], ['township']])
def test_town_dataset_entries_remain_separate(tmp_path, town_names):
    reader = reader_fixture(tmp_path, 'mis')
    columns = evidence_columns('mis')
    for name in town_names:
        columns[name] = [('SiteMarker', 202)]
    rows = {name: [(name + ' distinct record',)] for name in town_names}
    connection = FakeConnection(columns, rows)
    with patch.object(reader.connection_manager, 'get_table_names', return_value=list(columns)), \
         patch.object(reader.connection_manager, 'open', return_value=connection):
        data, evidence = reader.read()
    if town_names:
        preferred = 'Dimtowns' if 'Dimtowns' in town_names else town_names[0]
        assert data['Dimtowns'] == [{'SiteMarker': preferred + ' distinct record'}]
    else:
        assert 'Dimtowns' not in data
        assert any('site consistency not confirmed' in w for w in evidence['warnings'])
    if '25towns' in town_names:
        assert data['25towns'] == [{'SiteMarker': '25towns distinct record'}]
    else:
        assert '25towns' not in data


def test_lmis_spaced_table_names_read_using_actual_names(tmp_path):
    reader = reader_fixture(tmp_path, 'lmis')
    columns = {name.replace('2Description', '2 Description').replace('5Receive', '5 Receive'): fields
               for name, fields in evidence_columns('lmis').items()}
    connection = FakeConnection(columns)
    with patch.object(reader.connection_manager, 'get_table_names', return_value=list(columns)), \
         patch.object(reader.connection_manager, 'open', return_value=connection):
        data, evidence = reader.read()
    assert '2Description' in data and '5Receive' in data
    assert evidence['tableMapping']['2Description'] == '2 Description'


class TestErrorHandling:
    def test_missing_file_raises_error(self):
        with pytest.raises((ValueError, FileNotFoundError)):
            read_mis('/nonexistent/database.accdb')

    def test_invalid_extension_raises_error(self, tmp_path):
        path = tmp_path / 'invalid.txt'
        path.write_text('fixture')
        with pytest.raises(ValueError, match='Access database required'):
            read_mis(str(path))
