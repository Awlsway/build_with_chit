"""Supervision API endpoints - Phase 7 WP-07H.

Endpoints for supervision report creation, editing, and listing.
"""
from typing import List, Optional, Literal
from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException, Request
from pydantic import BaseModel, Field

from ..core.guards import require_clinical_access
from ..core.errors import ErrorCode, api_error, not_found
from ..services.supervision.supervision_storage import init_supervision_db
from ..services.supervision.repository import SupervisionRepository
from ..services.supervision.service import (
    SupervisionService,
    ValidationError,
    AuthorizationError,
    NotFoundError,
    SupervisionError
)


router = APIRouter()


# ============================================================================
# Pydantic Models - Request/Response Schemas
# ============================================================================

class ActionItemRequest(BaseModel):
    """Action item in create/update request."""
    description: str = Field(..., min_length=1, description="Action item description")
    due_date: Optional[str] = Field(None, description="Due date (ISO 8601: YYYY-MM-DD)")
    status: Literal['pending', 'completed', 'cancelled'] = Field('pending', description="Action item status")


class CreateDraftRequest(BaseModel):
    """Create supervision draft request."""
    supervisee: str = Field(..., min_length=1, description="Username of supervisee")
    visit_date: str = Field(..., description="Visit date (ISO 8601: YYYY-MM-DD)")
    facility: str = Field(..., min_length=1, description="Facility name")
    topics_covered: List[str] = Field(default_factory=list, description="Topics covered during visit")
    observations: Optional[str] = Field(None, description="General observations")
    strengths: Optional[str] = Field(None, description="Identified strengths")
    areas_for_improvement: Optional[str] = Field(None, description="Areas for improvement")
    action_items: List[ActionItemRequest] = Field(default_factory=list, description="Action items")


class UpdateDraftRequest(BaseModel):
    """Update supervision draft request (partial update)."""
    supervisee: Optional[str] = Field(None, min_length=1, description="Username of supervisee")
    visit_date: Optional[str] = Field(None, description="Visit date (ISO 8601: YYYY-MM-DD)")
    facility: Optional[str] = Field(None, min_length=1, description="Facility name")
    topics_covered: Optional[List[str]] = Field(None, description="Topics covered during visit")
    observations: Optional[str] = Field(None, description="General observations")
    strengths: Optional[str] = Field(None, description="Identified strengths")
    areas_for_improvement: Optional[str] = Field(None, description="Areas for improvement")
    action_items: Optional[List[ActionItemRequest]] = Field(None, description="Action items")


class ActionItemResponse(BaseModel):
    """Action item in response."""
    id: int = Field(..., description="Action item ID")
    description: str = Field(..., description="Action item description")
    due_date: Optional[str] = Field(None, description="Due date (ISO 8601)")
    status: str = Field(..., description="Action item status")
    created_at: str = Field(..., description="Creation timestamp (ISO 8601)")


class DraftResponse(BaseModel):
    """Full supervision draft response."""
    id: str = Field(..., description="Draft ID (UUID)")
    supervisor: str = Field(..., description="Supervisor username")
    supervisee: str = Field(..., description="Supervisee username")
    visit_date: str = Field(..., description="Visit date (ISO 8601)")
    facility: str = Field(..., description="Facility name")
    topics_covered: List[str] = Field(..., description="Topics covered")
    observations: Optional[str] = Field(None, description="Observations")
    strengths: Optional[str] = Field(None, description="Strengths")
    areas_for_improvement: Optional[str] = Field(None, description="Areas for improvement")
    action_items: List[ActionItemResponse] = Field(..., description="Action items")
    status: str = Field(..., description="Draft status (draft/issued)")
    created_at: str = Field(..., description="Creation timestamp (ISO 8601)")
    updated_at: str = Field(..., description="Last update timestamp (ISO 8601)")
    issued_at: Optional[str] = Field(None, description="Issued timestamp (ISO 8601)")


class DraftListItemResponse(BaseModel):
    """Draft summary for list endpoint."""
    id: str = Field(..., description="Draft ID (UUID)")
    supervisor: str = Field(..., description="Supervisor username")
    supervisee: str = Field(..., description="Supervisee username")
    visit_date: str = Field(..., description="Visit date (ISO 8601)")
    facility: str = Field(..., description="Facility name")
    status: str = Field(..., description="Draft status (draft/issued)")
    created_at: str = Field(..., description="Creation timestamp (ISO 8601)")
    updated_at: str = Field(..., description="Last update timestamp (ISO 8601)")
    issued_at: Optional[str] = Field(None, description="Issued timestamp (ISO 8601)")


class DraftListResponse(BaseModel):
    """Draft list response with metadata."""
    drafts: List[DraftListItemResponse] = Field(..., description="List of drafts")
    total: int = Field(..., description="Total count in this response")
    limit: int = Field(..., description="Limit applied")
    offset: int = Field(..., description="Offset applied")


class CreateDraftResponse(BaseModel):
    """Create draft response."""
    id: str = Field(..., description="Created draft ID (UUID)")
    message: str = Field(..., description="Success message")


class CommentRequest(BaseModel):
    """Create or update comment request."""
    comment_text: str = Field(..., min_length=1, description="Comment text")


class CommentResponse(BaseModel):
    """Comment response."""
    id: int = Field(..., description="Comment ID")
    draft_id: str = Field(..., description="Draft ID")
    author: str = Field(..., description="Comment author username")
    comment_text: str = Field(..., description="Comment text")
    created_at: str = Field(..., description="Creation timestamp (ISO 8601)")
    updated_at: str = Field(..., description="Last update timestamp (ISO 8601)")


class IssueResponse(BaseModel):
    """Issue draft response."""
    message: str = Field(..., description="Success message")
    draft: DraftResponse = Field(..., description="Updated draft (now issued)")



# ============================================================================
# Helper Functions
# ============================================================================

def _get_supervision_service(request: Request) -> SupervisionService:
    """Get supervision service instance from app state.

    Args:
        request: FastAPI request

    Returns:
        SupervisionService instance

    Raises:
        HTTPException: If service not initialized
    """
    if not hasattr(request.app.state, 'supervision_service'):
        # Initialize on first access
        config = request.app.state.config
        db_path = config.storage.root / 'supervision.db'

        # Initialize database
        init_supervision_db(db_path)

        # Create repository and service
        repository = SupervisionRepository(db_path)
        accounts_db_path = config.storage.get_accounts_path()
        service = SupervisionService(repository, accounts_db_path)

        # Cache in app state
        request.app.state.supervision_service = service

    return request.app.state.supervision_service


# ============================================================================
# API Endpoints
# ============================================================================

@router.post('/drafts', response_model=CreateDraftResponse, status_code=201)
def create_draft(
    request: Request,
    draft_data: CreateDraftRequest,
    user: dict = Depends(require_clinical_access)
) -> CreateDraftResponse:
    """Create new supervision draft.

    **Permission:** officer or admin (clinical access required)

    **Args:**
    - supervisee: Username of person being supervised
    - visit_date: Date of supervision visit (ISO 8601: YYYY-MM-DD)
    - facility: Facility name
    - topics_covered: Optional list of topics covered
    - observations: Optional observations text
    - strengths: Optional strengths text
    - areas_for_improvement: Optional areas for improvement text
    - action_items: Optional list of action items

    **Returns:** Created draft ID

    **Errors:**
    - 400: Validation error (invalid data, self-supervision, future date)
    - 403: Authorization error (supervisor role required)
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        # Convert Pydantic model to dict
        draft_dict = draft_data.model_dump()

        # Create draft
        draft_id = service.create_draft(user, draft_dict)

        return CreateDraftResponse(
            id=draft_id,
            message="Supervision draft created successfully"
        )

    except ValidationError as e:
        raise api_error(400, ErrorCode.INVALID_REQUEST, message=str(e))
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))


@router.get('/drafts/{draft_id}', response_model=DraftResponse)
def get_draft(
    request: Request,
    draft_id: str,
    user: dict = Depends(require_clinical_access)
) -> DraftResponse:
    """Get supervision draft by ID.

    **Permission:** Creator or participants (supervisor/supervisee), or admin

    **Returns:** Full draft with action items

    **Errors:**
    - 403: Not authorized to view this draft
    - 404: Draft not found
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        draft = service.get_draft(user, draft_id)
        return DraftResponse(**draft)

    except NotFoundError:
        raise not_found("Draft")
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))


@router.put('/drafts/{draft_id}', response_model=DraftResponse)
def update_draft(
    request: Request,
    draft_id: str,
    updates: UpdateDraftRequest,
    user: dict = Depends(require_clinical_access)
) -> DraftResponse:
    """Update supervision draft.

    **Permission:** Creator only, draft status only

    **Args:** Partial update - only provided fields are updated

    **Returns:** Updated draft

    **Errors:**
    - 400: Validation error
    - 403: Not authorized (not creator or draft already issued)
    - 404: Draft not found
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        # Convert to dict, excluding None values (partial update)
        updates_dict = updates.model_dump(exclude_none=True)

        draft = service.update_draft(user, draft_id, updates_dict)
        return DraftResponse(**draft)

    except ValidationError as e:
        raise api_error(400, ErrorCode.INVALID_REQUEST, message=str(e))
    except NotFoundError:
        raise not_found("Draft")
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))


@router.get('/drafts', response_model=DraftListResponse)
def list_drafts(
    request: Request,
    status: Optional[Literal['draft', 'issued']] = Query(None, description="Filter by status"),
    supervisee: Optional[str] = Query(None, description="Filter by supervisee username"),
    date_from: Optional[str] = Query(None, description="Filter by visit_date >= date_from (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="Filter by visit_date <= date_to (YYYY-MM-DD)"),
    limit: int = Query(100, ge=1, le=500, description="Maximum results to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    user: dict = Depends(require_clinical_access)
) -> DraftListResponse:
    """List supervision drafts with filters.

    **Permission:** officer or admin
    - Non-admin: See own drafts (as supervisor) or drafts about them (as supervisee)
    - Admin: See all drafts

    **Returns:** List of draft summaries (without action items)

    **Errors:**
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        drafts = service.list_drafts(
            current_user=user,
            status=status,
            supervisee=supervisee,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset
        )

        draft_items = [DraftListItemResponse(**draft) for draft in drafts]

        return DraftListResponse(
            drafts=draft_items,
            total=len(draft_items),
            limit=limit,
            offset=offset
        )

    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))


# ============================================================================
# Comments API Endpoints (WP-07I)
# ============================================================================

@router.post('/drafts/{draft_id}/comments', response_model=CommentResponse, status_code=201)
def add_comment(
    request: Request,
    draft_id: str,
    comment_data: CommentRequest,
    user: dict = Depends(require_clinical_access)
) -> CommentResponse:
    """Add comment to supervision draft.

    **Permission:** Anyone who can view the draft (creator, participants, or admin)

    **Args:**
    - comment_text: Comment text (required)

    **Returns:** Created comment

    **Errors:**
    - 400: Validation error (empty comment)
    - 403: Not authorized to view this draft
    - 404: Draft not found
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        comment = service.add_comment(user, draft_id, comment_data.comment_text)
        return CommentResponse(**comment)

    except ValidationError as e:
        raise api_error(400, ErrorCode.INVALID_REQUEST, message=str(e))
    except NotFoundError:
        raise not_found("Draft")
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))


@router.get('/drafts/{draft_id}/comments', response_model=List[CommentResponse])
def get_comments(
    request: Request,
    draft_id: str,
    user: dict = Depends(require_clinical_access)
) -> List[CommentResponse]:
    """Get all comments for a supervision draft.

    **Permission:** Anyone who can view the draft (creator, participants, or admin)

    **Returns:** List of comments ordered by created_at

    **Errors:**
    - 403: Not authorized to view this draft
    - 404: Draft not found
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        comments = service.get_draft_comments(user, draft_id)
        return [CommentResponse(**comment) for comment in comments]

    except NotFoundError:
        raise not_found("Draft")
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))


@router.put('/drafts/{draft_id}/comments/{comment_id}', response_model=CommentResponse)
def update_comment(
    request: Request,
    draft_id: str,
    comment_id: int,
    comment_data: CommentRequest,
    user: dict = Depends(require_clinical_access)
) -> CommentResponse:
    """Update comment text.

    **Permission:** Only the comment author

    **Args:**
    - comment_text: New comment text (required)

    **Returns:** Updated comment

    **Errors:**
    - 400: Validation error (empty comment)
    - 403: Not authorized (not comment author)
    - 404: Comment not found
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        comment = service.update_comment(user, comment_id, comment_data.comment_text)
        return CommentResponse(**comment)

    except ValidationError as e:
        raise api_error(400, ErrorCode.INVALID_REQUEST, message=str(e))
    except NotFoundError:
        raise not_found("Comment")
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))


@router.delete('/drafts/{draft_id}/comments/{comment_id}', status_code=204)
def delete_comment(
    request: Request,
    draft_id: str,
    comment_id: int,
    user: dict = Depends(require_clinical_access)
) -> None:
    """Delete comment.

    **Permission:** Comment author or admin

    **Returns:** 204 No Content on success

    **Errors:**
    - 403: Not authorized (not comment author or admin)
    - 404: Comment not found
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        service.delete_comment(user, comment_id)
        return None

    except NotFoundError:
        raise not_found("Comment")
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))


# ============================================================================
# Issue Workflow API Endpoint (WP-07I)
# ============================================================================

@router.post('/drafts/{draft_id}/issue', response_model=IssueResponse)
def issue_draft(
    request: Request,
    draft_id: str,
    user: dict = Depends(require_clinical_access)
) -> IssueResponse:
    """Issue supervision draft (transition from draft to issued).

    This is a one-way transition. Once issued, the report becomes immutable
    and cannot be edited or returned to draft status.

    **Permission:** Only the creator (supervisor)

    **Returns:** Success message and updated draft

    **Errors:**
    - 403: Not authorized (not creator or already issued)
    - 404: Draft not found
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        updated_draft = service.issue_draft(user, draft_id)

        return IssueResponse(
            message="Supervision report issued successfully",
            draft=DraftResponse(**updated_draft)
        )

    except NotFoundError:
        raise not_found("Draft")
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))
