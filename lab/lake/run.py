#!/usr/bin/env python3
"""Run a broker-pack query over one dated delivery, using in-memory SQLite."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rules import identity  # single home of customer.key, shared with Cobro

# One definition of "who is a party record", used by every query (view `people`).
PEOPLE_VIEW = '''
CREATE VIEW people AS
    SELECT 'brujula' AS source, broker, json_extract(record, '$.customer_reference') AS ref,
           'brujula/' || broker || '/' || json_extract(record, '$.customer_reference') AS member_key,
           json_extract(record, '$.tax_id') AS tax_id, json_extract(record, '$.name') AS name,
           json_extract(record, '$.birth_date') AS birth_date, json_extract(record, '$.kind') AS kind,
           json_extract(record, '$.address') AS address
    FROM raw_capture WHERE source = 'brujula' AND kind = 'customers'
    UNION ALL
    SELECT 'aurora', broker, json_extract(record, '$.ref'), 'aurora/' || broker || '/' || json_extract(record, '$.ref'),
           json_extract(record, '$.documento'), json_extract(record, '$.nome'),
           json_extract(record, '$.data_nascimento'),
           CASE json_extract(record, '$.tipo') WHEN 'PJ' THEN 'company' ELSE 'person' END,
           json_extract(record, '$.endereco')
    FROM raw_capture WHERE source = 'aurora' AND kind = 'pessoas'
    UNION ALL
    SELECT 'crm', broker, json_extract(record, '$.contact_id'), 'crm/' || broker || '/' || json_extract(record, '$.contact_id'),
           json_extract(record, '$.tax_id'), json_extract(record, '$.full_name'), json_extract(record, '$.birth_date'),
           json_extract(record, '$.type'), ''
    FROM crm_contacts;
'''


def cents(value, comma=False):
    try:
        text = value.replace('.', '').replace(',', '.') if comma else value
        return int(Decimal(text) * 100)
    except (InvalidOperation, ValueError, TypeError):
        return None


def load(db, as_of, rule=None):
    rule = rule or identity.load_rule()
    legacy = identity.load_rule(version='v1')
    db.create_function('name_key', 1, lambda name: identity.normalize_name(name, legacy), deterministic=True)
    db.create_function('member_id', 1, lambda keys: 'customer-' + sha256(keys.encode()).hexdigest()[:12],
                       deterministic=True)
    db.create_function('rule_version', 0, lambda: rule.stamp, deterministic=True)
    db.executescript('''
        CREATE TABLE raw_capture(source TEXT, broker TEXT, kind TEXT, source_as_of TEXT, record TEXT);
        CREATE TABLE receipts(receipt_id TEXT PRIMARY KEY, broker TEXT, status TEXT,
                              amount_cents INTEGER, currency TEXT);
        CREATE TABLE team_reports(receipt_id TEXT PRIMARY KEY, status TEXT);
        CREATE TABLE crm_contacts(broker TEXT, record TEXT);
        CREATE TABLE crm_policies(broker TEXT, record TEXT);
        CREATE TABLE crm_activities(broker TEXT, record TEXT);
        CREATE TABLE desk_notes(customer_id TEXT, text TEXT);
        CREATE TABLE saved_drafts(id TEXT PRIMARY KEY);
    ''')
    for broker in ('alder', 'birch'):
        for kind in ('customers', 'policies', 'receipts'):
            path = ROOT / 'captures' / as_of / 'brujula' / broker / (kind + '.json')
            delivery = json.loads(path.read_text(encoding='utf-8'))
            for row in delivery['records']:
                db.execute('INSERT INTO raw_capture VALUES (?,?,?,?,?)',
                           ('brujula', broker, kind, delivery['source_as_of'], json.dumps(row)))
                if kind == 'receipts':
                    rid = f"brujula:{broker}:{row['policy_number']}:{row['receipt_number']}"
                    db.execute('INSERT INTO receipts VALUES (?,?,?,?,?)',
                               (rid, broker, row['status'], cents(row['amount']), row['currency']))
        for kind in ('contacts', 'policies', 'activities'):
            path = ROOT / 'fixtures' / 'crm' / broker / as_of / (kind + '.csv')
            with path.open(newline='', encoding='utf-8') as stream:
                for row in csv.DictReader(stream):
                    db.execute(f'INSERT INTO crm_{kind} VALUES (?,?)', (broker, json.dumps(row)))
    states = {'EM_ABERTO': 'outstanding', 'LIQUIDADO': 'paid',
              'EM_CONCILIACAO': 'paid', 'CANCELADO': 'cancelled'}
    for kind in ('pessoas', 'apolices', 'cobrancas'):
        path = ROOT / 'fixtures' / 'aurora' / as_of / (kind + '.csv')
        with path.open(newline='', encoding='utf-8') as stream:
            for row in csv.DictReader(stream, delimiter=';'):
                broker = row['corretora']
                db.execute('INSERT INTO raw_capture VALUES (?,?,?,?,?)',
                           ('aurora', broker, kind, as_of, json.dumps(row)))
                if kind == 'cobrancas':
                    rid = f"aurora:{broker}:{row['numero_apolice']}:{row['id_cobranca']}"
                    db.execute('INSERT INTO receipts VALUES (?,?,?,?,?)',
                               (rid, broker, states[row['status_cobranca']],
                                cents(row['valor_parcela'], True), row['moeda']))
    for row in json.loads((ROOT / 'cobro/seed/reports.json').read_text(encoding='utf-8')):
        db.execute('INSERT OR REPLACE INTO team_reports VALUES (?,?)', (row['receipt_id'], row['status']))
    ledger = (identity.ledger_for(ROOT, as_of, rule)
              if rule.params['id_strategy'] == 'first_key_ledger' else None)
    for row in json.loads((ROOT / 'cobro/seed/notes.json').read_text(encoding='utf-8')):
        # Notes follow id redirects (stable id ledger); without a target they keep the old id.
        cid = identity.follow(ledger, row['customer_id'])[0] or row['customer_id']
        db.execute('INSERT INTO desk_notes VALUES (?,?)', (cid, row['text']))
    for row in json.loads((ROOT / 'cobro/seed/drafts.json').read_text(encoding='utf-8')):
        db.execute('INSERT INTO saved_drafts VALUES (?)', (row['id'],))
    # customer.key comes from rules/identity.py; group-level decisions (13.1/13.3/13.5) need all records first.
    db.executescript(PEOPLE_VIEW)
    records = {r['member_key']: dict(source=r['source'], broker=r['broker'], ref=r['ref'], tax=r['tax_id'] or '',
                                     name=r['name'] or '', birth_date=r['birth_date'] or '', kind=r['kind'],
                                     address=r['address'] or '')
               for r in db.execute('SELECT * FROM people')}
    context = identity.group_context(records, rule)  # 13.1 conflicts, 13.3 tax id fit, 13.5 name+address
    db.create_function('customer_key', 6, lambda s, b, r, t, n, d: identity.customer_key(
        dict(source=s, broker=b, ref=r, tax=t or '', name=n or '', birth_date=d or ''), rule, context)[0],
        deterministic=True)
    db.create_function('group_id', 2, lambda key, members: identity.customer_id(
        key, members.split('\n'), rule, ledger), deterministic=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', help='SQL file in lake/')
    parser.add_argument('--as-of', required=True, choices=('2026-11-02', '2026-11-09'))
    parser.add_argument('--broker', default='alder', choices=('alder', 'birch'))
    parser.add_argument('--currency', default='BRL', choices=('BRL', 'USD'))
    parser.add_argument('--rule-version', help='customer.key version (default: active in rules/registry.json)')
    args = parser.parse_args()
    query = Path(__file__).resolve().parent / args.query
    with sqlite3.connect(':memory:') as db:
        db.row_factory = sqlite3.Row
        load(db, args.as_of, identity.load_rule(version=args.rule_version))
        rows = db.execute(query.read_text(encoding='utf-8'), {'as_of': args.as_of, 'broker': args.broker,
                                             'currency': args.currency}).fetchall()
        result = dict(rows[0]) if len(rows) == 1 else [dict(row) for row in rows]
        print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
