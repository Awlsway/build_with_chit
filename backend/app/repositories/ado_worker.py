"""One-shot read-only ADO worker. Credential input is stdin, never argv."""
import ctypes as c
from datetime import datetime
from decimal import Decimal
import base64
import hashlib
import json
from pathlib import Path
import sys
from .windows_automation import Dispatch,ComFailure,ole32

TABLES={'mis':('01Client',),'lmis':('Essential','2Description','5Receive','6Issue','7Consumption')}
def sha(path):
    with open(path,'rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()
def encode(value):
    if isinstance(value,datetime): return {'$adoType':'datetime','value':value.isoformat()}
    if isinstance(value,Decimal): return {'$adoType':'decimal','value':str(value)}
    if isinstance(value,bytes): return {'$adoType':'bytes','value':base64.b64encode(value).decode()}
    raise TypeError('Unsupported worker value')
def read_tables(path,password,tables):
    connection=Dispatch.create('ADODB.Connection')
    try:
        connection.put('Mode',1)
        connection.put('ConnectionTimeout',5)
        connection.put('CommandTimeout',30)
        def quote(value): return '"'+str(value).replace('"','""')+'"'
        connection.invoke('Open','Provider=Microsoft.ACE.OLEDB.16.0;Data Source='+quote(path)+';Jet OLEDB:Database Password='+quote(password)+';')
        records={};schema={}
        for name in tables:
            recordset=connection.invoke('Execute','SELECT * FROM ['+name+']')
            fields=None
            try:
                fields=recordset.get('Fields');columns=[]
                for index in range(fields.get('Count')):
                    field=fields.get('Item',index)
                    try: columns.append({'name':field.get('Name'),'adoType':field.get('Type')})
                    finally: field.release()
                values=[] if recordset.get('EOF') else recordset.invoke('GetRows')
                if any(len(row)!=len(columns) for row in values): raise ValueError('ADO field count mismatch')
                records[name]=[dict(zip([column['name'] for column in columns],row)) for row in values]
                for column in columns:
                    column['pythonTypes']=sorted({type(row[column['name']]).__name__ for row in records[name]})
                    column['nullCount']=sum(row[column['name']] is None for row in records[name])
                schema[name]=columns
                recordset.invoke('Close')
            finally:
                if fields: fields.release()
                recordset.release()
        connection.invoke('Close')
        return records,schema
    finally: connection.release()

def main():
    config=json.loads(sys.stdin.read(16385))
    root=Path(config['inputRoot']).resolve(strict=True)
    paths={name:Path(config[name+'Path']).resolve(strict=True) for name in TABLES}
    if len(set(paths.values()))!=2 or any(not p.is_relative_to(root) or p.suffix.lower()!='.accdb' or p.stat().st_mode & 0o200 or p.stat().st_size>67108864 for p in paths.values()):
        raise ValueError('Protected proof input required')
    before={name:sha(path) for name,path in paths.items()}
    initialized=False
    try:
        hr=ole32.CoInitializeEx(None,2)
        if hr<0: raise ComFailure(hr)
        initialized=True
        tables={};evidence={'adapter':'ado-ace16-candidate'}
        for name,path in paths.items():
            data,schema=read_tables(path,config.get(name+'Password',''),TABLES[name])
            tables[name]=data
            evidence[name]={'sha256':before[name],'schema':schema,'counts':{table:len(rows) for table,rows in data.items()},'unchanged':True}
        # ASCII JSON escapes preserve all Unicode across Windows pipe codepages.
        result=json.dumps({'ok':True,'tables':tables,'evidence':evidence},default=encode,ensure_ascii=True)
        if len(result.encode('utf8'))>67108864: raise ValueError('Worker response limit exceeded')
    finally:
        if initialized: ole32.CoUninitialize()
        if any(sha(paths[name])!=before[name] for name in paths): raise RuntimeError('Protected input changed')
    sys.stdout.write(result)

def run_safe():
    try: main()
    except Exception:
        sys.stdout.write('{"ok":false,"code":"ado_source_read_failed"}')
        raise SystemExit(1)

if __name__=='__main__': run_safe()
