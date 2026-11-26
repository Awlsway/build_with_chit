"""Read protected private pair; output only schema/count/hash evidence."""
import json
import os
import sys
import time
from pathlib import Path
from getpass import getpass
import pyodbc
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.repositories.access import read_pair

root = Path(__file__).resolve().parents[1]
mis = os.environ.get('PROOF_MIS_PATH', str(root / '.private' / 'inputs' / 'MY6.accdb'))
lmis = os.environ.get('PROOF_LMIS_PATH', str(root / '.private' / 'inputs' / 'LMY6.accdb'))
password = os.environ.get('PROOF_MIS_PASSWORD')
if password is None:
    password = getpass('MIS password (not saved): ')
started = time.perf_counter()
attempt = {'scope': 'interactive pair read, not service acceptance', 'success': False}
try:
    rows, evidence = read_pair(mis, lmis, password, os.environ.get('PROOF_LMIS_PASSWORD', ''))
    evidence['elapsedSeconds'] = round(time.perf_counter() - started, 4)
    (root / 'docs' / 'ACCESS_PROBE_RESULT.json').write_text(json.dumps(evidence, indent=2), encoding='utf8')
    attempt['success'] = True
    print('Protected pair read successfully. Hash/schema evidence saved; no raw rows exported.')
except pyodbc.Error as error:
    text = str(error)
    attempt.update({'errorType': type(error).__name__, 'sqlState': error.args[0],
                    'passwordRejected': 'valid password' in text, 'registryError': 'registry key' in text})
    print('The Access driver could not read the pair. Sanitized diagnostic saved; no password was saved.')
except Exception as error:
    attempt['errorType'] = type(error).__name__
    print('The pair could not be read. Sanitized diagnostic saved; no password was saved.')
finally:
    attempt['elapsedSeconds'] = round(time.perf_counter() - started, 4)
    (root / 'docs' / 'ACCESS_PAIR_ATTEMPT.json').write_text(json.dumps(attempt, indent=2), encoding='utf8')
raise SystemExit(0 if attempt['success'] else 1)
