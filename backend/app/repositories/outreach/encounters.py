"""Repository for current encounter state."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName


class EncounterRepository(BaseRepository):
    """Repository for current encounter state."""

    def create_encounter(self, encounter: dict) -> None:
        """Create new encounter.

        Args:
            encounter: Dict with encounter_id, worker_id, hotspot_id, visit_date,
                      demographics (client_kind, user_type, gender),
                      test results (hiv, hcv, hbv, syphilis),
                      distribution quantities, recollection quantities,
                      referrals, remark, current_revision
        """
        conn = self._get_connection()
        try:
            now = self._utc_now()
            conn.execute(
                f"""
                INSERT INTO {TableName.ENCOUNTERS} (
                    encounter_id, worker_id, hotspot_id, visit_date,
                    client_kind, user_type, gender,
                    hiv, hcv, hbv, syphilis,
                    dist_3cc, dist_1cc, dist_lds, dist_alcohol_swab,
                    dist_sterile_water, dist_condom,
                    recollect_3cc, recollect_1cc, recollect_lds,
                    refer_dic, remark,
                    current_revision, created_at, updated_at, deleted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    encounter['encounter_id'],
                    encounter['worker_id'],
                    encounter['hotspot_id'],
                    encounter['visit_date'],
                    encounter.get('client_kind'),
                    encounter.get('user_type'),
                    encounter.get('gender'),
                    encounter.get('hiv'),
                    encounter.get('hcv'),
                    encounter.get('hbv'),
                    encounter.get('syphilis'),
                    encounter.get('dist_3cc', 0),
                    encounter.get('dist_1cc', 0),
                    encounter.get('dist_lds', 0),
                    encounter.get('dist_alcohol_swab', 0),
                    encounter.get('dist_sterile_water', 0),
                    encounter.get('dist_condom', 0),
                    encounter.get('recollect_3cc', 0),
                    encounter.get('recollect_1cc', 0),
                    encounter.get('recollect_lds', 0),
                    encounter.get('refer_dic', 0),
                    encounter.get('remark'),
                    encounter.get('current_revision', 0),
                    now,
                    now
                )
            )
            conn.commit()
        finally:
            conn.close()

    def get_encounter(self, encounter_id: str) -> Optional[dict]:
        """Get encounter (includes soft-deleted).

        Args:
            encounter_id: Encounter UUID

        Returns:
            Encounter dict or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT encounter_id, worker_id, hotspot_id, visit_date,
                       client_kind, user_type, gender,
                       hiv, hcv, hbv, syphilis,
                       dist_3cc, dist_1cc, dist_lds, dist_alcohol_swab,
                       dist_sterile_water, dist_condom,
                       recollect_3cc, recollect_1cc, recollect_lds,
                       refer_dic, remark,
                       current_revision, created_at, updated_at, deleted_at
                FROM {TableName.ENCOUNTERS}
                WHERE encounter_id = ?
                """,
                (encounter_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_active_encounter(self, encounter_id: str) -> Optional[dict]:
        """Get encounter (excludes soft-deleted).

        Args:
            encounter_id: Encounter UUID

        Returns:
            Encounter dict or None if deleted or not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT encounter_id, worker_id, hotspot_id, visit_date,
                       client_kind, user_type, gender,
                       hiv, hcv, hbv, syphilis,
                       dist_3cc, dist_1cc, dist_lds, dist_alcohol_swab,
                       dist_sterile_water, dist_condom,
                       recollect_3cc, recollect_1cc, recollect_lds,
                       refer_dic, remark,
                       current_revision, created_at, updated_at, deleted_at
                FROM {TableName.ENCOUNTERS}
                WHERE encounter_id = ? AND deleted_at IS NULL
                """,
                (encounter_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_encounter(self, encounter_id: str, updates: dict) -> bool:
        """Update encounter state.

        Args:
            encounter_id: Encounter UUID
            updates: Fields to update (any encounter field)

        Returns:
            True if encounter was updated, False if not found
        """
        conn = self._get_connection()
        try:
            # Build dynamic update statement
            set_clauses = []
            values = []

            # Demographics
            for field in ['client_kind', 'user_type', 'gender']:
                if field in updates:
                    set_clauses.append(f'{field} = ?')
                    values.append(updates[field])

            # Test results
            for field in ['hiv', 'hcv', 'hbv', 'syphilis']:
                if field in updates:
                    set_clauses.append(f'{field} = ?')
                    values.append(updates[field])

            # Distribution quantities
            for field in ['dist_3cc', 'dist_1cc', 'dist_lds', 'dist_alcohol_swab',
                         'dist_sterile_water', 'dist_condom']:
                if field in updates:
                    set_clauses.append(f'{field} = ?')
                    values.append(updates[field])

            # Recollection quantities
            for field in ['recollect_3cc', 'recollect_1cc', 'recollect_lds']:
                if field in updates:
                    set_clauses.append(f'{field} = ?')
                    values.append(updates[field])

            # Referrals and remark
            for field in ['refer_dic', 'remark']:
                if field in updates:
                    set_clauses.append(f'{field} = ?')
                    values.append(updates[field])

            # Revision
            if 'current_revision' in updates:
                set_clauses.append('current_revision = ?')
                values.append(updates['current_revision'])

            # Always update timestamp
            set_clauses.append('updated_at = ?')
            values.append(self._utc_now())

            values.append(encounter_id)

            cursor = conn.execute(
                f"""
                UPDATE {TableName.ENCOUNTERS}
                SET {', '.join(set_clauses)}
                WHERE encounter_id = ?
                """,
                values
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def soft_delete_encounter(self, encounter_id: str, deleted_at: str) -> bool:
        """Soft delete encounter.

        Args:
            encounter_id: Encounter UUID
            deleted_at: Deletion timestamp

        Returns:
            True if encounter was deleted, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.ENCOUNTERS}
                SET deleted_at = ?, updated_at = ?
                WHERE encounter_id = ?
                """,
                (deleted_at, self._utc_now(), encounter_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def query_encounters(
        self,
        worker_id: Optional[str] = None,
        hotspot_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        include_deleted: bool = False,
        limit: int = 1000,
        offset: int = 0
    ) -> list[dict]:
        """Query encounters with filters.

        Args:
            worker_id: Filter by worker (optional)
            hotspot_id: Filter by hotspot (optional)
            date_from: Filter by visit_date >= (YYYY-MM-DD, optional)
            date_to: Filter by visit_date <= (YYYY-MM-DD, optional)
            include_deleted: Whether to include soft-deleted encounters
            limit: Maximum number of encounters to return
            offset: Number of encounters to skip

        Returns:
            List of encounter dicts
        """
        conn = self._get_connection()
        try:
            # Build WHERE clause
            where_clauses = []
            values = []

            if worker_id:
                where_clauses.append('worker_id = ?')
                values.append(worker_id)

            if hotspot_id:
                where_clauses.append('hotspot_id = ?')
                values.append(hotspot_id)

            if date_from:
                where_clauses.append('visit_date >= ?')
                values.append(date_from)

            if date_to:
                where_clauses.append('visit_date <= ?')
                values.append(date_to)

            if not include_deleted:
                where_clauses.append('deleted_at IS NULL')

            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

            values.extend([limit, offset])

            cursor = conn.execute(
                f"""
                SELECT encounter_id, worker_id, hotspot_id, visit_date,
                       client_kind, user_type, gender,
                       hiv, hcv, hbv, syphilis,
                       dist_3cc, dist_1cc, dist_lds, dist_alcohol_swab,
                       dist_sterile_water, dist_condom,
                       recollect_3cc, recollect_1cc, recollect_lds,
                       refer_dic, remark,
                       current_revision, created_at, updated_at, deleted_at
                FROM {TableName.ENCOUNTERS}
                {where_sql}
                ORDER BY visit_date DESC, created_at DESC
                LIMIT ? OFFSET ?
                """,
                values
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def count_encounters(
        self,
        worker_id: Optional[str] = None,
        hotspot_id: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        include_deleted: bool = False
    ) -> int:
        """Count encounters matching filters.

        Args:
            worker_id: Filter by worker (optional)
            hotspot_id: Filter by hotspot (optional)
            date_from: Filter by visit_date >= (YYYY-MM-DD, optional)
            date_to: Filter by visit_date <= (YYYY-MM-DD, optional)
            include_deleted: Whether to include soft-deleted encounters

        Returns:
            Count of matching encounters
        """
        conn = self._get_connection()
        try:
            # Build WHERE clause
            where_clauses = []
            values = []

            if worker_id:
                where_clauses.append('worker_id = ?')
                values.append(worker_id)

            if hotspot_id:
                where_clauses.append('hotspot_id = ?')
                values.append(hotspot_id)

            if date_from:
                where_clauses.append('visit_date >= ?')
                values.append(date_from)

            if date_to:
                where_clauses.append('visit_date <= ?')
                values.append(date_to)

            if not include_deleted:
                where_clauses.append('deleted_at IS NULL')

            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

            cursor = conn.execute(
                f"""
                SELECT COUNT(*) as count
                FROM {TableName.ENCOUNTERS}
                {where_sql}
                """,
                values
            )
            row = cursor.fetchone()
            return row['count'] if row else 0
        finally:
            conn.close()
