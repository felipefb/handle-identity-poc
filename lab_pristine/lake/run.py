#!/usr/bin/env python3
"""Run a broker-pack query over one dated delivery, using in-memory SQLite."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import unicodedata

ROOT = Path(__file__).resolve().parents[1]


def cents(value, comma=False):
    try:
        text = value.replace('.', '').replace(',', '.') if comma else value
        return int(Decimal(text) * 100)
    except (InvalidOperation, ValueError, TypeError):
        return None


def load(db, as_of):
    def name_key(name):
        flat = ''.join(c for c in unicodedata.normalize('NFD', name.lower()) if not unicodedata.combining(c))
        return ' '.join(sorted(re.findall('[a-z]+', flat)))

    db.create_function('name_key', 1, name_key, deterministic=True)
    db.create_function('member_id', 1, lambda keys: 'customer-' + sha256(keys.encode()).hexdigest()[:12],
                       deterministic=True)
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
            delivery = json.loads(path.read_text())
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
    for row in json.loads((ROOT / 'cobro/seed/reports.json').read_text()):
        db.execute('INSERT OR REPLACE INTO team_reports VALUES (?,?)', (row['receipt_id'], row['status']))
    for row in json.loads((ROOT / 'cobro/seed/notes.json').read_text()):
        db.execute('INSERT INTO desk_notes VALUES (?,?)', (row['customer_id'], row['text']))
    for row in json.loads((ROOT / 'cobro/seed/drafts.json').read_text()):
        db.execute('INSERT INTO saved_drafts VALUES (?)', (row['id'],))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', help='SQL file in lake/')
    parser.add_argument('--as-of', required=True, choices=('2026-11-02', '2026-11-09'))
    parser.add_argument('--broker', default='alder', choices=('alder', 'birch'))
    parser.add_argument('--currency', default='BRL', choices=('BRL', 'USD'))
    args = parser.parse_args()
    query = Path(__file__).resolve().parent / args.query
    with sqlite3.connect(':memory:') as db:
        db.row_factory = sqlite3.Row
        load(db, args.as_of)
        rows = db.execute(query.read_text(), {'as_of': args.as_of, 'broker': args.broker,
                                             'currency': args.currency}).fetchall()
        result = dict(rows[0]) if len(rows) == 1 else [dict(row) for row in rows]
        print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
