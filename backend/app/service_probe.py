"""One-shot service-account read proof. Not a running dashboard/service acceptance."""
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess
import time

def run(configuration):
    report = {'scope': 'One-shot WinSW service-account encrypted-read probe',
              'nativeServiceAccepted': False, 'phase1Complete': False, 'passed': False}
    path = Path(configuration).resolve(strict=True)
    # Fixed installation layout, not a config-supplied writable output destination.
    if path.name != 'credentials.dpapi' or path.parent.name != 'private':
        return 1
    output = path.parent/'state/probe-result.json'
    started = time.monotonic()
    try:
        from app.repositories.windows_secrets import transform
        from app.repositories.access_ado import read_full_pair
        from app.services.reach import calculate_reach
        config = json.loads(transform(path.read_bytes()).decode('utf8'))
        if set(config) != {'expectedSid', 'misPassword', 'lmisPassword', 'inputHashes'}:
            raise ValueError('Unexpected configuration')
        whoami = Path(os.environ['SystemRoot'])/'System32/whoami.exe'
        identity = subprocess.check_output([str(whoami), '/user', '/fo', 'csv', '/nh'], text=True)
        sid = next(csv.reader([identity.strip()]))[1]
        report['actualSid'] = sid
        report['identityMatches'] = sid == config['expectedSid']
        report['nonAdministrator'] = not bool(ctypes.windll.shell32.IsUserAnAdmin())
        if not report['identityMatches'] or not report['nonAdministrator']:
            raise RuntimeError('Unexpected service identity')
        inputs = path.parent/'inputs'
        os.environ['PROOF_INPUT_ROOT'] = str(inputs)
        tables, evidence = read_full_pair(inputs/'MY6.accdb', inputs/'LMY6.accdb',
                                         config['misPassword'], config['lmisPassword'])
        hashes = [evidence[k]['sha256'] for k in ('mis', 'lmis')]
        report['inputHashesMatch'] = hashes == config['inputHashes']
        report['sourceCopiesUnchanged'] = all(evidence[k]['unchanged'] for k in ('mis', 'lmis'))
        report['tables'] = {kind: {name: len(rows) for name, rows in data.items()} for kind, data in tables.items()}
        report['reach2026'] = {period: calculate_reach(tables['mis']['01Client'], period)['value']
                               for period in ('annual', 'jan-jun', 'jul-dec')}
        report['adapter'] = evidence['adapter']
        report['profileDirectoryExists'] = Path(os.environ.get('USERPROFILE', '')).is_dir()
        report['passed'] = report['identityMatches'] and report['nonAdministrator'] and report['inputHashesMatch'] and report['sourceCopiesUnchanged']
    except Exception as error:
        report['failureType'] = type(error).__name__
    finally:
        report['elapsedSeconds'] = round(time.monotonic()-started, 3)
        try:
            output.write_text(json.dumps(report, indent=2), encoding='utf8')
        except OSError:
            return 1
    return 0 if report['passed'] else 1
