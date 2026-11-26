"""Separate selected device proof; never imports browser auth or Access."""
import hashlib
import re
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

class DeviceStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS devices (
                device_id TEXT PRIMARY KEY, worker_id TEXT NOT NULL,
                verifier TEXT UNIQUE NOT NULL, status TEXT NOT NULL,
                last_sync TEXT, last_sequence INTEGER NOT NULL DEFAULT 0,
                last_operation TEXT)''')

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def authenticate(self, authorization):
        match = re.fullmatch(r'Bearer ([A-Za-z0-9_-]{43,})', authorization or '')
        if not match:
            return None
        verifier = hashlib.sha256(match[1].encode()).hexdigest()
        with self.connect() as db:
            return db.execute('SELECT * FROM devices WHERE verifier=?', (verifier,)).fetchone()

def create_device_app(store, dashboard_id, dashboard_name, clock=None):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    clock = clock or (lambda: datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z'))

    @app.middleware('http')
    async def request_context(request, call_next):
        request.state.request_id = secrets.token_hex(16)
        response = await call_next(request)
        response.headers['X-Request-ID'] = request.state.request_id
        return response

    def error(request, status, code, message, retryable=False):
        return JSONResponse(status_code=status, content={'ok': False, 'request_id': request.state.request_id,
            'error_code': code, 'message': message, 'retryable': retryable, 'details': []})

    @app.get('/api/v1/health')
    def health(request: Request):
        try:
            with store.connect() as db:
                db.execute('SELECT count(*) FROM devices').fetchone()
        except sqlite3.Error:
            return error(request, 503, 'service_unavailable', 'The Outreach API is temporarily unavailable.', True)
        return {'ok': True, 'service': 'ksc-outreach-ingestion', 'api_version': 1,
                'protocol': 'ansvk-outreach-sync', 'protocol_version': 1,
                'supported_schema_versions': [6], 'dashboard_id': dashboard_id,
                'dashboard_name': dashboard_name, 'server_time': clock()}

    @app.get('/api/v1/sync/status')
    def status(request: Request):
        device = store.authenticate(request.headers.get('authorization'))
        if not device:
            return error(request, 401, 'invalid_device_credential', 'The device credential is absent or invalid.')
        if device['status'] in ('revoked', 'retired'):
            state = device['status']
            return error(request, 403, 'device_' + state, 'This device has been ' + state + '.')
        if device['status'] != 'active':
            return error(request, 401, 'invalid_device_credential', 'The device credential is absent or invalid.')
        return {'ok': True, 'request_id': request.state.request_id, 'device_id': device['device_id'],
                'worker_id': device['worker_id'], 'device_status': device['status'],
                'last_successful_sync_at': device['last_sync'], 'last_accepted_sequence': device['last_sequence'],
                'last_accepted_operation_id': device['last_operation'], 'cleanup_keep_days': 7,
                'server_time': clock(), 'warnings': []}

    @app.exception_handler(404)
    async def not_found(request, exc):
        return error(request, 404, 'route_not_found', 'The requested Outreach API endpoint does not exist.')
    return app
