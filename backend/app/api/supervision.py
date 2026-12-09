"""Supervision API endpoints - Phase 7 WP-07H, WP-07I, and WP-07J.

Endpoints for supervision report creation, editing, listing, comments, issuing, and export.
"""
from typing import List, Optional, Literal
from datetime import datetime
from io import BytesIO
from fastapi import APIRouter, Depends, Query, HTTPException, Request, Response
from pydantic import BaseModel, Field
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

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

def _apply_section_header_style(cell):
    """Apply styling to section headers in Excel export."""
    cell.font = Font(bold=True, size=12, color="FFFFFF")
    cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    cell.alignment = Alignment(horizontal="left", vertical="center")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    cell.border = thin_border


def _apply_header_style(cell):
    """Apply styling to table headers in Excel export."""
    cell.font = Font(bold=True, size=10)
    cell.fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    cell.border = thin_border


def _apply_text_style(cell):
    """Apply styling to regular text cells in Excel export."""
    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    cell.border = thin_border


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

    **Permission:** admin or officer (clinical access required)

    Phase 7 UAT Fix (revised): Officers with clinical access can create supervision drafts.
    Aligns authorization with require_clinical_access guard.
    Guests are denied.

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
    - 403: Authorization error (admin/supervisor role required)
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
@router.get('/drafts/{draft_id}/export.xlsx')
def export_supervision_draft(
    request: Request,
    draft_id: str,
    user: dict = Depends(require_clinical_access)
) -> Response:
    """Export supervision draft to Excel format.

    **Permission:** Creator or participants (supervisor/supervisee), or admin

    **Returns:** Excel file (.xlsx) with all report data formatted for printing/archival

    **Errors:**
    - 403: Not authorized to view this draft
    - 404: Draft not found
    - 500: Internal error
    """
    service = _get_supervision_service(request)

    try:
        # Get draft using service layer (includes authorization)
        draft = service.get_draft(user, draft_id)

        # Get comments for the draft
        comments = service.get_draft_comments(user, draft_id)

        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Supervision Report"

        # Set column widths
        ws.column_dimensions['A'].width = 25
        ws.column_dimensions['B'].width = 60

        current_row = 1

        # === HEADER SECTION ===
        ws[f'A{current_row}'] = "SUPERVISION REPORT"
        ws[f'A{current_row}'].font = Font(bold=True, size=16)
        current_row += 2

        # Status badge
        ws[f'A{current_row}'] = "Status:"
        ws[f'A{current_row}'].font = Font(bold=True)
        ws[f'B{current_row}'] = draft['status'].upper()
        status_cell = ws[f'B{current_row}']
        if draft['status'] == 'draft':
            status_cell.fill = PatternFill(start_color="FFF4CE", end_color="FFF4CE", fill_type="solid")
        else:
            status_cell.fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
        current_row += 2

        # === VISIT DETAILS SECTION ===
        ws[f'A{current_row}'] = "VISIT DETAILS"
        _apply_section_header_style(ws[f'A{current_row}'])
        ws.merge_cells(f'A{current_row}:B{current_row}')
        current_row += 1

        # Supervisor
        ws[f'A{current_row}'] = "Supervisor:"
        ws[f'A{current_row}'].font = Font(bold=True)
        ws[f'B{current_row}'] = draft['supervisor']
        _apply_text_style(ws[f'B{current_row}'])
        current_row += 1

        # Supervisee
        ws[f'A{current_row}'] = "Supervisee:"
        ws[f'A{current_row}'].font = Font(bold=True)
        ws[f'B{current_row}'] = draft['supervisee']
        _apply_text_style(ws[f'B{current_row}'])
        current_row += 1

        # Visit Date
        ws[f'A{current_row}'] = "Visit Date:"
        ws[f'A{current_row}'].font = Font(bold=True)
        try:
            visit_dt = datetime.fromisoformat(draft['visit_date'])
            ws[f'B{current_row}'] = visit_dt.strftime('%Y-%m-%d (%A)')
        except:
            ws[f'B{current_row}'] = draft['visit_date']
        _apply_text_style(ws[f'B{current_row}'])
        current_row += 1

        # Facility
        ws[f'A{current_row}'] = "Facility:"
        ws[f'A{current_row}'].font = Font(bold=True)
        ws[f'B{current_row}'] = draft['facility']
        _apply_text_style(ws[f'B{current_row}'])
        current_row += 2

        # === TOPICS COVERED SECTION ===
        if draft.get('topics_covered'):
            ws[f'A{current_row}'] = "TOPICS COVERED"
            _apply_section_header_style(ws[f'A{current_row}'])
            ws.merge_cells(f'A{current_row}:B{current_row}')
            current_row += 1

            for idx, topic in enumerate(draft['topics_covered'], 1):
                ws[f'A{current_row}'] = f"{idx}."
                ws[f'B{current_row}'] = topic
                _apply_text_style(ws[f'B{current_row}'])
                current_row += 1

            current_row += 1

        # === OBSERVATIONS SECTION ===
        if draft.get('observations'):
            ws[f'A{current_row}'] = "OBSERVATIONS"
            _apply_section_header_style(ws[f'A{current_row}'])
            ws.merge_cells(f'A{current_row}:B{current_row}')
            current_row += 1

            ws[f'A{current_row}'] = draft['observations']
            ws.merge_cells(f'A{current_row}:B{current_row}')
            cell = ws[f'A{current_row}']
            _apply_text_style(cell)
            ws.row_dimensions[current_row].height = None  # Auto height
            current_row += 2

        # === STRENGTHS SECTION ===
        if draft.get('strengths'):
            ws[f'A{current_row}'] = "STRENGTHS"
            _apply_section_header_style(ws[f'A{current_row}'])
            ws.merge_cells(f'A{current_row}:B{current_row}')
            current_row += 1

            ws[f'A{current_row}'] = draft['strengths']
            ws.merge_cells(f'A{current_row}:B{current_row}')
            cell = ws[f'A{current_row}']
            _apply_text_style(cell)
            current_row += 2

        # === AREAS FOR IMPROVEMENT SECTION ===
        if draft.get('areas_for_improvement'):
            ws[f'A{current_row}'] = "AREAS FOR IMPROVEMENT"
            _apply_section_header_style(ws[f'A{current_row}'])
            ws.merge_cells(f'A{current_row}:B{current_row}')
            current_row += 1

            ws[f'A{current_row}'] = draft['areas_for_improvement']
            ws.merge_cells(f'A{current_row}:B{current_row}')
            cell = ws[f'A{current_row}']
            _apply_text_style(cell)
            current_row += 2

        # === ACTION ITEMS SECTION ===
        if draft.get('action_items'):
            ws[f'A{current_row}'] = "ACTION ITEMS"
            _apply_section_header_style(ws[f'A{current_row}'])
            ws.merge_cells(f'A{current_row}:B{current_row}')
            current_row += 1

            # Create action items table with proper columns
            # Adjust column widths for table
            ws.column_dimensions['A'].width = 5
            ws.column_dimensions['B'].width = 50
            ws.column_dimensions['C'].width = 15
            ws.column_dimensions['D'].width = 15

            # Table headers
            headers = ['#', 'Description', 'Due Date', 'Status']
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=current_row, column=col_idx, value=header)
                _apply_header_style(cell)
            current_row += 1

            # Table rows
            for idx, item in enumerate(draft['action_items'], 1):
                # Number
                ws.cell(row=current_row, column=1, value=idx)

                # Description
                desc_cell = ws.cell(row=current_row, column=2, value=item['description'])
                _apply_text_style(desc_cell)

                # Due Date
                due_date_value = item.get('due_date', '')
                if due_date_value:
                    try:
                        due_dt = datetime.fromisoformat(due_date_value)
                        due_date_value = due_dt.strftime('%Y-%m-%d')
                    except:
                        pass
                due_cell = ws.cell(row=current_row, column=3, value=due_date_value)
                _apply_text_style(due_cell)

                # Status
                status_cell = ws.cell(row=current_row, column=4, value=item['status'].upper())
                _apply_text_style(status_cell)
                if item['status'] == 'completed':
                    status_cell.fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
                elif item['status'] == 'cancelled':
                    status_cell.fill = PatternFill(start_color="F8D7DA", end_color="F8D7DA", fill_type="solid")

                current_row += 1

            current_row += 1

        # === COMMENTS SECTION ===
        if comments:
            ws[f'A{current_row}'] = "COMMENTS"
            _apply_section_header_style(ws[f'A{current_row}'])
            ws.merge_cells(f'A{current_row}:B{current_row}')
            current_row += 1

            # Reset column widths for comments
            ws.column_dimensions['A'].width = 25
            ws.column_dimensions['B'].width = 60

            for comment in comments:
                # Author and timestamp header
                author_line = f"{comment['author']}"
                try:
                    created_dt = datetime.fromisoformat(comment['created_at'])
                    timestamp = created_dt.strftime('%Y-%m-%d %H:%M:%S')
                    author_line += f" - {timestamp}"
                except:
                    author_line += f" - {comment['created_at']}"

                ws[f'A{current_row}'] = author_line
                ws[f'A{current_row}'].font = Font(bold=True, size=10)
                ws.merge_cells(f'A{current_row}:B{current_row}')
                current_row += 1

                # Comment text
                ws[f'A{current_row}'] = comment['comment_text']
                ws.merge_cells(f'A{current_row}:B{current_row}')
                cell = ws[f'A{current_row}']
                _apply_text_style(cell)
                ws.row_dimensions[current_row].height = None  # Auto height
                current_row += 1

                # Add spacing between comments
                current_row += 1

            current_row += 1

        # === FOOTER SECTION ===
        current_row += 1
        ws[f'A{current_row}'] = "REPORT METADATA"
        _apply_section_header_style(ws[f'A{current_row}'])
        ws.merge_cells(f'A{current_row}:B{current_row}')
        current_row += 1

        # Reset column widths for metadata
        ws.column_dimensions['A'].width = 25
        ws.column_dimensions['B'].width = 60

        ws[f'A{current_row}'] = "Report ID:"
        ws[f'A{current_row}'].font = Font(bold=True)
        ws[f'B{current_row}'] = draft['id']
        current_row += 1

        ws[f'A{current_row}'] = "Created:"
        ws[f'A{current_row}'].font = Font(bold=True)
        try:
            created_dt = datetime.fromisoformat(draft['created_at'])
            ws[f'B{current_row}'] = created_dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            ws[f'B{current_row}'] = draft['created_at']
        current_row += 1

        ws[f'A{current_row}'] = "Last Updated:"
        ws[f'A{current_row}'].font = Font(bold=True)
        try:
            updated_dt = datetime.fromisoformat(draft['updated_at'])
            ws[f'B{current_row}'] = updated_dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            ws[f'B{current_row}'] = draft['updated_at']
        current_row += 1

        if draft.get('issued_at'):
            ws[f'A{current_row}'] = "Issued:"
            ws[f'A{current_row}'].font = Font(bold=True)
            try:
                issued_dt = datetime.fromisoformat(draft['issued_at'])
                ws[f'B{current_row}'] = issued_dt.strftime('%Y-%m-%d %H:%M:%S')
            except:
                ws[f'B{current_row}'] = draft['issued_at']
            current_row += 1

        ws[f'A{current_row}'] = "Exported:"
        ws[f'A{current_row}'].font = Font(bold=True)
        ws[f'B{current_row}'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # Save to BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)

        # Generate filename
        date_str = datetime.now().strftime('%Y%m%d')
        supervisee_clean = draft['supervisee'].replace(' ', '_')
        filename = f"supervision_report_{supervisee_clean}_{date_str}.xlsx"

        return Response(
            content=output.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )

    except NotFoundError:
        raise not_found("Draft")
    except AuthorizationError as e:
        raise api_error(403, ErrorCode.INSUFFICIENT_PERMISSIONS, message=str(e))
    except SupervisionError as e:
        raise api_error(500, ErrorCode.INTERNAL_ERROR, message=str(e))

