"""Import the nightly Cima account export into the broker book."""
import json
from decimal import Decimal

from dn7 import resolve


POLICY_STATES = {'VIGENTE': 'active', 'SUSPENSO': 'suspended', 'BAIXA': 'cancelled'}
CHARGE_STATES = {'AGUARDANDO': 'outstanding', 'LIQUIDADA': 'paid'}


def line(code, object_kind):
    return {'AUT': 'motor', 'FRT': 'fleet', 'PES': 'life',
            'MULT': 'home' if object_kind == 'DWELLING' else 'commercial', 'PAC': 'package'}[code]


def money(value):
    return float(Decimal(value.replace('.', '').replace(',', '.')))


def cima_import(ctx):
    state = ctx.state
    rows = [json.loads(row) for row in
            (state.data / 'fixtures/cima/sample-book.jsonl').read_text().splitlines() if row.strip()]
    book = state.book()
    records = {f"{r['source']}/{r['broker']}/{r['ref']}": r
               for c in book['customers'].values() for r in c['records']}
    policies, receipts = {}, {}
    for row in rows:
        broker = row['account']
        for person in row['people']:
            ref = person['party_ref']
            key = f'cima/{broker}/{ref}'
            records[key] = dict(record=key, source='cima', broker=broker, ref=ref,
                name=person['display_name'], tax=person['document'], email=person.get('mail', ''),
                phone='', birth_date='', kind='person', do_not_contact='', updated=book['as_of'])
        holder = next(p for p in row['people'] if p['capacity'] == 'TOMADOR')
        pk = f"cima:{broker}:{row['contract']}"
        parts = row.get('premium_parts', [])
        policies[pk] = dict(policy_id=pk, source='cima', broker=broker, number=row['contract'],
            party_key=f"cima/{broker}/{holder['party_ref']}", status=POLICY_STATES[row['status']],
            term_start=row['effective_from'], premium=money(row['written_premium']),
            currency=row['denomination'], line_of_business=line(row['product'], row['object_kind']),
            lines_of_business=[line(p['cover'], p['object_kind']) for p in parts], premium_parts=parts)
        for charge in row['charges']:
            if charge['state'] not in CHARGE_STATES:
                continue
            key = f"{pk}:{charge['number']}"
            receipts[key] = dict(receipt_id=key, policy_id=pk, source='cima', broker=broker,
                status=CHARGE_STATES[charge['state']], amount=money(charge['value']),
                currency=charge['denomination'], due_date=charge['pay_by'], paid_on=None,
                reminder_kind='installment')
    book['policies'].update(policies)
    book['receipts'].update(receipts)
    book['by_record'], book['customers'] = resolve(records)
    for policy in book['policies'].values():
        policy['customer_id'] = book['by_record'][policy['party_key']]
    for receipt in book['receipts'].values():
        receipt['customer_id'] = book['policies'][receipt['policy_id']]['customer_id']
    state.db.execute('BEGIN')
    try:
        state.db.execute('CREATE TABLE IF NOT EXISTS cima_receipts (receipt_id TEXT PRIMARY KEY, value TEXT)')
        state.put('book', 'current', book)
        for key, receipt in receipts.items():
            state.db.execute('INSERT OR REPLACE INTO cima_receipts VALUES (?,?)', (key, json.dumps(receipt)))
        state.db.execute('COMMIT')
    except Exception:
        state.db.execute('ROLLBACK')
        raise
    return dict(contracts=len(policies), receipts=len(receipts))
