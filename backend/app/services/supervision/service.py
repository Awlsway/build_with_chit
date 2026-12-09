"""Supervision service layer with business logic and validation.

Handles validation, authorization, and coordinates repository operations.
"""
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

from .repository import SupervisionRepository


class SupervisionError(Exception):
    """Base exception for supervision errors."""
    pass


class ValidationError(SupervisionError):
    """Validation error."""
    pass


class AuthorizationError(SupervisionError):
    """Authorization error."""
    pass


class NotFoundError(SupervisionError):
    """Resource not found error."""
    pass


class SupervisionService:
    """Service layer for supervision operations."""

    def __init__(self, repository: SupervisionRepository, accounts_db_path: Path):
        """Initialize service with repository and accounts database.

        Args:
            repository: Supervision repository instance
            accounts_db_path: Path to accounts.db for user validation
        """
        self.repository = repository
        self.accounts_db_path = accounts_db_path

    def _get_user_role(self, username: str) -> Optional[str]:
        """Get user role from accounts database.

        Args:
            username: Username to look up

        Returns:
            User role ('admin', 'officer', 'guest'), or None if not found
        """
        conn = sqlite3.connect(self.accounts_db_path)
        try:
            cursor = conn.execute('SELECT role FROM users WHERE username = ? AND active = 1', (username,))
            row = cursor.fetchone()
            return row[0] if row else None
        finally:
            conn.close()

    def _validate_user_exists(self, username: str) -> None:
        """Validate that user exists and is active.

        Args:
            username: Username to validate

        Raises:
            ValidationError: If user not found or inactive
        """
        role = self._get_user_role(username)
        if role is None:
            raise ValidationError(f'User not found or inactive: {username}')

    def _validate_supervisor_role(self, username: str) -> None:
        """Validate that user has supervisor role (admin or officer).

        Phase 7 UAT Fix (revised): Officers with clinical access can create supervision drafts.
        Aligns with require_clinical_access guard used at API level.
        Guests and inactive users are denied.

        Args:
            username: Username to validate

        Raises:
            AuthorizationError: If user lacks supervisor role
        """
        role = self._get_user_role(username)
        if role not in ('admin', 'officer'):
            raise AuthorizationError(f'User {username} lacks supervisor role (admin or officer required)')

    def _validate_visit_date(self, visit_date: str) -> None:
        """Validate visit date is not in future.

        Args:
            visit_date: ISO 8601 date string (YYYY-MM-DD)

        Raises:
            ValidationError: If date is invalid or in future
        """
        try:
            visit = date.fromisoformat(visit_date)
        except ValueError:
            raise ValidationError(f'Invalid visit_date format: {visit_date}. Expected YYYY-MM-DD.')

        if visit > date.today():
            raise ValidationError(f'Visit date cannot be in future: {visit_date}')

    def _validate_action_items(self, action_items: List[Dict[str, Any]]) -> None:
        """Validate action items structure and dates.

        Args:
            action_items: List of action item dicts

        Raises:
            ValidationError: If action items invalid
        """
        for idx, item in enumerate(action_items):
            if not item.get('description'):
                raise ValidationError(f'Action item {idx + 1}: description required')

            # Validate due_date if present
            if 'due_date' in item and item['due_date']:
                try:
                    due = date.fromisoformat(item['due_date'])
                    # Allow past due dates (for retrospective reports)
                except ValueError:
                    raise ValidationError(
                        f'Action item {idx + 1}: Invalid due_date format: {item["due_date"]}. Expected YYYY-MM-DD.'
                    )

            # Validate status if present
            if 'status' in item and item['status'] not in ('pending', 'completed', 'cancelled'):
                raise ValidationError(
                    f'Action item {idx + 1}: Invalid status: {item["status"]}. '
                    f'Expected pending, completed, or cancelled.'
                )

    def create_draft(self, current_user: dict, draft_data: dict) -> str:
        """Create new supervision draft.

        Args:
            current_user: Current authenticated user dict (from guards)
            draft_data: Draft fields

        Returns:
            Draft ID (UUID)

        Raises:
            ValidationError: If validation fails
            AuthorizationError: If user lacks permission
        """
        # Extract supervisor from draft_data or use current_user
        supervisor = draft_data.get('supervisor', current_user['username'])

        # Validate supervisor role
        self._validate_supervisor_role(supervisor)

        # Ensure current user is the supervisor (can't create drafts for others)
        if supervisor != current_user['username']:
            raise AuthorizationError('Cannot create supervision draft for another supervisor')

        # Validate supervisee exists
        supervisee = draft_data.get('supervisee')
        if not supervisee:
            raise ValidationError('supervisee is required')

        self._validate_user_exists(supervisee)

        # Validate no self-supervision
        if supervisor == supervisee:
            raise ValidationError('Supervisor cannot supervise themselves')

        # Validate visit_date
        visit_date = draft_data.get('visit_date')
        if not visit_date:
            raise ValidationError('visit_date is required')

        self._validate_visit_date(visit_date)

        # Validate facility
        if not draft_data.get('facility'):
            raise ValidationError('facility is required')

        # Validate action items if present
        action_items = draft_data.get('action_items', [])
        if action_items:
            self._validate_action_items(action_items)

        # Ensure supervisor is set correctly
        draft_data['supervisor'] = supervisor

        # Create draft
        try:
            return self.repository.create_draft(draft_data)
        except sqlite3.Error as e:
            raise SupervisionError(f'Database error creating draft: {str(e)}')

    def get_draft(self, current_user: dict, draft_id: str) -> Dict[str, Any]:
        """Get supervision draft by ID.

        Args:
            current_user: Current authenticated user dict
            draft_id: Draft UUID

        Returns:
            Draft dict with action_items

        Raises:
            NotFoundError: If draft not found
            AuthorizationError: If user not authorized to view
        """
        draft = self.repository.get_draft_by_id(draft_id)
        if not draft:
            raise NotFoundError(f'Draft not found: {draft_id}')

        # Check authorization: creator or participants
        username = current_user['username']
        if username not in (draft['supervisor'], draft['supervisee']):
            # Admin can view all
            if current_user['role'] != 'admin':
                raise AuthorizationError('Not authorized to view this draft')

        return draft

    def update_draft(self, current_user: dict, draft_id: str, updates: dict) -> Dict[str, Any]:
        """Update supervision draft.

        Args:
            current_user: Current authenticated user dict
            draft_id: Draft UUID
            updates: Fields to update

        Returns:
            Updated draft dict

        Raises:
            NotFoundError: If draft not found
            AuthorizationError: If user not authorized to edit
            ValidationError: If validation fails
        """
        # Get existing draft
        draft = self.repository.get_draft_by_id(draft_id)
        if not draft:
            raise NotFoundError(f'Draft not found: {draft_id}')

        # Check authorization: creator only
        if draft['supervisor'] != current_user['username']:
            raise AuthorizationError('Only the creator can edit this draft')

        # Check status: only drafts can be edited
        if draft['status'] != 'draft':
            raise AuthorizationError('Cannot edit issued reports')

        # Validate updates
        if 'supervisee' in updates:
            self._validate_user_exists(updates['supervisee'])

            # Prevent self-supervision
            if draft['supervisor'] == updates['supervisee']:
                raise ValidationError('Supervisor cannot supervise themselves')

        if 'visit_date' in updates:
            self._validate_visit_date(updates['visit_date'])

        if 'facility' in updates and not updates['facility']:
            raise ValidationError('facility cannot be empty')

        if 'action_items' in updates:
            self._validate_action_items(updates['action_items'])

        # Update draft
        try:
            success = self.repository.update_draft(draft_id, updates)
            if not success:
                raise NotFoundError(f'Draft not found: {draft_id}')

            # Return updated draft
            return self.repository.get_draft_by_id(draft_id)

        except sqlite3.Error as e:
            raise SupervisionError(f'Database error updating draft: {str(e)}')

    def list_drafts(
        self,
        current_user: dict,
        status: Optional[str] = None,
        supervisee: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List supervision drafts with filters.

        Args:
            current_user: Current authenticated user dict
            status: Filter by status
            supervisee: Filter by supervisee
            date_from: Filter by visit_date >= date_from
            date_to: Filter by visit_date <= date_to
            limit: Maximum results
            offset: Pagination offset

        Returns:
            List of draft dicts (without action_items)
        """
        username = current_user['username']
        role = current_user['role']

        # Admin can see all drafts
        if role == 'admin':
            supervisor_filter = None
            supervisee_filter = supervisee
        else:
            # Non-admin: show own drafts (as supervisor) or drafts about them (as supervisee)
            if supervisee:
                # If supervisee filter specified, only show if it's them
                if supervisee != username:
                    # Can only see drafts where they're supervisor or supervisee
                    # For now, limit to their own involvement
                    supervisee_filter = username
                    supervisor_filter = None
                else:
                    supervisee_filter = supervisee
                    supervisor_filter = None
            else:
                # No supervisee filter: show drafts where user is supervisor OR supervisee
                # This requires OR logic, which is complex with current repository API
                # For now, default to showing drafts where user is supervisor
                supervisor_filter = username
                supervisee_filter = None

        try:
            return self.repository.list_drafts(
                status=status,
                supervisor=supervisor_filter,
                supervisee=supervisee_filter,
                date_from=date_from,
                date_to=date_to,
                limit=limit,
                offset=offset
            )
        except sqlite3.Error as e:
            raise SupervisionError(f'Database error listing drafts: {str(e)}')

    # ============================================================================
    # Comments (WP-07I)
    # ============================================================================

    def add_comment(self, current_user: dict, draft_id: str, comment_text: str) -> Dict[str, Any]:
        """Add comment to supervision draft.

        Args:
            current_user: Current authenticated user dict
            draft_id: Draft UUID
            comment_text: Comment text

        Returns:
            Created comment dict

        Raises:
            NotFoundError: If draft not found
            AuthorizationError: If user not authorized to view draft
            ValidationError: If comment_text empty
        """
        # Validate comment_text
        if not comment_text or not comment_text.strip():
            raise ValidationError('comment_text cannot be empty')

        # Check authorization: must be able to view the draft
        # This reuses existing authorization logic (creator, participants, or admin)
        draft = self.get_draft(current_user, draft_id)
        # If get_draft didn't raise, user is authorized

        # Add comment
        try:
            comment_id = self.repository.add_comment(draft_id, current_user['username'], comment_text.strip())

            # Return created comment
            comment = self.repository.get_comment_by_id(comment_id)
            if not comment:
                raise SupervisionError('Comment created but not found')

            return comment

        except sqlite3.Error as e:
            raise SupervisionError(f'Database error adding comment: {str(e)}')

    def update_comment(self, current_user: dict, comment_id: int, comment_text: str) -> Dict[str, Any]:
        """Update comment text.

        Args:
            current_user: Current authenticated user dict
            comment_id: Comment ID
            comment_text: New comment text

        Returns:
            Updated comment dict

        Raises:
            NotFoundError: If comment not found
            AuthorizationError: If user not the comment author
            ValidationError: If comment_text empty
        """
        # Validate comment_text
        if not comment_text or not comment_text.strip():
            raise ValidationError('comment_text cannot be empty')

        # Get comment for authorization check
        comment = self.repository.get_comment_by_id(comment_id)
        if not comment:
            raise NotFoundError(f'Comment not found: {comment_id}')

        # Check authorization: only author can edit
        if comment['author'] != current_user['username']:
            raise AuthorizationError('Only the comment author can edit this comment')

        # Update comment
        try:
            success = self.repository.update_comment(comment_id, comment_text.strip())
            if not success:
                raise NotFoundError(f'Comment not found: {comment_id}')

            # Return updated comment
            updated = self.repository.get_comment_by_id(comment_id)
            if not updated:
                raise SupervisionError('Comment updated but not found')

            return updated

        except sqlite3.Error as e:
            raise SupervisionError(f'Database error updating comment: {str(e)}')

    def delete_comment(self, current_user: dict, comment_id: int) -> None:
        """Delete comment.

        Args:
            current_user: Current authenticated user dict
            comment_id: Comment ID

        Raises:
            NotFoundError: If comment not found
            AuthorizationError: If user not the comment author or admin
        """
        # Get comment for authorization check
        comment = self.repository.get_comment_by_id(comment_id)
        if not comment:
            raise NotFoundError(f'Comment not found: {comment_id}')

        # Check authorization: author or admin
        username = current_user['username']
        role = current_user['role']

        if comment['author'] != username and role != 'admin':
            raise AuthorizationError('Only the comment author or admin can delete this comment')

        # Delete comment
        try:
            success = self.repository.delete_comment(comment_id)
            if not success:
                raise NotFoundError(f'Comment not found: {comment_id}')

        except sqlite3.Error as e:
            raise SupervisionError(f'Database error deleting comment: {str(e)}')

    def get_draft_comments(self, current_user: dict, draft_id: str) -> List[Dict[str, Any]]:
        """Get all comments for a draft.

        Args:
            current_user: Current authenticated user dict
            draft_id: Draft UUID

        Returns:
            List of comment dicts

        Raises:
            NotFoundError: If draft not found
            AuthorizationError: If user not authorized to view draft
        """
        # Check authorization: must be able to view the draft
        self.get_draft(current_user, draft_id)
        # If get_draft didn't raise, user is authorized

        try:
            return self.repository.get_comments(draft_id)
        except sqlite3.Error as e:
            raise SupervisionError(f'Database error fetching comments: {str(e)}')

    # ============================================================================
    # Issue Workflow (WP-07I)
    # ============================================================================

    def issue_draft(self, current_user: dict, draft_id: str) -> Dict[str, Any]:
        """Issue supervision draft (transition from draft to issued).

        This is a one-way transition. Issued reports cannot be edited or returned to draft status.

        Args:
            current_user: Current authenticated user dict
            draft_id: Draft UUID

        Returns:
            Updated draft dict

        Raises:
            NotFoundError: If draft not found
            AuthorizationError: If user not the creator or draft already issued
            ValidationError: If draft cannot be issued (validation failures)
        """
        # Get existing draft
        draft = self.repository.get_draft_by_id(draft_id)
        if not draft:
            raise NotFoundError(f'Draft not found: {draft_id}')

        # Check authorization: only creator can issue
        if draft['supervisor'] != current_user['username']:
            raise AuthorizationError('Only the creator can issue this draft')

        # Check status: only drafts can be issued
        if draft['status'] != 'draft':
            raise AuthorizationError('Only draft reports can be issued. This report is already issued.')

        # Issue draft
        try:
            success = self.repository.issue_draft(draft_id)
            if not success:
                raise SupervisionError('Failed to issue draft')

            # Return updated draft
            updated_draft = self.repository.get_draft_by_id(draft_id)
            if not updated_draft:
                raise SupervisionError('Draft issued but not found')

            return updated_draft

        except sqlite3.Error as e:
            raise SupervisionError(f'Database error issuing draft: {str(e)}')
