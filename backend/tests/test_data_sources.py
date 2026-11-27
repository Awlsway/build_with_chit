"""Unit tests for data sources readers.

Tests Phase 1 six-table regression and adapter functionality.
Updated to support all 18 tables (12 MIS + 6 LMIS).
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


# Phase 1 regression baseline (subset of full 18 tables)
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
        """MIS all tables includes 12 tables (3 required + 9 optional)."""
        assert len(MIS_ALL_TABLES) == 12
        # Required
        assert '01Client' in MIS_ALL_TABLES
        assert '02IService' in MIS_ALL_TABLES
        assert '05HIV' in MIS_ALL_TABLES
        # Optional
        assert '03RService' in MIS_ALL_TABLES
        assert 'PE' in MIS_ALL_TABLES
        assert 'DimRisk' in MIS_ALL_TABLES

    def test_mis_reader_initialization(self, tmp_path):
        """MIS reader initializes with valid path."""
        # This test will need actual .accdb file for full verification
        # For now, test that invalid path raises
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
        """LMIS all tables includes 6 tables (5 required + 1 optional)."""
        assert len(LMIS_ALL_TABLES) == 6
        # Required
        assert 'Essential' in LMIS_ALL_TABLES
        assert '2Description' in LMIS_ALL_TABLES
        assert '5Receive' in LMIS_ALL_TABLES
        assert '6Issue' in LMIS_ALL_TABLES
        assert '7Consumption' in LMIS_ALL_TABLES
        # Optional
        assert '11PSite' in LMIS_ALL_TABLES

    def test_lmis_reader_initialization(self, tmp_path):
        """LMIS reader initializes with valid path."""
        # This test will need actual .accdb file for full verification
        # For now, test that invalid path raises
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
        """Phase 1 regression: Total row count across all 6 tables."""
        mis_data, mis_evidence = read_mis(mis_test_path, mis_test_password)
        lmis_data, lmis_evidence = read_lmis(lmis_test_path)

        # Sum all row counts
        total = sum(mis_evidence['counts'].values()) + sum(lmis_evidence['counts'].values())

        assert total == PHASE_1_TOTAL_ROWS, (
            f'Phase 1 regression failed: expected {PHASE_1_TOTAL_ROWS} total rows, '
            f'got {total}'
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


class TestTypePreservation:
    """Tests for type preservation (dates, numbers, text, nulls)."""

    def test_schema_includes_python_types(self, tmp_path):
        """Schema metadata includes Python type information."""
        # This will be verified with actual data in Phase 1 regression
        # Placeholder for structure
        pass

    def test_null_handling(self):
        """Null values preserved as None."""
        # Will be verified with actual data
        pass

    def test_date_handling(self):
        """Access Date/Time preserved as Python datetime."""
        # Will be verified with actual data
        pass


class TestErrorHandling:
    """Tests for error handling."""

    def test_missing_file_raises_error(self):
        """Missing file raises appropriate error."""
        with pytest.raises((ValueError, FileNotFoundError)):
            read_mis('/nonexistent/database.accdb')

    def test_invalid_extension_raises_error(self, tmp_path):
        """Invalid file extension raises error."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("content")

        with pytest.raises(ValueError, match='Access database required'):
            read_mis(str(txt_file))

    def test_invalid_password_character_raises_error(self, tmp_path):
        """Password with forbidden characters raises error."""
        # Create a dummy .accdb file (even if invalid database)
        accdb_file = tmp_path / "test.accdb"
        accdb_file.write_bytes(b'dummy')

        with pytest.raises(ValueError, match='Unsupported Access connection value'):
            read_mis(str(accdb_file), password='invalid;password')
