"""Document management API endpoints.

Phase 7 WP-07E: Document browse, search, and download.
Phase 7 WP-07F: Document upload.
"""
from typing import Optional, List, Dict, Any
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile, File, Form
from pydantic import BaseModel

from ..core.guards import get_current_user
from ..core.audit import log_audit_event, AuditAction, AuditResult
from ..services.documents.service import (
    list_documents,
    search_documents,
    get_document_by_id,
    get_document_file_path,
    count_documents,
    upload_document,
    DocumentNotFoundError,
    DocumentValidationError,
)


router = APIRouter(prefix="/api/documents", tags=["documents"])


class DocumentMetadata(BaseModel):
    """Document metadata response model."""
    id: str
    filename: str
    category: str
    description: Optional[str]
    uploader: str
    upload_date: str
    file_size: int
    mime_type: str
    tags: List[str]


class DocumentListResponse(BaseModel):
    """Document list response with pagination info."""
    documents: List[DocumentMetadata]
    total: int
    limit: int
    offset: int


class DocumentSearchResponse(BaseModel):
    """Document search response."""
    documents: List[DocumentMetadata]
    query: str
    total: int


def get_documents_config(request):
    """Get document storage configuration from app state."""
    if not hasattr(request.app.state, 'documents_root'):
        raise HTTPException(status_code=500, detail="Document storage not configured")
    return {
        'documents_root': request.app.state.documents_root,
        'documents_db': request.app.state.documents_db,
        'audit_db': request.app.state.audit_db,
    }


@router.get("/", response_model=DocumentListResponse)
async def list_documents_endpoint(
    request,
    category: Optional[str] = Query(None, description="Filter by category"),
    date_from: Optional[str] = Query(None, description="Filter by upload date (ISO date, YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="Filter by upload date (ISO date, YYYY-MM-DD)"),
    uploader: Optional[str] = Query(None, description="Filter by uploader username"),
    sort_by: str = Query("upload_date", description="Sort field (upload_date, filename, category, file_size)"),
    sort_order: str = Query("desc", description="Sort order (asc, desc)"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    user: dict = Depends(get_current_user)
):
    """
    List documents with filtering, sorting, and pagination.

    Requires authentication. All authenticated users can list documents.

    Args:
        category: Filter by document category (reports, policies, forms, other)
        date_from: Filter by minimum upload date (ISO format: YYYY-MM-DD)
        date_to: Filter by maximum upload date (ISO format: YYYY-MM-DD)
        uploader: Filter by uploader username
        sort_by: Field to sort by (upload_date, filename, category, file_size)
        sort_order: Sort order (asc, desc)
        limit: Maximum number of results per page (1-100)
        offset: Pagination offset

    Returns:
        DocumentListResponse with documents list and pagination info
    """
    config = get_documents_config(request)

    try:
        # List documents
        documents = list_documents(
            db_path=config['documents_db'],
            category=category,
            date_from=date_from,
            date_to=date_to,
            uploader=uploader,
            sort_by=sort_by,
            sort_order=sort_order,
            limit=limit,
            offset=offset,
            include_deleted=False
        )

        # Get total count (for pagination)
        total = count_documents(
            db_path=config['documents_db'],
            category=category,
            include_deleted=False
        )

        # Convert to response models
        document_models = [
            DocumentMetadata(
                id=doc['id'],
                filename=doc['filename'],
                category=doc['category'],
                description=doc['description'],
                uploader=doc['uploader'],
                upload_date=doc['upload_date'],
                file_size=doc['file_size'],
                mime_type=doc['mime_type'],
                tags=doc['tags']
            )
            for doc in documents
        ]

        return DocumentListResponse(
            documents=document_models,
            total=total,
            limit=limit,
            offset=offset
        )

    except Exception as e:
        # Log error
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            details={'error': str(e), 'action': 'list_documents'}
        )
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")


@router.get("/search", response_model=DocumentSearchResponse)
async def search_documents_endpoint(
    request,
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    user: dict = Depends(get_current_user)
):
    """
    Search documents by filename, description, and tags.

    Uses full-text search to find matching documents.

    Args:
        q: Search query string (minimum 1 character)
        limit: Maximum number of results (1-100)
        offset: Pagination offset

    Returns:
        DocumentSearchResponse with matching documents
    """
    config = get_documents_config(request)

    try:
        # Search documents
        documents = search_documents(
            db_path=config['documents_db'],
            query=q,
            limit=limit,
            offset=offset
        )

        # Convert to response models
        document_models = [
            DocumentMetadata(
                id=doc['id'],
                filename=doc['filename'],
                category=doc['category'],
                description=doc['description'],
                uploader=doc['uploader'],
                upload_date=doc['upload_date'],
                file_size=doc['file_size'],
                mime_type=doc['mime_type'],
                tags=doc['tags']
            )
            for doc in documents
        ]

        # Audit search query
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,  # Reuse existing action
            AuditResult.SUCCESS,
            details={'action': 'search_documents', 'query': q, 'results': len(documents)}
        )

        return DocumentSearchResponse(
            documents=document_models,
            query=q,
            total=len(documents)
        )

    except Exception as e:
        # Log error
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            details={'error': str(e), 'action': 'search_documents', 'query': q}
        )
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/{doc_id}")
async def get_document_metadata_endpoint(
    request,
    doc_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Get document metadata by ID.

    Args:
        doc_id: Document UUID

    Returns:
        Document metadata
    """
    config = get_documents_config(request)

    try:
        # Get document metadata
        doc = get_document_by_id(
            db_path=config['documents_db'],
            doc_id=doc_id,
            include_deleted=False
        )

        # Audit access
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,  # Reuse existing action
            AuditResult.SUCCESS,
            target=doc_id,
            details={'action': 'get_document_metadata', 'filename': doc['filename']}
        )

        return DocumentMetadata(
            id=doc['id'],
            filename=doc['filename'],
            category=doc['category'],
            description=doc['description'],
            uploader=doc['uploader'],
            upload_date=doc['upload_date'],
            file_size=doc['file_size'],
            mime_type=doc['mime_type'],
            tags=doc['tags']
        )

    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            target=doc_id,
            details={'error': str(e), 'action': 'get_document_metadata'}
        )
        raise HTTPException(status_code=500, detail=f"Failed to get document: {str(e)}")


@router.get("/{doc_id}/download")
async def download_document_endpoint(
    request,
    doc_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Download document file.

    Serves the document file with proper headers for download or preview.
    All document downloads are audited.

    Args:
        doc_id: Document UUID

    Returns:
        File content as Response with appropriate headers
    """
    config = get_documents_config(request)

    try:
        # Get document metadata
        doc = get_document_by_id(
            db_path=config['documents_db'],
            doc_id=doc_id,
            include_deleted=False
        )

        # Get file path and validate
        file_path = get_document_file_path(
            documents_root=config['documents_root'],
            storage_path=doc['storage_path']
        )

        # Check if file exists
        if not file_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Document file not found: {doc['filename']}"
            )

        # Read file content
        with open(file_path, 'rb') as f:
            content = f.read()

        # Audit download
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,  # Reuse existing action (should be DOCUMENT_DOWNLOADED)
            AuditResult.SUCCESS,
            target=doc_id,
            details={
                'action': 'download_document',
                'filename': doc['filename'],
                'mime_type': doc['mime_type'],
                'file_size': doc['file_size']
            }
        )

        # Determine Content-Disposition (inline for PDFs/images, attachment for others)
        if doc['mime_type'] in ['application/pdf', 'image/png', 'image/jpeg']:
            disposition = f'inline; filename="{doc["filename"]}"'
        else:
            disposition = f'attachment; filename="{doc["filename"]}"'

        # Return file response
        return Response(
            content=content,
            media_type=doc['mime_type'],
            headers={
                'Content-Disposition': disposition,
                'Content-Length': str(len(content))
            }
        )

    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DocumentValidationError as e:
        # Path traversal or other validation error
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.DENIED,
            target=doc_id,
            details={'error': str(e), 'action': 'download_document'}
        )
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            target=doc_id,
            details={'error': str(e), 'action': 'download_document'}
        )
        raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")


@router.post("/upload", response_model=DocumentMetadata, status_code=201)
async def upload_document_endpoint(
    request,
    file: UploadFile = File(..., description="File to upload"),
    category: str = Form(..., description="Document category (reports, policies, forms, other)"),
    description: Optional[str] = Form(None, description="Optional description"),
    tags: Optional[str] = Form(None, description="Optional comma-separated tags"),
    user: dict = Depends(get_current_user)
):
    """
    Upload a document with metadata.

    Accepts multipart/form-data with file and metadata fields.
    Validates file type (PDF, DOC, DOCX, XLS, XLSX, PNG, JPG) and size (50MB limit).

    Args:
        file: File to upload
        category: Document category (reports, policies, forms, other)
        description: Optional description
        tags: Optional comma-separated tags (e.g., "quarterly,2024,health")

    Returns:
        DocumentMetadata with 201 Created status

    Raises:
        400: Validation error (file type, size, category)
        500: Server error during upload
    """
    config = get_documents_config(request)

    try:
        # Read file content
        file_content = await file.read()

        # Parse tags from comma-separated string
        tag_list = None
        if tags:
            tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]

        # Upload document
        doc = upload_document(
            documents_root=config['documents_root'],
            db_path=config['documents_db'],
            file_content=file_content,
            filename=file.filename,
            mime_type=file.content_type,
            category=category,
            uploader=user['username'],
            description=description,
            tags=tag_list
        )

        # Audit log upload
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,  # Reuse existing action (should be DOCUMENT_UPLOADED)
            AuditResult.SUCCESS,
            target=doc['id'],
            details={
                'action': 'upload_document',
                'filename': doc['filename'],
                'category': doc['category'],
                'file_size': doc['file_size'],
                'mime_type': doc['mime_type']
            }
        )

        return DocumentMetadata(
            id=doc['id'],
            filename=doc['filename'],
            category=doc['category'],
            description=doc['description'],
            uploader=doc['uploader'],
            upload_date=doc['upload_date'],
            file_size=doc['file_size'],
            mime_type=doc['mime_type'],
            tags=doc['tags']
        )

    except DocumentValidationError as e:
        # Validation error - return 400
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.DENIED,
            details={
                'action': 'upload_document',
                'filename': file.filename if file else 'unknown',
                'error': str(e)
            }
        )
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Server error - return 500
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            details={
                'action': 'upload_document',
                'filename': file.filename if file else 'unknown',
                'error': str(e)
            }
        )
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
class DeleteDocumentRequest(BaseModel):
    """Request body for document deletion."""
    reason: str


class RestoreDocumentResponse(BaseModel):
    """Response after document restoration."""
    document: DocumentMetadata
    message: str


def get_documents_config(request):
    """Get document storage configuration from app state."""
    if not hasattr(request.app.state, 'documents_root'):
        raise HTTPException(status_code=500, detail="Document storage not configured")
    return {
        'documents_root': request.app.state.documents_root,
        'documents_db': request.app.state.documents_db,
        'audit_db': request.app.state.audit_db,
    }


@router.get("/", response_model=DocumentListResponse)
async def list_documents_endpoint(
    request,
    category: Optional[str] = Query(None, description="Filter by category"),
    date_from: Optional[str] = Query(None, description="Filter by upload date (ISO date, YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="Filter by upload date (ISO date, YYYY-MM-DD)"),
    uploader: Optional[str] = Query(None, description="Filter by uploader username"),
    sort_by: str = Query("upload_date", description="Sort field (upload_date, filename, category, file_size)"),
    sort_order: str = Query("desc", description="Sort order (asc, desc)"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results per page"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    user: dict = Depends(get_current_user)
):
    """
    List documents with filtering, sorting, and pagination.

    Requires authentication. All authenticated users can list documents.

    Args:
        category: Filter by document category (reports, policies, forms, other)
        date_from: Filter by minimum upload date (ISO format: YYYY-MM-DD)
        date_to: Filter by maximum upload date (ISO format: YYYY-MM-DD)
        uploader: Filter by uploader username
        sort_by: Field to sort by (upload_date, filename, category, file_size)
        sort_order: Sort order (asc, desc)
        limit: Maximum number of results per page (1-100)
        offset: Pagination offset

    Returns:
        DocumentListResponse with documents list and pagination info
    """
    config = get_documents_config(request)

    try:
        # List documents
        documents = list_documents(
            db_path=config['documents_db'],
            category=category,
            date_from=date_from,
            date_to=date_to,
            uploader=uploader,
            sort_by=sort_by,
            sort_order=sort_order,
            limit=limit,
            offset=offset,
            include_deleted=False
        )

        # Get total count (for pagination)
        total = count_documents(
            db_path=config['documents_db'],
            category=category,
            include_deleted=False
        )

        # Convert to response models
        document_models = [
            DocumentMetadata(
                id=doc['id'],
                filename=doc['filename'],
                category=doc['category'],
                description=doc['description'],
                uploader=doc['uploader'],
                upload_date=doc['upload_date'],
                file_size=doc['file_size'],
                mime_type=doc['mime_type'],
                tags=doc['tags']
            )
            for doc in documents
        ]

        return DocumentListResponse(
            documents=document_models,
            total=total,
            limit=limit,
            offset=offset
        )

    except Exception as e:
        # Log error
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            details={'error': str(e), 'action': 'list_documents'}
        )
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")


@router.get("/search", response_model=DocumentSearchResponse)
async def search_documents_endpoint(
    request,
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    user: dict = Depends(get_current_user)
):
    """
    Search documents by filename, description, and tags.

    Uses full-text search to find matching documents.

    Args:
        q: Search query string (minimum 1 character)
        limit: Maximum number of results (1-100)
        offset: Pagination offset

    Returns:
        DocumentSearchResponse with matching documents
    """
    config = get_documents_config(request)

    try:
        # Search documents
        documents = search_documents(
            db_path=config['documents_db'],
            query=q,
            limit=limit,
            offset=offset
        )

        # Convert to response models
        document_models = [
            DocumentMetadata(
                id=doc['id'],
                filename=doc['filename'],
                category=doc['category'],
                description=doc['description'],
                uploader=doc['uploader'],
                upload_date=doc['upload_date'],
                file_size=doc['file_size'],
                mime_type=doc['mime_type'],
                tags=doc['tags']
            )
            for doc in documents
        ]

        # Audit search query
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,  # Reuse existing action
            AuditResult.SUCCESS,
            details={'action': 'search_documents', 'query': q, 'results': len(documents)}
        )

        return DocumentSearchResponse(
            documents=document_models,
            query=q,
            total=len(documents)
        )

    except Exception as e:
        # Log error
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            details={'error': str(e), 'action': 'search_documents', 'query': q}
        )
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/{doc_id}")
async def get_document_metadata_endpoint(
    request,
    doc_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Get document metadata by ID.

    Args:
        doc_id: Document UUID

    Returns:
        Document metadata
    """
    config = get_documents_config(request)

    try:
        # Get document metadata
        doc = get_document_by_id(
            db_path=config['documents_db'],
            doc_id=doc_id,
            include_deleted=False
        )

        # Audit access
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,  # Reuse existing action
            AuditResult.SUCCESS,
            target=doc_id,
            details={'action': 'get_document_metadata', 'filename': doc['filename']}
        )

        return DocumentMetadata(
            id=doc['id'],
            filename=doc['filename'],
            category=doc['category'],
            description=doc['description'],
            uploader=doc['uploader'],
            upload_date=doc['upload_date'],
            file_size=doc['file_size'],
            mime_type=doc['mime_type'],
            tags=doc['tags']
        )

    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            target=doc_id,
            details={'error': str(e), 'action': 'get_document_metadata'}
        )
        raise HTTPException(status_code=500, detail=f"Failed to get document: {str(e)}")


@router.get("/{doc_id}/download")
async def download_document_endpoint(
    request,
    doc_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Download document file.

    Serves the document file with proper headers for download or preview.
    All document downloads are audited.

    Args:
        doc_id: Document UUID

    Returns:
        File content as Response with appropriate headers
    """
    config = get_documents_config(request)

    try:
        # Get document metadata
        doc = get_document_by_id(
            db_path=config['documents_db'],
            doc_id=doc_id,
            include_deleted=False
        )

        # Get file path and validate
        file_path = get_document_file_path(
            documents_root=config['documents_root'],
            storage_path=doc['storage_path']
        )

        # Check if file exists
        if not file_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Document file not found: {doc['filename']}"
            )

        # Read file content
        with open(file_path, 'rb') as f:
            content = f.read()

        # Audit download
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,  # Reuse existing action (should be DOCUMENT_DOWNLOADED)
            AuditResult.SUCCESS,
            target=doc_id,
            details={
                'action': 'download_document',
                'filename': doc['filename'],
                'mime_type': doc['mime_type'],
                'file_size': doc['file_size']
            }
        )

        # Determine Content-Disposition (inline for PDFs/images, attachment for others)
        if doc['mime_type'] in ['application/pdf', 'image/png', 'image/jpeg']:
            disposition = f'inline; filename="{doc["filename"]}"'
        else:
            disposition = f'attachment; filename="{doc["filename"]}"'

        # Return file response
        return Response(
            content=content,
            media_type=doc['mime_type'],
            headers={
                'Content-Disposition': disposition,
                'Content-Length': str(len(content))
            }
        )

    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DocumentValidationError as e:
        # Path traversal or other validation error
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.DENIED,
            target=doc_id,
            details={'error': str(e), 'action': 'download_document'}
        )
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.ACCESS_DENIED,
            AuditResult.FAILURE,
            target=doc_id,
            details={'error': str(e), 'action': 'download_document'}
        )
        raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")


@router.delete("/{doc_id}", status_code=204)
async def delete_document_endpoint(
    request,
    doc_id: str,
    delete_request: DeleteDocumentRequest,
    user: dict = Depends(get_current_user)
):
    """
    Soft delete a document.

    Marks document as deleted without removing the file. Requires a reason
    for the audit trail. All authenticated users can delete documents.

    Args:
        doc_id: Document UUID
        delete_request: Deletion request with reason

    Returns:
        204 No Content on success
    """
    config = get_documents_config(request)

    try:
        # Soft delete the document
        doc = soft_delete_document(
            db_path=config['documents_db'],
            doc_id=doc_id,
            deleted_by=user['username'],
            reason=delete_request.reason
        )

        # Audit deletion
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.DOCUMENT_DELETED,
            AuditResult.SUCCESS,
            target=doc_id,
            details={
                'filename': doc['filename'],
                'reason': delete_request.reason,
                'category': doc['category']
            }
        )

        # Return 204 No Content
        return Response(status_code=204)

    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except DocumentValidationError as e:
        # Invalid reason or other validation error
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.DOCUMENT_DELETED,
            AuditResult.FAILURE,
            target=doc_id,
            details={'error': str(e), 'reason': delete_request.reason}
        )
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.DOCUMENT_DELETED,
            AuditResult.FAILURE,
            target=doc_id,
            details={'error': str(e), 'reason': delete_request.reason}
        )
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")


@router.post("/{doc_id}/restore", response_model=RestoreDocumentResponse)
@router.post("/{doc_id}/restore", response_model=RestoreDocumentResponse)
async def restore_document_endpoint(
    request,
    doc_id: str,
    user: dict = Depends(require_admin)
):
    """
    Restore a soft-deleted document.

    Admin-only operation. Clears deletion flag and makes document visible again.

    Args:
        doc_id: Document UUID

    Returns:
        Restored document metadata
    """
    config = get_documents_config(request)

    try:
        # Restore the document
        doc = restore_document(
            db_path=config['documents_db'],
            doc_id=doc_id
        )

        # Audit restoration
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.DOCUMENT_RESTORED,
            AuditResult.SUCCESS,
            target=doc_id,
            details={
                'filename': doc['filename'],
                'category': doc['category'],
                'originally_deleted_by': doc.get('deleted_by')
            }
        )

        # Return restored document
        return RestoreDocumentResponse(
            document=DocumentMetadata(
                id=doc['id'],
                filename=doc['filename'],
                category=doc['category'],
                description=doc['description'],
                uploader=doc['uploader'],
                upload_date=doc['upload_date'],
                file_size=doc['file_size'],
                mime_type=doc['mime_type'],
                tags=doc['tags']
            ),
            message=f"Document '{doc['filename']}' restored successfully"
        )

    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        log_audit_event(
            config['audit_db'],
            user['username'],
            AuditAction.DOCUMENT_RESTORED,
            AuditResult.FAILURE,
            target=doc_id,
            details={'error': str(e)}
        )
        raise HTTPException(status_code=500, detail=f"Restore failed: {str(e)}")
