"""Document management service layer.

Phase 7 WP-07E: Document browse, search, and download.
Provides document metadata management, file storage, and search.
"""
import json
import uuid
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
import sqlite3
import mimetypes

from .storage import get_documents_db_connection


# File type whitelist (MIME types)
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'image/png',
    'image/jpeg',
}

# File extension to MIME type mapping (fallback)
EXTENSION_TO_MIME = {
    '.pdf': 'application/pdf',
    '.doc': 'application/msword',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.xls': 'application/vnd.ms-excel',
    '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
}

# Maximum file size (50 MB)
MAX_FILE_SIZE = 50 * 1024 * 1024


class DocumentValidationError(Exception):
    """Raised when document validation fails."""
    pass


class DocumentNotFoundError(Exception):
    """Raised when document is not found."""
    pass


def validate_filename(filename: str) -> None:
    """Validate filename for security.

    Args:
        filename: Original filename to validate

    Raises:
        DocumentValidationError: If filename is invalid
    """
    if not filename or not filename.strip():
        raise DocumentValidationError("Filename cannot be empty")

    # Check for path traversal attempts
    if '..' in filename or '/' in filename or '\\' in filename:
        raise DocumentValidationError("Filename cannot contain path separators")

    # Check length
    if len(filename) > 255:
        raise DocumentValidationError("Filename too long (max 255 characters)")


def validate_mime_type(filename: str, mime_type: Optional[str] = None) -> str:
    """Validate and determine MIME type.

    Args:
        filename: Original filename
        mime_type: Provided MIME type (optional)

    Returns:
        Validated MIME type

    Raises:
        DocumentValidationError: If MIME type is not allowed
    """
    # Determine MIME type from extension if not provided
    if not mime_type:
        ext = Path(filename).suffix.lower()
        mime_type = EXTENSION_TO_MIME.get(ext)

    if not mime_type or mime_type not in ALLOWED_MIME_TYPES:
        allowed_extensions = ', '.join(EXTENSION_TO_MIME.keys())
        raise DocumentValidationError(
            f"File type not allowed. Allowed types: {allowed_extensions}"
        )

    return mime_type


def validate_file_size(size: int) -> None:
    """Validate file size.

    Args:
        size: File size in bytes

    Raises:
        DocumentValidationError: If file size exceeds limit
    """
    if size > MAX_FILE_SIZE:
        max_mb = MAX_FILE_SIZE / (1024 * 1024)
        raise DocumentValidationError(f"File size exceeds maximum allowed size of {max_mb}MB")


def validate_category(category: str) -> None:
    """Validate document category.

    Args:
        category: Category to validate

    Raises:
        DocumentValidationError: If category is invalid
    """
    allowed_categories = {'reports', 'policies', 'forms', 'other'}
    if category not in allowed_categories:
        raise DocumentValidationError(
            f"Invalid category '{category}'. Allowed: {', '.join(allowed_categories)}"
        )


def generate_storage_path(mime_type: str) -> tuple[str, str]:
    """Generate storage path and document ID.

    Uses year/month structure: YYYY/MM/uuid.ext

    Args:
        mime_type: MIME type of the document

    Returns:
        Tuple of (document_id, storage_path)
    """
    doc_id = str(uuid.uuid4())
    now = datetime.now()
    year = now.strftime('%Y')
    month = now.strftime('%m')

    # Determine extension from MIME type
    extension = mimetypes.guess_extension(mime_type) or '.bin'
    if extension == '.jpe':  # Fix common issue with JPEG
        extension = '.jpg'

    storage_path = f"{year}/{month}/{doc_id}{extension}"
    return doc_id, storage_path


def sanitize_tags(tags: Optional[List[str]]) -> Optional[str]:
    """Sanitize and serialize tags to JSON.

    Args:
        tags: List of tag strings

    Returns:
        JSON string of tags, or None if empty
    """
    if not tags:
        return None

    # Remove empty tags and duplicates
    cleaned = list(set(tag.strip() for tag in tags if tag.strip()))
    return json.dumps(cleaned) if cleaned else None


def escape_fts5_query(query: str) -> str:
    """Escape user query for safe use with FTS5 MATCH.

    FTS5 uses special characters like hyphens (-) as operators.
    This function wraps the query in double quotes to treat it as a literal phrase.

    Args:
        query: User search query string

    Returns:
        Escaped query safe for FTS5 MATCH operator
    """
    # Escape double quotes by doubling them
    escaped = query.replace('"', '""')
    # Wrap in double quotes to make it a literal phrase search
    return f'"{escaped}"'


def list_documents(
    db_path: Path,
    category: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    uploader: Optional[str] = None,
    sort_by: str = 'upload_date',
    sort_order: str = 'desc',
    limit: int = 50,
    offset: int = 0,
    include_deleted: bool = False
) -> List[Dict[str, Any]]:
    """List documents with filtering and pagination.

    Args:
        db_path: Path to documents metadata database
        category: Filter by category
        date_from: Filter by upload date (ISO date string, inclusive)
        date_to: Filter by upload date (ISO date string, inclusive)
        uploader: Filter by uploader username
        sort_by: Field to sort by (upload_date, filename, category)
        sort_order: Sort order (asc, desc)
        limit: Maximum number of results
        offset: Pagination offset
        include_deleted: Include soft-deleted documents

    Returns:
        List of document metadata dictionaries
    """
    conn = get_documents_db_connection(db_path)
    try:
        # Build WHERE clause
        where_clauses = []
        params = []

        if not include_deleted:
            where_clauses.append("deleted = 0")

        if category:
            where_clauses.append("category = ?")
            params.append(category)

        if date_from:
            where_clauses.append("upload_date >= ?")
            params.append(f"{date_from}T00:00:00")

        if date_to:
            where_clauses.append("upload_date <= ?")
            params.append(f"{date_to}T23:59:59")

        if uploader:
            where_clauses.append("uploader = ?")
            params.append(uploader)

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

        # Validate sort parameters
        allowed_sort_fields = {'upload_date', 'filename', 'category', 'file_size'}
        if sort_by not in allowed_sort_fields:
            sort_by = 'upload_date'

        allowed_sort_orders = {'asc', 'desc'}
        if sort_order.lower() not in allowed_sort_orders:
            sort_order = 'desc'

        # Execute query
        query = f'''
            SELECT id, filename, category, description, uploader, upload_date,
                   file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by
            FROM documents
            WHERE {where_sql}
            ORDER BY {sort_by} {sort_order.upper()}
            LIMIT ? OFFSET ?
        '''

        cursor = conn.execute(query, params + [limit, offset])
        rows = cursor.fetchall()

        # Convert to dictionaries
        documents = []
        for row in rows:
            doc = dict(row)
            # Parse tags from JSON
            if doc['tags']:
                doc['tags'] = json.loads(doc['tags'])
            else:
                doc['tags'] = []
            documents.append(doc)

        return documents
    finally:
        conn.close()


def search_documents(
    db_path: Path,
    query: str,
    limit: int = 50,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Search documents using full-text search.

    Args:
        db_path: Path to documents metadata database
        query: Search query string
        limit: Maximum number of results
        offset: Pagination offset

    Returns:
        List of matching document metadata dictionaries
    """
    conn = get_documents_db_connection(db_path)
    try:
        # Escape query for safe FTS5 usage
        escaped_query = escape_fts5_query(query)

        # Use FTS5 MATCH query
        cursor = conn.execute('''
            SELECT d.id, d.filename, d.category, d.description, d.uploader, d.upload_date,
                   d.file_size, d.mime_type, d.storage_path, d.tags
            FROM documents_fts fts
            JOIN documents d ON fts.rowid = d.rowid
            WHERE documents_fts MATCH ? AND d.deleted = 0
            ORDER BY d.upload_date DESC
            LIMIT ? OFFSET ?
        ''', (escaped_query, limit, offset))

        rows = cursor.fetchall()

        # Convert to dictionaries
        documents = []
        for row in rows:
            doc = dict(row)
            # Parse tags from JSON
            if doc['tags']:
                doc['tags'] = json.loads(doc['tags'])
            else:
                doc['tags'] = []
            documents.append(doc)

        return documents
    finally:
        conn.close()


def get_document_by_id(db_path: Path, doc_id: str, include_deleted: bool = False) -> Dict[str, Any]:
    """Get document metadata by ID.

    Args:
        db_path: Path to documents metadata database
        doc_id: Document UUID
        include_deleted: Include soft-deleted documents

    Returns:
        Document metadata dictionary

    Raises:
        DocumentNotFoundError: If document not found
    """
    conn = get_documents_db_connection(db_path)
    try:
        where_clause = "id = ?"
        params = [doc_id]

        if not include_deleted:
            where_clause += " AND deleted = 0"

        cursor = conn.execute(f'''
            SELECT id, filename, category, description, uploader, upload_date,
                   file_size, mime_type, storage_path, tags, deleted, deleted_at, deleted_by
            FROM documents
            WHERE {where_clause}
        ''', params)

        row = cursor.fetchone()
        if not row:
            raise DocumentNotFoundError(f"Document {doc_id} not found")

        doc = dict(row)
        # Parse tags from JSON
        if doc['tags']:
            doc['tags'] = json.loads(doc['tags'])
        else:
            doc['tags'] = []

        return doc
    finally:
        conn.close()


def get_document_file_path(documents_root: Path, storage_path: str) -> Path:
    """Get absolute file path for a document.

    Validates that path is within allowed directory (prevents path traversal).

    Args:
        documents_root: Root directory for document storage
        storage_path: Relative storage path from metadata

    Returns:
        Absolute file path

    Raises:
        DocumentValidationError: If path is invalid or outside allowed directory
    """
    # Construct full path
    full_path = (documents_root / 'files' / storage_path).resolve()

    # Validate path is within allowed directory
    allowed_root = (documents_root / 'files').resolve()
    if not str(full_path).startswith(str(allowed_root)):
        raise DocumentValidationError("Invalid storage path: path traversal detected")

    return full_path


def count_documents(
    db_path: Path,
    category: Optional[str] = None,
    include_deleted: bool = False
) -> int:
    """Count documents with optional filtering.

    Args:
        db_path: Path to documents metadata database
        category: Filter by category (optional)
        include_deleted: Include soft-deleted documents

    Returns:
        Number of documents matching criteria
    """
    conn = get_documents_db_connection(db_path)
    try:
        where_clauses = []
        params = []

        if not include_deleted:
            where_clauses.append("deleted = 0")

        if category:
            where_clauses.append("category = ?")
            params.append(category)

        where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

        cursor = conn.execute(f"SELECT COUNT(*) FROM documents WHERE {where_sql}", params)
        return cursor.fetchone()[0]
    finally:
        conn.close()


def upload_document(
    documents_root: Path,
    db_path: Path,
    file_content: bytes,
    filename: str,
    mime_type: Optional[str],
    category: str,
    uploader: str,
    description: Optional[str] = None,
    tags: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Upload a document with metadata.

    Validates file type and size, stores file in filesystem, and records metadata.

    Args:
        documents_root: Root directory for document storage
        db_path: Path to documents metadata database
        file_content: File content as bytes
        filename: Original filename
        mime_type: MIME type (optional, inferred from filename if not provided)
        category: Document category (reports, policies, forms, other)
        uploader: Username of uploader
        description: Optional description
        tags: Optional list of tags

    Returns:
        Document metadata dictionary

    Raises:
        DocumentValidationError: If validation fails
    """
    # Validate filename
    validate_filename(filename)

    # Validate file size
    file_size = len(file_content)
    validate_file_size(file_size)

    # Validate and determine MIME type
    mime_type = validate_mime_type(filename, mime_type)

    # Validate category
    validate_category(category)

    # Generate storage path and ID
    doc_id, storage_path = generate_storage_path(mime_type)

    # Create full file path
    file_path = get_document_file_path(documents_root, storage_path)

    # Ensure parent directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)

    # Write file to storage
    try:
        with open(file_path, 'wb') as f:
            f.write(file_content)
    except Exception as e:
        raise DocumentValidationError(f"Failed to save file: {str(e)}")

    # Prepare metadata
    upload_date = datetime.now().isoformat()
    tags_json = sanitize_tags(tags)

    # Insert metadata into database
    conn = get_documents_db_connection(db_path)
    try:
        conn.execute('''
            INSERT INTO documents (
                id, filename, category, description, uploader, upload_date,
                file_size, mime_type, storage_path, tags, deleted
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        ''', (
            doc_id,
            filename,
            category,
            description,
            uploader,
            upload_date,
            file_size,
            mime_type,
            storage_path,
            tags_json
        ))
        conn.commit()
    except Exception as e:
        # Clean up file if database insert fails
        try:
            file_path.unlink(missing_ok=True)
        except Exception:
            pass  # Best effort cleanup
        raise DocumentValidationError(f"Failed to save document metadata: {str(e)}")
    finally:
        conn.close()

    # Return document metadata
    return {
        'id': doc_id,
        'filename': filename,
        'category': category,
        'description': description,
        'uploader': uploader,
        'upload_date': upload_date,
        'file_size': file_size,
        'mime_type': mime_type,
        'storage_path': storage_path,
        'tags': tags or []
    }


def soft_delete_document(
    db_path: Path,
    doc_id: str,
    deleted_by: str,
    reason: str
) -> Dict[str, Any]:
    """Soft delete a document.

    Marks document as deleted without removing file or metadata.
    Requires a reason for audit trail.

    Args:
        db_path: Path to documents metadata database
        doc_id: Document UUID
        deleted_by: Username performing the deletion
        reason: Reason for deletion (for audit trail)

    Returns:
        Document metadata dictionary including deletion info

    Raises:
        DocumentNotFoundError: If document not found or already deleted
        DocumentValidationError: If reason is empty
    """
    if not reason or not reason.strip():
        raise DocumentValidationError("Deletion reason is required")

    conn = get_documents_db_connection(db_path)
    try:
        # Check document exists and is not already deleted
        cursor = conn.execute(
            'SELECT id, filename, deleted FROM documents WHERE id = ?',
            (doc_id,)
        )
        row = cursor.fetchone()

        if not row:
            raise DocumentNotFoundError(f"Document {doc_id} not found")

        if row['deleted'] == 1:
            raise DocumentNotFoundError(f"Document {doc_id} is already deleted")

        # Soft delete: set deleted flag and metadata
        deleted_at = datetime.now().isoformat()
        conn.execute('''
            UPDATE documents
            SET deleted = 1, deleted_at = ?, deleted_by = ?
            WHERE id = ?
        ''', (deleted_at, deleted_by, doc_id))

        conn.commit()

        # Return updated document with deletion info
        return get_document_by_id(db_path, doc_id, include_deleted=True)

    finally:
        conn.close()


def restore_document(
    db_path: Path,
    doc_id: str
) -> Dict[str, Any]:
    """Restore a soft-deleted document.

    Clears deletion flag and metadata, making document visible again.
    Admin-only operation.

    Args:
        db_path: Path to documents metadata database
        doc_id: Document UUID

    Returns:
        Restored document metadata dictionary

    Raises:
        DocumentNotFoundError: If document not found or not deleted
    """
    conn = get_documents_db_connection(db_path)
    try:
        # Check document exists and is deleted
        cursor = conn.execute(
            'SELECT id, filename, deleted FROM documents WHERE id = ?',
            (doc_id,)
        )
        row = cursor.fetchone()

        if not row:
            raise DocumentNotFoundError(f"Document {doc_id} not found")

        if row['deleted'] == 0:
            raise DocumentNotFoundError(f"Document {doc_id} is not deleted")

        # Restore: clear deleted flag and metadata
        conn.execute('''
            UPDATE documents
            SET deleted = 0, deleted_at = NULL, deleted_by = NULL
            WHERE id = ?
        ''', (doc_id,))

        conn.commit()

        # Return restored document
        return get_document_by_id(db_path, doc_id, include_deleted=False)

    finally:
        conn.close()
