"""Tests for document storage and service layer.

Phase 7 WP-07E: Document browse, search, and download.
"""
import pytest
import tempfile
from pathlib import Path
from datetime import datetime

from app.services.documents.storage import (
    init_documents_storage,
    get_documents_db_connection,
    get_schema_version,
)
from app.services.documents.service import (
    list_documents,
    search_documents,
    get_document_by_id,
    get_document_file_path,
    count_documents,
    soft_delete_document,
    restore_document,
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


class TestDocumentSearch:
    """Test document full-text search functionality."""

    def test_search_one_word_filename(self):
        """Test searching for single-word filename."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert test document
            insert_test_document(db_path, doc_id='doc-1')

            # Search for one word (should work)
            results = search_documents(db_path, 'report')
            assert len(results) == 1
            assert results[0]['id'] == 'doc-1'

    def test_search_hyphenated_filename(self):
        """Test searching for hyphenated filename (UAT Finding #1 regression)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert document with hyphenated filename
            conn = get_documents_db_connection(db_path)
            try:
                conn.execute('''
                    INSERT INTO documents
                    (id, filename, category, description, uploader, upload_date,
                     file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'demo-doc-1',
                    'demo-report-2026.pdf',
                    'reports',
                    'Demo report with hyphen',
                    'testuser',
                    datetime.now().isoformat(),
                    1024,
                    'application/pdf',
                    '2026/12/demo-doc-1.pdf',
                    None,
                    0,
                    None,
                    None
                ))
                conn.commit()
            finally:
                conn.close()

            # Search for hyphenated filename (previously returned 500 error)
            results = search_documents(db_path, 'demo-report')
            assert len(results) == 1
            assert results[0]['id'] == 'demo-doc-1'
            assert results[0]['filename'] == 'demo-report-2026.pdf'

    def test_search_with_quotes(self):
        """Test searching with double quotes in query."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert test document
            conn = get_documents_db_connection(db_path)
            try:
                conn.execute('''
                    INSERT INTO documents
                    (id, filename, category, description, uploader, upload_date,
                     file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'quoted-doc',
                    'annual "audit" report.pdf',
                    'reports',
                    'Report with quotes',
                    'testuser',
                    datetime.now().isoformat(),
                    1024,
                    'application/pdf',
                    '2026/12/quoted-doc.pdf',
                    None,
                    0,
                    None,
                    None
                ))
                conn.commit()
            finally:
                conn.close()

            # Search with quoted term
            results = search_documents(db_path, 'annual "audit"')
            assert len(results) == 1
            assert results[0]['id'] == 'quoted-doc'

    def test_search_empty_results(self):
        """Test search returns empty list when no matches."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert test document
            insert_test_document(db_path)

            # Search for non-matching term
            results = search_documents(db_path, 'nonexistent')
            assert results == []

    def test_search_excludes_deleted_documents(self):
        """Test search excludes soft-deleted documents."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert and delete document
            doc_data = insert_test_document(db_path)
            soft_delete_document(
                db_path=db_path,
                doc_id=doc_data['id'],
                deleted_by='admin',
                reason='Test deletion'
            )

            # Search should not find deleted document
            results = search_documents(db_path, 'report')
            assert results == []

    def test_search_description_match(self):
        """Test search matches description field."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert document with distinctive description
            conn = get_documents_db_connection(db_path)
            try:
                conn.execute('''
                    INSERT INTO documents
                    (id, filename, category, description, uploader, upload_date,
                     file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    'desc-doc',
                    'document.pdf',
                    'reports',
                    'Contains distinctive keyword',
                    'testuser',
                    datetime.now().isoformat(),
                    1024,
                    'application/pdf',
                    '2026/12/desc-doc.pdf',
                    None,
                    0,
                    None,
                    None
                ))
                conn.commit()
            finally:
                conn.close()

            # Search for word in description
            results = search_documents(db_path, 'distinctive')
            assert len(results) == 1
            assert results[0]['id'] == 'desc-doc'

    def test_search_pagination(self):
        """Test search pagination with limit and offset."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert multiple test documents
            conn = get_documents_db_connection(db_path)
            try:
                for i in range(5):
                    conn.execute('''
                        INSERT INTO documents
                        (id, filename, category, description, uploader, upload_date,
                         file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        f'test-doc-{i}',
                        f'test-report-{i}.pdf',
                        'reports',
                        'Test document',
                        'testuser',
                        datetime.now().isoformat(),
                        1024,
                        'application/pdf',
                        f'2026/12/test-doc-{i}.pdf',
                        None,
                        0,
                        None,
                        None
                    ))
                conn.commit()
            finally:
                conn.close()

            # Test limit
            results = search_documents(db_path, 'test', limit=2)
            assert len(results) == 2

            # Test offset
            results_page1 = search_documents(db_path, 'test', limit=2, offset=0)
            results_page2 = search_documents(db_path, 'test', limit=2, offset=2)
            assert len(results_page1) == 2
            assert len(results_page2) == 2
            # Pages should have different documents
            assert results_page1[0]['id'] != results_page2[0]['id']


def insert_test_document(db_path: Path, doc_id: str = 'test-doc-123', deleted: int = 0) -> dict:
    """Helper function to insert a test document into the database.

    Args:
        db_path: Path to documents database
        doc_id: Document ID to use
        deleted: Initial deleted status (0 or 1)

    Returns:
        Dict with document data
    """
    conn = get_documents_db_connection(db_path)
    try:
        doc_data = {
            'id': doc_id,
            'filename': 'test-report.pdf',
            'category': 'reports',
            'description': 'Test document',
            'uploader': 'testuser',
            'upload_date': datetime.now().isoformat(),
            'file_size': 1024,
            'mime_type': 'application/pdf',
            'storage_path': '2026/12/test-doc-123.pdf',
            'tags': '["test", "sample"]',
            'deleted': deleted,
            'deleted_at': None,
            'deleted_by': None
        }

        conn.execute('''
            INSERT INTO documents
            (id, filename, category, description, uploader, upload_date,
             file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            doc_data['id'], doc_data['filename'], doc_data['category'],
            doc_data['description'], doc_data['uploader'], doc_data['upload_date'],
            doc_data['file_size'], doc_data['mime_type'], doc_data['storage_path'],
            doc_data['tags'], doc_data['deleted'], doc_data['deleted_at'],
            doc_data['deleted_by']
        ))
        conn.commit()
        return doc_data
    finally:
        conn.close()


class TestDocumentDeletion:
    """Test document soft deletion and restoration."""

    def test_soft_delete_document_success(self):
        """Test successful soft deletion of a document."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert test document
            doc_data = insert_test_document(db_path)

            # Soft delete the document
            result = soft_delete_document(
                db_path=db_path,
                doc_id=doc_data['id'],
                deleted_by='admin',
                reason='Outdated information'
            )

            # Verify document is marked as deleted
            assert result['deleted'] == 1
            assert result['deleted_by'] == 'admin'
            assert result['deleted_at'] is not None

            # Verify document not in regular list
            docs = list_documents(db_path, include_deleted=False)
            assert len(docs) == 0

            # Verify document appears with include_deleted=True
            docs = list_documents(db_path, include_deleted=True)
            assert len(docs) == 1
            assert docs[0]['deleted'] == 1

    def test_soft_delete_requires_reason(self):
        """Test that deletion requires a non-empty reason."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert test document
            doc_data = insert_test_document(db_path)

            # Try to delete without reason
            with pytest.raises(DocumentValidationError, match='Deletion reason is required'):
                soft_delete_document(
                    db_path=db_path,
                    doc_id=doc_data['id'],
                    deleted_by='admin',
                    reason=''
                )

            # Try with whitespace-only reason
            with pytest.raises(DocumentValidationError, match='Deletion reason is required'):
                soft_delete_document(
                    db_path=db_path,
                    doc_id=doc_data['id'],
                    deleted_by='admin',
                    reason='   '
                )

    def test_soft_delete_nonexistent_document(self):
        """Test deleting non-existent document raises error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            with pytest.raises(DocumentNotFoundError, match='not found'):
                soft_delete_document(
                    db_path=db_path,
                    doc_id='nonexistent-id',
                    deleted_by='admin',
                    reason='Test reason'
                )

    def test_soft_delete_already_deleted(self):
        """Test deleting already-deleted document raises error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert already-deleted document
            doc_data = insert_test_document(db_path, deleted=1)

            with pytest.raises(DocumentNotFoundError, match='already deleted'):
                soft_delete_document(
                    db_path=db_path,
                    doc_id=doc_data['id'],
                    deleted_by='admin',
                    reason='Test reason'
                )

    def test_restore_document_success(self):
        """Test successful restoration of a deleted document."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert and delete document
            doc_data = insert_test_document(db_path)
            soft_delete_document(
                db_path=db_path,
                doc_id=doc_data['id'],
                deleted_by='admin',
                reason='Test deletion'
            )

            # Restore the document
            result = restore_document(db_path=db_path, doc_id=doc_data['id'])

            # Verify document is restored
            assert result['deleted'] == 0
            assert result['deleted_by'] is None
            assert result['deleted_at'] is None

            # Verify document appears in regular list
            docs = list_documents(db_path, include_deleted=False)
            assert len(docs) == 1
            assert docs[0]['id'] == doc_data['id']

    def test_restore_nonexistent_document(self):
        """Test restoring non-existent document raises error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            with pytest.raises(DocumentNotFoundError, match='not found'):
                restore_document(db_path=db_path, doc_id='nonexistent-id')

    def test_restore_non_deleted_document(self):
        """Test restoring non-deleted document raises error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert active (non-deleted) document
            doc_data = insert_test_document(db_path, deleted=0)

            with pytest.raises(DocumentNotFoundError, match='is not deleted'):
                restore_document(db_path=db_path, doc_id=doc_data['id'])

    def test_soft_delete_preserves_metadata(self):
        """Test that soft deletion preserves all document metadata."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert test document
            doc_data = insert_test_document(db_path)
            original_filename = doc_data['filename']
            original_category = doc_data['category']
            original_uploader = doc_data['uploader']

            # Soft delete
            result = soft_delete_document(
                db_path=db_path,
                doc_id=doc_data['id'],
                deleted_by='admin',
                reason='Test'
            )

            # Verify all original metadata is preserved
            assert result['filename'] == original_filename
            assert result['category'] == original_category
            assert result['uploader'] == original_uploader
            assert result['storage_path'] == doc_data['storage_path']

    def test_restore_preserves_metadata(self):
        """Test that restoration preserves all document metadata."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert, delete, and restore
            doc_data = insert_test_document(db_path)
            soft_delete_document(
                db_path=db_path,
                doc_id=doc_data['id'],
                deleted_by='admin',
                reason='Test'
            )
            result = restore_document(db_path=db_path, doc_id=doc_data['id'])

            # Verify all original metadata is preserved
            assert result['filename'] == doc_data['filename']
            assert result['category'] == doc_data['category']
            assert result['uploader'] == doc_data['uploader']
            assert result['storage_path'] == doc_data['storage_path']

    def test_count_excludes_deleted_by_default(self):
        """Test that count_documents excludes deleted documents by default."""
        with tempfile.TemporaryDirectory() as tmpdir:
            docs_root = Path(tmpdir) / 'documents'
            db_path = docs_root / 'metadata.db'
            init_documents_storage(docs_root, db_path)

            # Insert two documents, delete one
            insert_test_document(db_path, 'doc-1')
            doc2 = insert_test_document(db_path, 'doc-2')
            soft_delete_document(
                db_path=db_path,
                doc_id=doc2['id'],
                deleted_by='admin',
                reason='Test'
            )

            # Count should only include active document
            count = count_documents(db_path, include_deleted=False)
            assert count == 1

            # Count with deleted should include both
            count = count_documents(db_path, include_deleted=True)
            assert count == 2


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
