"""Updated main application using core configuration system.

Preserves Phase 1 behavior while using new foundations:
- Configuration from core.config (TOML + env)
- Storage initialization with schema versioning
- State ownership boundaries
- Structured errors from core.errors
- Authentication guards from core.guards
"""
import secrets
import time
import sys
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional, List
from fastapi import FastAPI, Request, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

from app.core.config import get_config, Config
from app.core.errors import invalid_credentials, source_unavailable
from app.core.guards import get_current_user, require_clinical_access, require_admin
from app.core.logging import get_logger, log_config_loaded
from app.core.audit import init_audit_db, log_audit_event, AuditAction, AuditResult
from app.repositories.accounts import Accounts
from app.repositories.access_ado import read_pair
from app.services.reach import calculate_reach
from app.api.data_sources import router as data_sources_router
from app.api.data_sources_status import router as data_sources_status_router
from app.api.calculations import router as calculations_router
from app.api.config_api import router as config_router
from app.api.exports import router as exports_router
from app.api.clients import router as clients_router
from app.api.documents import router as documents_router
from app.api.supervision import router as supervision_router
from app.api.outreach_enrollment import router as outreach_enrollment_router
from app.api.outreach_certificates import router as outreach_certificates_router
from app.api.outreach_backup import router as outreach_backup_router
from app.api.outreach_sync import router as outreach_sync_router
from app.api.routes.outreach_reports import router as outreach_reports_router
from app.api.routes.outreach_status import router as outreach_status_router
from app.services.data_sources import get_data_loader, get_state_manager
from app.services.documents import init_documents_storage
from app.api.users import UserCreate, UserResponse, UserListResponse, PasswordChange

# Phase 9: Backup system imports
from app.api.backup_setup import router as backup_setup_router
from app.api.backup_operations import router as backup_operations_router
from app.middleware.backup_barrier import BackupWriteBarrierMiddleware
from app.services.backup.scheduler import BackupScheduler

logger = get_logger(__name__)
COOKIE = 'lan_session'


class Login(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str
    password: str


class FirstAdmin(BaseModel):
    """Request model for first-admin setup."""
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

    # Configure CORS for frontend development
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://localhost:5176",
            "http://localhost:5178",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5176",
            "http://127.0.0.1:5178"
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Phase 9: Add backup write barrier middleware
    app.add_middleware(BackupWriteBarrierMiddleware)

    # Log configuration (secrets redacted)
    log_config_loaded(logger, {
        'reporting_year': config.app.reporting_year,
        'adapter': config.app.adapter,
        'storage_root': str(config.storage.root)
    })

    # Initialize accounts repository with configured path
    accounts_path = config.storage.get_accounts_path()
    accounts = Accounts(accounts_path)
    app.state.accounts = accounts
    app.state.config = config

    # Initialize audit database (Phase 3 WP-03F)
    audit_db_path = config.storage.root / 'audit.db'
    init_audit_db(audit_db_path)
    app.state.audit_db = audit_db_path

    # Initialize documents storage (Phase 7 WP-07E)
    documents_root = config.storage.root / 'documents'
    documents_db = documents_root / 'metadata.db'
    init_documents_storage(documents_root, documents_db)
    app.state.documents_root = documents_root
    app.state.documents_db = documents_db

    # Sessions in memory (cleared on restart)
    sessions = {}
    app.state.sessions = sessions

    # Startup: Automatic data loading (Phase 4 WP-04B)
    @app.on_event('startup')
    async def startup_loading():
        """Load configured MIS/LMIS sources on startup if available.

        Implements Decision 11: Worker thread with COM initialization.
        Non-blocking - main thread remains responsive.
        """
        logger.info('Startup: Checking for configured data sources')

        if config.source.mis_path and config.source.lmis_path:
            logger.info(
                f'Startup: Loading configured pair - '
                f'MIS: {config.source.mis_path}, LMIS: {config.source.lmis_path}'
            )

            loader = get_data_loader()

            def on_success(snapshot):
                logger.info(
                    f'Startup load complete: version {snapshot.version}, '
                    f'{snapshot.get_total_row_count()} total rows'
                )

            def on_failure(error):
                logger.error(f'Startup load failed: {error}', exc_info=True)

            try:
                loader.load_pair_async(
                    mis_path=config.source.mis_path,
                    lmis_path=config.source.lmis_path,
                    mis_password=config.source.mis_password,
                    lmis_password=config.source.lmis_password,
                    on_success=on_success,
                    on_failure=on_failure
                )
                logger.info('Startup: Background load started')
            except RuntimeError as e:
                # Another load already in progress (shouldn't happen on startup)
                logger.warning(f'Startup: Load not started - {e}')
        else:
            logger.info('Startup: No data sources configured - skipping load')

    @app.on_event('startup')
    async def startup_backup_scheduler():
        """Initialize and start the backup scheduler.

        Phase 9: Backup system scheduler for daily automated backups.
        """
        from app.services.backup.job_state import JobState
        from app.services.backup.catalog import BackupCatalog
        from app.services.backup.capture_orchestrator import CaptureOrchestrator
        from app.api.backup_operations import set_backup_services
        from app.middleware.backup_barrier import BackupWriteBarrier
        import uuid

        try:
            # Initialize backup services
            job_state = JobState(db_path=str(Path('.private/backup-jobs.db')))
            job_state.initialize()  # Initialize the job state database
            catalog = BackupCatalog(catalog_path=Path('.private/backup-catalog.db'))
            catalog.initialize()

            # Get dashboard ID from config or generate one
            dashboard_id = config.app.dashboard_id if hasattr(config.app, 'dashboard_id') else str(uuid.uuid4())

            # Get application version
            application_version = "phase-9.0.0"  # Phase 9 version

            # Create backup directory
            backup_dir = Path('.private/backups')
            backup_dir.mkdir(parents=True, exist_ok=True)

            # Get write barrier instance (create new one)
            barrier = BackupWriteBarrier()

            # Create capture orchestrator
            capture_orchestrator = CaptureOrchestrator(
                dashboard_id=dashboard_id,
                application_version=application_version,
                backup_dir=backup_dir,
                credential_path=Path('.private/backup-credential.bin'),
                barrier=barrier
            )

            # Create backup callback function
            def backup_callback(backup_id: str):
                """Execute backup operation."""
                from app.services.backup.archive_format import DataGroup
                try:
                    # Build list of databases to backup
                    configs = []

                    # Always include accounts database
                    accounts_db = Path('.private/accounts.db')
                    if accounts_db.exists():
                        from app.services.backup.capture_orchestrator import DataSourceConfig
                        configs.append(DataSourceConfig(
                            group=DataGroup.ACCOUNTS,
                            enabled=True,
                            required=True,
                            source_paths=[accounts_db],
                            capture_type='sqlite'
                        ))

                    # Include audit database if exists
                    audit_db = Path('.private/audit.db')
                    if audit_db.exists():
                        from app.services.backup.capture_orchestrator import DataSourceConfig
                        configs.append(DataSourceConfig(
                            group=DataGroup.ACCOUNTS,  # Audit logs are part of accounts group
                            enabled=True,
                            required=False,
                            source_paths=[audit_db],
                            capture_type='sqlite'
                        ))

                    # Get current outreach schema version from config
                    outreach_schema_version = 1  # Phase 9 initial version

                    # Trigger capture orchestration
                    result = capture_orchestrator.capture_backup(
                        configs=configs,
                        outreach_schema_version=outreach_schema_version
                    )

                    if result.success:
                        # Add to catalog
                        catalog.add_backup(
                            backup_id=backup_id,
                            filename=result.archive_path.name,
                            file_size=result.archive_size,
                            sha256_checksum=result.archive_sha256,
                            schema_version=outreach_schema_version,
                            created_at=datetime.utcnow()
                        )
                        job_state.complete_job()
                    else:
                        error_msg = "; ".join(result.errors) if result.errors else "Backup failed"
                        job_state.fail_job(error_msg)
                except Exception as e:
                    job_state.fail_job(str(e))

            # Create and start scheduler
            scheduler = BackupScheduler(job_state=job_state, backup_callback=backup_callback)
            scheduler.start(schedule_hour=17, schedule_minute=0)

            # Store in app state for access by shutdown handler
            app.state.backup_scheduler = scheduler
            app.state.backup_job_state = job_state
            app.state.backup_catalog = catalog
            app.state.backup_orchestrator = capture_orchestrator

            # Register services with API endpoints
            set_backup_services(job_state, catalog, scheduler)

            logger.info('Backup scheduler started successfully')
        except Exception as e:
            logger.error(f'Failed to start backup scheduler: {e}', exc_info=True)

    @app.on_event('shutdown')
    async def shutdown_backup_scheduler():
        """Stop the backup scheduler gracefully.

        Phase 9: Cleanup on application shutdown.
        """
        try:
            if hasattr(app.state, 'backup_scheduler'):
                app.state.backup_scheduler.stop()
                logger.info('Backup scheduler stopped')
        except Exception as e:
            logger.error(f'Error stopping backup scheduler: {e}', exc_info=True)

    @app.get('/api/health')
    def health():
        return {
            'ok': True,
            'scope': 'phase-2-foundations',
            'reportingYear': config.app.reporting_year
        }

    @app.post('/api/first-admin')
    def first_admin(body: FirstAdmin):
        """Create first admin user (self-disabling after first use).

        Phase 3: First-admin setup endpoint.
        Only works when no users exist in the system.
        """
        from fastapi import HTTPException

        # Check if any users already exist
        with accounts.connect() as db:
            count = db.execute('SELECT COUNT(*) FROM users').fetchone()[0]
            if count > 0:
                raise HTTPException(status_code=403, detail={
                    'code': 'first_admin_disabled',
                    'message': 'First admin already created'
                })

        # Create the first admin user
        try:
            accounts.create(body.username, body.password, 'admin')

            # Audit first admin creation
            log_audit_event(
                app.state.audit_db,
                body.username,
                AuditAction.USER_CREATED,
                AuditResult.SUCCESS,
                details={'role': 'admin', 'first_admin': True}
            )

            return {
                'username': body.username,
                'role': 'admin'
            }
        except ValueError as e:
            raise HTTPException(status_code=400, detail={
                'code': 'invalid_request',
                'message': str(e)
            })

    @app.post('/api/login')
    def login(body: Login, request: Request, response: Response):
        authenticated = accounts.verify(body.username, body.password)
        if not authenticated:
            # Audit failed login
            log_audit_event(
                app.state.audit_db,
                body.username,
                AuditAction.LOGIN,
                AuditResult.FAILURE
            )
            raise invalid_credentials()

        # Clear previous session from this client
        previous = request.cookies.get(COOKIE)
        if previous:
            sessions.pop(previous, None)

        # Phase 3 Decision 5: One session per user
        # Invalidate all existing sessions for this username
        username = authenticated['username']
        tokens_to_remove = [
            token for token, sess in sessions.items()
            if sess['user']['username'] == username
        ]
        for token in tokens_to_remove:
            sessions.pop(token, None)

        # Create new session (Phase 3: added last_renewed)
        token = secrets.token_urlsafe(32)
        sessions[token] = {
            'user': authenticated,
            'expires': time.monotonic() + 900,  # 15 minutes
            'scheme': request.url.scheme,
            'last_renewed': time.monotonic()  # Phase 3: for throttled renewal
        }
        response.set_cookie(
            COOKIE, token,
            httponly=True,
            secure=request.url.scheme == 'https',
            samesite='strict',
            max_age=900
        )

        # Audit successful login
        log_audit_event(
            app.state.audit_db,
            body.username,
            AuditAction.LOGIN,
            AuditResult.SUCCESS
        )

        return authenticated

    @app.get('/api/me')
    def me(user: dict = Depends(get_current_user)):
        return user

    @app.post('/api/logout')
    def logout(request: Request, response: Response, user: dict = Depends(get_current_user)):
        """Logout current user (Phase 2/3).

        Destroys session and clears cookie.
        """
        sessions.pop(request.cookies.get(COOKIE, ''), None)
        response.delete_cookie(
            COOKIE,
            secure=request.url.scheme == 'https',
            httponly=True,
            samesite='strict'
        )

        # Audit logout
        log_audit_event(
            app.state.audit_db,
            user['username'],
            AuditAction.LOGOUT,
            AuditResult.SUCCESS
        )

        return {'ok': True}

    @app.get('/api/admin/sessions')
    def list_sessions(user: dict = Depends(require_admin)):
        """List all active sessions (Phase 3 - Admin only).

        Returns active sessions with usernames.
        """
        active_sessions = []
        now = time.monotonic()

        for token, session in list(sessions.items()):
            # Skip expired sessions
            if session['expires'] <= now:
                continue

            active_sessions.append({
                'token': token[:8] + '...',  # Partial token for display
                'username': session['user']['username'],
                'role': session['user']['role'],
                'expires_in': int(session['expires'] - now)
            })

        return {'sessions': active_sessions, 'count': len(active_sessions)}

    @app.post('/api/admin/sessions/{token}/revoke')
    def revoke_session(token: str, user: dict = Depends(require_admin)):
        """Revoke a session by token (Phase 3 - Admin only).

        Admin can terminate any user's session.
        """
        if token in sessions:
            username = sessions[token]['user']['username']
            sessions.pop(token, None)
            return {'ok': True, 'revoked': username}

        return {'ok': False, 'error': 'Session not found'}

    @app.get('/api/users')
    def list_users(user: dict = Depends(require_admin)):
        """List all users (Phase 3 - Admin only).

        Returns all users with their active status.
        """
        users_list = []
        with accounts.connect() as db:
            # Try v2 schema first (with active column)
            try:
                rows = db.execute('SELECT username, role, active FROM users ORDER BY username').fetchall()
                for row in rows:
                    users_list.append(UserResponse(
                        username=row[0],
                        role=row[1],
                        active=bool(row[2])
                    ))
            except:
                # Fallback to v1 schema (no active column)
                rows = db.execute('SELECT username, role FROM users ORDER BY username').fetchall()
                for row in rows:
                    users_list.append(UserResponse(
                        username=row[0],
                        role=row[1],
                        active=True  # v1 schema assumes all active
                    ))

        return UserListResponse(users=users_list, count=len(users_list))

    @app.post('/api/users')
    def create_user(user_data: UserCreate, user: dict = Depends(require_admin)):
        """Create a new user (Phase 3 - Admin only).

        Wraps Accounts.create() with API endpoint.
        """
        from app.core.errors import ErrorCode

        try:
            accounts.create(user_data.username, user_data.password, user_data.role)

            # Audit user creation
            log_audit_event(
                app.state.audit_db,
                user['username'],
                AuditAction.USER_CREATED,
                AuditResult.SUCCESS,
                target=user_data.username,
                details={'role': user_data.role}
            )

            return UserResponse(
                username=user_data.username,
                role=user_data.role,
                active=True
            )
        except ValueError as e:
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail={
                'code': 'invalid_request',
                'message': str(e)
            })
        except Exception as e:
            if 'UNIQUE constraint' in str(e):
                from fastapi import HTTPException
                raise HTTPException(status_code=400, detail={
                    'code': 'invalid_request',
                    'message': 'Username already exists',
                    'field': 'username'
                })
            raise

    @app.put('/api/users/{username}/deactivate')
    def deactivate_user(username: str, user: dict = Depends(require_admin)):
        """Deactivate a user account (Phase 3 - Admin only).

        Sets active=0 (soft delete per decision #8).
        """
        with accounts.connect() as db:
            # Check user exists
            row = db.execute('SELECT username FROM users WHERE username=?', (username,)).fetchone()
            if not row:
                from fastapi import HTTPException
                raise HTTPException(status_code=404, detail={
                    'code': 'resource_not_found',
                    'message': 'User not found'
                })

            # Deactivate
            db.execute('UPDATE users SET active=0 WHERE username=?', (username,))
            db.commit()

        # Audit deactivation
        log_audit_event(
            app.state.audit_db,
            user['username'],
            AuditAction.USER_DEACTIVATED,
            AuditResult.SUCCESS,
            target=username
        )

        return {'ok': True, 'username': username, 'active': False}

    @app.put('/api/users/{username}/activate')
    def activate_user(username: str, user: dict = Depends(require_admin)):
        """Activate a user account (Phase 3 - Admin only).

        Sets active=1.
        """
        with accounts.connect() as db:
            # Check user exists
            row = db.execute('SELECT username FROM users WHERE username=?', (username,)).fetchone()
            if not row:
                from fastapi import HTTPException
                raise HTTPException(status_code=404, detail={
                    'code': 'resource_not_found',
                    'message': 'User not found'
                })

            # Activate
            db.execute('UPDATE users SET active=1 WHERE username=?', (username,))
            db.commit()

        # Audit activation
        log_audit_event(
            app.state.audit_db,
            user['username'],
            AuditAction.USER_ACTIVATED,
            AuditResult.SUCCESS,
            target=username
        )

        return {'ok': True, 'username': username, 'active': True}

    @app.put('/api/users/me/password')
    def change_own_password(password_data: PasswordChange, user: dict = Depends(get_current_user)):
        """Change own password (Phase 3 - Self-service per decision #9).

        Requires current password verification.
        """
        from fastapi import HTTPException
        import bcrypt

        # Require current password
        if not password_data.current_password:
            raise HTTPException(status_code=400, detail={
                'code': 'invalid_request',
                'message': 'current_password is required',
                'field': 'current_password'
            })

        # Verify current password
        verified = accounts.verify(user['username'], password_data.current_password)
        if not verified:
            raise HTTPException(status_code=400, detail={
                'code': 'invalid_request',
                'message': 'Current password is incorrect',
                'field': 'current_password'
            })

        # Hash new password
        from app.repositories.accounts import password_bytes
        hashed = bcrypt.hashpw(password_bytes(password_data.new_password), bcrypt.gensalt(rounds=12))

        # Update password
        with accounts.connect() as db:
            db.execute('UPDATE users SET hash=? WHERE username=?', (hashed, user['username']))
            db.commit()

        # Audit password change
        log_audit_event(
            app.state.audit_db,
            user['username'],
            AuditAction.PASSWORD_CHANGED,
            AuditResult.SUCCESS,
            target=user['username'],
            details={'self_service': True}
        )

        return {'ok': True}

    @app.put('/api/users/{username}/password')
    def change_user_password(username: str, password_data: PasswordChange, user: dict = Depends(require_admin)):
        """Change user password (Phase 3 - Admin only).

        Admin can change any user's password without current password.
        """
        import bcrypt

        with accounts.connect() as db:
            # Check user exists
            row = db.execute('SELECT username FROM users WHERE username=?', (username,)).fetchone()
            if not row:
                from fastapi import HTTPException
                raise HTTPException(status_code=404, detail={
                    'code': 'resource_not_found',
                    'message': 'User not found'
                })

            # Hash new password
            from app.repositories.accounts import password_bytes
            hashed = bcrypt.hashpw(password_bytes(password_data.new_password), bcrypt.gensalt(rounds=12))

            # Update password
            db.execute('UPDATE users SET hash=? WHERE username=?', (hashed, username))
            db.commit()

        # Audit admin password change
        log_audit_event(
            app.state.audit_db,
            user['username'],
            AuditAction.PASSWORD_CHANGED,
            AuditResult.SUCCESS,
            target=username,
            details={'admin_reset': True}
        )

        return {'ok': True, 'username': username}

    @app.get('/api/admin/audit')
    def query_audit_logs(
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        actor: Optional[str] = None,
        action: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        user: dict = Depends(require_admin)
    ):
        """Query audit logs (Phase 3 WP-03F - Admin only).

        Query parameters:
        - start_date: ISO date (YYYY-MM-DD)
        - end_date: ISO date (YYYY-MM-DD)
        - actor: Filter by username
        - action: Filter by action type
        - limit: Max records (default 100)
        - offset: Pagination offset (default 0)
        """
        from app.core.audit import query_audit_logs as query_logs

        logs = query_logs(
            app.state.audit_db,
            start_date=start_date,
            end_date=end_date,
            actor=actor,
            action=action,
            limit=limit,
            offset=offset
        )

        return {'logs': logs, 'count': len(logs)}

    @app.get('/api/admin/audit/export')
    def export_audit_logs(
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        actor: Optional[str] = None,
        action: Optional[str] = None,
        format: Literal['json', 'csv'] = 'json',
        user: dict = Depends(require_admin)
    ):
        """Export audit logs (Phase 3 WP-03F - Admin only).

        Returns audit logs in JSON or CSV format.
        """
        from app.core.audit import query_audit_logs as query_logs, export_audit_logs_csv
        from fastapi.responses import Response
        import json
        import tempfile

        if format == 'csv':
            # Export to temp file
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
                temp_path = Path(f.name)

            from app.core.audit import export_audit_logs_csv
            count = export_audit_logs_csv(
                app.state.audit_db,
                temp_path,
                start_date=start_date,
                end_date=end_date,
                actor=actor,
                action=action
            )

            # Read and return
            content = temp_path.read_text(encoding='utf-8')
            temp_path.unlink()

            return Response(
                content=content,
                media_type='text/csv',
                headers={'Content-Disposition': 'attachment; filename=audit_logs.csv'}
            )
        else:
            # JSON format
            logs = query_logs(
                app.state.audit_db,
                start_date=start_date,
                end_date=end_date,
                actor=actor,
                action=action,
                limit=1000000  # All records for export
            )

            return Response(
                content=json.dumps({'logs': logs, 'count': len(logs)}, indent=2),
                media_type='application/json',
                headers={'Content-Disposition': 'attachment; filename=audit_logs.json'}
            )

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
            from app.repositories.access import read_pair as odbc_pair
            loader = odbc_pair
        else:
            raise ValueError(f'Unknown adapter: {config.app.adapter}')

        return loader(
            config.source.mis_path,
            config.source.lmis_path,
            config.source.mis_password,
            config.source.lmis_password
        )

    # Legacy Phase 1/2 /api/data handler removed - replaced by Phase 5 calculations router
    # Phase 5 calculations_router (line 615) provides complete clinical data with all 98 KPIs

    # Include API routers (Phase 4, Phase 6, Phase 7, Phase 8)
    app.include_router(data_sources_router, prefix='/api', tags=['data-sources'])
    app.include_router(data_sources_status_router, prefix='/api', tags=['data-sources'])
    app.include_router(calculations_router, prefix='/api', tags=['calculations'])
    app.include_router(config_router, prefix='/api/config', tags=['config'])
    app.include_router(exports_router, tags=['exports'])  # Phase 6 WP-06G: Export functionality
    app.include_router(clients_router, prefix='/api/clients', tags=['clients'])  # Phase 7 WP-07A: Client search & details
    app.include_router(documents_router, tags=['documents'])  # Phase 7 WP-07E: Document management
    app.include_router(supervision_router, prefix='/api/supervision', tags=['supervision'])  # Phase 7 WP-07H: Supervision
    app.include_router(outreach_enrollment_router, tags=['outreach-enrollment'])  # Phase 8 WP-08B: Enrollment & pairing
    app.include_router(outreach_certificates_router, tags=['outreach-certificates'])  # Phase 8 WP-08B: Certificates
    app.include_router(outreach_backup_router, tags=['outreach-backup'])  # Phase 8 WP-08E: Backup
    app.include_router(outreach_sync_router, tags=['outreach-sync'])  # Phase 8 WP-08C: Synchronization
    app.include_router(outreach_reports_router, tags=['outreach'])  # Phase 8 WP-08D: Outreach reporting
    app.include_router(outreach_status_router, tags=['outreach'])  # Phase 8 WP-08D: Outreach status/audit
    app.include_router(backup_setup_router, tags=['backup'])  # Phase 9: Backup password setup
    app.include_router(backup_operations_router, tags=['backup'])  # Phase 9: Backup operations

    if service_control is not None:
        app.include_router(service_control)

    # Serve frontend if built
    root = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[2]
    frontend = root / 'frontend' / 'dist'
    if frontend.is_dir():
        app.mount('/', StaticFiles(directory=frontend, html=True), name='frontend')

    return app


# Module-level app instance for uvicorn
app = create_app()
