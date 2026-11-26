"""Read-only Access adapter. Paths/passwords are private configuration."""
import hashlib
from pathlib import Path
import pyodbc

MIS_TABLES = ('01Client',)
LMIS_TABLES = ('Essential', '2Description', '5Receive', '6Issue', '7Consumption')

def file_hash(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def read_tables(path, password, tables):
    path = Path(path).resolve(strict=True)
    if path.suffix.lower() != '.accdb':
        raise ValueError('Access .accdb input required')
    before = file_hash(path)
    def escape(value):
        # ACE interprets braces in DBQ as filename characters. Refuse connection
        # delimiters instead of allowing settings injection through a value.
        if any(c in str(value) for c in ';{}\r\n\x00'):
            raise ValueError('Unsupported Access connection value')
        return str(value)
    connection = None
    result, schema = {}, {}
    try:
        connection = pyodbc.connect(
            'DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=' + escape(path)
            + ';PWD=' + escape(password) + ';READONLY=TRUE;', readonly=True, autocommit=False,
            timeout=10,
        )
        for table in tables:
            if table not in MIS_TABLES + LMIS_TABLES:
                raise ValueError('Table not in proof allowlist')
            cursor = connection.cursor().execute('SELECT * FROM [' + table + ']')
            names = [c[0] for c in cursor.description]
            schema[table] = [{'name': c[0], 'pythonType': c[1].__name__} for c in cursor.description]
            result[table] = [dict(zip(names, row)) for row in cursor.fetchall()]
        connection.rollback()
    finally:
        try:
            if connection is not None:
                connection.close()
        finally:
            if before != file_hash(path):
                raise RuntimeError('Protected input hash changed')
    return result, {'sha256': before, 'unchanged': True, 'schema': schema,
                    'counts': {k: len(v) for k, v in result.items()}}

def read_pair(mis_path, lmis_path, mis_password='', lmis_password=''):
    mis, mis_evidence = read_tables(mis_path, mis_password, MIS_TABLES)
    _, lmis_evidence = read_tables(lmis_path, lmis_password, LMIS_TABLES)
    return mis['01Client'], {'mis': mis_evidence, 'lmis': lmis_evidence}
