"""Selected 2026 executable behavior; never writes source records."""
from datetime import date, datetime
from typing import Optional

PERIODS = {'annual': (1, 12), 'jan-jun': (1, 6), 'jul-dec': (7, 12)}

def parse_date(value):
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None

def calculate_reach(rows, period='annual', year=2026, cutoff: Optional[datetime] = None):
    start, end = PERIODS[period]
    # The old Map keeps the last nonempty-code row, even when outside the period.
    # But filter by cutoff if provided (exclude clients registered after cutoff)
    clients = {}
    for r in rows:
        if not r.get('CCode'):
            continue
        # Apply cutoff filter: exclude clients registered after cutoff
        if cutoff:
            rdate = parse_date(r.get('RDate'))
            if rdate and rdate > cutoff:
                continue
        clients[r['CCode']] = r
    breakdown = {
        'gender': {'Male': 0, 'Female': 0, 'Other': 0},
        'ageGroup': {'<25': 0, '25 & above': 0, 'Unknown': 0},
        'servicePoint': {'Outreach': 0, 'DIC': 0, 'Unknown': 0},
        'riskGroup': {'PWID': 0, 'PWUD': 0, 'Other': 0},
    }
    count = 0
    for row in rows:
        registered = parse_date(row.get('RDate'))
        # Apply cutoff filter to counted rows
        if cutoff and registered and registered > cutoff:
            continue
        client = clients.get(row.get('CCode'))
        if not registered or registered.year != year or not start <= registered.month <= end:
            continue
        if not client or type(client.get('Risk1')) not in (int, float) or client['Risk1'] != 1:
            continue
        count += 1
        gender = 'Male' if client.get('Genders') == 1 else 'Female' if client.get('Genders') == 2 else 'Other'
        age = client.get('Age')
        # JS null < 25 is true; undefined < 25 is false.
        try:
            young = float(0 if age is None and 'Age' in client else age) < 25
        except (ValueError, TypeError):
            young = False
        point = 'Outreach' if client.get('SPoint') == 1 else 'DIC' if client.get('SPoint') == 2 else 'Unknown'
        for key, label in [('gender', gender), ('ageGroup', '<25' if young else '25 & above'), ('servicePoint', point), ('riskGroup', 'PWID')]:
            breakdown[key][label] += 1
    return {'id': 'reach_pwid', 'name': 'Reach (PWID)', 'category': 'Reach', 'value': count, 'breakdown': breakdown}
