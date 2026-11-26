"""Isolated read-only diagnostics. Never prints credentials or raw records."""
import json
import re
import sys
from pathlib import Path
import pyodbc
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.repositories.access import file_hash

root = Path(__file__).resolve().parents[1]
source = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
password = re.search(r'password: "([^"]+)"', source).group(1)
results = []
for name, secret in [('MY6', password), ('LMY6', '')]:
    path = root / '.private' / 'inputs' / (name + '.accdb')
    before = file_hash(path)
    for uid in ['', 'UID=Admin;']:
        try:
            with pyodbc.connect('DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=' + str(path) + ';PWD=' + secret + ';' + uid + 'READONLY=TRUE;', readonly=True, timeout=5) as connection:
                tables = [r.table_name for r in connection.cursor().tables(tableType='TABLE')]
                driver = connection.getinfo(pyodbc.SQL_DRIVER_VER)
                results.append({'input': name, 'uidAdmin': bool(uid), 'ok': True, 'tables': tables, 'driverVersion': driver})
        except pyodbc.Error as exc:
            text = str(exc)
            results.append({'input': name, 'uidAdmin': bool(uid), 'ok': False, 'sqlState': exc.args[0], 'passwordRejected': 'valid password' in text, 'registryError': 'registry key' in text})
    assert file_hash(path) == before
    results.append({'input': name, 'sha256': before, 'unchanged': True})
(root / 'docs' / 'ACCESS_DIAGNOSTIC.json').write_text(json.dumps(results, indent=2), encoding='utf8')
print(json.dumps(results, indent=2))
