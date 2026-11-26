"""Authentication guards and dependency injection for API routes.

Provides reusable authentication/authorization checks.
Phase 2: Basic guards for browser sessions.
Phase 3: Complete identity/permission policy.
"""
from typing import Optional
from fastapi import Request, Depends

from .errors import authentication_required, clinical_access_denied


def get_current_user(request: Request) -> dict:
    """Get authenticated user from request.

    Dependency for routes requiring authentication.
    Raises 401 if not authenticated.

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

    # Check expiration and scheme
    import time
    if session['expires'] <= time.monotonic():
        raise authentication_required()

    if session['scheme'] != request.url.scheme:
        raise authentication_required()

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
