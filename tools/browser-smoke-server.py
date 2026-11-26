"""Temporary synthetic-account UI check; no reference app or live stores."""
import sys
import uuid
import os
import re
import argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import uvicorn
from app.main import create_app

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--helper-experiment', action='store_true')
parser.add_argument('--ado-candidate',action='store_true')
args = parser.parse_args()
if args.helper_experiment: parser.error('Node helper is retired from the application proof')
if args.ado_candidate:
    loader = Path('D:/LAN/server/data-source-service.ts').read_text(encoding='utf8')
    os.environ['PROOF_ACCESS_ADAPTER'] = 'ado-ace16-candidate'
    os.environ['PROOF_MIS_PATH'] = str(root / '.private/inputs/MY6.accdb')
    os.environ['PROOF_LMIS_PATH'] = str(root / '.private/inputs/LMY6.accdb')
    os.environ['PROOF_MIS_PASSWORD'] = re.search(r'password: "([^"]+)"', loader).group(1)
store = root / '.private' / 'browser-smoke' / str(uuid.uuid4()) / 'accounts.db'
app = create_app(account_path=store)
app.state.accounts.create('synthetic-ui-check', 'Phase1-Synthetic-Only', 'officer')
print('Isolated account UI check on loopback 8454; mode: ' + ('Python ADO candidate' if args.ado_candidate else 'expected missing-source error'), flush=True)
uvicorn.run(app, host='127.0.0.1', port=8454, proxy_headers=False)
