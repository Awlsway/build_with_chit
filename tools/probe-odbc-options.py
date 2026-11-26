"""Bounded connection-option diagnostic on read-only private copies only."""
import json
import re
import sys
from pathlib import Path
import pyodbc
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.repositories.access import file_hash

root = Path(__file__).resolve().parents[1]
loader = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
password = re.search(r'password: "([^"]+)"', loader).group(1)
results = []
options = [('unicode', {}, ''), ('ansi', {'ansi': True}, ''),
           ('ansi-sql', {'ansi': True}, 'ExtendedAnsiSQL=1;UID=Admin;'),
           ('autocommit', {'autocommit': True}, 'ExtendedAnsiSQL=1;UID=Admin;')]
for name in ['MY6', 'LMY6']:
    path = root / '.private/inputs' / (name + '.accdb')
    before = file_hash(path)
    for option, kwargs, extra in options:
        connection = None
        try:
            secret = password if name == 'MY6' else ''
            connection = pyodbc.connect('DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=' + str(path) + ';PWD=' + secret + ';READONLY=TRUE;' + extra, readonly=True, timeout=5, **kwargs)
            table = '01Client' if name == 'MY6' else 'Essential'
            count = connection.execute('SELECT COUNT(*) FROM [' + table + ']').fetchone()[0]
            results.append({'input': name, 'option': option, 'success': True, 'rowCount': count})
        except pyodbc.Error as error:
            text = str(error)
            results.append({'input': name, 'option': option, 'success': False, 'sqlState': error.args[0], 'passwordRejected': 'valid password' in text, 'registryError': 'registry key' in text})
        finally:
            if connection is not None:
                connection.close()
            assert file_hash(path) == before
(root / 'docs/ODBC_OPTIONS_DIAGNOSTIC.json').write_text(json.dumps({'credentialSource': 'existing application code, not owner transient input', 'inputsUnchanged': True, 'results': results}, indent=2), encoding='utf8')
print(json.dumps(results, indent=2))
