"""Interactive, isolated spare-PC proof. Never installs services or changes trust."""
import getpass
import hashlib
import http.cookiejar
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
import webbrowser

BASELINE = ('2bd8f3e5752c83da2a5305aeef6c6474ddd745fa4d9ac8a514892902b2524230',
            '962068a42b7b7e0fdba31be31b4a2c90d4d52d4a10d099b13ba06d4259eded36')

def sha(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def protect(directory):
    directory.mkdir(parents=True, exist_ok=False)
    # Only this identity and SYSTEM inherit access to newly copied private files.
    identity = subprocess.check_output(['whoami', '/user', '/fo', 'csv', '/nh'], text=True)
    import csv
    sid = next(csv.reader([identity.strip()]))[1]
    result = subprocess.run(['icacls', str(directory), '/inheritance:r', '/grant:r',
                             '*'+sid+':(OI)(CI)F', '*S-1-5-18:(OI)(CI)F'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError('Private folder protection failed')

def run(folder, automated_only=False, trusted_https=False):
    report = {'scope': 'Interactive coexistence test; not clean install/service/HTTPS acceptance',
              'computer': os.environ.get('COMPUTERNAME'), 'checks': [],
              'nativeServiceAccepted': False, 'trustedHttpsAccepted': False,
              'phase1Complete': False}
    report['automatedOnly'] = automated_only
    process = None
    originals = []
    copies = []
    before = []
    environment = None
    certificate = None
    private_key = None
    thumbprint = None
    trust_attempted = False
    def trust(action):
        return subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                               '-File', str(folder/'proof-trust.ps1'), '-Action', action,
                               '-Thumbprint', thumbprint, '-CertificatePath', str(certificate.with_suffix('.cer'))],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    def check(name, passed):
        report['checks'].append({'name': name, 'passed': bool(passed)})
        print(('PASS: ' if passed else 'FAIL: ')+name, flush=True)
        if not passed:
            raise RuntimeError('Check failed')
    try:
        # Refuse stale preflight or another package's report.
        preflight = json.loads((folder/'reports/NATIVE_PREFLIGHT_RESULT.json').read_text(encoding='utf-8-sig'))
        manifest = json.loads((folder/'PROOF_PACKAGE_MANIFEST.json').read_text(encoding='utf8'))
        check('Current package preflight', preflight['allListedChecksPassed'] and
              preflight['computer'] == report['computer'] and
              all(sha(folder/'runtime'/item['path']) == item['sha256'] for item in manifest['files']))
        report['providerVersion'] = preflight.get('providerVersion')
        report['exeSha256'] = sha(sys.executable)
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 8454))
        check('Test port 8454 available', True)
        originals = [Path(os.environ['GUIDED_MIS_PATH']).resolve(strict=True),
                     Path(os.environ['GUIDED_LMIS_PATH']).resolve(strict=True)]
        check('Two distinct Access files selected', originals[0] != originals[1] and
              all(p.suffix.lower() == '.accdb' and p.stat().st_size <= 67108864 for p in originals))
        before = [sha(p) for p in originals]
        report['inputSha256'] = dict(zip(('mis', 'lmis'), before))
        private = folder/'.private'
        if not private.exists():
            protect(private)
        work = private/str(uuid.uuid4())
        protect(work)
        inputs = work/'inputs'
        inputs.mkdir()
        for original, name in zip(originals, ('MY6.accdb', 'LMY6.accdb')):
            target = inputs/name
            shutil.copyfile(original, target)
            target.chmod(stat.S_IREAD)
            copies.append(target)
        check('Protected copies match selected files', [sha(p) for p in copies] == before)
        if trusted_https:
            tls = work/'tls'
            tls.mkdir()
            result = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                                     '-File', str(folder/'proof-certificate.ps1'), '-OutputDirectory', str(tls)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            check('Fresh localhost TLS identity generated', result.returncode == 0)
            certificate, private_key = tls/'cert.pem', tls/'key.pem'
            thumbprint = hashlib.sha1((tls/'cert.cer').read_bytes()).hexdigest().upper()
            report['certificateThumbprint'] = thumbprint
            report['trustScope'] = 'Dedicated client only' if automated_only else 'Temporary CurrentUser Root; exact proof certificate only'
            if not automated_only:
                print('\nThis HTTPS test temporarily trusts its new localhost certificate for YOUR Windows user only.\nIt removes that exact trust entry when this window finishes.\nWindows may ask you to confirm certificate trust. Keep this window open.')
                trust_result = trust('Add')
                trust_attempted = trust_result != 2
                check('Temporary Windows user trust installed', trust_result == 0)
        if automated_only:
            # Developer harness supplies secrets through stdin, never command arguments.
            credentials = json.loads(sys.stdin.readline(16385))
            mis_password = credentials['misPassword']
            lmis_password = credentials['lmisPassword']
            username = credentials['username']
            password = credentials['password']
            del credentials
        else:
            print('\nEnter passwords here only. Typing is hidden; nothing is saved in the report.')
            mis_password = getpass.getpass('MIS database password: ')
            lmis_password = getpass.getpass('LMIS password (press Enter if none): ')
            username = input('New test username: ').strip()
            password = getpass.getpass('New test login password: ')
            check('Login password confirmation', password == getpass.getpass('Confirm test login password: '))
        from app.repositories.accounts import Accounts
        from app.repositories.access_ado import read_full_pair
        state = work/'state'
        accounts = Accounts(state/'accounts.db')
        accounts.create(username, password, 'officer')
        guest_password = secrets.token_urlsafe(24)
        accounts.create('proof-guest-'+uuid.uuid4().hex, guest_password, 'guest')
        with accounts.connect() as db:
            guest_name = db.execute("SELECT username FROM users WHERE role='guest'").fetchone()[0]
        os.environ['PROOF_INPUT_ROOT'] = str(inputs)
        print('Reading the protected copies. Please wait...', flush=True)
        tables, evidence = read_full_pair(*copies, mis_password, lmis_password)
        report['tables'] = {kind: {name: len(rows) for name, rows in data.items()}
                            for kind, data in tables.items()}
        del tables
        check('Encrypted MIS and LMIS read with ADO', evidence['adapter'] == 'ado-ace16-candidate')
        try:
            read_full_pair(*copies, secrets.token_urlsafe(32), lmis_password)
        except Exception:
            rejected = True
        else:
            rejected = False
        check('Incorrect MIS password rejected', rejected)
        environment = {k: v for k, v in os.environ.items() if not k.startswith('PROOF_') and
                       k not in ('PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV', 'GUIDED_MIS_PATH', 'GUIDED_LMIS_PATH')}
        environment.update(PROOF_STATE_ROOT=str(state), PROOF_INPUT_ROOT=str(inputs),
                           PROOF_MIS_PATH=str(copies[0]), PROOF_LMIS_PATH=str(copies[1]),
                           PROOF_MIS_PASSWORD=mis_password, PROOF_LMIS_PASSWORD=lmis_password,
                           PROOF_ACCESS_ADAPTER='ado-ace16-candidate')
        base = ('https' if trusted_https else 'http')+'://127.0.0.1:8454'
        jar = http.cookiejar.CookieJar()
        handlers = [urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(certificate)))] if trusted_https else []
        client = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                             urllib.request.HTTPCookieProcessor(jar), *handlers)
        def request(path, body=None):
            req = urllib.request.Request(base+path, data=json.dumps(body).encode() if body is not None else None,
                                         headers={'Content-Type': 'application/json'})
            try:
                with client.open(req, timeout=65) as response:
                    return response.status, response.read()
            except urllib.error.HTTPError as error:
                return error.code, error.read()
        def start():
            nonlocal process
            arguments = [sys.executable, '--port', '8454']
            if trusted_https:
                arguments += ['--certfile', str(certificate), '--keyfile', str(private_key)]
            process = subprocess.Popen(arguments, cwd=work, env=environment,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            deadline = time.monotonic()+30
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError('Test server stopped')
                try:
                    if request('/api/health')[0] == 200:
                        return
                except OSError:
                    time.sleep(.2)
            raise RuntimeError('Test server readiness timeout')
        start()
        check('Anonymous access denied', request('/api/data')[0] == 401)
        check('Incorrect login rejected', request('/api/login', {'username': username, 'password': secrets.token_urlsafe(24)})[0] == 401)
        check('Fresh officer login', request('/api/login', {'username': username, 'password': password})[0] == 200)
        if trusted_https:
            session = next(c for c in jar if c.name == 'lan_proof_session')
            check('HTTPS session cookie flags', session.secure and session.has_nonstandard_attr('HttpOnly') and session.get_nonstandard_attr('SameSite', '').lower() == 'strict')
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:8454/api/me', timeout=5):
                    cleartext_rejected = False
            except OSError:
                cleartext_rejected = True
            check('TLS listener refuses cleartext HTTP', cleartext_rejected)
        values = {}
        for period in ('annual', 'jan-jun', 'jul-dec'):
            status, body = request('/api/data?period='+period)
            check('Dashboard data: '+period, status == 200)
            output = json.loads(body)
            check('Dashboard source identity: '+period,
                  [output['source']['misSha256'], output['source']['lmisSha256']] == before)
            values[period] = output['kpis'][0]['value']
        report['reach2026'] = values
        report['referenceInputPair'] = tuple(before) == BASELINE
        if report['referenceInputPair']:
            check('Known reference figures match', values == {'annual': 885, 'jan-jun': 719, 'jul-dec': 166})
        else:
            report['calculationParity'] = 'Not established: different files; compare with the existing dashboard separately.'
        check('Fresh guest login', request('/api/login', {'username': guest_name, 'password': guest_password})[0] == 200)
        check('Guest data access denied', request('/api/data')[0] == 403)
        process.terminate()
        process.wait(timeout=15)
        process = None
        start()
        check('Restart clears existing session', request('/api/me')[0] == 401)
        check('Dashboard page available', request('/')[0] == 200)
        if not automated_only:
            print('\nAutomatic checks passed. Opening the dashboard.\nLog in using the NEW test username and password you just created.\nCheck the Reach card and its period selector. Keep this window open.')
            webbrowser.open(base)
            answer = input('Did login, the Reach card and period selection work? (yes/no): ').strip().lower()
            report['ownerVisualCheck'] = answer == 'yes'
            if trusted_https:
                report['browserCertificateWarningAbsent'] = input('Did HTTPS open WITHOUT any certificate warning or bypass? (yes/no): ').strip().lower() == 'yes'
            report['existingDashboardStillWorks'] = input('Does your existing dashboard still work? (yes/no/not checked): ').strip().lower()
    except (Exception, KeyboardInterrupt) as error:
        # Deliberately do not serialize exception messages, paths or credentials.
        report['failureType'] = type(error).__name__
        print('Test stopped. A sanitized report will be saved; no passwords are included.')
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
        if environment is not None:
            environment.clear()
        if trust_attempted:
            report['temporaryTrustRemoved'] = trust('Remove') == 0
            if not report['temporaryTrustRemoved']:
                print('Trust cleanup needs attention. Share the report. Remove only certificate thumbprint '+thumbprint+' from Current User Trusted Root Certification Authorities.')
        if before:
            try:
                report['selectedFilesUnchanged'] = [sha(p) for p in originals] == before
                report['privateCopiesUnchanged'] = len(copies) == 2 and [sha(p) for p in copies] == before
            except OSError:
                report['selectedFilesUnchanged'] = False
                report['privateCopiesUnchanged'] = False
        report['automatedChecksPassed'] = bool(report['checks']) and not report.get('failureType') and all(c['passed'] for c in report['checks']) and report.get('selectedFilesUnchanged', False) and report.get('privateCopiesUnchanged', False)
        report['interactiveTestPassed'] = report['automatedChecksPassed'] and report.get('ownerVisualCheck', False) and report.get('existingDashboardStillWorks') == 'yes'
        if trusted_https:
            report['interactiveTestPassed'] = report['interactiveTestPassed'] and report.get('browserCertificateWarningAbsent', False) and report.get('temporaryTrustRemoved', False)
            report['trustedHttpsAccepted'] = report['interactiveTestPassed'] and not automated_only
            report['scope'] = 'Interactive localhost HTTPS coexistence test; not service or clean-install acceptance'
        report['shutdownScope'] = 'Only the launcher-owned process was terminated; graceful service recovery remains untested.'
        reports = folder/'reports'
        reports.mkdir(exist_ok=True)
        filename = 'HTTPS_TEST_RESULT.json' if trusted_https else 'INTERACTIVE_TEST_RESULT.json'
        (reports/filename).write_text(json.dumps(report, indent=2), encoding='utf8')
        print('\nSaved reports\\'+filename+'. Share that report.\nTest server stopped. Private copies and fresh accounts remain in this test folder only.')
    return 0 if report['automatedChecksPassed'] and (automated_only or report['interactiveTestPassed']) else 1
