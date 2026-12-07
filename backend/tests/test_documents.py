"""Tests for document storage and service layer.

Phase 7 WP-07E: Document browse, search, and download.
"""
import pytest
import tempfile
from pathlib import Path
from datetime import datetime

from backend.app.services.documents.storage import (
    init_documents_storage,
    get_documents_db_connection,
    get_schema_version,
)
from backend.app.services.documents.service import (
    list_documents,
    search_documents,
    get_document_by_id,
    get_document_file_path,
    count_documents,
    validate_filename,
    validate_mime_type,
    validate_file_size,
    validate_category,
    DocumentValidationError,
    DocumentNotFoundError,
)


class TestDocumentStorage:
    """Test document storage initialization and schema management."""

    def test_init_creates_directory_structure(self):
        """Test that initialization creates required directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'

            init_documents_storage(docs_root, db_path)

            assert docs_root.exists()
            assert (docs_root / 'files').exists()
            assert db_path.exists()

    def test_init_creates_tables(self):
        """Test that initialization creates required database tables."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'

            init_documents_storage(docs_root, db_path)

            conn = get_documents_db_connection(db_path)
            try:
                # Check documents table exists
                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='documents'"
                )
                assert cursor.fetchone() is not None

                # Check FTS table exists
                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='documents_fts'"
                )
                assert cursor.fetchone() is not None

                # Check indexes exist
                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index' AND name='idx_category'"
                )
                assert cursor.fetchone() is not None
            finally:
                conn.close()

    def test_schema_version_tracking(self):
        """Test that schema version is tracked correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'

            init_documents_storage(docs_root, db_path)

            version = get_schema_version(db_path)
            assert version == 1

    def test_idempotent_initialization(self):
        """Test that re-initialization doesn't break existing database."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'

            # Initialize twice
            init_documents_storage(docs_root, db_path)
            init_documents_storage(docs_root, db_path)

            # Should still work
            version = get_schema_version(db_path)
            assert version == 1


class TestDocumentValidation:
    """Test document validation functions."""

    def test_validate_filename_success(self):
        """Test valid filenames are accepted."""
        validate_filename('report.pdf')
        validate_filename('policy-2026.docx')
        validate_filename('form with spaces.xlsx')

    def test_validate_filename_rejects_empty(self):
        """Test empty filenames are rejected."""
        with pytest.raises(DocumentValidationError, match='cannot be empty'):
            validate_filename('')

        with pytest.raises(DocumentValidationError, match='cannot be empty'):
            validate_filename('   ')

    def test_validate_filename_rejects_path_traversal(self):
        """Test path traversal attempts are rejected."""
        with pytest.raises(DocumentValidationError, match='path separators'):
            validate_filename('../etc/passwd')

        with pytest.raises(DocumentValidationError, match='path separators'):
            validate_filename('subdir/file.pdf')

        with pytest.raises(DocumentValidationError, match='path separators'):
            validate_filename('..\\windows\\system32')

    def test_validate_mime_type_allowed(self):
        """Test allowed MIME types are accepted."""
        assert validate_mime_type('report.pdf', 'application/pdf') == 'application/pdf'
        assert validate_mime_type('image.png', 'image/png') == 'image/png'
        assert validate_mime_type('doc.docx') == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'

    def test_validate_mime_type_rejects_disallowed(self):
        """Test disallowed MIME types are rejected."""
        with pytest.raises(DocumentValidationError, match='not allowed'):
            validate_mime_type('script.exe', 'application/x-executable')

        with pytest.raises(DocumentValidationError, match='not allowed'):
            validate_mime_type('archive.zip', 'application/zip')

    def test_validate_file_size_success(self):
        """Test valid file sizes are accepted."""
        validate_file_size(1024)  # 1 KB
        validate_file_size(1024 * 1024)  # 1 MB
        validate_file_size(50 * 1024 * 1024)  # 50 MB (max)

    def test_validate_file_size_rejects_too_large(self):
        """Test oversized files are rejected."""
        with pytest.raises(DocumentValidationError, match='exceeds maximum'):
            validate_file_size(51 * 1024 * 1024)  # 51 MB

    def test_validate_category_success(self):
        """Test valid categories are accepted."""
        validate_category('reports')
        validate_category('policies')
        validate_category('forms')
        validate_category('other')

    def test_validate_category_rejects_invalid(self):
        """Test invalid categories are rejected."""
        with pytest.raises(DocumentValidationError, match='Invalid category'):
            validate_category('invalid')

        with pytest.raises(DocumentValidationError, match='Invalid category'):
            validate_category('Reports')  # Case-sensitive


class TestDocumentService:
    """Test document service layer functions."""

    def test_list_documents_empty(self):
        """Test listing documents when database is empty."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            docs = list_documents(db_path)
            assert docs == []

    def test_count_documents_empty(self):
        """Test counting documents when database is empty."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            count = count_documents(db_path)
            assert count == 0

    def test_get_document_by_id_not_found(self):
        """Test getting non-existent document raises error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            with pytest.raises(DocumentNotFoundError):
                get_document_by_id(db_path, 'nonexistent-id')

    def test_get_document_file_path_validation(self):
        """Test file path validation prevents path traversal."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'

            # Valid path
            path = get_document_file_path(docs_root, '2026/12/uuid.pdf')
            assert str(docs_root / 'files') in str(path)

            # Path traversal attempt should fail
            with pytest.raises(DocumentValidationError, match='path traversal'):
                get_document_file_path(docs_root, '../../../etc/passwd')

            with pytest.raises(DocumentValidationError, match='path traversal'):
                get_document_file_path(docs_root, '2026/../../etc/passwd')


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
