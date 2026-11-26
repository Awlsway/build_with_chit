"""All-field/row parity; report only column names/counts and mismatch counts."""
from collections import Counter
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'backend'))
from app.repositories.access_ado import read_full_pair
from app.services.reach import calculate_reach
root=Path(__file__).resolve().parents[1]
password=re.search(r'password: "([^"]+)"',Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')).group(1)
tables,evidence=read_full_pair(root / '.private/inputs/MY6.accdb',root / '.private/inputs/LMY6.accdb',password)
reference=json.loads((root / '.private/inputs/ado-reference-tables.json').read_text(encoding='utf8'))
def canonical(value):
    if value is None: return ['null']
    if isinstance(value,bool): return ['boolean',value]
    if isinstance(value,datetime): return ['text',value.isoformat(timespec='milliseconds')+'Z']
    if isinstance(value,(int,float,Decimal)): return ['number',str(Decimal(str(value)).normalize())]
    if isinstance(value,bytes): return ['binary',list(value)]
    if isinstance(value,dict) and value.get('type')=='Buffer': return ['binary',value['data']]
    if isinstance(value,str): return ['text',value]
    raise TypeError('Unknown canonical type')
def row_digest(row):
    data=json.dumps({key:canonical(value) for key,value in sorted(row.items())},sort_keys=True,ensure_ascii=True)
    return hashlib.sha256(data.encode()).hexdigest()
results=[]
for group,items in tables.items():
    for table,rows in items.items():
        expected=reference[group][table]
        actual_counts=Counter(row_digest(row) for row in rows)
        expected_counts=Counter(row_digest(row) for row in expected)
        fields=sorted(set().union(*(set(row) for row in rows+expected)))
        field_differences={}
        for name in fields:
            actual=Counter(json.dumps(canonical(row.get(name)),ensure_ascii=True) for row in rows)
            prior=Counter(json.dumps(canonical(row.get(name)),ensure_ascii=True) for row in expected)
            count=sum((actual-prior).values())+sum((prior-actual).values())
            if count: field_differences[name]=count
        results.append({'group':group,'table':table,'rows':len(rows),'referenceRows':len(expected),'columns':len(fields),
                        'rowMultisetMatches':actual_counts==expected_counts,'fieldMismatchCounts':field_differences})
periods={}
for period in ['annual','jan-jun','jul-dec']:
    run=subprocess.run(['node',str(root / 'tools/reference-reach.mjs')],input=json.dumps({'rows':reference['mis']['01Client'],'period':period}),text=True,capture_output=True,check=True)
    old=json.loads(run.stdout)
    current=calculate_reach(tables['mis']['01Client'],period)
    periods[period]={'matches':old==current,'value':current['value']}
result={'adapter':'ado-ace16-candidate','sourceHashes':{k:evidence[k]['sha256'] for k in ['mis','lmis']},
        'tables':results,'periods':periods,'scope':'complete selected tables; multiset comparison retains duplicates; no PII output',
        'normalization':'native datetimes vs reference ISO milliseconds, exact decimal numeric spelling, boolean distinct from number; no numeric tolerance or value repair'}
(root / 'docs/ADO_PARITY_RESULT.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result,indent=2))
raise SystemExit(0 if all(t['rowMultisetMatches'] for t in results) and all(p['matches'] for p in periods.values()) else 1)
