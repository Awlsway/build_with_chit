"""Supervision repository for database operations.

Handles CRUD operations for supervision drafts and action items.
"""
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
import json


class SupervisionRepository:
    """Repository for supervision draft database operations."""

    def __init__(self, db_path: Path):
        """Initialize repository with database path.

        Args:
            db_path: Path to supervision.db
        """
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @staticmethod
    def _format_timestamp() -> str:
        """Generate ISO 8601 timestamp."""
        return datetime.now().isoformat()

    @staticmethod
    def _generate_id() -> str:
        """Generate UUID for draft ID."""
        return str(uuid.uuid4())

    def create_draft(self, draft_data: dict) -> str:
        """Create new supervision draft.

        Args:
            draft_data: Draft fields including supervisor, supervisee, visit_date, facility,
                       and optional fields (topics_covered, observations, etc.)

        Returns:
            Draft ID (UUID)

        Raises:
            ValueError: If required fields missing
            sqlite3.Error: If database operation fails
        """
        # Validate required fields
        required = ['supervisor', 'supervisee', 'visit_date', 'facility']
        for field in required:
            if field not in draft_data or not draft_data[field]:
                raise ValueError(f'Required field missing: {field}')

        draft_id = self._generate_id()
        now = self._format_timestamp()

        # Serialize topics_covered if present
        topics_json = None
        if 'topics_covered' in draft_data and draft_data['topics_covered']:
            topics_json = json.dumps(draft_data['topics_covered'])

        conn = self._get_connection()
        try:
            # Insert draft
            conn.execute('''
                INSERT INTO supervision_drafts (
                    id, supervisor, supervisee, visit_date, facility,
                    topics_covered, observations, strengths, areas_for_improvement,
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                draft_id,
                draft_data['supervisor'],
                draft_data['supervisee'],
                draft_data['visit_date'],
                draft_data['facility'],
                topics_json,
                draft_data.get('observations'),
                draft_data.get('strengths'),
                draft_data.get('areas_for_improvement'),
                'draft',
                now,
                now
            ))

            # Insert action items if present
            action_items = draft_data.get('action_items', [])
            for item in action_items:
                if not item.get('description'):
                    continue  # Skip empty action items

                conn.execute('''
                    INSERT INTO supervision_action_items (
                        draft_id, description, due_date, status, created_at
                    ) VALUES (?, ?, ?, ?, ?)
                ''', (
                    draft_id,
                    item['description'],
                    item.get('due_date'),
                    item.get('status', 'pending'),
                    now
                ))

            conn.commit()
            return draft_id

        finally:
            conn.close()

    def get_draft_by_id(self, draft_id: str) -> Optional[Dict[str, Any]]:
        """Get supervision draft by ID with action items.

        Args:
            draft_id: Draft UUID

        Returns:
            Draft dict with action_items list, or None if not found
        """
        conn = self._get_connection()
        try:
            # Get draft
            cursor = conn.execute('''
                SELECT * FROM supervision_drafts WHERE id = ?
            ''', (draft_id,))

            row = cursor.fetchone()
            if not row:
                return None

            # Convert row to dict
            draft = dict(row)

            # Deserialize topics_covered
            if draft['topics_covered']:
                draft['topics_covered'] = json.loads(draft['topics_covered'])
            else:
                draft['topics_covered'] = []

            # Get action items
            cursor = conn.execute('''
                SELECT id, description, due_date, status, created_at
                FROM supervision_action_items
                WHERE draft_id = ?
                ORDER BY created_at
            ''', (draft_id,))

            draft['action_items'] = [dict(row) for row in cursor.fetchall()]

            return draft

        finally:
            conn.close()

    def update_draft(self, draft_id: str, updates: dict) -> bool:
        """Update supervision draft fields.

        Args:
            draft_id: Draft UUID
            updates: Fields to update (partial update)

        Returns:
            True if updated, False if draft not found

        Raises:
            sqlite3.Error: If database operation fails
        """
        conn = self._get_connection()
        try:
            # Build dynamic UPDATE query
            allowed_fields = [
                'supervisee', 'visit_date', 'facility', 'topics_covered',
                'observations', 'strengths', 'areas_for_improvement'
            ]

            update_fields = []
            values = []

            for field in allowed_fields:
                if field in updates:
                    if field == 'topics_covered' and updates[field]:
                        # Serialize topics_covered
                        update_fields.append(f'{field} = ?')
                        values.append(json.dumps(updates[field]))
                    else:
                        update_fields.append(f'{field} = ?')
                        values.append(updates[field])

            if not update_fields:
                return True  # No fields to update

            # Always update updated_at
            update_fields.append('updated_at = ?')
            values.append(self._format_timestamp())

            # Add draft_id for WHERE clause
            values.append(draft_id)

            query = f'''
                UPDATE supervision_drafts
                SET {', '.join(update_fields)}
                WHERE id = ?
            '''

            cursor = conn.execute(query, values)

            # Handle action items if present in updates
            if 'action_items' in updates:
                # Delete existing action items
                conn.execute('DELETE FROM supervision_action_items WHERE draft_id = ?', (draft_id,))

                # Insert new action items
                now = self._format_timestamp()
                for item in updates['action_items']:
                    if not item.get('description'):
                        continue

                    conn.execute('''
                        INSERT INTO supervision_action_items (
                            draft_id, description, due_date, status, created_at
                        ) VALUES (?, ?, ?, ?, ?)
                    ''', (
                        draft_id,
                        item['description'],
                        item.get('due_date'),
                        item.get('status', 'pending'),
                        now
                    ))

            conn.commit()
            return cursor.rowcount > 0

        finally:
            conn.close()

    def list_drafts(
        self,
        status: Optional[str] = None,
        supervisor: Optional[str] = None,
        supervisee: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """List supervision drafts with filters.

        Args:
            status: Filter by status ('draft' or 'issued')
            supervisor: Filter by supervisor username
            supervisee: Filter by supervisee username
            date_from: Filter by visit_date >= date_from (ISO 8601)
            date_to: Filter by visit_date <= date_to (ISO 8601)
            limit: Maximum results to return
            offset: Offset for pagination

        Returns:
            List of draft dicts (without action_items for performance)
        """
        conn = self._get_connection()
        try:
            # Build dynamic query with filters
            where_clauses = []
            values = []

            if status:
                where_clauses.append('status = ?')
                values.append(status)

            if supervisor:
                where_clauses.append('supervisor = ?')
                values.append(supervisor)

            if supervisee:
                where_clauses.append('supervisee = ?')
                values.append(supervisee)

            if date_from:
                where_clauses.append('visit_date >= ?')
                values.append(date_from)

            if date_to:
                where_clauses.append('visit_date <= ?')
                values.append(date_to)

            where_sql = ' AND '.join(where_clauses) if where_clauses else '1=1'

            query = f'''
                SELECT id, supervisor, supervisee, visit_date, facility,
                       status, created_at, updated_at, issued_at
                FROM supervision_drafts
                WHERE {where_sql}
                ORDER BY visit_date DESC, created_at DESC
                LIMIT ? OFFSET ?
            '''

            values.extend([limit, offset])

            cursor = conn.execute(query, values)
            return [dict(row) for row in cursor.fetchall()]

        finally:
            conn.close()

    def delete_draft(self, draft_id: str) -> bool:
        """Delete supervision draft (admin only).

        Args:
            draft_id: Draft UUID

        Returns:
            True if deleted, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute('DELETE FROM supervision_drafts WHERE id = ?', (draft_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def get_draft_status(self, draft_id: str) -> Optional[str]:
        """Get draft status quickly (for authorization checks).

        Args:
            draft_id: Draft UUID

        Returns:
            Status ('draft' or 'issued'), or None if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute('SELECT status FROM supervision_drafts WHERE id = ?', (draft_id,))
            row = cursor.fetchone()
            return row['status'] if row else None
        finally:
            conn.close()

    # ============================================================================
    # Comments (WP-07I)
    # ============================================================================

    def add_comment(self, draft_id: str, author: str, comment_text: str) -> int:
        """Add comment to supervision draft.

        Args:
            draft_id: Draft UUID
            author: Username of comment author
            comment_text: Comment text

        Returns:
            Comment ID

        Raises:
            ValueError: If required fields missing
            sqlite3.Error: If database operation fails
        """
        if not draft_id or not author or not comment_text:
            raise ValueError('draft_id, author, and comment_text are required')

        now = self._format_timestamp()

        conn = self._get_connection()
        try:
            cursor = conn.execute('''
                INSERT INTO supervision_comments (draft_id, author, comment_text, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (draft_id, author, comment_text, now, now))

            conn.commit()
            return cursor.lastrowid

        finally:
            conn.close()

    def get_comments(self, draft_id: str) -> List[Dict[str, Any]]:
        """Get all comments for a supervision draft.

        Args:
            draft_id: Draft UUID

        Returns:
            List of comment dicts ordered by created_at
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute('''
                SELECT id, draft_id, author, comment_text, created_at, updated_at
                FROM supervision_comments
                WHERE draft_id = ?
                ORDER BY created_at
            ''', (draft_id,))

            return [dict(row) for row in cursor.fetchall()]

        finally:
            conn.close()

    def get_comment_by_id(self, comment_id: int) -> Optional[Dict[str, Any]]:
        """Get comment by ID (for authorization checks).

        Args:
            comment_id: Comment ID

        Returns:
            Comment dict, or None if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute('''
                SELECT id, draft_id, author, comment_text, created_at, updated_at
                FROM supervision_comments
                WHERE id = ?
            ''', (comment_id,))

            row = cursor.fetchone()
            return dict(row) if row else None

        finally:
            conn.close()

    def update_comment(self, comment_id: int, comment_text: str) -> bool:
        """Update comment text.

        Args:
            comment_id: Comment ID
            comment_text: New comment text

        Returns:
            True if updated, False if comment not found

        Raises:
            ValueError: If comment_text empty
            sqlite3.Error: If database operation fails
        """
        if not comment_text:
            raise ValueError('comment_text cannot be empty')

        now = self._format_timestamp()

        conn = self._get_connection()
        try:
            cursor = conn.execute('''
                UPDATE supervision_comments
                SET comment_text = ?, updated_at = ?
                WHERE id = ?
            ''', (comment_text, now, comment_id))

            conn.commit()
            return cursor.rowcount > 0

        finally:
            conn.close()

    def delete_comment(self, comment_id: int) -> bool:
        """Delete comment.

        Args:
            comment_id: Comment ID

        Returns:
            True if deleted, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute('DELETE FROM supervision_comments WHERE id = ?', (comment_id,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    # ============================================================================
    # Issue Workflow (WP-07I)
    # ============================================================================

    def issue_draft(self, draft_id: str) -> bool:
        """Issue supervision draft (transition from draft to issued).

        Updates status to 'issued' and sets issued_at timestamp.
        This is a one-way transition - issued reports cannot return to draft.

        Args:
            draft_id: Draft UUID

        Returns:
            True if issued, False if draft not found

        Raises:
            sqlite3.Error: If database operation fails
        """
        now = self._format_timestamp()

        conn = self._get_connection()
        try:
            cursor = conn.execute('''
                UPDATE supervision_drafts
                SET status = 'issued', issued_at = ?, updated_at = ?
                WHERE id = ? AND status = 'draft'
            ''', (now, now, draft_id))

            conn.commit()
            return cursor.rowcount > 0

        finally:
            conn.close()
