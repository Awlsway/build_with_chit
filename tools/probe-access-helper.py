"""Record alternative-reader evidence without persisting passwords or rows."""
import json
import re
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.repositories.access_helper import read_pair_via_helper
from app.services.reach import calculate_reach

root = Path(__file__).resolve().parents[1]
loader = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
password = re.search(r'password: "([^"]+)"', loader).group(1)
started = time.perf_counter()
rows, evidence = read_pair_via_helper(root / '.private/inputs/MY6.accdb', root / '.private/inputs/LMY6.accdb', password)
evidence['scope'] = 'experimental Python repository with isolated Node reader, not ODBC/service acceptance'
evidence['elapsedSeconds'] = round(time.perf_counter() - started, 4)
evidence['selectedResults'] = {period: calculate_reach(rows, period) for period in ['annual','jan-jun','jul-dec']}
(root / 'docs/ACCESS_HELPER_PROBE.json').write_text(json.dumps(evidence, indent=2), encoding='utf8')
print('Alternative reader succeeded. Schema/count/hash/aggregate evidence saved; no raw rows or passwords saved.')
