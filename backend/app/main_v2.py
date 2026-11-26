"""Updated main application using core configuration system.

Preserves Phase 1 behavior while using new foundations:
- Configuration from core.config (TOML + env)
- Storage initialization with schema versioning
- State ownership boundaries
"""
import secrets
import time
import sys
from pathlib import Path
from typing import Literal, Optional
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

from .core.config import get_config, Config
from .repositories.accounts import Accounts
from .repositories.access_ado import read_pair
from .services.reach import calculate_reach


COOKIE = 'lan_session'


class Login(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str
    password: str


def create_app(config: Optional[Config] = None, source_loader=None, service_control=None):
    """Create FastAPI application.

    Args:
        config: Optional Config instance (defaults to global config)
        source_loader: Optional callable for testing
        service_control: Optional router for service control endpoints
    """
    if config is None:
        config = get_config()

    app = FastAPI(title='LAN Dashboard', docs_url=None, redoc_url=None)

    # Initialize accounts repository with configured path
    accounts_path = config.storage.get_accounts_path()
    accounts = Accounts(accounts_path)
    app.state.accounts = accounts
    app.state.config = config

    # Sessions in memory (cleared on restart)
    sessions = {}
    app.state.sessions = sessions

    def get_user(request: Request):
        """Get authenticated user from session."""
        session = sessions.get(request.cookies.get(COOKIE, ''))
        if not session or session['expires'] <= time.monotonic() or session['scheme'] != request.url.scheme:
            raise HTTPException(401, detail={'code': 'authentication_required'})
        return session['user']

    @app.get('/api/health')
    def health():
        return {
            'ok': True,
            'scope': 'phase-2-foundations',
            'reportingYear': config.app.reporting_year
        }

    @app.post('/api/login')
    def login(body: Login, request: Request, response: Response):
        authenticated = accounts.verify(body.username, body.password)
        if not authenticated:
            raise HTTPException(401, detail={'code': 'invalid_credentials'})

        # Clear previous session
        previous = request.cookies.get(COOKIE)
        if previous:
            sessions.pop(previous, None)

        # Create new session
        token = secrets.token_urlsafe(32)
        sessions[token] = {
            'user': authenticated,
            'expires': time.monotonic() + 900,  # 15 minutes
            'scheme': request.url.scheme
        }
        response.set_cookie(
            COOKIE, token,
            httponly=True,
            secure=request.url.scheme == 'https',
            samesite='strict',
            max_age=900
        )
        return authenticated

    @app.get('/api/me')
    def me(request: Request):
        return get_user(request)

    @app.post('/api/logout')
    def logout(request: Request, response: Response):
        sessions.pop(request.cookies.get(COOKIE, ''), None)
        response.delete_cookie(
            COOKIE,
            secure=request.url.scheme == 'https',
            httponly=True,
            samesite='strict'
        )
        return {'ok': True}

    def load_configured_pair():
        """Load MIS/LMIS pair using configuration.

        Returns tuple of (rows, evidence) or raises exception.
        """
        # Check if sources are configured
        if not config.source.mis_path or not config.source.lmis_path:
            raise ValueError('Source paths not configured')

        # Select adapter
        if config.app.adapter == 'ado-ace16':
            loader = read_pair
        elif config.app.adapter == 'pyodbc-diagnostic':
            from .repositories.access import read_pair as odbc_pair
            loader = odbc_pair
        else:
            raise ValueError(f'Unknown adapter: {config.app.adapter}')

        return loader(
            config.source.mis_path,
            config.source.lmis_path,
            config.source.mis_password,
            config.source.lmis_password
        )

    @app.get('/api/data')
    def data(request: Request, period: Literal['annual', 'jan-jun', 'jul-dec'] = 'annual'):
        """Get clinical data for authenticated user.

        Phase 2: Uses configured sources and reporting year.
        Phase 4 will add complete loading/publication workflows.
        """
        authenticated = get_user(request)
        if authenticated['role'] not in ('admin', 'officer'):
            raise HTTPException(403, detail={'code': 'clinical_access_denied'})

        try:
            rows, evidence = (source_loader or load_configured_pair)()
        except ValueError as e:
            # Configuration error - sources not configured
            raise HTTPException(503, detail={
                'code': 'source_not_configured',
                'message': 'MIS/LMIS source paths not configured'
            }) from None
        except Exception:
            # Read/parse error - never expose driver exceptions, paths or passwords
            raise HTTPException(503, detail={'code': 'source_pair_unavailable'}) from None

        return {
            'kpis': [calculate_reach(rows, period, config.app.reporting_year)],
            'reportingYear': config.app.reporting_year,
            'period': period,
            'source': {
                'misSha256': evidence['mis']['sha256'],
                'lmisSha256': evidence['lmis']['sha256'],
                'adapter': evidence.get('adapter', config.app.adapter)
            }
        }

    if service_control is not None:
        app.include_router(service_control)

    # Serve frontend if built
    root = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[2]
    frontend = root / 'frontend' / 'dist'
    if frontend.is_dir():
        app.mount('/', StaticFiles(directory=frontend, html=True), name='frontend')

    return app
