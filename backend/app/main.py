"""Minimal browser proof. Device contracts have a separate ASGI application."""
import os
import secrets
import time
import sys
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from .repositories.accounts import Accounts
from .repositories.access_ado import read_pair
from .services.reach import calculate_reach

ROOT = Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[2]
COOKIE = 'lan_proof_session'

class Login(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str
    password: str

def create_app(account_path=None, source_loader=None, service_control=None):
    app = FastAPI(title='LAN Phase 1 browser proof', docs_url=None, redoc_url=None)
    accounts = Accounts(account_path or Path(os.environ.get('PROOF_STATE_ROOT',ROOT / '.private')) / 'accounts.db')
    app.state.accounts = accounts
    sessions = {}
    app.state.sessions = sessions

    def user(request):
        session = sessions.get(request.cookies.get(COOKIE, ''))
        if not session or session['expires'] <= time.monotonic() or session['scheme'] != request.url.scheme:
            raise HTTPException(401, detail={'code': 'authentication_required'})
        return session['user']

    @app.get('/api/health')
    def health():
        return {'ok': True, 'scope': 'phase-1-proof'}

    @app.post('/api/login')
    def login(body: Login, request: Request, response: Response):
        authenticated = accounts.verify(body.username, body.password)
        if not authenticated:
            raise HTTPException(401, detail={'code': 'invalid_credentials'})
        previous = request.cookies.get(COOKIE)
        if previous:
            sessions.pop(previous, None)
        token = secrets.token_urlsafe(32)
        sessions[token] = {'user': authenticated, 'expires': time.monotonic() + 900, 'scheme': request.url.scheme}
        response.set_cookie(COOKIE, token, httponly=True, secure=request.url.scheme == 'https', samesite='strict', max_age=900)
        return authenticated

    @app.get('/api/me')
    def me(request: Request):
        return user(request)

    @app.post('/api/logout')
    def logout(request: Request, response: Response):
        sessions.pop(request.cookies.get(COOKIE, ''), None)
        response.delete_cookie(COOKIE, secure=request.url.scheme == 'https', httponly=True, samesite='strict')
        return {'ok': True}

    def configured_pair():
        adapter = os.environ.get('PROOF_ACCESS_ADAPTER', 'ado-ace16-candidate')
        loader = read_pair
        if adapter == 'pyodbc-diagnostic-only':
            from .repositories.access import read_pair as odbc_pair
            loader = odbc_pair
        elif adapter != 'ado-ace16-candidate':
            raise ValueError('Unknown Access adapter')
        return loader(os.environ['PROOF_MIS_PATH'], os.environ['PROOF_LMIS_PATH'],
                         os.environ.get('PROOF_MIS_PASSWORD', ''), os.environ.get('PROOF_LMIS_PASSWORD', ''))

    @app.get('/api/data')
    def data(request: Request, period: Literal['annual', 'jan-jun', 'jul-dec'] = 'annual'):
        authenticated = user(request)
        if authenticated['role'] not in ('admin', 'officer'):
            raise HTTPException(403, detail={'code': 'clinical_access_denied'})
        try:
            rows, evidence = (source_loader or configured_pair)()
        except Exception:
            # Never put driver exceptions, source paths or passwords in HTTP responses.
            raise HTTPException(503, detail={'code': 'source_pair_unavailable'}) from None
        return {'kpis': [calculate_reach(rows, period, 2026)], 'reportingYear': 2026, 'period': period,
                'source': {'misSha256': evidence['mis']['sha256'], 'lmisSha256': evidence['lmis']['sha256'],
                           'adapter': evidence.get('adapter', 'ado-ace16-candidate')}}

    if service_control is not None:
        app.include_router(service_control)
    frontend = ROOT / 'frontend' / 'dist'
    if frontend.is_dir():
        app.mount('/', StaticFiles(directory=frontend, html=True), name='frontend')
    return app
