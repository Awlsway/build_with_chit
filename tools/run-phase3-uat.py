"""Developer execution of Phase 3 guide, isolated HTTP accounts and clock checks.

Does not establish owner UAT, native HTTPS or deployment acceptance.
No Access inputs, installed services or existing application stores are opened.
"""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))


def now():
    return datetime.now(timezone.utc).isoformat()


def child_mode():
    from app.core.config import Config, StorageConfig
    config = Config(storage=StorageConfig(root=Path(sys.argv[2])))
    if sys.argv[1] == '--setup':
        import setup
        inputs = json.loads(sys.stdin.read())
        with patch.object(setup, 'get_config', return_value=config), patch(
            'builtins.input', return_value=inputs['username']
        ), patch.object(setup.getpass, 'getpass', side_effect=[inputs['password'], inputs['password']]):
            raise SystemExit(setup.main())
    import uvicorn
    from app.main_v2 import create_app
    uvicorn.run(create_app(config=config), host='127.0.0.1', port=int(sys.argv[3]),
                proxy_headers=False, access_log=False, log_level='warning')


def run(output_name='PHASE_3_UAT_RESULT.json'):
    import httpx
    run_id = uuid.uuid4().hex
    private = ROOT / '.private' / ('phase3-uat-' + run_id)
    private.mkdir(parents=True)
    evidence = ROOT / 'docs' / 'phase_3_evidence'
    evidence.mkdir(exist_ok=True)
    output = evidence / output_name
    report = {'scope': 'Developer execution of guide, not owner acceptance',
              'runId': run_id, 'startedUtc': now(),
              'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'guideSha256': hashlib.sha256((ROOT / 'docs/PHASE_3_UAT_GUIDE.md').read_bytes()).hexdigest(),
              'sourceMode': 'No Access inputs; empty source configuration',
              'isolatedStores': True, 'ownerUatAccepted': False, 'phase3Complete': False,
              'cases': []}

    def save():
        output.write_text(json.dumps(report, indent=2), encoding='utf8')

    def check(identifier, journey, expected, actual, mode='real localhost HTTP'):
        passed = actual == expected
        report['cases'].append({'id': identifier, 'journey': journey, 'mode': mode,
                                'expected': expected, 'actual': actual, 'passed': passed})
        save()

    passwords = {name: secrets.token_urlsafe(18) for name in ('admin', 'officer1', 'guest1', 'officer_new', 'guest_new')}
    environment = {k: v for k, v in os.environ.items() if not k.startswith(('LAN_', 'PROOF_'))}
    environment['PYTHONIOENCODING'] = 'utf-8'
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    process = None
    clients = []
    try:
        # Verify documented command resolution without deleting any existing store.
        # Revised guide now specifies repository-root execution. Empty stdin
        # avoids interactive prompting; this check only verifies module resolution.
        command_environment = dict(environment, LAN_STORAGE_ROOT=str(private / 'guide-cli'),
                                   LAN_ACCOUNTS_DB=str(private / 'guide-cli' / 'accounts.db'))
        command_environment.pop('PYTHONPATH', None)
        command_check = subprocess.run([sys.executable, '-m', 'backend.setup'], cwd=ROOT,
                                       env=command_environment, input='', text=True, capture_output=True, timeout=15)
        check('GUIDE-CLI', 'Guide prerequisite', False,
              'No module named' in command_check.stderr,
              'revised guide repository-root command; empty stdin; import resolution only')
        report['guideCommandResolution'] = {
            'command': '.venv/Scripts/python -m backend.setup',
            'workingDirectory': 'repository root',
            'missingModuleApp': "No module named 'app'" in command_check.stderr,
            'exitCode': command_check.returncode}
        credentials = json.dumps({'username': 'admin', 'password': passwords['admin']})
        for attempt in (1, 2):
            completed = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--setup', str(private)],
                                       cwd=ROOT, env=environment, input=credentials,
                                       text=True, capture_output=True, timeout=30)
            check('J1-setup-' + str(attempt), '1 First admin', 0 if attempt == 1 else 1,
                  completed.returncode, 'actual setup.main; automated input/getpass; isolated config')
        check('J1-marker', '1 First admin', True, (private / '.initialized').exists(), 'isolated filesystem')

        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        report['loopbackPort'] = port
        log = open(private / 'server.log', 'w', encoding='utf8')
        process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--serve', str(private), str(port)],
                                   cwd=ROOT, env=environment, stdout=log, stderr=log,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        base = 'http://127.0.0.1:' + str(port)

        def client():
            c = httpx.Client(base_url=base, trust_env=False, timeout=15)
            clients.append(c)
            return c

        admin, officer, guest = client(), client(), client()
        deadline = time.monotonic() + 25
        while True:
            if process.poll() is not None:
                raise RuntimeError('Isolated server exited')
            try:
                if admin.get('/api/health').status_code == 200:
                    break
            except httpx.TransportError:
                pass
            if time.monotonic() > deadline:
                raise TimeoutError('Isolated server readiness')
            time.sleep(0.2)

        def login(c, username, password):
            return c.post('/api/login', json={'username': username, 'password': password})

        check('J2-login', '2 Admin login', 200, login(admin, 'admin', passwords['admin']).status_code)
        check('J2-list', '2 Admin login', 200, admin.get('/api/users').status_code)
        for name, role in [('officer1', 'officer'), ('guest1', 'guest')]:
            response = admin.post('/api/users', json={'username': name, 'password': passwords[name], 'role': role})
            check('J3-create-' + role, '3 Create users', 200, response.status_code)
        response = admin.get('/api/users')
        users = response.json().get('users', [])
        check('J3-list-count', '3 Create users', 3, len(users))
        check('J3-active', '3 Create users', True, len(users) == 3 and all(u.get('active') for u in users))
        for c, name in [(officer, 'officer1'), (guest, 'guest1')]:
            check('J4-login-' + name, '4 Permissions', 200, login(c, name, passwords[name]).status_code)
            check('J4-users-' + name, '4 Permissions', 403, c.get('/api/users').status_code)
            check('J4-me-' + name, '4 Permissions', 200, c.get('/api/me').status_code)
        check('J4-guest-data', '4 Permissions', 403, guest.get('/api/data?period=annual').status_code)
        check('J4-admin-users', '4 Permissions', 200, admin.get('/api/users').status_code)
        check('J4-admin-source-unavailable', '4 Permissions', 503, admin.get('/api/data?period=annual').status_code)
        check('J4-officer-source-unavailable', '4 Permissions', 503, officer.get('/api/data?period=annual').status_code)
        check('J5-active-me', '5 Deactivation', 200, officer.get('/api/me').status_code)
        check('J5-deactivate', '5 Deactivation', 200, admin.put('/api/users/officer1/deactivate').status_code)
        check('J5-old-cookie', '5 Deactivation', 401, officer.get('/api/me').status_code)
        check('J5-deny-login', '5 Deactivation', 401, login(officer, 'officer1', passwords['officer1']).status_code)
        check('J5-reactivate', '5 Deactivation', 200, admin.put('/api/users/officer1/activate').status_code)
        check('J5-new-login', '5 Deactivation', 200, login(officer, 'officer1', passwords['officer1']).status_code)
        check('J6-self-change', '6 Passwords', 200, officer.put('/api/users/me/password', json={
            'current_password': passwords['officer1'], 'new_password': passwords['officer_new']}).status_code)
        check('J6-logout', '6 Passwords', 200, officer.post('/api/logout').status_code)
        check('J6-old-password', '6 Passwords', 401, login(officer, 'officer1', passwords['officer1']).status_code)
        check('J6-new-password', '6 Passwords', 200, login(officer, 'officer1', passwords['officer_new']).status_code)
        check('J6-admin-reset', '6 Passwords', 200, admin.put('/api/users/guest1/password', json={
            'new_password': passwords['guest_new']}).status_code)
        guest.post('/api/logout')
        check('J6-guest-old-password', '6 Passwords', 401, login(guest, 'guest1', passwords['guest1']).status_code)
        check('J6-guest-new-password', '6 Passwords', 200, login(guest, 'guest1', passwords['guest_new']).status_code)
        response = admin.get('/api/admin/audit')
        check('J7-audit-access', '7 Audit', 200, response.status_code)
        logs = response.json().get('logs', [])
        expected_actions = {'first_admin_setup', 'login', 'user_created', 'user_deactivated',
                            'user_activated', 'password_changed', 'logout'}
        check('J7-audit-actions', '7 Audit', [], sorted(expected_actions - {l.get('action') for l in logs}))
        check('J7-audit-fields', '7 Audit', True,
              bool(logs) and all({'timestamp', 'actor', 'action', 'target', 'result'} <= set(l) for l in logs))
        check('J7-login-results', '7 Audit', True,
              {'success', 'failure'} <= {l.get('result') for l in logs if l.get('action') == 'login'})
        for key, value in [('actor', 'officer1'), ('action', 'login')]:
            response = admin.get('/api/admin/audit', params={key: value})
            filtered = response.json().get('logs', []) if response.status_code == 200 else []
            check('J7-filter-' + key, '7 Audit', True,
                  response.status_code == 200 and bool(filtered) and all(l.get(key) == value for l in filtered))
        response = admin.get('/api/admin/audit/export?format=csv')
        check('J7-export-http', '7 Audit', 200, response.status_code)
        exported = list(csv.DictReader(io.StringIO(response.text))) if response.status_code == 200 else []
        check('J7-export-content', '7 Audit', True,
              bool(exported) and {'timestamp', 'actor', 'action', 'target', 'result'} <= set(exported[0]))
        check('J7-guest-denied', '7 Audit', 403, guest.get('/api/admin/audit').status_code)

        # Supplemental approved policy, using a distinct cookie jar.
        second = client()
        check('POLICY-second-login', 'Supplemental one-session policy', 200,
              login(second, 'officer1', passwords['officer_new']).status_code)
        check('POLICY-old-session-denied', 'Supplemental one-session policy', 401, officer.get('/api/me').status_code)

        # Timeout verified on a separate synthetic app with controlled monotonic time.
        from fastapi.testclient import TestClient
        from app.main_v2 import create_app
        from app.core.config import Config, StorageConfig
        import app.core.guards as guards
        from app.core.audit import query_audit_logs
        timed = create_app(Config(storage=StorageConfig(root=private / 'clock-check')))
        timed.state.accounts.create('clock-user', passwords['admin'], 'officer')
        with TestClient(timed) as c:
            response = c.post('/api/login', json={'username': 'clock-user', 'password': passwords['admin']})
            token = response.cookies.get('lan_session')
            check('J8-immediate', '8 Timeout', 200, c.get('/api/me').status_code, 'ASGI controlled-clock check')
            session = timed.state.sessions[token]
            later = session['expires'] + 60
            with patch.object(guards, 'time', SimpleNamespace(monotonic=lambda: later)):
                check('J8-expired', '8 Timeout', 401, c.get('/api/me').status_code, 'ASGI clock advanced; no 16-minute real wait')
            check('J8-new-login', '8 Timeout', 200,
                  c.post('/api/login', json={'username': 'clock-user', 'password': passwords['admin']}).status_code,
                  'ASGI controlled-clock check')
        audit = query_audit_logs(timed.state.audit_db)
        check('POLICY-expiry-audit', 'Supplemental audit lifecycle', True,
              any(l.get('action') == 'session_expired' for l in audit), 'ASGI controlled-clock check')
        report['wallClock16MinuteObservation'] = 'Not performed; controlled-clock expiry is separate evidence'
        report['optionalAuditCleanup'] = 'Not requested; no existing audit records removed'
    except Exception as exc:
        report['harnessFailureType'] = type(exc).__name__
        report['completedJourneysOnly'] = True
    finally:
        for c in clients:
            c.close()
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
        report['ownedServerStopped'] = process is None or process.poll() is not None
        report['completedUtc'] = now()
        report['counts'] = {'passed': sum(c['passed'] for c in report['cases']),
                            'failed': sum(not c['passed'] for c in report['cases'])}
        report['technicalChecksPassed'] = report['counts']['failed'] == 0 and 'harnessFailureType' not in report
        report['journeys'] = {str(i): ('passed' if all(c['passed'] for c in report['cases'] if c['journey'].startswith(str(i) + ' '))
                                     else 'failed') for i in range(1, 9)
                              if any(c['journey'].startswith(str(i) + ' ') for c in report['cases'])}
        save()
        print(json.dumps({'report': str(output), 'counts': report['counts'],
                          'journeys': report['journeys'], 'harnessFailureType': report.get('harnessFailureType'),
                          'failures': [c for c in report['cases'] if not c['passed']]}, indent=2))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ('--serve', '--setup'):
        child_mode()
    else:
        run('PHASE_3_UAT_RETEST_RESULT.json' if '--retest' in sys.argv else 'PHASE_3_UAT_RESULT.json')
