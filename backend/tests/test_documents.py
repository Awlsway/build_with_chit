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
    upload_document,
    validate_filename,
    validate_mime_type,
    validate_file_size,
    validate_category,
    sanitize_tags,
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


class TestDocumentUpload:
    """Test document upload functionality (WP-07F)."""

    def test_upload_document_success(self):
        """Test successful document upload with all metadata."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Create test file content
            file_content = b'%PDF-1.4\nTest PDF content'
            filename = 'test-report.pdf'
            category = 'reports'
            uploader = 'testuser'
            description = 'Test document description'
            tags = ['quarterly', '2024', 'health']

            # Upload document
            doc = upload_document(
                documents_root=docs_root,
                db_path=db_path,
                file_content=file_content,
                filename=filename,
                mime_type='application/pdf',
                category=category,
                uploader=uploader,
                description=description,
                tags=tags
            )

            # Verify returned metadata
            assert doc['id'] is not None
            assert doc['filename'] == filename
            assert doc['category'] == category
            assert doc['description'] == description
            assert doc['uploader'] == uploader
            assert doc['file_size'] == len(file_content)
            assert doc['mime_type'] == 'application/pdf'
            assert doc['tags'] == tags

            # Verify file exists on filesystem
            file_path = get_document_file_path(docs_root, doc['storage_path'])
            assert file_path.exists()
            with open(file_path, 'rb') as f:
                assert f.read() == file_content

            # Verify metadata in database
            db_doc = get_document_by_id(db_path, doc['id'])
            assert db_doc['filename'] == filename
            assert db_doc['category'] == category
            assert db_doc['description'] == description
            assert db_doc['uploader'] == uploader
            assert db_doc['file_size'] == len(file_content)

    def test_upload_document_minimal_metadata(self):
        """Test upload with only required metadata (no description/tags)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            file_content = b'Test content'
            doc = upload_document(
                documents_root=docs_root,
                db_path=db_path,
                file_content=file_content,
                filename='minimal.pdf',
                mime_type='application/pdf',
                category='other',
                uploader='testuser'
            )

            assert doc['description'] is None
            assert doc['tags'] == []

    def test_upload_document_infers_mime_type(self):
        """Test that MIME type is inferred from filename extension."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            file_content = b'PNG image content'
            doc = upload_document(
                documents_root=docs_root,
                db_path=db_path,
                file_content=file_content,
                filename='image.png',
                mime_type=None,  # Not provided
                category='other',
                uploader='testuser'
            )

            assert doc['mime_type'] == 'image/png'

    def test_upload_document_rejects_invalid_file_type(self):
        """Test that invalid file types are rejected."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            with pytest.raises(DocumentValidationError, match='not allowed'):
                upload_document(
                    documents_root=docs_root,
                    db_path=db_path,
                    file_content=b'executable',
                    filename='malware.exe',
                    mime_type='application/x-executable',
                    category='other',
                    uploader='testuser'
                )

    def test_upload_document_rejects_oversized_file(self):
        """Test that files exceeding 50MB are rejected."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Create 51MB file content
            large_content = b'x' * (51 * 1024 * 1024)

            with pytest.raises(DocumentValidationError, match='exceeds maximum'):
                upload_document(
                    documents_root=docs_root,
                    db_path=db_path,
                    file_content=large_content,
                    filename='large.pdf',
                    mime_type='application/pdf',
                    category='reports',
                    uploader='testuser'
                )

    def test_upload_document_rejects_invalid_filename(self):
        """Test that path traversal in filename is rejected."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            with pytest.raises(DocumentValidationError, match='path separators'):
                upload_document(
                    documents_root=docs_root,
                    db_path=db_path,
                    file_content=b'content',
                    filename='../../../etc/passwd',
                    mime_type='application/pdf',
                    category='other',
                    uploader='testuser'
                )

    def test_upload_document_rejects_invalid_category(self):
        """Test that invalid categories are rejected."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            with pytest.raises(DocumentValidationError, match='Invalid category'):
                upload_document(
                    documents_root=docs_root,
                    db_path=db_path,
                    file_content=b'content',
                    filename='test.pdf',
                    mime_type='application/pdf',
                    category='invalid_category',
                    uploader='testuser'
                )

    def test_upload_document_sanitizes_tags(self):
        """Test that tags are sanitized (trimmed, deduplicated)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Tags with spaces, duplicates, empty strings
            tags = ['  tag1  ', 'tag2', 'tag1', '', 'tag3', '   ']

            doc = upload_document(
                documents_root=docs_root,
                db_path=db_path,
                file_content=b'content',
                filename='test.pdf',
                mime_type='application/pdf',
                category='other',
                uploader='testuser',
                tags=tags
            )

            # Should have 3 unique trimmed tags
            assert len(doc['tags']) == 3
            assert 'tag1' in doc['tags']
            assert 'tag2' in doc['tags']
            assert 'tag3' in doc['tags']

    def test_upload_document_creates_directory_structure(self):
        """Test that upload creates year/month directory structure."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            doc = upload_document(
                documents_root=docs_root,
                db_path=db_path,
                file_content=b'content',
                filename='test.pdf',
                mime_type='application/pdf',
                category='other',
                uploader='testuser'
            )

            # Check storage path format: YYYY/MM/uuid.ext
            storage_path = doc['storage_path']
            parts = storage_path.split('/')
            assert len(parts) == 3
            assert len(parts[0]) == 4  # Year (YYYY)
            assert len(parts[1]) == 2  # Month (MM)
            assert parts[2].endswith('.pdf')

    def test_sanitize_tags_empty(self):
        """Test tag sanitization with empty input."""
        assert sanitize_tags(None) is None
        assert sanitize_tags([]) is None
        assert sanitize_tags(['', '  ', '   ']) is None

    def test_sanitize_tags_removes_duplicates(self):
        """Test tag sanitization removes duplicates."""
        import json
        result = sanitize_tags(['tag1', 'tag2', 'tag1', 'tag3'])
        tags = json.loads(result)
        assert len(tags) == 3
        assert 'tag1' in tags
        assert 'tag2' in tags
        assert 'tag3' in tags


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
