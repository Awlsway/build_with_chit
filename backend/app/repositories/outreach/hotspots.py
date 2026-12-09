"""Repository for current hotspot state."""
import sqlite3
from pathlib import Path
from typing import Optional
from .base import BaseRepository
from .constants import TableName


class HotspotRepository(BaseRepository):
    """Repository for current hotspot state."""

    def create_hotspot(self, hotspot: dict) -> None:
        """Create new hotspot with optional peers.

        Args:
            hotspot: Dict with hotspot_id, worker_id, name, township,
                    latitude, longitude, has_coordinates, current_revision,
                    peers (optional list of peer labels)
        """
        conn = self._get_connection()
        try:
            now = self._utc_now()
            conn.execute(
                f"""
                INSERT INTO {TableName.HOTSPOTS} (
                    hotspot_id, worker_id, name, township, latitude, longitude,
                    has_coordinates, current_revision, created_at, updated_at, deleted_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    hotspot['hotspot_id'],
                    hotspot['worker_id'],
                    hotspot['name'],
                    hotspot.get('township'),
                    hotspot.get('latitude'),
                    hotspot.get('longitude'),
                    1 if hotspot.get('latitude') is not None and hotspot.get('longitude') is not None else 0,
                    hotspot.get('current_revision', 0),
                    now,
                    now
                )
            )

            # Insert peers if provided
            if 'peers' in hotspot and hotspot['peers']:
                self._insert_peers(conn, hotspot['hotspot_id'], hotspot['peers'])

            conn.commit()
        finally:
            conn.close()

    def _insert_peers(self, conn: sqlite3.Connection, hotspot_id: str, peer_labels: list[str]) -> None:
        """Insert peer labels for a hotspot.

        Args:
            conn: Active database connection
            hotspot_id: Hotspot UUID
            peer_labels: List of peer label strings
        """
        for idx, peer_label in enumerate(peer_labels):
            conn.execute(
                f"""
                INSERT INTO {TableName.HOTSPOT_PEERS} (hotspot_id, peer_label, display_order)
                VALUES (?, ?, ?)
                """,
                (hotspot_id, peer_label, idx)
            )

    def get_hotspot(self, hotspot_id: str) -> Optional[dict]:
        """Get hotspot with peers (includes soft-deleted).

        Args:
            hotspot_id: Hotspot UUID

        Returns:
            Hotspot dict with 'peers' list, or None
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT hotspot_id, worker_id, name, township, latitude, longitude,
                       has_coordinates, current_revision, created_at, updated_at, deleted_at
                FROM {TableName.HOTSPOTS}
                WHERE hotspot_id = ?
                """,
                (hotspot_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None

            hotspot = dict(row)

            # Fetch peers
            cursor = conn.execute(
                f"""
                SELECT peer_label
                FROM {TableName.HOTSPOT_PEERS}
                WHERE hotspot_id = ?
                ORDER BY display_order
                """,
                (hotspot_id,)
            )
            hotspot['peers'] = [row['peer_label'] for row in cursor.fetchall()]

            return hotspot
        finally:
            conn.close()

    def get_active_hotspot(self, hotspot_id: str) -> Optional[dict]:
        """Get hotspot with peers (excludes soft-deleted).

        Args:
            hotspot_id: Hotspot UUID

        Returns:
            Hotspot dict with 'peers' list, or None if deleted or not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                SELECT hotspot_id, worker_id, name, township, latitude, longitude,
                       has_coordinates, current_revision, created_at, updated_at, deleted_at
                FROM {TableName.HOTSPOTS}
                WHERE hotspot_id = ? AND deleted_at IS NULL
                """,
                (hotspot_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None

            hotspot = dict(row)

            # Fetch peers
            cursor = conn.execute(
                f"""
                SELECT peer_label
                FROM {TableName.HOTSPOT_PEERS}
                WHERE hotspot_id = ?
                ORDER BY display_order
                """,
                (hotspot_id,)
            )
            hotspot['peers'] = [row['peer_label'] for row in cursor.fetchall()]

            return hotspot
        finally:
            conn.close()

    def update_hotspot(self, hotspot_id: str, updates: dict) -> bool:
        """Update hotspot state.

        Args:
            hotspot_id: Hotspot UUID
            updates: Fields to update (name, township, latitude, longitude,
                    has_coordinates, current_revision, peers)

        Returns:
            True if hotspot was updated, False if not found
        """
        conn = self._get_connection()
        try:
            # Build dynamic update statement
            set_clauses = []
            values = []

            if 'name' in updates:
                set_clauses.append('name = ?')
                values.append(updates['name'])
            if 'township' in updates:
                set_clauses.append('township = ?')
                values.append(updates['township'])
            if 'latitude' in updates:
                set_clauses.append('latitude = ?')
                values.append(updates['latitude'])
            if 'longitude' in updates:
                set_clauses.append('longitude = ?')
                values.append(updates['longitude'])
            if 'has_coordinates' in updates:
                set_clauses.append('has_coordinates = ?')
                values.append(updates['has_coordinates'])
            if 'current_revision' in updates:
                set_clauses.append('current_revision = ?')
                values.append(updates['current_revision'])

            # Always update timestamp
            set_clauses.append('updated_at = ?')
            values.append(self._utc_now())

            values.append(hotspot_id)

            cursor = conn.execute(
                f"""
                UPDATE {TableName.HOTSPOTS}
                SET {', '.join(set_clauses)}
                WHERE hotspot_id = ?
                """,
                values
            )

            # Update peers if provided
            if 'peers' in updates:
                self.upsert_peers(conn, hotspot_id, updates['peers'])

            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def soft_delete_hotspot(self, hotspot_id: str, deleted_at: str) -> bool:
        """Soft delete hotspot (cascades to peers).

        Args:
            hotspot_id: Hotspot UUID
            deleted_at: Deletion timestamp

        Returns:
            True if hotspot was deleted, False if not found
        """
        conn = self._get_connection()
        try:
            cursor = conn.execute(
                f"""
                UPDATE {TableName.HOTSPOTS}
                SET deleted_at = ?, updated_at = ?
                WHERE hotspot_id = ?
                """,
                (deleted_at, self._utc_now(), hotspot_id)
            )
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()

    def list_hotspots_for_worker(
        self,
        worker_id: str,
        include_deleted: bool = False
    ) -> list[dict]:
        """List hotspots for worker.

        Args:
            worker_id: Worker UUID
            include_deleted: Whether to include soft-deleted hotspots

        Returns:
            List of hotspot dicts with 'peers' lists
        """
        conn = self._get_connection()
        try:
            if include_deleted:
                cursor = conn.execute(
                    f"""
                    SELECT hotspot_id, worker_id, name, township, latitude, longitude,
                           has_coordinates, current_revision, created_at, updated_at, deleted_at
                    FROM {TableName.HOTSPOTS}
                    WHERE worker_id = ?
                    ORDER BY name
                    """,
                    (worker_id,)
                )
            else:
                cursor = conn.execute(
                    f"""
                    SELECT hotspot_id, worker_id, name, township, latitude, longitude,
                           has_coordinates, current_revision, created_at, updated_at, deleted_at
                    FROM {TableName.HOTSPOTS}
                    WHERE worker_id = ? AND deleted_at IS NULL
                    ORDER BY name
                    """,
                    (worker_id,)
                )

            hotspots = [dict(row) for row in cursor.fetchall()]

            # Fetch peers for each hotspot
            for hotspot in hotspots:
                cursor = conn.execute(
                    f"""
                    SELECT peer_label
                    FROM {TableName.HOTSPOT_PEERS}
                    WHERE hotspot_id = ?
                    ORDER BY display_order
                    """,
                    (hotspot['hotspot_id'],)
                )
                hotspot['peers'] = [row['peer_label'] for row in cursor.fetchall()]

            return hotspots
        finally:
            conn.close()

    def upsert_peers(self, conn_or_path, hotspot_id: str, peer_labels: list[str]) -> None:
        """Replace peer list for hotspot.

        Args:
            conn_or_path: Either an active connection or will get new connection
            hotspot_id: Hotspot UUID
            peer_labels: New list of peer labels (replaces existing)
        """
        # Support both connection and standalone usage
        if isinstance(conn_or_path, sqlite3.Connection):
            conn = conn_or_path
            should_close = False
        else:
            conn = self._get_connection()
            should_close = True

        try:
            # Delete existing peers
            conn.execute(
                f"""
                DELETE FROM {TableName.HOTSPOT_PEERS}
                WHERE hotspot_id = ?
                """,
                (hotspot_id,)
            )

            # Insert new peers
            if peer_labels:
                self._insert_peers(conn, hotspot_id, peer_labels)

            if should_close:
                conn.commit()
        finally:
            if should_close:
                conn.close()
