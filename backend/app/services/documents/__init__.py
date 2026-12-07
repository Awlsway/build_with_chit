"""Document management service module.

Phase 7 WP-07E: Document browse, search, and download.
"""
from .storage import init_documents_storage, get_documents_db_connection
from .service import (
    list_documents,
    search_documents,
    get_document_by_id,
    get_document_file_path,
    count_documents,
    DocumentValidationError,
    DocumentNotFoundError,
)

__all__ = [
    'init_documents_storage',
    'get_documents_db_connection',
    'list_documents',
    'search_documents',
    'get_document_by_id',
    'get_document_file_path',
    'count_documents',
    'DocumentValidationError',
    'DocumentNotFoundError',
]
