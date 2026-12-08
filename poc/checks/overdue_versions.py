"""Evidence: the same receipt gets different 'overdue' answers from the 5 places that define it (original lab, unchanged).

Usage: python -I -X utf8 poc/checks/overdue_versions.py
Reads lab_pristine/ only. Receipt brujula:birch:P-1296:RC-371499-03, book date 2026-11-02.
"""
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / 'lab_pristine'
AS_OF = '2026-11-02'
rec = next(r for r in json.loads((ROOT / f'captures/{AS_OF}/brujula/birch/receipts.json').read_text(encoding='utf-8'))['records']
           if r['receipt_number'] == 'RC-371499-03')
due, grace_end = rec['due_date'], rec.get('grace_end')
rules = json.loads((ROOT / 'cobro/rules.json').read_text(encoding='utf-8'))
registry = {r['id']: r for r in json.loads((ROOT / 'rules/registry.json').read_text(encoding='utf-8'))}
d = date.fromisoformat
rows = [
    ('cobro/app.py:137 worklist (hard-coded 5 days)', d(due) + timedelta(days=5)),
    ('cobro/app.py:161 receipt detail (cobro/rules.json birch grace_days)', d(due) + timedelta(days=rules['birch']['grace_days'])),
    ('rules/registry.json overdue.grace birch (read by nobody)', d(due) + timedelta(days=registry['overdue.grace']['params']['birch'])),
    ('cobro/jobs/remind.py:14 reminder job (grace_end or due, no grace)', d(grace_end or due)),
    ('lake/weekly-reminders.sql (grace_end or due_date)', d(grace_end or due)),
]
print(f'receipt RC-371499-03 due={due} grace_end={grace_end} as_of={AS_OF}')
for name, limit in rows:
    print(f'{name:72} limit={limit} overdue={limit < d(AS_OF)}')
