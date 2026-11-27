"""Permission system for Phase 3.

Implements permission-based access control on top of Phase 2 role-based system.
BEH-05: Permission checks take precedence when defined.
"""
import sqlite3
from typing import Optional, Set, Tuple
from pathlib import Path
from fastapi import Request, Depends

from .guards import get_current_user
from .errors import clinical_access_denied


class PermissionCache:
    """In-memory permission cache per role.

    Loaded on first access, cleared on restart or invalidation.
    """

    def __init__(self):
        self._cache: dict[str, Set[Tuple[str, str]]] = {}

    def get(self, role: str) -> Optional[Set[Tuple[str, str]]]:
        """Get cached permissions for role."""
        return self._cache.get(role)

    def set(self, role: str, permissions: Set[Tuple[str, str]]):
        """Cache permissions for role."""
        self._cache[role] = permissions

    def invalidate(self, role: Optional[str] = None):
        """Invalidate cache for role (or all roles if None)."""
        if role:
            self._cache.pop(role, None)
        else:
            self._cache.clear()


def load_role_permissions(db_path: Path, role: str) -> Set[Tuple[str, str]]:
    """Load permissions for a role from database.

    Returns set of (action, resource) tuples.
    """
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.execute('''
            SELECT p.action, p.resource
            FROM permissions p
            JOIN role_permissions rp ON p.id = rp.permission_id
            WHERE rp.role = ?
        ''', (role,))

        return {(row[0], row[1]) for row in cursor.fetchall()}
    finally:
        conn.close()


def has_permission(
    user: dict,
    action: str,
    resource: str,
    cache: PermissionCache,
    db_path: Path
) -> bool:
    """Check if user has permission.

    Args:
        user: User dict from get_current_user
        action: Permission action (e.g., "read", "write")
        resource: Permission resource (e.g., "users", "clinical_data")
        cache: Permission cache instance
        db_path: Path to permissions database

    Returns:
        True if user has permission, False otherwise
    """
    role = user['role']

    # Check cache first
    permissions = cache.get(role)
    if permissions is None:
        # Load from database
        permissions = load_role_permissions(db_path, role)
        cache.set(role, permissions)

    # Check specific permission
    if (action, resource) in permissions:
        return True

    # Check wildcard (admin has ("*", "*"))
    if ("*", "*") in permissions:
        return True

    return False


def require_permission(action: str, resource: str):
    """Dependency factory for permission-based access control.

    BEH-05: Permission checks take precedence over legacy guards.

    Usage:
        @app.get("/api/admin/users")
        def list_users(user: dict = Depends(require_permission("read", "users"))):
            return get_all_users()

    Args:
        action: Permission action (e.g., "read", "write", "delete")
        resource: Permission resource (e.g., "users", "audit_log")

    Returns:
        FastAPI dependency that checks permission
    """
    def permission_check(request: Request, user: dict = Depends(get_current_user)) -> dict:
        """Check if current user has required permission."""
        # Get cache and db_path from app state
        if not hasattr(request.app.state, 'permission_cache'):
            # Initialize cache if not present
            request.app.state.permission_cache = PermissionCache()

        cache = request.app.state.permission_cache

        # Get permissions database path (same as accounts.db)
        config = request.app.state.config
        db_path = config.storage.get_accounts_path()

        # Check permission
        if has_permission(user, action, resource, cache, db_path):
            return user

        # Permission denied
        raise clinical_access_denied()  # Reuse Phase 2 error for now

    return permission_check


def seed_initial_permissions(db_path: Path):
    """Seed initial permissions and role mappings.

    Called during database initialization.

    Initial permissions:
    - Admin: ("*", "*") - all permissions
    - Officer: ("read", "clinical_data"), ("read", "own_profile"), ("write", "own_password")
    - Guest: ("read", "own_profile"), ("write", "own_password")
    """
    conn = sqlite3.connect(db_path)
    try:
        # Insert permissions
        permissions = [
            ('*', '*', 'All permissions (admin)'),
            ('read', 'clinical_data', 'Read clinical data from MIS/LMIS'),
            ('read', 'own_profile', 'Read own user profile'),
            ('write', 'own_password', 'Change own password'),
            ('read', 'users', 'List and view users'),
            ('write', 'users', 'Create and update users'),
            ('delete', 'users', 'Deactivate users'),
            ('read', 'audit_log', 'View audit logs'),
            ('write', 'sessions', 'Revoke sessions'),
        ]

        conn.executemany(
            'INSERT OR IGNORE INTO permissions (action, resource, description) VALUES (?, ?, ?)',
            permissions
        )

        # Get permission IDs
        cursor = conn.execute('SELECT id, action, resource FROM permissions')
        perm_map = {(row[1], row[2]): row[0] for row in cursor.fetchall()}

        # Role-permission mappings
        role_perms = [
            # Admin gets everything
            ('admin', perm_map[('*', '*')]),

            # Officer permissions
            ('officer', perm_map[('read', 'clinical_data')]),
            ('officer', perm_map[('read', 'own_profile')]),
            ('officer', perm_map[('write', 'own_password')]),

            # Guest permissions
            ('guest', perm_map[('read', 'own_profile')]),
            ('guest', perm_map[('write', 'own_password')]),
        ]

        conn.executemany(
            'INSERT OR IGNORE INTO role_permissions (role, permission_id) VALUES (?, ?)',
            role_perms
        )

        conn.commit()
    finally:
        conn.close()
