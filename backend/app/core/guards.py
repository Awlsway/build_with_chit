"""Authentication guards and dependency injection for API routes.

Provides reusable authentication/authorization checks.
Phase 2: Basic guards for browser sessions.
Phase 3: Complete identity/permission policy with session renewal.
"""
import time
from typing import Optional
from fastapi import Request, Depends

from .errors import authentication_required, clinical_access_denied


# Session renewal throttle period (5 minutes = 300 seconds)
# Per PHASE_03_DECISIONS.md decision #6
SESSION_RENEWAL_THROTTLE = 300


def renew_session_if_needed(session: dict) -> None:
    """Renew session if throttle period has passed.

    Session structure (Phase 3):
        {
            'user': {'username': str, 'role': str},
            'expires': float,  # time.monotonic() + 900
            'scheme': str,
            'last_renewed': float  # time.monotonic() when last renewed
        }

    Renewal logic:
    - Check if (now - last_renewed) > 300 seconds (5 minutes)
    - If yes: extend expires and update last_renewed
    - If no: no update (reduces writes)
    """
    now = time.monotonic()

    # Initialize last_renewed if not present (Phase 2 sessions)
    if 'last_renewed' not in session:
        session['last_renewed'] = now

    # Check if throttle period passed
    if (now - session['last_renewed']) > SESSION_RENEWAL_THROTTLE:
        # Renew session
        session['expires'] = now + 900  # 15 minutes from now
        session['last_renewed'] = now


def get_current_user(request: Request) -> dict:
    """Get authenticated user from request.

    Dependency for routes requiring authentication.
    Raises 401 if not authenticated.

    Phase 3: Adds session renewal with throttling and BEH-03 (deactivation check).

    Usage:
        @app.get("/api/protected")
        def protected(user: dict = Depends(get_current_user)):
            return {"username": user["username"]}
    """
    # Access sessions from app state (set by create_app)
    sessions = request.app.state.sessions
    cookie = request.cookies.get('lan_session', '')

    session = sessions.get(cookie)
    if not session:
        raise authentication_required()

    # Check expiration
    if session['expires'] <= time.monotonic():
        # Audit session expiration (UAT finding #2)
        username = session['user']['username']
        if hasattr(request.app.state, 'audit_db'):
            from .audit import log_audit_event, AuditAction, AuditResult
            log_audit_event(
                request.app.state.audit_db,
                username,
                AuditAction.SESSION_EXPIRED,
                AuditResult.DENIED
            )

        # Clean up expired session
        sessions.pop(cookie, None)
        raise authentication_required()

    # Check scheme
    if session['scheme'] != request.url.scheme:
        raise authentication_required()

    # Phase 3 BEH-03: Check if user account is deactivated
    # Verify user is still active on every request
    # Only if accounts repository is available (not all test setups have it)
    if hasattr(request.app.state, 'accounts'):
        accounts = request.app.state.accounts
        username = session['user']['username']
        import sqlite3

        conn = accounts.connect()
        try:
            # Try to check active column (v2 schema)
            try:
                row = conn.execute('SELECT active FROM users WHERE username=?', (username,)).fetchone()
                if row and row[0] == 0:
                    # Account deactivated - invalidate session immediately
                    sessions.pop(cookie, None)
                    raise authentication_required()
            except sqlite3.OperationalError:
                # v1 schema (no active column) - all users considered active
                pass
        finally:
            conn.close()

    # Renew session if throttle period passed (Phase 3)
    renew_session_if_needed(session)

    return session['user']


def require_clinical_access(user: dict = Depends(get_current_user)) -> dict:
    """Require clinical data access (admin or officer role).

    Dependency for routes requiring clinical data access.
    Raises 403 if user lacks required role.

    Usage:
        @app.get("/api/data")
        def data(user: dict = Depends(require_clinical_access)):
            # User guaranteed to be admin or officer
            return load_clinical_data()
    """
    if user['role'] not in ('admin', 'officer'):
        raise clinical_access_denied()

    return user


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Require admin role.

    Phase 3: New guard for admin-only endpoints.

    Dependency for routes requiring admin access.
    Raises 403 if user is not admin.

    Usage:
        @app.get("/api/admin/users")
        def list_users(user: dict = Depends(require_admin)):
            # User guaranteed to be admin
            return get_all_users()
    """
    if user['role'] != 'admin':
        raise clinical_access_denied()  # Reuse Phase 2 error for now

    return user


def optional_user(request: Request) -> Optional[dict]:
    """Get current user if authenticated, None otherwise.

    Dependency for routes that work with or without authentication.
    Does not raise errors.

    Usage:
        @app.get("/api/public")
        def public(user: Optional[dict] = Depends(optional_user)):
            if user:
                return {"message": f"Hello {user['username']}"}
            return {"message": "Hello anonymous"}
    """
    try:
        return get_current_user(request)
    except:
        return None
