"""Read full proof tables through ADO and save aggregate/schema evidence only."""
import json
import re
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'backend'))
from app.repositories.access_ado import read_full_pair
from app.services.reach import calculate_reach
root=Path(__file__).resolve().parents[1]
source=Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
password=re.search(r'password: "([^"]+)"',source).group(1)
started=time.perf_counter()
tables,evidence=read_full_pair(root / '.private/inputs/MY6.accdb',root / '.private/inputs/LMY6.accdb',password)
evidence['elapsedSeconds']=round(time.perf_counter()-started,4)
evidence['reach']={period:calculate_reach(tables['mis']['01Client'],period) for period in ['annual','jan-jun','jul-dec']}
(root / 'docs/ADO_CANDIDATE_RESULT.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
print('ADO full-table read succeeded:',{k:v['counts'] for k,v in evidence.items() if k in ('mis','lmis')})
print('Reach:',{k:v['value'] for k,v in evidence['reach'].items()})
