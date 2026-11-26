import json
import subprocess
from pathlib import Path
import pytest
from app.services.reach import calculate_reach

ROOT = Path(__file__).resolve().parents[2]

CASES = [
    [],
    [{'CCode': '2026/MY/0001', 'RDate': '2026-01-01', 'Risk1': 1, 'Age': 24, 'Genders': 1, 'SPoint': 1}] * 2,
    [{'CCode': 'A', 'RDate': '2026-06-30', 'Risk1': 1, 'Age': None, 'Genders': 2, 'SPoint': 2},
     {'CCode': 'B', 'RDate': '2026-07-01', 'Risk1': 1},
     {'CCode': 'C', 'RDate': '2025-12-31', 'Risk1': 1},
     {'CCode': 'D', 'RDate': None, 'Risk1': 1}],
    [{'CCode': 'A', 'RDate': '2026-01-01', 'Risk1': 1},
     {'CCode': 'A', 'RDate': '2025-01-01', 'Risk1': 2}],
    [{'RDate': '2026-01-01', 'Risk1': 1},
     {'CCode': 'A', 'RDate': 'invalid', 'Risk1': 1},
     {'CCode': 'B', 'RDate': '2026-12-31', 'Risk1': '1'}],
]

@pytest.mark.parametrize('rows', CASES)
@pytest.mark.parametrize('period', ['annual', 'jan-jun', 'jul-dec'])
def test_actual_old_engine_parity(rows, period):
    result = subprocess.run(['node', str(ROOT / 'tools' / 'reference-reach.mjs')], input=json.dumps({'rows': rows, 'period': period}), text=True, capture_output=True, check=True)
    assert calculate_reach(rows, period) == json.loads(result.stdout)

@pytest.mark.parametrize('period', ['annual', 'jan-jun', 'jul-dec'])
def test_private_protected_input_baseline(period):
    private_rows = ROOT / '.private' / 'inputs' / 'reach-rows.json'
    if not private_rows.exists():
        pytest.skip('Private baseline capture absent; records must not ship in fixtures')
    rows = json.loads(private_rows.read_text(encoding='utf8'))
    result = subprocess.run(['node', str(ROOT / 'tools' / 'reference-reach.mjs')], input=json.dumps({'rows': rows, 'period': period}), text=True, capture_output=True, check=True)
    assert calculate_reach(rows, period) == json.loads(result.stdout)
